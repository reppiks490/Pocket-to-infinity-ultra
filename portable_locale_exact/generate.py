"""Independent Decimal oracle and known wrong-grouping tests on fictional values."""
from decimal import Decimal as D,localcontext,ROUND_HALF_UP
import json,random,re,sys
rng=random.Random(551);out=[]
symbols={'en-US':('.',',','%'),'de-DE':(',','.','\u00a0%'),'fr-FR':(',','\u202f','\u00a0%'),'hi-IN':('.',',','%')}
def canon(x):
 if x==0:return '0'
 s=format(x,'f');return s.rstrip('0').rstrip('.') if '.' in s else s
def format_known(x,locale,p,groups):
 dec,sep,_=symbols[locale]
 # Decimal rounds independently; Python grouping uses "," then explicit Indian pattern.
 s=format(abs(x),f',.{p}f' if groups and locale!='hi-IN' else f'.{p}f')
 whole,_,f=s.partition('.')
 if groups and locale=='hi-IN' and len(whole)>3:
  leading,end=whole[:-3],whole[-3:]
  lead=re.sub(r'(?<=\d)(?=(?:\d{2})+$)',',',leading)
  whole=lead+','+end
 else:whole=whole.replace(',',sep)
 return ('-' if x<0 else '')+whole+(dec+f if p else '')
def add(route,args,result):
 out.append(dict(route=route,arguments=args,status='EXECUTED' if result is not None else 'REFUSED',result=result))
with localcontext() as ctx:
 ctx.prec=80
 for i in range(420):
  loc=list(symbols)[i%4];p=i%9;groups=i%3!=0;style='percent' if i%2 else 'decimal';v=('-' if i%5==0 else '')+str(rng.randrange(0,10**(1+i%24)))+'.'+str(rng.randrange(10**(1+i%12))).zfill(1+i%12)
  n=D(v)*(100 if style=='percent' else 1);q=n.quantize(D(1).scaleb(-p),rounding=ROUND_HALF_UP);txt=format_known(q,loc,p,groups)+(symbols[loc][2] if style=='percent' else '')
  add('locale.decimal_format',dict(value=v,locale=loc,style=style,places=p,grouping=groups),dict(formatted=txt,rounded_value=canon(q/(100 if style=='percent' else 1)),rounding='half_away_from_zero',locale=loc,style=style))
  # The parse oracle is the independently formatted Decimal, including rounding loss.
  add('locale.decimal_parse',dict(text=txt,locale=loc,style=style),dict(value=canon(q/(100 if style=='percent' else 1)),grouped=symbols[loc][1] in txt,locale=loc,style=style))
 for i in range(420):
  loc=list(symbols)[i%4];p=i%9;system='IEC' if i%2 else 'SI';base=D(1024 if system=='IEC' else 1000);units=['B','KiB','MiB','GiB','TiB','PiB','EiB','ZiB','YiB'] if system=='IEC' else ['B','kB','MB','GB','TB','PB','EB','ZB','YB'];n=rng.randrange(0,10**(1+i%24))
  if i%7==0:n=int(base**(i%8))-1
  # Pick highest legal scale by checking all candidates, unlike implementation loop.
  j=max(k for k in range(len(units)) if k==0 or D(n)>=base**k)
  q=(D(n)/base**j).quantize(D(1).scaleb(-p),rounding=ROUND_HALF_UP)
  if q>=base and j+1<len(units):j+=1;q=(D(n)/base**j).quantize(D(1).scaleb(-p),rounding=ROUND_HALF_UP)
  add('locale.byte_size',dict(bytes=str(n),locale=loc,system=system,places=p),dict(formatted=format_known(q,loc,p,True)+' '+units[j],unit=units[j],scaled_value=canon(q),bytes_exact=str(n),system=system))
 for v,p,want in [('9.995',2,'10.00'),('-9.995',2,'-10.00'),('-0.004',2,'0.00'),('0',0,'0'),('999999999999999999999999.999999999999',0,'1,000,000,000,000,000,000,000,000')]:
  q=D(v).quantize(D(1).scaleb(-p),rounding=ROUND_HALF_UP)
  add('locale.decimal_format',dict(value=v,locale='en-US',style='decimal',places=p,grouping=True),dict(formatted=want,rounded_value=canon(q),rounding='half_away_from_zero',locale='en-US',style='decimal'))
 # Carry across the maximum integer length for percent; parse the generated output.
 v='999999999999999999999999.999999999999';q=(D(v)*100).quantize(D(1),rounding=ROUND_HALF_UP)
 txt='100,000,000,000,000,000,000,000,000%'
 add('locale.decimal_format',dict(value=v,locale='en-US',style='percent',places=0,grouping=True),dict(formatted=txt,rounded_value=canon(q/100),rounding='half_away_from_zero',locale='en-US',style='percent'))
 add('locale.decimal_parse',dict(text=txt,locale='en-US',style='percent'),dict(value=canon(q/100),grouped=True,locale='en-US',style='percent'))
 for txt,loc,style in [('1,23','en-US','decimal'),('1,234.5','de-DE','decimal'),('12,345,678','hi-IN','decimal'),('01','en-US','decimal'),('1 234,50','fr-FR','decimal'),('50%','de-DE','percent'),('50\u00a0%','en-US','percent'),('1e3','en-US','decimal'),('3.','en-US','decimal'),('1,234\n','en-US','decimal'),('١٢','en-US','decimal'),('', 'en-US','decimal')]:
  add('locale.decimal_parse',dict(text=txt,locale=loc,style=style),None)
 for value,loc,style,p,g in [('01','en-US','decimal',2,True),('1e3','en-US','decimal',2,True),('1\n','en-US','decimal',2,True),('1','es-ES','decimal',2,True),('1','en-US','money',2,True),('1','en-US','decimal',9,True),('1','en-US','decimal',2,1),('1','en-US','decimal',True,False)]:
  add('locale.decimal_format',dict(value=value,locale=loc,style=style,places=p,grouping=g),None)
 for n,loc,system,p in [('-1','en-US','IEC',2),('1.5','en-US','SI',2),('01','en-US','SI',2),('9'*25,'en-US','IEC',2),('1','en-US','foo',2),('1','en-US','SI',True)]:
  add('locale.byte_size',dict(bytes=n,locale=loc,system=system,places=p),None)
 for route in ['locale.decimal_format','locale.decimal_parse','locale.byte_size']:add(route,{},None)
json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,allow_nan=False)
