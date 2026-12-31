// Fake-clock browser bridge tests. The real GPU/browser is not used.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source=fs.readFileSync(new URL("../static/browser-ai.js",import.meta.url),"utf8")
  .replace("export function prepareBrowserAI","function prepareBrowserAI")
  .replaceAll("import.meta.url",'"https://test.invalid/static/browser-ai.js"');
function make({mode="interview",body="An iterator supports lazy consumption.",gpu=true,skip=false,remaining=10000}={}) {
  let now=0, worker, hidden=[],next=0,terminated=0;
  const status={textContent:""};
  const timers=new Map(), listeners=new Map();
  const cancel={hidden:true,addEventListener:(name,fn)=>listeners.set(name,fn),removeEventListener:name=>listeners.delete(name)};
  const form={dataset:{browserMode:mode,browserContext:JSON.stringify({question:"Explain iterators.",sample:"Iterators use next."})},
    querySelectorAll:()=>hidden.slice(),querySelector:()=>cancel,appendChild:node=>hidden.push(node)};
  const context={
    Date:{now:()=>now},URL,console:{info(){},warn(){}},
    navigator:gpu?{gpu:{}}:{},
    FormData:class {get(name){return name==="body"?body:"";}},
    document:{createElement:()=>({remove(){hidden=hidden.filter(n=>n!==this);}})},
    Worker:class {
      constructor(){worker=this;}
      postMessage(){}
      terminate(){terminated++;}
    },
    setTimeout:(fn,delay)=>{const id=++next;timers.set(id,{fn,at:now+delay});return id;},
    clearTimeout:id=>timers.delete(id)
  };
  vm.runInNewContext(source,context);
  let settled=false;
  const task=context.prepareBrowserAI(form,{value:skip?"skip":"submit"},status,remaining).then(()=>settled=true);
  function advance(target){
    for(const [id,t] of [...timers].sort((a,b)=>a[1].at-b[1].at)){
      if(t.at<=target&&timers.has(id)){now=t.at;timers.delete(id);t.fn();}
    }
    now=target;
  }
  return {task,advance,worker:()=>worker,hidden:()=>hidden,terminated:()=>terminated,cancel,settled:()=>settled,
          finish:()=>listeners.get("click")?.(),timers};
}
let count=0;
for(const opts of [{mode:"setup"},{skip:true},{gpu:false},{body:"x".repeat(1801)},{remaining:0}]){
  const t=make(opts);await t.task;assert.equal(t.worker(),undefined);assert.equal(t.timers.size,0);count++;
}
{
  const t=make();assert(t.worker());
  t.advance(2500);t.worker().onmessage({data:{type:"result",results:{browser_feedback:{coaching:"Mention StopIteration."}}}});
  await t.task;assert.equal(t.hidden().length,1);assert.equal(t.terminated(),1);assert.equal(t.timers.size,0);count++;
}
{
  const t=make();
  t.advance(9999);
  t.worker().onmessage({data:{type:"progress",stage:"model",message:"Loading (99%)"}});
  await Promise.resolve();assert.equal(t.settled(),false);
  t.advance(10000);await t.task;
  assert.equal(t.hidden().length,0);assert.equal(t.terminated(),1);assert.equal(t.cancel.hidden,true);
  t.worker().onmessage({data:{type:"result",results:{browser_feedback:{coaching:"Late reply."}}}});
  assert.equal(t.hidden().length,0);count++;
}
{
  const t=make({remaining:3000});t.advance(3000);await t.task;
  assert.equal(t.terminated(),1);count++;
}
{
  const t=make();t.finish();await t.task;assert.equal(t.hidden().length,0);assert.equal(t.terminated(),1);count++;
}
{
  const t=make();t.worker().onerror();await t.task;assert.equal(t.terminated(),1);assert.equal(t.timers.size,0);count++;
}
{
  const t=make();t.worker().onmessage({data:{type:"result",results:{}}});await t.task;
  assert.equal(t.hidden().length,0);assert.equal(t.terminated(),1);count++;
}
console.log(count+" fast-coaching bridge scenarios passed.");
