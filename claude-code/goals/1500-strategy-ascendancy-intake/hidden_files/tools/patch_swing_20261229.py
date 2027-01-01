import json, os
BASE = os.path.expanduser("~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/intake/retail-swing-setups")
LIQ = " Liquidity floor as of prior close: price at least $10 and 20-session average dollar volume at least $10M; point-in-time, delisting-aware universe."
CLOSEFILL = " Signal is known only at the signal close; evaluation must charge close-fill slippage or use next-open as a declared sensitivity, not silently."
OVERLAP = " One position per ticker; no re-trigger until 5 sessions after exit; earliest qualifying episode wins."
STOPBUF = " Protective stops sit 0.1% beyond the reference extreme, trigger on intraday touch, gap-through fills at open, stop-first precedence over targets and close-exits on the same bar."
BORROW = {"details": {"data_manifest": {"access": "licensed; not in hand, no authorized manifest yet",
    "coverage": "liquid US equities, multi-year, point-in-time as of prior close",
    "dataset": "securities-lending borrow availability/fee feed via licensed vendor; vendor product and coverage dates TBD, blocks evaluation of short leg",
    "fields": "ticker, date, borrow_available, borrow_fee_bps"},
    "data_manifest_ref": "dataset: securities-lending borrow availability/fee feed via licensed vendor; vendor product and coverage dates TBD, blocks evaluation of short leg | coverage: liquid US equities, multi-year, point-in-time as of prior close | fields: ticker, date, borrow_available, borrow_fee_bps | access: licensed; not in hand, no authorized manifest yet",
    "evidence_note": "not in hand under an authorized manifest; short leg unevaluable without it",
    "status": "needs_evidence"}, "evidence_class": "unavailable", "name": "borrow_availability"}

def load(s):
    with open(os.path.join(BASE, s + ".json")) as f: return json.load(f)
def save(s, d):
    with open(os.path.join(BASE, s + ".json"), "w") as f:
        json.dump(d, f, indent=2, sort_keys=True); f.write("\n")
def manifest_tbd(d):
    for o in d["required_observations"]:
        dm = o["details"]["data_manifest"]
        if "TBD" not in dm["dataset"]:
            dm["dataset"] += "; vendor product and coverage dates TBD, blocks evaluation"
            o["details"]["data_manifest_ref"] = (f"dataset: {dm['dataset']} | coverage: {dm['coverage']} | "
                                                 f"fields: {dm['fields']} | access: {dm['access']}")

# VSA
s="vsa-no-supply-bar-pullback"; d=load(s); m=d["mechanism"]
m["entry"]=("Daily bars."+LIQ+" Uptrend pin: on the no-supply bar, close above the 50-session simple average and that average higher than 5 sessions earlier. "
 "No-supply bar pin: close below prior close; high-low spread above zero and at most half the mean spread of the prior 20 sessions excluding the current bar; "
 "volume above zero and strictly below each of the prior two sessions; pullback location: (bar low minus lowest low of prior 20 sessions excluding current) divided by that lowest low at most 0.05. "
 "Trigger: within the next 3 sessions, first close above the no-supply bar's high; long at that close. A close below the bar's low before trigger cancels the setup."+CLOSEFILL+OVERLAP)
m["exit"]=("Stop below no-supply bar low. Target highest high of the 20 sessions before the no-supply bar; if that target is already passed at entry, skip the trade. "
 "Exit at target, stop, or 10 bars counting entry bar as bar 1 (max-hold exit at close), whichever first."+STOPBUF)
d["falsifiers"][1]="Ablation/placebo: on a protected holdout, the full no-supply rule does no better than a spread-only narrow-bar rule with no volume or pullback-location test, showing the volume/location conditions add nothing."
d["metadata"]["publication_year"]=None; manifest_tbd(d); save(s,d)

# BARR
s="bump-and-run-reversal-trendline-break"; d=load(s); m=d["mechanism"]
m["entry"]=("Daily bars, top version short and bottom version long."+LIQ+" Top state machine: lead-in line through the two most recent confirmed 2-bar pivot lows at least 20 sessions apart "
 "(a pivot is usable only 2 bars after it prints), slope positive; lead-in qualifies after 30 consecutive sessions with closes above the extrapolated line; lead-in maximum distance = maximum over those closes of (close minus line value) divided by line value, required above zero. "
 "Bump qualifies on the first session within 15 sessions after lead-in qualification where (close minus line value) divided by line value reaches at least twice the lead-in maximum distance; bump-start low = lowest low from lead-in qualification through bump qualification, frozen at qualification. "
 "Signal: first subsequent close below the extrapolated line, expiring 20 sessions after bump qualification; short at that close, only if entry-to-target distance exceeds entry-to-stop distance. "
 "Bottom version mirrors exactly: lead-in line through two confirmed pivot highs, slope negative, closes below line, bump distance (line minus close)/line at least twice lead-in maximum, bump-start high frozen, signal first close above line, long."
 +CLOSEFILL+OVERLAP+" Short leg requires borrow availability as of prior close.")
m["exit"]=("Stop above the higher high of the break bar and prior bar (top; mirror: below lower low). Target frozen bump-start low (top; mirror bump-start high). "
 "Exit at target, stop, a close back across the lead-in line armed from the bar after entry (fill at that close), or 30 bars counting entry bar as bar 1 (max-hold exit at close), whichever first."+STOPBUF)
m["structured_core"]["formation"]="monthly_1"; m["structured_core"]["holding"]="monthly_1"
d["falsifiers"][1]="Ablation: on a protected holdout, bump-qualified line breaks do no better than identical lead-in line breaks with no bump-acceleration qualification, showing the acceleration condition adds nothing over a plain trendline break."
d["required_observations"].append(BORROW); m["inputs"].append("borrow_availability"); manifest_tbd(d); save(s,d)

# Fakey
s="inside-bar-fakey-false-break"; d=load(s); m=d["mechanism"]
m["entry"]=("Daily bars, both directions."+LIQ+" Mother bar and inside bar on consecutive sessions: inside high below mother high and inside low above mother low (strict). "
 "False-break bar pin: within 3 sessions after the inside bar, a bar trades beyond the mother bar's high (bearish fakey) or below the mother bar's low (bullish fakey) and closes back inside the mother bar's range; "
 "exclude if both mother extremes are breached by the same bar; a close beyond either mother extreme before a false break cancels the setup. "
 "Entry: stop order beyond the false-break bar's opposite extreme (below its low bearish, above its high bullish), valid 2 sessions, cancelled if price first trades beyond the false-break extreme (cancellation/stop-first if both touched same session); fill at stop level or open if gapped through; skip if fill is beyond target or open gaps beyond the protective stop level."
 +OVERLAP+" No trend or location filter is applied (pinned translation, fires mid-range). Short leg requires borrow availability as of prior close.")
m["exit"]=("Stop beyond the false-break bar's extreme. Target: bearish mother low minus (mother high minus mother low); bullish mother high plus (mother high minus mother low). "
 "Exit at target, stop, or 10 bars counting entry-fill bar as bar 1 (max-hold exit at close), whichever first."+STOPBUF)
d["falsifiers"][1]="Direction placebo: on a protected holdout, fading the false break does no better than continuation entries in the false-break direction from the same mother/inside structure with mirrored geometry."
d["metadata"]["publication_year"]=None
d["required_observations"].append(BORROW); m["inputs"].append("borrow_availability"); manifest_tbd(d); save(s,d)

# Analyst upgrade
s="analyst-upgrade-drift-confirmation"; d=load(s); m=d["mechanism"]
m["market"]="liquid US equities"
m["entry"]=("Daily bars plus rating-change events."+LIQ+" Qualified upgrade pin: same-firm prior rating required; rating increase of at least one notch on that firm's scale ending at a Buy-equivalent "
 "(Hold-equivalent to Buy-equivalent and Buy-equivalent to Strong-Buy-equivalent both qualify; initiations and reiterations excluded), with a same-direction price-target increase or earnings-estimate increase (any positive increase qualifies, pinned). "
 "Announcement day: announcements timestamped at or after 09:30 ET count the next session as announcement day; before 09:30 ET count that session. "
 "Confirmation: within 5 sessions after announcement day, first close above the announcement day's high; long at that close; skip if entry-to-stop distance exceeds 12% of entry. "
 "Exclude events with an earnings report from 3 sessions before announcement day through the confirmation window. One position per issuer per event; the earliest qualifying event suppresses later upgrades in the same issuer within 20 sessions even if it never confirms; multiple firms same day count as one event, earliest timestamp first."
 +CLOSEFILL)
m["exit"]=("Stop below announcement day's low. Exit at stop, a close below the 10-session simple average armed after at least 5 bars held (fill at that close), or 20 bars counting entry bar as bar 1 (max-hold exit at close), whichever first."+STOPBUF)
d["falsifiers"][1]="Ablation: on a protected holdout, qualified upgrades do no better than price-target increases with no rating change traded with identical confirmation/stop geometry, showing the rating notch itself adds nothing."
d["metadata"]["publication_year"]=None
for o in d["required_observations"]:
    if o["name"]=="analyst_rating_changes":
        o["details"]["data_manifest"]["fields"]="issuer, analyst/firm, rating scale, prior rating, new rating, price target before/after and currency, estimate before/after and horizon, announcement timestamp with timezone"
manifest_tbd(d); save(s,d)

# Double 7s
s="connors-double-7s-etf-pullback"; d=load(s); m=d["mechanism"]
m["market"]="liquid US ETFs"
m["entry"]=("Daily bars, liquid US ETFs only, leveraged and inverse ETFs excluded."+LIQ+" Trend pin (entry only; position is held through a later fall below the average until an exit pin fires): close above 200-session simple average of closes. "
 "Entry pin: close is strictly the lowest close of the last 7 sessions including today; long at that close."+CLOSEFILL+
 " Re-entry only after a prior exit, immediate re-trigger the session after exit allowed (pinned); no averaging down while a position is open; per-name independence declared, no portfolio cap in this candidate.")
m["exit"]=("Exit pin: close strictly the highest close of the last 7 sessions including today, exit at that close (same-close caveat applies to exits). "
 "Disaster stop: close 15% below entry exits next open. Max hold 30 bars counting entry bar as bar 1 exits at close. Same-bar precedence: disaster stop first, then highest-close exit, then max-hold.")
d["falsifiers"][1]="Exit ablation: on a protected holdout, the highest-close exit does no better than a fixed 5-bar hold from the same entries after costs, showing the symmetric extreme exit adds nothing."
manifest_tbd(d); save(s,d)

# Scallop
s="ascending-scallop-breakout"; d=load(s); m=d["mechanism"]
m["entry"]=("Daily bars."+LIQ+" Pattern pin: left-peak session starts the pattern; at left peak, close above the 50-session simple average and that average higher than 5 sessions earlier. "
 "Two swing peaks (5-bar pivots, usable only 5 bars after printing) 15-40 sessions apart, right peak at least 1% higher than left peak, valley low between them at least 5% below the left peak, "
 "closes in the middle third of the peak-to-peak span below both peaks, and no single close-to-close decline exceeding half of (left peak high minus valley low). "
 "Signal: first close above the right peak after right-peak pivot confirmation and within 20 sessions after the right peak, on volume above the mean of the prior 20 sessions excluding the signal bar; long at that close, only if at most 5% above the right peak, entry below target, and entry-to-target distance at least entry-to-stop distance. "
 "Overlapping peak pairs: earliest right peak wins."+CLOSEFILL+OVERLAP)
m["exit"]=("Stop below the valley low. Target right peak plus 0.62 times pattern height (right peak minus valley low); 0.62 is the source's published target-hit rate pinned as a constant by the ingester, other thresholds are ingester pins. "
 "Exit at target, stop, a close back below the right peak (fill at that close), or 40 bars counting entry bar as bar 1 (max-hold exit at close), whichever first."+STOPBUF)
m["structured_core"]["formation"]="monthly_1"; m["structured_core"]["holding"]="monthly_1"
d["falsifiers"][1]="Geometry ablation: on a protected holdout, ascending-scallop breakouts do no better than cup-with-handle-style rounded-base breakouts on the same names, showing the higher-right-peak J asymmetry adds nothing over a plain rounded base."
manifest_tbd(d); save(s,d)

# Anti
s="raschke-anti-stochastic-hook"; d=load(s); m=d["mechanism"]
m["entry"]=("Daily bars, both directions."+LIQ+" Stochastic pin: raw %K = 100*(close minus lowest low of 7 sessions)/(highest high of 7 sessions minus lowest low of 7 sessions), zero range gives %K 50; "
 "slow line = 10-session exponential smoothing of %K, fast line = 3-session exponential smoothing of %K, alpha 1/period, seeded at first value, first 50 bars discarded as warmup. "
 "Long pin at signal bar t (strict inequalities, epsilon magnitudes qualify, pinned): slow[t] above slow[t-1]; fast[t] below slow[t]; fast[t-1] below fast[t-2] (pullback); fast[t] above fast[t-1] (hook without cross). "
 "Entry: stop order above signal bar high, valid next 2 sessions, fill at stop level or open if gapped, skip if open is beyond the signal bar midpoint (signal high plus signal low)/2. "
 "Short mirrors: slow[t] below slow[t-1]; fast[t] above slow[t]; fast[t-1] above fast[t-2]; fast[t] below fast[t-1]; sell stop below signal low, skip if open beyond midpoint. "
 "A fast/slow cross close before the fill session cancels the setup; a cross close in the fill session does not undo an intraday fill."
 +OVERLAP+" Opposite signal while in position is ignored. Short leg requires borrow availability as of prior close.")
m["exit"]=("Stop beyond signal bar opposite extreme (below signal low long; mirror short). Exit at stop, a close back across the signal bar midpoint (signal high plus signal low)/2 armed from the bar after the fill bar (fill at that close), "
 "or 4 bars counting fill bar as bar 1 (max-hold exit at close), whichever first; no fixed target (source climax exit is not mechanical, replaced by pinned max hold)."+STOPBUF)
d["falsifiers"][1]="Ablation: on a protected holdout, no-cross hook entries do no better than waiting for the fast/slow cross in the trend direction with identical geometry, showing the hook-without-cross condition adds nothing."
d["required_observations"].append(BORROW); m["inputs"].append("borrow_availability"); manifest_tbd(d); save(s,d)
print("patched 7")
