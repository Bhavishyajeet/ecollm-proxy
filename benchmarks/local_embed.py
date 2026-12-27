"""Same model as app/embeddings.py (all-MiniLM-L6-v2, ONNX), loaded from a local folder."""
import os, sys, types, numpy as np, onnxruntime as ort
from tokenizers import Tokenizer
D = os.environ["MINILM_DIR"]   # folder containing model.onnx and tokenizer.json (all-MiniLM-L6-v2)
tok = Tokenizer.from_file(D + "/tokenizer.json"); tok.enable_truncation(256); tok.no_padding()
sess = ort.InferenceSession(D + "/model.onnx", providers=["CPUExecutionProvider"])
names = {i.name for i in sess.get_inputs()}
def embed_text(text):
    e = tok.encode(text)
    f = {"input_ids": [e.ids], "attention_mask": [e.attention_mask], "token_type_ids": [e.type_ids]}
    out = sess.run(None, {k: np.array(v, dtype=np.int64) for k, v in f.items() if k in names})[0]
    v = out[0].mean(0) if out.ndim == 3 else out[0]
    return (v / np.linalg.norm(v)).tolist()
