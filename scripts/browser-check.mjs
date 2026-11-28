// Optional Windows browser QA using installed Chrome and native CDP. No packages.
import { spawn } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  writeFileSync,
  readFileSync,
  mkdtempSync,
  rmSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve, basename, sep } from "node:path";
const executable = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].find(existsSync);
if (!executable)
  throw new Error(
    "An installed Chrome or Edge is needed for this optional check",
  );
const outputDir = resolve("artifacts/runs/browser");
const profile = mkdtempSync(join(tmpdir(), "causa-browser-"));
const chrome = spawn(
  executable,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-first-run",
    "--remote-debugging-port=9228",
    `--user-data-dir=${profile}`,
    "about:blank",
  ],
  { windowsHide: true, stdio: "ignore" },
);
let ws;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let target;
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch("http://127.0.0.1:9228/json/new?about:blank", {
        method: "PUT",
      });
      target = await r.json();
      break;
    } catch {
      await wait(200);
    }
  }
  if (!target) throw new Error("Browser did not launch");
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  let id = 0;
  const pending = new Map(),
    errors = [];
  ws.addEventListener("message", (event) => {
    const data = JSON.parse(event.data);
    if (data.id) {
      const p = pending.get(data.id);
      pending.delete(data.id);
      data.error ? p.reject(Error(data.error.message)) : p.resolve(data.result);
    }
    if (data.method === "Runtime.exceptionThrown")
      errors.push(data.params.exceptionDetails.text);
  });
  const call = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const current = ++id;
      pending.set(current, { resolve, reject });
      ws.send(JSON.stringify({ id: current, method, params }));
    });
  const evaluate = async (expression) => {
    const r = await call("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text);
    return r.result.value;
  };
  const until = async (expression, attempts = 100) => {
    for (let i = 0; i < attempts; i++) {
      if (await evaluate(expression)) return;
      await wait(100);
    }
    throw new Error("Timed out: " + expression);
  };
  const click = async (text) => {
    const clicked = await evaluate(
      `(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.includes(${JSON.stringify(text)}));if(!b)return false;b.click();return true})()`,
    );
    if (!clicked) throw new Error("Button not found: " + text);
  };
  const screenshot = async (name) => {
    const r = await call("Page.captureScreenshot", {
      format: "png",
      captureBeyondViewport: true,
    });
    writeFileSync(resolve(outputDir, name), Buffer.from(r.data, "base64"));
  };
  mkdirSync(outputDir, { recursive: true });
  await call("Runtime.enable");
  await call("Page.enable");
  await call("Emulation.setDeviceMetricsOverride", {
    width: 1512,
    height: 1100,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await call("Page.navigate", { url: "http://127.0.0.1:8000" });
  await until(
    `document.querySelector('.hypothesis') && document.body.textContent.includes('Investigation complete')`,
  );
  await screenshot("dashboard.png");
  await click("Time machine");
  await until(`!!document.querySelector('.intervention-row select')`);
  await evaluate(
    `(()=>{const s=document.querySelector('.intervention-row select');const setter=Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set;setter.call(s,'off');s.dispatchEvent(new Event('change',{bubbles:true}))})()`,
  );
  await until(
    `document.querySelector('.outcome-panel').textContent.includes('Incident prevented')`,
  );
  await screenshot("counterfactual.png");
  await click("Evaluation lab");
  await click("Run evaluation");
  await until(`!!document.querySelector('tbody tr')`);
  if ((await evaluate(`document.querySelectorAll('tbody tr').length`)) !== 12)
    throw new Error("Evaluation row count");
  await screenshot("evaluation.png");
  await click("Evidence locker");
  await until(`document.querySelectorAll('.evidence-card').length===7`);
  await evaluate(`document.querySelector('.evidence-card').click()`);
  await until(`!!document.querySelector('[role="dialog"]')`);
  await evaluate(
    `document.querySelector('[aria-label="Close evidence inspector"]').click()`,
  );
  await click("The cache stampede");
  await until(
    `document.querySelector('.incident-identity h2').textContent==='The cache stampede' && document.body.textContent.includes('Investigation complete')`,
  );
  await click("Investigation");
  await until(
    `document.querySelector('.finding-panel h2')?.textContent.includes('coalescing')`,
  );
  await click("The expired trust");
  await until(
    `document.querySelector('.finding-panel h2')?.textContent.includes('key refresh')`,
  );
  await call("Emulation.setDeviceMetricsOverride", {
    width: 390,
    height: 844,
    deviceScaleFactor: 1,
    mobile: true,
  });
  await wait(300);
  const overflow = await evaluate(
    `document.documentElement.scrollWidth>innerWidth`,
  );
  if (overflow) throw new Error("Page overflows on mobile");
  await screenshot("mobile.png");
  const graphFits = await evaluate(
    `(()=>{const c=document.querySelector('.graph-canvas'),box=c.getBoundingClientRect();return [...c.querySelectorAll('.graph-node')].every(n=>{const r=n.getBoundingClientRect();return r.left>=box.left-1&&r.right<=box.right+1})})()`,
  );
  if (!graphFits) throw new Error("Mobile graph nodes are clipped");
  await call("Emulation.setDeviceMetricsOverride", {
    width: 1512,
    height: 1100,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await click("The checkout cascade");
  await until(
    `document.querySelector('.finding-panel h2')?.textContent.includes('pool reduced')`,
  );
  await click("Evidence locker");
  await evaluate(
    `(()=>{const input=document.querySelector('.search-form input');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,'pool');input.dispatchEvent(new Event('input',{bubbles:true}));window.auditFetch=window.fetch.bind(window);window.fetch=(...args)=>String(args[0]).includes('/evidence?')?new Promise((resolve,reject)=>window.auditFetch(...args).then(r=>setTimeout(()=>resolve(r),1200),reject)):window.auditFetch(...args)})()`,
  );
  await wait(100);
  await evaluate(`document.querySelector('.search-form').requestSubmit()`);
  await click("The expired trust");
  await until(
    `document.querySelector('.incident-identity h2').textContent==='The expired trust'`,
  );
  await wait(1600);
  if (
    await evaluate(
      `document.querySelector('.search-meta').textContent.includes('matches')`,
    )
  )
    throw new Error("Stale search crossed incidents");
  await evaluate("window.fetch=window.auditFetch");
  await click("Investigate your records");
  const sample = JSON.stringify(
    JSON.parse(readFileSync("examples/incident.json", "utf8")),
  );
  await evaluate(
    `(()=>{const t=document.querySelector('[aria-label="Incident records JSON"]');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(t,${JSON.stringify(sample)});t.dispatchEvent(new Event('input',{bubbles:true}))})()`,
  );
  await wait(100);
  await click("Investigate records");
  await until(
    `document.querySelector('.finding-panel h2')?.textContent.includes('Retention policy changed')`,
  );
  await evaluate(
    `window.auditBlob=null;window.auditURL=URL.createObjectURL.bind(URL);URL.createObjectURL=b=>{window.auditBlob=b;return window.auditURL(b)}`,
  );
  await click("Export report");
  const exported = await evaluate("window.auditBlob.text().then(JSON.parse)");
  if (
    exported.incident !== "custom" ||
    exported.investigation.conclusion !== null ||
      exported.investigation.tentative_lead !== "D1" ||
    !exported.records.length
  )
    throw new Error("Custom export invalid");
  await click("Time machine");
  await until(
    `document.body.textContent.includes('No causal simulation model was supplied')`,
  );
  await screenshot("custom-records.png");
  await click("Investigation");
  await click("Investigate your records");
  const setRecords = async (value) => {
    await evaluate(
      `(()=>{const t=document.querySelector('[aria-label="Incident records JSON"]');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(t,${JSON.stringify(value)});t.dispatchEvent(new Event('input',{bubbles:true}))})()`,
    );
    await wait(100);
  };
  await setRecords(
    JSON.stringify([
      {
        id: "T1",
        time: "10:00:00",
        kind: "constructor",
        text: "Malformed input must not unmount the dashboard.",
      },
      { id: "T2", time: "10:01:00", text: "A valid second observation." },
    ]),
  );
  await click("Investigate records");
  await wait(150);
  if (
    !(await evaluate(
      'document.getElementById("root").children.length>0 && !!document.querySelector("[role=alert]")',
    ))
  )
    throw new Error("Malformed record handling failed");
  await setRecords(sample);
  await click("Investigate records");
  await until(
    `!document.querySelector('.import-panel') && !document.querySelector('.incident-controls .primary').disabled`,
  );
  await click("Evidence locker");
  await evaluate(
    `(()=>{const i=document.querySelector('.search-form input');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,'audit');i.dispatchEvent(new Event('input',{bubbles:true}));window.savedFetch=window.fetch.bind(window);window.fetch=(...a)=>String(a[0]).includes('/evidence?')?new Promise((resolve,reject)=>window.savedFetch(...a).then(r=>setTimeout(()=>resolve(r),1200),reject)):window.savedFetch(...a)})()`,
  );
  await wait(100);
  await evaluate('document.querySelector(".search-form").requestSubmit()');
  await click("Investigate your records");
  await click("Investigate records");
  await wait(1600);
  await click("Evidence locker");
  if (
    await evaluate(
      'document.querySelector(".search-form .primary").textContent.includes("Searching")',
    )
  )
    throw new Error("Import left stale search state");
  await evaluate("window.fetch=window.savedFetch");
  await click("Investigate your records");
  await setRecords(readFileSync("examples/modelled-incident.json", "utf8"));
  await click("Investigate records");
  await until(
    `!document.querySelector('.import-panel') && !document.querySelector('.incident-controls .primary').disabled`,
  );
  await click("Time machine");
  await until(`document.querySelectorAll('.intervention-row').length===2`);
  await evaluate(
    `(()=>{const s=document.querySelector('.intervention-row select');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,'off');s.dispatchEvent(new Event('change',{bubbles:true}))})()`,
  );
  await until(
    `document.querySelector('.outcome-panel').textContent.includes('Incident prevented')`,
  );
  // Wide imported graphs must retain every node inside the SVG coordinate bounds.
  await click("Investigate your records");
  const wide = JSON.parse(readFileSync("examples/modelled-incident.json", "utf8"));
  wide.model.nodes = Array.from({length: 8}, (_,i) => ({id: 'wide'+i, label:'Branch '+i, parents:[], rule:'all'}));
  wide.model.nodes.push({id:'failure',label:'Failure',parents:wide.model.nodes.map(n=>n.id),rule:'any'});
  wide.model.simulation.effects = {};
  await setRecords(JSON.stringify(wide));
  await click("Investigate records");
  await until(`!document.querySelector('.import-panel') && !document.querySelector('.incident-controls .primary').disabled`);
  await click("Investigation");
  for (const mobile of [false,true]) {
    await call("Emulation.setDeviceMetricsOverride", {width:mobile?390:1512,height:mobile?844:1100,deviceScaleFactor:1,mobile});
    await wait(200);
    const fits = await evaluate(`(()=>{const svg=document.querySelector('.graph-canvas svg'),v=svg.viewBox.baseVal;return [...svg.querySelectorAll('.graph-node')].every(n=>{const m=n.transform.baseVal.consolidate().matrix;return m.e>=0&&m.f>=0&&m.e+140<=v.width&&m.f+64<=v.height})&&! (document.documentElement.scrollWidth>innerWidth)})()`);
    if(!fits)throw Error('Wide graph bounds or page overflow');
  }
  await screenshot("wide-model-mobile.png");
  if (process.argv.includes('--live')) {
    await call("Emulation.setDeviceMetricsOverride", {width:1512,height:1100,deviceScaleFactor:1,mobile:false});
    await click("The checkout cascade");
    await until(`!document.querySelector('.incident-controls .primary').disabled`);
    await evaluate(`(()=>{const s=document.querySelector('[aria-label="Investigation mode"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,'gemini');s.dispatchEvent(new Event('change',{bubbles:true}))})()`);
    await wait(100);
    await evaluate(`document.querySelector('.incident-controls .primary').click()`);
    await until(`!document.querySelector('.incident-controls .primary').disabled && document.body.textContent.includes('Investigation complete')`, 900);
    await evaluate('window.auditBlob=null');
    await click('Export report');
    const live=await evaluate('window.auditBlob.text().then(JSON.parse)');
    const r=live.investigation;
    if(r.mode!=='gemini'||r.llm_calls!==2||!['supported','probable','tentative','insufficient'].includes(r.decision_level))throw Error('Live UI investigation failed: '+JSON.stringify(r.warnings));
    const label={supported:'Supported diagnosis',probable:'Probable diagnosis',tentative:'Tentative hypothesis',insufficient:'Insufficient evidence'}[r.decision_level];
    if(!await evaluate(`document.querySelector('.confidence').textContent.includes(${JSON.stringify(label)})`))throw Error('Decision level not shown');
    writeFileSync(resolve(outputDir,'correction-live-browser.json'),JSON.stringify(live,null,2));
    await screenshot('correction-live-dashboard.png');
    console.log('Live browser QA passed:',r.decision_level,'root',r.root_event,'calls',r.llm_calls);
  }
  if (errors.length) throw new Error(errors.join("; "));
  console.log(
    "Browser QA passed: investigation, 12-case evaluation, evidence inspector, mobile graph, stale-search and import races, malformed-input guard, report export and custom-model simulation.",
  );
} finally {
  ws?.close();
  chrome.kill();
  await wait(500);
  const safeProfile = resolve(profile);
  if (
    safeProfile.startsWith(resolve(tmpdir()) + sep) &&
    basename(safeProfile).startsWith("causa-browser-")
  ) {
    try {
      rmSync(safeProfile, { recursive: true, force: true });
    } catch {}
  }
}
