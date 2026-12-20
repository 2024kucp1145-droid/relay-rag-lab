"""Local greedy decoding with quantized FLAN-T5. Never reads the gold labels."""
from functools import cache
from relay import ROOT

MODEL = ROOT / "model"


@cache
def load():
    files = [MODEL / f"{name}_model_quantized.onnx" for name in ("encoder", "decoder")]
    tokenizer = MODEL / "tokenizer.json"
    if not all(p.is_file() for p in [*files, tokenizer]):
        raise FileNotFoundError("Missing FLAN files. Run python fetch_model.py")
    import onnxruntime as ort
    from tokenizers import Tokenizer
    import numpy as np
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    encoder, decoder = (ort.InferenceSession(str(p), opts, providers=["CPUExecutionProvider"])
                        for p in files)
    return encoder, decoder, Tokenizer.from_file(str(tokenizer)), np


def predict(book, question, field, focused=False):
    encoder, decoder, tokenizer, np = load()
    context = f"{field}: {book.fields[field]}" if focused else book.body
    prompt = (f"Answer with only the value and unit from the context.\n"
              f"Context: {context}\nQuestion: {question}\nAnswer:")
    ids = np.array([tokenizer.encode(prompt).ids], dtype=np.int64)
    mask = np.ones_like(ids)
    hidden = encoder.run(None, {"input_ids": ids, "attention_mask": mask})[0]
    tokens = [tokenizer.token_to_id("<pad>")]
    for _ in range(16):
        logits = decoder.run(["logits"], {
            "input_ids": np.array([tokens], dtype=np.int64),
            "encoder_hidden_states": hidden,
            "encoder_attention_mask": mask,
        })[0]
        nxt = int(logits[0, -1].argmax())
        if nxt == tokenizer.token_to_id("</s>"):
            break
        tokens.append(nxt)
    return tokenizer.decode(tokens, skip_special_tokens=True).strip()

