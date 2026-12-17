/* Private Capital Knowledge Hub: front end. Data: data/hub.json (built by `python -m hub build`). */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const split = v => (v || "").split(";").map(s => s.trim()).filter(Boolean);
  const pct = v => Math.round(v * 100) + "%";
  const FACETS = [["status", "Status"], ["asset_class", "Asset class"], ["lifecycle", "Lifecycle"], ["region", "Region"], ["content_type", "Content type"], ["themes", "Themes"], ["publisher", "Publisher"]];
  const MULTI = new Set(["lifecycle", "sector", "themes"]);
  let H, S, IDX, filters = {};

  function show(tab) {
    document.querySelectorAll("#tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.tab === tab));
    document.querySelectorAll(".panel").forEach(p => p.classList.toggle("active", p.dataset.panel === tab));
    window.scrollTo(0, 0);
  }

  // ---------- Ask
  const EXAMPLES = ["What was DPI in the 12 months to June 2025?", "How much did global buyout investment rise in 2025?", "What were private credit spreads at end-2025?",
    "How large was the secondary market in H1 2026?", "How much did India PE-VC investment fall in 2025?", "What was Blackstone's fundraising in 2025?"];
  function cite(c) {
    return `<div class="cite"><b>${esc(c.doc)}</b> · ${esc(c.publisher)} · <a href="#" data-brief="${esc(c.doc)}">${esc(c.title)}</a><br>Where in the report: ${esc(c.where)} · <a href="${esc(c.url)}" target="_blank" rel="noopener">open source</a></div>`;
  }
  function ask(q) {
    if (!q.trim()) return;
    $("#q").value = q;
    const a = IDX.answer(q);
    const hits = a.hits.slice(0, 5).map(h => `${esc(h.id)} (${h.score.toFixed(2)})`).join(" · ");
    $("#answer").innerHTML = a.answered
      ? `<div class="answer"><p class="text">${esc(a.answer)}</p>${a.citations.map(cite).join("")}
         ${a.related.length ? `<div class="related"><b>Also in the library</b><ul>${a.related.map(r => `<li>${esc(r.text)} <span class="stem">${esc(r.doc)} · ${esc(r.publisher)} · ${esc(r.where)}</span></li>`).join("")}</ul></div>` : ""}
         <div class="hits">Top passages and BM25 scores: ${hits}</div></div>`
      : `<div class="answer none"><p class="text">${esc(a.answer)}</p><div class="hits">${a.hits.length ? "Closest passages (not good enough to answer): " + hits : "No passage matched."}</div></div>`;
  }

  // ---------- Library
  function recTags(r) {
    return `<div class="tags"><span class="tag ac">${esc(r.asset_class)}</span><span class="tag rg">${esc(r.region)}</span>${split(r.lifecycle).map(t => `<span class="tag">${esc(t)}</span>`).join("")}<span class="tag">${esc(r.content_type)}</span>${split(r.themes).map(t => `<span class="tag">#${esc(t)}</span>`).join("")}</div>`;
  }
  function matches(r, skip) {
    return Object.entries(filters).every(([f, set]) => {
      if (f === skip || !set.size) return true;
      const vals = MULTI.has(f) ? split(r[f]) : [r[f]];
      return vals.some(v => set.has(v));
    });
  }
  function drawFacets() {
    $("#facets").innerHTML = FACETS.map(([f, label]) => {
      const counts = {};
      H.index.filter(r => matches(r, f)).forEach(r => (MULTI.has(f) ? split(r[f]) : [r[f]]).forEach(v => { if (v) counts[v] = (counts[v] || 0) + 1; }));
      const vals = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
      return `<h3>${label}</h3>` + vals.map(v => `<label><span><input type="checkbox" data-f="${f}" value="${esc(v)}" ${filters[f]?.has(v) ? "checked" : ""}> ${esc(v === "brief" ? "Briefed" : v === "queue" ? "In capture queue" : v)}</span><span>${counts[v]}</span></label>`).join("");
    }).join("");
  }
  function drawLibrary() {
    const q = $("#libSearch").value.toLowerCase();
    const rows = H.index.filter(r => matches(r) && (!q || (r.title + " " + r.takeaway + " " + r.publisher).toLowerCase().includes(q)));
    $("#libCount").textContent = `${rows.length} of ${H.index.length} reports`;
    $("#libList").innerHTML = rows.sort((a, b) => (a.status === b.status ? b.published.localeCompare(a.published) : a.status === "brief" ? -1 : 1)).map(r => `
      <div class="item"><h4>${r.status === "brief" ? `<a data-brief="${esc(r.id)}">${esc(r.title)}</a>` : esc(r.title)}<span class="badge ${r.status}">${r.status === "brief" ? "Brief" : "Queue"}</span></h4>
      <div class="meta">${esc(r.id)} · ${esc(r.publisher)} · ${esc(r.published)} · <a href="${esc(r.url)}" target="_blank" rel="noopener">source</a></div>
      ${r.takeaway ? `<p class="take">${esc(r.takeaway)}</p>` : `<p class="take note">${esc(r.note || "Not yet read.")}</p>`}
      ${recTags(r)}<div class="stem">${esc(r.file_stem)}</div></div>`).join("") || "<p>No reports match these filters.</p>";
    drawFacets();
  }

  function openBrief(id) {
    const b = H.briefs[id], r = H.index.find(x => x.id === id);
    if (!b) return;
    $("#briefView").innerHTML = `<button class="back" id="back">← Back to the library</button><article class="brief">
      <p class="stem">${esc(b.file)}</p><h1>${esc(r.title)}</h1>
      <p class="meta">${esc(r.publisher)} · published ${esc(r.published)} · ${esc(b.authors)}<br><a href="${esc(r.url)}" target="_blank" rel="noopener">Source</a> · checked ${esc(r.checked_on)} · library id <code>${esc(id)}</code></p>
      <h2>Key takeaway</h2><p class="take">${esc(b.takeaway)}</p>
      <h2>Data points</h2><ol>${b.points.map(p => `<li>${esc(p.text)} <span class="where">Where: ${esc(p.where)}</span></li>`).join("")}</ol>
      <h2>So what for a consultant</h2><ul>${b.so_what.map(s => `<li>${esc(s)}</li>`).join("")}</ul>
      <h2>Tags</h2>${recTags(r)}
      <p class="note">Figures are quoted from the source page. The report itself is not stored here.</p></article>`;
    $("#back").onclick = () => show("library");
    show("brief");
  }

  // ---------- Coverage
  function grid(cov, host) {
    host.innerHTML = `<table><thead><tr><th></th>${cov.cols.map(c => `<th class="c">${esc(c)}</th>`).join("")}</tr></thead><tbody>${
      cov.rows.map(a => `<tr><th>${esc(a)}</th>${cov.cols.map(c => { const g = cov.grid[a][c];
        const cls = g.brief ? "has" : g.queue ? "q" : "gap";
        return `<td><div class="cell ${cls}" title="${esc(a)} × ${esc(c)}">${g.brief ? `<b>${g.brief}</b> brief${g.brief > 1 ? "s" : ""}` : g.queue ? "queued only" : "gap"}${g.brief && g.queue ? `<br><span class="stem">+${g.queue} queued</span>` : ""}</div></td>`; }).join("")}</tr>`).join("")}</tbody></table>`;
  }
  function coverage() {
    grid(H.coverage, $("#covGrid"));
    grid(H.coverage_region, $("#covRegion"));
    const gapCells = new Set(H.coverage.gaps.map(g => g.row + "|" + g.col));
    const q = H.index.filter(r => r.status === "queue").map(r => ({ r, fills: split(r.lifecycle).filter(l => gapCells.has(r.asset_class + "|" + l)).length }))
      .sort((a, b) => b.fills - a.fills || b.r.published.localeCompare(a.r.published)).slice(0, 8);
    $("#queue").innerHTML = `<table><thead><tr><th>Report</th><th class="c">Gaps it fills</th></tr></thead><tbody>${q.map(({ r, fills }) =>
      `<tr><td>${esc(r.title)}<br><span class="stem">${esc(r.publisher)} · ${esc(r.asset_class)} · ${esc(r.region)}</span></td><td class="c"><b>${fills}</b></td></tr>`).join("")}</tbody></table>
      <p class="note">Ranked by how many empty asset-class × lifecycle cells a report would fill, then by date.</p>`;
  }

  // ---------- Tagger
  function tag() {
    const t = $("#tagTitle").value, b = $("#tagBody").value;
    const s = S.suggest(H.taxonomy, t, b).tags;
    const ac = H.taxonomy.asset_codes[s.asset_class], rc = H.taxonomy.region_codes[s.region];
    const d = $("#tagDate").value || "2026-01-01";
    const slug = t.toLowerCase().replace(/-/g, " ").replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter(Boolean).slice(0, 6).join("-");
    const stem = `${d.slice(0, 4)}-${d.slice(5, 7)}_${($("#tagPub").value || "XXX").toUpperCase()}_${ac}_${rc}_${slug}`;
    $("#tagOut").innerHTML = `<table><tbody>${Object.entries(s).map(([f, v]) => `<tr><th>${esc(f.replace("_", " "))}</th><td>${(Array.isArray(v) ? v : [v]).map(x => `<span class="tag">${esc(x)}</span>`).join(" ") || "–"}</td></tr>`).join("")}
      <tr><th>file name</th><td><code>${esc(stem)}.pdf</code></td></tr></tbody></table>`;
  }

  // ---------- Evaluation
  function evalTable(ev, host) {
    host.innerHTML = `<table><thead><tr><th>Q</th><th>Question</th><th>Expected</th><th>Cited</th><th class="c">Answer</th><th class="c">Citation</th></tr></thead><tbody>${
      ev.results.map(r => `<tr><td>${r.qid}</td><td>${esc(r.question)}<br><span class="stem">${esc(r.answer)}</span></td><td>${r.answerable === "yes" ? esc(r.expected_doc) + "<br><span class='stem'>" + esc(r.expected_text) + "</span>" : "I don't know"}</td>
        <td>${r.answered ? esc(r.cited_doc) : "I don't know"}</td><td class="c"><span class="pill ${r.answer_correct ? "ok" : "no"}">${r.answer_correct ? "✓" : "✗"}</span></td><td class="c"><span class="pill ${r.citation_correct ? "ok" : "no"}">${r.citation_correct ? "✓" : "✗"}</span></td></tr>`).join("")}</tbody></table>`;
  }
  function evaluation() {
    const h = H.eval.holdout_questions.summary, t = H.eval.questions.summary;
    $("#evalKpis").innerHTML = [[pct(h.overall), "Held-out overall", `${h.questions} questions never used for tuning`], [pct(h.citation_accuracy), "Held-out citation accuracy", `${h.answerable} answerable questions`],
      [pct(h.abstained_correctly), "Correct 'I don't know'", `${h.unanswerable} held-out questions the library can't answer`], [pct(t.overall), "Tuning set overall", `${t.questions} questions used while building`]]
      .map(([v, l, d]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div><div class="d">${d}</div></div>`).join("");
    evalTable(H.eval.holdout_questions, $("#evalHold"));
    evalTable(H.eval.questions, $("#evalTune"));
  }

  // ---------- Taxonomy
  function taxonomy() {
    const T = H.taxonomy;
    const blocks = Object.entries(T.fields).map(([f, spec]) => `<div class="card"><h2>${esc(f.replace("_", " "))} <span class="stem">${spec.multi ? "one or more values" : "exactly one value"}</span></h2>
      <table><thead><tr><th>Value</th><th>Definition</th><th>Examples</th></tr></thead><tbody>${Object.entries(spec.values).map(([v, d]) =>
        `<tr><td><b>${esc(v)}</b></td><td>${esc(d.definition)}</td><td>${(d.examples || []).map(esc).join("<br>")}</td></tr>`).join("")}</tbody></table></div>`).join("");
    $("#taxView").innerHTML = `<div class="card"><h2>How to tag a new document</h2><ol>
      <li>Pick one <b>asset class</b>. If the report covers three or more evenly, use Multi-asset.</li>
      <li>Pick every <b>lifecycle</b> stage that has at least one figure or a section in the report.</li>
      <li>Pick one <b>region</b>: the narrowest one that covers the whole report.</li>
      <li>Add <b>sectors</b> only when the report singles them out; otherwise Cross-sector.</li>
      <li>Add <b>themes</b> sparingly: only when a theme is a section, not a passing mention.</li>
      <li>Name the file <code>${esc(T.naming.pattern)}</code>, for example <code>2026-02_BAIN_BO_GLB_global-private-equity-report-2026.pdf</code>.</li>
      <li>Add a row to the index with status <code>queue</code>. Write a brief before switching it to <code>brief</code>.</li></ol>
      <p class="note">${T.naming.rules.map(esc).join(" · ")}</p></div>` + blocks;
  }

  async function init() {
    H = window.__HUB__ || await (await fetch("data/hub.json")).json();
    S = HubSearch.make(H.search_config);
    IDX = new S.Index(H.chunks);
    const nb = H.index.filter(r => r.status === "brief").length;
    $("#sub").textContent = `${H.index.length} reports indexed · ${nb} one-page briefs · ${H.chunks.length} searchable passages · updated ${H.generated}`;
    $("#stats").innerHTML = `<div><b>${H.index.length}</b><span>reports</span></div><div><b>${nb}</b><span>briefs</span></div><div><b>${H.coverage.gaps.length}</b><span>coverage gaps</span></div>`;
    $("#examples").innerHTML = EXAMPLES.map(e => `<button class="chip" type="button">${esc(e)}</button>`).join("");
    $("#examples").addEventListener("click", e => e.target.classList.contains("chip") && ask(e.target.textContent));
    $("#askForm").addEventListener("submit", e => { e.preventDefault(); ask($("#q").value); });
    document.addEventListener("click", e => { const b = e.target.closest("[data-brief]"); if (b) { e.preventDefault(); openBrief(b.dataset.brief); } });
    $("#facets").addEventListener("change", e => { const f = e.target.dataset.f; if (!f) return; filters[f] = filters[f] || new Set(); e.target.checked ? filters[f].add(e.target.value) : filters[f].delete(e.target.value); drawLibrary(); });
    $("#libSearch").addEventListener("input", drawLibrary);
    ["#tagTitle", "#tagBody", "#tagPub", "#tagDate"].forEach(s => $(s).addEventListener("input", tag));
    $("#tabs").addEventListener("click", e => e.target.dataset.tab && show(e.target.dataset.tab));
    const a = H.tagger_agreement;
    $("#agree").textContent = `asset class ${pct(a.asset_class)}, region ${pct(a.region)}, content type ${pct(a.content_type)} (${a.n} reports, title and takeaway only)`;
    drawLibrary(); coverage(); tag(); evaluation(); taxonomy();
    ask(EXAMPLES[0]);
    const h = location.hash.slice(1); if (h) show(h);
  }
  init().catch(err => { document.querySelector("main").innerHTML = `<div class="card">Could not load the library: ${esc(err.message)}. Run <code>python -m hub build</code> first.</div>`; });
})();
