"""Découpage en glyphes et alphabet à cases (slots) de Zattera.

* `glyphs(word)` : glyphes EVA, avec les composés ch, sh, cth, ckh, cph, cfh
  comptés comme un seul glyphe (règle du dossier).
* `to_slot(word)` / `decompose(word)` : traduction exacte de
  io.github.mzattera.v4j.text.alphabet.SlotAlphabet (dépôt v4j, licence Apache 2.0),
  récupérée telle quelle : table des 12 cases, poussées à droite (pushRight)
  et règle « SEPARABLE » (deux parties de plus d'un caractère).
"""
from __future__ import annotations

import re
from functools import lru_cache

COMPOUNDS = ("cth", "ckh", "cph", "cfh", "ch", "sh")
_GLYPH_RE = re.compile("|".join(COMPOUNDS) + "|.")


def glyphs(word: str) -> list[str]:
    return _GLYPH_RE.findall(word)


# ---------------------------------------------------------------- slots (v4j)
SLOTS = [
    ["q", "s", "d"],            # 0
    ["o", "y"],                 # 1
    ["l", "r"],                 # 2
    ["k", "p", "t", "f"],       # 3
    ["S", "C"],                 # 4
    ["K", "P", "T", "F"],       # 5
    ["e", "E", "B"],            # 6
    ["s", "d"],                 # 7
    ["o", "a"],                 # 8
    ["i", "J", "U"],            # 9
    ["d", "l", "r", "m", "n"],  # 10
    ["y"],                      # 11
]
SLOT_CHARS = set("oeEBCSyadiJUkKlrstTnqpPmfF")

_EVA_TO_SLOT = [
    ("ckh", "K"), ("cfh", "F"), ("cth", "T"), ("cph", "P"),
    ("ch", "C"), ("sh", "S"), ("c", "?"), ("h", "?"),
    ("eee", "B"), ("ee", "E"), ("iii", "U"), ("ii", "J"),
] + [(ch, "?") for ch in "gvxujbz'"]


def to_slot(word: str) -> str | None:
    """EVA propre -> alphabet Slot ; None si un caractère devient illisible."""
    for a, b in _EVA_TO_SLOT:
        word = word.replace(a, b)
    return None if any(c not in SLOT_CHARS for c in word) else word


def _push_right(slots, c, begin, end):
    if slots[begin] == c and all(slots[i] == "" for i in range(begin + 1, end + 1)):
        slots[begin] = ""
        slots[end] = c


def _internal(term: str):
    s = term
    slots = [""] * len(SLOTS)
    part1 = ""
    for i, combos in enumerate(SLOTS):
        if not s:
            break
        for combo in combos:
            if s.startswith(combo):
                slots[i] = combo
                part1 += combo
                s = s[len(combo):]
                break
    _push_right(slots, "y", 1, 11)
    _push_right(slots, "d", 0, 10)
    _push_right(slots, "d", 7, 10)
    _push_right(slots, "r", 2, 10)
    _push_right(slots, "l", 2, 10)
    _push_right(slots, "o", 1, 8)
    _push_right(slots, "d", 0, 7)
    _push_right(slots, "s", 0, 7)
    if not s:
        return "REGULAR", part1, "", slots
    return "UNSTRUCTURED", part1, s, slots


@lru_cache(maxsize=None)
def decompose(term: str) -> str:
    """Classe un mot (alphabet Slot) : REGULAR, SEPARABLE ou UNSTRUCTURED."""
    cls, part1, part2, _ = _internal(term)
    if cls != "REGULAR" and len(part1) > 1 and len(part2) > 1:
        rest, _, _, _ = _internal(part2)
        return "SEPARABLE" if rest == "REGULAR" else "UNSTRUCTURED"
    return cls


@lru_cache(maxsize=None)
def classify_eva(word: str) -> str:
    s = to_slot(word)
    return "UNREADABLE" if s is None else decompose(s)
