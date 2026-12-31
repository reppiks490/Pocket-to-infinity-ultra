import json,sys,hashlib
from decimal import Decimal as D,ROUND_HALF_EVEN,ROUND_HALF_UP
from pathlib import Path
from locale_number_ops import format_decimal,parse_decimal,byte_size
cases=[]
for id,value,locale,display,canonical in [
 ('negative-half-away-percent','-0.00005','en-US','-0.01%','-0.0001'),
 ('negative-just-below-half','-0.000049999999','de-DE','0,00\u00a0%','0'),
 ('positive-half-away-percent','0.00005','fr-FR','0,01\u00a0%','0.0001'),
 ('positive-just-above-half','0.000050000001','hi-IN','0.01%','0.0001')]:
 args=dict(value=value,locale=locale,style='percent',places=2,grouping=True)
 r=format_decimal(args);p=parse_decimal(dict(text=r['formatted'],locale=locale,style='percent'))
 expected=dict(formatted=display,rounded_value=canonical,parsed=canonical)
 actual=dict(formatted=r['formatted'],rounded_value=r['rounded_value'],parsed=p['value'])
 # Independent decimal oracle quantizes scaled magnitude at exactly 2 decimal places.
 d=(D(value)*100).quantize(D('0.01'),rounding=ROUND_HALF_UP)/100
 assert d==D(canonical)
 cases.append(dict(id=id,args=args,expected=expected,actual=actual,pass_=expected==actual))
for id,n,system,places,text,unit,scaled in [
 ('si-before-promotion','999499','SI',0,'999 kB','kB','999'),
 ('si-promotion-half','999500','SI',0,'1 MB','MB','1'),
 ('si-2dp-before','999994','SI',2,'999.99 kB','kB','999.99'),
 ('si-2dp-promote','999995','SI',2,'1.00 MB','MB','1'),
 ('iec-before-promotion','1048063','IEC',0,'1,023 KiB','KiB','1023'),
 ('iec-promotion-half','1048064','IEC',0,'1 MiB','MiB','1'),
 ('iec-2dp-before','1048570','IEC',2,'1,023.99 KiB','KiB','1023.99'),
 ('iec-2dp-promote','1048571','IEC',2,'1.00 MiB','MiB','1')]:
 args=dict(bytes=n,locale='en-US',system=system,places=places);r=byte_size(args)
 expected=dict(formatted=text,unit=unit,scaled_value=scaled,bytes_exact=n)
 actual={k:r[k] for k in expected}
 base=D(1000 if system=='SI' else 1024);scale=base**(2 if unit in ('MB','MiB') else 1)
 assert (D(n)/scale).quantize(D(1).scaleb(-places),rounding=ROUND_HALF_UP)==D(scaled)
 cases.append(dict(id=id,args=args,expected=expected,actual=actual,pass_=expected==actual))
assert (D('0.00005')*100).quantize(D('0.01'),rounding=ROUND_HALF_EVEN)==0 # wrong tie mode for this contract
assert D('999500')<D(1000000) # threshold-only scaling would not promote
print(json.dumps(dict(target_commit='b5a2ec877391b710e84a3487b6f91e3673b2d107',target_sha256=hashlib.sha256(Path('locale_number_ops.py').read_bytes()).hexdigest(),python=sys.version,scope='exact signed percent ties, negative zero and byte size round-driven unit promotion; no new native route',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
