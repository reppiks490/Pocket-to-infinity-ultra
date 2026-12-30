// Build Star Atlas from the same public snapshot as the main explorer.
// Resolve the Atlas v2 order on every build so old local projects still link correctly.
const atlasBundle=__ATLAS_CONTENT__;
const atlasPositions=__ATLAS_ORDER__;
async function atlasResponse(data,groups,attachment){
 const input=new Blob([decodeBase64(atlasBundle)]).stream().pipeThrough(new DecompressionStream('gzip'));
 const [shared,template]=await new Response(input).json();
 const catalog=galaxyIndex(data,groups);
 const index={...catalog,rows:atlasPositions.map(i=>catalog.rows[i])};
 const text=JSON.stringify(index).replaceAll('<','\\u003c').replaceAll('>','\\u003e').replaceAll('&','\\u0026');
 const content=template.replaceAll('__RC_ASSET__',()=>shared).replace('__MAP_DATA__',()=>text);
 const sources=['api.github.com','huggingface.co','learn.microsoft.com','registry.modelcontextprotocol.io','pypi.org','registry.npmjs.org','api.crossref.org','api.worldbank.org','api.fiscaldata.treasury.gov','api.gbif.org','www.ebi.ac.uk','earthquake.usgs.gov','services.swpc.noaa.gov','rubygems.org','api.deps.dev','gitlab.com','images-api.nasa.gov','www.loc.gov'];
 const headers={'content-type':'text/html; charset=utf-8','cache-control':'public, max-age=180','referrer-policy':'no-referrer','x-content-type-options':'nosniff',
  'content-security-policy':"default-src 'none'; img-src data: blob:; media-src blob:; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'; connect-src 'self' "+sources.map(x=>'https://'+x).join(' ')};
 if(attachment)headers['content-disposition']='attachment; filename="Pocket-Atlas.html"';
 return new Response(content,{headers})
}
