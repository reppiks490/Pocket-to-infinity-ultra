# Portable synthetic score threshold arithmetic (ECMAScript)
Pure dependency-free ES module, tested using Node. Import evaluateScore and supply a parsed object of safe integer points, maximum ≤10^12, threshold percent decimal string and explicit rounding mode. Uses BigInt rational arithmetic, no floating point score computation, no DOM/network/dispatch. Source counterpart to earlier Python score_round.py; exact worked output checked. JSON parser behavior is not equivalent: JS parsed integer-valued numbers cannot distinguish lexical 1 from 1.0, and raw duplicate JSON keys require separate validation. No actual browser, installed Pocket, grades or student data.

`node --test test_score_round.mjs`

The accompanying Python source and example pin the fixed prior contract for later differential tests.
