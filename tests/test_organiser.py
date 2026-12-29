"""Fractionner, parapher, signets et cote a cote."""

import os, sys, tempfile
racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, racine)
os.environ["PHILPDF_LANGUE"] = "fr"
os.environ["APPDATA"] = tempfile.mkdtemp()
os.environ["HOME"] = os.environ["APPDATA"]
import pymupdf as fitz

ok_total, n_total = 0, 0


def verif(cond, texte):
    global ok_total, n_total
    n_total += 1
    ok_total += bool(cond)
    print("OK   " if cond else "ECHEC", texte)


from moteur import fractionner as F, paraphe as P

d = fitz.open()
for i in range(12):
    d.new_page().insert_text((72, 100), f"Page {i + 1}", fontsize=30)
d.set_toc([[1, "Introduction", 1], [1, "Chapitre : un/deux", 4], [2, "Sous-partie", 5], [1, "Annexes", 9]])
plan = F.plan(d, "Contrat", "nombre", 5)
verif([len(p) for _n, p in plan] == [5, 5, 2] and plan[0][0] == "Contrat - partie 1.pdf", "toutes les 5 pages")
plan = F.plan(d, "Contrat", "plages", "1-3, 4-10, 11-")
verif([p[0] for _n, p in plan] == [0, 3, 10] and plan[2][1][-1] == 11, "plages, dont une ouverte (11-)")
try:
    F.plan(d, "Contrat", "plages", "9-4")
    verif(False, "plage a l'envers refusee")
except ValueError:
    verif(True, "plage a l'envers refusee")
plan = F.plan(d, "Contrat", "signets", 1)
verif([n for n, _p in plan] == ["1 - Introduction.pdf", "2 - Chapitre un-deux.pdf", "3 - Annexes.pdf"],
      "un fichier par signet, noms sans caracteres interdits")
dos = tempfile.mkdtemp()
faits = F.ecrire(d, dos, plan)
verif(fitz.open(faits[1]).get_toc() == [[1, "Chapitre : un/deux", 1], [2, "Sous-partie", 2]],
      "les signets suivent dans chaque partie")
faits2 = F.ecrire(d, dos, plan)
verif(faits2[0].endswith("Introduction (2).pdf"), "fichier existant garde, le nouveau en (2)")
import numpy as np
lourd = fitz.open()
for i in range(6):
    pl = lourd.new_page()
    bruit = np.random.default_rng(i).integers(0, 255, (300, 300, 3), dtype=np.uint8)
    pl.insert_image(pl.rect, pixmap=fitz.Pixmap(fitz.csRGB, 300, 300, bruit.tobytes(), False))
plan = F.plan(lourd, "Photos", "taille", 0.6)
tailles = [F._poids(lourd, p) for _n, p in plan]
verif(len(plan) > 1 and max(tailles) <= 0.6 * 1048576 and sum(len(p) for _n, p in plan) == 6,
      "par taille : chaque fichier sous le maximum, aucune page perdue")

pdf = P.initiales_pdf("J.-P. D.", "TiIt", souligne=True)
verif(fitz.open("pdf", pdf)[0].get_text().strip() == "J.-P. D.", "initiales ecrites dans la police")
n = P.parapher(d, pdf, P.pages_choisies(len(d), "sauf_derniere"))
verif(n == 11 and len(list(d[0].annots())) == 1 and not list(d[11].annots()), "paraphe sur toutes sauf la derniere")
pg = d[0]
r = list(pg.annots())[0].rect
verif(r.x1 > pg.rect.width - 60 and r.y1 > pg.rect.height - 60, "paraphe en bas a droite")

from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ecran_essai  # noqa: F401  (ecran virtuel 1920 x 1080)
app = QApplication([])
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
import app.bienvenue as BV
BV.DialogueBienvenue.exec = lambda self: QDialog.Rejected
from app.fenetre import Fenetre
Fenetre.verifier_maj = lambda self, silencieux: None      # pas de mise a jour pendant l'essai
src = os.path.join(tempfile.mkdtemp(), "toc.pdf")
e = fitz.open()
for i in range(6):
    e.new_page().insert_text((72, 100), f"Page {i + 1}")
e.set_toc([[1, "Un", 1], [1, "Deux", 4]])
e.save(src)
src2 = os.path.join(os.path.dirname(src), "autre.pdf")
fitz.open(src).save(src2)
w = Fenetre()
w.resize(1400, 900)
w.show()
w.ouvrir(src)
w.ouvrir(src2)
app.processEvents()
a, b = w.documents()
verif(a.b_onglet_signets.text() == "Signets · 2" and a.pile_gauche.currentIndex() == 0,
      "volet gauche : s'ouvre sur les pages, l'onglet Signets montre leur nombre")
a.montrer_signets(True)
verif(a.arbre_signets.topLevelItemCount() == 2, "arbre des signets")
a._aller_signet(a.arbre_signets.topLevelItem(1))
verif(a.page_courante() == 3, "clic sur un signet : va a sa page")
import app.signets_doc as SD
SD.DialogueSignet.exec = lambda self: 1          # fenetre du signet : acceptee telle que proposee
a.ajouter_signet()
verif(len(a.doc.get_toc()) == 3 and a.modifie, "signet ajoute sur la page affichee (fenetre nom et page)")
a.annuler()
verif(len(a.doc.get_toc()) == 2, "Ctrl+Z retire le signet")
# modifier les signets : renommer, sous-signet, mettre sur la page affichee, reordonner, supprimer
a.montrer_signets(True)
_val = SD.DialogueSignet.valeurs
SD.DialogueSignet.valeurs = lambda self: ("Introduction", 2)
a.modifier_signet(a.arbre_signets.topLevelItem(0))
SD.DialogueSignet.valeurs = _val
verif(a.doc.get_toc()[0][1:3] == ["Introduction", 2], "signet renommé et mis page 2 (fenetre)")
a.ajouter_signet(a.arbre_signets.topLevelItem(0))
t = a.doc.get_toc()
verif(len(t) == 3 and t[1][0] == 2, "sous-signet ajouté sous le premier")
a.aller_a(4)
a._signet_ici(a.arbre_signets.topLevelItem(1))
verif(a.doc.get_toc()[2][2] == a.page_courante() + 1 != 4, "signet mis sur la page affichée")
r = a.arbre_signets.invisibleRootItem()
deux = r.takeChild(1)
r.insertChild(0, deux)
a._signets_deplaces()
verif(a.doc.get_toc()[0][1] == "Deux", "signets réordonnés")
a.supprimer_signet(a.arbre_signets.topLevelItem(1))
verif([x[1] for x in a.doc.get_toc()] == ["Deux"], "signet supprimé avec ses sous-signets")
for _ in range(5):
    a.annuler()  # modifier, sous-signet, signet ici, reordonner, supprimer
verif([x[1] for x in a.doc.get_toc()] == ["Un", "Deux"], "Ctrl+Z défait chaque changement de signet")
a.basculer_vignettes()
verif(not a.gauche.isVisible(), "volet gauche masquable (pages et signets)")
a.basculer_vignettes()
w.afficher_a_cote(a)
app.processEvents()
verif(w.doc_droite is a and w.onglets.currentWidget() is b and len(w.documents()) == 2, "cote a cote")
a.changer_zoom(0.5)
b.changer_zoom(1.5)
verif(a.zoom == 0.5 and b.zoom == 1.5, "chacun son zoom")
a.zone.setFocus()
app.processEvents()
verif(w.doc_courant() is a, "le fichier clique devient le document courant")
w.fermer_cote_a_cote()
verif(w.doc_droite is None and w.onglets.indexOf(a) >= 2, "fin du cote a cote : retour dans les onglets")

print()
print(f"{ok_total}/{n_total} vérifications d'organisation réussies")
sys.stdout.flush()
# sortie directe : la fermeture de Qt plante parfois sous Windows apres les essais (code 1 alors que tout est bon)
_code = 0 if ok_total == n_total else 1
if sys.platform == "win32":
    # meme os._exit decharge les bibliotheques (Qt peut planter la) : on termine le processus sans rien decharger
    import ctypes
    ctypes.windll.kernel32.TerminateProcess(ctypes.windll.kernel32.GetCurrentProcess(), _code)
os._exit(_code)
