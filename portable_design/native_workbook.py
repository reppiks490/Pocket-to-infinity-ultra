"""Bounded typed workbook generation through installed XlsxWriter."""
from io import BytesIO
from math import isfinite
import re
import xlsxwriter

def validate_rows(rows):
 if not isinstance(rows,list) or not 1<=len(rows)<=1000:raise ValueError('rows')
 if not isinstance(rows[0],list) or not 1<=len(rows[0])<=40:raise ValueError('columns')
 width=len(rows[0])
 if len(rows)*width>10000:raise ValueError('cells')
 total_text=0
 for row in rows:
  if not isinstance(row,list) or len(row)!=width:raise ValueError('rectangular rows required')
  for v in row:
   if v is None or type(v) is bool:continue
   if type(v) is str and len(v)<=2000 and all((ord(c)>=32 and not 0xd800<=ord(c)<=0xdfff) or c in '\t\n\r' for c in v):
    total_text+=len(v);continue
   if type(v) in (int,float) and abs(v)<=1e15 and isfinite(v):continue
   raise ValueError('unsupported cell')
 return width,len(rows)*width,total_text

def workbook(rows):
 return workbook_sheets([{'name':'Data','rows':rows}])

def workbook_sheets(sheets):
 if type(sheets) is not list or not 1<=len(sheets)<=8:raise ValueError('sheets')
 names=set();cells=text=0
 for sheet in sheets:
  if type(sheet) is not dict or set(sheet)!={'name','rows'}:raise ValueError('sheet')
  name=sheet['name']
  if type(name) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,30}',name) or name.casefold() in names or name.casefold()=='history':raise ValueError('sheet name')
  names.add(name.casefold());_,c,t=validate_rows(sheet['rows']);cells+=c;text+=t
 if cells>10000 or text>400000:raise ValueError('workbook budget')
 output=BytesIO()
 with xlsxwriter.Workbook(output,{'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False,'strings_to_numbers':False}) as book:
  header=book.add_format({'bold':True,'bg_color':'#E4EEF7','text_wrap':True})
  for sheet in sheets:
   rows=sheet['rows'];width=len(rows[0]);work=book.add_worksheet(sheet['name'])
   for y,row in enumerate(rows):
    for x,v in enumerate(row):
     fmt=header if y==0 else None
     if v is None:work.write_blank(y,x,None,fmt)
     elif type(v)is str:work.write_string(y,x,v,fmt)
     elif type(v)is bool:work.write_boolean(y,x,v,fmt)
     else:work.write_number(y,x,v,fmt)
   work.freeze_panes(1,0);work.set_column(0,width-1,20)
   if len(rows)>1:work.autofilter(0,0,len(rows)-1,width-1)
 return output.getvalue()
