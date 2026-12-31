"""Offline fictional DataCite receipt consistency and epistemic boundary."""
import copy,hashlib,json,platform
from pathlib import Path
from datacite_receipt import check,Refusal
doi="10.999999999/saffron-fixture"
stamp="2026-01-01T00:00:00.000001Z"
r=dict(expected_doi=doi.upper(),request_url="https://api.datacite.org/dois/"+doi,retrieved_at=stamp,http_status=200,content_type="application/vnd.api+json",response=dict(data=dict(id=doi,type="dois",attributes=dict(doi=doi.upper(),types=dict(resourceTypeGeneral="Dataset"),metadataVersion=2,state="findable",created="2025-12-31T23:59:59Z",updated=stamp))))
cases=[]
def attrs(q):return q["response"]["data"]["attributes"]
def positive(id,q,registered):
    got=check(q)
    expected=dict(status="receipt_consistent",source="DataCite Public REST API singleton (caller asserted)",source_url=q["request_url"],doi=doi,record_type="dois",resource_type_general="Dataset",state="findable",metadata_version=2,created="2025-12-31T23:59:59.000000Z",updated=stamp,registered=registered,missing_optional_fields=[] if registered else ["registered"],retrieved_at=stamp,linked_dataset_rights="unknown",dataset_content_version="not_collected",transport_authenticated=False,doi_existence_verified=False,historical_availability_verified=False)
    assert got==expected
    cases.append(dict(id=id,input=q,expected=expected,actual=got,status="PASS"))
positive("cutoff-equal-missing-registered",r,None)
q=copy.deepcopy(r);attrs(q)["registered"]="2026-01-01T00:00:00Z"
positive("registered-before-update",q,"2026-01-01T00:00:00.000000Z")
def negative(id,q,expected):
    try:check(q)
    except Refusal as e:
        assert str(e)==expected
        cases.append(dict(id=id,input=q,expected=expected,actual=str(e),status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
q=copy.deepcopy(r);attrs(q)["updated"]="2026-01-01T00:00:00.000002Z"
negative("one-microsecond-after-retrieval",q,"metadata_after_retrieval")
q=copy.deepcopy(r);attrs(q)["registered"]="2025-12-31T23:59:58.999999Z"
negative("registered-before-created",q,"metadata_chronology")
q=copy.deepcopy(r);attrs(q)["doi"]="10.999999999/other-fixture"
negative("attribute-doi-not-singleton",q,"attribute_doi_mismatch")
q=copy.deepcopy(r);attrs(q)["state"]="draft"
negative("not-public-findable",q,"public_findable_state_required")
q=copy.deepcopy(r);attrs(q)["metadataVersion"]=True
negative("boolean-version",q,"metadata_version")
print(json.dumps(dict(source_pin="83303f4eb1a165170e43f4a54a59eb66f258da96",source_sha256=hashlib.sha256(Path("datacite_receipt.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,counterfactual="A consistent caller-asserted record does not authenticate transport, DOI existence, historical availability or dataset rights.",limits="Fictional DOI-shaped strings only. No network request, real DOI or actual scholarly record verification."),sort_keys=True,indent=2))
