// Deterministic unit tests. The real GPU/model is not available in this test.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source=fs.readFileSync(new URL("../static/browser-ai-worker.js",import.meta.url),"utf8")
  .replace('await import("https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.82/+esm")','mockSDK');
const coaching="Good start. Explain why direct indexing is fast and give a concrete example.";
const question="How do arrays store elements?";
const answer="Arrays use indexed slots to store elements.";
const context={role:"Software Developer",kind:"Technical",difficulty:"Medium",position:1,total:5,
  question,sample:"Elements are stored in indexed positions."};

async function run({text=coaching,mode="interview",position=1,body=answer,skip=false,fail=false}={}) {
  const events=[],calls=[];
  let listener;
  const self={postMessage:m=>events.push(m),addEventListener:(_,fn)=>listener=fn};
  const mockSDK={CreateMLCEngine:async()=>({chat:{completions:{create:async args=>{
    calls.push(args);
    if(fail)throw new Error("Failed to fetch https://example.invalid/secret-token");
    return (async function*() {
      for(let i=0;i<text.length;i+=10)yield {choices:[{delta:{content:text.slice(i,i+10)}}]};
    })();
  }}}})};
  vm.runInNewContext(source,{self,navigator:{gpu:{requestAdapter:async()=>({})}},mockSDK});
  await listener({data:{mode,context:{...context,position},answer:body,language:"",skip}});
  return {events,calls,result:JSON.parse(JSON.stringify(events.at(-1).results))};
}

let count=0;
let t=await run({mode:"setup"});
assert.equal(t.calls.length,0);count++;
t=await run({skip:true});assert.equal(t.calls.length,0);count++;
t=await run({body:"x".repeat(1801)});assert.equal(t.calls.length,0);count++;
t=await run();
assert.equal(t.calls.length,1);assert(!("response_format" in t.calls[0]));
assert.equal(t.calls[0].max_tokens,48);
assert.equal(t.result.browser_feedback.coaching,coaching);
assert(!t.result.browser_feedback.criteria);
assert(!t.events.some(e=>e.type==="partial"));count++;
t=await run({text:"COACHING: "+coaching});
assert.equal(t.result.browser_feedback.coaching,coaching);count++;
for(const text of [
  coaching+" You should also",
  "Partial model response: "+coaching,
  coaching+"\nSCORES: 8,7,6,9,5",
  coaching+"\nNEXT QUESTION: What is a stack?",
  answer,
  "An array stores elements in indexed positions.",
  "Your answer is correct. Add an example of a rectangle.",
  "SCORES: 9,9,9,9,9",
  JSON.stringify({feedback:coaching,scores:[1,2,3,4,5]}),
]){
  t=await run({text});
  assert(!t.result.browser_feedback, "Should reject: "+text);
  assert(!t.result.browser_question);
  count++;
}
t=await run({fail:true});assert(!t.result.browser_feedback);
assert(!JSON.stringify(t.events).includes("secret-token"));count++;
console.log(count+" mocked hybrid worker scenarios passed.");
