// Same retrieval, answer and tagging rules as src/hub/search.py and tagger.py.
// tests/test_web_js.py checks that both give the same answers.
(function (root) {
  function make(cfg) {
    const STOP = new Set(cfg.stop), SYN = cfg.syn, IRR = cfg.irregular, KW = cfg.kind_weight;
    const K1 = cfg.k1, B = cfg.b, MINCOV = cfg.min_coverage;
    function stem(t) {
      if (Object.prototype.hasOwnProperty.call(IRR, t)) return IRR[t];
      if (t.length > 4 && t.endsWith("ies")) return t.slice(0, -3) + "y";
      if (t.length > 4 && t.endsWith("s") && !t.endsWith("ss")) return t.slice(0, -1);
      return t;
    }
    function tokens(text) {
      text = text.toLowerCase().split("fund-raising").join("fundraising").split("\u2019").join("'");
      const raw = text.match(/[a-z0-9]+(?:\.[0-9]+)?/g) || [];
      return raw.filter(t => !STOP.has(t)).map(stem);
    }
    function stripChars(s, chars) {
      let a = 0, b = s.length;
      while (a < b && chars.includes(s[a])) a++;
      while (b > a && chars.includes(s[b - 1])) b--;
      return s.slice(a, b);
    }
    function queryTokens(q) {
      const out = [], specific = [];
      const words = q.match(/[A-Za-z0-9][A-Za-z0-9.\-']*/g) || [];
      for (const w of words) {
        const wl = stripChars(w.toLowerCase(), ".'").split("'s").join("");
        if (STOP.has(wl) || !wl) continue;
        const exp = SYN[wl];
        const toks = exp ? exp.map(stem) : tokens(wl);
        out.push(...toks);
        const isUpper = w[0] !== w[0].toLowerCase() && w[0] === w[0].toUpperCase();
        if ((isUpper && !STOP.has(w.toLowerCase()) && !q.startsWith(w)) || /^\d/.test(w)) specific.push(...tokens(wl));
      }
      return [out, specific];
    }
    function Index(chunks) {
      this.chunks = chunks;
      this.docs = chunks.map(c => tokens(c.text + " " + c.title + " " + c.publisher));
      this.N = this.docs.length;
      this.avgdl = this.docs.reduce((s, d) => s + d.length, 0) / Math.max(this.N, 1);
      this.df = new Map();
      this.tf = this.docs.map(d => { const m = new Map(); d.forEach(t => m.set(t, (m.get(t) || 0) + 1)); return m; });
      this.tf.forEach(m => m.forEach((_, t) => this.df.set(t, (this.df.get(t) || 0) + 1)));
    }
    Index.prototype.idf = function (t) { const n = this.df.get(t) || 0; return Math.log(1 + (this.N - n + 0.5) / (n + 0.5)); };
    Index.prototype.score = function (qt) {
      const uniq = [...new Set(qt)];
      return this.docs.map((d, i) => {
        let s = 0; const dl = d.length, tf = this.tf[i];
        for (const t of uniq) { const f = tf.get(t) || 0; if (f) s += this.idf(t) * f * (K1 + 1) / (f + K1 * (1 - B + B * dl / this.avgdl)); }
        return s * (KW[this.chunks[i].kind] ?? 1);
      });
    };
    Index.prototype.search = function (q, k = 5) {
      const [qt] = queryTokens(q), sc = this.score(qt);
      const order = [...Array(this.N).keys()].sort((a, b) => (sc[b] - sc[a]) || (this.chunks[a].id < this.chunks[b].id ? -1 : 1));
      return order.slice(0, k).filter(i => sc[i] > 0).map(i => ({ ...this.chunks[i], score: sc[i] }));
    };
    Index.prototype.answer = function (q, k = 5) {
      const [qt, specific] = queryTokens(q);
      const content = [...new Set(qt)];
      const missing = [...new Set(specific.filter(t => !this.df.has(t)))].sort();
      const oov = content.filter(t => !this.df.has(t));
      const hits = this.search(q, k);
      let reason = null;
      if (!content.length) reason = "The question has no searchable words.";
      else if (missing.length) reason = "The library has nothing on: " + missing.join(", ") + ".";
      else if (oov.length * 2 > content.length) reason = "Most of the question's terms are not in the library: " + oov.join(", ") + ".";
      else if (!hits.length) reason = "No passage matches the question.";
      else {
        const topToks = new Set(this.docs[this.chunks.findIndex(c => c.id === hits[0].id)]);
        const cov = content.filter(t => topToks.has(t)).length / content.length;
        if (cov < MINCOV) reason = `The best passage covers only ${Math.round(cov * 100)}% of the question's terms.`;
      }
      if (reason) return { question: q, answered: false, answer: "I don't know. " + reason, citations: [], related: [], hits };
      const top = hits[0];
      const related = hits.slice(1).filter(h => h.doc !== top.doc && h.score >= 0.6 * top.score).slice(0, 2);
      return { question: q, answered: true, answer: top.text, citations: [top], related, hits };
    };
    // ---- tagger (mirror of tagger.py)
    function count(text, kw) {
      const esc = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const m = text.match(new RegExp("(?<![a-z0-9])" + esc + "s?(?![a-z0-9])", "g"));
      return m ? m.length : 0;
    }
    const DEFAULTS = { asset_class: "Multi-asset", region: "Global", content_type: "Insight article", sector: "Cross-sector" };
    function suggest(tax, title, body) {
      const t = title.toLowerCase(), b = (body || "").toLowerCase(), out = {}, scores = {};
      for (const [f, spec] of Object.entries(tax.fields)) {
        const vals = Object.keys(spec.values), sc = {};
        vals.forEach(v => { sc[v] = (spec.values[v].keywords || []).reduce((s, k) => s + 3 * count(t, k.toLowerCase()) + count(b, k.toLowerCase()), 0); });
        scores[f] = sc;
        const best = Math.max(0, ...Object.values(sc));
        if (spec.multi) {
          let chosen = vals.map(v => [v, sc[v]]).sort((x, y) => y[1] - x[1]).filter(([, s]) => s > 0 && s >= 0.5 * best).map(([v]) => v).slice(0, 3);
          if (!chosen.length && DEFAULTS[f]) chosen = [DEFAULTS[f]];
          out[f] = chosen;
        } else {
          out[f] = best > 0 ? vals.reduce((a, v) => (sc[v] > sc[a] ? v : a), vals[0]) : (DEFAULTS[f] || "");
        }
      }
      return { tags: out, scores };
    }
    return { stem, tokens, queryTokens, Index, suggest };
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { make }; else root.HubSearch = { make };
})(this);
