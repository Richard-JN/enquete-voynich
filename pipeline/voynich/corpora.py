"""Corpus de contrôle : latin (César), italien, allemand, tchèque, chiffre Naibbe,
modèles nuls, et découpage en syllabes.

Toutes les tailles d'échantillon sont égalisées par l'appelant (`sample_tokens`).
"""
from __future__ import annotations

import glob
import os
import re
import unicodedata

import numpy as np

LATIN_VOWELS = set("aeiouy")
LETTERS = {
    "la": "abcdefghiklmnopqrstuvxyz",
    "it": "abcdefghilmnopqrstuvzàèéìíòóù",
    "de": "abcdefghijklmnopqrstuvwxyzäöüß",
    "cs": "abcdefghijklmnopqrstuvwxyzáčďéěíňóřšťúůýž",
}


# ------------------------------------------------------------------ latin
def latin_tokens(raw_dir: str) -> list[str]:
    toks = []
    for path in sorted(glob.glob(os.path.join(raw_dir, "caesar*.tess"))):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = re.sub(r"^<[^>]*>", "", line).lower()
                line = line.replace("j", "i").replace("w", "u")
                for w in re.findall(r"[a-z]+", line):
                    toks.append(w)
    return toks


# --------------------------------------------------- listes de fréquences
def freq_list(raw_dir: str, code: str) -> tuple[list[str], np.ndarray]:
    alpha = set(LETTERS[code])
    words, freqs = [], []
    with open(os.path.join(raw_dir, f"{code}_50k.txt"), encoding="utf-8") as fh:
        for line in fh:
            parts = line.split()
            if len(parts) != 2:
                continue
            w = unicodedata.normalize("NFC", parts[0].lower())
            if w and all(c in alpha for c in w):
                words.append(w)
                freqs.append(int(parts[1]))
    f = np.array(freqs, dtype=float)
    return words, f / f.sum()


def sample_from_freq(words, probs, n, rng) -> list[str]:
    idx = rng.choice(len(words), size=n, p=probs)
    return [words[i] for i in idx]


def sample_tokens(tokens: list[str], n: int, rng) -> list[str]:
    """Bloc contigu de n mots (garde la structure du texte courant)."""
    if len(tokens) <= n:
        return list(tokens)
    start = int(rng.integers(0, len(tokens) - n))
    return tokens[start:start + n]


# ----------------------------------------------------------- syllabes
def syllabify_latin(word: str) -> list[str]:
    """Découpeur à règles : diphtongues ae, au, oe ; qu = consonne ;
    muta cum liquida (b c d g p t f + l r) restent ensemble ; x = cs (reste à gauche)."""
    w = word
    units, i = [], 0
    while i < len(w):
        if w[i:i + 2] in ("ae", "au", "oe"):
            units.append((w[i:i + 2], "V")); i += 2
        elif w[i:i + 2] == "qu":
            units.append(("qu", "C")); i += 2
        elif w[i] in LATIN_VOWELS:
            units.append((w[i], "V")); i += 1
        else:
            units.append((w[i], "C")); i += 1
    vidx = [k for k, (_, t) in enumerate(units) if t == "V"]
    if len(vidx) <= 1:
        return [word]
    cuts = []
    for a, b in zip(vidx, vidx[1:]):
        cons = [units[k][0] for k in range(a + 1, b)]
        if len(cons) == 0:
            cut = b
        elif len(cons) == 1:
            cut = b - 1 if cons[0] != "x" else b
        elif len(cons) == 2 and cons[0] in "bcdgptf" and cons[1] in "lr":
            cut = a + 1
        else:
            cut = b - 1 if len(cons) == 2 else a + 2
        cuts.append(cut)
    out, prev = [], 0
    for c in cuts + [len(units)]:
        out.append("".join(u for u, _ in units[prev:c]))
        prev = c
    return [s for s in out if s]


_PYPHEN = {}


def syllabify(word: str, lang: str) -> list[str]:
    if lang == "la":
        return syllabify_latin(word)
    import pyphen
    code = {"it": "it_IT", "de": "de_DE", "cs": "cs_CZ"}[lang]
    if code not in _PYPHEN:
        _PYPHEN[code] = pyphen.Pyphen(lang=code, left=1, right=1)
    return _PYPHEN[code].inserted(word).split("-")


# ------------------------------------------------------------ Naibbe
NAIBBE_TABLES = ["alpha", "beta1", "beta2", "beta3", "gamma1", "gamma2"]
# Hypothèse de réimplémentation (pas le code original) : tirage des tables
# alpha 5/12, chaque beta 2/12, chaque gamma 1/24 ; un mot chiffré porte
# 1 ou 2 lettres du clair avec probabilité 1/2 (« respacing »).
NAIBBE_PROBS = np.array([5 / 12, 2 / 12, 2 / 12, 2 / 12, 1 / 24, 1 / 24])


def load_naibbe(raw_dir: str) -> dict:
    tab = {}
    with open(os.path.join(raw_dir, "naibbe_tables.csv"), encoding="utf-8-sig") as fh:
        next(fh)
        for line in fh:
            code, glyph = line.strip().split(",")
            kind, table, letter = code.split("_")
            tab[(kind, table, letter)] = glyph
    return tab


def naibbe_encrypt(plain_tokens: list[str], tab: dict, n_words: int, rng) -> list[str]:
    letters = set(k[2] for k in tab)
    stream = [c for w in plain_tokens for c in w.replace("k", "c").replace("w", "u")
              .replace("j", "i") if c in letters]
    out, i = [], 0
    while len(out) < n_words and i < len(stream):
        t = NAIBBE_TABLES[rng.choice(6, p=NAIBBE_PROBS)]
        if rng.random() < 0.5 or i + 1 >= len(stream):
            out.append(tab[("unigram", t, stream[i])]); i += 1
        else:
            t2 = NAIBBE_TABLES[rng.choice(6, p=NAIBBE_PROBS)]
            out.append(tab[("prefix", t, stream[i])] + tab[("suffix", t2, stream[i + 1])]); i += 2
    return out


# ------------------------------------------------------------ modèles nuls
def shuffle_within_words(units_per_word: list[list[str]], rng) -> list[list[str]]:
    out = []
    for u in units_per_word:
        u = list(u)
        rng.shuffle(u)
        out.append(u)
    return out


def random_text(units_per_word: list[list[str]], rng) -> list[list[str]]:
    """Unités tirées indépendamment selon leur fréquence ; longueurs conservées."""
    flat = [x for u in units_per_word for x in u]
    vals, counts = np.unique(flat, return_counts=True)
    p = counts / counts.sum()
    return [list(rng.choice(vals, size=len(u), p=p)) for u in units_per_word]
