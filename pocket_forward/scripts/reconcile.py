"""Reconcile the local sources and the v13 registry while preserving its archived data."""
import gzip,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
path=root/'remote-registry.json.gz'
data=json.loads(gzip.decompress(path.read_bytes()))
ad=data['adapters']['adapters']
ft=data['frontier_capabilities']['capabilities']
recipe=next((x for x in ad if x['name'].endswith('composition recipe')),None)
if recipe:
 ad.remove(recipe)
 data['recipes']=[{**recipe,'kind':'recipe','access_route':recipe['command']}]
for name in ['Goedel-Prover-V2-8B','DeepSeek-Math-V2']:
 x=next(r for r in ad if r['name']==name)
 g=name.startswith('Goedel')
 x.update(command=x['install']+' --revision '+x['revision']+('. Load through Transformers or vLLM. Compile each candidate in the project’s Lean 4 environment.' if g else '. Follow the DeepSeek V3.2-Exp inference guide linked on the model card.'),capability='Draft a formal proof and check each step with Lean 4 compiler feedback.' if g else 'Generate mathematical arguments and critique them with a separate verification pass.',requirements='8B weights, sufficient inference memory and Lean 4 with matching libraries.' if g else 'High compute and substantial GPU memory. Check proof assumptions independently.')
 if not any(r['name']==name for r in ft):
  ft.append(dict(name=name,domain='mathematics and theorem proving',source_url=x['url']+'/tree/'+x['revision'],revision=x['revision'],license=x['license'],access_route=x['command'],requirements=x['requirements'],capability=x['capability'],verification='Model card reviewed. Weights separate. Benchmark results are publisher-reported.'))
for x in ad+ft:
 n=x['name']
 def route(text):x['access_route' if 'domain' in x else 'command']=text
 if n=='Nox':
  x['requirements']='Limit scanning to the approved workspace. The MCP actions baseline_add, baseline_add_many and plugin_install require explicit human confirmation.'
 if n=='zizmor':route('uvx "zizmor@1.33.1" .github/workflows')
 if n=='OpenSSF Scorecard':route('Use the v5.7.0 binary from https://github.com/ossf/scorecard/releases/tag/v5.7.0 then run scorecard --repo=github.com/OWNER/REPO')
 if n=='CadQuery':
  route('mamba install -c conda-forge cadquery=2.8.0')
  x['requirements']='Choose Python 3.11 or 3.12 for the overlap between package metadata and published pip guidance. Conda or mamba is recommended for the OCP and OpenCASCADE dependencies.'
 if n=='FEniCSx / DOLFINx':
  route('Linux or macOS · conda create -n fenicsx-env -c conda-forge fenics-dolfinx mpich pyvista. Windows · use the DOLFINx 0.12 pip instructions at https://fenicsproject.org/download/')
  x['requirements']='Check solver and MPI support for the target platform. Distributed jobs require matching cluster libraries.'
  x['docs']='https://fenicsproject.org/download/'
 if n=='LiteLLM':route('Use a patched and verified release. Reviewed SDK reference · uv add litellm==1.115.1. Keep gateways private with authentication and restricted egress.')
 if n=='FLUX.1-schnell':x['requirements']='Hub sign-in and access-term acceptance are required before download. Storage and VRAM depend on precision and resolution.'
 if n=='Biopython':x['requirements']='Python 3.10+ and NumPy. Individual source files can have additional license terms.'
 if n=='Pocket to Infinity local MCP':x.update(version='1.0.0',status='Original local lookup wheel. Use pocket-execution for execution.')
 if n=='NVIDIA NOCA':x.update(url='https://github.com/NVIDIA/NOCA/tree/0807956d52a0da2664259973ceb5d1e9122dd00f',capability='Connect a computer-use agent to scoped controllers and a model endpoint.',requirements='Linux, OpenShell, controller and model endpoint. The Python supervision suite failed closed on the original host without Landlock.')
 if n=='Serena':x['capability']='Trace symbol references across a codebase before making a targeted edit.'
 if n=='Ruflo':x['capability']='Coordinate specialist agents on a shared task and keep their findings between stages.'
 if n.startswith('REA ('):x['capability']='Map entry points and dependencies in a project to explain how its parts work together.'
assert len(ad)==89 and len(ft)==68 and len(data['recipes'])==1
for x in data['public_ecosystem']['github']:
 if x.get('repository')=='CadQuery/cadquery':x['license_note']='Apache-2.0 per v2.8.0 package. The GitHub metadata is inconclusive.'
for x in ad:
 for r in data['public_ecosystem']['github']:
  if (x.get('url') or '').startswith(r['url']+'/') and x.get('command') and x['name'] in ['CadQuery','FEniCSx / DOLFINx','zizmor','OpenSSF Scorecard','LiteLLM']:r['access_route']=x['command']
data['version']='0.11.0'
path.write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
if len(sys.argv)>1:
 out=Path(sys.argv[1])
 for key,name in [('adapters','adapter-catalog'),('frontier_capabilities','frontier-capabilities'),('public_ecosystem','public-ecosystem-sources'),('recipes','recipes')]:
  (out/(name+'.json')).write_text(json.dumps(data[key],ensure_ascii=False,indent=2)+'\n')
print('Reconciled',len(ft),len(ad),len(data['recipes']))
