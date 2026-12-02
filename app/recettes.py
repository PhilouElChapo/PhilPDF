"""Recettes de l'assistant (0.9.120), partagees entre tous les postes Windows/Linux et les telephones Android.

Elles vivent dans le dossier PhilPDF synchronise : <PhilPDF>/assistant/recettes.json
  {"recettes": [{"nom", "consigne", "date"}], "supprimees": [{"nom", "date"}]}
Chaque appareil fusionne ce qu'il lit avec ce qu'il a : pour un meme nom, la date la plus recente gagne ; une
suppression plus recente que la recette l'emporte (et se propage). Sans dossier synchronise, les recettes restent
dans les reglages du poste (comme avant).
"""
import datetime
import json
import os

FICHIER = os.path.join("assistant", "recettes.json")


def maintenant():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def fusionner(*etats):
    """Fusion de plusieurs etats {"recettes", "supprimees"} : la plus recente gagne pour chaque nom."""
    rec, sup = {}, {}
    for e in etats:
        for r in (e or {}).get("recettes") or []:
            if r.get("nom") and (r["nom"] not in rec or (r.get("date") or "") > (rec[r["nom"]].get("date") or "")):
                rec[r["nom"]] = r
        for s in (e or {}).get("supprimees") or []:
            if s.get("nom") and (s["nom"] not in sup or (s.get("date") or "") > sup[s["nom"]]):
                sup[s["nom"]] = s.get("date") or ""
    gardees = [r for n, r in rec.items() if n not in sup or (r.get("date") or "") > sup[n]]
    gardees.sort(key=lambda r: r.get("date") or "", reverse=True)
    return {"recettes": gardees[:50], "supprimees": [{"nom": n, "date": d} for n, d in sup.items()
                                                     if not any(r["nom"] == n for r in gardees)]}


def _chemin(params):
    try:
        from .bibliotheque import dossier_philpdf_drive
        d = dossier_philpdf_drive(params)
    except Exception:                                          # noqa: BLE001
        d = None
    return os.path.join(d, FICHIER) if d else None


def _local(params):
    """Recettes gardees dans les reglages (0.9.118 et 0.9.119 : sans date, on leur en donne une ancienne)."""
    e = params.get("assistant_recettes_etat")
    if isinstance(e, dict):
        return e
    anciennes = params.get("assistant_recettes") or []
    return {"recettes": [dict(r, date=r.get("date") or "2026-12-02T00:00:00+00:00") for r in anciennes if r.get("nom")],
            "supprimees": []}


def lire(params):
    """Etat fusionne (dossier synchronise + reglages du poste)."""
    e = _local(params)
    c = _chemin(params)
    if c and os.path.isfile(c):
        try:
            with open(c, encoding="utf-8") as f:
                e = fusionner(e, json.load(f))
        except (OSError, ValueError):
            pass
    return fusionner(e)


def ecrire(params, etat):
    etat = fusionner(etat)
    params["assistant_recettes_etat"] = etat
    params["assistant_recettes"] = [{"nom": r["nom"], "consigne": r["consigne"]} for r in etat["recettes"]]
    params.enregistrer()
    c = _chemin(params)
    if c:
        try:
            os.makedirs(os.path.dirname(c), exist_ok=True)
            if os.path.isfile(c):                              # ce qu'un autre appareil a pu deposer entre-temps
                with open(c, encoding="utf-8") as f:
                    etat = fusionner(etat, json.load(f))
            tmp = c + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(etat, f, ensure_ascii=False, indent=1)
            os.replace(tmp, c)
        except (OSError, ValueError):
            pass
    return etat


def liste(params):
    return lire(params)["recettes"]


def ajouter(params, nom, consigne):
    e = lire(params)
    e["recettes"] = [r for r in e["recettes"] if r["nom"] != nom] + [{"nom": nom, "consigne": consigne, "date": maintenant()}]
    e["supprimees"] = [s for s in e["supprimees"] if s["nom"] != nom]
    return ecrire(params, e)


def supprimer(params, nom):
    e = lire(params)
    e["recettes"] = [r for r in e["recettes"] if r["nom"] != nom]
    e["supprimees"] = [s for s in e["supprimees"] if s["nom"] != nom] + [{"nom": nom, "date": maintenant()}]
    return ecrire(params, e)
