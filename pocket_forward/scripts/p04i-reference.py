import json,sys,math,pathlib
import numpy as np
from scipy.signal import firwin,lfilter,welch
from scipy.spatial import ConvexHull
from scipy.integrate import trapezoid
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
rng=np.random.default_rng(90909);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for i in range(12):
 n=5+2*i;fs=100.;fc=5+i;h=firwin(n,fc,fs=fs,window='hamming',scale=True)
 add('signal.design_lowpass_fir',{'taps':n,'cutoff_hz':fc,'sampling_rate':fs},{'coefficients':h.tolist(),'delay_samples':(n-1)//2,'cutoff_hz':fc,'sampling_rate':fs})
 x=rng.normal(size=20+i);b=[.1,.2,.1];pole=.1+.05*i;den=[1,-2*pole,pole*pole]
 add('signal.biquad_filter',{'values':x.tolist(),'numerator':b,'denominator':den},{'values':lfilter(b,den,x).tolist()})
 t=5+i*3;rh=.2+.05*i;p=100.;sat=.61094*np.exp(17.625*t/(t+243.04));v=rh*sat;g=np.log(v/.61094);dew=243.04*g/(17.625-g);w=.62198*v/(p-v)
 # Physical invariants: dew point saturation agrees with vapor partial pressure, mixing ratio back-calculates pressure.
 assert math.isclose(.61094*math.exp(17.625*dew/(dew+243.04)),v,rel_tol=1e-12) and math.isclose(p*w/(w+.62198),v,rel_tol=1e-12)
 add('physics.psychrometric_properties',{'temperature_c':t,'relative_humidity':rh,'pressure_kpa':p},{'saturation_vapor_pressure_kpa':float(sat),'vapor_pressure_kpa':float(v),'dew_point_c':float(dew),'humidity_ratio_kg_kg':float(w),'enthalpy_kj_kg_dry_air':float(1.006*t+w*(2501+1.86*t))})
 th,tc=70.,20.;hh=100.+10*i;hc=100.+5*i;ua=20.+10*i;lo,hi=min(hh,hc),max(hh,hc);ratio=lo/hi;ntu=ua/lo
 eff=ntu/(1+ntu) if ratio==1 else (1-np.exp(-ntu*(1-ratio)))/(1-ratio*np.exp(-ntu*(1-ratio)));q=eff*lo*(th-tc)
 # Independently solve counterflow heat-balance boundary problem via analytic matrix exponential and check q.
 from scipy.linalg import expm
 E=expm(ua*np.array([[-1/hh,1/hh],[-1/hc,1/hc]]));cold_out=(tc-E[1,0]*th)/E[1,1];assert math.isclose(q,hc*(cold_out-tc),rel_tol=1e-9)
 add('physics.heat_exchanger_ntu',{'hot_in_c':th,'cold_in_c':tc,'hot_capacity_w_k':hh,'cold_capacity_w_k':hc,'ua_w_k':ua},{'effectiveness':float(eff),'heat_w':float(q),'hot_out_c':float(th-q/hh),'cold_out_c':float(tc+q/hc),'ntu':ntu})
 initial=19.;R=.02;C=1e5;step=300.;outside=rng.uniform(0,20,5);power=rng.uniform(0,1000,5);states=[initial]
 from scipy.integrate import solve_ivp
 for o,P in zip(outside,power):states.append(float(solve_ivp(lambda t,x:(o-x)/R/C+P/C,[0,step],[states[-1]],rtol=1e-11,atol=1e-12).y[0,-1]))
 storage=np.diff(states)*C/3600000;energy=power*step/3600000
 add('physics.thermal_zone_profile',{'initial_c':initial,'outside_c':outside.tolist(),'heat_w':power.tolist(),'resistance_k_w':R,'capacity_j_k':C,'step_seconds':step},{'temperatures_c':states,'input_energy_kwh':energy.tolist(),'storage_change_kwh':storage.tolist(),'envelope_energy_kwh':(storage-energy).tolist(),'final_c':states[-1],'total_input_kwh':float(sum(energy))})
 hours=np.cumsum(rng.uniform(.05,1,8));power=rng.uniform(0,5,8);ener=[float(trapezoid(power[j:j+2],hours[j:j+2])) for j in range(7)];total=float(trapezoid(power,hours))
 add('physics.energy_meter_profile',{'hours':hours.tolist(),'power_kw':power.tolist()},{'interval_energy_kwh':ener,'total_kwh':total,'duration_hours':float(hours[-1]-hours[0]),'average_kw':float(total/(hours[-1]-hours[0])),'sample_peak_kw':float(max(power))})
 L,D,rho,mu,k=10.,.05,1000.,.001,.00001;Re=(500.+100*i) if i<6 else 10000.+1000*i;v=Re*mu/rho/D;Q=v*np.pi*D*D/4;f=64/Re if Re<=2300 else .25/np.log10(k/(3.7*D)+5.74/Re**.9)**2;dp=f*L/D*rho*v*v/2
 if Re<2300:assert math.isclose(dp,128*mu*L*Q/(np.pi*D**4),rel_tol=1e-12)
 add('physics.water_pipe_loss',{'length_m':L,'diameter_m':D,'flow_m3_s':Q,'roughness_m':k,'density_kg_m3':rho,'dynamic_viscosity_pa_s':mu},{'velocity_m_s':v,'reynolds':Re,'darcy_factor':float(f),'pressure_loss_pa':float(dp),'head_loss_m':float(dp/rho/9.80665),'regime':'laminar' if Re<2300 else 'turbulent_approx'})
 p=np.array([[0,0,0],[1+i,0,0],[0,2,0],[0,0,3]],float)+rng.uniform(-1,1,3);faces=[[0,2,1],[0,1,3],[0,3,2],[1,2,3]];hull=ConvexHull(p)
 if i%2:faces=[list(reversed(x)) for x in faces]
 add('geometry.closed_mesh_metrics',{'vertices':p.tolist(),'faces':faces},{'volume':float(hull.volume),'surface_area':float(hull.area),'centroid':p.mean(axis=0).tolist(),'faces':4,'orientation':'inward' if i%2 else 'outward','topology':'closed_edge_manifold_connected; self_intersections_not_tested'})
add('signal.design_lowpass_fir',{'taps':127,'cutoff_hz':5,'sampling_rate':100},{'coefficients':firwin(127,5,fs=100).tolist(),'delay_samples':63,'cutoff_hz':5,'sampling_rate':100})
add('physics.energy_meter_profile',{'hours':list(range(256)),'power_kw':[2]*256},{'interval_energy_kwh':[2]*255,'total_kwh':510,'duration_hours':255,'average_kw':2,'sample_peak_kw':2})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y,(x,y)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-8:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]+[
dict(route='signal.design_lowpass_fir',args={'taps':127,'cutoff_hz':50,'sampling_rate':100}),
dict(route='signal.biquad_filter',args={'values':[1],'numerator':[1,0,0],'denominator':[1,0,1]}),
dict(route='physics.psychrometric_properties',args={'temperature_c':25,'relative_humidity':0,'pressure_kpa':100}),
dict(route='physics.heat_exchanger_ntu',args={'hot_in_c':50,'cold_in_c':20,'hot_capacity_w_k':0,'cold_capacity_w_k':100,'ua_w_k':100}),
dict(route='physics.thermal_zone_profile',args={'initial_c':20,'outside_c':[10],'heat_w':[100],'resistance_k_w':0,'capacity_j_k':100000,'step_seconds':600}),
dict(route='physics.energy_meter_profile',args={'hours':[0,8785],'power_kw':[1,1]}),
dict(route='physics.water_pipe_loss',args={'length_m':10,'diameter_m':.05,'flow_m3_s':3000*.001/1000/.05*np.pi*.05**2/4,'roughness_m':.00001,'density_kg_m3':1000,'dynamic_viscosity_pa_s':.001}),
dict(route='geometry.closed_mesh_metrics',args={'vertices':[[0,0,0],[1,0,0],[0,1,0],[0,0,1]],'faces':[[0,2,1],[0,1,3],[0,3,2],[0,3,2]]})
]
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04i-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
# Practical signal-analysis workflow: remove 28Hz component before 4:1 downsampling and estimate residual spectrum.
fs=100.;t=np.arange(240)/fs;values=np.sin(2*np.pi*4*t)+.5*np.sin(2*np.pi*28*t);coeff=firwin(63,8,fs=fs);filtered=lfilter(coeff,[1],values)[::4];f,psd=welch(filtered,25,window='hann',nperseg=20,noverlap=10,detrend='constant',scaling='density')
steps=[{'id':'design','route':'signal.design_lowpass_fir','arguments':{'taps':63,'cutoff_hz':8,'sampling_rate':100}},{'id':'response','route':'signal.fir_frequency_response','arguments':{'coefficients':{'$ref':'design','path':'/coefficients'},'radians':[2*math.pi*4/100,2*math.pi*28/100]}},{'id':'decimate','route':'signal.fir_decimate','arguments':{'values':values.tolist(),'coefficients':{'$ref':'design','path':'/coefficients'},'factor':4}},{'id':'spectrum','route':'signal.welch_psd','arguments':{'values':{'$ref':'decimate','path':'/values'},'sampling_rate':25,'segment_length':20,'overlap':10}}]
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
response=next(x['receipt']['result'] for x in chain['steps'] if x['id']=='response');assert response['magnitude'][0]>.95 and response['magnitude'][1]<.01
result=chain['steps'][-1]['receipt']['result'];match(result,{'frequency':f.tolist(),'psd':psd.tolist(),'segments':5});assert abs(f[np.argmax(psd)]-4)<2
# Building heat-input planning: calculate thermal profile, then summarize zone temperatures.
heat=[{'id':'zone','route':'physics.thermal_zone_profile','arguments':{'initial_c':20,'outside_c':[0,0,0],'heat_w':[500,500,500],'resistance_k_w':.04,'capacity_j_k':100000,'step_seconds':3600}},{'id':'summary','route':'math.summary','arguments':{'values':{'$ref':'zone','path':'/temperatures_c'}}}]
r=run_workflow(e,heat,'execute');assert r['status']=='WORKFLOW_EXECUTED' and r['steps'][1]['receipt']['result']['mean']==20
(root/'p04i-workflows.json').write_text(json.dumps({'signal':steps,'signal_expected':result,'filter_response':response,'heat':heat,'heat_expected':r['steps'][1]['receipt']['result']},separators=(',',':')))
print(len(rows),'independent Python positives;',len(invalid),'negative; 2 actual practical workflow chains PASS')
