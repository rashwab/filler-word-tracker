"""Real model on a spoken clip. Skipped unless RUN_SPEECH_TEST=1 (downloads about 55 MB once)."""
import os
import wave
from pathlib import Path

import numpy as np
import pytest

from filler_tracker.model import ensure_model
from filler_tracker.recogniser import FillerRecogniser


@pytest.mark.skipif(not os.environ.get("RUN_SPEECH_TEST"), reason="set RUN_SPEECH_TEST=1")
def test_hears_fillers_once_each(tmp_path):
    with wave.open(str(Path(__file__).parent / "fillers.wav")) as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    audio = np.concatenate([audio, np.zeros(48000, np.float32)])
    rec = FillerRecogniser(ensure_model(tmp_path), ["bro", "like", "uhm", "uh", "dude"])
    hits = []
    for i in range(0, len(audio), 1600):
        hits += [word for word, _ in rec.feed(audio[i:i + 1600])]
    assert sorted(hits) == ["bro", "dude", "like", "uhm"]
