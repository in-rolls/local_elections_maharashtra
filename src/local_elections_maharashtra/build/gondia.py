"""Keep category evidence separate from dated reservation decisions."""

import csv
import re
from collections import defaultdict

from local_elections_maharashtra.collect.gondia import PUBLIC
from local_elections_maharashtra.paths import CHECKS, MANUAL

BLOCKS = {
    "Amgaon 34": "Amgaon",
    "Goregaon 29": "Goregaon",
    "arjuni morgaon 39": "Arjuni Morgaon",
    "deori 25": "Deori",
    "sadak arjuni 43": "Sadak-Arjuni",
    "Gondia 71": "Gondia",
    "Tirora 74": "Tiroda",
    "Salekasa 31": "Salekasa",
}
# Restricted to forms observed in the two legacy-font council columns.
FULL = dict(zip("ÜÝ‘“•—ÞŸ£¬®¯²³´µ»¾¿Ã", "खगघचजझणतथधनपबभमयलवशस", strict=True))
FULL.update({"¡": "त्र", "¢": "त्त"})
SIMPLE = dict(zip("†‡ˆ‰‹Û”™š›œ¤±¸ÆôÓßãæê", "अइउऊएकछटठडढदफरहळंीुूे", strict=True))
SIMPLE.update({"ë": "ें", "î": "ै", "Ö": "ा", "Œ": "क्", "¹": "रु", "Ï": "्र"})
PAIRS = {"†Ö": "आ", "‡Ô": "ई", "Öê": "ो", "Öë": "ों", "Öî": "ौ"}
# Repha marks occur after their base letter in these workbooks.
FORMS = {
    "¸ì": "र्रे",
    "¸ÖÔ": "र्रा",
    "¸á": "र्री",
    "›á": "र्डी",
    "»á": "र्ली",
    "¿Öá": "र्शी",
    "¤Ô": "र्द",
    "•ÖãÔ": "र्जु",
    "·Æ": "ऱ्ह",
    "öÖ": "झ",
}


def decode(value):
    value = re.sub("[úûüý]", "", value.strip())
    if value in {"×´ÖÃÖ¯Öß¸á", "öÖÖ×¿Ö®ÖÝÖ¸", "ÜÖã¿Öá¯ÖÖ¸", "ÜÖã¿Öá¯ÖÖ¸™Öê»ÖÖ"}:
        return None
    out = ""
    pending = ""
    while value:
        c = value[0]
        if value[:4] in FORMS:
            part = FORMS[value[:4]]
            value = value[4:]
        elif value[:3] in FORMS:
            part = FORMS[value[:3]]
            value = value[3:]
        elif value[:2] in FORMS:
            part = FORMS[value[:2]]
            value = value[2:]
        elif value[:2] in PAIRS:
            part = PAIRS[value[:2]]
            value = value[2:]
        elif c in FULL:
            part = FULL[c]
            value = value[1:]
            if value.startswith("Ö"):
                value = value[1:]
            else:
                part += "्"
        elif c in ("×", "Ø"):
            pending = "ि" if c == "×" else "िं"
            value = value[1:]
            continue
        elif c in SIMPLE or c in " .()-/":
            part = SIMPLE.get(c, c)
            value = value[1:]
        else:
            return None
        out += part
        if pending and not part.endswith("्"):
            out += pending
            pending = ""
    return None if pending else out


LABELS = {
    "ÃÖ¾ÖÔÃÖÖ¬ÖÖ¸üÞÖ": "GEN",
    "®ÖÖ´ÖÖ¯ÖÏ": "BCC",
    "†®Öã•Ö´ÖÖŸÖß": "ST",
    "†®Öã•ÖÖŸÖß": "SC",
    "†®ÖãÃÖã×“ÖŸÖ•ÖÖŸÖß": "SC",
}


def category(raw):
    value = re.sub(r"[\s.()]", "", raw)
    for suffix in ("´Ö×Æü»ÖÖ", "Ã¡Öß", ""):
        if value.endswith(suffix) and value.removesuffix(suffix) in LABELS:
            return LABELS[value.removesuffix(suffix)], int(bool(suffix))
    return "", ""


def build():
    register = defaultdict(list)
    with (MANUAL / "rti_rosters/reservation_data.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["Districtname"] == "Gondia":
                register[r["SubDistrictname"], r["LBName_LL"]].append(r["LBID"])
    with PUBLIC.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        name = decode(r["council_raw"])
        block = BLOCKS[r["sheet"]]
        ids = register[block, name]
        r.update(block=block, council_mr=name, LBID=ids[0] if len(ids) == 1 else "")
        r["category"], r["women_marker"] = category(r["category_raw"])
        r["category_mr"] = {
            "SC": "अनुसूचित जाती",
            "ST": "अनुसूचित जमाती",
            "GEN": "सर्वसाधारण",
            "BCC": "नागरिकांचा मागास प्रवर्ग",
            "": "",
        }[r["category"]]
        r["name_status"] = (
            "exact" if len(ids) == 1 else ("unmatched" if name else "unread")
        )
        del r["council_raw"], r["category_raw"]
    with (CHECKS / "gondia_categories.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    build()
