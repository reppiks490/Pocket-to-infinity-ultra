"""Read-only host availability declarations and narrow cross-transport observations.

Receiving host declarations are premises supplied by trusted operator, never verified
connection or authorization. No dispatch, credentials, installs, network, or new grants.
A matched subset of public metadata is not proof of equivalent connector capabilities.
"""
from host_negotiation import Rejected, GITHUB_REPO, POLICIES, PUBLIC_FALLBACKS, exact_name, declaration_sha256, _index, REF, HEX, sha256, canonical
from host_registration import identifier, GEN
import hmac
TRANSPORTS=frozenset(('native_connector','local_stdio','operator_http','unavailable'))
CONNECTIONS=frozenset(('OWNER_CONNECTED','DISCONNECTED','UNKNOWN'))
def _base(tool):
    return {'tool_name':tool,'execution_authorized':False,'automatic_dispatch':False,'automatic_fallback':False,
            'connection_verified':False,'equivalent':False,'new_grants':0}
def inspect_transport(snapshot,tool,expected_fingerprint):
    """Pure handshake report; partial inventory means unobserved, not unavailable."""
    base=_base(tool if isinstance(tool,str) else None)
    try:
        exact_name(tool)
        if not isinstance(expected_fingerprint,str) or not HEX.fullmatch(expected_fingerprint):raise Rejected('reviewed fingerprint required')
        required={'schema_version','adapter_id','session_id','generation','transport','connection','inventory_scope','declarations'}
        if not isinstance(snapshot,dict) or set(snapshot)!=required or type(snapshot['schema_version']) is not int or snapshot['schema_version']!=1:raise Rejected('unsupported transport declaration')
        identifier(snapshot['adapter_id']);identifier(snapshot['session_id']);identifier(snapshot['generation'],GEN)
        transport=snapshot['transport'];conn=snapshot['connection'];scope=snapshot['inventory_scope']
        if transport not in TRANSPORTS or conn not in CONNECTIONS or scope not in ('partial','complete'):raise Rejected('unsupported transport state')
        if transport=='unavailable' and conn=='OWNER_CONNECTED':raise Rejected('contradictory transport state')
        rows=snapshot['declarations']
        if not isinstance(rows,list) or sum(len(r.get('declaration','')) if isinstance(r,dict) and isinstance(r.get('declaration'),str) else 0 for r in rows)>16_000_000:raise Rejected('declaration budget')
        if any(not isinstance(r,dict) or set(r)!={'name','declaration'} or not isinstance(r['declaration'],str) for r in rows):raise Rejected('exact declaration rows required')
        visible=_index(rows);obs=visible.get(tool)
        if conn=='DISCONNECTED' or transport=='unavailable':status='HOST_DISCONNECTED'
        elif conn=='UNKNOWN':status='TRANSPORT_UNCONFIRMED'
        elif obs is None:status='NOT_DECLARED_BY_HOST' if scope=='complete' else 'NOT_OBSERVED'
        elif not hmac.compare_digest(obs,expected_fingerprint):status='DECLARATION_DRIFT'
        else:status='DECLARATION_VISIBLE'
        return {**base,'status':status,'declared_transport':transport,'declared_connection':conn,'inventory_scope':scope,
                'session_id':snapshot['session_id'],'generation':snapshot['generation'],
                'inventory_sha256':sha256(sorted(visible.items())),'observed_declaration_sha256':obs,
                'reviewed_declaration_sha256':expected_fingerprint,'reviewed_probe_policy_available':tool in POLICIES,
                'separate_public_option':PUBLIC_FALLBACKS.get(tool),'requires_fresh_operator_confirmation':True}
    except (Rejected,TypeError,ValueError,KeyError,OverflowError):
        return {**base,'status':'REFUSED'}
def compare_public_repo(host,public,expected_fingerprint):
    """Compare narrow public fields of two independent observations; never invoke either.

    This is an observation/contract cross-check, not cryptographic attestation,
    session authorization, connector replacement, or proof the host broker ran.
    """
    base={**_base(GITHUB_REPO),'host_broker_invocation_verified':False,'provider_receipt_signature_verified':False}
    try:
        if not isinstance(host,dict) or not isinstance(public,dict) or len(canonical(host))>262144 or len(canonical(public))>262144:raise Rejected('invalid observation')
        if host.get('tool')!=GITHUB_REPO or host.get('observation_origin')!='actual_dot_registered_github_connector':raise Rejected('unsupported host observation')
        if not isinstance(expected_fingerprint,str) or not HEX.fullmatch(expected_fingerprint):raise Rejected('reviewed fingerprint required')
        observed=declaration_sha256(GITHUB_REPO,host.get('declaration'))
        if not hmac.compare_digest(observed,expected_fingerprint):return {**base,'status':'DECLARATION_DRIFT','observed_declaration_sha256':observed}
        if public.get('route')!='github.repository' or public.get('source')!='https://api.github.com' or public.get('status')!='EXECUTED' or public.get('mode')!='execute' or public.get('attempted') is not True or public.get('evidence_grade')!='observed_public_read' or public.get('route_kind')!='public_read' or public.get('execution_permitted') is not True:raise Rejected('not a reviewed public receipt')
        if any(public.get(k) is not False for k in ('production_write_authorized','paid_call_authorized','trading_authorized')):raise Rejected('unsafe receipt flags')
        target='octocat/Hello-World'
        if public.get('input_sha256')!=sha256({'repo':target}) or public.get('result_sha256')!=sha256(public.get('result')):raise Rejected('public receipt hash mismatch')
        h=host.get('observed_public_fields');p=public.get('result')
        if not isinstance(h,dict) or not isinstance(p,dict) or h.get('repository_full_name')!=target or h.get('visibility')!='public' or p.get('full_name')!=target or p.get('private') is not False:raise Rejected('wrong or private identity')
        hb=h.get('default_branch');pb=p.get('default_branch')
        if not isinstance(hb,str) or not REF.fullmatch(hb) or not isinstance(pb,str) or not REF.fullmatch(pb):raise Rejected('invalid branch identity')
        left={'repository':target,'visibility':'public','default_branch':hb};right={'repository':target,'visibility':'public','default_branch':pb}
        if 'archived' in h and h['archived'] is not None:
            if type(h['archived']) is not bool or type(p.get('archived')) is not bool:raise Rejected('archive state invalid')
            left['archived']=h['archived'];right['archived']=p['archived']
        same=sorted(k for k in left if left[k]==right[k]);diff=sorted(k for k in left if left[k]!=right[k])
        return {**base,'status':'PUBLIC_FIELD_CONFLICT' if diff else 'MATCHED_NARROW_PUBLIC_FIELDS',
                'matched_fields':same,'conflicting_fields':diff,'host_projection':left,'public_projection':right,
                'declaration_sha256':observed,'public_result_sha256':public['result_sha256'],
                'comparison_sha256':sha256([left,right]),'host_only_fields_omitted':True,'time_alignment_proven':False}
    except (Rejected,TypeError,ValueError,KeyError,OverflowError):return {**base,'status':'REFUSED'}

# Reviewed in the exact v16 source registry and independently compared against the
# current host declaration. Portable exports intentionally omit declaration text.
# This pin supports observational comparison only; it never authorizes execution.
REVIEWED_GITHUB_REPO_FP='d6b2d0fe5b6cdd9d851a36af752310721f95d2d56c0bf54cd4838f678f54255f'
def reviewed_public_repo_pin(registry):
    if not isinstance(registry,dict) or not isinstance(registry.get('actions'),list) or len(registry['actions'])>20000:raise Rejected('invalid bounded registry')
    rows=[x for x in registry['actions'] if isinstance(x,dict) and x.get('name')==GITHUB_REPO]
    if len(rows)!=1:raise Rejected('historical tool missing or ambiguous')
    observed=_index(rows,historical=True)[GITHUB_REPO]
    if observed is None:
        desc=rows[0].get('description')
        if isinstance(desc,str) and ('declare const tools:' in desc or 'exec tool declaration:' in desc):raise Rejected('malformed historical declaration')
        return REVIEWED_GITHUB_REPO_FP,'source_reviewed_pin_portable_registry_declaration_not_present'
    if not hmac.compare_digest(observed,REVIEWED_GITHUB_REPO_FP):raise Rejected('historical declaration drift')
    return observed,'exact_historical_registry_declaration'
