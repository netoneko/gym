"""Run capture on the machine with the GPU over ssh and read what it writes."""
import json
import os
import struct
import subprocess
import sys

import numpy as np

HOST = os.environ.get('ACT_SSH', 'ssh -o BatchMode=yes -p 2222 root@192.168.1.183').split()
MODEL = os.environ.get('ACT_MODEL', '/src/github.com/netoneko/gym-lfm3/runs/models/Ternary-Bonsai-2-9B-Q2_0.gguf')
VARIANT = os.environ.get('ACT_VARIANT', 'q2p')
# <tool_call>, <|im_end|>
WATCH = (248058, 248046)


def remote(args, prompts, out):
    data = b''.join(struct.pack('<I', len(b)) + b for b in (p.encode() for p in prompts))
    lib = f'/opt/llama-hip/variants/{VARIANT}:/opt/llama-hip:/opt/hip/lib'
    args = args.replace('WATCH', ','.join(map(str, WATCH)))
    # Akuma's sshd sends both streams as one
    command = f'LD_LIBRARY_PATH={lib} /root/act/capture {MODEL} {args} 2>/tmp/act.err'
    with open(out, 'wb') as f:
        subprocess.run([*HOST, command], input=data, stdout=f, stderr=subprocess.DEVNULL, check=False)


class Reader:
    def __init__(self, path):
        self.f = open(path, 'rb')
        self.width, self.watched, self.trials, self.generate = self.ints(4)

    def ints(self, n):
        return struct.unpack(f'<{n}i', self.f.read(4*n))

    def report(self):
        watched = struct.unpack(f'<{self.watched}f', self.f.read(4*self.watched))
        top = [struct.unpack('<if', self.f.read(8)) for _ in range(5)]
        # the margin of a call over the best other token
        other = next(v for i, v in top if i != WATCH[0])
        return dict(call=watched[0], end=watched[1], margin=watched[0]-other, top=top)

    def captured(self):
        while (n := self.ints(1)[0]) >= 0:
            last, hooks = self.ints(1)[0], {}
            while (head := self.f.read(4)) and struct.unpack('<i', head)[0] >= 0:
                name = (head + self.f.read(28)).rstrip(b'\0').decode()
                name = name.replace('linear_attn_out-', 'attn-').replace('attn_output-', 'attn-').replace('attn_residual-', 'mid-').replace('ffn_out-', 'ffn-')
                if name in hooks:
                    raise ValueError(f'duplicate {name}')
                hooks[name] = np.frombuffer(self.f.read(4*self.width), dtype='<f4')
            if -struct.unpack('<i', head)[0] != len(hooks):
                raise ValueError('truncated')
            yield dict(tokens=n, last=last, hooks=hooks, **self.report())

    def steered(self):
        while (n := self.ints(1)[0]) >= 0:
            last, trials = self.ints(1)[0], []
            for _ in range(self.trials):
                t = self.report()
                if self.generate:
                    t = dict(at=t, after=self.report())
                    t['thinking'] = self.ints(self.ints(1)[0])
                trials.append(t)
            yield dict(tokens=n, last=last, trials=trials)
