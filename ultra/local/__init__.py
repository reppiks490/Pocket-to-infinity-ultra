"""Only explicitly bound, first-party local operations are callable here."""
from . import analytics, facts, validator_build, doc_retrieval, ledger_tools, source_graph, visualization_artifacts, visualization_advanced
from .contracts import Refused, canonical, digest, fields, inspect_input

ROUTES = {}
for module in (analytics, facts, validator_build, doc_retrieval, ledger_tools, source_graph, visualization_artifacts, visualization_advanced):
    for name, op in module.routes().items():
        if op.kind != "local_compute" or name in ROUTES:
            raise RuntimeError("Invalid local binding")
        ROUTES[name] = op


def describe(name):
    if type(name) is not str or name not in ROUTES:
        raise Refused("Unknown local route.")
    op = ROUTES[name]
    return {"route":name, "kind":op.kind, "description":op.description, "input_schema":op.input_schema}


def normalized(name, args):
    if type(name) is not str or name not in ROUTES:
        raise Refused("Unknown local route. Use local-routes for discovery.")
    fields(args, [], args if type(args) is dict else ())
    inspect_input(args)
    return ROUTES[name].validate(args)


def dispatch(name, args, run=False):
    """Use a normalized request digest so task receipts can be checked by replay."""
    attempted = False
    try:
        if type(run) is not bool:
            raise Refused("Authorization must be a boolean.")
        clean = normalized(name, args)
        result = dict(route=name, status="READY_TO_TEST", attempted=False,
                      input_sha256=digest(clean), trading_authorized=False,
                      paid_call_authorized=False, production_write_authorized=False)
        if run:
            attempted = True
            output = ROUTES[name].compute(clean, None)
            if len(canonical(output)) > 512000:
                raise Refused("Result too large. Split the supplied data.")
            result.update(status="EXECUTED", attempted=True, result=output, result_sha256=digest(output))
        return result
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, ArithmeticError, RecursionError) as exc:
        return dict(status="FAILED" if attempted else "REFUSED",attempted=attempted,
                    reason=str(exc) if isinstance(exc,Refused) else "Check input type, size and schema.")
