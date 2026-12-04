#!/usr/bin/env python3
"""
Reconstruction des pannes à partir des instantanés et production du fichier
de données de la carte (pannes/donnees/pannes_data.js).

Lancé chaque jour par GitHub Actions (.github/workflows/pannes-reconstruction.yml).

Étapes :
  1. lit l'amorce historique (archive hydro_qc, 7 mai au 3 déc. 2026, déjà reconstituée);
  2. lit les instantanés de la collecte DSP (branche donnees-pannes);
  3. regroupe les lignes en pannes distinctes (clé = heure de début + coordonnées);
  4. estime la fin : heure prévue de rétablissement du dernier instantané où la panne
     figure, bornée entre cet instantané et l'instantané suivant;
  5. rattache chaque panne à une municipalité de la RSS 15 (point dans polygone);
  6. écrit pannes_data.js (META + EV) lu par pannes_historique_laurentides.html.

Aucune dépendance externe (bibliothèque standard Python 3.9+).
Santé Québec Laurentides, Direction de santé publique.
"""
import argparse, csv, glob, json, os, statistics
from datetime import datetime, timedelta

T0 = datetime(2026, 5, 1)          # origine du temps dans la carte (heure locale)
DUREE_MAX_H = 24 * 14              # au-delà : panne aberrante, exclue
FMT = "%Y-%m-%d %H:%M:%S"

# Regroupement des codes de cause d'Hydro-Québec (0 = non précisée)
def cause_cat(code):
    try:
        n = int(str(code).strip())
    except (TypeError, ValueError):
        return 0
    if n in (11, 12, 13, 14, 15, 58, 70, 72, 73, 74, 79): return 1   # bris d'équipement
    if n == 51: return 2                                              # végétation
    if n in (31, 32, 33, 34, 41, 42, 43, 44, 54, 55, 56, 57): return 3  # accident ou incident
    if n in (21, 22, 24, 25, 26): return 4                            # conditions météo
    if n in (52, 53): return 5                                        # animaux
    return 0


def version_dt(v):
    return datetime.strptime(v[:14], "%Y%m%d%H%M%S")


def cle(debut, lon, lat):
    return f"{debut}|{round(float(lon), 5)}|{round(float(lat), 5)}"


# ---------- point dans polygone (sans dépendance) ----------
def anneaux(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    return geom["coordinates"]  # MultiPolygon


def dans_anneau(x, y, ring):
    dedans = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi:
            dedans = not dedans
        j = i
    return dedans


class Municipalites:
    def __init__(self, chemin):
        self.items = []
        for f in json.load(open(chemin, encoding="utf-8"))["features"]:
            polys = anneaux(f["geometry"])
            xs = [c[0] for p in polys for c in p[0]]
            ys = [c[1] for p in polys for c in p[0]]
            self.items.append((f["properties"]["MUS_CO_GEO"], (min(xs), min(ys), max(xs), max(ys)), polys))

    def code(self, x, y):
        for code, (x0, y0, x1, y1), polys in self.items:
            if x0 <= x <= x1 and y0 <= y <= y1:
                for p in polys:
                    if dans_anneau(x, y, p[0]) and not any(dans_anneau(x, y, h) for h in p[1:]):
                        return code
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--donnees", required=True, help="dossier de la branche donnees-pannes")
    ap.add_argument("--amorce", required=True, help="dossier contenant l'amorce hydro_qc")
    ap.add_argument("--municipalites", required=True, help="GeoJSON des municipalités (MUS_CO_GEO)")
    ap.add_argument("--sortie", required=True, help="chemin de pannes_data.js")
    a = ap.parse_args()

    muni = Municipalites(a.municipalites)

    # ----- instantanés de la collecte DSP -----
    versions = set()
    for f in glob.glob(os.path.join(a.donnees, "journal", "*.csv")):
        for l in csv.DictReader(open(f, newline="", encoding="utf-8")):
            if l["statut"] == "ok" and l["bis_version"]:
                versions.add(l["bis_version"])
    snaps = sorted(version_dt(v) for v in versions)

    ev = {}
    for f in sorted(glob.glob(os.path.join(a.donnees, "instantanes", "*.csv"))):
        for l in csv.DictReader(open(f, newline="", encoding="utf-8")):
            if l["type"] != "P" or not l["debut"]:
                continue
            k = cle(l["debut"], l["longitude"], l["latitude"])
            t = version_dt(l["bis_version"])
            c = int(l["clients"] or 0)
            e = ev.get(k)
            if e is None:
                e = ev[k] = {"debut": l["debut"], "lon": round(float(l["longitude"]), 5), "lat": round(float(l["latitude"]), 5),
                             "vus": {}, "cause": 0, "fin_prevue": None, "derniere": t}
            e["vus"][t] = c
            if t >= e["derniere"]:
                e["derniere"] = t
                e["fin_prevue"] = l["fin_prevue"] or None
                if cause_cat(l["code_cause"]):
                    e["cause"] = cause_cat(l["code_cause"])
            elif not e["cause"] and cause_cat(l["code_cause"]):
                e["cause"] = cause_cat(l["code_cause"])

    import bisect
    derniere_snap = snaps[-1] if snaps else None
    nouvelles = {}
    for k, e in ev.items():
        debut = datetime.strptime(e["debut"], FMT)
        lo = e["derniere"]
        i = bisect.bisect_right(snaps, lo)
        hi = snaps[i] if i < len(snaps) else None
        if lo == derniere_snap:
            fin = lo  # panne encore en cours au dernier instantané
        else:
            try:
                fin = datetime.strptime(e["fin_prevue"], FMT) if e["fin_prevue"] else None
            except ValueError:
                fin = None
            if fin is None:
                fin = lo + (hi - lo) / 2 if hi else lo
            fin = max(fin, lo)
            if hi and fin > hi:
                fin = hi
        duree = (fin - debut).total_seconds() / 3600
        if duree < 0 or duree > DUREE_MAX_H:
            continue
        code = muni.code(e["lon"], e["lat"])
        if code is None:
            continue
        cl = list(e["vus"].values())
        nouvelles[k] = [e["lon"], e["lat"], int((debut - T0).total_seconds() // 60), round(duree, 2),
                        max(cl), round(statistics.mean(cl), 1), e["cause"], code]

    # ----- amorce historique (hydro_qc) -----
    amorce = {}
    for l in csv.DictReader(open(os.path.join(a.amorce, "evenements_amorce_hydro_qc.csv"), newline="", encoding="utf-8")):
        if l["cle"] in nouvelles:
            continue  # panne encore active au début de la collecte DSP : la version DSP est plus complète
        debut = datetime.strptime(l["debut"], FMT)
        amorce[l["cle"]] = [float(l["longitude"]), float(l["latitude"]), int((debut - T0).total_seconds() // 60),
                            round(float(l["duree_h"]), 2), int(l["clients_max"]), round(float(l["clients_moy"]), 1),
                            int(l["cause"]), l["code_mun"]]
    couv_a = json.load(open(os.path.join(a.amorce, "couverture_amorce_hydro_qc.json"), encoding="utf-8"))
    snaps_a = sorted(version_dt(v) for v in couv_a["instantanes"])

    tous = sorted(set(snaps_a) | set(snaps))
    couv = {}
    for s in tous:
        d = s.strftime("%Y-%m-%d")
        couv[d] = couv.get(d, 0) + 1
    ecarts = [(b - a_).total_seconds() / 60 for a_, b in zip(tous, tous[1:])]
    ecarts_dsp = [(b - a_).total_seconds() / 60 for a_, b in zip(snaps, snaps[1:])]
    meta = {
        "t0": T0.strftime("%Y-%m-%dT%H:%M:%S"),
        "debut": tous[0].strftime("%Y-%m-%dT%H:%M"),
        "fin": tous[-1].strftime("%Y-%m-%dT%H:%M"),
        "n_inst": len(tous),
        "ecart_med_min": round(statistics.median(ecarts), 1) if ecarts else None,
        "amorce_fin": couv_a["fin"][:16],
        "n_inst_dsp": len(snaps),
        "ecart_med_dsp_min": round(statistics.median(ecarts_dsp), 1) if ecarts_dsp else None,
        "debut_dsp": snaps[0].strftime("%Y-%m-%dT%H:%M") if snaps else None,
        "maj": datetime.now().strftime("%Y-%m-%d"),
        "couv": couv,
    }
    evs = sorted(list(amorce.values()) + list(nouvelles.values()), key=lambda r: r[2])
    os.makedirs(os.path.dirname(os.path.abspath(a.sortie)), exist_ok=True)
    with open(a.sortie, "w", encoding="utf-8") as fh:
        fh.write("/* Données générées automatiquement par pannes/collecte/reconstruire.py. Ne pas modifier à la main. */\n")
        fh.write("/* EV : [lon, lat, debut (min depuis 2026-05-01 00:00 heure locale), duree_h, clients_max, clients_moyens, cause, code_mun] */\n")
        fh.write("var META=" + json.dumps(meta, separators=(",", ":")) + ";\n")
        fh.write("var EV=" + json.dumps(evs, separators=(",", ":")) + ";\n")
    print(f"{len(amorce)} pannes de l'amorce + {len(nouvelles)} pannes de la collecte DSP -> {a.sortie}")


if __name__ == "__main__":
    main()
