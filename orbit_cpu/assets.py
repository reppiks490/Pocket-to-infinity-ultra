"""Pinned, non-executable input data for the optional CPU experiment."""
from pathlib import Path
import hashlib
import json
import os
import stat

REPO="HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION="12fd25f77366fa6b3b4b768ec3050bf629380bac"
TERMS="Apache-2.0"
APP=Path(__file__).resolve().parents[1]
PINS={
    "config.json":(861,"8eb740e8bbe4cff95ea7b4588d17a2432deb16e8075bc5828ff7ba9be94d982a"),
    "tokenizer_config.json":(3764,"4ec77d44f62efeb38d7e044a1db318f6a939438425312dfa333b8382dbad98df"),
    "tokenizer.json":(2104556,"9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c"),
    "model.safetensors":(269060552,"5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c")
}


def require(ok,note="Unexpected local model data."):
    if not ok:
        raise ValueError(note)


def checked_path(folder):
    require(folder.is_absolute() and folder.resolve()==folder and not folder.is_relative_to(APP),
            "Provide the real absolute path to a separate model data directory." )
    return folder


def read(folder,name):
    require(name in PINS)
    length,sha=PINS[name]
    path=checked_path(folder)/name
    require(path.is_file() and not path.is_symlink(),
            "Missing model data. The ordinary Pocket runtime does not require these optional files.")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
    with os.fdopen(fd,"rb") as f:
        info=os.fstat(f.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size==length,"Model file size mismatch.")
        data=f.read(length+1)
    require(len(data)==length and hashlib.sha256(data).hexdigest()==sha,"Model file hash mismatch.")
    return data


def expected():
    shapes={"model.embed_tokens.weight":[49152,576],"model.norm.weight":[576]}
    for i in range(30):
        base="model.layers."+str(i)+"."
        for name,size in {
            "input_layernorm":[576],"post_attention_layernorm":[576],
            "mlp.gate_proj":[1536,576],"mlp.up_proj":[1536,576],"mlp.down_proj":[576,1536],
            "self_attn.q_proj":[576,576],"self_attn.k_proj":[192,576],
            "self_attn.v_proj":[192,576],"self_attn.o_proj":[576,576]
        }.items():
            shapes[base+name+".weight"]=size
    return shapes


def tensor_table(data):
    length=int.from_bytes(data[:8],"little")
    require(length==30528)
    header=json.loads(data[8:8+length])
    require(header.pop("__metadata__")=={"format":"pt"})
    sizes=expected()
    require(header.keys()==sizes.keys())
    offset=0
    for name,info in sorted(header.items(),key=lambda v:v[1]["data_offsets"][0]):
        n=1
        for dim in sizes[name]:
            n*=dim
        require(info==dict(shape=sizes[name],dtype="BF16",data_offsets=[offset,offset+n*2]))
        offset+=n*2
    require(len(data)==8+length+offset,"Unreferenced model bytes.")
    return 8+length,header


def configuration(folder):
    config=json.loads(read(folder,"config.json"))
    require(config["model_type"]=="llama" and config["hidden_size"]==576 and
            config["num_hidden_layers"]==30 and config["vocab_size"]==49152 and
            config["num_key_value_heads"]==3 and config["num_attention_heads"]==9 and
            config["rope_theta"]==100000 and config["tie_word_embeddings"] and not config.get("auto_map") and
            config["rms_norm_eps"]==1e-5 and config["hidden_act"]=="silu" and config["intermediate_size"]==1536)
    settings=json.loads(read(folder,"tokenizer_config.json"))
    require(settings["bos_token"]=="<|im_start|>" and settings["eos_token"]=="<|im_end|>")


def inspect(folder):
    configuration(folder)
    # The template in settings is never evaluated. The chat delimiter IDs are fixed.
    vocab=json.loads(read(folder,"tokenizer.json"))["model"]
    require(vocab["type"]=="BPE" and len(vocab["vocab"])==49152 and len(vocab["merges"])==48900)
    raw=read(folder,"model.safetensors")
    start,header=tensor_table(raw)
    return dict(model=REPO,revision=REVISION,license=TERMS,source="https://huggingface.co/"+REPO+"/tree/"+REVISION,
                tensor_count=len(header),parameters=(len(raw)-start)//2,dtype="BF16",files={
                    k:{"bytes":v[0],"sha256":v[1]} for k,v in PINS.items()},
                bytes=sum(v[0] for v in PINS.values()),third_party_code_executed=False)
