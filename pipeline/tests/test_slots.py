"""Tests de non-régression de la traduction de SlotAlphabet.java et du parseur."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from voynich import glyphs as G, ivtff  # noqa: E402


def test_glyphs_compounds():
    assert G.glyphs("qokchedy") == ["q", "o", "k", "ch", "e", "d", "y"]
    assert G.glyphs("cthor") == ["cth", "o", "r"]


def test_to_slot():
    assert G.to_slot("qokeedy") == "qokEdy"
    assert G.to_slot("daiin") == "daJn"
    assert G.to_slot("chckhy") == "CKy"
    assert G.to_slot("ycheg") is None  # g -> illisible


def test_decompose():
    assert G.classify_eva("daiin") == "REGULAR"
    assert G.classify_eva("qokeedy") == "REGULAR"
    assert G.classify_eva("chedy") == "REGULAR"
    assert G.classify_eva("okaiinchey") in ("SEPARABLE", "UNSTRUCTURED")


def test_clean_text():
    words, bad = ivtff.clean_text("fachys.ykal.ar<->ataiin.cth!res.?ol.<!plant>sho<$>")
    assert words == ["fachys", "ykal", "ar", "ataiin", "cthres", "sho"]
    assert bad == 1
