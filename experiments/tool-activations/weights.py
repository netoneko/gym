"""Read this little-endian GGUF v3 without linking an inference engine."""
import mmap
import struct
import sys
import hashlib
import math
from collections import Counter


# Q6_K layout from ggml authors, llama.cpp ggml/src/ggml-quants.c (MIT).
def q6(block):
    scales = struct.unpack_from('<16be', block, 192)
    for i in range(256):
        half, k = divmod(i, 128)
        plane, lane = divmod(k, 32)
        low = block[64*half+32*(plane%2)+lane] >> (4*(plane//2))
        high = block[128+32*half+lane] >> (2*plane)
        yield scales[-1]*scales[i//16]*((low & 15)+16*(high & 3)-32)


def read(f):
    def num(fmt):
        return struct.unpack('<'+fmt, f.read(struct.calcsize('<'+fmt)))[0]

    def string():
        return f.read(num('Q')).decode()

    def value(t):
        if t == 8:
            return string()
        if t == 9:
            kind = num('I')
            return [value(kind) for _ in range(num('Q'))]
        return num('BbHhIif?..Qqd'[t])

    if f.read(8) != b'GGUF\x03\0\0\0':
        raise ValueError('expected GGUF v3')
    nt, nk = num('Q'), num('Q')
    meta = {string(): value(num('I')) for _ in range(nk)}
    tensors = {}
    for _ in range(nt):
        name = string()
        tensors[name] = ([num('Q') for _ in range(num('I'))], num('I'), num('Q'))
    align = meta.get('general.alignment', 32)
    return meta, tensors, (f.tell()+align-1)//align*align


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as src, mmap.mmap(src.fileno(), 0, access=mmap.ACCESS_READ) as f:
        m, t, start = read(f)
        print('sha256', hashlib.sha256(f).hexdigest())
        print('types', Counter(v[1] for v in t.values()), 'output.weight' in t)
        vocab = m['tokenizer.ggml.tokens']
        ranks = {pair: i for i, pair in enumerate(m['tokenizer.ggml.merges'])}
        ids = {s: i for i, s in enumerate(vocab)}

        def encode(piece):
            # Only ASCII words and punctuation runs in the worked example.
            parts = list(piece)
            while len(parts) > 1:
                rank, i = min((ranks.get(a+' '+b, len(ranks)), i)
                              for i, (a, b) in enumerate(zip(parts, parts[1:])))
                if rank == len(ranks):
                    break
                parts[i:i+2] = [parts[i]+parts[i+1]]
            return [ids[s] for s in parts]

        for piece in ['bash', '{"', 'command', '":"', 'pwd', '"}', 'OK']:
            print(piece, encode(piece))
        print(m['tokenizer.chat_template'].split('{#- End of sequence')[0][-550:])
        print(m['tokenizer.chat_template'][-550:])
        dims, kind, offset = t['token_embd.weight']
        assert dims == [3072, 131072] and kind == 14

        def row(i):
            pos = start+offset+i*12*210
            return [x for j in range(pos, pos+12*210, 210) for x in q6(f[j:j+210])]

        base = row(9)
        for i in [1,2,3,4,5,6,7,8,9,17,18,19,32,33,34,35,vocab.index('bash')]:
            v = row(i)
            print(i, vocab[i], math.hypot(*v),
                  sum(x*y for x,y in zip(base,v))/(math.hypot(*base)*math.hypot(*v)))
