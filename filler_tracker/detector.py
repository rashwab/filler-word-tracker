"""Turns recogniser output into filler-word hits. No audio, no GUI, easy to test."""
import re
from dataclasses import dataclass, field

HESITATIONS = {"um", "uh"}
SAME_HESITATION_S = 0.5   # "uh, uh" this close together is one drawn-out "uh"
CROSS_STREAM_S = 0.45     # two streams reporting one word disagree by less than this
WORD_SETTLED_S = 0.3      # a last word this old won't grow ("bro" -> "broken")


def normalise(word: str) -> str:
    """Lower-case, strip punctuation, and fold spellings: Uhmmm/umm/erm -> um, uhhh/er -> uh."""
    w = re.sub(r"[^\w']", "", word.lower().replace("\u2019", "'")).strip("'_")
    if re.fullmatch(r"u+h*m+|e+r+m+", w):
        return "um"
    if re.fullmatch(r"u+h+|e+r+", w):
        return "uh"
    return re.sub(r"(.)\1{2,}", r"\1", w)


def phrase_key(phrase: str) -> tuple[str, ...]:
    return tuple(n for n in (normalise(p) for p in phrase.split()) if n)


@dataclass
class Word:
    text: str
    start: float
    settled: bool


def words_from_tokens(tokens, times, decoded_until: float) -> list[Word]:
    """Join sub-word tokens (a leading space starts a new word) into timed words."""
    words: list[Word] = []
    raw, start, last = "", 0.0, 0.0
    for tok, t in zip(tokens, times):
        tok = tok.replace("\u2581", " ")
        new_word = tok.startswith(" ")
        punctuation = not re.search(r"\w", tok) and "'" not in tok
        if (new_word or punctuation) and raw:
            words.append(Word(raw, start, True))
            raw = ""
        if punctuation:
            continue
        if not raw:
            start = t
        raw += tok.strip()
        last = t
    if raw:
        words.append(Word(raw, start, decoded_until - last > WORD_SETTLED_S))
    return words


class StreamMatcher:
    """Follows one recogniser stream and reports each filler once."""

    def __init__(self, fillers: list[str]):
        self.seen = 0
        self.last_hesitation = -10.0
        self.set_fillers(fillers)

    def set_fillers(self, fillers):
        keyed = {phrase_key(f): f for f in fillers if phrase_key(f)}
        # Longest first, so "you know what" beats "you know".
        self.fillers = sorted(keyed.items(), key=lambda kv: -len(kv[0]))

    def new_segment(self):
        self.seen = 0

    def feed(self, words: list[Word]) -> list[tuple[str, float]]:
        hits = []
        texts = [normalise(w.text) for w in words]
        while self.seen < len(words) and words[self.seen].settled:
            i = self.seen
            self.seen += 1
            for key, label in self.fillers:
                first = i - len(key) + 1
                if first < 0 or tuple(texts[first:i + 1]) != key:
                    continue
                t = words[first].start
                if key[0] in HESITATIONS and len(key) == 1:
                    repeat = t - self.last_hesitation < SAME_HESITATION_S
                    self.last_hesitation = t
                    if repeat:
                        break
                hits.append((label, t))
                break
        return hits


@dataclass
class _Event:
    group: str
    time: float
    streams: set = field(default_factory=set)


class Merger:
    """Overlapping streams hear the same word; count it once."""

    def __init__(self):
        self.events: list[_Event] = []

    def is_new(self, stream: int, label: str, t: float) -> bool:
        key = phrase_key(label)
        group = "hesitation" if len(key) == 1 and key[0] in HESITATIONS else " ".join(key)
        self.events = [e for e in self.events if t - e.time < 10]
        near = [e for e in self.events if e.group == group and stream not in e.streams
                and abs(e.time - t) < CROSS_STREAM_S]
        if near:
            min(near, key=lambda e: abs(e.time - t)).streams.add(stream)
            return False
        self.events.append(_Event(group, t, {stream}))
        return True
