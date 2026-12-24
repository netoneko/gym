"""Small late-block gain ablation on the pinned GGUF. Always create a copy."""
import hashlib
import shutil
import sys
import gguf

_, source, dest, gain = sys.argv
gain = float(gain)
if not 0.9 <= gain <= 1.1:
    raise ValueError("expected gain in [0.9,1.1]")
with open(source, "rb") as src:
    if hashlib.file_digest(src, "sha256").hexdigest() != "bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517":
        raise ValueError("unexpected model")
    src.seek(0)
    with open(dest, "xb") as out:
        shutil.copyfileobj(src, out)
model = gguf.GGUFReader(dest, "r+")
weights = {t.name:t for t in model.tensors}
for i in range(20, 24):
    t = weights[f"blk.{i}.post_attention_norm.weight"]
    if t.tensor_type != gguf.GGMLQuantizationType.F32:
        raise ValueError(t.name)
    t.data[:] *= gain
    print(t.name, gain)
