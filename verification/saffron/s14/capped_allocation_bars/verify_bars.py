"""Source geometry only: verify width against independent rational interval."""
import hashlib,json,random,re
from pathlib import Path
from fractions import Fraction as F
p=Path(__file__).with_name('render_allocation.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='077d849b46c15cc37c2b622e131ec01cf6d5101d32f99fa85446153b1a74b8d0'
from render_allocation import bar
rng=random.Random(44114)
cases=[(0,0),(0,1),(1,1),(1,10**12),(None,1)]
for i in range(500):
 c=rng.randint(1,10**12);cases.append((rng.randint(0,c),c))
tiny=0;maxwidth=0;rows=[]
for n,c in cases:
 h=bar(n,c,'actual')
 if n is None:assert 'Not observed' in h and 'width:' not in h;continue
 width=re.search(r'width:([\d.]+)%',h);bp=int(re.search(r'data-bp="(\d+)"',h)[1]);assert F(width[1])*100==bp
 ratio=F(n,c) if c else F(0);assert F(bp,10000)<=ratio<F(bp+1,10000);assert 0<=bp<=10000
 maxwidth=max(maxwidth,bp);tiny+=int(n>0 and bp==0);rows.append(bp)
assert tiny>=1 and maxwidth==10000
# Deliberately wrong 1% width for 1 of 3 would disagree by >1 basis point.
assert not F(100,10000)<=F(1,3)<F(101,10000)
print(json.dumps(dict(cases=len(cases),geometry_checked=len(rows),missing_no_width=1,tiny_nonzero_floor_to_zero=tiny,full_width_basis_points=maxwidth,wrong_width_detected=True,source_only=True,actual_browser='NOT_RUN'),sort_keys=True,indent=2))
