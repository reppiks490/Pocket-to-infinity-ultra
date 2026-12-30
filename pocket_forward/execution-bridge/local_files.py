"""Plan typed on-device imports. No route is inferred from the file extension alone."""
import re
from local_packs import specify


def link(step, path):
    return {"$ref":step, "path":"/"+path}


def _choice(plan, patterns, read=True):
    matched = [target for target, pattern in patterns.items() if re.search(pattern, plan.goal)]
    if len(matched)==1:
        return matched[0]
    if read and not matched and re.search(r"\b(read|inspect|open|preview|show|view|list)\b",plan.goal):
        return "read"
    plan.missing("one supported output from the file actions")
    return None


def _table(plan, source, route):
    plan.add(route, {"headers":link(source,"headers"),"rows":link(source,"rows")}, "export")


def _track_or_agenda(plan, kind, text):
    is_track = kind=="gpx"
    plan.out["domains"]=["data"] if is_track else ["project"]
    actions = {
        "map_svg":r"\b(map|route drawing|route svg|(?:draw|plot) (?:my |the |this )?(?:hike|trail|ride|route|path|track))\b",
        "profile_svg":r"\b(?:(?:elevation|altitude) (?:profile|chart|graph|plot)|(?:plot|graph|chart) (?:the )?(?:climbs|altitude|elevation))\b",
        "stats":r"\b(distance|statistics|stats|speed|ascent|summary|summarize|how far|mileage)\b", "quality":r"\b(quality|gaps|jumps)\b",
        "geojson":r"\bgeojson\b", "splits":r"\bsplits?\b", "simplify":r"\bsimplif(?:y|ied)\b",
        "trim_ends":r"\b(?:trim ends|trim endpoints|hide endpoints|trim track ends)\b"
    } if is_track else {
        "conflicts":r"\b(conflicts?|overlaps?|overlapping|clash(?:es)?|double.book(?:ings?|ed))\b",
        "resolve":r"\b(best schedule|resolve|optimal schedule)\b",
        "free_windows":r"\b(free (?:time|slots?|windows?)|available (?:time|slots?|windows?)|open slots?|availability|when am i (?:free|available)|gaps between meetings)\b",
        "freebusy_ics":r"\b(freebusy|vfreebusy|free/busy|busy times only)\b",
        "workload":r"\b(workload|meeting hours|time spent)\b",
        "print":r"\b(print(?:able)?|html|agenda report)\b"
    }
    actions.update(csv=r"\bcsv\b", xlsx=r"\b(excel|xlsx)\b", pack=r"\b(pack|bundle|zip)\b")
    goal=plan.goal
    if "resolve" in actions and re.search(actions["resolve"],goal):
        actions.pop("conflicts")
    if "freebusy_ics" in actions and re.search(r"\b(?:without|omit|hide) (?:event |meeting )?(?:titles|names|details)\b",goal):
        actions.pop("free_windows")
        actions["freebusy_ics"]+=r"|\bavailability\b"
    if is_track and re.search(actions["profile_svg"],goal) and "over distance" in goal:
        actions.pop("stats")
    if re.search(r"\b(pdf|docx|jpeg|png|email|book|invite|move|cancel|edit|reschedule|delete|update)\b",goal):
        plan.missing("a read-only calendar or track action from the menu")
        return
    action=_choice(plan,actions)
    if not action:
        return
    prefix,field=("track.","segments") if is_track else ("agenda.","events")
    if not is_track:
        plan.out["findings"].append("Times are UTC. Timed events need a Z suffix. Recurring events require an expanded export.")
    source=plan.add(prefix+kind+"_read",{"text":text},"source")
    data={field:link(source,field)}
    if action=="read":
        return
    if action=="pack":
        if not plan.local_delivery:
            plan.missing("Ask Pocket or the local CLI for a ZIP bundle")
            return
        targets = ({"stats":"summary.json","quality":"quality.json","geojson":"track.geojson","map_svg":"map.svg"}
                   if is_track else {"conflicts":"conflicts.json","resolve":"selection.json","workload":"workload.json",
                                     "print":"agenda.html"})
        for name in targets:
            plan.add(prefix+name,data,name)
        specify(plan,"Pocket-Trip" if is_track else "Pocket-Agenda",targets)
        return
    if action in ("csv","xlsx"):
        table=plan.add(prefix+"table",data,"table")
        _table(plan,table,"doc.delimited_file" if action=="csv" else "doc.xlsx_create")
        return
    if action=="free_windows":
        minutes=re.search(r"\b(\d+)[ -](?:minute|min)s?\b",goal)
        if minutes:
            data["minutes"]=int(minutes[1])
        constraints=re.sub(r"\b(?:when am i|between (?:my )?(?:appointments|meetings))\b","",goal)
        if (re.search(r"\d:\d|\b(?:hours?|am|pm|tomorrow|today|between|weekends?|weekdays?|(?:mon|tues|wednes|thurs|fri|satur|sun)days?|after|before|night|morning|afternoon|evening)\b",constraints)
                or re.search(r"\d",re.sub(r"\b\d+[ -](?:minute|min)s?\b","",constraints))):
            plan.missing("explicit first_day, last_day, opens, closes and minutes via agenda.free_windows")
            return
        plan.out["findings"].append("Search covers 09:00–17:00 UTC each day in the calendar, for at least "+
                                    str(data.get("minutes",30))+" minutes.")
    if action in ("simplify","trim_ends"):
        tolerance=re.search(r"\b(\d+(?:\.\d+)?)\s*(m|metres?|meters?|km|miles?)\b",goal)
        if not tolerance and re.search(r"\d",goal):
            plan.missing("a distance in metres, km or miles")
            return
        if tolerance:
            metres=float(tolerance[1])*(1000 if tolerance[2]=="km" else 1609.344 if tolerance[2].startswith("mile") else 1)
            data["tolerance_m" if action=="simplify" else "radius_m"]=metres
        if action=="trim_ends":
            plan.out["findings"].append("Filtered GPX retains locations outside the endpoint zones. Full receipts and requests may include original points.")
        simplified=plan.add("track."+action,data,"edited")
        plan.add("track.gpx_write",{"segments":link(simplified,"segments")},"export")
        return
    if action=="splits":
        distance=re.search(r"\b(\d+(?:\.\d+)?)\s*(km|m|mile[s]?)\b",goal)
        if distance:
            data["interval_m"]=float(distance[1])*(1000 if distance[2]=="km" else 1 if distance[2]=="m" else 1609.344)
    plan.add(prefix+action,data,"result")


def _image(plan, args):
    goal=plan.goal
    plan.out["domains"]=["data","document"]
    if set(args)-{"png","matte","max_pixels","count"} or type(args["png"]) is not str:
        plan.missing("PNG data and optional matte, max_pixels or color count")
        return
    pack=re.search(r"\b(?:pack|zip|bundle)\b",goal)
    vector=re.search(r"\b(?:trace|vectori[sz]e|svg)\b",goal)
    indexed=re.search(r"\b(?:indexed|reduce|quanti[sz]e|posterize)\b",goal)
    colors=re.search(r"\b(\d+)[ -]colou?rs?\b",goal)
    count=args.get("count",int(colors[1]) if colors else 8)
    if (not (pack or vector or indexed or re.search(r"\b(?:read|inspect|preview|show)\b",goal))
            or re.search(r"\b(?:jpeg|jpg|pdf|webp|gif|crop|rotate)\b",goal)
            or type(count) is not int or not 1<=count<=64 or colors and int(colors[1])!=count):
        plan.missing("a PNG action and 1 to 64 colors for indexed PNG or SVG")
        return
    data={"data":args["png"],"matte":args.get("matte","#FFFFFF"),"max_pixels":args.get("max_pixels",2400)}
    image=plan.add("raster.png_read",data,"image")
    if not (vector or indexed or pack):
        return
    palette=plan.add("raster.quantize",{"colors":link(image,"colors"),"count":count,"dither":"none"},"indexed")
    if vector or pack:
        plan.add("art.trace_svg",{"pixels":link(palette,"pixels"),"palette":link(palette,"palette"),"scale":16},"trace")
    if pack:
        if not plan.local_delivery:
            plan.missing("Ask Pocket or the local CLI for a ZIP bundle")
            return
        specify(plan,"Pocket-Image",{"indexed":"indexed.png","trace":"trace.svg","image":"sampled-colors.json"})


def insight_action(goal):
    options={"report":r"\b(?:(?:analyst|analysis|interactive|quality|insights?) report|audit (?:this |my |a )?(?:messy )?(?:sheet|spreadsheet|csv))\b",
             "profile":r"\b(?:profile (?:this |my |the )?(?:csv|sheet|spreadsheet|data|table)|data profile)\b",
             "exceptions":r"\b(?:csv exceptions?|flagged rows?|problem rows?|data issues?|(?:unusual|strange|suspect) (?:entries|rows|values))\b",
             "associations":r"\b(?:rank correlations?|correlations|associations)\b",
             "pack":r"\b(?:analysis|data|csv|insights?) (?:pack|bundle|zip)\b"}
    matches=[key for key,rx in options.items() if re.search(rx,goal)]
    if matches and (len(matches)>1 or re.search(r"\b(?:pdf|pptx|docx|pearson|kendall|filter|group by)\b",goal)):
        return "ambiguous"
    return next(iter(matches),None)


def analytics(plan, action, text, sheet=None):
    if action=="ambiguous":
        plan.missing("a single supported analysis action")
        return
    if action!="pack":
        plan.add("insights.csv_"+action,{"text":text},"analysis")
        return
    if not plan.local_delivery:
        plan.missing("Ask Pocket or the local CLI for a ZIP bundle")
        return
    for op in ("profile","exceptions","report"):
        plan.add("insights.csv_"+op,{"text":text},op)
    if sheet is None:
        parsed=plan.add("data.csv_parse",{"text":text},"parsed")
        plan.add("doc.xlsx_create",{"headers":link(parsed,"columns"),"rows":link(parsed,"rows")},"excel")
    else:
        _table(plan,sheet,"doc.xlsx_create")
    specify(plan,"Pocket-Analysis",{"report":"report.html","profile":"profile.json",
            "exceptions":"exceptions.json","excel" if sheet is None else "export":"values.xlsx"})


def compose_file(plan,args):
    from local_studio import compose_studio
    if compose_studio(plan,args):
        return True
    goal=plan.goal
    kinds=args.keys() & {"png","gpx","ics"}
    if kinds:
        kind=next(iter(kinds))
        if len(kinds)>1 or (kind!="png" and set(args)!={kind}):
            plan.missing("one compatible file at a time")
        elif kind=="png":
            _image(plan,args)
        else:
            _track_or_agenda(plan,kind,args[kind])
        return True
    if set(args)=={"csv"}:
        action=insight_action(goal)
        if action:
            plan.out["domains"]=["data","document"]
            analytics(plan,action,args["csv"])
            return True
    if "data" in args and re.search(r"\bpng\b",goal) and isinstance(args["data"],str):
        _image(plan,{("png" if k=="data" else k):v for k,v in args.items()})
        return True
    return False
