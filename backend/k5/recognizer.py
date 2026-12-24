"""Offline K5, based on the verified benchmark loader. Never fetch code at runtime."""
import hashlib
import json
import os
from pathlib import Path
import sys

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')

import numpy as np
import onnxruntime as ort
import torch
from safetensors.torch import load_file

ROOT = Path(os.getenv('K5_MODEL_DIR', Path(__file__).resolve().parents[3] / 'asr-2.4' / 'k5')).resolve()
torch.set_num_threads(4)


def verify(name, expected):
    if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
        raise ValueError(f'Unexpected K5 file: {name}')


def load_vad():
    verify('vad/vad.onnx', 'a35ebf52fd3ce5f1469b2a36158dba761bc47b973ea3382b3186ca15b1f5af28')
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = opts.inter_op_num_threads = 1
    return ort.InferenceSession(str(ROOT / 'vad/vad.onnx'), opts, providers=['CPUExecutionProvider'])


def load_model(device):
    verify('modeling_gigaam.py', '5d898194237d72b7840999018ddd4e3df16244556dcc580d24cd2b6438c7c378')
    sys.path.insert(0, str(ROOT))
    from modeling_gigaam import FeatureExtractor, ConformerEncoder, CTCHead, CTCGreedyDecoding

    spec = json.loads((ROOT / 'config.json').read_text(encoding='utf8'))['cfg']['model']['cfg']
    weights = load_file(str(ROOT / 'model.safetensors'))

    def part(name, cls):
        module = cls(**{k: v for k, v in spec[name].items() if k != '_target_'})
        if name != 'decoding':
            prefix = 'model.' + name + '.'
            module.load_state_dict({k[len(prefix):]: v for k, v in weights.items() if k.startswith(prefix)},
                                   strict=True, assign=True)
            module.eval()
            if name == 'encoder' and device == 'cuda':
                module.half()
            module.to(device)
        return module

    pre = part('preprocessor', FeatureExtractor)
    enc = part('encoder', ConformerEncoder)
    head = part('head', CTCHead)
    decoder = part('decoding', CTCGreedyDecoding)

    @torch.inference_mode()
    def predict(audio):
        x = torch.from_numpy(audio).unsqueeze(0).to(device)
        lengths = torch.tensor([x.shape[-1]], device=device)
        mel, lengths = pre(x, lengths)
        with torch.autocast(device_type=device, dtype=torch.float16, enabled=device == 'cuda'):
            encoded, lengths = enc(mel, lengths)
        return decoder.decode(head, encoded.float(), lengths)[0][0].strip()

    predict(np.zeros(16000, dtype=np.float32))
    return predict
