# Offline decision models

The twelve `decision.*` operations accept JSON objects and return ordinary data. They run on the Python standard library without access to files, a network, a solver service or a live account. A result depends entirely on the supplied preferences, scenarios and constraints. No real booking, vote, purchase or external action occurs.

## A worked example

[The workshop plan](../examples/orbit-decision.json) evaluates four hypothetical venues. Each row gives the utility of a venue in dry and rainy conditions. The signal table below records joint counts for the weather and a forecast. Using counts as probabilities assumes that the historical frequencies represent the new situation.

| Venue | Dry | Rain | Worst regret |
|---|---:|---:|---:|
| Garden | 10 | 0 | 9 |
| Courtyard | 4 | 7 | 6 |
| Hall | 1 | 9 | 9 |
| Annex | 2 | 3 | 8 |

| Observed weather | Forecast dry | Forecast rain |
|---|---:|---:|
| Dry | 8 | 2 |
| Rain | 1 | 9 |

The courtyard minimizes the worst utility loss at 6 and dominates the annex. The courtyard also wins for dry-weather probabilities from 2/5 through 7/13 inclusive. With an equal prior, fixing the venue in advance yields 5.5 expected utility. Choosing the garden after a dry forecast and the hall after a rainy forecast yields 8.15. This gives a gain of 2.65 before any cost of learning or switching. Perfect information would yield 9.5, a gain of 4.

The last step sends the regret rows to the existing native parallel-coordinates chart tool. With Node 24.22.3 the SVG was 3,792 bytes with SHA-256 `9dfea2d0790d3fed38f481510b2c3ee5a83e09b91e29144ef07cac2a03839e05`. Inputs are synthetic. Change the assertions along with the data when adapting the example.

## Input and result conventions

Indices start at zero. All arrays except project rule lists must be nonempty. Unless a different bound appears below, matrix lengths and widths are at most 64 and numbers are integers of magnitude at most 1,000,000. Numeric strings, booleans, inconsistent row widths and unexpected top-level keys fail. The contracts and runnable examples are in [decision.py](../orbit/decision.py). Decimal results use binary floating point at the JSON boundary.

| Route suffix | Inputs and limits | Results and interpretation |
|---|---|---|
| `frontier` | `values` by option and criterion, each within ±2,000,000. One `min` or `max` per criterion in `directions`. | Remove every nondominated row at once, repeat for all layers. Ties stay together. Each witness names a strictly dominating option, or null for a frontier row. |
| `regret` | `payoffs` by option and scenario. Higher is better. | Subtract each payoff from its scenario maximum. Return all row maxima and all options attaining the smallest maximum. No probability assumption. |
| `information` | `payoffs` by option and state, `counts` by state and signal. Each column has positive total mass. | `prior` is each option's average utility. `payoff` is the best prior mean. Posterior rows are indexed by signal. `conditional` includes all tied best choices per signal. Signal and perfect gains are relative to the best prior mean. |
| `sensitivity` | Benefit `values` by option and criterion, nonnegative `weights`, index `criterion`. The remaining weights must have positive sum. | Vary one normalized share from 0 to 1 while preserving the others' ratios. Intersect exact rational half-intervals from pairwise comparisons. Each closed interval permits ties, a point permits a tie at one share, null means the option never wins. |
| `projects` | Up to 16 nonnegative `costs`, signed `benefits`, integer `budget` from 0 to 16 million. `requires` contains [project, prerequisite] pairs. `excludes` contains incompatible pairs. Each list has at most n² entries. | Enumerate all subsets including the empty set. Break ties by lower cost, fewer items, then smaller bit mask. Inclusion loss compares the best plan to the best plan forced to include that project, or null if infeasible. Mutual prerequisites must be selected together. |
| `matching` | `allowed` matrix of zeros and ones. One assignment per row or column at most. | A maximum assignment, a same-size minimum vertex cover, a set of rows with the reported shortage of neighbors, and every essential edge. An edge is essential when removing it precludes a matching of the original size. No person identifiers required. |
| `rations` | Nonnegative `demands`, positive `weights` and divisible `supply` from 0 to 64 million. | Weighted max-min water filling in order of demand divided by weight, using exact fractions. Unsaturated rows have equal allocation per unit weight. Excess supply is left unallocated. |
| `timeline` | Up to 512 fixed half-open `windows`, signed `benefits` and nonnegative minimum `gap`. | Weighted interval dynamic programming with binary predecessor search. Selected indices are chronological. Occupied time omits gaps. On equal benefit retain the existing schedule. |
| `voting` | Up to 32 nonnegative integer `weights` at most 2,000 each, and `quota` between 1 and the smaller of the total weight and 2,000. | Count pivotal coalitions using generating-function coefficients by weight and size. Banzhaf shares normalize raw swings. Shapley-Shubik shares assume uniformly random voter orders. |
| `policy` | Up to 12 states and 12 actions. Integer `rewards` by state and action. Integer `transitions` by state, action and next state, each distribution totaling 100 percent. `terminal` values per state and `horizon` of 1 to 32 steps. | Backward induction with integer numerators scaled by powers of 100. Sum immediate rewards and final utility without discounting. Return starting values and one action per time and state in chronological order. Prefer lower action indices on exact ties. |
| `consensus` | Up to 64 strict `ballots`, each a permutation of the same 1 to 14 zero-based option indices. | Subset dynamic programming computes a Kemeny ranking with minimum total pairwise reversals. Return the lexicographically first winner, the count of all tied orders and the pairwise preference matrix. |
| `staffing` | Numeric `arrivals` and per-worker `service` rates from 1e-8 to 1e6 in consistent units. Numeric waiting `deadline` from 0 to 1e6 and `target` strictly between 0 and 1. Integer `limit` from 1 to 512. | Search stable worker counts using Erlang C. Return the first satisfying count or zero and infeasible. The target concerns starting service. The model assumes stationary Poisson arrivals, independent exponential service, a common queue and no abandonment. Floating-point comparisons near a threshold can change the chosen count. |

The earlier W08 `graph.matching` and `optimize.pareto_front` cover related subproblems. The new matching route checks edge necessity and supplies dual and shortage witnesses. The frontier route computes all layers with mixed optimization directions and dominance witnesses. The twelve IDs count registered contracts. They do not establish twelve globally unique methods across unseen external registries.

## Reproduce the checks

Run `python3 -IBS tests/test_orbit_decision.py -v` from the checkout. All 15 tests passed on Python 3.12.14 and 3.13.5 with a clean environment. The tests exhaust all 512 binary three-by-three compatibility matrices, including every maximum matching for each matrix. Other independent checks enumerate all 720 six-item orders for a consensus panel, all 64 three-period policies for a two-state case, complete voting orders and coalitions, feasible project subsets, and all subsets of 32 booking cases. The suite also checks domain refusals, information bounds, ties, size limits, service probabilities and allocation conservation. These tests validate the supplied models on controlled inputs. They do not predict real-world outcomes.
