# A correct citation can still answer the wrong question

**Decision.** For this two-setting schema, use guarded extraction for the demo. Keep the neural runs visible as experiments. None of the variants should control live equipment.

### 1 · The top three concealed a ranking error

Plain BM25 retrieved the expected document somewhere in the top three for every answerable test case. For “How long until Studio lights dim?” R04 and R21 tied at 2.36401. File order put the occupancy counter ahead of the light controller. Only rank one reaches generation, so Hit@3 alone hides that error. Weighting the site and title and normalizing aliases together raised Hit@1 from 35 to 36. The experiment cannot assign that gain to either change individually.

### 2 · The generator copied the wrong span

For the Annex gateway reconnect delay, [R06](corpus/R06.md) contains **40 seconds**. FLAN appended “A reboot discards the retry counter.” The correct value is present, yet a downstream consumer expecting one duration would receive extra text. For the Dock buffer, the model returned **12000** without **events**. The strict scorer rejects both. These are formatting or completeness failures, distinct from invented facts.

Removing the competing field and note increased exact test answers from 11 to 17. Dev answers fell from 20 to 18. Direct dev questions mostly target the first line, while direct test questions target the second. Position and wording are confounded. A useful follow-up would reverse the two lines while holding each question fixed.

### 3 · Refusing has a cost

The boosted template answered all eight unknowns. The guard rejected five but reduced correct answerable responses from 35 to 33. For “How frequently should Archive humidity be calibrated?” the normalized query matches one word each in “humidity ceiling” and “calibration interval”. The tie blocks an answer even though [R11](corpus/R11.md) gives 30 days.

The guard still accepts a Studio camera question because the site and “dimming delay” match [R21](corpus/R21.md). The returned light-controller fact passes source support. This explains how perfect template faithfulness coexists with three false answers on eight unknowns.

**Next test.** Require consistent device identity when a question names a device. Score matched wrong-device pairs alongside short legitimate queries that omit the device. A blanket requirement could reject useful questions like “How often does Library sample CO2?”
