import json, os
BASE = os.path.expanduser("~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/intake/retail-swing-setups")
PIN = "53fae4c8ba7e33c3a251473c610bb6a93617db69"
TRANS = ("Thresholds, clocks, max holds and buffers not stated in the source description are pinned translations "
         "by the ingester, frozen here for evaluation; they are not claimed as source rules. Paraphrased in own words; "
         "no code or article text copied.")
COST_F = ("Cost/regime: spread, slippage, gap-through-stop losses and commissions erase gross edge, or performance "
          "reverses outside the regime the setup assumes, confining any edge to a narrow market state.")

def obs(name, dataset, coverage, fields, access="licensed; not in hand, no authorized manifest yet"):
    ref = f"dataset: {dataset} | coverage: {coverage} | fields: {fields} | access: {access}"
    return {"details": {"data_manifest": {"access": access, "coverage": coverage, "dataset": dataset, "fields": fields},
                        "data_manifest_ref": ref,
                        "evidence_note": "not in hand under an authorized manifest; registrable needs-evidence, blocks evaluation",
                        "status": "needs_evidence"},
            "evidence_class": "unavailable", "name": name}

OHLCV = obs("daily_OHLCV_bars", "daily OHLCV bars via licensed vendor",
            "liquid US equities/ETFs, multi-year, split/dividend adjusted where applicable",
            "timestamp, open, high, low, close, volume")

def body(slug, title, hyp, entry, exit_, op, core, params, fals0, meta, observations, direction="long_only", inputs=None):
    return slug, {
        "evaluation_contract": {"descriptor_keys": ["retail_swing_setups", slug],
            "objectives": [{"direction": "max", "name": "net_sharpe_ratio"},
                           {"direction": "max", "name": "net_mean_excess_return"},
                           {"direction": "min", "name": "maximum_drawdown"},
                           {"direction": "min", "name": "annual_turnover"}],
            "protected_holdout_required": True},
        "expected_advantage": {"direction": "positive", "scope": "retail_swing_setups_equities",
            "target": "net_return_after_costs_vs_placebo_level_or_random_entry_baseline"},
        "falsifiers": [fals0, COST_F],
        "hypothesis": hyp,
        "mechanism": {
            "data_tier": "licensed", "direction": direction, "entry": entry,
            "entry_rule_type": op, "executability_status": f"needs_operator:{op}", "exit": exit_,
            "exit_rule_type": "pinned_exit_max_hold",
            "falsifier_specs": [
                {"alpha": None, "cost_model_ref": None, "falsifier_index": 0, "metric": "net_mean_excess_return",
                 "regime_window": "protected_holdout",
                 "status": "blocking_for_evaluation: alpha and cost_model_ref undeclared, not invented; pin with holdout before evaluation",
                 "threshold": 0},
                {"alpha": None, "cost_model_ref": None, "falsifier_index": 1, "metric": "net_mean_excess_return",
                 "regime_window": None,
                 "status": "blocking_for_evaluation: alpha and cost_model_ref undeclared, not invented; pin with holdout before evaluation",
                 "threshold": 0}],
            "family": "retail_swing_setups", "family_id": "ascendancy-intake-programme-v1",
            "holdout_status": "undeclared_not_evaluable",
            "inputs": inputs or ["daily_OHLCV_bars"],
            "market": "liquid US equities/ETFs", "operator_requirements": [op],
            "parameters": params,
            "risk": "Pattern/level identification in source may be subjective; pinned mechanical translation may not capture claimed edge, and swing setups fail in regime shifts and gap-through-stop events.",
            "structured_core": core, "timeframe": "daily"},
        "metadata": dict(meta, mechanism_translation=TRANS),
        "origin": "public_research", "required_observations": observations,
        "resource_budget": {"max_cost_units": 250, "max_evaluations": 20, "max_wall_seconds": 600},
        "source_commit": PIN, "source_repo": "reppiks490/Icarus", "title": title}

def core(op, universe, formation, holding, direction):
    return {"direction": direction, "formation": formation, "holding": holding, "market": "equities",
            "signal_operator": op, "timeframe": "daily", "universe": universe, "weighting": "fixed_notional"}

def meta(author, year, publisher, score, stitle, url):
    return {"author": author, "publication_year": year, "publisher": publisher,
            "source_quality": {"peer_reviewed": False, "public_description_sufficient": True,
                               "replicability": "moderate_pinned_rules_licensed_data", "score_10": score,
                               "tier": "practitioner_unreviewed"},
            "source_title": stitle, "source_url": url, "source_verified_against": "full_text"}

CANDS = [
 body("flat-base-pivot-breakout",
  "Flat base pivot breakout: shallow sideways pause of five-plus weeks after an advance, close above base high, daily equities",
  "A shallow horizontal pause after an advance is claimed to mark supply absorption; a close above the base high is claimed to precede continuation.",
  "Daily bars. Prior advance pin: close at least 20% above the lowest close of the prior 60 sessions at base start. Base pin: a window of 25-50 consecutive sessions whose high-to-low range is at most 15% of the window high, with no close above the window high inside it, and mean volume in the second half of the window below the first half. Signal: first close above the base high on volume above the base mean volume, entry at that close, only if the close is at most 5% above the base high (no chase). One signal per base window; overlapping windows sharing a base high count once, earliest first.",
  "Stop below base low (resting stop, gap-through fills at open). Target base high plus base height (high minus low). Exit at target, stop, a close back below the base high, or 40 bars, whichever first; same-bar stop/target precedence: stop first.",
  "flat_base_pivot_breakout", core("pattern_geometry","us_equities_broad","weekly_1_4","weeks_1_4","long_only"),
  {"base_max_depth_pct": 15, "base_min_sessions": 25, "base_max_sessions": 50, "max_chase_pct": 5, "max_hold_bars": 40},
  "Statistical/placebo: on a protected holdout, flat-base pivot entries do no better than entries at placebo horizontal ranges of equal depth/duration or matched random entries in advancing stocks with identical stop/target geometry after multiple-testing control.",
  meta("Flat base pattern, O'Neil/IBD CAN SLIM family, described by The Right Trader", 2026, "The Right Trader", 3,
       "Flat Base Pattern", "https://therighttrader.com/learn/chart-patterns/flat-base"),
  [OHLCV]),

 body("vsa-no-supply-bar-pullback",
  "VSA no-supply bar pullback: narrow light-volume down bar in an uptrend, buy close above its high, daily equities",
  "A narrow down bar on volume below both prior bars during an uptrend pullback is claimed to show sellers are scarce, so a close above its high precedes resumption.",
  "Daily bars. Uptrend pin: close above rising 50-session average. No-supply bar pin: close below prior close, high-low spread at most half the mean spread of the prior 20 sessions, volume strictly below each of the prior two sessions, and the bar's low within 5% of the 20-session low (pullback location). Trigger: within the next 3 sessions, first close above the no-supply bar's high; long at that close. A close below the bar's low before trigger cancels the setup.",
  "Stop below no-supply bar low (resting stop, gap-through fills at open). Target highest high of the 20 sessions before the no-supply bar; if that target is already passed at entry, skip the trade. Exit at target, stop, or 10 bars, whichever first; same-bar stop/target precedence: stop first.",
  "vsa_no_supply_bar", core("liquidity_state_condition","us_equities_broad","daily_1_5","weeks_1_4","long_only"),
  {"spread_max_frac_of_mean": 0.5, "trigger_window_sessions": 3, "max_hold_bars": 10},
  "Statistical/placebo: on a protected holdout, no-supply-bar triggers do no better than triggers after placebo narrow down bars ignoring the volume test, or matched random pullback entries with identical geometry, after multiple-testing control.",
  meta("No supply bar (volume spread analysis, Tom Williams), described by The Right Trader", 2026, "The Right Trader", 2,
       "No Supply Bar", "https://therighttrader.com/learn/volume-and-order-flow/no-supply-bar"),
  [OHLCV]),

 body("bump-and-run-reversal-trendline-break",
  "Bump-and-run reversal: accelerated bump above a steady lead-in trendline, trade the close back through the lead-in line, daily equities",
  "When a steady trend accelerates into a steep bump and then closes back through the original lead-in trendline, the late-buyer rush is claimed exhausted and a run back toward the bump start follows.",
  "Daily bars, top version short and bottom version long (mirror). Lead-in pin (top): a rising line through two swing lows (2-bar pivots) at least 20 sessions apart, slope positive, price staying above the line for at least 30 sessions. Bump pin: price rises to a vertical distance above the extrapolated lead-in line at least twice the maximum distance above the line during the lead-in, within 15 sessions. Signal: first close below the extrapolated lead-in line after the bump peak; short at that close, only if entry-to-target distance exceeds entry-to-stop distance. Bottom version mirrors with falling lead-in through swing highs.",
  "Stop above the higher high of the break bar and the prior bar (top; mirror for bottom), resting stop, gap-through fills at open. Target the low where the bump began (last lead-in swing low before the bump; mirror: bump-start high). Exit at target, stop, a close back across the lead-in line, or 30 bars, whichever first; same-bar stop/target precedence: stop first.",
  "bump_and_run_reversal", core("pattern_geometry","us_equities_broad","weekly_1_4","weeks_1_4","long_short"),
  {"bump_min_multiple_of_leadin": 2, "lead_in_min_sessions": 30, "max_hold_bars": 30},
  "Statistical/placebo: on a protected holdout, bump-and-run line-break entries do no better than plain lead-in trendline breaks without the bump-acceleration requirement, or matched random countertrend entries with identical geometry, after multiple-testing control.",
  meta("Bump-and-run reversal pattern by Thomas Bulkowski (1997), described by Relicus Road", 2026, "Relicus Road", 3,
       "Bump and Run Reversal Pattern: How to Trade It", "https://relicusroad.com/blog/bump-and-run-reversal-pattern-guide/"),
  [OHLCV], direction="long_short"),

 body("inside-bar-fakey-false-break",
  "Inside-bar fakey: mother/inside bar false break closing back inside the mother range, trade opposite the false break, daily equities",
  "A break beyond an inside bar that closes back inside the mother bar is claimed to trap breakout orders, so trading opposite the false break captures their unwind.",
  "Daily bars, both directions. Mother bar then inside bar: inside high below mother high and inside low above mother low (strict). False-break bar pin: within 3 sessions after the inside bar, a bar trades beyond the inside bar's high (bearish fakey) or below its low (bullish fakey) and closes back inside the mother bar's range. Entry: stop order beyond the false-break bar's opposite extreme (below its low for bearish, above its high for bullish), valid 2 sessions, cancelled if price first trades beyond the false-break extreme; fill at the stop level or open if gapped through.",
  "Stop beyond the false-break bar's extreme (resting stop, gap-through fills at open). Target the mother bar's opposite side extended by one mother-bar range (measured move); if target already passed at fill, skip. Exit at target, stop, or 10 bars, whichever first; same-bar stop/target precedence: stop first.",
  "inside_bar_fakey", core("pattern_geometry","us_equities_broad","daily_1_5","weeks_1_4","long_short"),
  {"false_break_window_sessions": 3, "entry_order_valid_sessions": 2, "max_hold_bars": 10},
  "Statistical/placebo: on a protected holdout, fakey entries do no better than opposite-direction entries after placebo inside bars without a false break, or matched random entries with identical geometry, after multiple-testing control.",
  meta("Fakey (inside-bar false breakout) setup, described by 4xNeuron", 2026, "4xNeuron", 2,
       "Fakey Pattern: Trading the Inside Bar False Breakout", "https://www.4xneuron.com/learn/lesson/false-breaks-and-fakeys"),
  [OHLCV], direction="long_short"),

 body("analyst-upgrade-drift-confirmation",
  "Analyst upgrade drift: qualified rating upgrade, enter on close above announcement-day high, hold weeks, daily equities",
  "Qualified analyst upgrades are claimed to be followed by multi-week post-announcement drift; entering on structural confirmation above the announcement day's high is claimed to capture it.",
  "Daily bars plus rating-change events. Qualified upgrade pin: a sell-side rating increase of at least one notch to a Buy-equivalent, with a same-direction price-target or earnings-estimate increase, announced before the open or during the session (announcement day = first session the change is public before the close; changes after the close count next session). Confirmation: within 5 sessions after announcement day, first close above the announcement day's high; long at that close. Exclude events within 3 sessions after an earnings report (earnings-adjacent cluster is a different setup). One position per issuer per event; overlapping upgrades in same issuer within 20 sessions count once, earliest first.",
  "Stop below announcement day's low (resting stop, gap-through fills at open). Exit at stop, a close below the 10-session average after at least 5 bars held, or 20 bars, whichever first; no fixed target.",
  "analyst_upgrade_drift", core("event_window","us_equities_broad","event_relative","weeks_1_4","long_only"),
  {"confirmation_window_sessions": 5, "max_hold_bars": 20, "earnings_exclusion_sessions": 3},
  "Statistical/placebo: on a protected holdout, qualified-upgrade confirmation entries do no better than matched entries after placebo rating reiterations or non-qualified upgrades with identical confirmation/stop geometry, after multiple-testing control.",
  meta("Analyst upgrade/downgrade drift playbook, described by Tradie Capital", 2026, "Tradie Capital", 2,
       "Analyst Upgrades and Downgrades: The Complete Guide to Trading Rating Changes",
       "https://www.tradiecapital.com/blog/analyst-upgrades-and-downgrades"),
  [OHLCV,
   obs("analyst_rating_changes", "point-in-time analyst rating-change feed via licensed vendor",
       "US equities, multi-year, announcement timestamps as first published",
       "issuer, analyst/firm, prior rating, new rating, price target before/after, estimate revision flag, announcement timestamp"),
   obs("earnings_report_dates", "point-in-time earnings calendar via licensed vendor",
       "US equities, multi-year, report timestamps as first published",
       "issuer, report timestamp")],
  inputs=["daily_OHLCV_bars", "analyst_rating_changes", "earnings_report_dates"]),

 body("connors-double-7s-etf-pullback",
  "Connors Double 7s ETF pullback: above 200-day average, buy lowest close in 7 sessions, exit highest close in 7, daily ETFs",
  "In an uptrend, an ETF closing at a 7-session low is claimed to be a stretched pullback that mean-reverts to a 7-session closing high.",
  "Daily bars, liquid ETFs only. Trend pin: close above 200-session simple average of closes. Entry pin: close is strictly the lowest close of the last 7 sessions including today; long at that close (signal known only at the close; evaluation must charge close-fill slippage or use next-open variant as a declared sensitivity, not silently). Re-entry only after a prior exit; no averaging down while a position is open.",
  "Exit pin: close is strictly the highest close of the last 7 sessions including today; exit at that close. Disaster stop: close 15% below entry exits next open. Max hold 30 bars exits at close. No other stop (classic version has none; the disaster stop is a pinned risk bound).",
  "connors_double_7s", core("threshold_cross","etf_basket","daily_1_5","weeks_1_4","long_only"),
  {"extreme_window_sessions": 7, "trend_average_sessions": 200, "disaster_stop_pct": 15, "max_hold_bars": 30},
  "Statistical/placebo: on a protected holdout, Double 7s entries do no better than entries on placebo closing-extreme windows (e.g. shifted window lengths) in above-200-day ETFs with identical exit, after costs and multiple-testing control; the source's own replication found thin per-trade profits, so cost sensitivity is part of the claim.",
  meta("Double 7s setup by Larry Connors and David Penn (2009), tested and described by Thomas N. Bulkowski", 2009,
       "ThePatternSite", 3, "Double 7s Trading Setup", "https://thepatternsite.com/Double7sSetup.html"),
  [obs("daily_OHLCV_bars", "daily OHLCV bars via licensed vendor",
       "liquid US ETFs, multi-year, split/dividend adjusted",
       "timestamp, open, high, low, close, volume")]),

 body("ascending-scallop-breakout",
  "Ascending scallop breakout: J-shaped rounded valley between two peaks with higher right peak, close above highest peak, daily equities",
  "A rounded J-shaped valley between two peaks with a higher right peak in an uptrend is claimed to resolve upward; a close above the highest peak is claimed to precede a measured advance.",
  "Daily bars. Pattern pin: uptrend (close above rising 50-session average at pattern start); two swing peaks (5-bar pivots) with the right peak strictly higher than the left, separated by a rounded valley: at least 15 sessions peak-to-peak, valley low at least 5% below the left peak, and closes in the middle third of the valley below both peaks (rounded, not V-spike: no single session contributes more than half the peak-to-valley decline). Signal: first close above the right (highest) peak on volume above the 20-session average; long at that close, only if at most 5% above the peak.",
  "Stop below the valley low (resting stop, gap-through fills at open). Target right peak plus 0.62 times pattern height (right peak minus valley low), the source's published target-hit scaling pinned as a constant. Exit at target, stop, a close back below the right peak, or 40 bars, whichever first; same-bar stop/target precedence: stop first.",
  "ascending_scallop_breakout", core("pattern_geometry","us_equities_broad","weekly_1_4","weeks_1_4","long_only"),
  {"min_peak_separation_sessions": 15, "min_valley_depth_pct": 5, "target_height_multiple": 0.62, "max_hold_bars": 40},
  "Statistical/placebo: on a protected holdout, ascending-scallop breakouts do no better than breakouts above placebo two-peak structures without the rounded-valley/higher-right-peak requirements, or matched random breakout entries with identical geometry, after multiple-testing control.",
  meta("Ascending scallops, Thomas N. Bulkowski", 2025, "ThePatternSite", 3,
       "Ascending Scallops", "https://thepatternsite.com/ascscallop.html"),
  [OHLCV]),

 body("raschke-anti-stochastic-hook",
  "Raschke Anti setup: stochastic fast line hooks back with slow-line trend without crossing, enter on signal-bar break, daily equities",
  "When the slow stochastic line defines trend and the fast line hooks back in the trend direction after a pullback without crossing, the correction is claimed over and trend continuation follows.",
  "Daily bars, both directions. Stochastic pin: %K 7 sessions, %D slow line = 10-session smoothing of %K, fast line = 3-session smoothing of %K (Wilder-style exponential smoothing, alpha 1/period, seeded at first value; zero range gives %K 50). Long pin: slow line rising versus prior session; fast line below slow line and falling for at least 1 session (pullback), then fast line rises versus prior session while still below the slow line (hook without cross) and slow line still rising; that session is the signal bar. Entry: stop order above signal bar high, valid next 2 sessions, fill at stop level or open if gapped. Short mirrors (slow falling, fast above slow, hook down without cross, sell stop below signal low). A fast/slow cross before entry cancels the setup.",
  "Stop beyond signal bar opposite extreme (below signal low for long; mirror short), resting stop, gap-through fills at open. Exit at stop, a close back across the signal bar midpoint after entry, or 4 bars, whichever first; no fixed target (climax exit in source is not mechanical, replaced by pinned max hold).",
  "raschke_anti_hook", core("threshold_cross","us_equities_broad","daily_1_5","days_1_5","long_short"),
  {"stochastic_k_sessions": 7, "stochastic_slow_sessions": 10, "stochastic_fast_sessions": 3,
   "entry_order_valid_sessions": 2, "max_hold_bars": 4},
  "Statistical/placebo: on a protected holdout, Anti hook entries do no better than entries after placebo stochastic turns ignoring the slow-line slope or the no-cross requirement, or matched random trend-direction entries with identical geometry, after multiple-testing control.",
  meta("Anti setup by Linda Bradford Raschke (Street Smarts, 1996), described by RoboForex", 2019, "RoboForex", 3,
       "Trading Strategies That Were a Revolution: Three Strategies of Linda Raschke",
       "https://roboforex.com/blog/education/trading-strategies-that-were-a-revolution-three-strategies-of-linda-raschke/"),
  [OHLCV], direction="long_short"),
]

for slug, doc in CANDS:
    path = os.path.join(BASE, slug + ".json")
    assert not os.path.exists(path), path
    with open(path, "w") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")
    print("wrote", slug)
