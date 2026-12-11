"""Mise a jour : les restes dans le dossier temporaire (programme decompresse, paquet telecharge) sont effaces ;
rien d'autre n'est touche."""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
racine = tempfile.mkdtemp()
tempfile.tempdir = racine                       # dossier temporaire de l'essai
from app import mise_a_jour as M

ok = True


def verifie(c, quoi):
    global ok
    print(("OK  " if c else "ECHEC ") + quoi)
    ok = ok and c


def dossier(nom, fichiers, age_s):
    d = os.path.join(racine, nom)
    os.makedirs(d)
    for f in fichiers:
        p = os.path.join(d, f)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(b"x" * 1000)
    t = time.time() - age_s
    os.utime(d, (t, t))
    return d


vieux = 2 * 3600
reste = dossier("tmpjns17bud", ["PhilPDF.exe", "maj_philpdf.bat", "_internal/a.dll", "portable.txt"], vieux)
paquet = dossier("tmp4jn7dqni", ["PhilPDF_portable.zip"], vieux)
recent = dossier("tmpq44mt2wi", ["PhilPDF.exe", "maj_philpdf.bat", "_internal/a.dll"], 60)          # en cours
autre = dossier("tmpautre", ["PhilPDF.exe", "notes.txt"], vieux)                                    # pas a nous
envoi_vieux = dossier("philpdf-envoi-abc", ["doc.pdf"], 5 * 86400)
envoi_recent = dossier("philpdf-envoi-def", ["doc.pdf"], 3600)
etranger = dossier("tmpxyz", ["photo.jpg"], vieux)
n, octets = M.nettoyer_temporaires()
verifie(not os.path.exists(reste) and not os.path.exists(paquet), "restes de mise à jour effacés (programme, paquet)")
verifie(os.path.exists(recent), "mise à jour en cours (moins d'une demi-heure) : gardée")
verifie(os.path.exists(autre) and os.path.exists(etranger), "dossiers temporaires d'autres logiciels : jamais touchés")
verifie(not os.path.exists(envoi_vieux) and os.path.exists(envoi_recent), "dossiers PhilPDF de plus de 3 jours effacés, récents gardés")
verifie(n == 3 and octets >= 4000, f"compte rendu ({n} dossiers, {octets} octets)")
verifie(M._dans_temp(os.path.join(racine, "x")) and not M._dans_temp(racine) and not M._dans_temp("/home"),
        "paquet effacé seulement s'il est dans le dossier temporaire (pas le dossier synchronisé)")
print("RESULTAT :", "OK" if ok else "ECHEC")
sys.exit(0 if ok else 1)
