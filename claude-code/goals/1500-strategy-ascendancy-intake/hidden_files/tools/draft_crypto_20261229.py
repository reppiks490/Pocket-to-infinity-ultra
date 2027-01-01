import json, pathlib
BASE = pathlib.Path.home()/"workspace/goals/1500-strategy-ascendancy-intake/hidden_files"
OUT = BASE/"intake/retail-crypto-systems"
PIN = "53fae4c8ba7e33c3a251473c610bb6a93617db69"
TRANS = ("Thresholds, clocks, max holds and buffers not stated in the source description are pinned translations "
         "by the ingester, frozen here for evaluation; they are not claimed as source rules. Paraphrased in own words; "
         "no code or article text copied.")

def obs(name, dataset, coverage, fields, access="public exchange/provider data; not in hand under an authorized manifest yet"):
    ref = f"dataset: {dataset} | coverage: {coverage} | fields: {fields} | access: {access}"
    return {"details": {"data_manifest": {"access": access, "coverage": coverage, "dataset": dataset, "fields": fields},
                        "data_manifest_ref": ref,
                        "evidence_note": "not in hand under an authorized manifest; registrable needs-evidence, blocks evaluation",
                        "status": "needs_evidence"},
            "evidence_class": "unavailable", "name": name}

def body(slug, title, hyp, scope, entry, exit_, risk, params, core, timeframe, inputs, observations,
         author, publisher, year, url, score, weighting_note=None):
    op = slug.replace("-", "_")
    return slug, {
        "evaluation_contract": {"descriptor_keys": ["retail_crypto_systems", op],
            "objectives": [{"direction": "max", "name": "net_sharpe_ratio"},
                           {"direction": "max", "name": "net_mean_excess_return"},
                           {"direction": "min", "name": "maximum_drawdown"},
                           {"direction": "min", "name": "annual_turnover"}],
            "protected_holdout_required": True},
        "expected_advantage": {"direction": "positive", "scope": scope,
            "target": "net_return_after_costs_vs_placebo_level_or_random_entry_baseline"},
        "falsifiers": [
            "Statistical/placebo: on a protected holdout, entries at the pinned signal do no better than placebo thresholds, shuffled clocks, or matched random entries with identical exit geometry after multiple-testing control within the intake family.",
            "Cost/regime: fees, spread, slippage, funding/borrow where applicable and adverse selection erase gross edge, or performance is confined to one volatility/trend regime and reverses outside it.",
            "Benchmark: versus spot buy-and-hold and a matched cash-days/exposure placebo on the protected holdout, net of switching costs; crypto beta alone is not edge."],
        "hypothesis": hyp,
        "mechanism": {
            "data_tier": "needs_evidence", "direction": "long_flat", "entry": entry,
            "entry_rule_type": op, "executability_status": f"needs_operator:{op}", "exit": exit_,
            "exit_rule_type": "pinned_exit", 
            "falsifier_specs": [
                {"alpha": None, "cost_model_ref": None, "falsifier_index": 0, "metric": "net_mean_excess_return",
                 "regime_window": "protected_holdout",
                 "status": "blocking_for_evaluation: alpha and cost_model_ref undeclared, not invented; pin with holdout before evaluation",
                 "threshold": 0},
                {"alpha": None, "cost_model_ref": None, "falsifier_index": 1, "metric": "net_mean_excess_return",
                 "regime_window": None,
                 "status": "blocking_for_evaluation: alpha and cost_model_ref undeclared, not invented; pin with holdout before evaluation",
                 "threshold": 0}],
            "family": "retail_crypto_systems", "family_id": "ascendancy-intake-programme-v1",
            "holdout_status": "undeclared_not_evaluable", "inputs": inputs, "market": "crypto_spot_btc_eth",
            "operator_requirements": [op], "parameters": params, "risk": risk,
            "structured_core": core, "timeframe": timeframe},
        "metadata": {"author": author, "mechanism_translation": TRANS, "publication_year": year,
            "publisher": publisher,
            "source_quality": {"peer_reviewed": False, "public_description_sufficient": True,
                "replicability": "moderate_pinned_rules_needs_evidence_data", "score_10": score,
                "tier": "practitioner_unreviewed"},
            "source_title": title, "source_url": url, "source_verified_against": "full_text"},
        "origin": "public_research", "required_observations": observations,
        "resource_budget": {"max_cost_units": 250, "max_evaluations": 20, "max_wall_seconds": 600},
        "source_commit": PIN, "source_repo": "reppiks490/Icarus", "title": title}

VAL = {"direction": "long_flat", "formation": "weekly_1_4", "holding": "until_signal_flip", "market": "crypto",
       "signal_operator": "threshold_cross", "timeframe": "weekly", "universe": "crypto_assets",
       "weighting": "scaled_exposure"}
BTC_D = obs("btc_spot_daily_ohlcv", "daily BTC/USD OHLCV, major spot venue pinned at evaluation",
            "BTC spot, daily UTC bars, multi-year incl. full cycles", "date, open, high, low, close, volume, venue")
ETH_D = obs("eth_spot_daily_ohlcv", "daily ETH/USD OHLCV, major spot venue pinned at evaluation",
            "ETH spot, daily UTC bars, multi-year", "date, open, high, low, close, volume, venue")

CANDS = [
 body("btc-cvdd-floor-accumulation-tranches",
  "Bitcoin CVDD floor accumulation: staged spot buys at or below 1.25x cumulative value-days-destroyed floor, trim above 3x",
  "A cumulative age-weighted coin-movement floor is claimed to mark cycle-bottom value where long-held coins changed hands at depressed prices.",
  "liquid_btc_spot_onchain_valuation",
  "Weekly check Sunday 00:00 UTC, first-published values, execute next daily open, spot BTC only, no leverage: target exposure one-third at weekly close at or below 1.25x CVDD, two-thirds at or below 1.1x, full at or below 1.0x. CVDD is cumulative daily coin-days-destroyed times price divided by network age in days and by 6,000,000, vendor and series pinned at evaluation. Thresholds are ingester calibration, not source rules; the 6,000,000 constant is an admitted historical fit.",
  "Hold through the 1.25x-3x hysteresis band; trim to zero after a weekly close above 3x CVDD. No maximum hold.",
  "The floor constant was fit to past bottoms and may fail; price can close far below the line for weeks in a structural regime change, and vendor CDD revisions move the line.",
  {"add_full_multiple": 1.0, "add_second_multiple": 1.1, "add_first_multiple": 1.25, "exit_multiple": 3.0, "cvdd_constant": 6000000},
  dict(VAL), "weekly", ["btc_cvdd_daily", "btc_spot_daily_ohlcv"],
  [obs("btc_cvdd_daily", "BTC CVDD series, vendor pinned at evaluation", "Bitcoin, daily, full history",
       "date, cvdd, coin_days_destroyed, price"), BTC_D],
  "CoinBoss", "CoinBoss", 2026, "https://www.coinboss.com/pro/i/cumulative-value-coin-days-destroyed", 5),

 body("btc-nvt-signal-valuation-bands",
  "Bitcoin NVT Signal bands: accumulate below 45, exit after four weekly closes above 150",
  "Market value relative to on-chain transaction throughput is claimed to flag when price runs far ahead of network usage.",
  "liquid_btc_spot_network_usage",
  "Weekly check Sunday 00:00 UTC, execute next daily open, spot BTC only, no leverage: enter/hold full exposure when NVT Signal (market cap divided by 90-day moving average of daily on-chain transfer value in USD, one pinned vendor series with its adjustment definition frozen) closes below 45; between 45 and 150 keep prior allocation, initial state flat.",
  "Exit to cash only after four consecutive weekly closes above 150. No maximum hold.",
  "Layer-2, ETF and custodial activity is invisible on-chain, biasing the ratio upward over time; thresholds drift across cycles and transfer-value definitions differ by vendor.",
  {"accumulate_below": 45, "exit_above": 150, "exit_confirm_weeks": 4, "transfer_value_ma_days": 90},
  dict(VAL), "weekly", ["btc_nvt_signal_daily", "btc_spot_daily_ohlcv"],
  [obs("btc_nvt_signal_daily", "BTC NVT Signal series, vendor and transfer-value definition pinned at evaluation",
       "Bitcoin, daily, multi-year", "date, market_cap, transfer_value_usd_90d_ma, nvt_signal",
       "provider data, possibly paid tier; not in hand under an authorized manifest yet"), BTC_D],
  "Block Digest", "Block Digest", 2026, "https://blockdigest.io/nvt-ratio-explained/", 5),

 body("btc-metcalfe-active-address-bands",
  "Bitcoin Metcalfe valuation bands: accumulate at or below the 0.25A active-address band, trim at or above 2A",
  "Value scaling with the square of daily active addresses is claimed to give user-count valuation bands that price mean-reverts between.",
  "liquid_btc_spot_network_users",
  "Weekly check Sunday 00:00 UTC, execute next daily open, spot BTC only, no leverage: target full exposure when price is at or below the 0.25A Metcalfe band, where band_A equals A times squared 365-day-smoothed daily active addresses divided by circulating supply, vendor series pinned at evaluation; half exposure between 0.25A and 2A, initial state flat. Band coefficients are fixed ingester/source multiples, not estimated parameters.",
  "Trim to zero at or above the 2A band. No maximum hold.",
  "Addresses are not users: batching, ETF custody and address reuse distort counts, and the band coefficients are arbitrary fixed multiples that may not survive regime change.",
  {"accumulate_band_multiple": 0.25, "exit_band_multiple": 2.0, "address_smoothing_days": 365},
  dict(VAL), "weekly", ["btc_metcalfe_bands_daily", "btc_spot_daily_ohlcv"],
  [obs("btc_metcalfe_bands_daily", "BTC daily active addresses, supply and Metcalfe bands, vendor pinned at evaluation",
       "Bitcoin, daily, multi-year", "date, active_addresses, supply, band_0_25a, band_2a"), BTC_D],
  "CryptoQuant", "CryptoQuant", 2026, "https://docs.cryptoquant.com/data-guide/network/metcalfe-price-valuation-bands", 7),

 body("btc-thermocap-multiple-tranches",
  "Bitcoin Thermocap Multiple tranches: full below 5x cumulative miner security spend, exit above 25x",
  "Market cap relative to cumulative USD value of all block rewards since genesis is claimed to mark cycle extremes against total security spend.",
  "liquid_btc_spot_security_spend",
  "Weekly check Sunday 00:00 UTC, execute next daily open, spot BTC only, no leverage: target full exposure below a 5x Thermocap Multiple (market cap divided by cumulative block-reward value, fee treatment and vendor definition pinned at evaluation), half exposure from 5x to 10x, keep prior allocation from 10x to 25x, initial state flat. Tranche thresholds are ingester calibration from source zones, not source trading rules.",
  "Exit to cash after a weekly close above 25x. No maximum hold.",
  "A slow cycle timer that can sit in the hold band for years; source overclaims calling every top and bottom, and fee-inclusive versus fee-exclusive definitions differ by vendor.",
  {"full_below_multiple": 5.0, "half_below_multiple": 10.0, "exit_above_multiple": 25.0},
  dict(VAL), "weekly", ["btc_thermocap_multiple_daily", "btc_spot_daily_ohlcv"],
  [obs("btc_thermocap_multiple_daily", "BTC thermocap and multiple series, vendor/definition pinned at evaluation",
       "Bitcoin, daily, full history", "date, market_cap, thermocap, thermocap_multiple"), BTC_D],
  "Onchain Decoded", "Onchain News", 2026,
  "https://onchainnews.blog/bitcoin-thermocap-explained-the-security-based-valuation-model-most-investors-ignore/", 4),

 body("btc-top-trader-long-short-divergence",
  "Bitcoin top-trader versus all-accounts long-short divergence: long spot when retail crowd is short and large accounts lean long",
  "Disagreement between headcount long-short ratios and size-weighted top-trader positioning is claimed to mark crowded retail positioning that fades.",
  "liquid_btc_spot_derivatives_positioning",
  "Daily check 00:00 UTC on Binance BTC perpetual long-short data, execute next daily open, spot BTC only, no leverage: enter full exposure when all-accounts long percentage is at or below the 20th percentile of its trailing 90 days and top-trader (top 20 percent by margin, position-weighted) long percentage minus all-accounts long percentage is at least plus 5 percentage points, for two consecutive days. Percentile thresholds are ingester pins.",
  "Exit when the top-minus-all gap closes to zero or below, all-accounts long percentage reaches its trailing 90-day median, or after 21 days, whichever first.",
  "Public long-short endpoints retain only about 30 days, so the 90-day rule needs self-collected history; top-trader shorts include hedges, and one venue may not represent the market.",
  {"all_account_percentile_max": 20, "gap_percentage_points_min": 5, "confirm_days": 2, "lookback_days": 90, "max_hold_days": 21},
  {"direction": "long_flat", "formation": "daily_1_5", "holding": "weeks_1_4", "market": "crypto",
   "signal_operator": "order_flow_imbalance", "timeframe": "daily", "universe": "crypto_assets",
   "weighting": "full_flat_binary"},
  "daily", ["btc_binance_long_short_ratios", "btc_spot_daily_ohlcv"],
  [obs("btc_binance_long_short_ratios", "Binance BTC perpetual all-accounts and top-trader long-short ratios, self-collected archive",
       "Binance BTC perp, daily, trailing 90 days minimum per signal",
       "date, all_account_long_pct, top_trader_long_pct",
       "public endpoint retains roughly 30 days; 90-day history must be self-collected, not in hand"), BTC_D],
  "CryptoResearch", "CryptoResearch", 2026, "https://cryptoresearch.news/long-short", 5),

 body("btc-taker-buy-sell-exhaustion-fade",
  "Bitcoin taker buy-sell exhaustion: long spot after aggressive perp selling extreme below the 50-day average",
  "An extreme of aggressive taker selling in perpetuals after a downtrend is claimed to mark seller exhaustion rather than continuation.",
  "liquid_btc_spot_derivatives_flow",
  "Daily check 00:00 UTC, execute next daily open, spot BTC only, no leverage: enter full exposure when Binance BTC-USDT perpetual daily taker buy volume divided by taker sell volume is at or below 0.85, its 7-day mean is below 0.95, and spot close is below the 50-day moving average. Venue and thresholds are ingester pins; the 0.85 print is a single historical anecdote in practitioner commentary.",
  "Exit when the 7-day mean ratio reaches 0.97 or above, the 30-day mean reaches 1.01 or above (crowded aggressive buying), or after 14 days, whichever first.",
  "Taker flow cannot distinguish opening from closing trades, one venue may not represent all flow, and extreme selling can continue lower in liquidation cascades.",
  {"daily_ratio_max": 0.85, "ma7_max": 0.95, "trend_ma_days": 50, "exit_ma7_min": 0.97, "exit_ma30_min": 1.01, "max_hold_days": 14},
  {"direction": "long_flat", "formation": "daily_1_5", "holding": "weeks_1_4", "market": "crypto",
   "signal_operator": "order_flow_imbalance", "timeframe": "daily", "universe": "crypto_assets",
   "weighting": "full_flat_binary"},
  "daily", ["btc_binance_taker_buy_sell_ratio", "btc_spot_daily_ohlcv"],
  [obs("btc_binance_taker_buy_sell_ratio", "Binance BTC-USDT perpetual taker buy and sell volumes, vendor pinned at evaluation",
       "Binance BTC-USDT perp, daily, multi-year", "date, taker_buy_volume, taker_sell_volume, ratio"), BTC_D],
  "CryptoQuant", "CryptoQuant", 2026, "https://docs.cryptoquant.com/data-guide/market/taker-buy-sell-volume-ratio", 5),

 body("btc-deribit-put-call-ratio-contrarian",
  "Bitcoin Deribit put-call volume ratio contrarian: accumulate above 1.05 five-day mean, de-risk below 0.50",
  "Options traded-volume mix is claimed to mark capitulation hedging at put-heavy extremes and call mania at the opposite extreme.",
  "liquid_btc_spot_options_flow",
  "Daily check 00:00 UTC, execute next daily open, spot BTC only, no leverage: enter/hold full exposure when the 5-day mean of Deribit BTC 24-hour put volume divided by call volume is above 1.05; between 0.50 and 1.05 keep prior allocation, initial state flat. Thresholds are ingester pins on practitioner zones.",
  "Exit to cash when the 5-day mean falls below 0.50. No maximum hold.",
  "Volume is not directional intent: put selling, spreads and rolls all count, expiry days spike volume, and historical ratio archives must be assembled before evaluation.",
  {"accumulate_above": 1.05, "exit_below": 0.5, "mean_days": 5},
  {"direction": "long_flat", "formation": "daily_1_5", "holding": "until_signal_flip", "market": "crypto",
   "signal_operator": "threshold_cross", "timeframe": "daily", "universe": "crypto_assets",
   "weighting": "full_flat_binary"},
  "daily", ["btc_deribit_put_call_volume", "btc_spot_daily_ohlcv"],
  [obs("btc_deribit_put_call_volume", "Deribit BTC option put and call traded volumes, archived daily",
       "Deribit BTC options, daily, multi-year", "date, put_volume, call_volume, put_call_ratio",
       "current 24h volume public via API; historical archive not in hand"), BTC_D],
  "Govind Satoshi", "SatoshiMacro", 2026, "https://satoshimacro.com/tools/crypto/derivatives/deribit-put-call-ratio/", 5),

 body("eth-validator-queue-ratio-regime",
  "Ethereum validator queue regime: full ETH only when exit-to-entry queue ratio is below 2 and shrinking, flat above 5",
  "A large validator exit queue relative to entries is claimed to signal queued supply overhang, while a shrinking queue marks that overhang clearing.",
  "liquid_eth_spot_staking_queue",
  "Weekly check Sunday 00:00 UTC on beacon-chain validator queue data, execute next daily open, spot ETH only, no leverage, no staking yield claimed: enter/hold full exposure only when exit-queue ETH divided by entry-queue ETH is below 2 and the exit queue has fallen for two consecutive weekly checks; between bands keep prior allocation, initial state flat. Thresholds are ingester calibration, not source rules.",
  "Move to cash when the ratio is above 5 and the exit queue exceeds 1,000,000 ETH. No maximum hold.",
  "Queued exits are not sell intent: custodian reorganizations and restaking can dominate the queue with no spot supply following, and the source is a news forecast piece, not a data provider.",
  {"enter_ratio_below": 2.0, "exit_ratio_above": 5.0, "exit_queue_eth_min": 1000000, "shrink_confirm_weeks": 2},
  {"direction": "long_flat", "formation": "weekly_1_4", "holding": "until_signal_flip", "market": "crypto",
   "signal_operator": "threshold_cross", "timeframe": "weekly", "universe": "crypto_assets",
   "weighting": "full_flat_binary"},
  "weekly", ["eth_validator_queue_weekly", "eth_spot_daily_ohlcv"],
  [obs("eth_validator_queue_weekly", "Ethereum beacon-chain validator entry and exit queues, public queue tracker pinned at evaluation",
       "Ethereum, weekly snapshots, since withdrawals enabled", "date, entry_queue_eth, exit_queue_eth, ratio"), ETH_D],
  "TradingNEWS", "TradingNEWS", 2026,
  "https://www.tradingnews.com/news/ethereum-price-forecast-eth-usd-holds-1521-floor-1624-break-glamsterdam-1750-usd-target", 4),
]

for slug, doc in CANDS:
    p = OUT/f"{slug}.json"
    assert not p.exists(), p
    p.write_text(json.dumps(doc, indent=2, sort_keys=True)+"\n")
    print("wrote", p.name)
