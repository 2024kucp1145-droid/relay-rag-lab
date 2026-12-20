"""Local greedy decoding with quantized FLAN-T5. Never reads the gold labels."""
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from relay import ROOT

MODEL = ROOT / "model"
opts = ort.SessionOptions()
opts.intra_op_num_threads = 2


def session(part):
    return ort.InferenceSession(str(MODEL / f"{part}_model_quantized.onnx"),
                                opts, providers=["CPUExecutionProvider"])


encoder = session("encoder")
decoder = session("decoder")
tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))


def predict(book, question, field, focused=False):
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
    return tokenizer.decode(tokens).strip()

