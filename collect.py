"""Relève les prix G2G de monnaies Path of Exile 2 et les ajoute à data/prix.csv.

Lancer : python collect.py
Chaque exécution ajoute une ligne par monnaie, puis régénère data/data.js
(lu par dashboard.html, qui s'ouvre ainsi sans serveur).
"""
import csv
import json
import os
import statistics
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

try:  # heure de Paris, y compris sur les serveurs GitHub (réglés en UTC)
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo("Europe/Paris")
except Exception:
    _TZ = None


def maintenant():
    return datetime.now(_TZ).replace(tzinfo=None) if _TZ else datetime.now()

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("SUIVI_DATA", BASE / "data"))
CSV_PATH = DATA / "prix.csv"
JS_PATH = DATA / "data.js"
JSON_PATH = DATA / "data.json"
LOG_PATH = DATA / "collect.log"

PLATFORM = "lgc_27013_platform_65483"  # Conquerors of Wraeclast Standard
MONNAIES = {
    "Divine Orb": "lgc_27013_tier_54399",
    "Exalted Orb": "lgc_27013_tier_54400",
    "Chaos Orb": "lgc_27013_tier_54401",
}
DEVISE = "EUR"

COLONNES = ["horodatage", "monnaie", "prix_min", "moyenne_top5", "prix_median",
            "nb_vendeurs", "stock_total", "vendeur_min"]

API = ("https://sls.g2g.com/v3/offer/search?filter_attr=lgc_27013_platform:{platform}"
       "%7Clgc_27013_tier:{tier}&seo_term=path-of-exile-2-currency&page_size=100"
       "&page={page}&sort=lowest_price&group=0&currency={devise}&country=FR&v=v2")


def get_json(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Origin": "https://www.g2g.com",
        "Referer": "https://www.g2g.com/",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def offres(tier):
    tout = []
    for page in range(1, 6):  # 500 offres max, largement suffisant
        res = get_json(API.format(platform=PLATFORM, tier=tier, page=page, devise=DEVISE))
        lot = res["payload"]["results"]
        tout += [o for o in lot if o.get("status") == "live" and o.get("available_qty", 0) > 0]
        if len(lot) < 100:
            break
        time.sleep(1)
    return tout


def resume(nom, tier, quand):
    lot = offres(tier)
    if not lot:
        raise RuntimeError(f"aucune offre pour {nom}")
    lot.sort(key=lambda o: o["converted_unit_price"])
    prix = [o["converted_unit_price"] for o in lot]
    return {
        "horodatage": quand,
        "monnaie": nom,
        "prix_min": round(prix[0], 6),
        "moyenne_top5": round(statistics.mean(prix[:5]), 6),
        "prix_median": round(statistics.median(prix), 6),
        "nb_vendeurs": len(lot),
        "stock_total": sum(o["available_qty"] for o in lot),
        "vendeur_min": lot[0].get("username", ""),
    }


def ecrire_js():
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    for l in lignes:
        for k in ("prix_min", "moyenne_top5", "prix_median"):
            l[k] = float(l[k])
        for k in ("nb_vendeurs", "stock_total"):
            l[k] = int(l[k])
    contenu = json.dumps({"devise": DEVISE, "maj": maintenant().isoformat(timespec="seconds"),
                          "lignes": lignes}, ensure_ascii=False, separators=(",", ":"))
    JS_PATH.write_text("// Généré par collect.py, ne pas modifier\nwindow.PRIX = " + contenu + ";\n",
                       encoding="utf-8")
    JSON_PATH.write_text(contenu, encoding="utf-8")


def log(msg):
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(f"{maintenant():%Y-%m-%d %H:%M:%S} {msg}\n")


def main():
    DATA.mkdir(exist_ok=True)
    quand = maintenant().isoformat(timespec="minutes")
    nouvelles, erreurs = [], []
    for nom, tier in MONNAIES.items():
        try:
            nouvelles.append(resume(nom, tier, quand))
        except Exception as e:  # une monnaie en échec ne bloque pas les autres
            erreurs.append(f"{nom}: {e}")
    if nouvelles:
        neuf = not CSV_PATH.exists()
        with CSV_PATH.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLONNES)
            if neuf:
                w.writeheader()
            w.writerows(nouvelles)
        ecrire_js()
    log(f"{len(nouvelles)} monnaie(s) relevée(s)" + (f" ; erreurs : {erreurs}" if erreurs else ""))
    for n in nouvelles:
        print(f"{n['monnaie']:12} min {n['prix_min']:.5f} {DEVISE}  top5 {n['moyenne_top5']:.5f}  "
              f"médiane {n['prix_median']:.5f}  ({n['nb_vendeurs']} vendeurs)")
    for e in erreurs:
        print("ERREUR", e, file=sys.stderr)
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
