/* Discovery is a prerequisite check, never a claim of successful execution.
   This constant is project source. No arguments, paths or input are spliced in. */
export const probe=[
  'import importlib.util,importlib.metadata,shutil,json,sys',
  'from zoneinfo import ZoneInfo',
  'd={"python":".".join(map(str,sys.version_info[:3])),"python311":sys.version_info >= (3,11)}',
  'for pkg,mod in [("Pillow","PIL"),("lxml","lxml"),("python-docx","docx"),("XlsxWriter","xlsxwriter"),("openpyxl","openpyxl"),("ReportLab","reportlab")]:',
  '    try:',
  '        d[pkg]=importlib.metadata.version(pkg)[:48] if importlib.util.find_spec(mod) else None',
  '    except (ValueError,ImportError,OSError): d[pkg]=None',
  'for name in ("ffmpeg","inkscape","node"): d[name]=bool(shutil.which(name))',
  'try:',
  '    for name in ("UTC","America/Chicago","America/New_York","America/Los_Angeles","Europe/London","Europe/Paris","Asia/Tokyo","Asia/Kolkata","Australia/Sydney"): ZoneInfo(name)',
  '    d["timeZones"]=True',
  'except Exception: d["timeZones"]=False',
  'print(json.dumps(d))'
].join('\n');

const need=new Map([
  ['pocket_native_docx',['python-docx','lxml']],
  ['pocket_native_docx_table',['python-docx','lxml']],
  ['pocket_native_workbook',['XlsxWriter']],
  ['pocket_native_workbook_chart',['openpyxl']],
  ['pocket_native_pdf',['ReportLab','Pillow']],
  ['calendar.timezone_convert',['timeZones']]
]);
for(const id of ['palette','heatmap','chart','drawing']) need.set('pocket_native_'+id,['inkscape']);
for(const id of ['pcm_audit','pcm_compare']) need.set('pocket_native_'+id,['ffmpeg']);
for(const id of ['png_audit','png_compare']) need.set('pocket_native_'+id,['Pillow']);

const jsGroups=new Set(['math','research_art','operations','tables','charts']);
export function prerequisites(groups,host) {
  const missing=new Map(),conditional=[];
  for(const [group,descriptors] of Object.entries(groups)) for(const {name} of descriptors) {
    const required=need.get(name)??(group==='image'?['Pillow']:jsGroups.has(group)?['node']:[]);
    const absent=required.filter(k=>!host[k]);
    if(absent.length) missing.set(name,absent);
    if(name==='pocket_native_schedule' && !host.inkscape)
      conditional.push({name,option:'render_png',missing:['inkscape'],alternative:'Leave render_png false to keep the SVG.'});
  }
  return {missing,conditional};
}
