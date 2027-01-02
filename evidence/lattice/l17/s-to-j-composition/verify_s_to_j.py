"""Fixed synthetic S -> J acceptance. No configurable dispatch or raw envelope output."""
import copy, hashlib, json, os, pathlib, subprocess, sys, tempfile
S='portable_lattice/l07/explicit-reference-handoff-compiler/compile_handoff.py'
G='portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py'
P='portable_lattice/l17/declared-path-evidence-contract/path_contract.py'
I='portable_lattice/l17/parallel-nomination-coverage-contract/parallel_nomination.py'
J='portable_lattice/l17/reference-nomination-coverage/reference_nomination.py'
FIXTURE='portable_lattice/l07/explicit-reference-handoff-compiler/cross-permissive.json'
EXPECTED='portable_lattice/l07/explicit-reference-handoff-compiler/cross-permissive.expected.json'
CELLS=('c0p0','c0p1','c1p0','c1p1')
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
    directory=pathlib.Path(__file__).resolve().parent
    root=directory.parents[3]
    manifest=(directory/'SOURCE_PINS.json').read_bytes()
    assert sha(manifest)=='3ff97b3c73f4795835d4eec877cf6f8a8e2b7dd6f4a6d727e49096b41c034923'
    prereg=(directory/'PREREGISTRATION.json').read_bytes()
    assert sha(prereg)=='fd3628a69af797acc3598573c39caa02b166f4aa055aeb48e286347b838ab423'
    pins=json.loads(manifest);oracle=json.loads(prereg);held={}
    for x in pins['runtime']+pins['fixtures']:
        p=pathlib.PurePosixPath(x['path'])
        assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
        f=root/x['path'];assert not f.is_symlink()
        b=f.read_bytes()
        assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob']
        held[x['path']]=b
    assert len(held)==12 and len(pins['runtime'])==10
    env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'}
    ledger=[]
    with tempfile.TemporaryDirectory(prefix='lattice-s-j-') as d:
        local=pathlib.Path(d)
        for x in pins['runtime']:
            f=local/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(held[x['path']])
        def actual(entry,q,scope):
            assert entry in (S,G,P,I,J)
            raw=q if isinstance(q,bytes) else canon(q)
            r=subprocess.run([sys.executable,'-I','-B',str(local/entry)],cwd=local,env=env,input=raw,capture_output=True,timeout=300)
            assert r.returncode==0 and not r.stderr,(scope,r.returncode)
            report=json.loads(r.stdout);assert canon(report)+b'\n'==r.stdout
            ledger.append({'stage':entry,'scope':scope,'request_sha256':sha(raw),'stdout_sha256':sha(r.stdout)})
            return report,r.stdout
        s,sb=actual(S,held[FIXTURE],'explicit compiler')
        assert sb==held[EXPECTED] and s['compiled_envelope_emitted'] and s['compiled_envelope_contains_caller_literal_data_not_sanitized'] and not s['externally_shared']
        envelope=s['compiled_reference_handoff']
        assert s['stage_ledger']['compiled_handoff_request_sha256']==sha(canon(envelope['request']))
        assert envelope['stdout_sha256']==s['stage_ledger']['compiled_handoff_stdout_sha256']
        fr=lambda n,d:{'numerator':n,'denominator':d}
        a={'parent_dataset_id':'source-a','step_id':'join-step','child_dataset_id':'target-c','min_traversal_fraction':fr(1,2)}
        b={'parent_dataset_id':'parent-b','step_id':'join-step','child_dataset_id':'target-c','min_traversal_fraction':fr(1,2)}
        policies=[[a],[a,b]] # predeclared literal synthetic policy sets, not inferred routes
        cells={}
        for cell in CELLS:
            binding=envelope['request']['graph_cells'][cell]
            graph=binding['request']
            gr,gb=actual(G,graph,cell)
            assert sha(gb)==binding['stdout_sha256']
            pp=[]
            for j,noms in enumerate(policies):
                request={'graph_request':graph,'graph_receipt_sha256':sha(gb[:-1]),'nominations':noms,'min_all_checked_pass_fraction':fr(0,1),'min_any_nominated_checked_pass_fraction':fr(0,1)}
                pr,pb=actual(P,request,cell+':'+str(j))
                pp.append({'request':request,'stdout_sha256':sha(pb)})
            iq={'policies':pp,'minimum_covering_policies_per_path':2,'min_path_fraction':fr(1,2)}
            ir,ib=actual(I,iq,cell)
            cells[cell]={'request':iq,'stdout_sha256':sha(ib)}
        q={'reference_handoff':envelope,'policy_cells':cells}
        jr,jb=actual(J,q,'actual S-to-J consumer')
        assert jr['reference_handoff_stdout_sha256']==envelope['stdout_sha256'] and jr['request_sha256']==sha(canon(q))
        assert [x['cell'] for x in jr['cells']]==list(CELLS)
        assert [x['joint_support']['known_count'] for x in jr['cells']]==oracle['expected_known_support']
        assert [x['joint_support']['evidence_ceiling_count'] for x in jr['cells']]==oracle['expected_ceiling_support']
        assert [x['joint_support']['disposition'] for x in jr['cells']]==oracle['expected_dispositions']
        assert all(x['declared_path_count']=='2' and x['structurally_insufficient_paths']=='1' for x in jr['cells'])
        assert all(jr[k] is False for k in ('action_performed','actual_lineage_verified','authorization_granted','causal_effect_inferred','independent_corroboration_verified','raw_ids_emitted','route_selected'))
        assert not any(x in jb for x in (b'source-a',b'parent-b',b'target-c',b'join-step'))
        # Independently valid c0p0 policy receipt cannot substitute for c0p1.
        bad=copy.deepcopy(q);bad['policy_cells']['c0p1']=copy.deepcopy(cells['c0p0'])
        rr=subprocess.run([sys.executable,'-I','-B',str(local/J)],cwd=local,env=env,input=canon(bad),capture_output=True,timeout=300)
        assert rr.returncode==2 and rr.stdout==b'' and rr.stderr==b'{"error":"INVALID_REFERENCE_NOMINATION"}\n'
        for x in pins['runtime']:assert (local/x['path']).read_bytes()==held[x['path']]
        assert {str(x.relative_to(local)) for x in local.rglob('*') if x.is_file()}=={x['path'] for x in pins['runtime']}
    for x,b in held.items():assert (root/x).read_bytes()==b
    result={'schema':'lattice.l17.s-to-j.composition-acceptance.v1','runtime_source_count':10,'source_pin_manifest_sha256':sha(manifest),'preregistration_sha256':sha(prereg),'actual_direct_receipts':ledger,'compiler_output_sha256':sha(sb),'consumer_output_sha256':sha(jb),'consumer_summary':jr,'negative':{'case':'valid sibling policy substituted into wrong relational cell','exit':rr.returncode,'stdout_bytes':0,'stderr':rr.stderr.decode()},'pre_post_source_exact':True,'new_functional_credit':0,'scope':'Fixed synthetic actual S -> G/G4/I -> J; raw compiled envelope never emitted or persisted. No actual route, lineage, authority, host or deployment.'}
    print(canon(result).decode('ascii'))
if __name__=='__main__':run()
