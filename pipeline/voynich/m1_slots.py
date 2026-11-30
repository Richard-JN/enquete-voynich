"""Mesure 1 — ordre quasi fixe des glyphes dans les mots (alphabet à 12 cases).

Hypothèse réfutable : si l'ordre des glyphes était libre comme dans une langue
écrite, une table de cases unique ne décrirait pas ~94 % des mots, et l'indice
de préséance ne dépasserait pas nettement celui des langues de contrôle.

Sorties :
  m1_slots.json          synthèse, nuls, témoins, langues, écarts au dossier
  m1_slots_groups.csv    conformité par langue de Currier, scribe, section
  m1_precedence.csv      indice de préséance par corpus (réel vs mélangé)
"""
from __future__ import annotations

from collections import Counter

import numpy as np

from . import common as K, corpora as C, glyphs as G, ivtff

DOSSIER = {"regular_pct": 79.3, "separable_pct": 14.7, "conform_pct": 94.0, "zattera_pct": 97.0,
           "lang_A": 91.5, "lang_B": 95.4, "scribe_1": 89.9, "scribe_2": 96.1,
           "section_B": 97.7, "section_H": 90.5}


def classify_counts(words):
    c = Counter(G.classify_eva(w) for w in words)
    n = c["REGULAR"] + c["SEPARABLE"] + c["UNSTRUCTURED"]
    return c, n


def pct(words):
    c, n = classify_counts(words)
    return 100 * (c["REGULAR"] + c["SEPARABLE"]) / n if n else float("nan")


def summarize(words):
    c, n = classify_counts(words)
    return {"n_tokens": n, "n_unreadable_slot": c["UNREADABLE"],
            "regular_pct": 100 * c["REGULAR"] / n, "separable_pct": 100 * c["SEPARABLE"] / n,
            "unstructured_pct": 100 * c["UNSTRUCTURED"] / n,
            "conform_pct": 100 * (c["REGULAR"] + c["SEPARABLE"]) / n}


def slot_class(s: str) -> str:
    return G.decompose(s)


def slot_units(words):
    out = []
    for w in words:
        s = G.to_slot(w)
        if s is not None:
            out.append(list(s))
    return out


def conform_units(units):
    cls = Counter(slot_class("".join(u)) for u in units if u)
    n = sum(cls.values())
    return {"n_tokens": n, "regular_pct": 100 * cls["REGULAR"] / n,
            "conform_pct": 100 * (cls["REGULAR"] + cls["SEPARABLE"]) / n}


def precedence_index(units_per_word):
    """Part des paires ordonnées (a avant b, a≠b, dans un même mot) qui suivent
    l'ordre dominant de leur paire. 1 = ordre parfaitement fixe."""
    pc = Counter()
    for u in units_per_word:
        for i in range(len(u)):
            for j in range(i + 1, len(u)):
                if u[i] != u[j]:
                    pc[(u[i], u[j])] += 1
    seen, num, den = set(), 0, 0
    for (a, b), n in pc.items():
        if (b, a) in seen or (a, b) in seen:
            continue
        seen.add((a, b))
        m = pc.get((b, a), 0)
        num += max(n, m)
        den += n + m
    return num / den if den else float("nan")


def synthetic_slot_words(regular_slot_words, n, rng):
    """Témoin positif : mots générés case par case avec les fréquences observées."""
    fills = [Counter() for _ in G.SLOTS]
    for s in regular_slot_words:
        _, _, _, slots = G._internal(s)
        for i, f in enumerate(slots):
            fills[i][f] += 1
    dists = []
    for c in fills:
        keys = list(c)
        p = np.array([c[k] for k in keys], float)
        dists.append((keys, p / p.sum()))
    out = []
    while len(out) < n:
        w = "".join(keys[rng.choice(len(keys), p=p)] for keys, p in dists)
        if w:
            out.append(w)
    return out


def run():
    pages = K.pages()
    text = {pid: pg.words("H", K.TEXT_UNITS) for pid, pg in pages.items()}
    text = {k: v for k, v in text.items() if v}
    allw = [w for v in text.values() for w in v]
    page_lists = list(text.values())

    res = {"meta": K.meta("m1_slots", transcriber="H", units=list(K.TEXT_UNITS),
                          table="SlotAlphabet.java (v4j, Zattera) — table exacte, non reconstituée")}
    main = summarize(allw)
    main["conform_ci95"] = K.bootstrap_ci(page_lists, lambda g: pct([w for p in g for w in p]), n=500)
    res["voynich"] = main
    res["voynich_all_text_units"] = summarize(
        [w for pg in pages.values() for w in pg.words("H", K.ALL_TEXT_UNITS)])
    res["voynich_types"] = summarize(sorted(set(allw)))

    # Autres transcriptions
    res["other_transcribers"] = {}
    for tr, name in [("C", "Currier"), ("F", "Friedman")]:
        ws = [w for pg in pages.values() for w in pg.words(tr, K.TEXT_UNITS)]
        res["other_transcribers"][name] = summarize(ws)

    # Par groupe
    rows = []
    for gtype, attr in [("langue", "language"), ("scribe", "scribe"), ("section", "section")]:
        groups = {}
        for pid, ws in text.items():
            v = getattr(pages[pid], attr)
            if v:
                groups.setdefault(v, []).append(ws)
        for g, pls in sorted(groups.items()):
            s = summarize([w for p in pls for w in p])
            if s["n_tokens"] < 300:
                continue
            lo, hi = K.bootstrap_ci(pls, lambda gg: pct([w for p in gg for w in p]), n=300)
            key = {"langue": "lang_", "scribe": "scribe_", "section": "section_"}[gtype] + g
            rows.append({"group_type": gtype, "group": g,
                         "label": ivtff.SECTIONS.get(g, g) if gtype == "section" else g,
                         "n_pages": len(pls), **s, "ci95_low": lo, "ci95_high": hi,
                         "dossier_conform_pct": DOSSIER.get(key)})
    K.write_csv("m1_slots_groups.csv", rows)
    res["groups"] = rows

    # Modèles nuls et témoins (sur le même nombre de mots)
    r = K.rng(1)
    units = slot_units(allw)
    regular = ["".join(u) for u in units if slot_class("".join(u)) == "REGULAR"]
    synth = synthetic_slot_words(regular, len(units), r)
    res["nulls"] = {
        "shuffled_within_word": conform_units(C.shuffle_within_words(units, r)),
        "random_iid_glyphs": conform_units(C.random_text(units, r)),
    }
    res["witnesses"] = {
        "positive_synthetic_slot_grammar": conform_units([list(w) for w in synth]),
        "positive_synthetic_shuffled": conform_units(C.shuffle_within_words([list(w) for w in synth], r)),
    }
    la = C.latin_tokens(K.RAW)
    tab = C.load_naibbe(K.RAW)
    naibbe = C.naibbe_encrypt(la, tab, len(allw), r)
    res["naibbe_cipher"] = summarize(naibbe)

    # Indice de préséance : Voynich vs langues, à taille égale
    n = len(allw)
    corp = {"voynich": [G.glyphs(w) for w in allw],
            "latin": [list(w) for w in C.sample_tokens(la, n, r)],
            "naibbe": [G.glyphs(w) for w in naibbe]}
    for code, name in [("it", "italien"), ("de", "allemand"), ("cs", "tchèque")]:
        ws, p = C.freq_list(K.RAW, code)
        corp[name] = [list(w) for w in C.sample_from_freq(ws, p, n, r)]
    prec = []
    for name, u in corp.items():
        real = precedence_index(u)
        shuf = precedence_index(C.shuffle_within_words(u, r))
        prec.append({"corpus": name, "n_tokens": len(u), "precedence_index": real,
                     "shuffled_null": shuf, "excess_over_null": real - shuf})
    K.write_csv("m1_precedence.csv", prec)
    res["precedence"] = prec

    res["dossier_comparison"] = [
        {"quantity": "conformes (REGULAR+SEPARABLE), % des mots", "dossier": DOSSIER["conform_pct"],
         "pipeline": main["conform_pct"]},
        {"quantity": "REGULAR %", "dossier": DOSSIER["regular_pct"], "pipeline": main["regular_pct"]},
        {"quantity": "SEPARABLE %", "dossier": DOSSIER["separable_pct"], "pipeline": main["separable_pct"]},
        {"quantity": "référence Zattera %", "dossier": DOSSIER["zattera_pct"], "pipeline": main["conform_pct"]},
    ] + [{"quantity": f"{r_['group_type']} {r_['group']}", "dossier": r_["dossier_conform_pct"],
          "pipeline": r_["conform_pct"]} for r_ in rows if r_["dossier_conform_pct"]]
    K.write_json("m1_slots.json", res)
    return res


if __name__ == "__main__":
    import json
    out = run()
    print(json.dumps({k: out[k] for k in ("voynich", "nulls", "witnesses", "naibbe_cipher",
                                          "precedence", "dossier_comparison", "other_transcribers")},
                     indent=1, ensure_ascii=False, default=str))
