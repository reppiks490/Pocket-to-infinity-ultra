"""Read-only NumPy implementation of the fixed SmolLM2 135M architecture.

The only external files are pinned configuration, BPE and BF16 numeric data.
No pickle, Jinja, plugin, agent loop, model-supplied code or network access.
"""
import math
import numpy as np
from .assets import configuration,read,tensor_table,require
from .codec import Codec

LENGTH=1024
HEAD_SIZE=64
HIDDEN=576


def weights(folder):
    raw=read(folder,"model.safetensors")
    start,header=tensor_table(raw)
    result={}
    for name,desc in header.items():
        shape=desc["shape"]
        count=math.prod(shape)
        offset=start+desc["data_offsets"][0]
        # bfloat16 is the high 16 bits of IEEE-754 single precision.
        values=np.frombuffer(raw,dtype="<u2",count=count,offset=offset).astype("<u4")
        values<<=16
        v=values.view("<f4").reshape(shape)
        require(bool(np.isfinite(v).all()),"Nonfinite weights.")
        v.flags.writeable=False
        result[name]=v
    return result


def norm(x,weight):
    return (x/np.sqrt(np.mean(x*x,axis=-1,keepdims=True)+np.float32(1e-5)))*weight


def rotate(x,cos,sin):
    a,b=x[...,:32],x[...,32:]
    return np.concatenate((a*cos-b*sin,b*cos+a*sin),axis=-1)


def softmax(x):
    x=x-x.max(axis=-1,keepdims=True)
    np.exp(x,out=x)
    return x/x.sum(axis=-1,keepdims=True)


class Memory:
    """This cache belongs to one generation. No state crosses requests."""
    def __init__(self):
        self.kv=[None]*30
        self.length=0


class Model:
    def __init__(self,folder):
        configuration(folder)
        self.codec=Codec(folder)
        self.state=weights(folder)
        self.embedding=self.state["model.embed_tokens.weight"]
        self.layers=[]
        for i in range(30):
            prefix=f"model.layers.{i}."
            def matrix(name):
                return self.state[prefix+name+".weight"]
            self.layers.append(tuple(matrix(f) for f in ("input_layernorm","self_attn.q_proj",
                "self_attn.k_proj","self_attn.v_proj","self_attn.o_proj","post_attention_layernorm",
                "mlp.gate_proj","mlp.up_proj","mlp.down_proj")))
        f=100000.0**(-np.arange(0,HEAD_SIZE,2,dtype=np.float64)/HEAD_SIZE)
        phase=np.arange(LENGTH,dtype=np.float64)[:,None,None]*f
        self.cos=np.cos(phase).astype(np.float32)
        self.sin=np.sin(phase).astype(np.float32)

    def forward(self,ids,cache=None,select=None,*,include_stop=False):
        n=len(ids)
        offset=0 if cache is None else cache.length
        require(1<=n and offset+n<=LENGTH and all(type(i) is int and 0<=i<49152 for i in ids),
                "Use 1 to 1024 tokens in this local model.")
        require(type(include_stop) is bool and (not include_stop or select is not None))
        if select is not None:
            require(1<=len(select)<=128 and all(type(i) is int and
                    (17<=i<49152 or include_stop and i==2) for i in select))
        h=self.embedding[ids]
        cos=self.cos[offset:offset+n]
        sin=self.sin[offset:offset+n]
        future=np.arange(offset+n)[None,:]>(offset+np.arange(n)[:,None]) if n>1 else None
        new=[]
        for i,(pre,Q,K,V,O,post,gate,up,down) in enumerate(self.layers):
            x=norm(h,pre)
            q=rotate((x@Q.T).reshape(n,9,64),cos,sin)
            k=rotate((x@K.T).reshape(n,3,64),cos,sin)
            v=(x@V.T).reshape(n,3,64)
            if offset:
                k=np.concatenate([cache.kv[i][0],k],axis=0)
                v=np.concatenate([cache.kv[i][1],v],axis=0)
            if cache is not None:
                new.append((k,v))
            # Each of three key/value heads is shared by three query heads.
            q=q.transpose(1,0,2).reshape(3,3,n,64)
            attention=(q@k.transpose(1,2,0)[:,None,:,:])*.125
            if future is not None:
                attention=np.where(future,-np.inf,attention)
            z=softmax(attention)@v.transpose(1,0,2)[:,None,:,:]
            z=z.reshape(9,n,64).transpose(1,0,2).reshape(n,HIDDEN)
            h=h+z@O.T
            ff=norm(h,post)
            g=ff@gate.T
            silu=g/(1+np.exp(np.clip(-g,-85,85)))
            h=h+(silu*(ff@up.T))@down.T
        final=norm(h[-1],self.state["model.norm.weight"])
        project=self.embedding if select is None else self.embedding[select]
        logits=project@final
        require(bool(np.isfinite(logits).all()),"Nonfinite model result.")
        if cache is not None:
            cache.kv=new
            cache.length+=n
        return logits

    def choose(self,prompt,count):
        """Rank single-letter choices conditional on a shared multiple-choice prompt."""
        require(type(count) is int and 2<=count<=8)
        ids=self.codec.prompt(prompt)
        options=[self.codec.encode(chr(65+i)) for i in range(count)]
        require(all(len(x)==1 for x in options))
        logits=self.forward(ids,select=[i[0] for i in options])
        distribution=softmax(logits.astype(np.float64))
        return {"choice":chr(65+int(distribution.argmax())),"probabilities":distribution.tolist(),
                "input_tokens":len(ids),"scored_tokens":count}

    def answer(self,prompt,max_tokens=32):
        require(type(max_tokens) is int and 1<=max_tokens<=96,"Choose 1 through 96 output tokens.")
        ids=self.codec.prompt(prompt)
        require(len(ids)+max_tokens<=LENGTH,"Leave room for generated tokens.")
        memory=Memory()
        tokens=[]
        current=ids
        status="LENGTH"
        for _ in range(max_tokens):
            logits=self.forward(current,cache=memory)
            k=int(logits.argmax())
            if k<17:
                status="STOP"
                break
            current=[k]
            tokens.append(k)
        return dict(text=self.codec.decode(tokens),input_tokens=len(ids),output_tokens=len(tokens),
                    finish=status,used_tools=False)

    def number(self,prompt,max_tokens=16):
        """Greedily decode the same fixed decimal grammar for any question.

        A format constraint supplies neither the answer nor its length, sign
        or precision. The model may still choose a completely wrong value.
        """
        from .grammar import allowed
        require(type(max_tokens) is int and 1<=max_tokens<=96)
        context=self.codec.prompt(prompt)
        require(len(context)+max_tokens<=LENGTH,"Leave room for the response.")
        codes={k:self.codec.encode(k) for k in "0123456789-."}
        require(all(len(ids)==1 for ids in codes.values()))
        codes[""]=[2]  # Fixed end-of-message symbol, never user supplied.
        memory=Memory()
        answer=""
        current=context
        status="LENGTH"
        for left in range(max_tokens,0,-1):
            choices=allowed(answer,left)
            selection=[codes[c][0] for c in choices]
            logits=self.forward(current,cache=memory,select=selection,include_stop=True)
            symbol=choices[int(logits.argmax())]
            if symbol=="":
                status="STOP"
                break
            answer+=symbol
            current=codes[symbol]
        return dict(text=answer,input_tokens=len(context),output_tokens=len(answer),
                    finish=status,used_tools=False)
