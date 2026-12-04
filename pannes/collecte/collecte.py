#!/usr/bin/env python3
"""
Collecte des pannes d'électricité en cours (Hydro-Québec, données ouvertes).

Lancé aux 10 minutes par GitHub Actions (.github/workflows/pannes-collecte.yml).
À chaque exécution :
  1. lit le numéro de version du jeu de pannes (bisversion.json);
  2. si la version est nouvelle, télécharge la liste des pannes (bismarkers<version>.json);
  3. garde les pannes situées dans la zone des Laurentides (rectangle englobant + marge);
  4. ajoute les lignes au fichier du jour  <dossier>/instantanes/AAAA-MM-JJ.csv
     et une ligne au journal du mois     <dossier>/journal/AAAA-MM.csv

Le journal garde aussi les instantanés SANS panne dans la zone : c'est ce qui
permet ensuite d'estimer la fin des pannes et la couverture de la collecte.

Aucune dépendance externe (bibliothèque standard Python 3.9+).
Usage : python collecte.py --dossier <chemin du dossier de données>
Source : https://donnees.hydroquebec.com/explore/dataset/pannes-interruptions/
Santé Québec Laurentides, Direction de santé publique.
"""
import argparse, csv, json, os, sys, time, urllib.request
from datetime import datetime, timezone

BASE = os.environ.get("HQ_BASE", "https://pannes.hydroquebec.com/pannes/donnees/v3_0")
# Rectangle englobant des 93 municipalités de la RSS 15, avec une marge d'environ 5 km
BBOX = (-76.22, 45.40, -73.66, 47.82)  # lon_min, lat_min, lon_max, lat_max

CHAMPS = ["bis_version", "collecte_utc", "clients", "debut", "fin_prevue", "type",
          "longitude", "latitude", "statut", "code_cause", "id_mun_hq", "id_message"]
CHAMPS_JOURNAL = ["collecte_utc", "bis_version", "statut", "n_pannes_quebec", "n_pannes_zone", "clients_zone"]


def lire(url, essais=3):
    for i in range(essais):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SQL-DSP-pannes/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # réseau instable : on réessaie
            if i == essais - 1:
                raise
            time.sleep(5 * (i + 1))


def derniere_version(dossier):
    """Dernière version enregistrée avec succès dans le journal (fichiers les plus récents)."""
    jdir = os.path.join(dossier, "journal")
    if not os.path.isdir(jdir):
        return None
    for f in sorted(os.listdir(jdir), reverse=True):
        with open(os.path.join(jdir, f), newline="", encoding="utf-8") as fh:
            lignes = [l for l in csv.DictReader(fh) if l["statut"] == "ok"]
        if lignes:
            return lignes[-1]["bis_version"]
    return None


def ajouter(chemin, champs, lignes):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    neuf = not os.path.exists(chemin)
    with open(chemin, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=champs)
        if neuf:
            w.writeheader()
        w.writerows(lignes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dossier", required=True, help="dossier de données (branche donnees-pannes)")
    a = ap.parse_args()

    maintenant = datetime.now(timezone.utc)
    utc = maintenant.strftime("%Y-%m-%d %H:%M:%S")
    journal = os.path.join(a.dossier, "journal", maintenant.strftime("%Y-%m") + ".csv")

    try:
        version = str(lire(f"{BASE}/bisversion.json")).strip().strip('"')
    except Exception as e:
        ajouter(journal, CHAMPS_JOURNAL, [{"collecte_utc": utc, "bis_version": "", "statut": "erreur version",
                                           "n_pannes_quebec": "", "n_pannes_zone": "", "clients_zone": ""}])
        print("Erreur de lecture de la version :", e, file=sys.stderr)
        return 0  # on n'échoue pas le workflow : l'erreur est journalisée

    if version == derniere_version(a.dossier):
        print(f"Version {version} déjà enregistrée, rien à faire.")
        return 0

    try:
        data = lire(f"{BASE}/bismarkers{version}.json")
    except Exception as e:
        ajouter(journal, CHAMPS_JOURNAL, [{"collecte_utc": utc, "bis_version": version, "statut": "erreur pannes",
                                           "n_pannes_quebec": "", "n_pannes_zone": "", "clients_zone": ""}])
        print("Erreur de lecture des pannes :", e, file=sys.stderr)
        return 0

    pannes = data.get("pannes") or []
    lignes = []
    for p in pannes:
        p = list(p) + [None] * (10 - len(p))
        try:
            lon, lat = json.loads(p[4])[:2]
        except Exception:
            continue
        if not (BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]):
            continue
        lignes.append({"bis_version": version, "collecte_utc": utc, "clients": p[0], "debut": p[1],
                       "fin_prevue": p[2], "type": p[3], "longitude": round(float(lon), 6),
                       "latitude": round(float(lat), 6), "statut": p[5], "code_cause": p[7],
                       "id_mun_hq": p[8], "id_message": p[9]})

    # La version est un horodatage local AAAAMMJJhhmmss : le fichier du jour suit la date de la version
    jour = f"{version[:4]}-{version[4:6]}-{version[6:8]}" if len(version) >= 8 else maintenant.strftime("%Y-%m-%d")
    if lignes:
        ajouter(os.path.join(a.dossier, "instantanes", jour + ".csv"), CHAMPS, lignes)
    ajouter(journal, CHAMPS_JOURNAL, [{"collecte_utc": utc, "bis_version": version, "statut": "ok",
                                       "n_pannes_quebec": len(pannes), "n_pannes_zone": len(lignes),
                                       "clients_zone": sum(int(l["clients"] or 0) for l in lignes)}])
    print(f"Version {version} : {len(pannes)} pannes au Québec, {len(lignes)} dans la zone des Laurentides.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
