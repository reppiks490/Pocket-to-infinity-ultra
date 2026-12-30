"""Narrow local task recipes. Never dispatch based only on matching fields."""
import re
from lab_core import TOOLS

# Positive intent, with the actual local binding as the only authority.
RULES=[
 (r"\b(?:calculate (?:a |the |my |these )?(?:sheet|cells|spreadsheet|formulas)|evaluate (?:these |my )?(?:formulas|cells)|spreadsheet totals)\b","sheet.calculate"),
 (r"\b(?:formula dependencies|cell dependencies)\b","sheet.dependencies"),
 (r"\b(?:goal seek|goal-seek)\b","sheet.goal_seek"),
 (r"\b(?:spreadsheet scenarios|what[- ]if scenarios)\b","sheet.scenarios"),
 (r"\b(?:shift roster|schedule shifts)\b","solver.shift_roster"),
 (r"\b(?:assign time slots|schedule (?:the )?time slots)\b","solver.time_slots"),
 (r"\b(?:palette audit|check (?:the |my )?(?:color |colour )?palette)\b","palette.audit"),
 (r"\b(?:parse css colou?rs?)\b","palette.parse_css"),
 (r"\b(?:ciede2000|delta e 2000)\b","palette.delta_e_2000"),
 (r"\b(?:read|inspect|trace|vectori[sz]e|convert) (?:this |the |my )?(?:png|image|bitmap)\b","raster.png_read"),
 (r"\b(?:image quanti[sz]ation|reduce (?:the |my )?(?:image |pixel )?colou?rs)\b","raster.quantize"),
 (r"\b(?:excel|xlsx)\b","doc.xlsx_create"),
 (r"\b(?:docx|word (?:document|report|file|brief))\b","doc.docx_create"),
 (r"\bpdf\b","doc.pdf_create"),
 (r"\b(?:ods|opendocument spreadsheet)\b","doc.ods_create"),
 (r"\b(?:bibtex|bib file)\b","exchange.bibtex"),
 (r"\b(?:csl json|csl-json)\b","exchange.csl_json"),
 (r"\b(?:flashcards?|flash cards?)\b","study.flashcards"),
 (r"\b(?:slide deck|html slides)\b","doc.slide_deck"),
 (r"\b(?:pptx|powerpoint|editable slides)\b","doc.pptx_create"),
 (r"\b(?:word processor|odt)\b","doc.odt_create"),
 (r"\b(?:markdown table)\b","doc.markdown_table"),
 (r"\b(?:extract|find|list|read) (?:the )?markdown (?:sections|headings|outline)\b","doc.markdown_outline"),
 (r"\b(?:export|extract|inspect|review|list|find) (?:the )?markdown tasks\b","doc.markdown_tasks"),
 (r"\b(?:gtfs stop[_ ]times|gtfs schedule|gtfs csv)\b","transit.gtfs_times"),
 (r"\b(?:earliest arrival|fastest (?:train|bus|transit))\b","transit.earliest"),
 (r"\b(?:latest departure|arrive by)\b","transit.latest_departure"),
 (r"\b(?:missed connection|trip cancellation|transit disruption)s?\b","transit.cancellations"),
 (r"\b(?:hillshade|shaded relief)\b","terrain.hillshade_png"),
 (r"\b(?:3d (?:terrain|relief)|terrain (?:mesh|obj))\b","terrain.relief_obj"),
 (r"\b(?:contour map|contour svg|elevation (?:map|drawing))\b","terrain.contour_svg"),
 (r"\b(?:cut and fill|earthwork volume)\b","terrain.cut_fill"),
 (r"\b(?:slope and aspect|terrain slope)\b","terrain.slope_aspect"),
 (r"\b(?:viewshed|terrain visibility)\b","terrain.viewshed"),
 (r"\b(?:star chart|finder chart|sky chart|star map)\b","sky.finder_chart"),
 (r"\b(?:sunrise|sunset|daylight hours|twilight)\b","sky.daylight"),
 (r"\b(?:moonrise|moonset)\b","sky.moon_windows"),
 (r"\b(?:lunar phases?|moon phases?)\b","sky.lunar_phases"),
 (r"\b(?:sun position|solar altitude)\b","sky.sun_position"),
 (r"\b(?:moon position|lunar altitude)\b","sky.moon_position"),
 (r"\b(?:golden hour|blue hour|photo schedule)\b","sky.photo_schedule"),
 (r"\b(?:to utm|utm coordinates)\b","mapping.utm"),
 (r"\b(?:from utm|utm to (?:lat|gps))\b","mapping.from_utm"),
 (r"\b(?:voronoi|thiessen polygons)\b","mapping.voronoi"),
 (r"\b(?:polygon cent(?:er|re) label|polygon label)\b","mapping.label_point"),
 (r"\b(?:spatial join|points in polygons)\b","mapping.spatial_join"),
 (r"\b(?:nest (?:the )?(?:parts|rectangles)|cut list)\b","layout.nest"),
 (r"\b(?:cutting (?:map|diagram|plan)|sheet layout)\b","layout.sheet_svg"),
 (r"\b(?:cutting dxf|export dxf)\b","layout.dxf"),
 (r"\b(?:carton (?:illustration|diagram)|packing diagram)\b","layout.cargo_svg"),
 (r"\b(?:pack (?:my |these |the )?(?:carton|boxes)|bin packing)\b","layout.cargo"),
 (r"\b(?:loan (?:payment |amortization )?schedule|amortization table)\b","finance.loan_schedule"),
 (r"\b(?:cash runway|burn rate)\b","finance.cash_runway"),
 (r"\bbreak[ -]?even\b","finance.break_even"),
 (r"\b(?:time weighted return)\b","finance.time_weighted"),
 (r"\b(?:solve (?:a )?quadratic|quadratic roots)\b","numerics.quadratic_roots"),
 (r"\b(?:contingency heatmap|heatmap)\b","plot.heatmap"),
 (r"\b(?:histogram)\b","plot.histogram"),
 (r"\b(?:gantt chart|project gantt)\b","plot.gantt"),
 (r"\b(?:donut|doughnut) chart\b","plot.donut"),
 (r"\b(?:treemap)\b","plot.treemap"),
 (r"\b(?:waterfall chart)\b","plot.waterfall"),
 (r"\b(?:box ?plot)\b","plot.boxplot"),
 (r"\b(?:study maze|printable maze)\b","study.maze"),
 (r"\b(?:word search (?:puzzle|worksheet))\b","study.word_search"),
 (r"\b(?:exam target|grade target|grade needed)\b","study.grade_target"),
 (r"\b(?:word budget|compress (?:the |my |this )?(?:note|text|passage|article|document)s?)\b","knowledge.compress"),
 (r"\b(?:focused digest|query[- ]focused summary|summari[sz]e (?:these |my )?(?:documents|sources))\b","knowledge.focused_digest"),
 (r"\b(?:textrank|summari[sz]e (?:the |this |my )?(?:article|text|passage))\b","knowledge.textrank"),
 (r"\blexrank\b","knowledge.lexrank"),
 (r"\b(?:verify|check) (?:the |these |my )?(?:passage )?citations\b","knowledge.verify_citations"),
 (r"\b(?:keyword graph|co[- ]occurrence network)\b","knowledge.keyword_graph"),
 (r"\b(?:rouge scores?|evaluate (?:the )?summary)\b","knowledge.rouge"),
 (r"\b(?:flatten json|flatten (?:a |the |this )?json (?:tree|object))\b","tree.flatten"),
 (r"\b(?:unflatten json|restore json tree)\b","tree.unflatten"),
 (r"\b(?:json diff|compare (?:two )?json (?:objects|trees|documents))\b","tree.diff"),
 (r"\b(?:json three[- ]way merge|three[- ]way json merge)\b","tree.merge_three_way"),
 (r"\b(?:redact json)\b","tree.redact"),
 (r"\b(?:standalone (?:python )?(?:app|tool|zipapp)|pyz file)\b","rea.tool_bundle"),
 (r"\b(?:source zip|source archive|download (?:the )?(?:pinned )?source)\b","rea.source_zip"),
 (r"\b(?:source inventory|software bill of materials|cyclonedx|source sbom)\b","rea.inventory_bom"),
 (r"\b(?:search (?:the )?(?:pinned|archived) (?:files|source)|code search)\b","rea.code_search"),
 (r"\b(?:symbol index|index (?:the )?source)\b","rea.source_index"),
 (r"\b(?:epub|ebook)\b","doc.epub_create"),
 (r"\b(?:ics|icalendar)\b","doc.ics_events"),
 (r"\b(?:reorder point|replenishment trigger)\b","stock.reorder_point"),
 (r"\b(?:economic order quantity|eoq)\b","stock.eoq"),
 (r"\b(?:dbscan|density clustering)\b","learn.dbscan"),
 (r"\b(?:k[ -]?means|cluster (?:these |my )?(?:data |sample )?points)\b","learn.kmeans"),
 (r"\bridg[e] regression\b","learn.ridge"),
 (r"\blogistic regression\b","learn.logistic"),
 (r"\bnaive bayes\b","learn.naive_bayes"),
 (r"\b(?:knn|k nearest neighbou?rs)\b","learn.knn"),
 (r"\b(?:bm25|search (?:these |my )?(?:notes|passages|documents))\b","retrieve.bm25"),
 (r"\b(?:compress|summari[sz]e) (?:these |my )?sentences\b","retrieve.summarize"),
 (r"\b(?:python imports?|import statements?)\b","source.python_imports"),
 (r"\b(?:source code|implementation) (?:of|for) (?:a |the )?(?:local |pocket )?tool\b","rea.source"),
 (r"\b(?:repo audit|repository audit|pinned repository)\b","rea.repository"),
 (r"\b(?:adobe swatch|ase file)\b","palette.ase"),
 (r"\b(?:adjusted rand|adjusted rand index)\b","ml.adjusted_rand"),
 (r"\b(?:url slug|slugify)\b","publishing.slug"),
]
FILE_GOAL=re.compile(r"\b(?:make|generate|export|build|save|prepare|convert|turn|write|produce|create|as|to|into|render|get|give|need|want|download|provide|send me)\b")
DOCUMENT=("doc.","study.","exchange.","palette.","publishing.")


def compose_local(plan,args,mentioned,selector):
    goal=plan.goal
    explicit=next(iter(mentioned),None)
    if "office" in args:
        from local_office import compose_office
        compose_office(plan,args,explicit)
        return True
    if explicit:
        if explicit not in TOOLS:
            return False
        if not selector and re.search(r"\b(?:pyz|standalone|zipapp)\b",goal):
            if args:
                plan.missing("a single tool name for standalone export")
                return True
            candidates=["rea.tool_bundle"]
            args={"route":explicit}
        elif not selector and re.search(r"\b(?:show|read|view|get|give me|export|download) (?:me )?(?:the )?(?:python )?(?:source|implementation|module)\b",goal):
            if args:
                plan.missing("a single tool name for source inspection")
                return True
            candidates=["rea.export_module" if re.search(r"\b(?:download|export|module)\b",goal) else "rea.source"]
            args={"route":explicit}
        else:
            candidates=[explicit]
    elif selector:
        return False
    else:
        from local_analytics import compose_analytics
        if compose_analytics(plan,args):
            return True
        candidates=[route for pattern,route in RULES if re.search(pattern,goal)]
        if not candidates:
            return False
        if set(candidates)=={"doc.pptx_create","doc.slide_deck"} and "html" not in goal:
            candidates=["doc.pptx_create"]
        if set(candidates)=={"mapping.utm","mapping.from_utm"} and "from utm" in goal:
            candidates=["mapping.from_utm"]
        if len(candidates)>1:
            if set(candidates)=={"source.python_imports","doc.xlsx_create"}:
                candidates=["doc.xlsx_create"]
            else:
                plan.missing("one output format or a named workflow")
                return True
        if candidates[0].startswith(("doc.","exchange.","study.")) and not FILE_GOAL.search(goal) and candidates[0] not in ("doc.markdown_tasks","doc.markdown_outline","study.grade_target"):
            return False
    route=candidates[0]
    # The earlier text-only report request produced a reviewed draft. Retain it
    # until the caller supplies a title for a deliverable document.
    if not explicit and route in ("doc.pdf_create","doc.docx_create") and set(args)=={"text"}:
        return False
    if route not in TOOLS or route not in plan.executor.routes:
        plan.out["recovery"].append("This local binding is unavailable in the current installation.")
        return True
    domain=("document" if route.startswith(DOCUMENT) else "research" if route.startswith("retrieve.") else
            "software" if route.startswith(("source.","rea.","build.")) else "data")
    plan.out["domains"]=[domain]
    data=dict(args)
    def link(step,key):
        return {"$ref":step,"path":"/"+key}
    if not explicit:
        if route=="raster.png_read" and re.search(r"\b(?:trace|vectori[sz]e|convert)\b.*\bsvg\b|\bsvg\b.*\b(?:trace|vectori[sz]e|convert)\b",goal):
            if not isinstance(data.get("data"),str):
                plan.missing("a PNG image file")
                return True
            read=plan.add("raster.png_read",{"data":data["data"],"matte":data.get("matte","#FFFFFF"),"max_pixels":data.get("max_pixels",2400)},"image")
            count_match=re.search(r"\b(256|16|8|4|2)[ -]colou?rs?\b",goal)
            count=int(count_match.group(1)) if count_match else 8
            quantized=plan.add("raster.quantize",{"colors":link(read,"colors"),"count":count,"dither":"none"},"quantize")
            data={"pixels":link(quantized,"pixels"),"palette":link(quantized,"palette"),"scale":16}
            route="art.trace_svg"
        if route=="knowledge.compress" and "budget" not in data:
            m=re.search(r"\b(\d{1,4})[- ]words?\b",goal)
            if m:
                data["budget"]=int(m.group(1))
        if route in ("rea.source_zip","rea.source_index","rea.repository") and "repo" not in data:
            repos=re.findall(r"(?<![\w./])([\w-]+/[\w.-]+)(?![\w./])",goal)
            if len(repos)==1:
                data["repo"]=repos[0].rstrip(".")
        if route=="plot.histogram" and "bins" not in data:
            m=re.search(r"\b(\d{1,3})[- ]bins?\b",goal)
            if m:
                data["bins"]=int(m.group(1))
        if route in ("layout.sheet_svg","layout.dxf","layout.cargo_svg") and "placements" not in data:
            box=route=="layout.cargo_svg"
            size,parts=("carton","boxes") if box else ("sheet","parts")
            first="layout.cargo" if box else "layout.nest"
            if not {size,parts}.issubset(data) or set(data)-set(TOOLS[first].schema["properties"]):
                plan.missing("valid "+size+" and "+parts+" for "+first)
                return True
            ident=plan.add(first,data,"pack")
            data={size:data[size],"placements":link(ident,"placements")}
        if route in ("doc.xlsx_create","doc.ods_create","doc.markdown_table") and "csv" in data:
            if set(data)-{"csv","sheet"}:
                plan.missing("CSV text and optionally an Excel sheet name only")
                return True
            ident=plan.add("data.csv_parse",{"text":data.pop("csv")},"table")
            data.update(headers=link(ident,"columns"),rows=link(ident,"rows"))
            plan.out["domains"].insert(0,"data")
        elif route=="doc.xlsx_create" and "code" in data and "import" in goal:
            ident=plan.add("source.python_imports",{"code":data.pop("code")},"parse")
            data.update(headers=link(ident,"columns"),rows=link(ident,"imports"))
            plan.out["domains"].insert(0,"software")
        elif route in ("doc.docx_create","doc.pdf_create"):
            if "sentences" in data and re.search(r"\b(?:brief|summary|summari[sz]e)\b",goal) and "paragraphs" not in data:
                ident=plan.add("retrieve.summarize",{"sentences":data.pop("sentences"),"k":data.pop("k",2)},"extract")
                data["paragraphs"]=[link(ident,"summary")]
            if isinstance(data.get("text"),str) and "paragraphs" not in data:
                data["paragraphs"]=[p for p in data.pop("text").splitlines() if p.strip()]
        elif route=="transit.gtfs_times" and set(data)=={"csv"}:
            data={"text":data["csv"]}
        elif route=="stock.reorder_point" and "values" in data:
            if data.keys() & {"daily_mean","daily_sd"}:
                plan.missing("raw demand or daily summary, choose one")
                return True
            ident=plan.add("math.summary",{"values":data.pop("values")},"daily")
            data.update(daily_mean=link(ident,"mean"),daily_sd=link(ident,"population_stddev"))
        elif route=="palette.ase" and "stops" in data and "colors" not in data:
            ident=plan.add("palette.gradient",{"stops":data.pop("stops"),"steps":data.pop("steps",9)},"gradient")
            data["colors"]=link(ident,"colors")
        elif route.startswith("learn.") and "points" in data and "x" not in data:
            data["x"]=data.pop("points")
    schema=TOOLS[route].schema
    for field in schema["required"]:
        if field not in data:
            plan.missing(field)
    if set(data)-set(schema["properties"]):
        plan.missing("only supported fields for "+route+" ("+", ".join(schema["properties"])+")")
    if not plan.out["missing_inputs"]:
        plan.add(route,data)
    return True
