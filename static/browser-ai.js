/* Bridge from normal Flask forms to opt-in local AI. No API secrets. */
export function prepareBrowserAI(form, submitter, status) {
  const mode=form.dataset.browserMode;
  if (!mode) return Promise.resolve();
  const browserOption=form.querySelector("[name=browser_ai]");
  if (mode==="setup" && !browserOption?.checked) return Promise.resolve();
  const fields=new FormData(form);
  const skip=submitter?.value==="skip";
  let context;
  if (mode==="setup") {
    context=Object.fromEntries(["role","level","difficulty","kind","total"].map(key=>[key,fields.get(key)]));
    context.position=1;
    if (fields.get("use_resume")==="yes") {
      try {context.skills=JSON.parse(form.dataset.browserSkills||"[]").slice(0,8).map(s=>String(s).slice(0,80));}
      catch {context.skills=[];}
    }
  } else {
    try {context=JSON.parse(form.dataset.browserContext);}
    catch {console.error("[Browser AI] Invalid interview context.");return Promise.resolve();}
  }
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
      if(mode==="setup" && browserOption) {
        browserOption.checked=false;
        const paid=form.querySelector("[name=consent]");
        if(paid)paid.checked=false;
      }
      console.info("[Browser AI] Cancelled by user.");
      complete({});
    };
    try{
      worker=new Worker(new URL("./browser-ai-worker.js?v=3",import.meta.url),{type:"module"});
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
      console.info("[Browser AI] Starting local inference (text generation update v3).");
      resetTimeout();
      hardTimeout=setTimeout(()=>{
        fail("Total time limit reached (5 minutes) at "+lastStage+". Last progress: "+lastProgress);
        complete(partial);
      },300000);
      if(cancel){cancel.hidden=false;cancel.addEventListener("click",cancelRun);}
      worker.postMessage({mode,context,answer:String(fields.get("body")||""),language:fields.get("language")||"",skip});
    }catch{fail("Could not start local AI worker.");complete({});}
  });
}
