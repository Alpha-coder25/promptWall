import { spawn } from "node:child_process";
import { setTimeout as wait } from "node:timers/promises";
const chrome = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const profile = `D:/PromptWall/demo/logs/chrome-check-${Date.now()}`;
const port = 9335;
const child = spawn(chrome, ["--headless=new",`--remote-debugging-port=${port}`,`--user-data-dir=${profile}`,"--no-first-run","--window-size=1400,900","about:blank"], { stdio: "ignore" });
let target=null;
for (let i=0;i<40 && !target;i++){ await wait(250); try { const list=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); target=list.find(x=>x.type==="page"); } catch {} }
const ws=new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
let id=0;const pending=new Map();ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
const send=(method,params={})=>new Promise(res=>{id++;pending.set(id,res);ws.send(JSON.stringify({id,method,params}));});
await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate",{url:"http://127.0.0.1:8000/live"}); await wait(1500);
await send("Runtime.evaluate",{expression:`document.querySelector("#email").value="policy@demo.test";document.querySelector("#password").value="custos-demo-password";document.querySelector("#signin").click();`});
await wait(3500);
const evalCount = (sel) => `document.querySelectorAll("${sel}").length`;
const counts = {};
for (const [k,sel] of [["events","#events tr"],["approvals","#approvals tr"],["alerts","#alerts tr"],["tools","#tools tr"],["agents","#agents tr"]]) {
  const r = await send("Runtime.evaluate",{expression: evalCount(sel)});
  counts[k]=r.result.result.value;
}
console.log(JSON.stringify(counts));
const who = await send("Runtime.evaluate",{expression:`document.querySelector("#who").textContent`});
console.log("who:", who.result.result.value);
ws.close(); child.kill();
