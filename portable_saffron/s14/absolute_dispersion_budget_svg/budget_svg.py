"""Passive chart of actual fixed receipt sizes and worksheet units."""
from budget_report import source
import html
def render():
    c,x=source();limit=250000;max_bytes=max(max(v['original_bytes'],v['compact_bytes']) for v in c.values());W=440
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 530" role="img" aria-labelledby="title desc">','<title id="title">Fixed dispersion receipt and workbook capacity evidence</title>','<desc id="desc">Actual synthetic isolated before and after bytes and workbook part literal units. Exact labels, separate scales. No host cap claim.</desc>','<rect width="680" height="530" fill="#F8FAFC"/>','<g font-family="sans-serif" font-size="14" fill="#172033">']
    def label(x,y,t):out.append(f'<text x="{x}" y="{y}">{html.escape(str(t))}</text>')
    def bar(y,v,scale,color,tag):
        width=v*W//scale;out.append(f'<g data-value="{v}" data-scale="{scale}" data-label="{tag}"><rect x="16" y="{y}" width="{W}" height="17" fill="#FFFFFF" stroke="#475569"/>')
        if width:out.append(f'<rect x="16" y="{y}" width="{width}" height="17" fill="{color}"/>')
        label(465,y+13,f'{v:,}');out.append('</g>')
    label(16,22,'Receipt bytes — same scale for all fixed fixtures')
    for i,k in enumerate(('complete','sparse','none')):
        v=c[k];y=36+i*78;label(16,y+12,k+' original / single-copy');bar(y+18,v['original_bytes'],max_bytes,'#334155',k+' original');bar(y+39,v['compact_bytes'],max_bytes,'#115E59',k+' single-copy')
    label(16,278,'Worksheet UTF-16 units — part budget 250,000')
    for i,k in enumerate(('complete','sparse')):
        v=x[k];y=292+i*80;label(16,y+12,k+' parts '+str(v['parts']));bar(y+18,v['part_units'][0],limit,'#115E59',k+' part1');bar(y+39,v['part_units'][1],limit,'#115E59',k+' part2')
    label(16,480,'Old row-only workbook refused both fixed inputs; corrected parts above.')
    label(16,507,'Source: exact isolated evidence; no actual Excel or installed host claim.')
    out.append('</g></svg>');return '\n'.join(out)+'\n'
if __name__=='__main__':print(render(),end='')
