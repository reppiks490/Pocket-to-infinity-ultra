"""AQ20 V3-B fixed synthetic verified supplied CSV subset -> chart hierarchy acceptance."""
import copy,csv,datetime as dt,hashlib,io,json,pathlib,subprocess,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent
PINS={"aq03":("AQ03-V3-B-source.zip","319471e00086bf18be2cd8465507aca483a97c9b3cbdc1c1860d4187eef9dced"),
      "aq02":("AQ02-V3-B-hierarchy-source.zip","fae8f2cd91678bbb77d75b23041aefeee2e98173f5891bd32de77429a16cd953")}
HEADER=["time","open","high","low","close","observation_count"]
ROW_CHUNK=32
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def line(x):return canon(x)+b"\n"
def need(x,code):
    if not x:raise ValueError(code)
def ts(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def restore(spec,dst):
    name,h=spec;raw=(HERE/"originals"/name).read_bytes();need(sha(raw)==h,"archive_pin");dst.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(set(names))==len(names) and z.testzip() is None and all(pathlib.PurePosixPath(n).name==n for n in names),"member_safety")
        checks={}
        for l in z.read("SHA256SUMS").decode().splitlines():
            digest,n=l.split(None,1);need(n not in checks and sha(z.read(n))==digest,"member_pin");checks[n]=digest
        need(set(checks)|{"SHA256SUMS"}==set(names),"member_coverage")
        for n in names:(dst/n).write_bytes(z.read(n))
    return dst
def bar(t):return [t,100+t%7,120+t%9,90+t%5,102+t%7+t%2,t%4+1]
def oracle(rows):return [rows[0][0],rows[0][1],max(r[2] for r in rows),min(r[3] for r in rows),rows[-1][4],sum(r[5] for r in rows)]
def encode_rows(rows):
    text=io.StringIO(newline="");w=csv.writer(text,lineterminator="\n");w.writerow(HEADER);w.writerows(rows)
    return text.getvalue().encode()
def chunks(rows):
    out=hashlib.sha256()
    for i in range(0,len(rows),ROW_CHUNK):
        h=hashlib.sha256()
        for r in rows[i:i+ROW_CHUNK]:
            b=json.dumps([str(x) for x in r],ensure_ascii=True,separators=(",",":")).encode()
            h.update(len(b).to_bytes(8,"big"));h.update(b)
        out.update(line({"type":"chunk","index":i//ROW_CHUNK+1,"rows":len(rows[i:i+ROW_CHUNK]),"sha256":h.hexdigest()}))
    return out.hexdigest()
def manifest(rows):
    raw={i:encode_rows(r) for i,r in rows.items()}
    m={"schema":"AQ03-V3-recovery-manifest-1","header":HEADER,"numeric":HEADER,"chunk_rows":ROW_CHUNK,
       "parts":[{"ordinal":i,"bytes":len(raw[i]),"raw_sha256":sha(raw[i]),"logical_chunks_sha256":chunks(rows[i])} for i in sorted(raw)]}
    return raw,m
def frames(m,arrivals,pin=None):
    return line({"schema":"AQ03-V3-recovery-preview-1","manifest_sha256":sha(canon(m)) if pin is None else pin,"manifest":m})+b"".join(line({"ordinal":i,"bytes":len(p)})+p for i,p in arrivals)
def run():
    calls=[]
    with tempfile.TemporaryDirectory(prefix="aq20-b-data-vertical-") as t:
        root=pathlib.Path(t);dirs={n:restore(p,root/n) for n,p in PINS.items()}
        preview_path=dirs["aq03"]/"recovery_preview.py";old_path=dirs["aq03"]/"pinned_split_custody.py";chart_path=dirs["aq02"]/"hierarchy.py"
        def invoke(path,wire,exit,label):
            p=subprocess.run([sys.executable,"-B",str(path)],input=wire,capture_output=True,timeout=30)
            need(p.returncode==exit,"exit_"+label)
            calls.append({"stage":label,"exit":p.returncode,"input_sha256":sha(wire),"output_sha256":sha(p.stdout)})
            return json.loads(p.stdout)
        fine=[bar(i) for i in range(300)]
        rows={i:fine[(i-1)*75:i*75] for i in range(1,5)}
        rows[5]=[oracle(fine[i:i+30]) for i in range(0,300,30)];rows[6]=[oracle(fine)]
        raw,m=manifest(rows);spec={i:{"step":1,"start":(i-1)*75,"end":i*75} for i in range(1,5)}
        spec.update({5:{"step":30,"start":0,"end":300},6:{"step":300,"start":0,"end":300}})
        def preview(ma,ar,exit,label):
            p=invoke(preview_path,frames(ma,ar),exit,label)
            need(p["manifest_anchor_matched"] and p["manifest_sha256"]==sha(canon(ma)),"manifest_binding")
            need(p["whole_stream_verified"] is False and p["whole_stream_aggregate"] is None and p["joined"] is None,"whole_null")
            expected={r["ordinal"]:r for r in ma["parts"]}
            valid=p["valid_ordinals"];missing=p["missing_ordinals"];quarantine=p["quarantined_ordinals"]
            need(set(valid).isdisjoint(missing) and set(valid).isdisjoint(quarantine) and set(missing).isdisjoint(quarantine) and set(valid)|set(missing)|set(quarantine)==set(expected),"ordinal_partition")
            # Actual raw bytes selected by exact individual verified frame ordinal, unique arrival and matching expected digest.
            selected={};excluded=[]
            for i in valid:
                actual=[b for ordinal,b in ar if ordinal==i];receipts=[f for f in p["frames"] if f["ordinal"]==i]
                need(len(actual)==len(receipts)==1,"unique_verified")
                b=actual[0];f=receipts[0];w=expected[i]
                need(f["disposition"]=="verified" and f["raw_complete"] and sha(b)==f["raw_sha256"]==w["raw_sha256"] and len(b)==f["raw_bytes"]==w["bytes"] and f["logical_chunks_sha256"]==w["logical_chunks_sha256"],"member_exact_identity")
                logical=f["logical"];need(logical["complete"] and logical["bytes_read"]==len(b),"logical_complete")
                if any(logical[x] for x in ("width_mismatch","missing","nonfinite","invalid_numeric","parse_anomalies","encoding_anomalies","limit_anomalies")):
                    excluded.append(i);continue
                selected[i]=b
            need(p["verified_subset"]["totals"]["bytes"]==sum(expected[i]["bytes"] for i in valid),"subset_byte_conservation")
            return p,selected,excluded
        def chart(selected,label):
            need(bool(selected),"no_typed_handoff")
            exports=[]
            for i,b in sorted(selected.items()):
                s=spec[i]
                exports.append({"id":f"part-{i}","context":"FICT-AQ20-B","kind":"time","timestamp_unit":"seconds","interval_seconds":s["step"],"window_start":ts(s["start"]),"window_end":ts(s["end"]),"csv":b.decode()})
            p=invoke(chart_path,canon({"schema":"AQ02-V3-hierarchy-1","exports":exports}),0,label)
            need(len(p["top"])==1,"one_fixed_parent")
            for i,e in zip(sorted(selected),p["exports"]):
                need(e["custody"]["hashed_sha256"]==sha(selected[i]) and e["custody"]["hashed_bytes"]==len(selected[i]) and e["disposition"]=="eligible_declared_time","handoff_raw_identity")
            need(not p["summary"]["genuine_market_prices_verified"] and not p["summary"]["raw_tape_reconstructed"],"no_origin")
            return p["top"][0]
        a=[(i,raw[i]) for i in (6,3,1,5,2,4)]
        good,selected,excluded=preview(m,a,0,"aq03_all_valid_reordered");need(good["valid_ordinals"]==[1,2,3,4,5,6] and not excluded,"all_valid")
        complete=chart(selected,"aq02_full_hierarchy");expected=[str(x) for x in oracle(fine)[1:5]]+[750]
        need(complete["effective"]==expected and complete["fine_usable"]==300 and complete["finest_supported"] and complete["status"]=="corroborated","full_transitive_oracle")
        old_m={"schema":"AQ03-V3-parts-1","header":HEADER,"numeric":HEADER,"chunk_rows":ROW_CHUNK,"parts":[{"ordinal":p["ordinal"],"bytes":p["bytes"],"sha256":p["raw_sha256"]} for p in m["parts"]]}
        old=invoke(old_path,line(old_m)+b"".join(line({"ordinal":i,"bytes":len(b)})+b for i,b in a),2,"aq03_original_sequential_reject")
        need(old["reason"]=="unexpected_ordinal" and old["joined"] is None and not old["complete"],"legacy_fail_closed")
        tampered=raw[3].replace(b",100,",b",101,",1);need(tampered!=raw[3] and len(tampered)==len(raw[3]),"tamper_fixture")
        flawed=[(6,raw[6]),(4,raw[4]),(3,tampered),(1,raw[1]),(4,raw[4]),(5,raw[5]),(9,raw[1])]
        bad,selected,excluded=preview(m,flawed,2,"aq03_missing_tampered_duplicate")
        need(bad["valid_ordinals"]==[1,5,6] and bad["missing_ordinals"]==[2] and bad["quarantined_ordinals"]==[3,4] and bad["extra_ordinals"]==[9],"fault_partition")
        need(next(f for f in bad["frames"] if f["ordinal"]==3)["reason"]=="raw_digest_mismatch","tamper_quarantine")
        need(all(f["disposition"]=="quarantined_duplicate" for f in bad["frames"] if f["ordinal"]==4),"duplicate_all_copies")
        partial=chart(selected,"aq02_mixed_direct_support")
        need(partial["fine_usable"]==75 and not partial["finest_supported"] and partial["status"]=="corroborated" and partial["support_basis"]=="declared_direct_or_mixed","mixed_support_not_finest")
        n,sel,_=preview(m,[x for x in flawed if x[0]!=5],2,"aq03_no_middle")
        top_only=chart(sel,"aq02_direct_only_top")
        need(n["valid_ordinals"]==[1,6] and top_only["status"]=="direct_only" and top_only["computed"] is None and top_only["fine_usable"]==75,"direct_only_no_invention")
        invalid=invoke(preview_path,frames(m,a,pin="0"*64),2,"aq03_manifest_pin_refusal")
        need(invalid["reason"]=="manifest_pin_mismatch" and invalid["verified_subset"] is None,"bad_manifest_no_handoff")
        qr=copy.deepcopy(rows);qr[2][0][2]="NaN";qraw,qm=manifest(qr);quality,sel,excluded=preview(qm,[(i,qraw[i]) for i in (1,2,3,4,5,6)],0,"aq03_integrity_valid_numeric_anomaly")
        need(quality["valid_ordinals"]==[1,2,3,4,5,6] and excluded==[2],"quality_gate")
        qtop=chart(sel,"aq02_quality_excluded")
        need(qtop["fine_usable"]==225 and not qtop["finest_supported"],"quality_no_fine_invention")
        cr=copy.deepcopy(rows);cr[5][2][2]=115;craw,cm=manifest(cr)
        cf,csel,_=preview(cm,[(1,craw[1]),(5,craw[5]),(6,craw[6])],2,"aq03_verified_contradictory_coarse")
        conflict=chart(csel,"aq02_partial_direct_bound_falsification")
        need(conflict["status"]=="blocked_conflict" and conflict["effective"] is None and conflict["first_conflict"]["reason"]=="partial_direct_bound_mismatch","partial_bound_withheld")
        return {"schema":"AQ20-V3-B-fixed-data-vertical-1","status":"verified_fixed_data_vertical","producer_calls":len(calls),"calls":calls,
                "complete":{"fine_usable":complete["fine_usable"],"effective":complete["effective"],"finest_supported":complete["finest_supported"],"valid_ordinals":good["valid_ordinals"]},
                "incomplete":{"valid_ordinals":bad["valid_ordinals"],"missing":bad["missing_ordinals"],"quarantined":bad["quarantined_ordinals"],"extras":bad["extra_ordinals"],"fine_usable":partial["fine_usable"],"finest_supported":partial["finest_supported"],"support_basis":partial["support_basis"],"effective":partial["effective"],"whole_stream_verified":bad["whole_stream_verified"]},
                "no_middle":top_only,"quality":{"excluded_ordinals":excluded,"valid_ordinals":quality["valid_ordinals"],"fine_usable":qtop["fine_usable"],"finest_supported":qtop["finest_supported"]},
                "partial_conflict":conflict,"negative_controls":{"manifest_pin":invalid["reason"],"old_sequential":old["reason"],"raw_tamper":"raw_digest_mismatch","duplicate":"all_copies_quarantined"},
                "limits":"Fixed synthetic declared mappings, no reconstruction/stream join, inferred chart identity, real market or tape, source authenticity, deployment/registry."}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
