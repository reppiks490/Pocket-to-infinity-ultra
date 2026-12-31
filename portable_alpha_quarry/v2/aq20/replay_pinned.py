"""Only rerun two individually pinned and reviewed Alpha-Quarry original test suites."""
import hashlib,io,zipfile,subprocess,sys,json
PIN={
 "AQ06":("1a40763f9ff3703e859fb9ac8dab7f28387e77710e5c7260fcff3069393c49c6","assignment.py","1ee9f3e7a3233642100efcd1eed388a5708b4885529ea28f7ba0e8ab172fa703","test_assignment.py","2243c7e0690e7a44fd9e073e88954fad95754e76f2232c80cbde36dea809cddd"),
 "AQ11":("f70312ff6eea64d40defeacc808a22802f3093df4d3bce425c07f746d911ffa8","controls.py","3d4a65edae0bdc101afd6fc392d5036c41e6010a9dd99d9f66675f2e2233d9ad","test_controls.py","0ab11bff447d7bee4d2ec3ef68a4319bda437d5af8e60a40cc1ea87623be3f3b")}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(c):
    if not c:raise ValueError("pin_or_replay_failed")
def replay(packages):
    result=[]
    for mission,(ziphash,src,sh,tests,th) in PIN.items():
        b=packages[mission];require(len(b)<=20000 and sha(b)==ziphash)
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            source=z.read(src);test=z.read(tests)
        require(sha(source)==sh and sha(test)==th)
        # Only exact known authored tests; neither caller nor manifest chooses executable code.
        code="SOURCE="+repr(source.decode("utf-8"))+"\nexec(compile("+repr(test.decode("utf-8"))+",'reviewed-suite','exec'))"
        p=subprocess.run([sys.executable,"-I","-B","-c",code],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,env={"LANG":"C.UTF-8","HOME":"/tmp"})
        require(p.returncode==0 and b"Ran 7 tests" in p.stderr and b"OK" in p.stderr)
        result.append({"mission":mission,"zip_sha256":ziphash,"source_sha256":sh,"test_sha256":th,"methods":7,"exit":0})
    return result
def from_bundle(data,pin):
    require(len(data)<=4*1024*1024 and sha(data)==pin)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        packs={}
        for m in PIN:
            n="packages/"+m+"-V2-source.zip"
            require(z.namelist().count(n)==1 and z.getinfo(n).file_size<=20000)
            packs[m]=z.read(n)
    return replay(packs)
def main():
    try:
        require(len(sys.argv)==3)
        if sys.argv[1]=="-":b=sys.stdin.buffer.read(4*1024*1024+1)
        else:
            with open(sys.argv[1],"rb") as f:b=f.read(4*1024*1024+1)
        print(json.dumps(from_bundle(b,sys.argv[2]),sort_keys=True));return 0
    except (ValueError,KeyError,OSError,zipfile.BadZipFile,subprocess.TimeoutExpired):
        print('{"error":"replay_refused"}');return 2
if __name__=="__main__":sys.exit(main())
