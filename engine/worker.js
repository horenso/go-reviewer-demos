importScripts("kataeval-mt.js");

let engine;
async function initialize({model, mode, boardXSize, boardYSize}) {
  const url = new URL(model+".bin.gz",location.href);
  let cache;
  try { cache = await caches.open("go-review-g170-v1"); } catch {}
  let response = await cache?.match(url);
  if (!response) {
    response = await fetch(url);
    if (!response.ok) throw Error("Could not download KataGo model.");
    try { await cache?.put(url,response.clone()); } catch {}
  }
  const bytes = new Uint8Array(await response.arrayBuffer());
  const module = await createKata({
    mainScriptUrlOrBlob:new URL("kataeval-mt.js",location.href).href,
    locateFile:path=>new URL(path,location.href).href
  });
  module.FS.writeFile("/model.bin.gz",bytes);
  module._kgeSetForceCpu(mode==="cpu"?1:0);
  const loaded = await module.ccall("kgeLoad","number",["string","number"],
    ["/model.bin.gz",boardXSize+100*boardYSize],{async:true});
  if (!loaded) throw Error(module.ccall("kgeError","string",[],[]));
  if (mode==="gpu" && !module._kgeBackendIsGpu()) throw Error("WebGPU unavailable. Choose Browser CPU.");
  return module;
}

if (self.name !== "em-pthread") self.onmessage = async ({data})=>{
  try {
    engine ??= await initialize(data);
    const start = performance.now();
    const json = await engine.ccall("review","string",["string"],[JSON.stringify(data)],{async:true});
    const row = JSON.parse(json);
    if (row.error) throw Error(row.error);
    const rate = row.rootInfo.visits*1000/(performance.now()-start);
    row.source = "Browser "+(engine._kgeBackendIsGpu()?"WebGPU":"CPU")+" · "+data.model;
    row.rate = rate.toFixed(1);
    postMessage({row});
  } catch (error) {
    postMessage({error:error.message || String(error)});
  }
};
