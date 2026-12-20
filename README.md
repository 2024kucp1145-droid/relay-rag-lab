# Relay · RAG Answer Quality Lab

**Can a correctly cited answer still mislead an operator?** Ask about the Studio camera's dimming delay. The guarded system confidently cites the [light controller](corpus/R21.md). Its four-minute value is real within this fictional site, but the camera is absent. This lab measures that gap.

[Failure analysis](FAILURES.md) · [Question labels](questions.csv) · [Runbooks](corpus) · [All prediction traces](results)

## Run locally

Use Python 3.11. The explorer, deterministic benchmark and tests use only the standard library.

```sh
git clone https://github.com/2024kucp1145-droid/relay-rag-lab.git
cd relay-rag-lab
python -m unittest -v
python evaluate.py
python relay.py "How long until Studio lights dim?"
python app.py
```

Open [localhost:8765](http://127.0.0.1:8765) to compare BM25 and guarded answers side by side. Expand each candidate to read the actual document. Stop with Ctrl+C.

> The dimming delay for the Studio light controller is 4 minutes. [R21]

### Reproduce neural RAG on CPU

Create a virtual environment with `python -m venv .venv`. Activate with `.venv\Scripts\Activate.ps1` on PowerShell or `source .venv/bin/activate` on macOS/Linux.

```sh
python -m pip install -r requirements.txt
python fetch_model.py
python relay.py "What is the Dock gateway reconnect delay?" --flan
python evaluate.py --flan
```

The first setup downloads [Xenova's quantized FLAN-T5-small](https://huggingface.co/Xenova/flan-t5-small). The script checks three SHA-256 digests. After setup all inference runs locally. No key required. The published run used Windows, Python 3.11.9 and ONNX Runtime CPU. Quantized outputs may vary across CPUs.

## Experiment

Each of 24 short Markdown documents describes a fictional site/device pair, two settings and one operational note. Keeping a document intact preserves the site alongside both values. Similar devices recur at different sites. These settings are synthetic and unsuitable for equipment configuration.

1. **Retrieve** with BM25 (k1 1.5, b 0.75). Keep three positive scores, break ties by file ID and pass only the top document onward. Boosted mode normalizes aliases and weights site matches 4× and other title terms 1.5×.
2. **Select** the field with the largest fraction of its words in the question. Baselines break ties by source order. Guarded mode requires one matching site, a unique winner and at least half its words. This threshold is a heuristic.
3. **Generate** a single cited sentence. Deterministic modes fill the value directly. FLAN uses the question and whole top document to generate the value and unit. Focused FLAN changes only the context to the selected field line. Both use the same guard, greedy decoding and a 16-token limit. The renderer supplies the subject, field and citation.
4. **Audit** the structured claim against its source and separately against the expected answer. Each JSON trace preserves labels, ranks, scores, rendered text and verdicts. The runtime never reads the labels.

## Test results

| Mode | Hit@1 | Hit@3 | Faithful / answered | Exact / answerable | Refused / unknown |
|---|---:|---:|---:|---:|---:|
| [BM25](results/bm25.json) | 35/36 | 36/36 | 44/44 | 32/36 | 0/8 |
| [Boosted](results/boosted.json) | 36/36 | 36/36 | 44/44 | 35/36 | 0/8 |
| [Guarded](results/guarded.json) | 36/36 | 36/36 | 36/36 | 33/36 | 5/8 |
| [FLAN](results/flan.json) | 36/36 | 36/36 | 12/36 | 11/36 | 5/8 |
| [Focused FLAN](results/focused.json) | 36/36 | 36/36 | 19/35 | 17/36 | 5/8 |

Generated tables including dev results and percentages are in [offline scores](results/scores.md) and [neural scores](results/flan.md).

- **Hit@k** counts answerable questions with the labeled document in the first k results.
- **Faithfulness** counts emitted claims whose cited document was retrieved and contains the exact field/value pair, including units. Refusals are excluded. Copying makes this pass by construction for templates. The check can penalize equivalent wording and cannot detect a misunderstood question.
- **Exact** requires the gold document, field and value. Refusing an answerable question counts as a miss.
- **Refusal** counts unknown or ambiguous questions that produce no claim.

The 28 dev cases cover first settings and four unknowns. The 44 test cases cover 24 second settings, 12 paraphrases and eight unknowns. Direct questions are templated from the corpus. Sites overlap across splits, aliases were written with access to this vocabulary, and the focused experiment followed inspection of errors. Treat this as a reproducible diagnostic, not an independent estimate of field performance.

## Next experiment

Collect blind questions from another writer for unseen sites. Freeze aliases and thresholds before scoring. Compare device-identity checks against the current guard on matched pairs such as camera versus light controller. Track false answers and lost coverage together.

## AI assistance

OpenAI Codex designed and implemented the pipeline, wrote the synthetic documents, labels, tests, explorer and documentation, ran the experiments and drafted the analysis. FLAN-T5-small produced the neural answer values. No independent human annotation or deployment is claimed.

