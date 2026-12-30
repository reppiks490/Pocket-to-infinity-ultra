'use strict';
// A stable public id follows the original position in the Pocket catalog.
const KINDS = {
  local:['Local calculations','Local calculation'], remote:['Public data tools','Public data tool'],
  frontier:['Featured systems','Featured system'], model:['AI models','AI model'],
  adapter:['Adapters','Adapter'], ecosystem:['GitHub projects','GitHub project'],
  workflow:['Workflows','Workflow'], recipe:['Recipes','Recipe'],
  tool:['Host actions','Host action'], skill:['Skills','Skill'],
  plugin_lead:['Directory leads','Directory lead'], plugin:['Plugin manifests','Plugin manifest'],
  repository:['Archived repos','Archived project'], mcp:['MCP servers','MCP server']
};
const CATEGORIES = {
  Science:['#81dafe','globe',0], Mathematics:['#bba4ff','graph',2],
  Engineering:['#ffc18c','cube',1], 'Visual media':['#ffa4cd','film',13],
  Audio:['#63e5df','sound',4], Agents:['#d0a8ff','orbit',11],
  Development:['#95b6ff','code',9], Design:['#ffb4dd','layers',7],
  Research:['#82e5ff','science',14], Productivity:['#edc59d','file',10],
  Security:['#acdedb','target',12], Business:['#92e6b0','graph',6]
};
const WORDS = [
 ['Engineering',/robotic|mujoco|mechanical|engineering|physicsnemo|trellis|cadquery|\bcad\b|3d\b|mesh |modeling pipeline|geometry\.|blender|rigid body|simulation engine|fenics|dolfin/],
 ['Science',/neuralgcm|climate|weather|atmospher|astronom|astro|scientific|science |physics|chemistr|molecul|rdkit|deepmd|\bgis\b|geo\.|geo[glps]|geophys|nasa|usgs|biology|biolog|quantum|qiskit|openmm|gbif|earthquake|maps api|scanpy|biopython|orbit |optics|planetary/],
 ['Mathematics',/lean(dojo|copilot)|theorem|math|algebra|bayes|forecast|proof|probability|regression|solver|statistics|statistical|optimiz|numeric|sympy|scipy|prediction|arviz|differential|jax\b|cvxpy|calculus|graph\.|stats\./],
 ['Audio',/speech|whisper|audio|sound|podcast|voice|music|signal\.|transcription|kokoro/],
 ['Visual media',/framepack|video|motion graphic|image|animation|camera|film|photo|multimodal|visual media|comfy|diffusion|vision|storyboard|gif maker|rendering|diffusers/],
 ['Design',/figma|wireframe|typography|design|brand |creative|illustration|logo|prototyp|webflow|canva|svg/],
 ['Security',/security|credential|trivy|checkov|permission|guardrail|vulnerab|semgrep|gitleaks|supply.chain|garak|sandbox|cosign|malware|zizmor|confidential/],
 ['Business',/market|fiscal|trade|financ|banking|payment|crypto|earnings|invoice|commerce|stock|funding|sales|billing|revenue|economic|insurance|invest|portfolio|budget/],
 ['Agents',/\bagents?\b|mcp\b|ai model|gpt|hugging.?face|\bllm\b|noca|serena|ruflo|reasoning|prompt|tool calling|orchestrat|machine learning|transformer|neural net|ollama|inference|openai|langchain|embedding/],
 ['Development',/developer|cli\b|linux|source code|javascript|debug|docker|repo|git(hub|lab)?\b|pull request|python|framework|runtime|package|deployment|web app|terminal|python|typescript|software|api\b|sql|code|programm|pypi|npm |dataset build/],
 ['Research',/research|science|paper|scholar|citation|dataset|database|query|analytics|statistics|data |insight|pubmed|search|extract|web crawl|metric|discovery|source|crossref/]
];
const PICKS = [
 ['nasa.image_search',0,'Science','Search NASA’s image archive for a galaxy, a planet or a space mission. Connect the results to another tool in Studio.'],
 ['NVIDIA PhysicsNeMo',1,'Engineering','Train models that use the laws of physics to predict how fluids, heat and other systems behave.'],
 ['forecast.holt',2,'Mathematics','Project a trend from a short time series and see how much the latest observations change your forecast.'],
 ['TRELLIS.2-4B',3,'Engineering','Turn an image into a textured 3D object with geometry and surface materials.'],
 ['FramePack',4,'Visual media','Turn a still image into a video by generating the next frames a few at a time.'],
 ['NeuralGCM',11,'Science','Combine atmospheric physics with machine learning to simulate weather patterns and compare climate scenarios.'],
 ['usgs.earthquake_query',0,'Science','Find earthquakes by date and inspect their location, depth and magnitude.'],
 ['worldbank.series',2,'Research','Read a country’s economic or development indicators and analyze change over time.'],
 ['Astropy',11,'Science','Work with telescope images, convert celestial coordinates and track objects across the night sky.'],
 ['graph.shortest_path',12,'Mathematics','Find the least expensive path between two points in a network with weighted, directed connections.'],
 ['LeanDojo v2',6,'Mathematics','Search a Lean repository for useful lemmas, then check each step of a proof.'],
 ['faster-whisper',13,'Audio','Transcribe speech on your own computer and link each line of text to its place in the recording.'],
 ['signal.spectrum',9,'Audio','Break a sampled waveform into frequencies and see which ones carry the strongest signal.'],
 ['NVIDIA NOCA',7,'Agents'],['Serena',10,'Agents'],['MuJoCo',5,'Engineering'],['GeoPandas',14,'Science'],
 ['DuckDB',15,'Research'],['Qiskit',8,'Science'],['SymPy',2,'Mathematics'],['CadQuery',3,'Engineering'],
 ['Ruflo',4,'Agents'],['DeepSeek-Math-V2',11,'Mathematics'],
 ['math.linear_fit',2,'Mathematics'],['geo.great_circle',0,'Science'],['StatsForecast',9,'Mathematics'],
 ['physics.rc_step',12,'Engineering'],['signal.peaks',4,'Audio'],['math.histogram',10,'Mathematics'],
 ['Hugging Face Diffusers',13,'Visual media'],['Blender MCP',7,'Engineering'],['Polars',14,'Research'],
 ['FLUX.1-schnell',5,'Visual media'],['PyMC',6,'Mathematics'],['Google OR-Tools',1,'Engineering']
];
const TITLES = {
 'usgs.earthquake_query':'USGS earthquake search','usgs.earthquake_count':'USGS earthquake count','usgs.earthquake_event':'USGS earthquake details',
 'worldbank.series':'World Bank time series','worldbank.indicator':'World Bank indicators','worldbank.country':'World Bank country profile','github.repository':'GitHub repository',
 'github.releases':'GitHub releases','github.commit':'GitHub commit','npm.search':'npm package search','npm.latest':'Latest npm release','pypi.project':'PyPI project','gbif.taxon_search':'GBIF species search','crossref.search':'Crossref paper search',
 'treasury.public_debt':'US public debt','huggingface.model_search':'Hugging Face models','huggingface.dataset_search':'Hugging Face datasets',
 'forecast.holt':'Holt trend forecast','graph.shortest_path':'Shortest path','signal.spectrum':'Frequency spectrum',
 'signal.convolve':'Signal convolution','signal.peaks':'Peak detection','math.linear_fit':'Linear regression',
 'math.sha256':'SHA-256 checksum','math.summary':'Descriptive statistics','math.ema':'Exponential moving average',
 'math.zscore':'Standard scores','math.rolling_minmax':'Rolling min and max','math.returns':'Investment returns',
 'geo.great_circle':'Great-circle distance','geo.map_tile':'Map tile coordinates','physics.rc_step':'Capacitor voltage',
 'physics.wall_heat':'Heat flow through a wall','forecast.errors':'Forecast errors','stats.wilson':'Wilson interval',
 'text.metrics':'Text statistics','graph.toposort':'Topological sort','pocket.overview':'Catalog overview',
 'pocket.get':'Find an exact entry','pocket.search':'Search the catalog','nasa.image_search':'NASA image search',
 'geometry.convex_hull':'Convex hull','optimize.knapsack':'Knapsack optimizer','numerics.solve':'Linear equation solver',
 'stats.entropy':'Shannon entropy','numerics.integrate':'Trapezoidal integration','stats.outliers':'Outlier detection',
 'data.csv_parse':'Parse CSV','data.csv_render':'Create CSV','data.json_pointer':'JSON pointer','data.json_diff':'Compare JSON'
};
const titleCase = str => str.replace(/[_-]/g,' ').replace(/^./,x=>x.toUpperCase());
function stripMarkup(str) {
  return String(str||'').replace(/&amp;/g,'&').replace(/&quot;/g,'"').replace(/&#39;|&apos;/g,"'")
    .replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/!\[[^\]]*\]\([^\s]*\)/g,'')
    .replace(/\[([^\]]+)\]\([^\s]+\)/g,'$1').replace(/<\/?[a-z]+(?:\s[^>]*)?>/gi,' ')
    .replace(/^\s*[#>\s]+|[*]{2}|^[\s()|]+/g,'').replace(/\s+/g,' ').trim();
}
function displayName([kind,raw,desc,origin,route]) {
  if (TITLES[raw]) return TITLES[raw];
  if (kind==='tool') return titleCase(raw.replace('mcp__codex_apps__'+route+'_','').replace(/^mcp__[^_]+__/,''));
  if (kind==='skill') return titleCase(raw.replace(/^.*:/,''));
  if (kind==='local') return titleCase(raw.split('.').slice(1).join(' '));
  if (kind==='remote') return (origin || '').toUpperCase()+' · '+titleCase(raw.split('.').slice(1).join(' '));
  return raw;
}
const norm = value => String(value).normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function parseCatalog(catalog) {
  const preferred = new Map();
  const order = ['frontier','local','adapter','workflow','model','remote','ecosystem','recipe','tool','skill','plugin_lead','repository','plugin','mcp'];
  for(const row of catalog.rows) {
    const old = preferred.get(row[1]);
    if (!old || order.indexOf(row[0])<order.indexOf(old[0])) preferred.set(row[1],row);
  }
  const items=catalog.rows.map((row,index)=>{
    const [kind,raw,descr,origin,route] = row;
    const id = 'PTI-'+String(index+1).padStart(5,'0');
    const rank = preferred.get(raw)===row ? PICKS.findIndex(x=>x[0]===raw) : -1;
    const pick = PICKS[rank];
    const name = displayName(row), code=KINDS[kind]||['References','Reference'];
    const isLocal=kind==='local', isPublic=kind==='remote',isOnline=isPublic&&typeof Providers!=='undefined'&&Providers.has(raw);
    let description=pick?.[3] || stripMarkup(descr);
    if (kind==='repository' && (!description||description.startsWith('http'))) description='Explore the project documentation and the archived reference for '+name+'.';
    if (kind==='plugin' && ['parsed','unparsed',''].includes(description)) description='A plugin manifest for '+name+' from the Pocket archive.';
    if (kind==='mcp' && description==='Configuration reference') description='A saved server configuration for '+name+' using '+origin+'.';
    if (!description) description='View the access details for '+name+'.';
    const terms=norm([name,raw.replaceAll('_',' '),kind==='tool'||kind==='frontier'?origin:'',description.slice(0,115)].join(' '));
    const topic=pick?.[2] || WORDS.find(([k,re])=>re.test(terms))?.[0] ||
      ({model:'Agents',local:'Mathematics',remote:'Research',repository:'Development',plugin:'Development',ecosystem:'Development',mcp:'Agents',workflow:'Agents'}[kind] || 'Productivity');
    const [tone,symbol,skin]=CATEGORIES[topic];
    const body=pick?.[1] ?? (index%3===0?(index*13+3)%16:skin);
    const caption=isLocal?'Run locally':isOnline?'Live lookup':isPublic?'Desktop query':kind==='tool'?origin:kind==='frontier'?topic:code[1];
    const search=norm([name,raw,origin,description,topic,id,code[0],row[6],caption].join(' '));
    const priority=rank>=0?rank:500+order.indexOf(kind);
    return {id,index,kind,name,raw,description,topic,tone,symbol,body,caption,type:code[1],row,isLocal,isPublic,isOnline,priority,search,sortName:norm(name)};
  });
  items.sort((a,b)=>a.priority-b.priority||a.index-b.index);
  return items;
}
function filterItems(items,query,category,kind) {
  const q=norm(query),tokens=q.split(/\s+/).filter(Boolean);
  const hits=items.filter(v=>(!category||v.topic===category)&&(!kind||(kind==='runnable'?v.isLocal||v.isOnline:kind==='online'?v.isOnline:kind==='handoff'?!v.isLocal&&!v.isOnline:v.kind===kind))&&
      tokens.every(t=>v.search.includes(t)));
  if(q) {
    const weight=x=>x.sortName===q || norm(x.raw)===q || x.id.toLowerCase()===q?0:
      x.sortName.startsWith(q)?1:x.sortName.includes(q)?2:tokens.every(t=>x.sortName.includes(t))?3:4;
    const ranks=new Map(hits.map(x=>[x,weight(x)]));
    hits.sort((a,b)=>ranks.get(a)-ranks.get(b));
  }
  return hits;
}
function routeInfo(item) {
  const [k,n,d,o,source,needs,license,url,rev,status]=item.row;
  let route=source, require=needs, website=url, note=status;
  if(k==='tool'){
    route=n;require='Connect '+o+' in a compatible host. Check its permissions and input fields before use.';
  } else if(k==='skill'){
    route=source||n;require='Open this skill in the package that supplies it. The host must support its tools.';
  } else if(k==='plugin_lead'){
    website='https://chatgpt.com/plugins';route='Find '+n+' in the plugin directory and check availability and permissions with its publisher.';
    note='Directory listing';
  } else if(k==='plugin'||k==='mcp'||k==='repository'){
    require='This is a reference to a file in the original archive. The archive itself is separate.';
  }
  return {route:route||'Check the project documentation for setup.',require,license,url:/^https:\/\//.test(website||'')?website:null,rev,note};
}

// Each tour connects real entries. The short notes explain the link at each stop.
const TOURS = [
 {id:'weather',title:'Predict the weather',intro:'From a global model to a forecast you can check.',icon:'globe',steps:[
   ['NeuralGCM','Start in the atmosphere. NeuralGCM uses physics to move air across the globe and machine learning to estimate processes that happen at smaller scales.'],
   ['GeoPandas','Choose a region. Match weather stations to the boundaries of a city or watershed before comparing their readings.'],
   ['forecast.holt','Try a simple baseline. Fit a trend to a few days of temperatures and project the next three days.'],
   ['forecast.errors','Check the forecast against observations. Compare mean absolute error with the bias to see whether your estimates tend to run hot or cold.']
 ]},
 {id:'signals',title:'Listen to starlight',intro:'Find the rhythm hidden in a telescope reading.',icon:'sound',steps:[
   ['Astropy','Start with a light curve. Brightness measurements taken at regular intervals can reveal a repeating signal from a distant star.'],
   ['math.normalize','Scale the brightness readings to a common range. Large measurements are easier to compare this way.'],
   ['signal.spectrum','Look for periodic changes. The tallest bar in a frequency spectrum tells you which oscillation is strongest.'],
   ['signal.peaks','Look back at the brightness values. Compare the sample positions of neighboring peaks to estimate a period.']
 ]},
 {id:'studio',title:'From image to motion',intro:'Explore a creative workflow in four stops.',icon:'film',steps:[
   ['FLUX.1-schnell','Start with a concept image. A clear silhouette on a simple background will make it easier to recover the shape in the next step.'],
   ['TRELLIS.2-4B','Reconstruct a textured object from the image. Inspect the surfaces the camera could not see in the original view.'],
   ['Blender MCP','Bring the object into a scene, set the lights and frame the first shot. Render a still to use as your starting image.'],
   ['FramePack','Use that still to begin a video. Compare the last frame with the first to see which details held steady.']
 ]},
 {id:'data',title:'Make sense of a series',intro:'Run all five calculations right in the browser.',icon:'graph',steps:[
   ['math.summary','Start with the center and spread of a small sample. Compare its mean to its median.'],
   ['math.histogram','Group the same values into bins to see where observations cluster. Change the edges to see what the bins hide.'],
   ['stats.outliers','Find observations far beyond the middle half of the data. A flag is a reason to investigate the reading.'],
   ['math.moving_average','Smooth the sequence with a moving average. Compare a short window with a longer one.'],
   ['math.linear_fit','Fit a line through the observations. The slope tells you how much the reading changes per step, on average.']
 ]},
 {id:'robot',title:'Build a virtual robot',intro:'Follow a design from geometry to simulation.',icon:'cube',steps:[
   ['CadQuery','Define a mechanical part with dimensions you can adjust. A parametric model makes it easy to compare several joint designs.'],
   ['MuJoCo','Add joints, masses and friction. Use a physics simulation to see how the parts move together.'],
   ['graph.shortest_path','Map the reachable states as a weighted graph. Find a route from the start to the goal with the lowest cost.'],
   ['NVIDIA PhysicsNeMo','Use repeated simulation results to train an approximation of the system. Compare each prediction with the simulator before trusting the estimate.']
 ]},
 {id:'geometry',title:'Map a journey',intro:'Measure distances, routes and regions locally.',icon:'route',steps:[
   ['geo.great_circle','Choose two points on Earth. Estimate the shortest surface distance and the compass heading at departure.'],
   ['geo.map_tile','Find the map tile containing your destination. Increase the zoom level to see how the tile coordinates change.'],
   ['geometry.convex_hull','Switch to a flat local map. Enclose a set of points with the smallest convex polygon that contains them.'],
   ['geometry.polygon','Measure the boundary. Enter the vertices in order to calculate area, perimeter and the center of the polygon.']
 ]}
];
const tourSamples = {
  weather:{'forecast.holt':{values:[17,18,17,21,19,22,23,24],alpha:.58,beta:.33,horizon:3},'forecast.errors':{actual:[24,23,26],predicted:[25.07,26.21,27.34]}},
  signals:{'math.normalize':{values:[12,14,12,10,12,14,12,10,12,14,12,10]},
    'signal.spectrum':{values:[0,1,0,-1,0,1,0,-1,0,1,0,-1],sample_hz:8},'signal.peaks':{values:[12,14,12,10,12,14,12,10,12,14,12,10],threshold:13}},
  geometry:{'geo.great_circle':{from:[37.7749,-122.4194],to:[35.6762,139.6503]},'geo.map_tile':{lat:35.6762,lon:139.6503,zoom:6},'geometry.convex_hull':{points:[[0,0],[3,1],[2,2],[4,0],[5,3],[0,3]]},'geometry.polygon':{points:[[0,0],[4,0],[5,3],[0,3]]}}
};
const readings=[12,14,16,15,18,34,19,21,23,22];
tourSamples.data={
  'math.summary':{values:readings},'math.histogram':{values:readings,edges:[10,15,20,25,30,35]},
  'stats.outliers':{values:readings},'math.moving_average':{values:readings,window:3},
  'math.linear_fit':{x:readings.map((_,i)=>i+1),y:readings}
};

