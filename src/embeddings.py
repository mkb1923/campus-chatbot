"""Offline CPU encoder. Installation is the only network-enabled operation."""

import hashlib
import os
import tempfile
from pathlib import Path

MODEL = "Xenova/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "2c4055b12046f11709e9df2c122e59ffbdc2f900"
FILES = {
    "onnx/model_quantized.onnx": "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
    "tokenizer.json": "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441",
}
ROOT = Path(__file__).resolve().parents[1] / "instance" / "model"


def valid(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def download():
    import urllib.request

    ROOT.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        target = ROOT / Path(name).name
        if valid(target, digest):
            continue
        print("Downloading", name, flush=True)
        url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
        with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
            tmp = Path(f.name)
        try:
            with urllib.request.urlopen(url, timeout=90) as response, tmp.open("wb") as out:
                while block := response.read(1024 * 1024):
                    out.write(block)
                    if out.tell() > 150 * 1024 * 1024:
                        raise ValueError("Model size limit")
            if not valid(tmp, digest):
                raise ValueError("Model checksum mismatch")
            os.replace(tmp, target)
        finally:
            tmp.unlink(missing_ok=True)


class Encoder:
    def __init__(self):
        if not all(valid(ROOT / Path(k).name, v) for k, v in FILES.items()):
            raise FileNotFoundError("Model missing or incomplete")
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tok = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
        self.tok.enable_truncation(max_length=128)
        self.tok.enable_padding(pad_id=1, pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(ROOT / "model_quantized.onnx"), sess_options=options, providers=["CPUExecutionProvider"])

    def encode(self, texts):
        import numpy as np

        output = []
        for i in range(0, len(texts), 16):
            tokens = self.tok.encode_batch(texts[i : i + 16])
            ids = np.array([t.ids for t in tokens], dtype=np.int64)
            mask = np.array([t.attention_mask for t in tokens], dtype=np.int64)
            hidden = self.model.run(None, dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids)))[0]
            vectors = (hidden * mask[:, :, None]).sum(1) / mask.sum(1, keepdims=True)
            vectors = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9)
            if not np.isfinite(vectors).all():
                raise ValueError("Invalid embeddings")
            output.append(vectors.astype("float32"))
        return np.vstack(output)

    def cached(self, texts):
        import numpy as np

        key = hashlib.sha256((REVISION + "\0" + "\0".join(texts)).encode()).hexdigest()
        path = ROOT / (key + ".npy")
        if path.exists():
            try:
                x = np.load(path, allow_pickle=False)
                if x.shape == (len(texts), 384) and np.isfinite(x).all():
                    return x
            except (ValueError, OSError, EOFError):
                pass
        x = self.encode(texts)
        try:
            with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as f:
                np.save(f, x, allow_pickle=False)
            os.replace(f.name, path)
        except OSError:
            pass
        return x
