"""Fetch the three model artifacts used in the experiment and check their bytes."""
import hashlib
import urllib.request
from relay import ROOT

BASE = "https://huggingface.co/Xenova/flan-t5-small/resolve/main/"
FILES = {
    "tokenizer.json": "d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335",
    "onnx/encoder_model_quantized.onnx": "968ce399b8dcdfd4c36833db51e9f78f327f7272ee9e2777fc2b3c8693208e90",
    "onnx/decoder_model_quantized.onnx": "7f090cbd1281a9c896a070b424ceb18df45da6e78d16895a14c72387708db216",
}


def fetch():
    model = ROOT / "model"
    model.mkdir(exist_ok=True)
    for remote, expected in FILES.items():
        target = model / remote.split("/")[-1]
        if not target.exists():
            temp = target.with_suffix(".part")
            urllib.request.urlretrieve(BASE + remote, temp)
            if hashlib.sha256(temp.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Unexpected download: {remote}")
            temp.replace(target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected local file: {target}")
        print("Verified", remote)


if __name__ == "__main__":
    fetch()

