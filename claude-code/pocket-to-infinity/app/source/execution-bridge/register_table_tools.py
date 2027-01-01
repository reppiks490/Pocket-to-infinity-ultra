from pocket_executor import Route
from table_tools import parse,render,chunk
from contrast_sheet import sheet
def obj(p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
T={'type':'string','maxLength':8000};S={'type':'string','maxLength':1000};R={'type':'array','minItems':1,'maxItems':20,'items':S}
rows={'type':'array','maxItems':100,'items':R}
M={'doc.markdown_table_parse':(parse,obj({'text':T})),'doc.markdown_table_render':(render,obj({'header':R,'alignment':{'type':'array','maxItems':20,'items':{'enum':['default','left','right','center']}},'rows':rows})),'text.paragraph_chunks':(chunk,obj({'text':T,'max_chars':{'type':'integer','minimum':32,'maximum':1000}}))}
M['design.text_contrast_sheet']=(sheet,obj({'foregrounds':{'type':'array','minItems':1,'maxItems':6,'items':{'type':'string','pattern':'^#[0-9a-fA-F]{6}$'}},'backgrounds':{'type':'array','minItems':1,'maxItems':6,'items':{'type':'string','pattern':'^#[0-9a-fA-F]{6}$'}}}))
def routes():
 def check(f,a):f(a);return a
 return {k:Route(k,'original deterministic local method','local_compute',lambda a,http,f=f:f(a),lambda a,f=f:check(f,a),input_schema=s) for k,(f,s) in M.items()}
