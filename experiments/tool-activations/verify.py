"""Check residual identities and independently read the tied GGUF output head."""
import json
import mmap
import sys

import numpy as np

from capture import read_capture
from weights import read


def unpack_q6(blocks):
    """Dequantize rows of 210-byte blocks, retaining 256 values per block."""
    leading = blocks.shape[:-1]
    low = blocks[..., :128].reshape(*leading, 2, 2, 32)
    high = blocks[..., 128:192].reshape(*leading, 2, 32)
    planes = np.stack([
        ((low[..., plane % 2, :] >> (4*(plane//2))) & 15)
        | (((high >> (2*plane)) & 3) << 4)
        for plane in range(4)
    ], axis=-2).reshape(*leading, 16, 16)
    scales = blocks[..., 192:208].view(np.int8).astype(np.float32)
    factor = blocks[..., 208:210].copy().view('<f2').astype(np.float32)
    return ((planes.astype(np.float32) - 32) * (scales * factor)[..., None]
            ).reshape(*leading, 256)


def readout(model, residuals):
    with open(model, 'rb') as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as memory:
        meta, tensors, start = read(memory)
        if 'output.weight' in tensors:
            raise ValueError('expected a tied output head')
        (width, vocab), kind, offset = tensors['token_embd.weight']
        if kind != 14 or width != residuals.shape[1] or width % 256:
            raise ValueError('unexpected output head format')
        shape, kind, norm_offset = tensors['output_norm.weight']
        if shape != [width] or kind != 0:
            raise ValueError('unexpected output norm format')
        weights = np.frombuffer(memory, dtype='<f4', count=width, offset=start+norm_offset).copy()
        arch = meta['general.architecture']
        eps = meta[arch + '.attention.layer_norm_rms_epsilon']
        state = residuals / np.sqrt(np.mean(residuals**2, axis=1, keepdims=True) + eps) * weights
        result = np.empty((vocab, len(state)), dtype=np.float32)
        bounds = {}
        stride = width//256 * 210
        quant_step = np.max(np.abs(state.reshape(len(state), -1, 256)), axis=-1) / 127
        for i in range(0, vocab, 512):
            n = min(vocab-i, 512)
            pos = start + offset + i*stride
            raw = memory[pos:pos+n*stride]
            w = unpack_q6(np.frombuffer(raw, dtype=np.uint8).reshape(n, width//256, 210))
            result[i:i+n] = w.reshape(n, width) @ state.T
            for token in (2, 9):
                if i <= token < i+n:
                    bounds[token] = (np.abs(w[token-i]).sum(axis=-1) * quant_step).sum(axis=-1)
        return result, bounds


def verify(model, src):
    examples, worst, count = [], 0.0, 0
    for row in read_capture(src):
        hooks = {key: np.asarray(val, dtype=np.float32) for key, val in row['hooks'].items()}
        for i in range(26):
            residual = hooks[f'l_out-{i}']
            added = hooks[f'ffn_inp-{i}'] + hooks[f'ffn_out-{i}']
            worst = max(worst, float(np.max(np.abs(residual - added))))
            np.testing.assert_array_equal(residual, added)
        if 'repeated' in row:
            examples.append((row['task'], row['stats'], hooks['l_out-25']))
        count += 1
    if len(examples) != 3:
        raise ValueError('expected three independently repeated prompts')
    logits, bounds = readout(model, np.stack([x[2] for x in examples]))
    report = []
    for i, ((task, stats, _), predicted) in enumerate(zip(examples, logits.argmax(axis=0))):
        if predicted != stats['best']:
            raise ValueError(f'{task}: independent argmax {predicted}, llama {stats["best"]}')
        for token, name in [(9, 'call'), (2, 'end')]:
            if abs(stats[name] - logits[token, i]) > bounds[token][i] + 0.001:
                raise ValueError(f'{task}: logit {token} outside quantization bound')
        report.append(dict(task=task, token=int(predicted),
                           llama_gap=stats['call']-stats['end'],
                           rebuilt_gap=float(logits[9, i]-logits[2, i]),
                           quantization_bound=float(bounds[9][i]+bounds[2][i])))
    return dict(examples=count, hooks_per_example=104, max_residual_error=worst,
                repeated_and_reconstructed=report)


if __name__ == '__main__':
    with open(sys.argv[2]) as source:
        print(json.dumps(verify(sys.argv[1], source), indent=2))
