"""Exact, bounded string-based number formatting for four explicitly supported conventions.
No system locale, network, arbitrary formatting patterns, or external dependencies.
"""
import re
LOCALES={'en-US':('.',',',3,'%'),'de-DE':(',','.',3,'\u00a0%'),'fr-FR':(',','\u202f',3,'\u00a0%'),'hi-IN':('.',',',2,'%')}
DECIMAL=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?\Z',re.ASCII)
DIGITS=re.compile(r'(?:0|[1-9][0-9]*)\Z',re.ASCII)
def need(test):
 if not test:raise ValueError('Invalid exact locale number')
def fields(a,keys):
 need(type(a) is dict and set(a)==set(keys))
def options(a):
 loc=a['locale'];style=a['style']
 need(type(loc) is str and loc in LOCALES and type(style) is str and style in ('decimal','percent'))
 return LOCALES[loc],style
def places(a):
 p=a['places'];need(type(p) is int and 0<=p<=8);return p
def canonical(m,s,negative):
 raw=str(m).rjust(s+1,'0')
 if s:raw=(raw[:-s]+'.'+raw[-s:]).rstrip('0').rstrip('.')
 return ('-' if m and negative else '')+raw
def group_digits(d,sep,secondary):
 if len(d)<=3:return d
 out=[d[-3:]];d=d[:-3]
 while d:out.append(d[-secondary:]);d=d[:-secondary]
 return sep.join(reversed(out))
def rounded(n,den,p):
 q,r=divmod(n*10**p,den);return q+int(r*2>=den)
def render(m,p,negative,loc,grouped):
 decimal,separator,secondary,_=loc
 raw=str(m).rjust(p+1,'0');whole=raw[:-p] if p else raw;fraction=raw[-p:] if p else ''
 whole=group_digits(whole,separator,secondary) if grouped else whole
 return ('-' if m and negative else '')+whole+(decimal+fraction if p else '')
def format_decimal(a):
 fields(a,('value','locale','style','places','grouping'))
 loc,style=options(a);p=places(a);v=a['value'];g=a['grouping']
 need(type(v) is str and DECIMAL.fullmatch(v) is not None and type(g) is bool)
 negative=v.startswith('-');whole,_,frac=v.lstrip('-').partition('.')
 m=int(whole+frac);den=10**len(frac);factor=100 if style=='percent' else 1
 q=rounded(m*factor,den,p)
 return {'formatted':render(q,p,negative,loc,g)+(loc[3] if style=='percent' else ''),'rounded_value':canonical(q,p+(2 if style=='percent' else 0),negative),'rounding':'half_away_from_zero','locale':a['locale'],'style':style}
def parse_decimal(a):
 fields(a,('text','locale','style'));loc,style=options(a);v=a['text']
 need(type(v) is str and 1<=len(v)<=96)
 decimal,separator,secondary,pct=loc
 if style=='percent':need(v.endswith(pct));v=v[:-len(pct)]
 negative=v.startswith('-');v=v[1:] if negative else v
 parts=v.split(decimal);need(len(parts)<=2)
 whole=parts[0];frac=parts[1] if len(parts)==2 else ''
 digits=whole.replace(separator,'')
 need(DIGITS.fullmatch(digits) is not None and len(digits)<=27 and (len(parts)==1 or re.fullmatch('[0-9]{1,12}',frac) is not None))
 need(whole==digits or whole==group_digits(digits,separator,secondary))
 return {'value':canonical(int(digits+frac),len(frac)+(2 if style=='percent' else 0),negative),'grouped':whole!=digits,'locale':a['locale'],'style':style}
def byte_size(a):
 fields(a,('bytes','locale','system','places'));p=places(a)
 n=a['bytes'];loc=a['locale'];sys=a['system']
 need(type(n) is str and DIGITS.fullmatch(n) is not None and len(n)<=24 and type(loc) is str and loc in LOCALES and type(sys) is str and sys in ('SI','IEC'))
 base=1000 if sys=='SI' else 1024;units=('B','kB','MB','GB','TB','PB','EB','ZB','YB') if sys=='SI' else ('B','KiB','MiB','GiB','TiB','PiB','EiB','ZiB','YiB')
 n=int(n);i=0
 while i+1<len(units) and n>=base**(i+1):i+=1
 q=rounded(n,base**i,p)
 if q>=base*10**p and i+1<len(units):i+=1;q=rounded(n,base**i,p)
 return {'formatted':render(q,p,False,LOCALES[loc],True)+' '+units[i],'unit':units[i],'scaled_value':canonical(q,p,False),'bytes_exact':a['bytes'],'system':sys}
OPERATIONS={'locale.decimal_format':format_decimal,'locale.decimal_parse':parse_decimal,'locale.byte_size':byte_size}
