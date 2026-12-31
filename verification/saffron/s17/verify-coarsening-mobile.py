import hashlib,json,platform
from pathlib import Path
p=Path(__file__).with_name("template.html")
s=p.read_text()
required=["*{box-sizing:border-box}","main{max-width:80rem;margin:auto;padding:1rem}","textarea{width:100%","button{min-height:44px","button:focus-visible,textarea:focus-visible,[tabindex]:focus-visible","outline:3px solid","outline-offset:3px",".actions{display:flex;flex-wrap:wrap",".scroll{overflow-x:auto;max-width:100%}","white-space:nowrap","@media(max-width:36rem){main{padding:.6rem}button{width:100%}section,form{padding:.75rem}}",'tabindex="0"','aria-live="polite"','for="request"']
for x in required: assert x in s,x
rows=[]
for width in (320,375,768):
    for rem in (16,32):
        # Assumption: em/rem CSS media-query boundary follows initial setting.
        narrow=width<=36*rem
        main_pad=(.6 if narrow else 1)*rem
        section_pad=(.75 if narrow else 1)*rem
        available=width-2*main_pad-2*section_pad-2
        rows.append({"width":width,"assumed_rem":rem,"mobile_rule":narrow,"form_content_width":round(available,3),"full_width_buttons":narrow,"button_min_css_px":44,"expected_horizontal_scroll_owner":"preview region, not guaranteed page width"})
assert rows[0]["mobile_rule"] and not rows[4]["mobile_rule"] and rows[5]["mobile_rule"]
assert all(r["form_content_width"]>0 for r in rows)
print(json.dumps(dict(source_commit="bf769bf7c35030866ecb4b83dafa7834d1ab763e",source_path="portable_alpha_quarry/v2/aq15/coarsening_ui/template.html",source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),python=platform.python_version(),checks=required,conditional_layout=rows,negative_control="768px at 32px initial rem cannot use 16px breakpoint assumption",limitations="Static expected layout only, no computed bounds or rendering. Button width outside narrow rule, keyboard tab order, actual scroll/focus visibility, touch target spacing and text zoom not measured; reduced-motion not present in stylesheet, no animation seen. CSS media query rem assumes initial font setting, not author-set root font. Template only (not running generated app)."),indent=2))
