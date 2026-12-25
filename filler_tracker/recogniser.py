"""Streaming speech recognition: several staggered streams over one small model."""
import numpy as np

from .detector import Merger, StreamMatcher, words_from_tokens

RATE = 16000
CHUNK_S = 1.28   # audio the model consumes per step; staggering streams cuts the wait


class FillerRecogniser:
    def __init__(self, model_dir, fillers, sensitivity=3.0, streams=4):
        import sherpa_onnx
        # blank_penalty makes the model less willing to skip a sound it is unsure of.
        # That is what brings back "um" and "uh"; above about 3.5 it invents words.
        self.rec = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=str(model_dir / "tokens.txt"),
            encoder=str(model_dir / "encoder.onnx"),
            decoder=str(model_dir / "decoder.onnx"),
            joiner=str(model_dir / "joiner.onnx"),
            num_threads=1,
            blank_penalty=sensitivity,
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=2.4,
            rule2_min_trailing_silence=1.6,
            rule3_min_utterance_length=30,
        )
        self.streams, self.matchers = [], []
        self.offsets, self.steps, self.segment_steps = [], [], []
        self.merger = Merger()
        for i in range(streams):
            stream = self.rec.create_stream()
            lead = CHUNK_S * i / streams
            if lead:
                stream.accept_waveform(RATE, np.zeros(int(lead * RATE), dtype=np.float32))
            self.streams.append(stream)
            self.matchers.append(StreamMatcher(fillers))
            self.offsets.append(lead)
            self.steps.append(0)
            self.segment_steps.append(0)
        self.text = ""

    def set_fillers(self, fillers):
        for m in self.matchers:
            m.set_fillers(fillers)

    def feed(self, samples, rate=RATE) -> list[tuple[str, float]]:
        """Feed mono float32 audio, get back new (filler, seconds since start) hits."""
        hits = []
        for i, stream in enumerate(self.streams):
            stream.accept_waveform(rate, samples)
            stepped = False
            while self.rec.is_ready(stream):
                self.rec.decode_stream(stream)
                self.steps[i] += 1
                stepped = True
            if not stepped:
                continue
            base = self.segment_steps[i] * CHUNK_S
            until = self.steps[i] * CHUNK_S - base
            words = words_from_tokens(self.rec.tokens(stream), self.rec.timestamps(stream), until)
            for label, t in self.matchers[i].feed(words):
                if self.merger.is_new(i, label, base + t - self.offsets[i]):
                    hits.append((label, base + t - self.offsets[i]))
            if i == 0:
                self.text = self.rec.get_result(stream).strip()
            if self.rec.is_endpoint(stream):
                self.rec.reset(stream)
                self.matchers[i].new_segment()
                self.segment_steps[i] = self.steps[i]
        return hits
