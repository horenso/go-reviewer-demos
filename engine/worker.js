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

    locateFile:path=>new URL(path+"?v=2",location.href).href
  });
  module.FS.writeFile("/model.bin.gz",bytes);
  module._kgeSetForceCpu(mode==="cpu"?1:0);
  const loaded = await module.ccall("kgeLoad","number",["string","number"],
    ["/model.bin.gz",boardXSize+100*boardYSize],{async:true});
  if (!loaded) throw Error(module.ccall("kgeError","string",[],[]));
  if (mode==="gpu" && !module._kgeBackendIsGpu()) throw Error("WebGPU unavailable. Choose Browser CPU.");
  return module;
}

// Check a single NN evaluation without search randomness. Compare the
// complete policy, white win probability and predicted lead.
async function probe({boardXSize,boardYSize}) {
  const size = boardXSize*boardYSize;
  const ptr = engine._malloc((size+8)*4);
  try {
    engine.HEAP32[ptr/4] = Math.floor(size/3);
    engine.HEAP32[ptr/4+1] = 1;
    const values = ptr+8;
    const ok = await engine.ccall("kgeEvalSeqKata","number",Array(9).fill("number"),
      [ptr,ptr+4,1,2,7.5,0,values+20,values,0],{async:true});
    if (!ok) throw Error("Engine validation failed.");
    return Array.from(engine.HEAPF32.subarray(values/4,values/4+size+6));
  } finally { engine._free(ptr); }
}

// Emscripten starts the same script for each pthread and installs its own handler.
if (self.name !== "em-pthread") self.onmessage = async ({data})=>{
  try {
    engine ??= await initialize(data);
    if (data.probe) return postMessage({row:await probe(data)});
    const start = performance.now();
    const json = await engine.ccall("review","string",["string"],[JSON.stringify(data)],{async:true});
    const row = JSON.parse(json);
    if (row.error) throw Error(row.error);
    const limit = data.boardXSize*data.boardYSize + Math.abs(data.komi);
    if (data.mode==="gpu" && [row.rootInfo,...row.moveInfos].some(m=>
        !Number.isFinite(m.scoreLead) || Math.abs(m.scoreLead)>limit ||
        !Number.isFinite(m.winrate) || m.winrate<0 || m.winrate>1))
      throw Error("Invalid GPU analysis. Choose Browser CPU.");
    const rate = row.rootInfo.visits*1000/(performance.now()-start);
    row.source = "Browser "+(engine._kgeBackendIsGpu()?"WebGPU":"CPU")+" · "+data.model;
    row.rate = rate.toFixed(1);
    postMessage({row});
  } catch (error) {
    postMessage({error:error.message || String(error)});
  }
};
