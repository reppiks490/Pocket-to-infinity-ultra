"""Bounded in-memory generated-part custody review, never an archive reader.

No paths, file reads, storage access, transfer, credentials, durable custody,
restore/decompression, actual catalog or authorization. Every inspection
rehashes all currently supplied bytes and never consumes a prior receipt.
"""
import hashlib
import json
import re

MAX_PARTS=1000
MAX_PART_BYTES=4096
MAX_TOTAL_BYTES=MAX_PARTS*MAX_PART_BYTES
HASH=re.compile(r"[0-9a-f]{64}\Z")
FIXTURE=re.compile(r"fixture\.[a-z0-9_-]{1,40}\Z")
ROOT_KEYS={"schema","fixture_id","parts","total_bytes","whole_sha256"}
PART_KEYS={"ordinal","bytes","sha256"}

def _match(pattern,value):
    return type(value) is str and len(value)<=64 and pattern.fullmatch(value) is not None
def _keys(value,keys):
    return type(value) is dict and len(value)==len(keys) and all(type(k) is str and k in keys for k in value)
def _base():
    return {"scope":"generated_in_memory_parts_only","durable_private_custody":False,
            "execution_authorized":False,"verified_whole_sha256":None}
def _refused(reason):
    return {**_base(),"status":"REFUSED","reason":reason}
def inspect_fixture(manifest,observed,trusted_manifest_sha256):
    if not _keys(manifest,ROOT_KEYS) or not _match(HASH,trusted_manifest_sha256):
        return _refused("INVALID_MANIFEST_OR_PIN")
    if (type(manifest["schema"]) is not str or manifest["schema"]!="synthetic.custody.parts/1" or
        not _match(FIXTURE,manifest["fixture_id"]) or
        not _match(HASH,manifest["whole_sha256"]) or
        type(manifest["total_bytes"]) is not int or not 1<=manifest["total_bytes"]<=MAX_TOTAL_BYTES or
        type(manifest["parts"]) is not list or not 1<=len(manifest["parts"])<=MAX_PARTS):
        return _refused("INVALID_MANIFEST_STRUCTURE")
    total=0
    for i,part in enumerate(manifest["parts"]):
        if (not _keys(part,PART_KEYS) or type(part["ordinal"]) is not int or part["ordinal"]!=i or
            type(part["bytes"]) is not int or not 1<=part["bytes"]<=MAX_PART_BYTES or
            not _match(HASH,part["sha256"])):
            return _refused("INVALID_PART_DECLARATION")
        total+=part["bytes"]
    if total!=manifest["total_bytes"]:
        return _refused("TOTAL_LENGTH_MISMATCH")
    pin=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    if pin!=trusted_manifest_sha256:
        return _refused("MANIFEST_PIN_MISMATCH")
    n=len(manifest["parts"])
    if (type(observed) is not dict or len(observed)>n or
        any(type(k) is not int or not 0<=k<n or type(v) is not bytes or len(v)>MAX_PART_BYTES for k,v in observed.items())):
        return _refused("INVALID_OBSERVED_PARTS")
    missing=[];length=[];mismatch=[];verified=0;size=0
    whole=hashlib.sha256()
    for part in manifest["parts"]:
        i=part["ordinal"]
        if i not in observed:
            missing.append(i);continue
        data=observed[i]
        if len(data)!=part["bytes"]:
            length.append(i);continue
        if hashlib.sha256(data).hexdigest()!=part["sha256"]:
            mismatch.append(i);continue
        whole.update(data);verified+=1;size+=len(data)
    result={**_base(),"manifest_sha256":pin,"expected_parts":n,"expected_bytes":total,
            "verified_parts":verified,"verified_bytes":size,"missing_ordinals":missing,
            "length_mismatch_ordinals":length,"mismatched_ordinals":mismatch}
    if verified!=n:
        return {**result,"status":"FIXTURE_PARTIAL","reason":"PARTS_NOT_ALL_VERIFIED"}
    digest=whole.hexdigest()
    if size!=total or digest!=manifest["whole_sha256"]:
        return {**result,"status":"FIXTURE_WHOLE_MISMATCH","reason":"WHOLE_DIGEST_MISMATCH"}
    return {**result,"status":"FIXTURE_WHOLE_VERIFIED","reason":None,"verified_whole_sha256":digest}
