# Relay · RAG Answer Quality Lab

**[Open live demo](https://2024kucp1145-droid.github.io/relay-rag-lab/)** · [Replay model outputs](https://2024kucp1145-droid.github.io/relay-rag-lab/#benchmark) · [Browse 24 runbooks](https://2024kucp1145-droid.github.io/relay-rag-lab/#sources)

Start with *Studio lights*, then choose *Studio camera* and expand **Compare two search methods**. Four lexical modes run in your browser. The benchmark replays all nine recorded pipelines across 72 questions, including MiniLM and FLAN-T5. No account or API key required.

**Can a correctly cited answer still mislead an operator?** Ask about the Studio camera's dimming delay. The original guarded system confidently cites the [light controller](corpus/R21.md). Its four-minute value is real within this fictional site, but the camera is absent. The new identity check refuses that question. [Six paired tests](results/pairs.md) show where it still fails.

[Failure analysis](FAILURES.md) · [Question labels](questions.csv) · [Runbooks](corpus) · [All prediction traces](results)

## Run locally

Use Python 3.11. The explorer, deterministic benchmark and tests use only the standard library.

```sh
git clone https://github.com/2024kucp1145-droid/relay-rag-lab.git
cd relay-rag-lab
python -m unittest -v
python evaluate.py
python challenge.py
python relay.py "How long until Studio lights dim?"
python app.py
```

Open [localhost:8765](http://127.0.0.1:8765) to compare the original guarded and new identity-aware answers side by side. Expand each candidate to read the actual document. Stop with Ctrl+C.

> The dimming delay for the Studio light controller is 4 minutes. [R21]

### Reproduce neural RAG on CPU

Create a virtual environment with `python -m venv .venv`. Activate with `.venv\Scripts\Activate.ps1` on PowerShell or `source .venv/bin/activate` on macOS/Linux.

```sh
python -m pip install -r requirements.txt
python fetch_model.py
python relay.py "What is the Dock gateway reconnect delay?" --mode guarded --flan
python evaluate.py --flan
```

The first setup downloads [Xenova's quantized FLAN-T5-small](https://huggingface.co/Xenova/flan-t5-small). The script checks three SHA-256 digests. After setup all inference runs locally. No key required. The published run used Windows, Python 3.11.9 and ONNX Runtime CPU. Quantized outputs may vary across CPUs.

### Dense and hybrid retrieval

In the same environment with requirements installed, run:

```sh
python fetch_model.py --mini
python relay.py "How long until Studio lights dim?" --mode hybrid
python evaluate.py --vectors
```

[MiniLM](https://huggingface.co/Xenova/all-MiniLM-L6-v2) runs locally. Each runbook is encoded once per process. Masked mean pooling and L2 normalization let an exact dot-product scan rank by cosine similarity. At 24 documents a vector database would add unnecessary infrastructure. Inputs truncate at 256 tokens, so this design would need passage segmentation for long manuals.

Hybrid combines the top ten raw BM25 and dense ranks. Each list contributes `1 / (60 + rank)` starting at rank one, with zero for a missing document. This avoids treating cosine and BM25 scores as comparable. Ties use document ID. Neither retrieval branch uses aliases. Hybrid still normalizes words during field selection and validation. The `hybrid_raw` ablation removes that step too.

## Experiment

Each of 24 short Markdown documents describes a fictional site/device pair, two settings and one operational note. Keeping a document intact preserves the site alongside both values. Similar devices recur at different sites. These settings are synthetic and unsuitable for equipment configuration.

1. **Retrieve** with BM25 (k1 1.5, b 0.75). Keep three positive scores, break ties by file ID and pass only the top document onward. Boosted mode normalizes aliases and weights site matches 4× and other title terms 1.5×.
2. **Select** the field with the largest fraction of its words in the question. Baselines break ties by source order. Guarded mode requires one matching site, a unique winner and at least half its words. This threshold is a heuristic.
3. **Validate identity** in the default CLI mode and vector modes. Explicit site and device metadata are separated from the indexed body. Reject conflicting known device or setting terms and require evidence beyond the device name. A finite vocabulary cannot identify every unfamiliar noun. The original guarded mode remains available for comparison.
4. **Generate** a single cited sentence. Deterministic modes fill the value directly. FLAN uses the question and whole top document to generate the value and unit. Focused FLAN changes only the context to the selected field line. Both use the same guard, greedy decoding and a 16-token limit. The renderer supplies the subject, field and citation.
5. **Audit** the structured claim against its source and separately against the expected answer. Each JSON trace preserves labels, ranks, scores, rendered text and verdicts. The runtime never reads the labels.

## Test results

| Mode | Hit@1 | Hit@3 | Faithful / answered | Exact / answerable | Refused / unknown |
|---|---:|---:|---:|---:|---:|
| [BM25](results/bm25.json) | 35/36 | 36/36 | 44/44 | 32/36 | 0/8 |
| [Boosted](results/boosted.json) | 36/36 | 36/36 | 44/44 | 35/36 | 0/8 |
| [Guarded](results/guarded.json) | 36/36 | 36/36 | 36/36 | 33/36 | 5/8 |
| [Identity](results/identity.json) | 36/36 | 36/36 | 33/33 | 33/36 | 8/8 |
| [Dense](results/dense.json) | 36/36 | 36/36 | 33/33 | 33/36 | 8/8 |
| [Hybrid](results/hybrid.json) | 36/36 | 36/36 | 33/33 | 33/36 | 8/8 |
| [Hybrid without aliases](results/hybrid_raw.json) | 36/36 | 36/36 | 26/26 | 26/36 | 8/8 |
| [FLAN](results/flan.json) | 36/36 | 36/36 | 12/36 | 11/36 | 5/8 |
| [Focused FLAN](results/focused.json) | 36/36 | 36/36 | 19/35 | 17/36 | 5/8 |

Generated tables including dev results and percentages are in [offline scores](results/scores.md), [vector comparison](results/comparison.md) and [neural scores](results/flan.md).

**Reading the comparison.** Identity, dense and hybrid share the same field selector and checks. FLAN rows retain the original guarded pipeline for comparability. The 8/8 result follows inspection of these eight cases. On six additional wrong-device questions the identity check refused four. The paired tests are exploratory and separate from the 72-row benchmark.

- **Hit@k** counts answerable questions with the labeled document in the first k results.
- **Faithfulness** counts emitted claims whose cited document was retrieved and contains the exact field/value pair, including units. Refusals are excluded. Copying makes this pass by construction for templates. The check can penalize equivalent wording and cannot detect a misunderstood question.
- **Exact** requires the gold document, field and value. Refusing an answerable question counts as a miss.
- **Refusal** counts unknown or ambiguous questions that produce no claim.

The 28 dev cases cover first settings and four unknowns. The 44 test cases cover 24 second settings, 12 paraphrases and eight unknowns. Direct questions are templated from the corpus. Sites overlap across splits, aliases were written with access to this vocabulary, and the focused experiment followed inspection of errors. Treat this as a reproducible diagnostic, not an independent estimate of field performance.

## Next experiment

Collect blind questions for unseen sites and longer, varied manuals. Freeze the device vocabulary before scoring. Compare field-level semantic matching against lexical selection on identical retrieved documents, reporting exact answers and false refusals together.

## Contributions and AI use

Piyush selected the RAG quality track and brought the review findings that motivated the identity and vector experiments. OpenAI Codex designed and coded the pipeline, explorer, tests and benchmarks, authored the synthetic data and documentation, and ran the experiments. FLAN-T5-small generated values in the neural runs. MiniLM embedded queries and documents. Labels have no independent human validation.

## Maintain the demo

After regenerating results, run `python build_demo.py` and `node check_demo.js`. The parity check compares answers, claims and ranked scores with all 288 recorded lexical predictions. Preview with `python -m http.server 8000 --directory docs --bind 127.0.0.1`. GitHub Pages serves the checked-in docs folder.
