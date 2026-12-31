import fractions,itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("integer_apportion.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
n=0
for w in itertools.product(range(3),repeat=3):
    if not sum(w):continue
    for total in range(5):
        q=[fractions.Fraction(total*x,sum(w)) for x in w]
        # Enumerate feasible integer allocation for three buckets, minimize total absolute deviation,
        # then lexicographically prefer earlier indices among equal-error optima.
        opts=[(a,b,total-a-b) for a in range(total+1) for b in range(total-a+1)]
        chosen=min(opts,key=lambda z:(sum(abs(x-y) for x,y in zip(z,q)),tuple(-x for x in z)))
        r=call({"units":total,"weights":list(w)});assert r.returncode==0
        v=json.loads(r.stdout);assert v["allocations"]==list(chosen),(w,total,v,chosen)
        assert sum(v["allocations"])==total;n+=1
for units,w,expected in [(10**9,[10**9,10**9,10**9],[333333334,333333333,333333333]),(9,[0,2,1],[0,6,3])]:
    assert json.loads(call({"units":units,"weights":w}).stdout)["allocations"]==expected;n+=1
bad=[{"units":-1,"weights":[1]},{"units":True,"weights":[1]},{"units":1,"weights":[0]},{"units":1,"weights":[1.0]},{"units":1,"weights":[-1,2]},{"units":1,"weights":[]},{"units":10**9+1,"weights":[1]},{"units":1,"weights":[1]*129}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
