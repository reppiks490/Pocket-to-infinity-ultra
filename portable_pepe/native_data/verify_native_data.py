"""Exercise actual CLI and stdio in a clean directory; synthetic data only."""
import json, pathlib, random, subprocess, sys, tempfile
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
SCRIPT=HERE/"native_data.py"
CMD=[sys.executable,"-I","-B",str(SCRIPT)]
def run(mode,name=None,args=None):
 cmd=CMD+[mode]+([name] if name is not None else [])
 return subprocess.run(cmd,input=json.dumps(args,ensure_ascii=True).encode() if args is not None else b"",capture_output=True,timeout=10,cwd=work)
def call_cli(name,args):
 p=run("call",name,args);assert p.returncode==0,p.stderr
 return json.loads(p.stdout)
def get_rpc(p,i,method,params=None):
 q={"jsonrpc":"2.0","id":i,"method":method}
 if params is not None:q["params"]=params
 p.stdin.write(json.dumps(q,ensure_ascii=True)+"\n");p.stdin.flush()
 r=json.loads(p.stdout.readline());assert r["id"]==i
 return r
def local(p,i,name,args):
 r=get_rpc(p,i,"tools/call",{"name":name,"arguments":args})
 assert "result" in r,r
 return json.loads(r["result"]["content"][0]["text"])
with tempfile.TemporaryDirectory() as work:
 names={x["name"] for x in json.loads(run("list").stdout)}
 assert names=={"math.rational_dot_exact","data.header_paths","data.restore_headers","data.observed_schema_drift","data.reorder_columns","text.glossary_concordance","media.silent_shot_cues","text.split_line_endings","text.restore_line_endings","data.typed_transpose","project.milestone_variance","math.integer_apportion","research.citation_order","science.degree_days","doc.plain_pages","data.scalar_runs_encode","data.scalar_runs_decode","math.rational_determinant","calendar.iso_week_convert","science.observed_rate_integral","text.definition_variants","data.literal_a1_range","chart.integer_histogram_svg","text.unicode_offsets","data.keyed_multiset_delta","data.foreign_key_audit","data.revision_sequence_audit","science.measurement_claim_reconcile","data.category_crosswalk_audit","data.utc_grid_coverage","data.interval_coverage_ledger","doc.coverage_report","math.rational_polynomial_gcd","project.business_day_plan","data.literal_paste_preview","media.silent_edit_cues","data.rename_fields_exact","research.publication_date_claim_compare","science.gauge_increment_ledger","text.revision_anchors","doc.logical_pages_html","data.sparse_records_pack","data.sparse_records_restore","calendar.shared_project_days","design.opaque_contrast_matrix","data.missing_mean_bounds","project.civil_date_coverage","math.decimal_sum_diagnostic","math.weighted_mean_influence","calendar.explicit_offset_overlap","design.rgba_grid_audit","media.silent_cue_coverage","science.exact_rate_duration","math.euclidean_norm_diagnostic","data.compact_civil_coverage_receipt","design.literal_rgba_png","media.original_silent_pcm_wav","math.rational_weighted_influence","project.civil_coverage_capacity","data.civil_coverage_csv_roundtrip","math.exact_weighted_trim","data.weighted_trim_csv_roundtrip","math.rational_linear_system","project.workday_milestone_variance","data.literal_record_reconcile","doc.literal_typed_xlsx","chart.paired_comparison_svg","text.literal_indent_preview","research.abstract_order_compare","media.silent_cue_lanes","science.observed_interval_depth","text.literal_anchored_tag_index","doc.logical_booklet_sheet_plan","text.literal_tag_coverage","data.literal_tag_coverage_csv","study.paired_measurements","study.literal_page_evidence","study.owner_workday_schedule","study.assess_report","doc.logical_booklet_coverage","study.paired_run_admission","data.paired_run_admission_csv","study.roadmap_observation","data.roadmap_observation_csv","science.paired_ordinary_unit_compare","science.paired_unit_coverage","data.paired_unit_coverage_csv","math.synthetic_percentage_threshold","math.synthetic_weighted_component_coverage","data.synthetic_weighted_component_csv","math.ordinary_craft_pack_count","math.ordinary_craft_pack_coverage","data.ordinary_craft_pack_coverage_csv","math.abstract_polynomial_interpolation","math.abstract_polynomial_display","math.abstract_polynomial_coverage","data.abstract_polynomial_coverage_csv","math.abstract_category_count_compare","math.abstract_category_count_coverage","data.abstract_category_count_coverage_csv","math.abstract_rectangle_union","math.abstract_interval_arithmetic","math.abstract_decimal_grid_enclosure","math.abstract_rational_binning","math.abstract_layout_affine","math.abstract_layout_display","math.abstract_layout_coverage","math.abstract_forward_differences","math.abstract_difference_rounding","math.abstract_difference_coverage","math.abstract_rounded_label_preimage","math.abstract_rounded_label_intersection","math.abstract_rounded_label_coverage","data.abstract_rounded_label_coverage_csv","math.abstract_interval_sum","math.abstract_piecewise_linear_level_set","math.abstract_cdf_distance","math.abstract_category_partition","math.abstract_polynomial_calculus","math.abstract_marginal_rebin_bounds","math.abstract_formal_recurrence","math.abstract_table_window_totals","math.abstract_paired_midrank_agreement","math.abstract_signed_linear_contrasts","math.abstract_sparse_rational_runs","math.abstract_decimal_representability","math.abstract_reference_pair_tolerance","math.abstract_count_table_reference","math.abstract_bernstein_midpoint_enclosure","calendar.static_civil_recurrence_preview","data.literal_grid_coordinates","math.abstract_planar_path_signature","math.abstract_absolute_dispersion","math.abstract_polynomial_resultant","math.abstract_rational_rank_factorization","data.observed_functional_dependency","math.abstract_rational_convex_hull","data.literal_typed_row_sort","math.abstract_rational_sturm_count","data.literal_typed_lookup_preview","math.abstract_symmetric_rational_inertia","data.literal_typed_group_partition","math.abstract_rational_least_squares","data.literal_typed_sparse_pivot","math.abstract_rational_characteristic_polynomial","calendar.explicit_445_reporting_preview","research.literal_bibliography_reference_coverage","science.literal_daily_precipitation_spells","data.literal_typed_sparse_unpivot","math.abstract_rational_polynomial_squarefree","calendar.static_monthly_civil_recurrence_preview"}
 positive=0;negative=0
 cases=[("math.rational_dot_exact",{"left":[["1","3"],["2","5"]],"right":[["3","4"],["5","2"]]}),
 ("data.header_paths",{"headers":[["é",None,"e\u0301","",None],["Q1","Q1","Q2","Q3","Q4"]],"policy":"carry_horizontal_missing"}),
 ("data.observed_schema_drift",{"before":[{"x":None},{"x":1},{}],"after":[{"x":"1"},{"x":False}]})]
 with subprocess.Popen(CMD+["mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",cwd=work) as p:
  assert get_rpc(p,1,"initialize",{"protocolVersion":"2025-06-18"})["result"]["serverInfo"]["name"]=="pocket-native-data"
  assert {x["name"] for x in get_rpc(p,2,"tools/list")["result"]["tools"]}==names
  for i,(n,a) in enumerate(cases,3):
   value=call_cli(n,a);assert local(p,i,n,a)==value;positive+=1
   if n=="math.rational_dot_exact":assert (value["numerator"],value["denominator"])==("5","4")
   elif n=="data.header_paths":
    assert value["columns"][1]["effective"][0]=="é" and value["columns"][4]["effective"][0]==""
    assert value["columns"][2]["raw"][0]=="e\u0301"
    assert call_cli("data.restore_headers",value)==a==local(p,7,"data.restore_headers",value);positive+=1
    forged=json.loads(json.dumps(value));forged["columns"][1]["effective"][0]="e\u0301"
   else:
    x=value["fields"][0];assert x["before"]["null"]==1 and x["before"]["absent"]==1 and x["after"]["types"]=={"boolean":1,"string":1}
  rng=random.Random(123)
  for i in range(100):
   left=[(rng.randint(-100,100),rng.randint(1,100)) for _ in range(4)]
   right=[(rng.randint(-100,100),rng.randint(1,100)) for _ in range(4)]
   a={"left":[list(map(str,x)) for x in left],"right":[list(map(str,x)) for x in right]}
   expected=sum((Fraction(*x)*Fraction(*y) for x,y in zip(left,right)),Fraction(0))
   found=local(p,20+i,"math.rational_dot_exact",a)
   assert (found["numerator"],found["denominator"])==(str(expected.numerator),str(expected.denominator));positive+=1
  for i,(name,args) in enumerate([
   ("not_a_tool",{}),("math.rational_dot_exact",{"left":[["1","0"]],"right":[["1","2"]]}),
   ("math.rational_dot_exact",{"left":[["01","2"]],"right":[["1","2"]]}),
   ("data.header_paths",{"headers":[["A"],["B","C"]],"policy":"literal"}),
   ("data.header_paths",{"headers":[["a\nb"]],"policy":"literal"}),
   ("data.restore_headers",forged),("data.observed_schema_drift",{"before":[{"x":[1]}],"after":[]}),
   ("data.observed_schema_drift",{"before":[{"x":2**53}],"after":[]}),
   ("data.observed_schema_drift",{"before":[],"after":[],"extra":True})],130):
   assert get_rpc(p,i,"tools/call",{"name":name,"arguments":args})["error"]["code"]==-32602
   assert run("call",name,args).returncode!=0
   negative+=1
  p.stdin.write('{"jsonrpc":"2.0","id":201,"method":"tools/list","method":"ping"}\n');p.stdin.flush()
  assert json.loads(p.stdout.readline())["error"]["code"]==-32700;negative+=1
  assert get_rpc(p,202,"unknown")["error"]["code"]==-32601;negative+=1
  p.stdin.close();assert p.wait(timeout=10)==0
 print(json.dumps({"fixed_native_methods":len(names),"cli_mcp_positive_cases":positive,"negative_cases":negative,"runtime":sys.version.split()[0],"no_dependencies":True}))
