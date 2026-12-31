/* Bridge from normal Flask forms to opt-in local AI. No API secrets. */
export function prepareBrowserAI(form, submitter, status) {
  const mode=form.dataset.browserMode;
  // The bank gives the first question instantly; skipping also needs no model.
  if (mode!=="interview" || submitter?.value==="skip") return Promise.resolve();
  const fields=new FormData(form);
  const answer=String(fields.get("body")||"").trim();
  if (!answer || answer.length>1800) {
    console.info("[Browser AI] No local coaching: empty or long answer; demo feedback will be used.");
    return Promise.resolve();
  }
  let context;
  try {context=JSON.parse(form.dataset.browserContext);}
  catch {console.error("[Browser AI] Invalid interview context.");return Promise.resolve();}
  const skip=false;
  if (!navigator.gpu) {
    status.textContent="WebGPU unavailable; using Demo fallback.";
    console.error("[Browser AI] adapter: WebGPU unavailable.");
    return Promise.resolve();
  }
  return new Promise(resolve=>{
    let worker;
    let done=false;
    let timeout;
    let hardTimeout;
    let lastStage="startup";
    let lastProgress="";
    let lastLogged="";
    let diagnosticSeen=false;
    let partial={};
    const started=Date.now();
    function fail(message) {
      diagnosticSeen=true;
      console.error("[Browser AI] "+message);
      status.textContent=message.slice(0,250);
    }
    function resetTimeout() {
      clearTimeout(timeout);
      timeout=setTimeout(()=>{
        fail("Timeout: no progress for 180 seconds at "+lastStage+". Last progress: "+lastProgress);
        complete(partial);
      },180000);
    }
    const cancel=form.querySelector(".browser-cancel");
    const complete=results=>{
      if (done) return;
      done=true;
      clearTimeout(timeout);
      clearTimeout(hardTimeout);
      worker?.terminate();
      const received=Object.keys(results||{}).filter(k=>["browser_question","browser_feedback"].includes(k));
      console.info("[Browser AI] Completed in "+Math.round((Date.now()-started)/1000)+"s; output fields: "+(received.join(", ")||"none"));
      if(!received.length && !diagnosticSeen && !skip) console.warn("[Browser AI] No model output; the server may use Demo fallback.");
      if(cancel){cancel.hidden=true;cancel.removeEventListener("click",cancelRun);}
      for (const key of ["browser_question","browser_feedback"]) {
        form.querySelectorAll('input[type="hidden"][name="'+key+'"]').forEach(input=>input.remove());
        if (results?.[key]) {
          const input=document.createElement("input");
          input.type="hidden";
          input.name=key;
          input.value=JSON.stringify(results[key]);
          form.appendChild(input);
        }
      }
      resolve();
    };
    const cancelRun=()=>{
      console.info("[Browser AI] Cancelled by user.");
      complete({});
    };
    try{
      worker=new Worker(new URL("./browser-ai-worker.js?v=4",import.meta.url),{type:"module"});
      worker.onmessage=e=>{
        if( e.data.type==="progress") {
          const stage=String(e.data.stage||lastStage);
          const message=String(e.data.message||"Preparing…").slice(0,250);
          if (stage!==lastStage || message!==lastProgress) resetTimeout();
          lastStage=stage;
          lastProgress=message;
          status.textContent=message;
          if (e.data.stage && stage!==lastLogged) {
            console.info("[Browser AI] Stage: "+stage);
            lastLogged=stage;
          }
        }
        if(e.data.type==="diagnostic") {
          fail(e.data.stage+": "+e.data.message+" ("+e.data.errorType+")");
        }
        if(e.data.type==="partial") partial={...partial,...e.data.results};
        if(e.data.type==="result")complete({...partial,...e.data.results});
      };
      worker.onerror=()=>{
        fail("Worker failed at "+lastStage+". Check browser compatibility and network.");
        complete(partial);
      };
      worker.onmessageerror=()=>{
        fail("Browser worker message could not be read.");
        complete(partial);
      };
      console.info("[Browser AI] Starting local inference (hybrid coaching v4).");
      resetTimeout();
      hardTimeout=setTimeout(()=>{
        fail("Total time limit reached (5 minutes) at "+lastStage+". Last progress: "+lastProgress);
        complete(partial);
      },300000);
      if(cancel){cancel.hidden=false;cancel.addEventListener("click",cancelRun);}
      worker.postMessage({mode,context,answer,language:fields.get("language")||"",skip});
    }catch{fail("Could not start local AI worker.");complete({});}
  });
}
