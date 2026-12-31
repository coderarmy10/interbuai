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
    catch {return Promise.resolve();}
  }
  if (!navigator.gpu) {
    status.textContent="WebGPU unavailable; using Demo fallback.";
    return Promise.resolve();
  }
  return new Promise(resolve=>{
    let worker;
    let done=false;
    let timeout;
    const cancel=form.querySelector(".browser-cancel");
    const complete=results=>{
      if (done) return;
      done=true;
      clearTimeout(timeout);
      worker?.terminate();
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
      complete({});
    };
    try{
      worker=new Worker(new URL("./browser-ai-worker.js",import.meta.url),{type:"module"});
      worker.onmessage=e=>{
        if(e.data.type==="progress")status.textContent=String(e.data.message||"Preparing…").slice(0,250);
        if(e.data.type==="result")complete(e.data.results);
      };
      worker.onerror=()=>complete({});
      timeout=setTimeout(()=>complete({}),180000);
      if(cancel){cancel.hidden=false;cancel.addEventListener("click",cancelRun);}
      worker.postMessage({mode,context,answer:String(fields.get("body")||""),language:fields.get("language")||"",skip});
    }catch{complete({});}
  });
}
