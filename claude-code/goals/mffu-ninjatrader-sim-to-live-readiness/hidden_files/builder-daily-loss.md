# MFFU Builder daily-loss threshold conflict

Gate: live qualification blocked until resolved by written MFFU clarification
or exact dated account agreement. Report to Dà only on resolution / official
guidance change.

## 2026-12-16 weekly check — UNRESOLVED, unchanged from 2026-12-14 baseline

Retrieval date for all claims below: 2026-12-16. Official MFFU sources only,
triangulated in two parallel legs (Builder guides/sales page; payout overview /
comparison / evaluation-simplified / terms).

### Claims table

| Source | Threshold claim (exact language) | Plan/size/stage scope | Page date | URL |
|---|---|---|---|---|
| Builder 25K guide | "Soft Daily Loss Limit (Soft Pause) \| $600" (eval, sim-funded; live table "Daily Loss Limit (Live) \| $600") | Builder 25K, all stages | upd 2026-11-12 | https://help.myfundedfutures.com/en/articles/17036130-builder-plan-25k-a-comprehensive-look |
| Builder 25K Legacy guide | "Daily Loss Limit \| None"; FAQ "Is there a Daily Loss Limit (DLL)?" / "No." | Builder 25K **Legacy only**, all stages | upd 2026-09-23 | https://help.myfundedfutures.com/en/articles/15862870-builder-plan-25k-legacy-no-dll |
| Builder 50K guide | "Daily Loss Limit \| $1,000 - soft pause"; "Yes. The Evaluation, Sim Funded and Live stage have a $1,000 soft pause DLL." | Builder 50K Default + Add-On, all stages | upd 2026-10-21 | https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide |
| Builder 100K guide | "Soft Daily Loss Limit (Soft Pause) \| $1,750" (live table $1,750) | Builder 100K, all stages | upd 2026-12-03 | https://help.myfundedfutures.com/en/articles/17005296-builder-plan-100k-comprehensive-guide |
| Builder 150K guide | "Soft Daily Loss Limit (Soft Pause) \| $2,500" (live table $2,500) | Builder 150K, all stages | upd 2026-12-03 | https://help.myfundedfutures.com/en/articles/17035331-builder-plan-150k-comprehensive-guide |
| Builder sales page | "Daily Loss Limit \| $1K soft pause (account survives)"; specs "Daily Loss Limit, $1,000, Soft pause"; "When your session hits $1,000 down for the day, trading pauses until the next session" | Builder, $50K specs; separate 25K/100K/150K amounts NOT FOUND on page | no date shown; comparison terms "as of May 18, 2026" | https://myfundedfutures.com/plans/builder |
| Traders Evaluation Simplified | "Daily Loss Limit \| $600 Soft-Pause \| $1,000 Soft-Pause \| $1,000 Soft-Pause" / "$1,750 Soft-Pause \| $2,500 Soft-Pause" | Builder **evaluation only**: 25K/50K/50K Add-On/100K/150K | dated 2026-09-24 | https://help.myfundedfutures.com/en/articles/11802636-traders-evaluation-simplified |
| **Payout Policy Overview** | **"No daily loss limits on Builder, Rapid or Pro plans"** | Builder/Rapid/Pro, **no size or stage qualifier** | upd 2026-12-03 | https://help.myfundedfutures.com/en/articles/13745661-payout-policy-overview-best-and-fastest-prop-firm-payouts |
| How It Works (comparison) | NOT FOUND — no DLL field/claim for Builder | — | no date shown | https://myfundedfutures.com/how-it-works |
| Terms and Conditions | NOT FOUND — no Builder mention, no numeric DLL; generic "Drawdown: Loss thresholds for the Account, including daily or trailing limits"; trading rules deferred to Simulated Trader Agreement/Appendices (precedence Appendix > Agreement > Terms) | all plans | no date shown | https://myfundedfutures.com/terms |
| Simulated Trader Agreement / Appendices | NOT FOUND — no public official text retrieved | Sim Funded | — | referenced from https://myfundedfutures.com/terms |

### Conflicts marked

1. **PRIMARY CONFLICT (unresolved, unchanged):** Payout overview (upd
   2026-12-03, among the newest sources) "No daily loss limits on Builder…"
   with no size/stage qualifier vs every current Builder guide + sales page +
   evaluation-simplified listing soft-pause DLLs $600/$1,000/$1,750/$2,500.
   Neither side retracted or qualified since 2026-12-14.
2. Legacy 25K "None" is scoped to the legacy variant — explains history, does
   not resolve the current-plan conflict.
3. Minor stage-scope wording: 25K/100K/150K guides' explanatory section says
   soft DLL "applies during both the Evaluation and Sim Funded stages" while
   their Live tables separately list the same amount as Live DLL.
4. How-it-works silent; Terms/agreement give no public threshold — the
   highest-precedence documents are not publicly retrievable.

### Repo cross-check (read-only, reppiks490 only, 2026-12-16)

`reppiks490/Icarus` `docs/integrations/MFFU.md` (line 50): "Builder daily-loss
rule: current MFFU sources conflict… ICARUS now leaves the Builder daily-loss
threshold unset, shows both source claims, and adds
`MFFU_BUILDER_DAILY_LOSS_RULE_CONFLICT`; neither claim is used for enforcement.
The exact dated account agreement or written MFFU clarification must resolve
this before qualification." Cites Builder 50K guide, evaluation-simplified,
payout overview.
**Divergence: none.** Repo encoding matches the official-source state; no
threshold is enforced off either claim. (Code search returned
incomplete/empty; doc read directly instead.)

### Draft clarification question for MFFU support (not sent)

> Subject: Builder plan daily loss limit — conflicting published guidance
>
> Your Builder plan guides list a soft-pause daily loss limit ($600 on 25K,
> $1,000 on 50K, $1,750 on 100K, $2,500 on 150K, across Evaluation, Sim
> Funded, and Live), and the Builder plan page states a "$1,000 soft-pause
> daily loss limit." However, your Payout Policy Overview (updated Dec 3,
> 2026) states "No daily loss limits on Builder, Rapid or Pro plans" with no
> size or stage qualifier.
>
> Please confirm in writing, for a newly purchased Builder account at each
> size and stage (Evaluation / Sim Funded / Live): (1) does a daily loss
> limit apply, (2) the exact amount, (3) whether hitting it is a soft pause
> until the next session or a breach, and (4) which published page is
> correct. Please also confirm whether the answer differs for the legacy
> Builder 25K No-DLL variant.

Sending is Dà's call (outward contact); draft held here.

### Disposition

- No resolution, no guidance change → no chat report to Dà per task rule;
  no gate-checklist change (Builder DLL gate stays open).
- Next owner+deliverable+dependency: Muse (next weekly run) re-check payout
  overview + Builder guides for retraction/qualification; dependency:
  official page updates or Dà sending the draft clarification above.
  Legion/Pepe/dot review matrix: no new claim to review this cycle.
- No Astra-path edits, no live arming, no invented numbers.

## 2026-12-23 weekly check — UNRESOLVED, unchanged from 2026-12-16

Retrieval date for all claims below: 2026-12-23. Official MFFU sources only,
triangulated in three parallel legs (roles 8 Builder daily-loss investigator:
guides; 7 MFFU rules researcher: payout/sales/evaluation/how-it-works/terms +
new-clarification search; 15 Evidence/citation checker: repo cross-check).

### Claims table (2026-12-23)

| Source | Threshold claim (exact language) | Plan/size/stage scope | Page date | URL |
|---|---|---|---|---|
| Builder 25K guide | "Soft Daily Loss Limit (Soft Pause) \| $600"; live "Daily Loss Limit (Live) \| $600"; FAQ "Yes. There is a $600 Soft Daily Loss Limit" | Builder 25K, all stages | upd 2026-11-12 | https://help.myfundedfutures.com/en/articles/17036130-builder-plan-25k-a-comprehensive-look |
| Builder 25K Legacy guide | "Daily Loss Limit \| None"; live "None"; FAQ "Is there a Daily Loss Limit (DLL)?" / "No." | Builder 25K Legacy only, all stages | upd 2026-09-23 | https://help.myfundedfutures.com/en/articles/15862870-builder-plan-25k-legacy-no-dll |
| Builder 50K guide | "Daily Loss Limit \| $1,000 - soft pause"; FAQ "Yes. The Evaluation, Sim Funded and Live stage have a $1,000 soft pause DLL." | Builder 50K Default + Add-On, all stages | upd 2026-10-21 | https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide |
| Builder 100K guide | "Soft Daily Loss Limit (Soft Pause) \| $1,750"; live $1,750 | Builder 100K, all stages | upd 2026-12-03 | https://help.myfundedfutures.com/en/articles/17005296-builder-plan-100k-comprehensive-guide |
| Builder 150K guide | "Soft Daily Loss Limit (Soft Pause) \| $2,500"; live $2,500 | Builder 150K, all stages | upd 2026-12-03 | https://help.myfundedfutures.com/en/articles/17035331-builder-plan-150k-comprehensive-guide |
| Builder sales page | "Daily Loss Limit \| $1K soft pause (account survives)"; "When your session hits $1,000 down for the day, trading pauses until the next session — but the account is not breached" | Builder $50K specs; other sizes NOT FOUND on page | no date; terms "as of May 18, 2026" | https://myfundedfutures.com/plans/builder |
| Traders Evaluation Simplified | "Daily Loss Limit \| $600 Soft-Pause \| $1,000 Soft-Pause \| $1,000 Soft-Pause" / "$1,750 Soft-Pause \| $2,500 Soft-Pause" | Builder evaluation only: 25K/50K/50K Add-On/100K/150K | dated 2026-09-24 | https://help.myfundedfutures.com/en/articles/11802636-traders-evaluation-simplified |
| **Payout Policy Overview** | **"No daily loss limits on Builder, Rapid or Pro plans"** | Builder/Rapid/Pro, no size/stage qualifier | upd 2026-12-03 | https://help.myfundedfutures.com/en/articles/13745661-payout-policy-overview-best-and-fastest-prop-firm-payouts |
| How It Works | NOT FOUND — no Builder DLL field (generic "No daily lockouts" testimonial only) | — | no date | https://myfundedfutures.com/how-it-works |
| Terms and Conditions | NOT FOUND — no Builder mention, no numeric DLL; generic "Drawdown: Loss thresholds for the Account, including daily or trailing limits"; rules deferred to Simulated Trader Agreement/Appendices | all plans | no date | https://myfundedfutures.com/terms |

New-clarification search (official MFFU domains, since 2026-12-16): no new
clarification/retraction found; only already-known pages plus older blog
"Daily Loss Limits Explained". Terms page now shows Section 30 "Blue Row
Desk" (Sim Funded purchased on/after 2026-12-23) — no Builder DLL threshold,
does not resolve conflict; page undated so addition date unestablished.

### Conflicts marked

1. **PRIMARY CONFLICT (unresolved, unchanged):** Payout overview "No daily
   loss limits on Builder…" (no qualifier) vs all current Builder guides +
   sales page + evaluation-simplified soft-pause DLLs
   $600/$1,000/$1,750/$2,500. Neither side retracted/qualified since 2026-12-16.
2. Legacy 25K "None" remains legacy-scoped; does not resolve current conflict.
3. Stage-scope wording (25K/100K/150K explanatory text Eval+Sim Funded vs Live
   tables same amount) persists unchanged.

### Repo cross-check (read-only, reppiks490 account 52796e9d0e2f4a70b3ce39227039c4f5 only, 2026-12-23)

`reppiks490/Icarus` `docs/integrations/MFFU.md` (blob
d883f7db4704a4e5a39e4d8220cc7ad2be31a274): "Builder daily-loss rule: current
MFFU sources conflict… ICARUS now leaves the Builder daily-loss threshold
unset, shows both source claims, and adds
`MFFU_BUILDER_DAILY_LOSS_RULE_CONFLICT`; neither claim is used for
enforcement. The exact dated account agreement or written MFFU clarification
must resolve this before qualification." Same three cited sources as
2026-12-16. **Divergence: none; unchanged.**

### Draft clarification

2026-12-16 draft above retained verbatim as current draft (not sent; sending
is Dà's call — outward contact).

### Disposition

- No resolution, no guidance change → no chat report to Dà per task rule;
  gate-checklist unchanged (Builder DLL gate stays open).
- Next owner+deliverable+dependency: Muse (next weekly run) re-check payout
  overview + Builder guides; dependency: official page updates or Dà sending
  draft clarification. Review matrix: no new claim to review this cycle, so
  no #334 coordination comment posted (nothing new for Pepe/Legion/dot).
- No Astra-path edits, no live arming, no invented numbers.
