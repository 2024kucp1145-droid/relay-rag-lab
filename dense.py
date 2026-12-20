"""CPU sentence embeddings and reciprocal rank fusion."""
from functools import cache
from pathlib import Path
from collections import Counter


@cache
def engine():
    folder = Path(__file__).resolve().parent / "model" / "mini"
    if not all((folder / f).exists() for f in ("model_quantized.onnx", "tokenizer.json")):
        raise FileNotFoundError("Run python fetch_model.py --mini first")
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    model = ort.InferenceSession(str(folder / "model_quantized.onnx"), opts,
                                 providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=256)
    return model, tokenizer, np


@cache
def embed(text):
    model, tokenizer, np = engine()
    item = tokenizer.encode(text)
    inputs = {"input_ids": [item.ids], "attention_mask": [item.attention_mask],
              "token_type_ids": [item.type_ids]}
    feed = {x.name: np.asarray(inputs[x.name], dtype=np.int64) for x in model.get_inputs()}
    hidden = model.run(None, feed)[0][0]
    vector = np.average(hidden, axis=0, weights=item.attention_mask)
    return vector / max(np.linalg.norm(vector), 1e-12)


def fuse(*lists, k=60):
    scores = Counter()
    for ranking in lists:
        for i, (key, _) in enumerate(ranking, 1):
            scores[key] += 1 / (k + i)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


def retrieve(question, books, sparse, mode):
    query = embed(question)
    scores = [(key, float(embed(book.body) @ query)) for key, book in books.items()]
    dense = sorted(scores, key=lambda pair: -pair[1])[:10]
    hits = dense if mode == "dense" else fuse(sparse, dense)
    return [(key, round(score, 7)) for key, score in hits[:3]]

