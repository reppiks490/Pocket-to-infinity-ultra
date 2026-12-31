"""Independent coherent-unit covariance dimensions and exact bridge tests."""
import copy,hashlib,json,platform
from pathlib import Path
from covariance_input import calculate
L=[1,0,0,0,0,0,0];T=[0,0,1,0,0,0,0];M=[0,1,0,0,0,0,0]
def input_(name,dim,u):return dict(name=name,dimension=dim,standard_uncertainty=u)
def sensitivity(value,dim):return dict(value=value,dimension=dim)
q=dict(inputs=[input_("length",L,"2"),input_("time",T,"3"),input_("mass",M,"0")],outputs=[dict(name="velocity",dimension=[1,0,-1,0,0,0,0],sensitivities=[sensitivity("1",[0,0,-1,0,0,0,0]),sensitivity("-1",[1,0,-2,0,0,0,0]),sensitivity("0",[1,-1,-1,0,0,0,0])])],correlations=[["1","-.5",None],["-.5","1",None],[None,None,None]])
dims=[[[2,0,0,0,0,0,0],[1,0,1,0,0,0,0],[1,1,0,0,0,0,0]],[[1,0,1,0,0,0,0],[0,0,2,0,0,0,0],[0,1,1,0,0,0,0]],[[1,1,0,0,0,0,0],[0,1,1,0,0,0,0],[0,2,0,0,0,0,0]]]
cases=[]
def positive(id,q,expected):
    r=calculate(q);actual={k:r[k] for k in expected};assert actual==expected,(id,actual,expected)
    cases.append(dict(id=id,input=q,expected=expected,actual=actual,status="PASS"))
common=dict(covariance_dimensions=dims,zero_variance_inputs=["mass"],correlations_positive_variance_psd=True)
positive("mixed-dimension-signed-covariance",q,dict(**common,covariance_rank=2,covariance_exact=[["4/1","-3/1","0/1"],["-3/1","9/1","0/1"],["0/1","0/1","0/1"]],bridge_refusals=[]))
rank=copy.deepcopy(q);rank["correlations"][0][1]=rank["correlations"][1][0]="-1"
positive("singular-perfect-negative-correlation",rank,dict(**common,covariance_rank=1,covariance_exact=[["4/1","-6/1","0/1"],["-6/1","9/1","0/1"],["0/1","0/1","0/1"]],bridge_refusals=[]))
tiny=dict(inputs=[input_("length",L,".000000000001")],outputs=[dict(name="lengthOut",dimension=L,sensitivities=[sensitivity("1",[0]*7)])],correlations=[["1"]])
positive("bridge-does-not-truncate-exact-variance",tiny,dict(covariance_exact=[["1/1000000000000000000000000"]],covariance_dimensions=[[[2,0,0,0,0,0,0]]],covariance_rank=1,multi_request=None,bridge_refusals=[dict(row=0,column=0,reason="outside_exact_downstream_decimal_bounds")]))
def refuse(id,req,expected):
    try:calculate(req)
    except ValueError as e:
        assert str(e)==expected
        cases.append(dict(id=id,input=req,expected=expected,actual=str(e),status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
bad=copy.deepcopy(q);bad["outputs"][0]["sensitivities"][0]["dimension"]=[0]*7;refuse("wrong-sensitivity-dimension",bad,"sensitivity_dimension_mismatch")
bad=copy.deepcopy(q);bad["correlations"][2][2]="1";refuse("numeric-correlation-for-zero-uncertainty",bad,"zero_uncertainty_requires_null_correlation")
bad=copy.deepcopy(q);bad["correlations"][0][1]=".5";refuse("asymmetric-correlation",bad,"correlation_asymmetry")
assert [2,0,0,0,0,0,0]!=dims[0][1]
print(json.dumps(dict(source_pin="f8dded9dbf869d1a52f576d7aed6b15d4901edd5",source_sha256=hashlib.sha256(Path("covariance_input.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,negative_control="Cross dimension is L*T, not L squared; exact tiny variance 1e-24 is not zero.",limits="Declared synthetic coherent dimensions and covariance only, no actual measurement, inference, unit conversion or downstream execution."),sort_keys=True,indent=2))
