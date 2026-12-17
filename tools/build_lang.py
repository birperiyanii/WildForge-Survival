"""v1.1.1: tools/lang_table.py'den assets/lang/<kod>.json üretir ve kapsamı yazdırır."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from lang_table import TABLE  # noqa: E402

CODES = ("en", "fr", "it", "es", "de")


def main():
    keys = json.load(open(os.path.join(ROOT, "assets", "lang", "keys.json"), encoding="utf-8"))
    for i, code in enumerate(CODES):
        data = {tr: tup[i] for tr, tup in TABLE.items() if len(tup) == 5}
        with open(os.path.join(ROOT, "assets", "lang", code + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=0, sort_keys=True)
    miss = [k for k in keys if k not in TABLE]
    print("çeviri:", len(TABLE), "· anahtar:", len(keys), "· eksik:", len(miss))
    for m in miss:
        print("  EKSİK:", m)


if __name__ == "__main__":
    main()
