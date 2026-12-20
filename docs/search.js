// Browser equivalent of relay.py's lexical modes. See check_demo.js for parity tests.
function makeSearch({books, aliases, devices, settings}) {
  const words = s => s.toLowerCase().match(/[a-z0-9]+/g) || [];
  const corpus = books.map(b => words(b.body));
  const avg = corpus.reduce((sum, d) => sum + d.length, 0) / books.length;
  const sites = [...new Set(books.map(b => b.site.toLowerCase()))];
  return function search(question, mode) {
    const enhanced = mode !== "bm25";
    const tokens = words(question);
    const q = [...new Set(tokens.map(w => enhanced && Object.hasOwn(aliases,w) ? aliases[w] : w))].sort();
    const hits = books.map((book,i) => {
      const doc = corpus[i];
      const norm = 1.5 * (.25 + .75 * doc.length / avg);
      let score = 0;
      for (const t of q) {
        const tf = doc.filter(w => w === t).length;
        if (!tf) continue;
        const df = corpus.filter(d => d.includes(t)).length;
        const boost = enhanced && words(book.title).includes(t) ?
          (words(book.site).includes(t) ? 4 : 1.5) : 1;
        score += boost * Math.log((books.length+1)/(df+.5)) * 2.5 * tf / (tf + norm);
      }
      return [book.id, Number(score.toFixed(5))];
    }).filter(h => h[1]).sort((a,b) => b[1]-a[1]).slice(0,3);
    const refuse = answer => ({answer, hits, claim:null});
    if (!hits.length) return refuse("Insufficient evidence.");
    const b = books.find(b => b.id === hits[0][0]);
    const fields = Object.keys(b.fields).map(f => {
      const ws = words(f);
      return [f, ws.filter(w => q.includes(w)).length / ws.length];
    }).sort((a,b) => b[1]-a[1]);
    const [[field,best], [,second] = [null,0]] = fields;
    if (mode === "identity" || mode === "guarded") {
      const found = sites.filter(s => (" "+tokens.join(" ")+" ").includes(" "+s+" "));
      if (found.length !== 1 || found[0] !== b.site.toLowerCase())
        return refuse("Specify one matching site.");
      if (best < .5 || best === second) return refuse("Could not identify a unique setting.");
      if (mode === "identity") {
        const terms = q.filter(w => !words(b.site).includes(w) && !words(b.device).includes(w));
        const extra = terms.filter(w => !words(field).includes(w));
        if (extra.some(w => devices.includes(w))) return refuse("Device does not match this runbook.");
        if (extra.some(w => settings.includes(w))) return refuse("Requested setting conflicts with the evidence.");
        if (!terms.some(w => words(field).includes(w))) return refuse("Name a setting independently of the device.");
      }
    }
    const value = b.fields[field];
    return {hits, claim:[b.id,field,value], answer:"The "+field+" for the "+b.title+" is "+value+". ["+b.id+"]"};
  };
}
if (typeof module !== "undefined") module.exports = makeSearch;

