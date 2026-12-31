import json,hashlib,sys
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from quantity_identity import audit
cases=[]
with localcontext() as ctx:
 ctx.prec=80
 for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
  for sign in [1,-1]:
   # Two six-decimal operands produce 12 decimal places. Test micro-unit tie +/- one picounit.
   quantities=[str(D(sign)*D('0.000001'))]*4
   prices=['0.499999','0.500000','0.500001','0.500000']
   products=[D(q)*D(p) for q,p in zip(quantities,prices)]
   quant=lambda x:x.quantize(D('.000001'),rounding=rounding)
   fmt=lambda x:format(abs(x) if not x else x,'.6f')
   expected_rows=[fmt(quant(x)) for x in products]
   args=dict(rows=[dict(key=['synthetic-item'],unit='pieces',quantity=q,unit_price=p,amount=a) for q,p,a in zip(quantities,prices,expected_rows)],rounding=mode,amount_scale=6,value_unit='credits')
   r=audit(args);g=r['groups'][0]
   expected=dict(status='pass',rows=expected_rows,quantity_total=fmt(sum(map(D,quantities))),rounded_row_total=fmt(sum(quant(x) for x in products)),rounded_aggregate=fmt(quant(sum(products))),rounding_scope_delta=fmt(quant(sum(products))-sum(quant(x) for x in products)))
   actual=dict(status=r['status'],rows=[x['expected_amount'] for x in r['rows']],quantity_total=g['quantity_total'],rounded_row_total=g['expected_amount_total'],rounded_aggregate=g['rounded_aggregate_product'],rounding_scope_delta=g['rounding_scope_delta'])
   cases.append(dict(id=f'{mode}-sign-{sign}',args=args,expected=expected,actual=actual,pass_=expected==actual))
 wrong=cases[0]['actual']['rounded_aggregate'];assert wrong!=cases[0]['actual']['rounded_row_total'] # wrong aggregate-only billing of fictional units
 args=dict(rows=[dict(key=['x'],unit='pieces',quantity='0.000001',unit_price='0.500000',amount='0.000001')],rounding='half_even',amount_scale=5,value_unit='credits')
 try:audit(args);actual='accepted'
 except ValueError:actual='refused'
 cases.append(dict(id='declared-amount-finer-than-scale',args=args,expected='refused',actual=actual,pass_=actual=='refused'))
print(json.dumps(dict(target_commit='1f60ff080e8b5f41d3ca15b52eddca382c2dec83',target_sha256=hashlib.sha256(Path('quantity_identity.py').read_bytes()).hexdigest(),python=sys.version,scope='fictional arithmetic only, no spreadsheet application, finance, or arbitrary formula evaluation',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
