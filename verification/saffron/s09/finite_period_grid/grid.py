"""Independent literal max complete zero sequence candidate table."""
import csv,io,json,hashlib
from pathlib import Path
from finite_period_csv import export,read_rows,FIELDS
def main():
 d={'positions':[{'value':'0'}]*128,'periods':list(range(1,65))}
 keys=('kind','field','detail','index','present','raw','state','value','period','declared_direct_pairs','known_direct_pairs','direct_matches','direct_mismatches','direct_mismatch_indices','direct_coverage','observed_residues','declared_residues','conflicting_residues','witnesses','status','full_compatible','whole_repeats','complete_blocks','remainder')
 meta=[('positions',128),('observed_count',128),('coverage','1'),('complete',True),('least_verified_tested',1),('least_not_disproven_tested',1),('scope','Finite abstract positions only. Equal residue classes must agree; direct observed pairs alone can miss transitive contradictions through gaps. No unknown values filled or inferred. Incomplete consistency is not verification; no extrapolation, signal, time, physical, prediction or financial use.')]
 r=[dict(kind='summary',field=k,detail=v) for k,v in meta]
 r.extend(dict(kind='state',state=s,detail=128 if s=='observed' else 0) for s in ('absent','null','blank','invalid','observed'))
 r.extend(dict(kind='position',index=i,present=True,raw='0',state='observed',value='0') for i in range(128))
 for k in range(1,65):
    r.append(dict(kind='candidate',period=k,declared_direct_pairs=128-k,known_direct_pairs=128-k,direct_matches=128-k,direct_mismatches=0,direct_mismatch_indices=[],direct_coverage='1',observed_residues=k,declared_residues=k,conflicting_residues=[],witnesses=[],status='verified',full_compatible=True,whole_repeats=128%k==0,complete_blocks=128//k,remainder=128%k))
 raw=export(d);g=list(csv.reader(io.StringIO(raw,newline=''),strict=True));assert tuple(g[0])==keys==FIELDS
 target=[[json.dumps(x.get(k),ensure_ascii=True,separators=(',',':'),sort_keys=True) for k in keys] for x in r]
 assert len(target)==204 and g[1:]==target and len(read_rows(raw))==204
 wrong=[x[:] for x in target];wrong[-2][keys.index('whole_repeats')]='true';assert wrong!=g[1:]
 refused=0
 for s in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
    try:read_rows(s)
    except ValueError:refused+=1
 assert refused==3
 return dict(rows=204,columns=24,exact_cells=4896,shape_refusals=3,wrong_whole_repeat_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('finite_period_csv.py').read_bytes()).hexdigest(),scope='Independent literal maximum finite compatibility grid, abstract only; no Office/native host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
