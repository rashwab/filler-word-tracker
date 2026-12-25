import numpy as np
import pytest

from filler_tracker.sound import SOUNDS, SoundPlayer, make_sound


@pytest.mark.parametrize("name", [n for n in SOUNDS if n != "off"])
@pytest.mark.parametrize("rate", [44100, 48000])
def test_sounds_are_short_clean_and_in_range(name, rate):
    for combo in (0, 5, 50):
        wave = make_sound(name, combo, rate)
        assert wave.dtype == np.float32 and len(wave) < rate
        assert np.isfinite(wave).all() and np.abs(wave).max() <= 1.0
        assert abs(wave[0]) < 0.01 and abs(wave[-1]) < 0.01


def test_combo_climbs_then_resets():
    now = [100.0]
    p = SoundPlayer(lambda: now[0])
    assert [p.next_combo() for _ in range(3)] == [0, 1, 2]
    now[0] += 7
    assert p.next_combo() == 0


def test_overlapping_sounds_mix_and_finish():
    p = SoundPlayer()
    p.playing = [[np.full(150, 0.8, np.float32), 0], [np.full(50, 0.8, np.float32), 0]]
    out = np.zeros((100, 1), np.float32)
    p._fill(out, 100, None, None)
    assert out[0, 0] == 1.0 and out[99, 0] == pytest.approx(0.8)
    p._fill(out, 100, None, None)
    assert out[99, 0] == 0 and p.playing == []


def test_missing_speakers_do_not_crash(monkeypatch):
    p = SoundPlayer()
    monkeypatch.setattr(p, "open", lambda: (_ for _ in ()).throw(RuntimeError("no speakers")))
    p.play("chime", 60)
