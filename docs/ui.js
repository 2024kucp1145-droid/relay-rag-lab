const $ = s => document.querySelector(s);
const main = $("#main");
const names = {bm25:"BM25", boosted:"Boosted", guarded:"Guarded", identity:"Identity",
  dense:"MiniLM", hybrid:"Hybrid", hybrid_raw:"Hybrid · raw", flan:"FLAN-T5", focused:"Focused FLAN"};
const samples = {
  "Wrong device":"How long is the Studio camera dimming delay?",
  "Paraphrase":"How long until Studio lights dim?",
  "Direct lookup":"What is the Dock gateway reconnect delay?",
  "Ambiguous site":"What is the wind alert threshold?",
  "Known failure":"What is the Vault scanner open alert delay?"
};
let data, search, question = samples["Wrong device"];
const esc = s => String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
function source(id, score, open=false) {
  const b = data.books.find(b => b.id === id);
  return `<details ${open?"open":""}><summary><span>${score??""}</span>${id} · ${esc(b.title)}</summary>
    <pre>${esc(b.body.trim())}</pre></details>`;
}
function output(r, replay=false) {
  const verdict = replay ? (r.correct ? "Correct":"Miss") : (r.claim ? "Answered":"Refused");
  return `<div class="answer"><span class="tag ${(replay?!r.correct:!r.claim)?"warn":""}">${verdict}</span>
    <div>${esc(r.answer)}</div></div>
    ${r.hits.map(([id,s],i)=>source(id,s.toFixed(3),!replay && !i)).join("")}`;
}
function ask() {
  main.innerHTML = `<small>RAG Answer Quality Lab &nbsp; / &nbsp; 24 IoT runbooks</small>
    <h1>Can you trust the citation?</h1>
    <p>Ask about a device setting. Compare two answers and inspect the evidence behind each one.</p>
    <section><form><input aria-label="Question" maxlength="300" required><button class="run">Compare →</button></form>
    <div class="chips">${Object.keys(samples).map(k=>`<button>${k}</button>`).join("")}</div>
    <div id="context"></div></section>
    <div class="grid">${["guarded","identity"].map((mode,i)=>`<article><div class="row"><small>Live · 0${i+1}</small>
    <select aria-label="Mode ${i+1}">${Object.keys(names).slice(0,4).map(m=>`<option value="${m}" ${mode===m?"selected":""}>${names[m]}</option>`).join("")}</select></div>
    <div class="result" aria-live="polite"></div></article>`).join("")}</div>
    <p>Live browser search with template answers. Scores rank documents within each mode. <a href="#benchmark">Explore recorded MiniLM and FLAN-T5 runs →</a></p>`;
  const input = $("input");
  input.value = question;
  function compare() {
    question = input.value.trim();
    const hint = question===samples["Wrong device"] ? "R21 covers lights. Watch how the identity check handles a camera question." :
      question===samples["Known failure"] ? "The scanner is absent from the inventory. Both default modes can still return a door sensor setting." : "";
    $("#context").innerHTML = hint ? "<p>"+hint+"</p>" : "";
    document.querySelectorAll("article").forEach(a=>{
      a.querySelector(".result").innerHTML = output(search(question,a.querySelector("select").value));
    });
  }
  $("form").onsubmit = e=>{e.preventDefault();compare()};
  document.querySelectorAll("select").forEach(s=>s.onchange=compare);
  document.querySelectorAll(".chips button").forEach(b=>b.onclick=()=>{input.value=samples[b.textContent];compare()});
  compare();
}
function benchmark() {
  const rows = data.runs.identity;
  function rate(list,key) {
    const group = list.filter(r=>r[key]!==null);
    return group.filter(r=>r[key]).length+"/"+group.length;
  }
  main.innerHTML = `<small>Recorded runs · 72 questions · 9 modes</small><h1>Where do answers fail?</h1>
  <p>Test split · 36 answerable questions and 8 unknowns. The other 28 questions are development examples.</p>
  <section class="scroll"><table><thead><tr><th>Mode</th><th>Hit@1</th><th>Hit@3</th><th>Faithful</th><th>Exact</th><th>Refusals</th></tr></thead>
  <tbody>${Object.entries(data.runs).map(([m,list])=>{
    const test = list.filter(r=>r.split==="test");
    const values = [names[m],rate(test,"hit1"),rate(test,"hit3"),rate(test,"faithful"),
      rate(test.filter(r=>r.doc),"correct"),rate(test.filter(r=>!r.doc),"correct")];
    return "<tr>"+values.map(x=>"<td>"+x+"</td>").join("")+"</tr>";
  }).join("")}</tbody></table>
  <p>Faithful counts answers supported by the cited field. Exact requires the expected device, field and value. Refusals count correctly rejected unknowns.</p>
  <a href="https://github.com/2024kucp1145-droid/relay-rag-lab/blob/main/results/pairs.md">New device challenge · Identity refused 4 of 6 mismatches ↗</a></section>
  <h2>Replay a question</h2><select id="case" aria-label="Recorded question">${rows.map((r,i)=>
    `<option value="${i}">${r.split} · ${esc(r.question)}</option>`).join("")}</select>
  <p id="gold"></p><div class="grid" id="runs"></div>`;
  const select = $("#case");
  select.value = rows.findIndex(r=>r.question===samples["Wrong device"]);
  select.onchange = ()=>{
    const i = select.value, row = rows[i];
    $("#gold").textContent = "Expected · "+(row.doc ? [row.doc,row.field,row.value].join(" / ") : "Refuse");
    $("#runs").innerHTML = Object.entries(data.runs).map(([m,list])=>
      `<article><h2>${names[m]}</h2>${output(list[i],true)}</article>`).join("");
  };
  select.onchange();
}
function sources() {
  main.innerHTML = `<small>Source library · 24 documents</small><h1>Explore the runbooks</h1>
  <p>Each synthetic device has two settings. Select one to compare live answers.</p>
  <div class="grid">${data.books.map(b=>`<article>${source(b.id,"",true)}<div class="chips">${Object.keys(b.fields).map(f=>
    `<button data-id="${b.id}">${esc(f)}</button>`).join("")}</div></article>`).join("")}</div>`;
  document.querySelectorAll("button").forEach(btn=>btn.onclick=()=>{
    const book = data.books.find(b=>b.id===btn.dataset.id);
    question = "What is the "+btn.textContent+" for the "+book.title+"?";
    location.hash = "ask";
  });
}
function render() {
  const page = ["#benchmark","#sources"].includes(location.hash) ? location.hash : "#ask";
  document.querySelectorAll("nav a").forEach(a=>a.toggleAttribute("aria-current",a.hash===page));
  ({"#benchmark":benchmark,"#sources":sources,"#ask":ask})[page]();
  window.scrollTo(0,0);
}
fetch("data.json").then(r=>r.json()).then(d=>{
  data=d; search=makeSearch(d); window.onhashchange=render; render();
}).catch(e=>{main.textContent="Unable to open the demo. Please reload.";console.error(e)});

