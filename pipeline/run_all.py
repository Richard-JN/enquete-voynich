"""Lance le pipeline : données, mesure 1, index des sorties.

    cd pipeline && pip install -r requirements.txt && python run_all.py
Durée : environ 1 à 2 minutes. Les sorties vont dans ../data/results/.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from voynich import common as K, fetch, m1_slots  # noqa: E402

MEASURES = [
    ("m1_slots", m1_slots, "Ordre quasi fixe des glyphes (alphabet à 12 cases de Zattera)"),
]


def main(only=None):
    data_status = fetch.main()
    index = {"meta": K.meta("index"), "data_sources_hash_ok": dict(data_status), "measures": []}
    for name, mod, title in MEASURES:
        if only and name not in only:
            continue
        t = time.time()
        print(f"== {name} : {title}")
        res = mod.run()
        files = sorted(f for f in os.listdir(K.OUT) if f.startswith(name))
        index["measures"].append({"id": name, "title": title, "files": files,
                                  "seconds": round(time.time() - t, 1),
                                  "dossier_comparison": res.get("dossier_comparison", [])})
    K.write_json("index.json", index)
    print("terminé ->", K.OUT)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
