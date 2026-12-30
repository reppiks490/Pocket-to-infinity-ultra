"""Small, explicit byte-level BPE for the pinned tokenizer.

No downloaded regexes, chat template execution or arbitrary special IDs.
"""
import json
from unicodedata import category
from .assets import read,require

_VISIBLE=list(range(33,127))+list(range(161,173))+list(range(174,256))
_REMAINING=[x for x in range(256) if x not in _VISIBLE]
_SYMBOL={i:chr(i) for i in _VISIBLE}
_SYMBOL.update({i:chr(256+j) for j,i in enumerate(_REMAINING)})
_BYTE={v:k for k,v in _SYMBOL.items()}
_SUFFIXES=("'s","'t","'re","'ve","'m","'ll","'d")


def kind(c):
    return "space" if c.isspace() else "letter" if category(c)[0]=="L" else "other"


def chunks(text):
    """Split contractions, words, punctuation and whitespace within each nonnumeric segment."""
    i=0
    while i<len(text):
        suffix=next((s for s in _SUFFIXES if text.startswith(s,i)),None) if text[i]=="'" else None
        start=i
        if suffix:
            i+=len(suffix)
        elif text[i].isspace() and not (text[i]==" " and i+1<len(text) and not text[i+1].isspace()):
            i+=1
            while i<len(text) and text[i].isspace():
                i+=1
            if i<len(text) and i-start>1:
                i-=1
        else:
            if text[i]==" ":
                i+=1
            group=kind(text[i])
            i+=1
            while i<len(text) and kind(text[i])==group:
                i+=1
        yield text[start:i]


def segments(text):
    start=0
    for i,c in enumerate(text):
        if category(c)[0]=="N":
            yield from chunks(text[start:i])
            yield c
            start=i+1
    yield from chunks(text[start:])


class Codec:
    def __init__(self,directory):
        model=json.loads(read(directory,"tokenizer.json"))["model"]
        self.vocab=model["vocab"]
        require(len(self.vocab)==49152 and set(self.vocab.values())==set(range(49152)))
        self.symbols={v:k for k,v in self.vocab.items()}
        self.ranks={tuple(t.split(" ")):i for i,t in enumerate(model["merges"])}
        require(len(self.ranks)==48900 and all(len(k)==2 for k in self.ranks))
        require(self.symbols[1]=="<|im_start|>" and self.symbols[2]=="<|im_end|>")

    def encode(self,text):
        require(type(text) is str and len(text)<=8192,"Shorten the local model input.")
        output=[]
        cache={}
        for segment in segments(text):
            if segment in cache:
                output.extend(cache[segment])
                continue
            units=[_SYMBOL[b] for b in segment.encode("utf8")]
            require(len(units)<=512,"A single word exceeds the local tokenizer budget.")
            while len(units)>1:
                best=min(zip(units,units[1:]),key=lambda p:self.ranks.get(p,10**6))
                if best not in self.ranks:
                    break
                new=[]
                i=0
                while i<len(units):
                    if units[i]==best[0] and i+1<len(units) and units[i+1]==best[1]:
                        new.append(best[0]+best[1])
                        i+=2
                    else:
                        new.append(units[i])
                        i+=1
                units=new
            ids=[self.vocab[u] for u in units]
            require(all(k>=17 for k in ids),"Control token in user data.")
            cache[segment]=ids
            output.extend(ids)
        return output

    def decode(self,ids):
        data=bytearray()
        for i in ids:
            require(17<=i<49152,"No special markers are allowed in plain text.")
            data.extend(_BYTE[c] for c in self.symbols[i])
        return data.decode("utf8",errors="replace")

    def prompt(self,question,system="You are a helpful AI assistant named SmolLM, trained by Hugging Face"):
        require(type(question) is str and question.strip(),"Give a nonempty question.")
        return ([1]+self.encode("system\n"+system)+[2,198,1]+self.encode("user\n"+question)+
                [2,198,1]+self.encode("assistant\n"))
