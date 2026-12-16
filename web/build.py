# Makes web/site/ from the artifact page: same tree, but wishes live in Supabase.
import pathlib, shutil
here = pathlib.Path(__file__).parent
s = (here.parent / 'tree' / 'index.html').read_text()

def cut(start, end, new):
    global s
    i = s.index(start); j = s.index(end, i)
    s = s[:i] + new + s[j:]

def sub(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)

backend = '''const cfg=window.FSE_CONFIG||{};
const online=!!(cfg.url&&cfg.key);
let counts={},device=readLocal('fse-device')[0],reported=new Set(readLocal('fse-reported'));
if(!device){
  device=([1e7]+-1e3+-4e3+-8e3+-1e11).replace(/[018]/g,c=>(c^crypto.getRandomValues(new Uint8Array(1))[0]&15>>c/4).toString(16));
  writeLocal('fse-device',[device]);
}
async function rpc(fn,args){
  const headers={apikey:cfg.key,'Content-Type':'application/json'};
  if(cfg.key.startsWith('ey'))headers.Authorization='Bearer '+cfg.key;
  const r=await fetch(cfg.url+'/rest/v1/rpc/'+fn,{method:'POST',headers,body:JSON.stringify(args||{})});
  const text=await r.text();
  if(!r.ok)throw new Error(text);
  return text?JSON.parse(text):null;
}
async function refresh(){
  try{
    const rows=await rpc('get_wishes');
    counts={};
    shared=rows.map(d=>{counts[d.id]=Number(d.socks)||0;return clean(d.id,{text:d.body,to:d.to_phrase,from:d.from_phrase,country:d.country,p:[d.x,d.y,d.z]});})
      .filter(w=>w&&!reported.has(w.id));
    redraw();openPending();
  }catch(e){}
}
let pending=location.hash;
function openPending(){
  if(pending&&mode==='walk'&&wishes.some(w=>'#w-'+w.id===pending)){pending='';openFromHash();}
}
function connect(){
  if(!online)return;
  refresh();setInterval(()=>{if(!document.hidden)refresh();},20000);
}
// returns true when everyone can see it
async function keepWish(w){
  local.push(w);writeLocal(KEY,local);redraw();
  if(!online)return false;
  try{
    await rpc('add_wish',{p_id:w.id,p_body:w.text,p_to:w.to,p_from:w.from||'',p_country:w.country||'',p_x:w.p[0],p_y:w.p[1],p_z:w.p[2]});
    // the shared copy is now the only one, so a hidden wish stays hidden
    refresh().then(()=>{if(shared.some(x=>x.id===w.id)){local=local.filter(x=>x.id!==w.id);writeLocal(KEY,local);redraw();}});
    return true;
  }catch(e){return false;}
}
const socksOf=id=>Math.max(counts[id]||0,mySocks.has(id)?1:0);
function giveSock(w){
  if(mySocks.has(w.id))return;
  mySocks.add(w.id);writeLocal('fse-socks',[...mySocks]);
  counts[w.id]=(counts[w.id]||0)+1;redraw();chime();
  if(online)rpc('give_sock',{p_wish:w.id,p_device:device}).catch(()=>{});
}
'''
# swap the artifact's database code for the Supabase version
sub("let db=null,myId=null,shared=[],sockDocs={},mySocks=new Set();", "let shared=[],mySocks=new Set();const myId=null,sockDocs={};")
cut("const socksOf=id=>{", "function redraw(){", "")
cut("async function connect(){", "const halo=new THREE.Sprite", backend + "\n")

# a report button on other people's wishes
sub('<p id="sockhint">', '<button id="report">Report this wish</button>\n  <div id="reportask" hidden><p>Hide this wish for you and send it for review?</p><button id="reportyes">Yes, report it</button><button id="reportno">Keep it</button></div>\n  <p id="sockhint">')
sub("$('sock').hidden=$('sockhint').hidden=mine||own;$('socks').hidden=mine;",
    "$('sock').hidden=$('sockhint').hidden=mine||own;$('socks').hidden=mine;$('report').hidden=mine||own||!online;$('reportask').hidden=true;")
sub("$('another').addEventListener('click',()=>{",
    """$('report').addEventListener('click',()=>{$('report').hidden=true;$('reportask').hidden=false;$('reportno').focus();});
$('reportno').addEventListener('click',()=>{$('reportask').hidden=true;$('report').hidden=false;$('report').focus();});
$('reportyes').addEventListener('click',()=>{
  const id=reading.id;
  reported.add(id);writeLocal('fse-reported',[...reported]);
  rpc('report_wish',{p_wish:id}).catch(()=>{});
  shared=shared.filter(w=>w.id!==id);redraw();$('down').click();
});
$('another').addEventListener('click',()=>{""")
sub("#socks{font-size:14px;", "#note #report{background:none;color:#6d5538;font-size:12px;font-weight:400;text-decoration:underline;padding:0;min-height:32px}\n#reportask:not([hidden]){display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:8px}#reportask p{width:100%;margin:0;font-size:14px}#note #reportask button{font-size:14px;padding:0 16px;min-height:40px;background:transparent;color:#3a2616;border:1px solid #a58a62}\n#socks{font-size:14px;")
sub('<script type="importmap">', '<script src="config.js"></script>\n<script type="importmap">')

if not s.lstrip().lower().startswith('<!doctype'):
    s = '<!DOCTYPE html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n' + s
(here / 'site').mkdir(exist_ok=True)
(here / 'site' / 'index.html').write_text(s)
shutil.copy(here / 'config.js', here / 'site' / 'config.js')
print('built', len(s))
