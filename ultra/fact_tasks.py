"""Closed natural-language selectors for versioned facts and numeric trends."""
from fractions import Fraction
import re

from .local import facts
from .local.contracts import Refused, fields

CONSTANTS = (
    ("speed of light","speed of light in vacuum"),("electron rest mass","electron mass"),
    ("gravitational constant","Newtonian constant of gravitation"),
    ("newtonian constant of gravitation","Newtonian constant of gravitation"),
    ("electron mass","electron mass"),("proton mass","proton mass"),
    ("neutron mass","neutron mass"),("elementary charge","elementary charge"),
    ("reduced planck constant","reduced Planck constant"),("planck constant","Planck constant"),
    ("avogadro constant","Avogadro constant"),("boltzmann constant","Boltzmann constant"),
    ("fine structure constant","fine-structure constant"),("molar gas constant","molar gas constant"),
    ("bohr radius","Bohr radius"),("rydberg constant","Rydberg constant"),("faraday constant","Faraday constant")
)
MONTHS="january february march april may june july august september october november december".split()


def require(flag,message):
    if not flag:
        raise Refused(message)


def months(goal):
    pattern=r"\b(\d{4}-\d\d)\b|\b("+"|".join(MONTHS)+r") +(\d{4})\b"
    return [iso or f"{year}-{MONTHS.index(month)+1:02d}" for iso,month,year in re.findall(pattern,goal)]


def infer(goal):
    """Only enter a workflow when the question and all required entities resolve."""
    years=[int(year) for year in re.findall(r"\b(?:19|20)\d\d\b",goal)]
    normalized=re.sub(r"['’]s\b","",goal.replace("-"," "))
    selected=[]
    for term,name in CONSTANTS:
        if re.search(r"\b"+term+r"\b",normalized):
            selected.append(name)
            normalized=normalized.replace(term,"")
    cost=bool(re.search(r"\b(?:cpi|purchasing power|inflation|worth|dollars?)\b",goal))
    pop=bool(re.search(r"\b(?:populations?|inhabitants|residents?)\b",goal))
    gas=bool(re.search(r"\b(?:co2|co₂|carbon dioxide|mauna loa)\b",goal))
    require(sum((cost,pop,gas,len(selected)))==1,
            "Choose one supported subject. Try population, US CPI, Mauna Loa CO2 or a named physical constant.")
    if selected:
        require(set(years)<={2018,2022},"The constants are available for 2018 and 2022.")
        require(not re.search(r"\b(?:energy|ratio|squared|equivalent|photon|relative|convert|times|divided|calculate|water|glass|air)\b",goal),
                "Ask for a single physical constant or specify the exact CODATA quantity.")
        compare=bool(len(set(years))==2 or re.search(r"\b(?:change[d]?|compare|difference|revision)\b",goal))
        return dict(quantity=selected[0],compare=True) if compare else dict(quantity=selected[0],edition=years[0] if years else 2022)
    if cost:
        when=months(goal)
        amounts=re.findall(r"(?:\$\s*|\busd\s+)([0-9]+(?:\.[0-9]+)?)(?![\d.,]\d)",goal)
        amounts.extend(re.findall(r"(?<![\d.$,])(\d+(?:\.\d+)?)\s+(?:us )?dollars?\b",goal))
        require(not re.search(r"[$]\s*[+-]|\d,\d|canadian|canada|euro|british|australian|mexico|uk\b",goal),
                "Use an unsigned US dollar amount without separators.")
        if len(when)==1 and not amounts and "cpi" in goal:
            return {"month":when[0]}
        require(len(when)==2 and len(amounts)==1 and len(years)==2,
                "Use one USD amount and two months, for example $50 from January 2000 to January 2024.")
        require(not re.search(r"\b(?:back in|before|ago|then versus)\b",goal),"Name source month first and destination month second.")
        return dict(amount=amounts[0],start=when[0],end=when[1])
    if gas:
        require(len(years)==2 and not months(goal) and not re.search(r"\b(?:global|worldwide|monthly|emissions)\b",goal),
                "Specify two complete years from 1975 to 2025 for the Mauna Loa record.")
        return dict(start=years[0],end=years[1])
    require(1<=len(years)<=2 and not months(goal),"Give one or two population years from 2020 through 2024.")
    names=sorted([r["name"] for r in facts.data("census")[0]],key=len,reverse=True)
    place_input=goal
    found=[]
    for name in names:
        pattern=r"\b"+re.escape(name.lower())+r"\b"
        if re.search(pattern,place_input):
            found.append(name)
            place_input=re.sub(pattern," ",place_input)
    remaining=set(re.findall(r"[a-z]+",place_input))-set(
        "a the what was is were are show me give compare chart report bar of and or to from for how many people "
        "population residents inhabitants in at did change between grow growth increase by versus vs estimates "
        "estimate july decline compare populations state states trends during over has s years as percentage percent".split())
    require(found and not remaining,"Use exact state names and years, or provide the places list explicitly.")
    return dict(places=sorted(found,key=lambda x:goal.find(x.lower())),start=years[0],end=years[-1])


def plan(a,goal,add,ref,charts):
    """Called after general permissions and goal screening."""
    require(not re.search(r"\b(?:current|today|now|latest|live|internet|predict|forecast)\b",goal),
            "This workflow uses fixed snapshots only. Specify a historical range.")
    if not a:
        a=infer(goal)
    if "quantity" in a:
        fields(a,["quantity"],["compare","edition"])
        require(not charts and (re.search(r"\b(?:constant|constants|codata|physics|value|compare|physical|revision)\b",goal)
                or any(k in goal.replace("-"," ") for k,_ in CONSTANTS)),"Ask for a named CODATA physical constant.")
        compare=a.get("compare",False)
        require(type(compare) is bool and not (compare and "edition" in a), "Choose a single edition or compare both.")
        if compare:
            add("constant_2018","facts.constant",dict(quantity=a["quantity"],edition=2018))
            add("constant_2022","facts.constant",dict(quantity=a["quantity"],edition=2022))
            add("revision","facts.revision",dict(older=ref("constant_2018","reading",dict),
                                               newer=ref("constant_2022","reading",dict)))
        else:
            add("constant","facts.constant",{k:v for k,v in a.items() if k!="compare"})
    elif "month" in a:
        require(not charts and "cpi" in goal,"Ask for a monthly CPI-U value.")
        add("price","facts.cpi",a)
    elif "amount" in a:
        fields(a,["amount","start","end"])
        require(not charts and re.search(r"\b(?:cpi|inflation|purchasing power|worth|dollars?)\b",goal),
                "Specify equivalent purchasing power in US dollars.")
        facts.amount(a["amount"])
        add("base_price","facts.cpi",dict(month=a["start"]))
        add("target_price","facts.cpi",dict(month=a["end"]))
        add("purchasing_power","facts.purchasing_power",dict(amount=a["amount"],base=ref("base_price","reading",dict),
                                                            target=ref("target_price","reading",dict)))
    elif "places" in a:
        require((not charts or charts==["bar_chart"]) and re.search(r"\b(?:population|populations|residents|inhabitants)\b",goal),
                "Use a state population comparison or grouped bar chart.")
        add("population","facts.population",a)
        add("chart","viz.bar_chart",dict(labels=ref("population","labels",list),values=ref("population","values",list),
                                         title="July 1 population estimates, "+str(a.get("end",2024))))
    elif "points" in a:
        require(not charts and re.search(r"\b(?:fit|slope|trend|regression)\b",goal),"Request a linear trend for the supplied points.")
        add("trend","series.trend",a)
    else:
        require((not charts or charts==["line_chart"]) and re.search(r"\b(?:mauna loa|co2|co₂|carbon dioxide)\b",goal)
                and not re.search(r"\b(?:global|worldwide|emissions|monthly)\b",goal),"Ask for annual Mauna Loa CO2 observations.")
        add("annual","facts.co2_annual",a)
        add("trend","series.trend",dict(points=ref("annual","points",list)))
        add("chart","viz.line_chart",dict(series=ref("annual","series",list),title="Annual mean CO2 at Mauna Loa (ppm)"))


def validate(name,args,out):
    if name=="purchasing_power" and out["status"]=="VALUED":
        value=Fraction(args["amount"])*Fraction(args["target"]["index"])/Fraction(args["base"]["index"])
        return int(value*100+Fraction(1,2))==Fraction(out["adjusted"])*100
    if name=="population":
        return (out["labels"]==[r["place"] for r in out["estimates"]] and
                out["values"]==[r["last"] for r in out["estimates"]] and
                all(r["last"]-r["first"]==r["change"] and r["last"]==r["population"][-1] for r in out["estimates"]))
    if name=="annual":
        return out["series"][0]["points"]==out["points"]==[[row["year"],float(row["mean_ppm"])] for row in out["annual"]]
    return True


def report(outputs,issues,lines,tables,rows):
    sources={}
    for value in outputs.values():
        if isinstance(value.get("source"),dict) and "dataset" in value["source"]:
            src=value["source"]
            sources[src["dataset"]]=src
    for key in ("constant","constant_2018","constant_2022"):
        if key in outputs:
            v=outputs[key]
            if "reading" not in v:
                issues.append("Quantity "+v["status"]+". Try an exact CODATA name. "+", ".join(v["candidates"]))
                continue
            x=v["reading"]
            lines.append(f'{x["quantity"]} ({x["edition"]}) = {x["value"]} {x["unit"] or "dimensionless"}. '
                         f'Standard uncertainty {x["uncertainty"]}. NIST line {x["line"]}.')
            if x["abbreviated"]:
                lines.append("The published digits end with an ellipsis. Additional digits are unavailable in this table.")
    if "revision" in outputs:
        x=outputs["revision"]
        lines.append("2022 minus 2018: "+(x["difference"]+" "+x["unit"] if x["difference"] is not None else x["status"])+".")
        if x["difference"] is None:
            issues.append("Cannot calculate an exact difference for these published values.")
    for key in ("price","base_price","target_price"):
        if key in outputs:
            r=outputs[key]["reading"]
            lines.append(f'US CPI-U for {r["month"]}: {r["index"] or "unavailable"} (BLS line {r["line"]}).')
            if not r["index"]:
                issues.append("The source marks this month unavailable. Choose another month.")
    if "purchasing_power" in outputs:
        x=outputs["purchasing_power"]
        if x["status"]=="VALUED":
            lines.insert(0,f'USD {x["amount"]} in {outputs["base_price"]["reading"]["month"]} corresponds to '
                         f'USD {x["adjusted"]} in {outputs["target_price"]["reading"]["month"]} ({x["percent_change"]}% change).')
            lines.append(x["description"])
    if "population" in outputs:
        x=outputs["population"]
        period = str(x["end"]) if x["start"]==x["end"] else f'{x["start"]} to {x["end"]}'
        lines.append(f'July 1 resident population estimates, {period}, Vintage 2024.')
        if x["missing"]:
            issues.append("Choose exact state names for these entries: "+", ".join(x["missing"]))
        for r in x["estimates"]:
            delta=f', change {r["change"]:+,} ({r["percent_change"]}%)' if x["start"]!=x["end"] else ""
            lines.append(f'{r["place"]}: {r["last"]:,} people{delta}. Census line {r["line"]}.')
        tables["population"]=[["place",*range(x["start"],x["end"]+1),"change","percent","source_line"]]+[
            [r["place"],*r["population"],r["change"],r["percent_change"],r["line"]] for r in x["estimates"]]
    if "annual" in outputs:
        x=outputs["annual"]
        lines.append("Mauna Loa CO2, equal-weight mean of the twelve published monthly averages in each year.")
        for row in (x["annual"][0],x["annual"][-1]):
            lines.append(f'{row["year"]}: {row["mean_ppm"]} ppm (NOAA lines {row["first_line"]}–{row["last_line"]}).')
        rows("annual","year mean_ppm first_line last_line flagged",x["annual"])
        if x["flags"]:
            rows("observations","month flag line",x["flags"])
            lines.append("Source flags retained for "+str(len(x["flags"]))+" months. Review observations.csv.")
            if any(r["flag"]!="interpolated" for r in x["flags"]):
                lines.append("The 2022 eruption caused a temporary observation shift to Maunakea from December 2022 to July 2023.")
            if any(r["flag"]=="interpolated" for r in x["flags"]):
                lines.append("The source contains interpolated months, included in the published monthly series.")
    if "trend" in outputs:
        x=outputs["trend"]
        units=" ppm/year" if "annual" in outputs else " per x unit"
        lines.append(f'{x["samples"]} points. Linear slope {x["slope"]:.6g}{units}, median pair slope {x["median_slope"]:.6g}{units}.')
        lines.append(x["definition"])
        rows("trend","slope median_slope intercept r_squared samples max_abs_residual",[{**x,"r_squared":x["r_squared"] if x["r_squared"] is not None else "undefined"}])
    if sources:
        rows("sources","dataset source url source_sha256 retrieved_utc",sources.values())
        lines.extend(f'{r["source"]} · {r["url"]}' for r in sources.values())
