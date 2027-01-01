"""Finite candidate compatibility with unknown positions and residue conflicts."""
import sys,json
from finite_period import parse,load,periods,F
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if type(d) is not dict or set(d)!={'positions','periods'} or type(d['positions']) is not list or not 2<=len(d['positions'])<=128:raise ValueError('sequence schema')
    raw=d['positions'];p=periods(raw,d['periods']);counts=dict.fromkeys(STATES,0);a=[];records=[]
    for i,r in enumerate(raw):
        if type(r) is not dict or set(r)-{'value'}:raise ValueError('position schema')
        x=r.get('value');v=None
        if 'value' not in r:s='absent'
        elif x is None:s='null'
        elif isinstance(x,str) and not x.strip():s='blank'
        else:
            try:v=parse(x);s='observed'
            except ValueError:s='invalid'
        a.append(v);counts[s]+=1;records.append(dict(index=i,present='value' in r,raw=x,state=s,value=str(v) if v is not None else None))
    n=len(a);obs=counts['observed'];complete=obs==n;out=[]
    for k in p:
        direct=[i for i in range(k,n) if a[i] is not None and a[i-k] is not None];m=[i for i in direct if a[i]!=a[i-k]]
        groups={}
        for i,v in enumerate(a):
            if v is not None:groups.setdefault(i%k,[]).append((i,v))
        witnesses=[]
        for residue,members in sorted(groups.items()):
            first,v=members[0];conflict=next((i for i,w in members if w!=v),None)
            if conflict is not None:witnesses.append(dict(residue=residue,first=first,conflict=conflict))
        status='disproven' if witnesses else 'verified' if complete else 'compatible_with_observations' if obs else 'unobserved'
        out.append(dict(period=k,declared_direct_pairs=n-k,known_direct_pairs=len(direct),direct_matches=len(direct)-len(m),direct_mismatches=len(m),direct_mismatch_indices=m,direct_coverage=str(F(len(direct),n-k)),observed_residues=len(groups),declared_residues=k,conflicting_residues=[w['residue'] for w in witnesses],witnesses=witnesses,status=status,full_compatible=False if witnesses else True if complete else None,whole_repeats=False if witnesses else (n%k==0) if complete else None,complete_blocks=n//k,remainder=n%k))
    return dict(positions=n,observed_count=obs,coverage=str(F(obs,n)),complete=complete,counts=counts,records=records,candidates=out,least_verified_tested=min((x['period'] for x in out if x['status']=='verified'),default=None),least_not_disproven_tested=min((x['period'] for x in out if x['status'] in ('verified','compatible_with_observations')),default=None),scope='Finite abstract positions only. Equal residue classes must agree; direct observed pairs alone can miss transitive contradictions through gaps. No unknown values filled or inferred. Incomplete consistency is not verification; no extrapolation, signal, time, physical, prediction or financial use.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
