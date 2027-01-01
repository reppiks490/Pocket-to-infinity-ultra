"""Exact bounded rational arithmetic, with canonical string results."""
from fractions import Fraction
from w14_data_audit import fields,integer
def read(a):
 fields(a,['values']);v=a['values']
 if not isinstance(v,list) or not 1<=len(v)<=30:raise ValueError('rational values')
 out=[]
 for pair in v:
  if not isinstance(pair,list) or len(pair)!=2:raise ValueError('pair')
  out.append(Fraction(integer(pair[0],-1000000000,1000000000),integer(pair[1],1,1000000000)))
 return out
def show(f):return {'numerator':str(f.numerator),'denominator':str(f.denominator)}
def rational_sum(a):
 v=read(a);return {'count':len(v),'sum':show(sum(v,Fraction(0))),'scope':'EXACT_REDUCED_RATIONAL_NO_FLOAT'}
def rational_order(a):
 v=read(a);order=sorted(range(len(v)),key=lambda i:(v[i],i));groups=[]
 for i in order:
  if not groups or v[i]!=v[groups[-1]['indices'][0]]:groups.append({'value':show(v[i]),'indices':[i]})
  else:groups[-1]['indices'].append(i)
 return {'count':len(v),'ascending_indices':order,'equal_groups':groups,'scope':'EXACT_RATIONAL_SORT_STABLE_INPUT_ORDER'}
