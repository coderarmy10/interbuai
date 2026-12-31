/* Optional local AI coaching. A fixed deadline includes loading and generation.
   On timeout, terminate the worker; ordinary server-side rubric feedback proceeds. */
const MAX_WAIT_MS = 10000;

export function prepareBrowserAI(form, submitter, status, deadline = Date.now() + MAX_WAIT_MS) {
  // Never leave feedback from a prior (failed or restored) form submission.
  form.querySelectorAll('input[type="hidden"][name="browser_feedback"]').forEach(input=>input.remove());
  if (form.dataset.browserMode!=="interview" || submitter?.value==="skip") return Promise.resolve();
  const fields=new FormData(form);
  const answer=String(fields.get("body")||"").trim();
  const remaining=Math.min(MAX_WAIT_MS, deadline-Date.now());
  if (!answer || answer.length>1800 || remaining<=0 || !navigator.gpu) {
    status.textContent="Checking with the quick practice rubric…";
    return Promise.resolve();
  }
  let context;
  try {context=JSON.parse(form.dataset.browserContext);}
  catch {status.textContent="Checking with the quick practice rubric…";return Promise.resolve();}
  return new Promise(resolve=>{
    let worker, timeout;
    let done=false;
    let lastStage="startup";
    const started=Date.now();
    const cancel=form.querySelector(".browser-cancel");
    const complete=(results, reason)=>{
      if(done)return;
      done=true;
      clearTimeout(timeout);
      if(worker)worker.terminate();
      if(cancel){cancel.hidden=true;cancel.removeEventListener("click",cancelRun);}
      if(results?.browser_feedback) {
        const input=document.createElement("input");
        input.type="hidden";
        input.name="browser_feedback";
        input.value=JSON.stringify(results.browser_feedback);
        form.appendChild(input);
        status.textContent="Saving answer and coaching…";
      } else {
        status.textContent="Checking with the quick practice rubric…";
      }
      console.info("[Browser AI] "+reason+"; "+Math.round((Date.now()-started)/1000)+"s; stage: "+lastStage);
      resolve();
    };
    const cancelRun=()=>complete({},"Quick feedback selected");
    try {
      // This deadline is absolute; progress messages never extend it.
      timeout=setTimeout(()=>complete({},"10 second coaching budget reached"), Math.max(0, Math.min(remaining,deadline-Date.now())));
      worker=new Worker(new URL("./browser-ai-worker.js?v=5.1",import.meta.url),{type:"module"});
      worker.onmessage=e=>{
        if(done)return;
        if(Date.now()>=deadline){complete({},"Coaching deadline reached");return;}
        if(e.data.type==="progress") {
          lastStage=String(e.data.stage||lastStage);
          status.textContent=String(e.data.message||"Preparing local AI…").slice(0,160);
        } else if(e.data.type==="diagnostic") {
          // Use the fixed diagnostic category only, never model output.
          console.warn("[Browser AI] "+String(e.data.message||"Local coaching unavailable").slice(0,160));
        } else if(e.data.type==="result") {
          complete(e.data.results,"Local coaching finished");
        }
      };
      worker.onerror=()=>complete({},"Local worker unavailable");
      worker.onmessageerror=()=>complete({},"Local worker message error");
      if(cancel){cancel.hidden=false;cancel.addEventListener("click",cancelRun);}
      worker.postMessage({mode:"interview",context,answer,language:fields.get("language")||"",skip:false});
    }catch{complete({},"Could not start local AI worker");}
  });
}
