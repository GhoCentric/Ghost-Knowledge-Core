// Exact Python source runs in a WASM worker; no JS simulation fallback.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.mjs";
const RUNTIME="0.27.7";
const FILES={
  "game.py":"python-game.txt","session.py":"python-session.txt","conventional.py":"python-conventional.txt","ui_model.py":"python-ui-model.txt","browser_bridge.py":"python-browser-bridge.txt",
  "ghost_knowledge_preview/__init__.py":"python-engine-init.txt","ghost_knowledge_preview/api.py":"python-engine-api.txt","ghost_knowledge_preview/_core.py":"python-engine-core.txt",
  "native_contract.json":"native_contract.json"
};
async function fetchBytes(path){
  const r=await fetch(new URL(path,import.meta.url),{cache:"no-store"});
  if(!r.ok)throw Error("Load failed: "+path+" (HTTP "+r.status+")");
  return new Uint8Array(await r.arrayBuffer());
}
async function sha(bytes){return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");}
let runtime,receipt,ready=false,failed=false;
async function boot(){
  const mb=await fetchBytes("manifest.json"),manifest=JSON.parse(new TextDecoder().decode(mb));
  if(manifest.schema!==1||manifest.runtime!==RUNTIME)throw Error("Build manifest mismatch");
  runtime=await loadPyodide({indexURL:"https://cdn.jsdelivr.net/pyodide/v0.27.7/full/"});
  if(runtime.version!==RUNTIME)throw Error("Unexpected Python runtime "+runtime.version);
  runtime.FS.mkdirTree("/signal/ghost_knowledge_preview");
  const blobs=await Promise.all(Object.entries(FILES).map(async ([n,path])=>{
    const bytes=await fetchBytes(path);
    if(await sha(bytes)!==manifest.files[path])throw Error("Source hash mismatch: "+n);
    return [n,bytes];
  }));
  for(const [n,b] of blobs)runtime.FS.writeFile("/signal/"+n,b);
  runtime.runPython("import sys; sys.path.insert(0, '/signal'); import browser_bridge as bridge");
  const contract=new TextDecoder().decode(blobs.find(x=>x[0]==="native_contract.json")[1]);
  runtime.globals.set("_contract_json",contract);
  const traces=JSON.parse(runtime.runPython("bridge.selftest_json(_contract_json)"));
  receipt={schema:1,status:"WASM_CONTRACT_PASS",runtime:RUNTIME,manifest_sha256:await sha(mb),
           contract_sha256:manifest.files["native_contract.json"],traces};
  ready=true;
  return { ...JSON.parse(runtime.runPython("bridge.initial_json()")),receipt };
}
let bootPromise;
self.onmessage=async ({data})=>{
  const id=data.id;
  try{
    if(failed)throw Error("Runtime stopped; reload the page");
    if(data.type==="init"){
      if(!bootPromise)bootPromise=boot();
      self.postMessage({id,result:await bootPromise});return;
    }
    if(!ready)throw Error("Runtime not ready");
    if(data.type!=="command"||typeof data.action!=="string")throw Error("Invalid request");
    runtime.globals.set("_game_action",data.action);
    const result=JSON.parse(runtime.runPython("bridge.command_json(_game_action)"));
    self.postMessage({id,result});
  }catch(e){failed=true;self.postMessage({id,error:String(e.message||e)});}
};
