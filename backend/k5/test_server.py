"""Exercise segmentation and socket ordering without a GPU or model files."""
import json
import unittest

import numpy as np

from server import FRAME, Segmenter, handle


class Voice:
    def run(self, _, data):
        return np.array(float(data['input'].any())), data['h'], data['c']


class Socket(list):
    def __init__(self, messages):
        super().__init__(messages)
        self.messages = []
        self.code = None

    def send(self, data):
        self.messages.append(json.loads(data)['type'])

    def close(self, code, _):
        self.code = code


class AudioTest(unittest.TestCase):
    def setUp(self):
        self.silence = np.zeros(FRAME, dtype=np.float32)
        self.voice = np.ones(FRAME, dtype=np.float32)

    def test_pause_keeps_onset_and_drops_noise(self):
        seg = Segmenter(Voice())
        clips = []
        for frame in ([self.silence] * 50 + [self.voice] * 2 + [self.silence] * 50 +
                      [self.voice] * 10 + [self.silence] * 40):
            clip = seg.feed(frame)
            if clip is not None:
                clips.append(clip)
        self.assertEqual(len(clips), 1)
        self.assertEqual(len(clips[0]), (8 + 10 + 5) * FRAME)
        self.assertEqual(clips[0].sum(), 10 * FRAME)
        self.assertIsNone(seg.finish())

    def test_continuous_speech_is_bounded(self):
        seg = Segmenter(Voice())
        for _ in range(312):
            self.assertIsNone(seg.feed(self.voice))
        self.assertEqual(len(seg.feed(self.voice)), 313 * FRAME)
        self.assertIsNone(seg.finish())

    def test_stop_drains_once_after_draft(self):
        ws = Socket([self.voice.astype('<i2').tobytes()] * 60 + ['finish'])
        handle(ws, lambda _: 'Сәлем, привет', Voice())
        self.assertEqual(ws.messages, ['ready', 'draft', 'final', 'done'])

    def test_silence_never_transcribed(self):
        ws = Socket([bytes(FRAME * 2)] * 300 + ['finish'])
        handle(ws, lambda _: self.fail('unexpected inference'), Voice())
        self.assertEqual(ws.messages, ['ready', 'done'])

    def test_wrong_frame_rejected(self):
        ws = Socket([b'bad'])
        handle(ws, lambda _: self.fail('unexpected inference'), Voice())
        self.assertEqual(ws.code, 1003)


if __name__ == '__main__':
    unittest.main()
