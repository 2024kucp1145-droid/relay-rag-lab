const $ = s => document.querySelector(s);
const main = $("#main");
const names = {bm25:"BM25", boosted:"Keyword boost", guarded:"Basic checks", identity:"Device check",
  dense:"MiniLM", hybrid:"Hybrid", hybrid_raw:"Hybrid · raw", flan:"FLAN-T5", focused:"Focused FLAN"};
const samples = {
  "Studio lights":"How long until Studio lights dim?",
  "Studio camera":"How long is the Studio camera dimming delay?",
  "Dock gateway":"What is the Dock gateway reconnect delay?",
  "Wind alert":"What is the wind alert threshold?",
  "Vault scanner":"What is the Vault scanner open alert delay?"
};
let data, search, question = samples["Studio lights"];
const esc = s => String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
function source(id, score, open=false) {
  const b = data.books.find(b => b.id === id);
  return `<details ${open?"open":""}><summary><span>${score??""}</span>${id} · ${esc(b.title)}</summary>
    <pre>${esc(b.body.trim())}</pre></details>`;
}
function output(r, replay=false) {
  const verdict = replay ? (r.correct ? "Correct":"Miss") : (r.claim ? "Answered":"Skipped");
  return `<div class="answer"><span class="tag ${(replay?!r.correct:!r.claim)?"warn":""}">${verdict}</span>
    <div>${esc(r.answer)}</div></div>
    ${r.hits.map(([id,s],i)=>source(id,s.toFixed(3),!replay && !i)).join("")}`;
}
function ask() {
  main.innerHTML = `<div class="hero"><div><small>Interactive demo</small>
    <h1>Ask about a device</h1>
    <p>Choose an example or type a question. Relay searches 24 sample guides and shows you where the answer came from.</p></div>
    <svg class="art" viewBox="0 0 220 140" aria-hidden="true" fill="none" stroke="#154841" stroke-width="3" stroke-linecap="round">
    <circle cx="108" cy="70" r="64" fill="#d6f3e7" stroke="none"/>
    <path d="M22 102h40V77h95V49h35M38 36h29v14h88v66h30" stroke="#66ae99" stroke-dasharray="4 7"/>
    <g fill="white"><circle cx="22" cy="102" r="6"/><circle cx="38" cy="36" r="6"/><circle cx="192" cy="49" r="6"/></g>
    <path d="M91 94c0-17-18-17-18-40a33 33 0 1166 0c0 23-18 23-18 40z" fill="#ffdc78"/>
    <path d="M100 93l-4-34 10 7 10-7-4 34M91 94h30v10q-15 22-30 0z" fill="white"/>
    <path d="M91 101h30M60 53h-9M153 53h9M73 24l-7-7M139 24l7-7"/>
    <circle cx="165" cy="102" r="23" fill="white"/><path d="M165 88v14l10 6"/></svg></div>
    <section class="query"><form><input aria-label="Your question" placeholder="Ask about a device and its location" maxlength="300" required pattern=".*\\S.*"><button class="run">Ask Relay →</button></form>
    <div class="chips"><b>Try one</b>${Object.keys(samples).map(k=>`<button>${k}</button>`).join("")}</div></section>
    <div id="reply" aria-live="polite"></div>
    <details class="compare"><summary>Compare two search methods</summary>
    <p>Both methods search the same guides. The device check also looks for words that conflict with the guide. Higher scores mean a closer match within that method.</p>
    <div class="grid">${["guarded","identity"].map((mode,i)=>`<article>
    <select aria-label="Search method ${i+1}">${Object.keys(names).slice(0,4).map(m=>`<option value="${m}" ${mode===m?"selected":""}>${names[m]}</option>`).join("")}</select>
    <div class="result"></div></article>`).join("")}</div></details>
    <p class="next">Curious how often Relay gets it right? <a href="#benchmark">See test results →</a></p>`;
  const input = $("input");
  input.value = question;
  function compare() {
    document.querySelectorAll(".compare article").forEach(a=>{
      a.querySelector(".result").innerHTML = output(search(question,a.querySelector("select").value));
    });
  }
  function show() {
    question = input.value.trim();
    const r = search(question,"identity");
    const book = data.books.find(b=>b.id===r.hits[0]?.[0]);
    const messages = {
      "Specify one matching site.":"Include one location, like Studio or Dock.",
      "Could not identify a unique setting.":"Ask for one setting, like the time before lights dim.",
      "Device does not match this runbook.":"The closest guide describes a different device.",
      "Requested setting conflicts with the evidence.":"The closest guide lists different settings.",
      "Name a setting independently of the device.":"Which setting do you want to look up?"
    };
    const hint = question===samples["Studio camera"] ? "The Studio guide covers lights. It says nothing about a camera, so Relay skips the answer." :
      question===samples["Vault scanner"] ? "Relay made a mistake here. The guide covers a door sensor, and Relay missed the word “scanner”." : "";
    const answer = r.claim ? esc(r.claim[2]) : "No clear answer";
    const text = r.claim ? (question===samples["Studio lights"] ? "The Studio lights dim after "+esc(r.claim[2])+"." :
      esc(book.title)+" · "+esc(r.claim[1])) : (messages[r.answer] || "Try a location and device from the guides.");
    $("#reply").innerHTML = `<div class="panel"><div class="summary">
      <small>${r.claim?"Answer":"Needs more detail"}</small><h2>${answer}</h2>
      <div>${text}</div>${hint?`<p class="notice">${hint}</p>`:""}
      ${!r.claim?'<a href="#sources">Find a device →</a>':""}</div>
      <div class="proof"><small>${r.claim?"Source":"Closest guide"}</small>
      ${book?`<h3>${esc(book.title)} <span>${book.id}</span></h3>
      ${Object.entries(book.fields).map(([f,v])=>`<div class="setting ${r.claim?.[1]===f?"match":""}"><span>${esc(f)}</span><b>${esc(v)}</b></div>`).join("")}
      <details><summary>Read the full guide</summary><pre>${esc(book.body.trim())}</pre></details>`:"<p>No matching guide found.</p>"}</div></div>`;
    document.querySelectorAll(".chips button").forEach(b=>b.setAttribute("aria-pressed",samples[b.textContent]===question));
    compare();
  }
  $("form").onsubmit=e=>{e.preventDefault();show()};
  document.querySelectorAll("select").forEach(s=>s.onchange=compare);
  document.querySelectorAll(".chips button").forEach(b=>b.onclick=()=>{input.value=samples[b.textContent];show()});
  show();
}

function benchmark() {
  const rows = data.runs.identity;
  function rate(list,key) {
    const group = list.filter(r=>r[key]!==null);
    return group.filter(r=>r[key]).length+"/"+group.length;
  }
  main.innerHTML = `<small>72 saved examples · 9 methods</small><h1>How often was Relay right?</h1>
  <p>The device check got 33 of 36 answers right. It skipped all 8 questions that had no clear answer.</p>
  <p>These are saved results from 44 test questions. You can also explore 28 practice questions below.</p>
  <section class="scroll"><table><thead><tr><th>Method</th><th>Right guide first</th><th>In top 3</th><th>Source supports answer</th><th>Correct answers</th><th>Correct skips</th></tr></thead>
  <tbody>${Object.entries(data.runs).map(([m,list])=>{
    const test = list.filter(r=>r.split==="test");
    const values = [names[m],rate(test,"hit1"),rate(test,"hit3"),rate(test,"faithful"),
      rate(test.filter(r=>r.doc),"correct"),rate(test.filter(r=>!r.doc),"correct")];
    return "<tr>"+values.map(x=>"<td>"+x+"</td>").join("")+"</tr>";
  }).join("")}</tbody></table>
  <p>A source can support an answer about the wrong device. A correct answer needs the right device, setting and value. A correct skip means the system spotted a question it could not answer.</p>
  <a href="https://github.com/2024kucp1145-droid/relay-rag-lab/blob/main/results/pairs.md">In a separate test, Relay caught 4 of 6 wrong devices ↗</a></section>
  <h2>See how each method answered</h2><select id="case" aria-label="Recorded question">${rows.map((r,i)=>
    `<option value="${i}">${r.split==="dev"?"Practice":"Test"} · ${esc(r.question)}</option>`).join("")}</select>
  <p id="gold"></p><div class="grid" id="runs"></div>`;
  const labels = [...document.querySelectorAll("th")].map(h=>h.textContent);
  document.querySelectorAll("td").forEach(cell=>cell.dataset.label=labels[cell.cellIndex]);
  const select = $("#case");
  select.value = rows.findIndex(r=>r.question===samples["Studio camera"]);
  select.onchange = ()=>{
    const i = select.value, row = rows[i];
    $("#gold").textContent = "Expected · "+(row.doc ? [row.doc,row.field,row.value].join(" / ") : "Skip this question");
    $("#runs").innerHTML = Object.entries(data.runs).map(([m,list])=>
      `<article><h2>${names[m]}</h2>${output(list[i],true)}</article>`).join("");
  };
  select.onchange();
}
function sources() {
  main.innerHTML = `<small>24 sample devices</small><h1>Device guides</h1>
  <p>Choose a setting to ask Relay about it. All devices and readings in this demo are fictional.</p>
  <input id="filter" aria-label="Filter guides" placeholder="Search by location, device or setting"><p id="count"></p><div class="grid">${data.books.map(b=>`<article>${source(b.id,"",true)}<div class="chips">${Object.keys(b.fields).map(f=>
    `<button data-id="${b.id}">${esc(f)}</button>`).join("")}</div></article>`).join("")}</div>`;
  $("#filter").oninput = e=>{
    let count=0;
    document.querySelectorAll("article").forEach(a=>{
      a.hidden=!a.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase());
      if(!a.hidden) count++;
    });
    $("#count").textContent=count ? count+" matching guides" : "No matches. Try Studio or Dock.";
  };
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
