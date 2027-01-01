#!/usr/bin/env python3
"""Draft 8 retail-chart-patterns candidates 2026-12-29 (Convention v2)."""
import copy, json, os
BASE = os.path.join(os.path.dirname(__file__), "..")
tmpl = json.load(open(os.path.join(BASE, "intake/retail-chart-patterns/bull-pennant-continuation.json")))

# slug, title, hypothesis, entry, exit, operator, params, falsifier0, meta(author,publisher,year,url,src_title,score), core overrides, market, inputs/obs name
C = [
 ("bullish-abandoned-baby-reversal",
  "Bullish abandoned baby reversal: doji fully gapped below a long bearish bar then fully gapped bullish bar, daily equities",
  "A doji isolated by full-range gaps on both sides after a decline is claimed to mark exhaustion: sellers gap price down, fail to extend, and buyers gap it back up.",
  "Daily bars, liquid US equities/ETFs. Context: close 10 sessions before bar1 above bar1 close (net decline) and bar1 close in lowest quartile of prior 20 closes. Bar1 long bearish: body>=60% of range, range>=1.0x mean range prior 10 bars. Bar2 doji: body<=10% of range and bar2 high < bar1 low (full-range gap down). Bar3 long bullish (body>=60% range) with bar3 low > bar2 high (full-range gap up) and bar3 close >= midpoint of bar1 body. Long at bar4 open; skip if bar4 open <= bar2 low or >= bar3 close + 2*(bar3 close-bar2 low) (target already passed at reference). One position per symbol, no re-entry within 10 bars.",
  "Stop below bar2 low (stop-first on same-bar stop/target touch; gap through stop exits at open). Target = entry fill + 2R where R = entry fill - bar2 low. Exit at target, stop, or close of 10th bar after entry, whichever first.",
  "bullish_abandoned_baby",
  {"doji_max_body_pct_range":10,"long_body_min_pct_range":60,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: isolated-doji double-gap entries do no better than morning-star entries without full-range gaps, or matched random entries after declines with identical 2R/stop geometry, on a protected holdout after multiple-testing control.",
  ("TradingSim","TradingSim",None,"https://www.tradingsim.com/blog/abandoned-baby","Abandoned Baby Chart Pattern: Pattern Guide",3), {}, None),
 ("bullish-kicker-reversal",
  "Bullish kicker reversal: long bullish bar gaps entirely above prior long bearish bar open, daily equities",
  "A session that opens above the prior bearish bar's open and never trades back into it is claimed to show overnight repricing that overwhelms the prior downtrend.",
  "Daily bars, liquid US equities/ETFs. Context: 5-bar return into bar1 negative. Bar1 long bearish: body>=70% of range, each shadow<=15% of body. Bar2 long bullish: body>=70% of range, each shadow<=15% of body, bar2 open > bar1 open and bar2 low > bar1 high (no overlap). Long at bar3 open; skip if bar3 open <= bar1 open. One position per symbol, no re-entry within 10 bars.",
  "Stop below bar2 low (stop-first same-bar; gap-through exits at open). Target = entry fill + 2R, R = entry fill - bar2 low. Exit target, stop, or close of 10th bar after entry.",
  "bullish_kicker",
  {"long_body_min_pct_range":70,"max_shadow_pct_body":15,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: kicker entries do no better than bullish-engulfing entries matched on prior decline, or random entries with identical geometry, on a protected holdout after multiple-testing control.",
  ("Technical Analysis Bible","Technical Analysis Bible",None,"https://technicalanalysisbible.com/kicker-pattern/","Kicker Pattern: what it is, formula, how to use it",3), {}, None),
 ("upside-tasuki-gap-continuation",
  "Upside tasuki gap continuation: bearish probe enters but does not fill a trend gap, then resumes, daily equities",
  "A countertrend bar that probes into an uptrend gap without filling it is claimed to show buyers defending the gap, so trend continuation follows.",
  "Daily bars, liquid US equities/ETFs. Context: close above 20-session mean at bar1 and 10-bar return positive. Bar1 bullish. Bar2 bullish with bar2 low > bar1 high (full gap up). Bar3 bearish, opens inside bar2 body, closes below bar2 low but strictly above bar1 high (gap unfilled). Trigger: first close above bar3 open within next 3 bars; long at next open after trigger; cancel if any close <= bar1 high before trigger (gap filled). Skip if entry open <= bar1 high. One position per symbol, no re-entry within 10 bars.",
  "Stop at bar1 high (gap-fill level; stop-first same-bar, gap-through exits at open). Target = nearer of entry fill + 2R (R = entry fill - bar1 high) and bar2 high + (bar2 low - bar1 high) gap-height projection; skip if projection target <= entry fill. Exit target, stop, or close of 10th bar after entry.",
  "upside_tasuki_gap",
  {"trigger_window_bars":3,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: defended-gap tasuki entries do no better than generic up-gap continuation entries or random uptrend entries with identical geometry on a protected holdout after multiple-testing control.",
  ("Investopedia","Investopedia",None,"https://www.investopedia.com/terms/u/upside-tasuki-gap.asp","All About the Upside Tasuki Gap: Definition and Trading Strategies",4), {}, None),
 ("up-gap-side-by-side-white-lines",
  "Up-gap side-by-side white lines continuation: two matched bullish bars hold above a trend gap, daily equities",
  "Two similar bullish bars trading entirely above a gap in an uptrend are claimed to show steady demand at the higher level rather than a one-bar spike, preceding continuation.",
  "Daily bars, liquid US equities/ETFs. Context: close above 20-session mean at bar1, 10-bar return positive. Bar1 bullish. Bars2-3 both bullish, both lows > bar1 high (gap held), opens within 10% of mean prior-10-bar range of each other, bodies within 25% of each other. Trigger: first close above max(bar2,bar3 high) within next 3 bars; long at next open; cancel if any close <= bar1 high before trigger. Skip if entry open <= bar1 high. One position per symbol, no re-entry within 10 bars.",
  "Stop at bar1 high (gap-fill; stop-first same-bar, gap-through exits at open). Target = entry fill + 2R, R = entry fill - bar1 high. Exit target, stop, or close of 10th bar after entry.",
  "up_gap_side_by_side_white_lines",
  {"open_match_pct_avg_range":10,"body_match_pct":25,"trigger_window_bars":3,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: matched-pair gap-hold entries do no better than single-bar gap-hold or tasuki entries, or random uptrend entries with identical geometry, on a protected holdout after multiple-testing control.",
  ("Spencer Li","Synapse Trading",None,"https://synapsetrading.com/up-gap-side-by-side-white-lines-down-gap-side-by-side-white-lines/","Side-by-Side White Lines: Up Gap and Down Gap Explained",3), {}, None),
 ("bullish-separating-lines-continuation",
  "Bullish separating lines continuation: long bullish bar shares prior bearish bar open and closes above its high in uptrend, daily equities",
  "In an uptrend, a bearish bar fully retraced from a shared open by a long bullish bar with no lower shadow is claimed to show the dip was rejected at the open, so the trend resumes.",
  "Daily bars, liquid US equities/ETFs. Context: close above 20-session mean before bar1 and 10-bar return positive. Bar1 bearish. Bar2 long bullish: body>=70% of range, lower shadow<=10% of range, bar2 open within 5% of mean prior-10-bar range of bar1 open, bar2 close > bar1 high. Long at bar3 open; skip if bar3 open <= bar1 open (shared-open level lost). One position per symbol, no re-entry within 10 bars.",
  "Stop below bar1 low (stop-first same-bar, gap-through exits at open). Target = entry fill + 2R, R = entry fill - bar1 low. Exit target, stop, or close of 10th bar after entry.",
  "bullish_separating_lines",
  {"open_match_pct_avg_range":5,"long_body_min_pct_range":70,"max_lower_shadow_pct_range":10,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: separating-lines entries do no better than generic bullish-engulfing-in-uptrend entries or random uptrend entries with identical geometry on a protected holdout after multiple-testing control.",
  ("Finabase","Finabase",None,"https://finabase.io/learn/candlestick-patterns/separating-lines","Separating lines candlestick pattern: a trend-continuation signal",3), {}, None),
 ("bullish-stick-sandwich-reversal",
  "Bullish stick sandwich reversal: bullish bar between two bearish bars closing at a matched level, breakout confirms, daily equities",
  "Two bearish closes at the same level sandwiching a bullish bar are claimed to mark a tested floor; a later close above the middle bar's high confirms buyers taking control.",
  "Daily bars, liquid US equities/ETFs. Context: 10-bar return into bar1 negative. Bar1 bearish. Bar2 bullish with bar2 low > bar1 close (trades entirely above bar1 close). Bar3 bearish closing within 5% of mean prior-10-bar range of bar1 close. Trigger: first close above bar2 high within next 5 bars; long at next open; cancel if any close below min(bar1,bar3 low) before trigger. Skip if entry open <= min(bar1,bar3 low). One position per symbol, no re-entry within 10 bars.",
  "Stop below min(bar1,bar3 low) (stop-first same-bar, gap-through exits at open). Target = entry fill + 2R, R = entry fill - stop level. Exit target, stop, or close of 10th bar after entry.",
  "bullish_stick_sandwich",
  {"close_match_pct_avg_range":5,"trigger_window_bars":5,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: stick-sandwich breakout entries do no better than tweezer-bottom or double-bottom entries matched on decline, or random entries with identical geometry, on a protected holdout after multiple-testing control.",
  ("Technical Analysis Bible","Technical Analysis Bible",None,"https://technicalanalysisbible.com/stick-sandwich/","Stick Sandwich: what it is, formula, how to use it",3), {}, None),
 ("bullish-counterattack-lines-reversal",
  "Bullish counterattack lines reversal: gap-down bullish bar closes exactly at prior bearish close without penetrating its body, daily equities",
  "A bullish bar that gaps down then rallies only back to the prior bearish close is claimed to show selling stalling at a matched close, a weaker reversal than piercing that still precedes recovery.",
  "Daily bars, liquid US equities/ETFs. Context: 10-bar return into bar1 negative. Bar1 long bearish (body>=60% range). Bar2 long bullish (body>=60% range), opens below bar1 close, closes within 5% of mean prior-10-bar range of bar1 close and not above bar1 body midpoint (no material body penetration; distinguishes from piercing line). Trigger: first close above bar1 close within next 3 bars; long at next open; cancel if any close below bar2 low before trigger. Skip if entry open <= bar2 low. One position per symbol, no re-entry within 10 bars.",
  "Stop below bar2 low (stop-first same-bar, gap-through exits at open). Target = entry fill + 2R, R = entry fill - bar2 low. Exit target, stop, or close of 10th bar after entry.",
  "bullish_counterattack_lines",
  {"close_match_pct_avg_range":5,"long_body_min_pct_range":60,"trigger_window_bars":3,"max_hold_bars":10,"target_R":2},
  "Statistical/placebo: counterattack entries do no better than piercing-line entries or random post-decline entries with identical geometry on a protected holdout after multiple-testing control; if only body-penetrating variants work, the matched-close mechanism is falsified.",
  ("Technical Analysis Bible","Technical Analysis Bible",None,"https://technicalanalysisbible.com/counterattack-lines/","Counterattack Lines: what it is, formula, how to use it",3), {}, None),
 ("bullish-cypher-harmonic-reversal",
  "Bullish Cypher harmonic reversal: C extends beyond A and D completes at 78.6 percent of XC swing, daily FX",
  "An XABCD swing where C overshoots A and price then retraces 78.6% of the full XC leg is claimed to complete at a ratio-defined reversal zone distinct from Gartley/Bat geometry.",
  "Daily bars, major FX pairs. Pivots: 5-bar fractals (2 bars each side), alternating swing high/low, confirmed only 2 bars after pivot bar (no lookahead). X swing low, A swing high, B swing low with AB retracing 38.2-61.8% of XA, C swing high with XC length 1.272-1.414x XA (C beyond A). D zone: 78.6% retracement of XC, zone half-width 1% of XC length. Arm when price first trades into D zone after C confirmed; confirmation: bullish candle (close>open, body>=50% range) closing above zone top within 5 bars of arming; long at next open. Cancel if any close below X before entry. Skip if entry open <= X. One position per pair, no re-entry within 20 bars.",
  "Stop below X minus 0.25% of X price (stop-first same-bar, gap-through exits at open). Target = D-zone midpoint + 38.2% of (C - D-zone midpoint); skip if target <= entry fill. Exit target, stop, or close of 20th bar after entry.",
  "bullish_cypher_harmonic",
  {"ab_retrace_min_pct":38.2,"ab_retrace_max_pct":61.8,"xc_extension_min":1.272,"xc_extension_max":1.414,"d_retrace_pct_xc":78.6,"zone_half_width_pct_xc":1,"confirmation_window_bars":5,"max_hold_bars":20},
  "Statistical/placebo: Cypher-zone confirmation entries do no better than Gartley/Bat-zone entries or random entries at matched retracement depths with identical stop/target geometry on a protected holdout after multiple-testing control.",
  ("UptickFlow","UptickFlow",None,"https://uptickflow.com/en/learn/cypher-pattern","Cypher Pattern and Shark Pattern: Ratios, Entry and Stop",3),
  {"universe":"fx_pairs","formation":"weekly_1_4"}, "major FX pairs"),
]

outdir = os.path.join(BASE, "intake/retail-chart-patterns")
for slug,title,hyp,entry,exit_,op,params,f0,(author,publisher,year,url,src_title,score),core_ov,market in C:
    d = copy.deepcopy(tmpl)
    d["title"] = title; d["hypothesis"] = hyp
    m = d["mechanism"]
    m["entry"] = entry; m["exit"] = exit_; m["entry_rule_type"] = op
    m["executability_status"] = f"needs_operator:{op}"
    m["operator_requirements"] = [op]; m["parameters"] = params
    m["structured_core"] = {"direction":"long_only","formation":"daily_1_5","holding":"weeks_1_4",
        "market":"equities" if not market else "fx","signal_operator":"pattern_geometry",
        "timeframe":"daily","universe":"us_large_cap_equities","weighting":"fixed_notional"}
    m["structured_core"].update(core_ov)
    if market:
        m["market"] = market; m["inputs"] = ["daily_OHLC_bars"]
        d["expected_advantage"]["scope"] = "retail_chart_patterns_fx"
        obs = d["required_observations"][0]; obs["name"] = "daily_OHLC_bars"
        obs["details"]["data_manifest"] = {"access":"licensed; not in hand, no authorized manifest yet",
          "coverage":"major FX pairs, multi-year","dataset":"daily OHLC bars via licensed vendor",
          "fields":"timestamp, open, high, low, close"}
        obs["details"]["data_manifest_ref"] = "dataset: daily OHLC bars via licensed vendor | coverage: major FX pairs, multi-year | fields: timestamp, open, high, low, close | access: licensed; not in hand, no authorized manifest yet"
    d["falsifiers"] = [f0, tmpl["falsifiers"][1]]
    d["evaluation_contract"]["descriptor_keys"] = ["retail_chart_patterns", slug]
    md = d["metadata"]
    md.update({"author":author,"publisher":publisher,"publication_year":year,"source_url":url,
               "source_title":src_title,"source_verified_against":"full_text"})
    md["source_quality"]["score_10"] = score
    with open(os.path.join(outdir, slug + ".json"), "w") as f:
        json.dump(d, f, indent=1, sort_keys=True); f.write("\n")
    print(slug)
