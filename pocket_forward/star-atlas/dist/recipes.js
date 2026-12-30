'use strict';
// Each link uses the one-based step, output field, and optional table column.
const Recipes=(()=>{
  const catalog=[
    ['shift','Find a regime change','Data','Replace isolated spikes, then estimate sustained changes in the level.',7,[
      ['signal.hampel',{values:[1,1,1,43,1,1,1,9,9,9,9,9,9],radius:2,threshold:3}],
      ['signal.change_points',{penalty:6},{values:[1,'values']}]
    ]],
    ['cycles','Reveal a repeating cycle','Science','Combine repeated observations by phase and measure the pattern’s amplitude.',0,[
      ['signal.phase_fold',{values:[1,4,8,4,1,5,7,3,2,4,9,5],period:4}],
      ['signal.envelope_rms',{window:2},{values:[1,'values']}]
    ]],
    ['scarcity','Forecast sparse demand','Business','Estimate the rate of intermittent requests and measure how concentrated they are.',10,[
      ['mix.list',{values:[0,4,0,0,0,7,0,3,0,0,0,8]}],
      ['forecast.croston',{alpha:0.3},{values:[1,'values']}],
      ['stats.gini',{},{values:[1,'values']}]
    ]],
    ['sensor','Clean up sensor readings','Science','Filter noise, estimate a nondecreasing trend and inspect the distribution.',4,[
      ['signal.kalman_scalar',{values:[1,2,3,2,5,6,4,6,9],process_variance:0.6,measurement_variance:1}],
      ['stats.isotonic',{},{values:[1,'values']}],
      ['stats.empirical_cdf',{queries:[1,3,5,7]},{values:[2,'values']}]
    ]],
    ['forecast','Check a forecast','Business','Hide the last four months, forecast them, then measure the miss.',2,[
      ['mix.clip',{values:[82,87,91,89,95,103,106,108,107,119,125,127,131,132,136,144,147,150,155,162],holdout:4}],
      ['forecast.holt',{alpha:.5,beta:.16},{values:[1,'training'],horizon:[1,'horizon']}],
      ['forecast.errors',{},{actual:[1,'actual'],predicted:[2,'forecast']}]
    ]],
    ['orders','From CSV to report','Data','Turn a sales export into totals by store and rank the results.',7,[
      ['data.csv_parse',{text:'store,product,revenue\nPortland,Poster,128\nChicago,Print,206\nAustin,Print,163\nPortland,Print,240\nChicago,Frame,420\nAustin,Frame,501\nBoston,Frame,235\nBoston,Print,110'}],
      ['mix.clean',{},{rows:[1,'rows']}],
      ['data.aggregate',{group:'store',value:'revenue'},{rows:[2,'rows']}],
      ['data.sort',{key:'sum',descending:true},{rows:[3,'groups']}],
      ['data.csv_render',{columns:['group','count','sum','mean']},{rows:[4,'rows']}]
    ]],
    ['signals','Find hidden frequencies','Audio','Split a synthetic signal into frequencies and identify the strongest peaks.',4,[
      ['signal.spectrum',{values:Array.from({length:128},(_,i)=>+(.78*Math.sin(2*Math.PI*6*i/128)+.32*Math.sin(2*Math.PI*17*i/128)+.1*Math.cos(2*Math.PI*33*i/128)).toFixed(5)),sample_hz:1280}],
      ['signal.peaks',{threshold:.05},{values:[1,'amplitude']}],
      ['mix.peaks',{},{frequency_hz:[1,'frequency_hz'],indices:[2,'indices'],heights:[2,'heights']}]
    ]],
    ['climate','Climate comparison','Research','Compare NASA temperature anomalies with measured CO₂ over the same years.',0,[
      ['mix.data',{rows:OBS.climate.map(([year,temperature,co2])=>({year,temperature,co2})),source:'NASA GISTEMP v4 (°C vs. 1951–1980) and NOAA GML Mauna Loa (ppm), 1959–2025. Correlation alone does not show cause.'}],
      ['mix.compare',{},{x:[1,'rows','temperature'],y:[1,'rows','co2']}],
      ['math.linear_fit',{},{x:[1,'rows','co2'],y:[1,'rows','temperature']}]
    ]],
    ['language','Edit and compare','Writing','Replace a phrase, count words, and measure how much the text changed.',13,[
      ['mix.text',{text:'A great tool makes a difficult thing easier.\nA great tool also helps you discover a better question.'}],
      ['text.replace',{old:'great tool',new:'good map',limit:20},{text:[1,'text']}],
      ['text.metrics',{},{text:[2,'text']}],
      ['text.edit_distance',{},{left:[1,'text'],right:[2,'text']}],
      ['mix.bundle',{},{first:[3],second:[4]}]
    ]],
    ['shape','Survey a boundary','Geometry','Draw the convex hull of scattered points and calculate its area and perimeter.',12,[
      ['geometry.convex_hull',{points:[[0,0],[1,2],[2,2],[0,4],[3,5],[6,4],[4,3],[5,1],[3,-1],[6,3]]}],
      ['geometry.polygon',{},{points:[1,'hull']}]
    ]],
    ['stocks','Measure downside','Finance','Compare changes and worst drawdown on a sample price series.',1,[
      ['mix.list',{values:[110,113,109,119,122,117,110,109,118,111,113,120,125,136,122,116,120,134]}],
      ['math.returns',{kind:'simple'},{values:[1,'values']}],
      ['math.summary',{},{values:[2,'returns']}],
      ['math.drawdown',{},{values:[1,'values']}],
      ['mix.bundle',{},{first:[3],second:[4,'max_drawdown']}]
    ]],
    ['spike','Investigate a spike','Monitoring','Smooth a noisy reading and locate outliers in the residuals.',10,[
      ['mix.list',{values:[110,113,109,111,112,153,114,113,113,118,111,113,112,115,114,112,110,105,113,111,111,110]}],
      ['math.ema',{alpha:.22},{values:[1,'values']}],
      ['mix.pair',{operation:'Subtract'},{x:[1,'values'],y:[2,'ema']}],
      ['stats.outliers',{},{values:[3,'values']}]
    ]],
    ['catalog','Build a tool shortlist','Discovery','Find matching tools in the Pocket registry and produce a CSV of their names and access routes.',6,[
      ['pocket.search',{query:'audio',kind:'any',limit:12}],
      ['data.select',{keys:['name','description','route']},{rows:[1]}],
      ['data.csv_render',{columns:['name','description','route']},{rows:[2,'rows']}]
    ]],
    ['gdp','World Bank indicators','Public data','Get an annual series and summarize year-over-year changes.',15,[
      ['worldbank.series'],['math.returns',{kind:'simple'},{values:[1,'values']}],
      ['mix.scale',{factor:100,offset:0},{values:[2,'returns']}],['math.summary',{},{values:[3,'values']}]
    ]],
    ['quake','Earthquake distribution','Public data','Search USGS by date, then bin the magnitudes and summarize the sample.',0,[
      ['usgs.earthquake_query'],['math.histogram',{edges:[-5,0,1,2,3,4,5,6,7,8,10]},{values:[1,'magnitudes']}],
      ['math.summary',{},{values:[1,'magnitudes']}]
    ]],
    ['packages','Compare package reach','Public data','Search npm and compare weekly downloads across matching packages.',11,[
      ['npm.search'],['math.rank',{},{values:[1,'downloads']}],
      ['math.summary',{},{values:[1,'downloads']}]
    ]]
  ];
  function list(){
    return catalog.map(([id,name,category,summary,body,steps])=>({id,name,category,body,summary,steps,online:category==='Public data'}))
      .filter(x=>x.steps.every(([k])=>Flow.find(k)&&Flow.mode(Flow.find(k))!=='manual'));
  }
  function build(id){
    const r=list().find(k=>k.id===id);
    if(!r)throw Error('This combination is unavailable.');
    return Flow.recipe(r.name,r.steps);
  }
  return {list,build};
})();
