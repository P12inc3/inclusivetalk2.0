"""Loopback-only speech service. Receives 32 ms mono PCM16 frames, returns text only."""
from collections import deque
import json
import threading
import time

import numpy as np
from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

RATE = 16000
FRAME = 512
ORIGINS = ['http://localhost:3000', 'http://127.0.0.1:3000']


class Segmenter:
    """One VAD state per microphone. Keep onset audio, trim only long trailing silence."""
    def __init__(self, vad):
        self.vad = vad
        self.h = np.zeros((2, 1, 64), dtype=np.float32)
        self.c = np.zeros_like(self.h)
        self.lead = deque(maxlen=8)
        self.frames = []
        self.quiet = self.voiced = 0

    def feed(self, frame):
        prob, self.h, self.c = self.vad.run(None, {
            'input': frame[None, :], 'sr': np.array(RATE, dtype=np.int64), 'h': self.h, 'c': self.c,
        })
        speech = prob.item() >= (0.35 if self.frames else 0.55)
        if not self.frames:
            if not speech:
                self.lead.append(frame)
                return
            self.frames.extend(self.lead)
            self.lead.clear()
        self.frames.append(frame)
        self.voiced += int(speech)
        self.quiet = 0 if speech else self.quiet + 1
        # Prefer a brief natural pause after ~5 s. Bound memory even in nonstop speech.
        if self.quiet >= 16 or (len(self.frames) >= 156 and self.quiet >= 6) or len(self.frames) >= 313:
            return self.finish()

    def finish(self):
        frames = self.frames
        trim = max(0, self.quiet - 5)
        valid = self.voiced >= 3
        self.frames = []
        self.voiced = self.quiet = 0
        if valid:
            return np.concatenate(frames[:len(frames)-trim])


def handle(ws, predict, vad):
    seg = Segmenter(vad)
    last_draft = 0
    draft_interval = 54

    def send(kind, audio):
        nonlocal draft_interval
        start = time.monotonic()
        text = predict(audio)
        if kind == 'draft':
            # On slower CPUs, leave time for final recognition.
            draft_interval = max(68, int((time.monotonic() - start) * RATE / FRAME * 4))
        ws.send(json.dumps({'type': kind, 'text': text}, ensure_ascii=False))

    ws.send('{"type":"ready"}')
    for msg in ws:
        if msg == 'finish':
            audio = seg.finish()
            if audio is not None:
                send('final', audio)
            ws.send('{"type":"done"}')
            return
        if not isinstance(msg, bytes) or len(msg) != FRAME * 2:
            ws.close(1003, 'Expected 512 PCM16 samples')
            return
        audio = seg.feed(np.frombuffer(msg, dtype='<i2').astype(np.float32) / 32768)
        if audio is not None:
            send('final', audio)
        if not seg.frames:
            last_draft = 0
        elif len(seg.frames) - last_draft >= draft_interval and seg.voiced >= 6 and seg.quiet == 0:
            send('draft', np.concatenate(seg.frames))
            last_draft = len(seg.frames)


def main():
    from recognizer import load_model, load_vad, torch
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    vad = load_vad()
    predict = load_model(device)
    busy = threading.Lock()

    def session(ws):
        if ws.request.path != '/k5':
            return ws.close(1008)
        if not busy.acquire(timeout=1):
            return ws.close(1013, 'K5 busy')
        try:
            handle(ws, predict, vad)
        except ConnectionClosed:
            pass
        finally:
            busy.release()

    with serve(session, '127.0.0.1', 8765, origins=ORIGINS, compression=None,
               max_size=FRAME * 2, max_queue=96, close_timeout=2) as server:
        print(f'K5 ready on 127.0.0.1:8765 ({device})', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
