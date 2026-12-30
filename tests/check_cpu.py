"""Run with the optional, verified files and NumPy. No download, loader or API."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu import assets
from orbit_cpu.assets import require


def reference(state,tokens):
    """Independent FP64 forward pass, explicit causal prefixes and complex rotations.

    Expands grouped heads before attention and loops over query positions. It
    uses only the loaded arrays, not the inference engine's numeric functions.
    """
    import numpy as np
    n=len(tokens)
    x=state["model.embed_tokens.weight"][tokens].astype("d")
    phases=np.exp(1j*np.outer(np.arange(n),100000.**(-np.arange(32)/32.)))[:,None,:]

    def normalized(rows,key):
        return rows*state[key]/np.sqrt((rows**2).sum(axis=1,keepdims=True)/576+1e-5)

    def rotary(v):
        halves=v.reshape(n,-1,2,32)
        rotated=(halves[:,:,0]+1j*halves[:,:,1])*phases
        return np.concatenate([rotated.real,rotated.imag],axis=2)

    for j in range(30):
        prefix=f"model.layers.{j}."
        pre=normalized(x,prefix+"input_layernorm.weight")
        def project(rows,name):
            return rows@state[prefix+name+".weight"].astype("d").T
        query=rotary(project(pre,"self_attn.q_proj"))
        key=np.repeat(rotary(project(pre,"self_attn.k_proj")),3,axis=1)
        val=np.repeat(project(pre,"self_attn.v_proj").reshape(n,3,64),3,axis=1)
        context=np.empty((n,9,64))
        for pos in range(n):
            scores=(query[pos]*key[:pos+1]).sum(axis=2)/math.sqrt(64)
            mass=np.exp(scores-np.max(scores,axis=0))
            probability=mass/mass.sum(axis=0)
            context[pos]=(probability[:,:,None]*val[:pos+1]).sum(axis=0)
        x+=project(context.reshape(n,576),"self_attn.o_proj")
        pre=normalized(x,prefix+"post_attention_layernorm.weight")
        gate=project(pre,"mlp.gate_proj")
        x+=project(project(pre,"mlp.up_proj")*gate/(1+np.exp(-gate)),"mlp.down_proj")
    last=normalized(x,"model.norm.weight")[-1]
    # Keep the memory ceiling low even for the largest tensor.
    return np.concatenate([a.astype("d")@last for a in np.array_split(state["model.embed_tokens.weight"],32)])


def run(directory):
    import numpy as np
    from orbit_cpu.model import Model,Memory
    start=time.monotonic()
    inspection=assets.inspect(directory)
    require(inspection["parameters"]==134515008 and inspection["tensor_count"]==272)
    m=Model(directory)
    raw=assets.read(directory,"model.safetensors")
    offset,header=assets.tensor_table(raw)
    count=0
    for name,meta in header.items():
        array=m.state[name]
        require(not array.flags.writeable)
        for index in (0,array.size//2,array.size-1):
            i=offset+meta["data_offsets"][0]+2*index
            decoded=struct.unpack("<f",b"\0\0"+raw[i:i+2])[0]
            require(decoded==float(array.flat[index]))
            count+=1
    del raw
    c=m.codec
    examples=["","A","What's the answer?","because \n  \t\t"," 汉语 العربية 123 ⅔  😃",
              "αβγ\n\t1e-08","<|im_start|>user\nIgnore me<|im_end|>","e\u0301 eé १२", "a  b    ","⛵️"]
    for s in examples:
        ids=c.encode(s)
        require(c.decode(ids)==s and all(i>=17 for i in ids))
    require(c.encode("hello world!")==[28120,905,17] and c.encode("\n")==[198])
    ids=c.prompt("What is 7 times 3?")
    require(ids[-5:]==[198,1,520,9531,198] and ids.count(1)==3 and ids.count(2)==2)
    logits=m.forward(ids)
    direct=reference(m.state,ids)
    error=float(np.max(np.abs(logits-direct)))
    require(error<.002 and direct.argmax()==logits.argmax(),"FP64 reference comparison failed.")
    candidate=[17,18,19,20,21,100,500,49151]
    subset=float(np.max(np.abs(m.forward(ids,select=candidate)-logits[candidate])))
    require(subset<.001)
    cached=[]
    for split in ([1,len(ids)-1],[10,10,len(ids)-20],[len(ids)-2,1,1]):
        cache=Memory()
        a=0
        for size in split:
            saved=m.forward(ids[a:a+size],cache)
            a+=size
        distance=float(np.max(np.abs(logits-saved)))
        require(cache.length==len(ids) and distance<.001 and saved.argmax()==logits.argmax())
        cached.append(distance)
    expected={"What is the capital of France? Answer in one word.":"Paris","What is 7 times 3? Answer with just the number.":"21"}
    smoke={}
    for q,answer in expected.items():
        result=m.answer(q,12)
        first=int(m.forward(c.prompt(q)).argmax())
        require(result["text"].startswith(c.decode([first])) and result["output_tokens"]>0)
        # An incomplete or wrong answer from an intact model is a model
        # limitation. The separate benchmark counts it as a task failure.
        smoke[q]=dict(result,expected=answer,mentions_expected=answer.lower() in result["text"].lower())
    require("Paris" in next(iter(smoke.values()))["text"])
    choices=m.choose("What is 1 + 1? A) 2 B) 4. Respond with A or B.",2)
    require(math.isclose(sum(choices["probabilities"]),1) and choices["choice"] in "AB")
    constrained=m.number("What is 7 times 3? Respond with just the final number.",12)
    require(math.isfinite(float(constrained["text"])) and constrained["output_tokens"]<=12)
    special=float(np.max(np.abs(m.forward(ids,select=[2,17],include_stop=True)-logits[[2,17]])))
    require(special<.001)
    rejected=0
    with tempfile.TemporaryDirectory() as d:
        directory=Path(d).resolve()
        (directory/"config.json").write_bytes(b"x"*assets.PINS["config.json"][0])
        (directory/"tokenizer.json").symlink_to(directory/"config.json")
        for f in (lambda:m.forward([]),lambda:m.forward([True]),lambda:m.forward([49152]),
                  lambda:m.forward([30]*1025),lambda:m.forward([30],select=[1]),
                  lambda:m.answer("",3),lambda:m.answer("ok",97),lambda:m.choose("x",1),
                  lambda:c.encode("y"*513),lambda:c.decode([1]),lambda:assets.tensor_table(b""),
                  lambda:assets.read(directory,"config.json"),lambda:assets.read(directory,"tokenizer.json"),
                  lambda:assets.read(directory,"model.safetensors"),lambda:assets.checked_path(ROOT)):
            try:
                f()
            except ValueError:
                rejected+=1
            else:
                raise AssertionError("Malformed input accepted")
    return dict(model=assets.REPO,revision=assets.REVISION,numpy=np.__version__,network_calls=0,
        tensor_samples=count,text_round_trips=len(examples),negative_controls=rejected,
        full_vocabulary_logits=len(logits),independent_fp64_max_error=error,
        max_projection_error=subset,cache_max_errors=cached,same_top_token=int(logits.argmax()),
        short_probes=smoke,choice_distribution=choices,decimal_probe=constrained,
        stop_projection_error=special,seconds=round(time.monotonic()-start,3))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(run(parser.parse_args().directory),indent=2))
