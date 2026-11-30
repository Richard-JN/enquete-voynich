"""Lecture du fichier interlinéaire IVTFF (Landini-Stolfi, LSI_ivtff_0d.txt).

Règles de nettoyage (documentées dans pipeline/README.md) :
  * commentaires en ligne <!...> supprimés ;
  * <-> (intrusion de dessin) et <$> (fin de paragraphe) = séparateurs de mots ;
  * "!" = caractère de remplissage de l'interlinéaire, supprimé ;
  * "." = espace sûr ; "," = espace incertain (traité comme espace par défaut,
    paramètre `uncertain_space`) ;
  * un mot contenant "?", "*", "%" ou un caractère hors de a-z est « illisible »
    et écarté des comptages (mais compté dans `n_unreadable`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PAGE_RE = re.compile(r"^<(f[0-9a-zA-Z]+)>\s+<!\s*(.*?)>")
LINE_RE = re.compile(r"^<(f[0-9a-zA-Z]+)\.(\d+[a-z]?),([@+*=&~-]?)([A-Za-z]+)(\d*|[a-z]*);([A-Z])>\s*(.*)$")
ATTR_RE = re.compile(r"\$([A-Z])=(\S+)")
COMMENT_RE = re.compile(r"<![^>]*>")
VALID_WORD = re.compile(r"^[a-z]+$")

# Sections ($I) selon Stolfi/Zattera
SECTIONS = {
    "H": "herbier", "A": "astronomie", "C": "cosmologie", "Z": "zodiaque",
    "B": "biologique", "P": "pharmacie", "S": "étoiles", "T": "texte seul",
}


@dataclass
class Line:
    page: str
    number: str
    unit: str          # P, L, C, R (premier caractère du type de locus)
    locus: str         # type complet, p. ex. "P0", "Lf"
    transcriber: str
    words: list[str]
    n_unreadable: int


@dataclass
class Page:
    id: str
    attrs: dict
    lines: dict = field(default_factory=dict)   # transcriber -> list[Line]

    @property
    def language(self):
        return self.attrs.get("L")

    @property
    def scribe(self):
        return self.attrs.get("H")

    @property
    def section(self):
        return self.attrs.get("I")

    @property
    def quire(self):
        return self.attrs.get("Q")

    def words(self, transcriber="H", units=("P",)):
        out = []
        for ln in self.lines.get(transcriber, []):
            if ln.unit in units:
                out.extend(ln.words)
        return out


def clean_text(txt: str, uncertain_space: bool = True):
    txt = COMMENT_RE.sub("", txt)
    txt = txt.replace("<->", ".").replace("<$>", ".")
    txt = re.sub(r"<[^>]*>", "", txt)            # autres balises résiduelles
    txt = txt.replace("!", "")
    txt = txt.replace("-", ".").replace("=", ".")
    if uncertain_space:
        txt = txt.replace(",", ".")
    else:
        txt = txt.replace(",", "")
    raw = [w for w in txt.strip().split(".") if w]
    good = [w for w in raw if VALID_WORD.match(w)]
    return good, len(raw) - len(good)


def parse(path: str, uncertain_space: bool = True) -> dict[str, Page]:
    pages: dict[str, Page] = {}
    with open(path, encoding="latin-1") as fh:
        for raw in fh:
            raw = raw.rstrip("\n")
            if not raw or raw.startswith("#"):
                continue
            m = PAGE_RE.match(raw)
            if m:
                pid = m.group(1)
                pages[pid] = Page(pid, dict(ATTR_RE.findall(m.group(2))))
                continue
            m = LINE_RE.match(raw)
            if not m:
                continue
            pid, num, _mark, unit, sub, tr, text = m.groups()
            words, bad = clean_text(text, uncertain_space)
            page = pages.setdefault(pid, Page(pid, {}))
            page.lines.setdefault(tr, []).append(
                Line(pid, num, unit[0], unit + sub, tr, words, bad))
    return pages


def folio_of(page_id: str) -> str:
    """f68r1 -> f68 ; f1v -> f1 ; fRos -> fRos."""
    m = re.match(r"^(f\d+)", page_id)
    return m.group(1) if m else page_id


def side_of(page_id: str) -> str:
    m = re.match(r"^f\d+([rv])", page_id)
    return m.group(1) if m else "?"


def parse_parchments(java_path: str) -> dict[str, int]:
    """Table page -> numéro de feuille (bifolio), extraite de PageHeader.java (v4j)."""
    mp = {}
    with open(java_path, encoding="utf-8") as fh:
        for m in re.finditer(r'parchment\.put\("([^"]+)",\s*(\d+)\)', fh.read()):
            mp[m.group(1)] = int(m.group(2))
    return mp
