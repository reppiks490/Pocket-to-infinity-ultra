from pocket_executor import Route,Refused
from w6_document_ops import OPS as A
from w6_document_views import OPS as B
from w6_heatmap import heatmap
from w6_stacked import stacked
from w9_document_tools import section,heading_audit,line_context
from w17_local_trace import trace,events
from w16_markdown_audits import reference_audit,footnote_audit,image_inventory
from w32_rational import rational_sum,rational_order
from w28_exact_decimal import sum_exact,rounding_audit
from w23_integer_tables import crossfoot,allocate
from w14_data_audit import sequence_grid_audit,running_balance_audit
from w13_document_tools import whitespace_audit,list_inventory
from w12_document_tools import line_deduplicate,line_length_audit,blockquotes
T={'type':'string','maxLength':8000}
L={'type':'string','maxLength':32000}
N={'type':'integer','minimum':0,'maximum':100}
def obj(p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def arr(x,lo,hi):return {'type':'array','items':x,'minItems':lo,'maxItems':hi}
I={"type":"integer","minimum":-1000000000,"maximum":1000000000}
P={"type":"integer","minimum":1,"maximum":1000000000}
LIMIT_SCHEMA={"type":"integer","minimum":1,"maximum":100}
DEC={"type":"string","maxLength":17,"pattern":r"^-?(?:0|[1-9][0-9]{0,8})(?:[.][0-9]{1,6})?$"}
M={
 "math.rational_sum_exact":("Sum bounded rational numbers exactly with a reduced fraction",rational_sum,obj({"values":arr({"type":"array","prefixItems":[I,P],"items":False,"minItems":2,"maxItems":2},1,30)})),
 "math.rational_order":("Sort exact rational numbers and group equal values by original index",rational_order,obj({"values":arr({"type":"array","prefixItems":[I,P],"items":False,"minItems":2,"maxItems":2},1,30)})),
 "math.decimal_sum_exact":("Sum bounded decimal strings exactly at largest input scale",sum_exact,obj({"values":arr(DEC,1,1000)})),
 "math.decimal_rounding_audit":("Audit reported decimal rounding by an explicit mode and scale",rounding_audit,obj({"values":arr(DEC,1,1000),"reported":arr({**DEC,"maxLength":18,"pattern":DEC["pattern"].replace("{0,8}","{0,9}")},1,1000),"scale":{"type":"integer","minimum":0,"maximum":6},"mode":{"enum":["half_even","half_away","toward_zero"]},"limit":{"type":"integer","minimum":1,"maximum":100}})),
 "data.crossfoot_audit":("Verify exact row, column and grand totals of a signed integer matrix",crossfoot,obj({"matrix":arr(arr(I,1,20),1,20),"reported_rows":arr({"type":"integer","minimum":-20000000000,"maximum":20000000000},1,20),"reported_columns":arr({"type":"integer","minimum":-20000000000,"maximum":20000000000},1,20),"reported_grand":{"type":"integer","minimum":-400000000000,"maximum":400000000000}})),
 "data.largest_remainder_allocate":("Apportion whole units by integer weights with stable largest remainder ties",allocate,obj({"total":{"type":"integer","minimum":0,"maximum":1000000},"weights":arr({"type":"integer","minimum":0,"maximum":1000000},1,100)})),
 "mcp.protocol_trace_audit":("Audit only caller-sanitized MCP protocol event envelopes",trace,obj({"messages":arr({"type":"object"},1,300),"complete_window":{"type":"boolean"}})),
 "noca.task_event_audit":("Audit only caller-sanitized task event metadata",events,obj({"events":arr({"type":"object"},1,300),"complete_window":{"type":"boolean"}})),
 "doc.markdown_reference_audit":("Audit explicit Markdown reference definitions and uses",reference_audit,obj({"text":L,"limit":LIMIT_SCHEMA})),
 "doc.markdown_footnote_audit":("Audit explicit Markdown footnote definitions and uses",footnote_audit,obj({"text":L,"limit":LIMIT_SCHEMA})),
 "doc.markdown_image_inventory":("Inventory inline image targets and missing alt text without fetching",image_inventory,obj({"text":L,"limit":LIMIT_SCHEMA})),
 "data.sequence_grid_audit":("Audit ordered integer observations against a fixed grid",sequence_grid_audit,obj({"values":arr(I,1,1000),"origin":I,"step":P,"limit":LIMIT_SCHEMA})),
 "data.running_balance_audit":("Check reported running balances against exact integer movements",running_balance_audit,obj({"opening":I,"movements":arr(I,1,1000),"reported":arr(I,1,1000),"limit":LIMIT_SCHEMA})),
 "text.whitespace_audit":("Audit tabs, trailing whitespace and line endings",whitespace_audit,obj({"text":L,"limit":{"type":"integer","minimum":1,"maximum":100}})),
 "doc.markdown_list_inventory":("Inventory explicit top-level list markers outside fences",list_inventory,obj({"text":L,"limit":{"type":"integer","minimum":1,"maximum":100}})),
 'text.line_deduplicate':('Keep first exact occurrence of each line',line_deduplicate,obj({'text':L})),
 'text.line_length_audit':('Audit Unicode line lengths',line_length_audit,obj({'text':L,'max_length':{'type':'integer','minimum':1,'maximum':4000},'limit':{'type':'integer','minimum':1,'maximum':100}})),
 'doc.markdown_blockquote_inventory':('Inventory explicit Markdown blockquote runs',blockquotes,obj({'text':L})),
'doc.markdown_section_extract':('Extract exact ATX Markdown section',section,obj({'text':L,'heading_line':{'type':'integer','minimum':1,'maximum':32001}})),
'doc.markdown_heading_audit':('Audit ATX heading level gaps and empty headings',heading_audit,obj({'text':L})),
 'text.line_context':('Merge literal match context windows',line_context,obj({'text':L,'needle':{'type':'string','minLength':1,'maxLength':120},'radius':{'type':'integer','minimum':0,'maximum':5},'limit':{'type':'integer','minimum':1,'maximum':50}})),
'text.line_diff':('Exact line difference',A['text.line_diff'],obj({'before':T,'after':T})),
'text.word_frequency':('ASCII word frequency',A['text.word_frequency'],obj({'text':T,'limit':{'type':'integer','minimum':1,'maximum':100}})),
'doc.markdown_checklist':('Markdown checklist outside fences',A['doc.markdown_checklist'],obj({'text':T})),
'doc.markdown_fence_inventory':('Markdown fence boundary inventory',B['doc.markdown_fence_inventory'],obj({'text':L})),
'text.line_extract':('Extract ordered source line ranges',B['text.line_extract'],obj({'text':L,'ranges':arr(arr({'type':'integer','minimum':1,'maximum':32001},2,2),1,20)})),
'design.heatmap':('Editable integer heatmap SVG',heatmap,obj({'title':{'type':'string','maxLength':20},'rows':arr({'type':'string','maxLength':20},1,12),'columns':arr({'type':'string','maxLength':20},1,10),'values':arr(arr(N,1,10),1,12)})),
'design.stacked_progress':('Editable stacked percent progress chart',stacked,obj({'labels':arr({'type':'string','maxLength':11},1,8),'series':arr({'type':'string','maxLength':11},1,4),'values':arr(arr(N,1,4),1,8)}))
}
def checked(f,a):
 try:f(a)
 except (ValueError,TypeError,UnicodeError):raise Refused('Invalid bounded input') from None
 return a
def routes():
 return {k:Route(desc,'original deterministic local implementation','local_compute',lambda a,http,f=f:f(a),lambda a,f=f:checked(f,a),input_schema=s) for k,(desc,f,s) in M.items()}
