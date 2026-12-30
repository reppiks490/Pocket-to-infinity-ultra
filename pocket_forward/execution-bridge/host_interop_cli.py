"""Offline non-granting interoperability report; no network or dispatch."""
import argparse,json
from host_negotiation import GITHUB_REPO,_index,Rejected
from host_reconcile_cli import load_json
from host_interop import compare_public_repo,inspect_transport,reviewed_public_repo_pin
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('registry');p.add_argument('host_observation');p.add_argument('public_receipt')
 a=p.parse_args()
 try:
  registry=load_json(a.registry,compressed=True);fp,pin_source=reviewed_public_repo_pin(registry)
  host=load_json(a.host_observation,max_bytes=262144);public=load_json(a.public_receipt,max_bytes=262144)
  # Actual host session identity and connection aren't attested by a metadata read.
  snapshot={'schema_version':1,'adapter_id':'observation-only','session_id':'not-attested','generation':'observation-only','transport':'native_connector','connection':'UNKNOWN','inventory_scope':'partial','declarations':[{'name':GITHUB_REPO,'declaration':host['declaration']}]}
  report={'pin_source':pin_source,'scope':'observational comparison; no host broker or grant','transport':inspect_transport(snapshot,GITHUB_REPO,fp),'overlap':compare_public_repo(host,public,fp)}
  print(json.dumps(report,indent=2));return int(report['overlap']['status']!='MATCHED_NARROW_PUBLIC_FIELDS')
 except (Rejected,ValueError,OSError,KeyError,TypeError):p.exit(2,'Invalid bounded observation or historical pin\n')
if __name__=='__main__':raise SystemExit(main())
