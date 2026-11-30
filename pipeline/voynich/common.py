"""Outils partagés : chemins, chargement, sorties JSON/CSV, intervalles."""
from __future__ import annotations

import csv
import json
import os
import subprocess
from datetime import datetime, timezone

import numpy as np

from . import ivtff

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data_raw")
OUT = os.path.join(ROOT, "data", "results")
SEED = 20261130
TEXT_UNITS = ("P",)          # texte en paragraphe (définition principale)
ALL_TEXT_UNITS = ("P", "C", "R")  # + texte en cercle / rayon


def rng(offset: int = 0):
    return np.random.default_rng(SEED + offset)


_PAGES = {}


def pages(uncertain_space: bool = True):
    if uncertain_space not in _PAGES:
        _PAGES[uncertain_space] = ivtff.parse(os.path.join(RAW, "LSI_ivtff_0d.txt"), uncertain_space)
    return _PAGES[uncertain_space]


def parchments():
    return ivtff.parse_parchments(os.path.join(RAW, "PageHeader.java"))


def git_rev():
    try:
        return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def meta(measure: str, **extra):
    return {"measure": measure, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "seed": SEED, "code_revision": git_rev(), **extra}


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    return o


def write_json(name: str, obj):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(_clean(obj), fh, ensure_ascii=False, indent=2)
    return path


def write_csv(name: str, rows: list[dict]):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    if not rows:
        return path
    keys = list(rows[0].keys())
    for r in rows[1:]:
        keys += [k for k in r if k not in keys]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: _clean(r.get(k)) for k in keys})
    return path


def bootstrap_ci(groups: list, stat, n: int = 1000, seed_offset: int = 0, alpha: float = 0.05):
    """IC par rééchantillonnage des pages (les mots d'une page ne sont pas indépendants)."""
    r = rng(seed_offset)
    vals = []
    for _ in range(n):
        idx = r.integers(0, len(groups), len(groups))
        vals.append(stat([groups[i] for i in idx]))
    lo, hi = np.quantile(vals, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)
