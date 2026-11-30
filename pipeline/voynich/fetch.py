"""Télécharge les données brutes (adresses GitHub brutes) dans data_raw/ et
vérifie leur empreinte SHA-256 contre pipeline/data_manifest.tsv.

Usage : python -m voynich.fetch [--force]
Un écart d'empreinte n'arrête pas le pipeline mais est signalé : la source
amont a changé et les chiffres peuvent bouger.
"""
from __future__ import annotations

import hashlib
import os
import sys
import urllib.request

from . import common as K

MANIFEST = os.path.join(K.ROOT, "pipeline", "data_manifest.tsv")


def entries():
    with open(MANIFEST, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            name, sha, url = line.rstrip("\n").split("\t")
            yield name, sha, url


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def main(force=False):
    os.makedirs(K.RAW, exist_ok=True)
    status = []
    for name, sha, url in entries():
        path = os.path.join(K.RAW, name)
        if force or not os.path.exists(path):
            print(f"téléchargement {name}")
            urllib.request.urlretrieve(url, path)
        ok = sha256(path) == sha
        status.append((name, ok))
        if not ok:
            print(f"ATTENTION : empreinte différente pour {name} (source amont modifiée)", file=sys.stderr)
    return status


if __name__ == "__main__":
    main(force="--force" in sys.argv)
