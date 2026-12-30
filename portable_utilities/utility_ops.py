"""Original offline language and exact-number utilities; no provider or filesystem access."""
import math
import re
import unicodedata
from collections import Counter
from fractions import Fraction
MAX_TEXT=20000
DIGITS='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
WORD=re.compile(r"[^\W_]+(?:['’][^\W_]+)*",re.UNICODE)
def need(ok):
    if not ok:raise ValueError("invalid bounded utility input")
def fields(a,keys):
    need(type(a) is dict and set(a)==set(keys))
def text(v):
    need(type(v) is str and len(v)<=MAX_TEXT and all(not 0xD800<=ord(c)<=0xDFFF for c in v))
    return v
def integer(v,lo,hi):
    need(type(v) is int and lo<=v<=hi)
    return v
def word_count(s):return len(WORD.findall(s))
def reading(a):
    fields(a,('text','words_per_minute'));s=text(a['text']);w=integer(a['words_per_minute'],60,600);n=word_count(s)
    dur=Fraction(n*60,w)
    return {'word_count':n,'words_per_minute':w,'seconds_exact':{'numerator':dur.numerator,'denominator':dur.denominator},'seconds_rounded_up':math.ceil(dur),'estimate_only':True}
def readability(a):
    fields(a,('text',));s=text(a['text']);words=WORD.findall(s)
    # Use explicit sentence-like punctuation chunks; abbreviation/decimal
    # disambiguation and language-specific tokenization are not inferred.
    sentences=sum(bool(WORD.search(part)) for part in re.split(r'[.!?]+',s))
    n=len(words);chars=sum(c.isalnum() for c in s);need(n>0 and sentences>0)
    # Exact rational form of Automated Readability Index coefficients.
    ari=Fraction(471,100)*Fraction(chars,n)+Fraction(1,2)*Fraction(n,sentences)-Fraction(2143,100)
    return {'characters_alnum':chars,'words':n,'sentence_like_chunks':sentences,'ari_exact':{'numerator':ari.numerator,'denominator':ari.denominator},'ari_estimate':round(float(ari),2),'heuristic_only':True}
def unicode_inventory(a):
    fields(a,('text',));s=text(a['text']);need(len(s)<=4096)
    counts=Counter(s);need(len(counts)<=256)
    return {'codepoint_count':len(s),'unique_codepoints':len(counts),'unicode_data_version':unicodedata.unidata_version,'items':[{'codepoint':f'U+{ord(c):04X}','name':unicodedata.name(c,None),'category':unicodedata.category(c),'count':counts[c]} for c in sorted(counts,key=ord)],'normalization_applied':False}
def base_convert(a):
    fields(a,('value','from_base','to_base'));s=a['value'];b=integer(a['from_base'],2,36);to=integer(a['to_base'],2,36)
    need(type(s) is str and 1<=len(s)<=129)
    neg=s.startswith('-');raw=s[1:] if neg else s
    need(1<=len(raw)<=128 and raw.isascii() and all(c in DIGITS[:b] for c in raw.upper()) and (len(raw)==1 or raw[0]!='0'))
    n=int(raw,b);n=-n if neg else n
    need(not (neg and n==0))
    mag=abs(n);parts=[]
    while mag:
        mag,d=divmod(mag,to);parts.append(DIGITS[d])
    out=('-' if n<0 else '')+(''.join(reversed(parts)) if parts else '0')
    return {'from_base':b,'to_base':to,'converted':out,'decimal':str(n)}
SMALL=('zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen')
TENS=('', '', 'twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety')
def under1000(n):
    out=[]
    if n>=100:
        q,n=divmod(n,100);out.extend((SMALL[q],'hundred'))
    if n>=20:
        q,r=divmod(n,10);out.append(TENS[q]+('-'+SMALL[r] if r else ''))
    elif n:out.append(SMALL[n])
    return ' '.join(out)
def english(a):
    fields(a,('integer',));n=integer(a['integer'],-999999999999,999999999999);v=abs(n);out=[]
    for unit,label in ((10**9,'billion'),(10**6,'million'),(1000,'thousand'),(1,'')):
        q,v=divmod(v,unit)
        if q:out.append(under1000(q)+(' '+label if label else ''))
    return {'integer':n,'words':('minus ' if n<0 else '')+(' '.join(out) if out else 'zero'),'convention':'US English cardinal; no and'}
def counts(a):
    fields(a,('n','k'));n=integer(a['n'],0,500);k=integer(a['k'],0,n)
    return {'n':n,'k':k,'combinations_exact':str(math.comb(n,k)),'permutations_exact':str(math.perm(n,k)),'factorial_n_exact':str(math.factorial(n))}
def case_format(a):
    fields(a,('words','style'));w=a['words'];style=a['style']
    need(type(w) is list and 1<=len(w)<=64 and all(type(x) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9]{0,63}',x) for x in w))
    need(style in ('snake','kebab','camel','pascal','title','upper_snake'))
    low=[x.lower() for x in w];cap=[x[0].upper()+x[1:] for x in low]
    out={'snake':'_'.join(low),'kebab':'-'.join(low),'camel':low[0]+''.join(cap[1:]),'pascal':''.join(cap),'title':' '.join(cap),'upper_snake':'_'.join(low).upper()}[style]
    return {'style':style,'formatted':out,'word_count':len(w),'literal_only':True}
OPERATIONS={'text.reading_estimate':reading,'text.ari_readability':readability,'text.unicode_inventory':unicode_inventory,'math.integer_base_convert':base_convert,'math.integer_to_english':english,'math.combinatorics_counts':counts,'text.literal_case_format':case_format}
