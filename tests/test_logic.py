from datetime import datetime

from filler_tracker.detector import Merger, StreamMatcher, Word, normalise, words_from_tokens
from filler_tracker.store import Store


def words(text):
    return [Word(w, i * 1.0, True) for i, w in enumerate(text.split())]


def labels(fillers, text):
    return [h[0] for h in StreamMatcher(fillers).feed(words(text))]


def test_spellings_fold_together():
    assert {normalise(w) for w in ("Um,", "uhm", "Ummmm", "uhhhm", "erm")} == {"um"}
    assert {normalise(w) for w in ("uh", "Uhhh.", "er")} == {"uh"}


def test_whole_words_only():
    assert labels(["like", "bro", "um"], "likely alike brother broken umbrella drum") == []
    assert labels(["like", "bro", "uhm"], "Bro, it was like um cold") == ["bro", "like", "uhm"]


def test_phrases():
    assert labels(["you know", "like"], "you know I like you") == ["you know", "like"]


def test_unfinished_last_word_waits():
    toks, times = [" it", " b", "ro"], [0.1, 0.5, 0.6]
    assert not words_from_tokens(toks, times, 0.7)[-1].settled
    assert words_from_tokens(toks, times, 1.2)[-1].settled
    grown = words_from_tokens(toks + ["ken"], times + [0.7], 1.2)
    assert grown[-1].text == "broken"


def test_each_word_reported_once_and_stutter_counts_once():
    m = StreamMatcher(["bro", "uh"])
    ws = [Word("uh", 1.0, True), Word("uh", 1.2, True), Word("bro", 3.0, True)]
    assert [h[0] for h in m.feed(ws)] == ["uh", "bro"]
    assert m.feed(ws) == []


def test_merger_counts_overlaps_once_but_real_repeats_twice():
    m = Merger()
    assert m.is_new(0, "bro", 1.0)
    assert not m.is_new(1, "bro", 1.1)
    assert m.is_new(0, "bro", 1.4)
    assert not m.is_new(1, "bro", 1.45)


def test_reset_at_midnight_even_when_closed(tmp_path):
    now = [datetime(2026, 1, 1, 23, 59)]
    s = Store(tmp_path, lambda: now[0])
    s.add("bro"); s.add("bro")
    assert not s.reset_if_due()
    now[0] = datetime(2026, 1, 3, 9, 0)
    s = Store(tmp_path, lambda: now[0])
    assert s.total == 0 and s.previous_total == 2


def test_noon_reset_and_change_keeps_counts(tmp_path):
    now = [datetime(2026, 1, 1, 13, 0)]
    s = Store(tmp_path, lambda: now[0])
    s.add("like")
    s.set_reset_time("12:00")
    assert not s.reset_if_due() and s.total == 1
    now[0] = datetime(2026, 1, 2, 11, 59)
    assert not s.reset_if_due()
    now[0] = datetime(2026, 1, 2, 12, 0)
    assert s.reset_if_due() and s.total == 0


def test_damaged_save_is_set_aside(tmp_path):
    (tmp_path / "data.json").write_text("{oops")
    assert Store(tmp_path).total == 0
    assert (tmp_path / "data.broken.json").exists()
