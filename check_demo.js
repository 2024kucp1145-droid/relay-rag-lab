const data = require("./docs/data.json");
const search = require("./docs/search.js")(data);
const assert = require("node:assert/strict");
let total = 0;
for (const mode of ["bm25", "boosted", "guarded", "identity"]) {
  for (const {question, answer, hits, claim} of data.runs[mode]) {
    assert.deepEqual(search(question, mode), {answer, hits, claim}, question);
    total++;
  }
}
console.log(total, "browser predictions match Python");
