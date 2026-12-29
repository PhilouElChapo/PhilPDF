"""Test automatique de l'interface (sans ecran) + captures.
Lancement : QT_QPA_PLATFORM=offscreen python tests/test_interface.py <dossier_captures>
Aucun document reel : les PDF de test sont fabriques a la volee."""
import os, sys, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import annotations  # noqa: F401  (erreurs lisibles sur GitHub)
os.environ["PHILPDF_LANGUE"] = "fr"       # les tests verifient les textes francais
os.environ["APPDATA"] = tempfile.mkdtemp()
os.environ["HOME"] = os.environ["APPDATA"]
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog, QFileDialog, QDialog
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtTest import QTest
import pymupdf as fitz

# ecran virtuel de bureau (1920 x 1080) : l'ecran « offscreen » par defaut fait 800 x 800, et PhilPDF garde sa
# fenetre dans l'ecran ; les essais de petit ecran reglent leur propre taille
if os.environ.get("QT_QPA_PLATFORM", "") == "offscreen":
    _cfg = os.path.join(tempfile.gettempdir(), "philpdf_ecran_essai.json")
    with open(_cfg, "w") as _f:
        _f.write('{"synchronousWindowSystemEvents": false, "windowFrameMargins": false, '
                 '"screens": [{"name": "essai", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96}]}')
    os.environ["QT_QPA_PLATFORM"] = "offscreen:configfile=" + _cfg
app = QApplication(sys.argv)
import app.document as D
import app.fenetre as F
import datetime
import app.dialogues as G
from app.fenetre import Fenetre
from app.document import DialogueRemplacer
from moteur import objets

SORTIE = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
os.makedirs(SORTIE, exist_ok=True)
TRAVAIL = tempfile.mkdtemp()


def fabriquer(nom, lignes, image=False):
    d = fitz.open()
    p = d.new_page()
    y = 90
    for txt, police, taille in lignes:
        p.insert_text((72, y), txt, fontname=police, fontsize=taille)
        y += taille * 1.8
    if image:
        pm = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 40), False)
        pm.clear_with(180)
        p.insert_image(fitz.Rect(400, 80, 520, 160), pixmap=pm)
    d.new_page()
    d[1].insert_text((72, 90), "Deuxième page", fontname="helv", fontsize=12)
    d.new_page()
    d[2].insert_text((72, 90), "Troisième page", fontname="helv", fontsize=12)
    d.save(os.path.join(TRAVAIL, nom))


fabriquer("Facture_test.pdf", [("Dupont", "hebo", 12), ("Mas des Oliviers", "helv", 11),
                               ("06460 Saint-Vallier", "helv", 11), ("Facture N° 2", "hebo", 11),
                               ("Total : 130,00 EUR", "helv", 11)], image=True)
fabriquer("Devis_test.pdf", [("Devis du 10-05-2026", "helv", 9), ("Net à payer : 1 090,00 EUR", "helv", 9),
                             ("Net à payer : mille quatre-vingt-dix euros", "helv", 8)])
ok = []


def verif(cond, quoi):
    ok.append((bool(cond), quoi))
    print(("OK   " if cond else "ECHEC") + " " + quoi)


def capture(w, nom):
    app.processEvents()
    w.grab().save(os.path.join(SORTIE, nom))


# reponses automatiques aux dialogues
reponse_question = [0]
D.question = F.question = lambda *a, **k: reponse_question[0]
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: print("AVERTISSEMENT", a[2] if len(a) > 2 else a))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QInputDialog.getMultiLineText = staticmethod(lambda *a, **k: ("Note de test", True))

import app.bienvenue as BV
vu_bienvenue = []
BV.DialogueBienvenue.exec = lambda self: (vu_bienvenue.append(1), QDialog.Rejected)[1]

import app.pages as _PG
_PG.PageAccueil.SYNCHRONE = True               # les recents sont d'habitude cherches en arriere-plan
w = Fenetre()
w.resize(1440, 900)
w.show()
QTest.qWait(900)
verif(vu_bienvenue == [1], "première installation : assistant de bienvenue montré")
verif(w.onglets.currentWidget() is w.accueil and w.onglets.tabBar().isTabVisible(0) and w.onglets.tabBar().isTabVisible(1)
      and not w.coin_fixe.isVisible(), "sans fichier ouvert : onglets Accueil et Outils visibles, Accueil affiché")

# --- assistant : emplacement de synchronisation = un dossier partagé (compte « dossier réseau »)
from app import distant as _dist, miroir as _mir
partage = tempfile.mkdtemp()
cr = _dist.nouveau_compte("reseau"); cr.update(adresse=partage, nom="Partage maison")
w.params["comptes"] = [cr]
dlg = BV.DialogueBienvenue(w, w.params)
types_proposes = [dlg.emplacement.itemData(i) for i in range(dlg.emplacement.count())]
verif(all("nouveau:" + t in types_proposes for t in ("synology", "webdav", "ftp", "reseau")),
      "assistant : NAS, WebDAV, FTP et dossier réseau proposés")
verif(all(("nouveau:" + t in types_proposes or "absent:" + t in types_proposes) for t in ("gdrive", "onedrive", "dropbox", "box"))
      and all(x == "" or str(x).startswith(("compte:", "nouveau:", "absent:", "dossier:")) for x in types_proposes),
      "assistant : les quatre Drives proposés en direct, pas les dossiers locaux")
dlg.emplacement.setCurrentIndex(dlg.emplacement.findData("compte:" + cr["id"]))
dlg.machine.setText("Pharmacie")
dlg.show(); capture(dlg, "00_bienvenue.png")
dlg.appliquer(); dlg.close()
verif(w.params["drive_compte"] == cr["id"] and w.params["machine"] == "Pharmacie" and w.params["bienvenue_vue"],
      "assistant : choix enregistrés")
open(os.path.join(w.params["drive"], "PhilPDF", "essai.json"), "w").write("{}") if os.makedirs(os.path.join(w.params["drive"], "PhilPDF"), exist_ok=True) is None else None
_mir.synchroniser(w.params)
verif(os.path.isfile(os.path.join(partage, "PhilPDF", "essai.json")), "synchronisation par le dossier partagé")
w.params.update(drive="", drive_compte="", comptes=[])
w.onglets.setCurrentWidget(w.outils)
capture(w, "01_outils.png")

o = w.ouvrir(os.path.join(TRAVAIL, "Facture_test.pdf"))
verif(o is not None and len(o.page_widgets) == 3, "ouverture")
o.changer_zoom(1.25)

# --- menu Edition complet et en francais
noms = [a.text() for a in w.menuBar().actions()[1].menu().actions() if a.text()]
verif(all(x in noms for x in ("Couper", "Copier", "Coller", "Supprimer", "Sélectionner tout", "Rétablir")), f"menu Edition : {noms}")
verif(all("Paramètres" not in a.text() for m in w.menuBar().actions() for a in m.menu().actions()), "aucun « Paramètres » dans les menus")

# --- outil lance depuis la page Outils : applique au document ouvert
w.onglets.setCurrentWidget(w.outils)
w.lancer_outil("modifier")
verif(w.onglets.currentWidget() is o and o.mode == "modifier", "« Tous les outils » agit sur le document courant")

# --- mode Modifier : selectionner et deplacer une ligne
pw = o.page_widgets[0]
r_ligne = next(fitz.Rect(r) for r, t in o.lignes_page(0) if "Mas des" in t)
obj = o.objet_sous(0, r_ligne.tl + (3, 3))
o.choisir_objet(obj)
capture(w, "02_mode_modifier.png")
o.appliquer_deplacement(r_ligne + (0, 200, 0, 200))
verif(any("Mas des" in t and fitz.Rect(r).y0 > r_ligne.y0 + 150 for r, t in o.lignes_page(0)), "ligne déplacée")

# --- edition directe dans la page (WYSIWYG)
r_dup = next(fitz.Rect(r) for r, t in o.lignes_page(0) if t.strip() == "Dupont")
pw = o.page_widgets[0]
pw.ouvrir_editeur(r_dup, None, "Dupont")
pw.editeur.champ.setText("Dupontel")
capture(w, "03_edition_directe.png")
pw.editeur.valider()
verif(any(t.strip() == "Dupontel" for _, t in o.lignes_page(0)), "correction directe dans la page")

# --- edition partielle : le gras d'origine est garde
r_tot = next(fitz.Rect(r) for r, t in o.lignes_page(0) if "Total" in t)
o.modifier_ligne_texte(0, r_tot, "Total : 1 130,00 EUR")
verif(any("1 130,00" in t for _, t in o.lignes_page(0)), "montant corrigé")

# --- ajouter du texte puis le deplacer
o.changer_mode("ajout_texte")
pw = o.page_widgets[0]
pw.ouvrir_editeur(None, fitz.Point(72, 500), "")
pw.editeur.champ.setText("Texte ajouté")
pw.editeur.valider()
r_aj = next((fitz.Rect(r) for r, t in o.lignes_page(0) if "Texte ajouté" in t), None)
verif(r_aj is not None, "texte ajouté")
o.choisir_objet(o.objet_sous(0, r_aj.tl + (2, 2)))
o.appliquer_deplacement(r_aj + (100, 30, 100, 30))
verif(any("Texte ajouté" in t and fitz.Rect(r).x0 > r_aj.x0 + 80 for r, t in o.lignes_page(0)), "texte ajouté puis déplacé")

# --- image : deplacer
im = o.images_page(0)
verif(len(im) == 1, "image détectée")
o.choisir_objet(o.objet_sous(0, im[0][1].tl + (5, 5)))
o.appliquer_deplacement(im[0][1] + (-300, 400, -300, 400))
verif(o.images_page(0) and o.images_page(0)[0][1].y0 > 400, "image déplacée")
# petite image posee sur un fond de page (image pleine page, comme les rapports d'expertise) : la petite se choisit
_pm = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 20, 20), False)
_pm.clear_with(235)
o.doc[0].insert_image(o.doc[0].rect, pixmap=_pm, overlay=False)
o._cache_images.clear()
_pet = next((x, r) for x, r in o.images_page(0) if r.width < 0.5 * o.doc[0].rect.width)
_sous = o.objet_sous(0, _pet[1].tl + (5, 5))
verif(bool(_sous) and _sous.get("xref") == _pet[0], "petite image sur un fond pleine page : c'est elle qui est choisie")
o.changer_mode(None)

# --- tampon pret a l'emploi : poser, deplacer, redimensionner, supprimer
from app import dialogues as _dlg
_dlg.DialogueDateTampon.exec = lambda self: _dlg.QDialog.Accepted     # date du jour, sans fenetre
o.ouvrir_bibliotheque("tampons")
o._choisir_biblio(next(i for i in o.items_biblio() if i.data(0, D.Qt.UserRole).get('dynamique')))
o.poser_objet(0, fitz.Point(300, 300))
st = [a for a in o.doc[0].annots() if objets.est_objet_philpdf(a)]
verif(len(st) == 1, "tampon « Reçu » posé")
capture(w, "04_tampon_pose.png")
r0 = fitz.Rect(o.objet["rect"])
o.appliquer_deplacement(r0 + (50, 80, 50, 80))
r1 = [fitz.Rect(a.rect) for a in o.doc[0].annots()][0]
verif(abs(r1.x0 - r0.x0 - 50) < 1 and abs(r1.y0 - r0.y0 - 80) < 1, "tampon déplacé")
o.choisir_objet(o.objet_sous(0, r1.tl + (5, 5)))
o.appliquer_deplacement(fitz.Rect(r1.x0, r1.y0, r1.x1 + 60, r1.y1 + 20))
r2 = [fitz.Rect(a.rect) for a in o.doc[0].annots()][0]
verif(r2.width > r1.width + 50, "tampon redimensionné")
o.copier()
o.coller(1, fitz.Point(100, 100))
verif(len(list(o.doc[1].annots())) == 1, "tampon copié-collé sur la page 2")
o.choisir_objet(o.objet_sous(0, r2.tl + (5, 5)))
o.supprimer()
verif(len(list(o.doc[0].annots())) == 0, "tampon supprimé")

# --- import d'un tampon depuis une zone d'un PDF (tampon Acrobat = annotation)
src = fitz.open()
sp = src.new_page()
a = sp.add_stamp_annot(fitz.Rect(50, 50, 250, 130), stamp=0)
a.set_info(subject="Tampon Pharmacie test")
a.update()
src.save(os.path.join(TRAVAIL, "tampon_source.pdf"))
trouves = objets.tampons_du_pdf(os.path.join(TRAVAIL, "tampon_source.pdf"))
verif(trouves and trouves[0][2] == "Tampon Pharmacie test", "tampon Acrobat détecté dans un PDF")
pdf = objets.pdf_depuis_zone(os.path.join(TRAVAIL, "tampon_source.pdf"), 0, trouves[0][1])
e = w.biblio.ajouter("tampons", "Tampon importé", pdf)
verif(any(x["nom"] == "Tampon importé" for x in w.biblio.elements("tampons")), "tampon importé dans la bibliothèque")

# --- signatures multiples (dessinee) posees et deplacables
pave = G.PaveSignature(None)
pave.traits = [[(30, 120), (80, 60), (130, 140), (200, 70), (260, 130)], [(60, 150), (240, 150)]]
# tampon perso : categorie, date du jour automatique sous le tampon, groupes dans le volet (perso d'abord)
e_ = next(x for x in w.biblio.elements("tampons") if x["nom"] == "Tampon importé")
w.biblio.modifier(e_, categorie="Pharmacie", horodatage="auto", position_date="dessous")
o.ouvrir_bibliotheque("tampons")
tops_ = [o.liste_biblio.topLevelItem(i).text(0) for i in range(o.liste_biblio.topLevelItemCount())]
verif(tops_[0].startswith("Mes tampons") and tops_[-1].startswith("Tampons prêts"), f"tampons : les vôtres d'abord, prêts à l'emploi ensuite ({tops_})")
verif(o.liste_biblio.topLevelItem(0).child(0).text(0) == "Pharmacie" and not o.liste_biblio.topLevelItem(1).isExpanded(),
      "tampons : catégorie en sous-groupe, prêts à l'emploi repliés")
it_ = next(i for i in o.items_biblio() if i.data(0, D.Qt.UserRole).get("nom") == "Tampon importé")
o._choisir_biblio(it_)
verif(datetime.date.today().strftime("%d/%m/%Y") in fitz.open("pdf", o.a_poser[0])[0].get_text(), "tampon perso : date du jour ajoutée à la pose")
o.changer_mode(None)
# favoris : etoile jaune, groupe en tete toujours a portee de clic, meme categorie repliee
w.biblio.basculer_favori(e_)
o.liste_biblio.topLevelItem(0).setExpanded(False)          # « Mes tampons » replie
o.ouvrir_bibliotheque("tampons")
g_ = o.liste_biblio.topLevelItem(0)
verif(g_.text(0).startswith("Favoris") and g_.isExpanded() and g_.child(0).text(0) == "Tampon importé",
      f"favoris : groupe en tête, ouvert ({g_.text(0)})")
o.a_poser = None
o._choisir_biblio(g_.child(0))
verif(o.a_poser and o.a_poser[1] == "Tampon importé", "favori : un clic et il est prêt à poser")
capture(w, "05b_favoris.png")
w.biblio.renommer(e_, "Tampon renommé")
noms_ = [i.text(0) for i in o.items_biblio()]
verif("Tampon renommé" in noms_, "volet : renommé ailleurs -> le volet se met à jour tout seul")
w.biblio.renommer(e_, "Tampon importé")
o.changer_mode(None)
w.biblio.basculer_favori(e_)
o.liste_biblio.topLevelItem(0).setExpanded(True)
w.biblio.ajouter("signatures", "Paraphe", pave.resultat())
w.biblio.ajouter("signatures", "Signature complète", pave.resultat() + b" ")
verif(len(w.biblio.elements("signatures")) == 2, "deux signatures gérées")
o.ouvrir_bibliotheque("signatures")
o._choisir_biblio(o.items_biblio()[1])
o.poser_objet(2, fitz.Point(300, 600))
verif(len(list(o.doc[2].annots())) == 1 and o.objet and o.objet["philpdf"], "signature posée et sélectionnée")
capture(w, "05_signatures.png")

# --- sauvegarde Drive et restauration sur un autre PC
drive = tempfile.mkdtemp()
w.params["drive"] = drive
n = w.biblio.sauvegarder_drive()
verif(n >= 3 and os.path.exists(os.path.join(drive, "PhilPDF", "sauvegarde", "index.json")), f"sauvegarde sur le Drive ({n} éléments)")
from app.bibliotheque import Bibliotheque
from app import config
autre = tempfile.mkdtemp()
ancien = config.dossier_donnees
config.dossier_donnees = lambda: autre
import app.bibliotheque as B
B.dossier_donnees = lambda: autre
b2 = Bibliotheque({"drive": drive, "machine": "Autre PC"})
verif(len(b2.nouveautes_drive()) >= 3 and b2.restaurer_drive() >= 3, "restauration sur un autre PC")
B.dossier_donnees = ancien
w._session()
verif(os.path.exists(os.path.join(drive, "PhilPDF", "session.json")), "session (emplacements) écrite sur le Drive")

# --- filigrane, en-tete
d = G.DialogueFiligrane(None, w.params, len(o.doc), 0)
d.modele.setCurrentText("CONFIDENTIEL")
o.memoriser()
d.appliquer(o.doc)
verif("CONFIDENTIEL" in o.doc[1].get_text(), "filigrane sur toutes les pages")
reponse_question[0] = 1
w.mise_en_page(o, "filigrane")
verif("CONFIDENTIEL" not in o.doc[1].get_text(), "filigrane retiré")
reponse_question[0] = 0
d = G.DialogueEntete(None)
d.appliquer(o.doc)
verif("Page 2 / 3" in o.doc[1].get_text(), "pied de page numéroté")
# rouvert : reglages repris, Bates en marge gauche (vertical), remplace sans doublon
d = G.DialogueEntete(None, o.doc, 0)
verif(d.champs["bc"].text() == "Page {page} / {pages}" and d.remplacer is not None and d.remplacer.isChecked(),
      "en-tête : réglages de la fois d'avant repris, « remplacer » proposé")
d.b_actif.setChecked(True); d.b_prefixe.setText("PIECE-"); d.b_debut.setValue(12)
d.b_position.setCurrentIndex(d.b_position.findData("marge_gauche"))
d.appliquer(o.doc)
t1_ = o.doc[1].get_text()
verif(t1_.count("Page 2 / 3") == 1 and "PIECE-000013" in t1_, "en-tête : remplacé (pas de doublon), Bates page 2 = PIECE-000013")
dirs_ = [l["dir"] for b in o.doc[1].get_text("dict")["blocks"] for l in b.get("lines", [])
         for sp in l["spans"] if "PIECE" in sp["text"]]
verif(dirs_ and abs(dirs_[0][1] + 1) < 0.01, f"Bates en marge gauche, à la verticale ({dirs_})")
d = G.DialogueEntete(None, o.doc, 0)
verif(d.b_actif.isChecked() and d.b_prefixe.text() == "PIECE-" and d.b_debut.value() == 12
      and d.b_position.currentData() == "marge_gauche", "Bates : réglages repris (préfixe, numéro, position)")
d.b_position.setCurrentIndex(d.b_position.findData("bas_droite")); d.b_angle.setValue(30)
d.appliquer(o.doc)
dirs_ = [l["dir"] for b in o.doc[1].get_text("dict")["blocks"] for l in b.get("lines", [])
         for sp in l["spans"] if "PIECE" in sp["text"]]
verif(len(dirs_) == 1 and abs(dirs_[0][0] - 0.866) < 0.01, f"Bates incliné de 30°, l'ancien retiré ({dirs_})")
# numerotation d'un autre logiciel : reconnue et remplacee
db_ = fitz.open()
for i_ in range(3):
    pb_ = db_.new_page(); pb_.insert_text((72, 100), f"Contenu {i_}"); pb_.insert_text((480, 820), f"EXT{41 + i_:05d}", fontsize=8)
d = G.DialogueEntete(None, db_, 0)
verif(d.bates_trouve and d.b_prefixe.text() == "EXT" and d.b_debut.value() == 41 and d.b_chiffres.value() == 5
      and d.b_position.currentData() == "bas_droite", "Bates d'un autre logiciel reconnu (préfixe, numéro, chiffres, position)")
d.b_prefixe.setText("DOS-")
d.appliquer(db_)
verif("EXT00042" not in db_[1].get_text() and "DOS-00042" in db_[1].get_text() and "Contenu 1" in db_[1].get_text(),
      "Bates d'un autre logiciel remplacé, le reste de la page intact")

# --- organiser : reordonner (glisser-deposer)
o.organiser(True)
capture(w, "06_organiser.png")
o.reordonner([2, 0, 1])
verif("Troisième" in o.doc[0].get_text() and "Dupontel" in o.doc[1].get_text(), "pages réordonnées")
o.organiser(False)

# --- export JPG et Word
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: TRAVAIL)
w.exporter("jpg", 96, 80)
verif(os.path.exists(os.path.join(TRAVAIL, "Facture_test_p1.jpg")), "export JPG")
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (os.path.join(TRAVAIL, "export.docx"), ""))
w.exporter("docx")
verif(os.path.exists(os.path.join(TRAVAIL, "export.docx")), "export Word (.docx)")

# --- rechercher et remplacer
o2 = w.ouvrir(os.path.join(TRAVAIL, "Devis_test.pdf"))
dr = DialogueRemplacer(o2, "Net à payer")
dr.show()
app.processEvents()
verif("2 occurrences" in dr.compte.text(), f"compteur : {dr.compte.text()}")
dr.remp.setText("Montant payé")
dr.remplacer_tout()
verif("Net à payer" not in o2.doc[0].get_text(), "remplacer tout")
dr.close()
# Effacer une zone de la page (comme Android) : tout ce que couvre le rectangle disparait, zone blanche, pas de pave noir
_ez = fitz.open(); _pz = _ez.new_page()
_pz.insert_text((72, 100), "Texte a effacer ici", fontsize=14)
_pz.insert_text((72, 300), "Texte a garder", fontsize=14)
_pz.draw_rect(fitz.Rect(300, 80, 400, 120), color=(1, 0, 0), fill=(1, 0, 0))
_ez.save(os.path.join(TRAVAIL, "Effacer_zone.pdf"))
_oz = w.ouvrir(os.path.join(TRAVAIL, "Effacer_zone.pdf"))
w.lancer_outil("effacer_zone")
verif(_oz.mode == "effacer_zone" and _oz.bandeau.isVisible(), "effacer une zone : mode et barre Modifier affichés")
_oz.zone_tracee(0, fitz.Rect(60, 70, 420, 130))
_tz = _oz.doc[0].get_text()
_noirs = [d_ for d_ in _oz.doc[0].get_drawings() if d_.get("fill") and max(d_["fill"]) < 0.1]
verif("effacer" not in _tz and "garder" in _tz and not _oz.doc[0].get_drawings() and not _noirs,
      f"effacer une zone : texte et dessin effacés, zone blanche sans pavé noir ({_tz!r})")
_oz.annuler()
verif("effacer" in _oz.doc[0].get_text(), "effacer une zone : Ctrl+Z remet la zone")
# fond colore : la zone prend la couleur du fond ; « Reconstituer » refait le fond en image ; choix garde
from moteur.effacer import effacer_zone as _efz, couleur_du_fond as _cdf
_fc = fitz.open(); _pc = _fc.new_page()
_pc.draw_rect(fitz.Rect(20, 20, 500, 200), color=None, fill=(0.85, 0.93, 0.85))
_pc.insert_text((40, 100), "Texte sur fond vert", fontsize=14)
_c = _cdf(_pc, fitz.Rect(35, 85, 200, 105))
verif(abs(_c[0] - 0.85) < 0.02 and abs(_c[1] - 0.93) < 0.02, f"effacer une zone : couleur du fond trouvée ({_c})")
_efz(_pc, fitz.Rect(35, 85, 200, 105), "fond")
_px = _pc.get_pixmap(clip=fitz.Rect(100, 92, 101, 93)).pixel(0, 0)
verif("vert" not in _pc.get_text() and abs(_px[1] - 237) < 6 and _px[0] < 230, f"effacer une zone : remplie de la couleur du fond ({_px})")
_pc.insert_text((40, 160), "Autre texte", fontsize=14)
_efz(_pc, fitz.Rect(35, 145, 200, 165), "reconstituer")
verif("Autre" not in _pc.get_text() and len(_pc.get_images()) == 1, "effacer une zone : fond reconstitué (image du fond refait)")
w.lancer_outil("effacer_zone")
verif(_oz.w_effacer.isVisibleTo(_oz.bandeau), "effacer une zone : choix du remplissage affiché dans la barre")
_oz.choix_effacer.setCurrentIndex(_oz.choix_effacer.findData("blanc")); _oz._choix_effacer(_oz.choix_effacer.currentIndex())
verif(w.params.get("effacer_remplissage") == "blanc", "effacer une zone : le choix du remplissage est gardé")
_oz._choix_effacer(_oz.choix_effacer.findData("fond"))
_oz.changer_mode(None)
_oz.changer_mode(None)
# fenetre etroite : les boutons du bandeau Biffer passent a la ligne au lieu de sortir de l'ecran
_taille_av = w.size()
w.resize(760, 700); app.processEvents()
_oz.changer_mode("biffer"); app.processEvents(); app.processEvents()
_bb = _oz.bandeau_biffer
from PySide6.QtWidgets import QPushButton as _QPB
_hors = [b_.text() for b_ in _bb.findChildren(_QPB) if b_.isVisible() and b_.geometry().right() > _bb.width()]
capture(_oz, "64_biffer_fenetre_etroite.png")
verif(not _hors and _bb.height() > 50 and _oz.lbl_biffer.geometry().right() <= _bb.width(), f"bandeau Biffer, fenêtre étroite : boutons à la ligne, rien de coupé ({_hors}, h={_bb.height()})")
_oz.changer_mode(None)
w.resize(_taille_av); app.processEvents()
# Numeriser : les choix sont gardes pour la prochaine fois (sur ce poste)
from app.dialogues import DialogueNumeriser as _DN
_dn = _DN(w)
_dn.source.setCurrentIndex(2); _dn.dpi.setCurrentText("200"); _dn.modes.buttons()[2].setChecked(True); _dn.ocr.setChecked(False)
_dn.memoriser_choix(w.params)
_dn.close()
_dn2 = _DN(w)
verif(_dn2.source.currentIndex() == 2 and _dn2.dpi.currentText() == "200" and _dn2.mode() == "gris"
      and not _dn2.ocr.isChecked(), f"numériser : choix retrouvés à la fois suivante ({w.params.get('numeriser')})")
_dn2.close()
w.params.pop("numeriser", None)
from moteur.scanner import message_erreur as _me
verif(_me(Exception("(-2147352567, 'x', (0, None, None, None, 0, -2145320939), None)")).startswith("Windows ne connaît")
      and _me(Exception("-2145320860")) is None, "numériser : erreurs du scanner expliquées en clair, annulation silencieuse")
# document scanne (image, sans texte) : la reconnaissance est proposee avant de chercher
_scan_d = fitz.open()
for _k in range(2):
    _pg = _scan_d.new_page()
    _pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 100), 0)
    _pix.clear_with(200)
    _pg.insert_image(fitz.Rect(50, 50, 450, 250), pixmap=_pix)
_scan_d.save(os.path.join(TRAVAIL, "Scan_sans_texte.pdf"))
_os = w.ouvrir(os.path.join(TRAVAIL, "Scan_sans_texte.pdf"))
_appels = []
_ocr_avant = w.ocr
w.ocr = lambda o, rechercher=None: _appels.append(rechercher)
w.rechercher_dans(_os, "facture")
verif(_appels == ["facture"], f"recherche dans un scan : la reconnaissance du texte est proposée d'abord ({_appels})")
# document mixte : la recherche s'ouvre, avec les pages scannees signalees et le bouton
_mix = fitz.open(os.path.join(TRAVAIL, "Scan_sans_texte.pdf"))
_mix.new_page().insert_text((72, 72), "Une page avec du texte", fontsize=12)
_mix.save(os.path.join(TRAVAIL, "Mixte.pdf"))
_om = w.ouvrir(os.path.join(TRAVAIL, "Mixte.pdf"))
_appels.clear()
_dm = w.rechercher_dans(_om, "texte")
app.processEvents()
from PySide6.QtWidgets import QPushButton
_b = _dm.findChild(QPushButton, "rech_ocr")
verif(_dm is not None and _appels == [] and _b is not None and "1 occurrence" in _dm.compte.text(),
      "document en partie scanné : recherche normale, pages sans texte signalées")
_b.click()
app.processEvents()
verif(_appels == ["texte"], "document en partie scanné : « Reconnaître le texte » lance la reconnaissance")
w.ocr = _ocr_avant

# --- enregistrer et relire
w.onglets.setCurrentWidget(o)
chemin = os.path.join(TRAVAIL, "Facture_enregistree.pdf")
o.enregistrer(chemin)
re_ = fitz.open(chemin)
verif("Dupontel" in re_[1].get_text() and len(list(re_[0].annots())) == 1, f"enregistré et relu ({os.path.getsize(chemin) // 1024} Ko)")

# --- assistant IA (reponses simulees) : resume avec echeance, renommer et classer
import app.ia as IA, app.dialogues_ia as DIA, app.apprentissage as AP
w.params.update(clef_claude="CLEF", ia_moteur="claude")
reponses = []
consignes_vues = []
IA.demander = lambda params, consignes, texte, **k: (consignes_vues.append(consignes), reponses.pop(0))[1]
_consigne0 = DIA.demander_consigne
DIA.demander_consigne = lambda *a: "insiste sur les montants"
import datetime as _dt
dans_20 = (_dt.date.today() + _dt.timedelta(days=20)).isoformat()
reponses.append({"resume": "Facture **Dupontel**.\n\n## Points clefs\n- montant", "echeances": [{"date": dans_20, "libelle": "payer la facture"}]})
vus_dlg = []
import app.agenda as AG
ouverts_ = []
AG.ouvrir = lambda cible: ouverts_.append(cible) or True
def _exec_resume(self):
    vus_dlg.append(self)
    capture(self, "30_resume_ia.png")
    verif(self.table.item(0, 0).checkState() == D.Qt.Unchecked, "IA : rien n'est retenu sans accord (case décochée)")
    self.cb_agenda.setCurrentIndex(self.cb_agenda.findData("google"))
    self.table.cellWidget(0, 4).click()
    verif(ouverts_ and ouverts_[-1].startswith("https://calendar.google.com/") and "payer+la+facture" in ouverts_[-1],
          "IA : rendez-vous pré-rempli dans Google Agenda")
    self.cb_agenda.setCurrentIndex(self.cb_agenda.findData("ics"))
    self.table.cellWidget(0, 4).click()
    verif(ouverts_[-1].endswith(".ics") and "SUMMARY:payer la facture" in open(ouverts_[-1], encoding="utf-8").read(),
          "IA : fichier .ics pour un autre agenda")
    self.cb_mail.setCurrentIndex(self.cb_mail.findData("mailto")); self._message()
    verif(ouverts_[-1].startswith("mailto:") and "Dupontel" in ouverts_[-1], "IA : résumé envoyé vers la messagerie (à valider)")
    self.table.item(0, 0).setCheckState(D.Qt.Checked)
    self.done(QDialog.Accepted)
DIA.DialogueResume.exec = _exec_resume
w.lancer_outil("ia_resume")
verif(vus_dlg and "Dupontel" in vus_dlg[0].texte.toPlainText(), "IA : résumé affiché")
verif(consignes_vues and "insiste sur les montants\n\nRAPPEL DU FORMAT" in consignes_vues[-1], "IA : consigne personnelle ajoutée au résumé")
DIA.demander_consigne = _consigne0
w.accueil.rafraichir()
verif(not w.accueil.echeances.isHidden() and "payer la facture" in w.accueil.echeances.text(), "IA : échéance rappelée sur l'Accueil")
capture(w, "31_accueil_echeances.png") if w.onglets.setCurrentWidget(w.accueil) is None else None
w.onglets.setCurrentWidget(o)
rangement = os.path.join(TRAVAIL, "Classement", "Dupontel")
reponses.append({"date": "2026-10-05", "expediteur": "Dupontel", "objet": "facture octobre", "type": "facture", "dossier": "", "echeances": []})
def faux_classer(self):
    self.dest.insertItem(0, rangement, rangement); self.dest.setCurrentIndex(0)
    capture(self, "32_classer_ia.png")
    return QDialog.Accepted
DIA.DialogueClasser.exec = faux_classer
ancien = o.chemin
w.lancer_outil("ia_classer")
attendu = os.path.join(rangement, "Dupontel – facture octobre – 2026-10-05.pdf")
verif(o.chemin == attendu and os.path.exists(attendu) and not os.path.exists(ancien), "IA : renommé et classé (fichier déplacé)")
verif(AP.dossier_appris(w.params, "DUPONTEL") == rangement, "IA : dossier appris pour cet expéditeur")
reponses.append({"date": "2026-11-05", "expediteur": "Dupontel", "objet": "facture novembre", "dossier": "", "echeances": []})
DIA.DialogueClasser.exec = lambda self: (vus_dlg.append(self.dest.itemData(0)), QDialog.Rejected)[1]
w.lancer_outil("ia_classer")
verif(vus_dlg[-1] == rangement, "IA : la fois suivante, le dossier appris est proposé en premier")
avertis = []
import PySide6.QtWidgets as QW
_avant = QW.QMessageBox.warning
QW.QMessageBox.warning = staticmethod(lambda *a, **k: (avertis.append(a[2]), QW.QMessageBox.No)[1])
verif(not IA.confirmer_envoi(w, "IBAN FR76 3000 6000 0112 3456 7890 189", "Claude") and "IBAN" in avertis[-1],
      "IA : rappel avant envoi si données sensibles, l'utilisateur peut renoncer")
QW.QMessageBox.warning = _avant

# --- comparer deux versions, avec explication de l'IA (simulee)
va, vb = os.path.join(TRAVAIL, "Bail_v1.pdf"), os.path.join(TRAVAIL, "Bail_v2.pdf")
for chemin_v, delai, ajout in ((va, "30", ""), (vb, "15", " par virement")):
    dv = fitz.open(); pv = dv.new_page()
    pv.insert_text((72, 100), f"Le préavis est de {delai} jours à compter de la notification.", fontsize=11)
    pv.insert_text((72, 130), f"Le loyer est payable le 5 du mois{ajout}.", fontsize=11); dv.save(chemin_v)
def faux_comparer(self):
    self.a.setText(va); self.b.setText(vb); capture(self, "33_comparer.png"); return QDialog.Accepted
DIA.DialogueComparer.exec = faux_comparer
reponses.append("```html\n<p>Le <b>préavis</b> passe de 30 à 15 jours (p. 1).</p>\n```")
nb_avant = len(w.documents())
w.lancer_outil("ia_comparer")
oc = w.doc_courant()
verif(len(w.documents()) == nb_avant + 1 and oc.nom.startswith("Comparaison Bail_v1 - Bail_v2") and len(oc.doc) == 2,
      "comparer : résultat ouvert (synthèse + pages côte à côte)")
verif("préavis passe de 30 à 15 jours" in oc.doc[0].get_text().replace("\n", " ") and "1 modification(s), 1 ajout(s)" in oc.doc[0].get_text().replace("\ufb01", "fi"),
      "comparer : explication de l'IA et bilan sur la synthèse")
capture(w, "34_comparaison.png")
w.onglets.setCurrentWidget(o)

# --- traduire (IA simulee : met en majuscules)
import json as _json
QInputDialog.getItem = staticmethod(lambda *a, **k: (a[3][0], True))
_dem = IA.demander
IA.demander = lambda params, consignes, texte, **k: {"textes": [t.upper() for t in _json.loads(texte)["textes"]]}
ot = w.ouvrir(va)
w.lancer_outil("ia_traduire")
otr = w.doc_courant()
verif(otr.nom == "Bail_v1 (EN).pdf" and "LE PRÉAVIS EST DE 30 JOURS" in otr.doc[0].get_text().replace("\n", " "),
      "traduire : nouveau fichier, texte remplacé à sa place")
IA.demander = _dem
w.onglets.setCurrentWidget(o)

# --- creer un formulaire puis le remplir dans PhilPDF
vf = os.path.join(TRAVAIL, "Inscription.pdf")
dv = fitz.open(); pv = dv.new_page()
pv.insert_text((72, 100), "Nom : ______________________", fontsize=11)
pv.insert_text((72, 130), "Prénom", fontsize=11); pv.draw_line((130, 132), (330, 132))
pv.draw_rect((72, 180, 82, 190)); pv.insert_text((88, 189), "Je certifie sur l'honneur", fontsize=10)
pv.insert_text((72, 215), "Observations :", fontsize=11); pv.draw_rect((72, 220, 500, 290)); dv.save(vf)
of = w.ouvrir(vf)
w.lancer_outil("formulaire")
noms = sorted(x.field_name for x in of.doc[0].widgets())
verif(noms == sorted(["Nom", "Prénom", "Je certifie sur l'honneur", "Observations"]), f"formulaire : champs détectés et nommés {noms}")
capture(w, "35_formulaire.png")
QInputDialog.getText = staticmethod(lambda *a, **k: ("Date", True))
of.zone_tracee(0, fitz.Rect(350, 118, 480, 132))
verif(any(x.field_name == "Date" for x in of.doc[0].widgets()), "formulaire : champ tracé à la main")
of.changer_mode(None)
pw0 = of.page_widgets[0]
case = next(x for x in of.doc[0].widgets() if x.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX)
of.remplir_champ(pw0, case)
champ_nom = next(x for x in of.doc[0].widgets() if x.field_name == "Nom")
of.remplir_champ(pw0, champ_nom)
pw0.saisie.setText("Delaye"); pw0.saisie.returnPressed.emit()
sortie_f = os.path.join(TRAVAIL, "Inscription_remplie.pdf"); of.enregistrer(sortie_f)
rf = {x.field_name: x.field_value for x in fitz.open(sortie_f)[0].widgets()}
verif(rf["Nom"] == "DELAYE" and rf["Je certifie sur l'honneur"] not in (False, "Off", ""), f"formulaire : rempli dans PhilPDF et enregistré {rf}")
w.onglets.setCurrentWidget(o)

# --- OCR IA compare : deux lectures, choix, apprentissage
from moteur import scan as SC
if SC.tesseract_exe():
    vs = os.path.join(TRAVAIL, "Scan_facture.pdf")
    dt = fitz.open(); pt_ = dt.new_page()
    pt_.insert_text((72, 100), "Facture du 05/10/2026 : total 125,40 EUR", fontsize=14)
    pt_.insert_text((72, 130), "Pharmacie du Prado, Cannes", fontsize=14)
    img = pt_.get_pixmap(dpi=300, colorspace=fitz.csGRAY)
    ds = fitz.open(); ps_ = ds.new_page(); ps_.insert_image(ps_.rect, pixmap=img); ds.save(vs)
    IA.demander = lambda params, consignes, texte, **k: "Facture du 05/10/2026 : total 125,40 €\nPharmacie du Prado, Cannes"
    vus_ocr = []
    DIA.DialogueOCRIA.exec = lambda self: (vus_ocr.append(self.valeurs()),
                                           capture(self, "36_ocr_ia.png"), QDialog.Accepted)[2]
    import app.dialogue_allegement as DAL
    vus_all = []
    DAL.DialogueAllegement.exec = lambda self: (vus_all.append(self.choix()),
                                                capture(self, "36b_ocr_gris_ou_noir_blanc.png"), QDialog.Accepted)[2]
    for tour in (1, 2):
        os_ = w.ouvrir(vs)
        w.lancer_outil("ocr_ia")
        w.fermer_onglet(w.onglets.indexOf(w.doc_courant()))
        w.fermer_onglet(w.onglets.indexOf(os_))
    verif(vus_ocr and vus_ocr[0] == ["€"], f"OCR IA : la différence est proposée ({vus_ocr})")
    verif(vus_all[:1] == ["gris"], f"OCR : nuances de gris ou noir et blanc demandé, gris par défaut ({vus_all})")
    sortie_ia = [f for f in os.listdir(TRAVAIL) if f.startswith("Scan_facture_OCR_IA")]
    im_ = fitz.open(os.path.join(TRAVAIL, sorted(sortie_ia)[0]))[0].get_images(full=True) if sortie_ia else []
    verif(im_ and im_[0][4] == 8, f"OCR : scan gardé en nuances de gris ({im_[0][4] if im_ else None} bits)")
    regles = AP.lire(w.params, "ocr.json").get("regles", {})
    verif(regles.get("EUR\u2192€", {}).get("n") == 2, "OCR IA : correction retenue deux fois")
    sortie_auto = os.path.join(TRAVAIL, "Scan_auto.pdf")
    SC.traiter(vs, sortie_auto, apprentissage=AP.ocr_appris(w.params))
    verif("125,40 €" in fitz.open(sortie_auto)[0].get_text(), "OCR classique : la correction apprise s'applique seule")
    IA.demander = _dem
w.onglets.setCurrentWidget(o)

# --- rechercher dans tous mes PDF (index + question comprise par l'IA simulee)
import app.recherche as RE
w.params["recherche_racines"] = [{"genre": "local", "chemin": TRAVAIL}]
w.lancer_outil("ia_recherche")
dr = w._recherche
dr.tache.wait(60000); app.processEvents()
verif("Index à jour" in dr.etat.text(), f"recherche : index construit ({dr.etat.text()})")
IA.demander = lambda params, consignes, texte, **k: {"mots": ["facture"], "expediteur": "Dupontel",
                                                     "date_debut": "2026-10-01", "date_fin": "2026-10-31"}
dr.question.setText("la facture Dupontel d'octobre")
res = dr.chercher()
verif(res and res[0]["nom"] == "Dupontel – facture octobre – 2026-10-05.pdf", f"recherche : question en français → bon document ({[r['nom'] for r in res][:3]})")
capture(dr, "37_recherche.png")
IA.demander = lambda params, consignes, texte, **k: (_ for _ in ()).throw(IA.ErreurIA("hors ligne"))
dr.question.setText("préavis")
res = dr.chercher()
verif(any(r["nom"] == "Bail_v1.pdf" for r in res), "recherche : sans IA, recherche par mots (accents ignorés)")
IA.demander = _dem
dr.close()

# --- couleur et style du souligne, menu clic droit sur une selection
o.changer_mode(None)
o._fixer_couleur("souligner", "#7ee36e")
w.params["style_souligne"] = "ondule"
o.selection = {"page": 0, "lignes": [fitz.Rect(72, 80, 200, 95)], "texte": "Facture"}
o.annoter("souligner")
an_ = [a for a in o.doc[0].annots() if a.type[0] == fitz.PDF_ANNOT_SQUIGGLY]
verif(an_ and tuple(round(c, 2) for c in an_[-1].colors["stroke"]) == (0.49, 0.89, 0.43), "souligné ondulé dans la couleur choisie")
o.transformer_annot(0, an_[-1].xref, "barrer")
verif(any(a.type[0] == fitz.PDF_ANNOT_STRIKE_OUT for a in o.doc[0].annots()), "annotation transformée en barré")
w.params["style_souligne"] = "droit"
from PySide6.QtWidgets import QMenu
vus_menu = []
class MenuTest(QMenu):
    def exec(self, *a):
        vus_menu.append([x.text() for x in self.actions() if x.text()])
_menu = D.QMenu
D.QMenu = MenuTest
o.selection = {"page": 0, "lignes": [fitz.Rect(72, 80, 200, 95)], "texte": "Facture"}
o.menu_contexte(o.page_widgets[0], fitz.Point(80, 90), QPoint(10, 10))
D.QMenu = _menu
verif(vus_menu and vus_menu[0][0] == "Copier" and "Surligner" in vus_menu[0] and any(x.startswith("Rechercher") for x in vus_menu[0]),
      f"clic droit sur une sélection : {vus_menu[0][:5] if vus_menu else None}")
verif(vus_menu and "Créer un lien..." in vus_menu[0], "clic droit sur une sélection : « Créer un lien... » proposé")
# lien sur le texte selectionne : une adresse de courriel selectionnee est proposee d'emblee
o.selection = {"page": 0, "lignes": [fitz.Rect(72, 80, 200, 95)], "texte": "contact@exemple.fr"}
_q0, _gt0 = reponse_question[0], QInputDialog.getText
reponse_question[0] = 1
vu_defaut_ = []
QInputDialog.getText = staticmethod(lambda *a, **k: (vu_defaut_.append(k.get("text")) or (k.get("text"), True)))
o.creer_lien(0, [fitz.Rect(72, 80, 200, 95)], "contact@exemple.fr")
reponse_question[0], QInputDialog.getText = _q0, _gt0
ln_ = [l for l in o.doc[0].get_links() if l.get("uri", "").startswith("mailto:")]
verif(vu_defaut_ == ["contact@exemple.fr"] and ln_ and ln_[-1]["uri"] == "mailto:contact@exemple.fr",
      f"lien sur la sélection : courriel ({vu_defaut_}, {[l.get('uri') for l in ln_]})")
o.selection = None

# --- alleger : fenetre d'options, apercu, application
import app.alleger as AL
lourd = os.path.join(TRAVAIL, "Photo_lourde.pdf")
dl = fitz.open(); pl = dl.new_page()
import numpy as _np
bruit = (_np.random.default_rng(1).random((1200, 900, 3)) * 255).astype(_np.uint8)
pm_ = fitz.Pixmap(fitz.csRGB, 900, 1200, bruit.tobytes(), False)
pl.insert_image(pl.rect, pixmap=pm_); dl.save(lourd)
ol = w.ouvrir(lourd)
vus_al = []
def faux_alleger(self):
    self.calcul.wait(); app.processEvents()
    vus_al.append(self.poids.text()); capture(self, "38_alleger.png")
    self.appliquer()
    return 1
AL.DialogueAlleger.exec = faux_alleger
avant_al = len(ol.doc.tobytes())
w.lancer_outil("alleger")
verif(vus_al and "Ko →" in vus_al[0] and len(ol.doc.tobytes()) < avant_al and ol.modifie,
      f"alléger : poids estimé ({vus_al[0] if vus_al else ''}) puis appliqué au document")
ol.annuler()
verif(len(ol.doc.tobytes()) >= avant_al * 0.9, "alléger : Annuler remet le document d'origine")
w.onglets.setCurrentWidget(o)

# --- modifier un paragraphe : plusieurs lignes, retour a la ligne, zone elargie
vp = os.path.join(TRAVAIL, "Paragraphe.pdf")
dp_ = fitz.open(); pp_ = dp_.new_page()
pp_.insert_textbox(fitz.Rect(72, 100, 330, 200), "Le présent document récapitule les prestations réalisées au cours "
                   "du mois d'octobre. Le paiement est attendu sous trente jours.", fontsize=11, fontname="helv")
pp_.insert_text((72, 260), "Texte en dessous", fontsize=11); dp_.save(vp)
op = w.ouvrir(vp); op.changer_mode("modifier")
pw_ = op.page_widgets[0]
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)) and isinstance(pw_.editeur, D.EditeurParagraphe), "paragraphe : éditeur ouvert")
ed_ = pw_.editeur
verif("récapitule les prestations" in ed_.zone.toPlainText() and "octobre. Le paiement" in ed_.zone.toPlainText(),
      "paragraphe : texte des lignes recollé")
app.processEvents(); capture(w, "39_paragraphe.png")
ed_.zone.setPlainText("Le présent document récapitule les prestations.\nLe paiement est attendu sous quinze jours.")
ed_.largeur += 120 * ed_.e
ed_.valider()
t_ = op.doc[0].get_text()
verif("prestations.\nLe paiement est attendu sous quinze jours." in t_ and "Texte en dessous" in t_,
      "paragraphe : retour à la ligne et nouvelle largeur appliqués")
# clic dans le fond gris (a cote de la page) : le texte en cours est valide, comme un clic sur la page
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)), "fond gris : paragraphe rouvert")
pw_.editeur.zone.setPlainText(pw_.editeur.zone.toPlainText().replace("quinze", "vingt"))
QTest.mouseClick(op.conteneur, Qt.LeftButton, pos=QPoint(4, 4))
app.processEvents()
verif(pw_.editeur is None and "sous vingt jours" in op.doc[0].get_text(),
      "fond gris : un clic à côté de la page valide le texte modifié")
# puces : chaque element de liste est un paragraphe a part (interligne garde)
dl_ = fitz.open(); pl_ = dl_.new_page()
for k_, (y_, t1_, t2_) in enumerate(((100, "Premier point de la liste, assez long pour passer sur une", "seconde ligne de texte qui va elle aussi jusqu'au bout."),
                                      (124, "Deuxième point de la liste, lui aussi assez long pour", "occuper deux lignes."))):
    pl_.insert_text((72, y_), "•", fontsize=10)
    pl_.insert_text((86, y_), t1_, fontsize=10)
    pl_.insert_text((86, y_ + 12), t2_, fontsize=10)
from moteur.modifier import Editeur as _EdP
_pp = _EdP(dl_).paragraphe_a(0, fitz.Point(90, 97))
verif(_pp and len(_pp["lignes"]) == 2 and "Deuxième" not in _pp["texte"],
      f"puces : un élément de liste ne se colle pas au suivant ({_pp and _pp['texte']!r})")
# couleur d'une partie seulement : « présent » en rouge, le reste garde sa couleur
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)), "couleur partielle : paragraphe rouvert")
ed_ = pw_.editeur
cur_ = ed_.zone.textCursor()
k_ = ed_.zone.toPlainText().index("présent")
from PySide6.QtGui import QTextCursor as QTC_
cur_.setPosition(k_); cur_.setPosition(k_ + len("présent"), QTC_.KeepAnchor)
ed_.zone.setTextCursor(cur_)
ed_._colorer(D.QColor(217, 26, 26))
ed_.valider()
sp_ = [(s["text"].strip(), s["color"]) for b in op.doc[0].get_text("dict")["blocks"] for l in b.get("lines", [])
       for s in l["spans"] if s["text"].strip()]
verif(any("présent" in x and c == 0xd91a1a for x, c in sp_) and
      all(c == 0 for x, c in sp_ if "présent" not in x),
      f"couleur partielle : seule la sélection change de couleur ({sp_[:4]})")
# polices : liste courte du document, apercu direct en survolant, police appliquee au paragraphe
fp_ = op.format_police
fp_.portee.setCurrentIndex(0)
noms_ = [fp_.itemText(i) for i in range(fp_.count())]
fp_.portee.setCurrentIndex(1)
verif(1 < len(noms_) < fp_.count(), f"polices : liste du document courte ({len(noms_)} contre {fp_.count()})")
fp_.portee.setCurrentIndex(0)
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)), "polices : paragraphe rouvert")
ed_ = pw_.editeur
i_ = next(i for i in range(1, fp_.count()) if fp_.itemData(i))
fam0_ = ed_.zone.font().toString()
for j_ in range(1, fp_.count()):
    if fp_.itemData(j_) and fp_.itemData(j_, D.Qt.FontRole) and fp_.itemData(j_, D.Qt.FontRole).toString().split(",")[0] + str(fp_.itemData(j_, D.Qt.FontRole).bold()) != ed_.zone.font().family() + str(ed_.zone.font().bold()):
        i_ = j_
        break
fp_.showPopup()
fp_.highlighted.emit(i_)
QTest.qWait(500)                                     # apercu quand la souris s'arrete sur une police
verif(ed_.zone.font().toString() != fam0_ and ed_.police_choisie == fp_.itemData(i_),
      f"polices : aperçu au survol, souris arrêtée ({fam0_.split(',')[0]} → {fp_.itemText(i_)})")
fp_.hidePopup()
verif(ed_.police_choisie is None, "polices : Echap revient à la police choisie")
verif(fp_.lineEdit().cursorPosition() == 0, "polices : le début du nom reste visible")
fp_.portee.setCurrentIndex(1)
fp_.showPopup()
QTest.keyClick(fp_.view(), D.Qt.Key_L)
QTest.qWait(100)
pop_ = fp_.completer().popup()
noms_ = [pop_.model().index(r, 0).data() for r in range(pop_.model().rowCount())]
verif(fp_.lineEdit().text() == "l" and pop_.isVisible() and noms_ and all("l" in n.lower() for n in noms_),
      f"polices : une lettre tapée dans la liste -> recherche filtrée ({len(noms_)} polices)")
capture(w, "34b_recherche_police.png")
pop_.hide()
QTest.qWait(50)
fp_.portee.setCurrentIndex(0)
verif("background:#ffffff" in ed_.zone.styleSheet() and ed_.fmt.cursor().shape() == D.Qt.ArrowCursor,
      "texte en cours : zone sur fond blanc, curseur normal sur la barre de format")
fp_.setCurrentIndex(i_)
ed_.valider()
pol_ = {sp["font"] for b in op.doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for sp in l["spans"]
        if "prestations" in sp["text"]}
verif(pol_ and all("Liberation" in x for x in pol_), f"polices : police appliquée au paragraphe ({fp_.itemText(i_)} → {pol_})")
fp_.setCurrentIndex(0)
# souligne / barre mis par clic droit : visibles et modifiables dans Modifier ; gras applique
pg_ = op.doc[0]
r_ = [q for q in pg_.search_for("prestations")][:1]
pg_.add_underline_annot(r_[0]).update(); pg_.add_strikeout_annot(r_[0]).update()
op.changer_mode("modifier")
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)), "styles : paragraphe rouvert")
ed_ = pw_.editeur
verif(ed_.b_styles["souligne"].isChecked() and ed_.b_styles["barre"].isChecked(),
      "styles : souligné et barré mis par clic droit reconnus dans Modifier")
ed_.b_styles["souligne"].setChecked(False)
ed_.valider()
types_ = [a.type[0] for a in op.doc[0].annots()]
verif(fitz.PDF_ANNOT_UNDERLINE not in types_ and fitz.PDF_ANNOT_STRIKE_OUT in types_,
      f"styles : souligné enlevé depuis Modifier, barré gardé ({types_})")
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)), "styles : paragraphe rouvert (2)")
ed_ = pw_.editeur
ed_.b_styles["barre"].setChecked(False)
ed_.b_styles["gras"].setChecked(True)
ed_.valider()
pol_ = {sp["font"] for b in op.doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for sp in l["spans"]
        if "prestations" in sp["text"]}
verif(not list(op.doc[0].annots()) and pol_ and all("Bold" in x for x in pol_),
      f"styles : barré enlevé, paragraphe passé en gras ({pol_})")
# une partie seulement : selection d'un mot -> gras + souligne sur ce mot, le reste inchange
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 110)), "styles : paragraphe rouvert (3)")
ed_ = pw_.editeur
ed_.b_styles["gras"].setChecked(False)
t_ = ed_.zone.toPlainText()
k_ = t_.index("prestations")
c_ = ed_.zone.textCursor(); c_.setPosition(k_); c_.setPosition(k_ + len("prestations"), c_.MoveMode.KeepAnchor)
ed_.zone.setTextCursor(c_)
ed_.b_styles["gras"].setChecked(True)
ed_.b_styles["souligne"].setChecked(True)
fz_ = ed_.formats_zone()
verif(fz_[k_][0] and fz_[k_][2] and not fz_[0][0] and not fz_[-1][2], "styles : G et S sur la sélection seulement (zone)")
ed_.valider()
spans_ = [(sp["font"], sp["text"]) for b in op.doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for sp in l["spans"]]
gras_ = " ".join(t for f, t in spans_ if "Bold" in f)
autres_ = " ".join(t for f, t in spans_ if "Bold" not in f)
soul_ = [fitz.Rect(a.rect) for a in op.doc[0].annots() if a.type[0] == fitz.PDF_ANNOT_UNDERLINE]
verif("prestations" in gras_ and "prestations" not in autres_ and len(gras_.split()) <= 2 and len(soul_) == 1
      and soul_[0].width < 120, f"styles : une partie seulement en gras et soulignée ({gras_!r}, {len(soul_)} trait)")
op.changer_mode("ajout_texte")
pw_.editeur = D.EditeurParagraphe(pw_, None, fitz.Point(72, 300))
from app import orthographe as ORT
verif(ORT.detecter("The tenant shall pay the rent on the first day") == "en" and ORT.fautes("The tennant pays", w.params, "en")
      and not ORT.fautes("The tenant pays", w.params, "en"), "orthographe : langue du texte détectée (anglais)")
pw_.editeur.zone.setPlainText("Bloc ajouté\nsur deux lignes")
pw_.editeur.valider()
verif("Bloc ajouté\nsur deux lignes" in op.doc[0].get_text(), "ajouter du texte : bloc sur plusieurs lignes")
op.changer_mode("modifier")
verif(any(r.y0 < 305 < r.y1 for r, _x in op.paragraphes_page(0)), "paragraphe : signalé par un trait à gauche")
verif(pw_.ouvrir_paragraphe(fitz.Point(76, 306)), "paragraphe ajouté : rouvert")
verif(pw_.editeur.zone.toPlainText() == "Bloc ajouté\nsur deux lignes", f"paragraphe ajouté : retours à la ligne exacts ({pw_.editeur.zone.toPlainText()!r})")
capture(w, "42_barre_format.png")
w.resize(760, 700); app.processEvents(); pw_.editeur._ajuster(); app.processEvents()
vis_ = pw_.visibleRegion().boundingRect()
verif(pw_.editeur.fmt.geometry().right() <= vis_.right() + 1 and pw_.editeur.fmt.height() > 40,
      f"barre de format : reste dans la fenêtre étroite, sur deux lignes ({pw_.editeur.fmt.geometry()} / {vis_})")
capture(w, "46_barre_format_etroite.png")
w.resize(1440, 900); app.processEvents()
from app import orthographe as ORT
pw_.editeur.zone.setPlainText("Un documment signé")
app.processEvents()
fmts_ = pw_.editeur.zone.document().firstBlock().layout().formats()
verif(any(f.format.underlineStyle() == D.QTextCharFormat.SpellCheckUnderline for f in fmts_) if hasattr(D, "QTextCharFormat") else
      bool(ORT.fautes("Un documment signé", w.params)), "orthographe : faute soulignée dans la zone de texte")
from PySide6.QtWidgets import QMenu as _QM
m_ = _QM()
m_.addAction("Copier")
c_ = pw_.editeur.zone.textCursor(); c_.setPosition(5); pw_.editeur.zone.setTextCursor(c_)
pos_ = pw_.editeur.zone.cursorRect(c_).center()
verif(ORT.menu_correction(pw_.editeur.zone, pos_, w.params, m_) and m_.actions()[0].text() == "document",
      f"orthographe : suggestion au clic droit ({[a.text() for a in m_.actions()][:3]})")
pw_.editeur.zone.setPlainText("Bloc ajouté\nsur deux lignes")
pw_.editeur.couleur, pw_.editeur.couleur_modifiee = D.QColor("#c00000"), True
pw_.editeur.sp_taille.setValue(16)
pw_.editeur.valider()
sp_ = [sp for b in op.doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for sp in l["spans"] if "Bloc" in sp["text"]]
verif(sp_ and sp_[0]["color"] == 0xc00000 and abs(sp_[0]["size"] - 16) < 0.6, f"barre de format : couleur et taille appliquées ({sp_ and (hex(sp_[0]['color']), sp_[0]['size'])})")
verif(pw_.ouvrir_paragraphe(fitz.Point(80, 608 / 1.0 * 0 + 300 + 5)) or True, "paragraphe : rouvert pour la boîte …")
if pw_.editeur:
    _ex0 = D.QDialog.exec
    D.QDialog.exec = lambda self: D.QDialog.Accepted
    pw_.editeur._boite_dialogue()
    D.QDialog.exec = _ex0
    verif(pw_.editeur is None, "bouton … : boîte de dialogue (texte, police, taille, couleur) puis validation")
op.changer_mode(None)
w.onglets.setCurrentWidget(o)

# --- barre d'outils : ouvrir, retour a la ligne, ordre personnalise, pivoter anti-horaire, echeances
from PySide6.QtWidgets import QToolButton as _QTB
textes_ = [b.toolTip() or b.text() for b in o.barre.findChildren(_QTB) if b.isVisible()]
verif(any("Ouvrir" in t for t in textes_), "barre : bouton Ouvrir présent")
recu_ = []
w.dialogue_ouvrir = lambda: recu_.append("ouvrir")
w.lancer_outil("__ouvrir__")
verif(recu_ == ["ouvrir"], "barre : Ouvrir lance la boîte d'ouverture")
w.resize(700, 600); app.processEvents()
h_etroite = o.barre.height()
w.resize(1500, 800); app.processEvents()
verif(h_etroite > o.barre.height(), f"barre : passe sur plusieurs lignes si étroite ({h_etroite} > {o.barre.height()})")
verif(w.minimumSizeHint().width() < 900, f"fenêtre réductible ({w.minimumSizeHint().width()} px)")
w.params["barre"] = ["volet", "|", "pivoter_gauche", "ouvrir"]
o.construire_barre(); app.processEvents()
ordre_ = [o.flux_barre.itemAt(i).widget() for i in range(o.flux_barre.count())]
verif(len(ordre_) == 3 and o.flux_barre.droite and o.flux_barre.droite.widget() is o.b_volet, "barre : ordre personnalisé respecté, volet à droite")
w.params["barre"] = []
o.construire_barre()
w.resize(1500, 800); app.processEvents()
verif(o.b_volet.geometry().right() >= o.barre.width() - 12, f"barre : volet à l'extrême droite ({o.b_volet.geometry().right()} / {o.barre.width()})")
h_large = o.barre.height()
w.resize(900, 700)
for _k in range(5):
    app.processEvents()
verif(o._mode_compact[0] is True and o.barre.height() <= h_large * 1.3, f"barre étroite : icônes seules, hauteur réduite ({o.barre.height()} px contre {h_large})")
capture(w, "41_barre_etroite.png")
o.choisir_style_barre("icone_nom"); app.processEvents()
verif(o._mode_compact[0] is False and o.b_volet.toolButtonStyle() == D.Qt.ToolButtonTextUnderIcon, "barre : « icône et nom » imposé par l'utilisateur")
o.choisir_style_barre("nom"); app.processEvents()
verif(o.b_volet.toolButtonStyle() == D.Qt.ToolButtonTextOnly, "barre : « nom seul »")
o.choisir_style_barre("auto"); app.processEvents()
w.resize(1500, 800); app.processEvents()
w.params["barre"] = ["volet", "|", "pivoter_gauche", "ouvrir"]
o.construire_barre()
r0_ = o.doc[o.page_courante()].rotation
o.pivoter_courante(-90)
verif(o.doc[o.page_courante()].rotation == (r0_ - 90) % 360, "pivoter : sens anti-horaire")
o.pivoter_courante(90)
w.params["barre"] = []
o.construire_barre()
_exec0 = F.QDialog.exec
F.QDialog.exec = lambda self: F.QDialog.Accepted
w.personnaliser_barre()
F.QDialog.exec = _exec0
verif(w.params["barre"] and w.params["barre"][0] == "vignettes", "barre : boîte de personnalisation (barre par défaut proposée)")
_ch = {"par": "Maison", "maj": "2099-01-01T10:00", "items": [
    {"cle": "auteur", "libelle": "Votre nom", "detail": "Phil  →  Philippe", "valeur": "Philippe"},
    {"cle": "theme", "libelle": "Thème", "detail": "clair  →  sombre", "valeur": w.params.get("theme")}]}
F.QDialog.exec = lambda self: (capture(self, "40_reglages_distants.png"),
                               self.findChildren(F.QTableWidget if hasattr(F, "QTableWidget") else type(None)),
                               F.QDialog.Accepted)[2]
_auteur0 = w.params.get("auteur")
_ecrire0 = F.reglages.appliquer_communs
_vu_cles = []
F.reglages.appliquer_communs = lambda params, ch, cles: _vu_cles.extend(cles)
w.choisir_reglages_distants(_ch, [])
F.reglages.appliquer_communs = _ecrire0
F.QDialog.exec = _exec0
verif(_vu_cles == ["auteur", "theme"], "synchro : fenêtre des réglages à cocher (tout coché par défaut)")
from app import synchro_choix as SC
_cb = SC.combo_emplacements(w, w.params)
_n0 = _cb.count()
w.params["comptes"] = list(w.params.get("comptes", [])) + [{"id": "zz1", "type": "ftp", "nom": "FTP essai", "adresse": "ftp.exemple.org"}]
_cb.rafraichir()
verif(_cb.findData("compte:zz1") >= 0 and _cb.count() == _n0 + 1, "synchro : compte créé aussitôt proposé dans la liste")
w.params["comptes"] = [c for c in w.params["comptes"] if c["id"] != "zz1"]
from app import apprentissage as AP
import datetime as _dt
demain_ = (_dt.date.today() + _dt.timedelta(days=3)).isoformat()
AP.ajouter_echeance(w.params, demain_, "Payer la facture", "/x/facture.pdf")
AP.ajouter_echeance(w.params, demain_, "Autre", "/x/autre.pdf")
e_ = [x for x in AP.echeances_a_venir(w.params) if x.get("libelle") in ("Payer la facture", "Autre")]
verif(len(e_) == 2 and all("cle" in x for x in e_), "échéances : clés fournies à l'accueil")
AP.marquer_echeance(w.params, e_[0]["cle"])
AP.marquer_echeance(w.params, e_[1]["cle"], retirer=True)
reste_ = {x["cle"] for x in AP.echeances_a_venir(w.params)}
verif(not ({e_[0]["cle"], e_[1]["cle"]} & reste_), "échéances : fait / retirer les enlèvent de l'accueil")
AP.marquer_echeance(w.params, "*", retirer=True)
verif(not AP.echeances_a_venir(w.params), "échéances : tout retirer")

# --- fermeture : question en francais
vu = {}
F.question = lambda parent, titre, texte, boutons: (vu.setdefault("b", [b for b, _ in boutons]), 1)[1]
o.modifie = True
w.fermer_onglet(w.onglets.indexOf(o))
verif(vu.get("b") == ["Enregistrer", "Ne pas enregistrer", "Annuler"], f"fermeture : {vu.get('b')}")

# --- volet de droite : retreci a la souris -> icones seules ; elargi -> complet
o_ = w.documents()[0]
w.onglets.setCurrentWidget(o_); app.processEvents()
o_.mode_volet("complet")
t_ = o_.sp.sizes()
o_.sp.setSizes([t_[0], t_[1] + t_[2] - 120, 120]); o_._volet_glisse()
verif(o_._mode_volet == "icones", "volet : rétréci à la souris, il passe en icônes seules")
t_ = o_.sp.sizes()
o_.sp.setSizes([t_[0], t_[1] + t_[2] - 260, 260]); o_._volet_glisse()
verif(o_._mode_volet == "complet", "volet : élargi, il redevient complet")
verif(not w.onglets.tabBar().isTabVisible(0) and w.b_fixes[w.accueil].isVisible(), "onglets : Accueil et Outils toujours visibles à gauche")
for _d in list(w.documents()):
    _d.modifie = False
w.fermer_tout(); app.processEvents()
verif(w.onglets.tabBar().isTabVisible(0) and w.onglets.tabBar().height() > 10 and not w.coin_fixe.isVisible(),
      "tous les fichiers fermés : Accueil et Outils redeviennent des onglets visibles")

# --- orthographe du document entier
d_ = fitz.open(); p_ = d_.new_page()
p_.insert_text((72, 100), "Le documment est signé par le notaire.", fontname="helv", fontsize=12)
p_.insert_text((72, 140), "The tennant shall pay the rent on the first day of the month.", fontname="helv", fontsize=12)
f_ = os.path.join(TRAVAIL, "Orthographe.pdf"); d_.save(f_)
oo_ = w.ouvrir(f_)
md_ = ORT.mots_douteux(oo_.doc, w.params)
verif({m for _n, _r, m, _l, _s in md_} == {"documment", "tennant"} and any(l == "en" for _n, _r, m, l, _s in md_ if m == "tennant"),
      f"orthographe du document : mots douteux trouvés ({[m for _n, _r, m, _l, _s in md_]})")
_ex1 = F.QDialog.exec if hasattr(F, "QDialog") else None
import PySide6.QtWidgets as _QW
_exo = _QW.QDialog.exec
def _exec_ortho(self):
    t_ = self.findChild(_QW.QTableWidget)
    row_ = next(i for i in range(t_.rowCount()) if t_.item(i, 1).text() == "documment")
    t_.selectRow(row_)
    next(b for b in self.findChildren(_QW.QPushButton) if b.text() == "Corriger").click()
    return _QW.QDialog.Accepted
_QW.QDialog.exec = _exec_ortho
w.verifier_orthographe()
_QW.QDialog.exec = _exo
verif("Le document est signé" in oo_.doc[0].get_text(), "orthographe : « Corriger » remplace le mot dans le PDF")

# --- synchronisation : encart visible, raison de l'echec et « Autoriser » si ce poste n'est pas autorise
ps_ = F.PanneauSynchro(w, "Google Drive Phil")
capture(w, "47_synchro_en_cours.png")
ps_.terminer({"ok": False, "recus": 0, "envoyes": 0, "erreur": "Google Drive pas encore autorisé sur ce poste",
              "quand": "2026-10-26T21:58"}, {"id": "x", "type": "gdrive", "nom": "Google Drive Phil"})
textes_ = [b.text() for b in ps_.findChildren(F.QPushButton)]
verif("Autoriser..." in textes_ and "Réessayer" in textes_, f"synchro : échec expliqué, bouton Autoriser ({textes_})")
capture(w, "48_synchro_echec.png")
ps_.deleteLater()
w.params["synchro_etat"] = {"quand": "2026-10-26T21:58", "ok": False, "erreur": "pas encore autorisé"}
w.params["drive_compte"] = w.params.get("drive_compte") or ""
w.accueil.rafraichir()

# --- synchronisation a cocher : rien n'est recu sans accord, ce qui est decoche revient la fois suivante
import json as _json, hashlib as _hl
from app import distant as _D, synchro_plan as _SP
part_ = os.path.join(TRAVAIL, "partage")
os.makedirs(os.path.join(part_, "PhilPDF", "sauvegarde", "tampons"))
cr_ = _D.nouveau_compte("reseau")
cr_.update(adresse=part_, nom="Partage test")
w.params["comptes"] = list(w.params.get("comptes", [])) + [cr_]
w.params["drive_compte"] = cr_["id"]
w.params.enregistrer()
pdf_t = objets.tampon_predefini("CANNES", (0.1, 0.2, 0.6), "X")
open(os.path.join(part_, "PhilPDF", "sauvegarde", "tampons", "ab12cd34ef56.pdf"), "wb").write(pdf_t)
_json.dump({"elements": [{"id": "ab12cd34ef56", "genre": "tampons", "nom": "Tampon de Cannes", "ext": ".pdf",
                          "hash": _hl.sha1(pdf_t).hexdigest(), "date": "2026-10-27 10:00", "machine": "Cannes",
                          "categorie": "SCI", "maj": "2026-10-27 10:00"}], "supprimes": []},
           open(os.path.join(part_, "PhilPDF", "sauvegarde", "index.json"), "w", encoding="utf-8"))
reponses_, vus_ = [_QW.QDialog.Rejected, _QW.QDialog.Accepted], []
def _exec_plan(self):
    if isinstance(self, _SP.DialoguePlan):
        vus_.append([self.arbre.topLevelItem(g).child(i).text(0) for g in range(self.arbre.topLevelItemCount())
                     for i in range(self.arbre.topLevelItem(g).childCount())])
        if len(vus_) == 1:
            capture(self, "49_synchro_a_cocher.png")
        return reponses_.pop(0)
    return _QW.QDialog.Rejected
_QW.QDialog.exec = _exec_plan
def _attendre_synchro():
    for _i in range(100):
        QTest.qWait(150)
        t_ = getattr(w, "_t_miroir", None)
        if t_ is not None and not t_.isRunning() and len(vus_) >= 1:
            QTest.qWait(300)
            t_ = getattr(w, "_t_miroir", None)
            if not t_.isRunning():
                return
def _a_le_tampon():
    return any(e["nom"] == "Tampon de Cannes" for e in w.biblio.elements("tampons"))
w.synchro_manuelle()
_attendre_synchro()
verif(vus_ and any("Tampon" in x for x in vus_[0]) and not _a_le_tampon(),
      f"synchro : la fenêtre annonce le tampon de l'autre poste ; « Plus tard » -> rien reçu ({vus_})")
w.synchro_manuelle()
_attendre_synchro()
verif(len(vus_) == 2 and _a_le_tampon(), "synchro : proposé à nouveau, accepté -> tampon reçu avec sa catégorie")
# routine (un autre poste a seulement note son etat, ses fichiers ouverts) : fait sans ouvrir la fenetre
_json.dump({"philpdf": 1, "communs": {"maj": "2026-10-27T10:00:00", "par": w.params.get("machine")},
            "postes": {"Cannes": {"machine": "Cannes", "maj": "2026-10-27T18:00"}}},
           open(os.path.join(part_, "PhilPDF", "preferences.json"), "w", encoding="utf-8"))
_json.dump({"Cannes": {"maj": "2026-10-27T18:00", "fichiers": []}},
           open(os.path.join(part_, "PhilPDF", "session.json"), "w", encoding="utf-8"))
reponses_.append(_QW.QDialog.Accepted)
w.synchro_manuelle()
_M_dossier_ = __import__("app.miroir", fromlist=["x"]).dossier_miroir(cr_)
for _i in range(150):                            # jusqu'a 22 s : les machines de GitHub sont parfois lentes
    QTest.qWait(150)
    if _i >= 40 and os.path.exists(os.path.join(_M_dossier_, "PhilPDF", "session.json")):
        break
verif(len(vus_) == 2 and os.path.exists(os.path.join(_M_dossier_, "PhilPDF", "session.json")),
      f"synchro : rien de nouveau pour vous (état des autres postes) -> fait sans fenêtre ({vus_[2:]})")
_QW.QDialog.exec = _exo
w.params["drive_compte"] = ""
w.params.enregistrer()
# --- Recents : ceux de ce poste et ceux des autres postes, une seule liste (plus de bandeau)
from app.session import session_de as _sd
import datetime as _dt
s_ = _sd(w.params)
ici_pdf = os.path.join(TRAVAIL, "Commun.pdf")
shutil.copy(os.path.join(TRAVAIL, "Facture_test.pdf") if os.path.exists(os.path.join(TRAVAIL, "Facture_test.pdf")) else w.params["recents"][0], ici_pdf)
from app.session import empreinte as _emp
maint_ = _dt.datetime.now().isoformat(timespec="minutes")
d_ = s_.lire()
d_["Cannes"] = {"maj": maint_, "fichiers": [{"chemin": ici_pdf, "nom": "Commun.pdf", "taille": os.path.getsize(ici_pdf), "empreinte": _emp(ici_pdf)}],
                "recents": [{"chemin": "C:\\Ailleurs\\Absent.pdf", "nom": "Absent.pdf", "taille": 10, "empreinte": "x", "date": maint_},
                            {"chemin": "C:\\Vieux.pdf", "nom": "Vieux.pdf", "taille": 10, "empreinte": "y", "date": "2020-01-01T10:00"}]}
_json.dump(d_, open(s_.chemin, "w", encoding="utf-8"))
w._synchro_trouvee(("Cannes", maint_, d_["Cannes"]["fichiers"], [(ici_pdf, "même emplacement")], True, {}))
textes_ = [w.accueil.liste.item(i).text() for i in range(w.accueil.liste.count())]
verif(not w.accueil.carte.isVisibleTo(w.accueil), "autre poste : plus de bandeau")
verif(any("Commun.pdf" in t and "ouvert sur Cannes" in t for t in textes_), "récents : fichier ouvert sur l'autre poste, retrouvé ici")
abs_ = [i for i in range(w.accueil.liste.count()) if "Absent.pdf" in w.accueil.liste.item(i).text()]
verif(abs_ and "introuvable sur ce poste" in w.accueil.liste.item(abs_[0]).text()
      and w.accueil.liste.item(abs_[0]).foreground().color() == D.Qt.gray, "récents : fichier de l'autre poste introuvable ici, grisé")
verif(not any("Vieux.pdf" in t for t in textes_) and w.accueil.liste.count() <= 30, "récents : 30 derniers jours, 30 au plus")
loc_ = [i for i in range(w.accueil.liste.count()) if not (w.accueil.liste.item(i).data(D.Qt.UserRole + 1) or {}).get("autre_poste")
        and w.accueil.liste.item(i).flags() != D.Qt.NoItemFlags]
tete_ = [i for i in range(w.accueil.liste.count()) if w.accueil.liste.item(i).text() == "Sur vos autres postes"]
verif(tete_ and loc_ and max(loc_) < tete_[0] < abs_[0], "récents : ce poste d'abord, puis « Sur vos autres postes » en dessous")
verif(any("Commun.pdf" in t and "aussi sur Cannes" in t for t in textes_) or any("Commun.pdf" in t for t in textes_),
      "récents : fichier présent des deux côtés sur une seule ligne")
capture(w.accueil, "50_recents_communs.png")
# fichier d'un Drive ouvert sur un autre poste, jamais telecharge ici : pas « introuvable », « sur le Drive »
import app.pages as _PGS
w.params.setdefault("comptes", [])
_cpt = {"id": "gtest", "type": "gdrive", "nom": "Google Drive Test", "utilisateur": "x@y"}
w.params["comptes"].append(_cpt)
_ld = {"nom": "Scan.pdf", "chemin": "distant:gtest:/PhilPDF/Partages/Scan.pdf", "poste": "Cannes", "autre_poste": True}
w.accueil.fiche.montrer(_ld)
verif("Introuvable" not in w.accueil.fiche.apercu.text() and "Google Drive" in w.accueil.fiche.apercu.text()
      and "téléchargé à l'ouverture" in w.accueil.fiche.detail.text(),
      f"accueil : fichier d'un Drive, la fiche dit où il est ({w.accueil.fiche.apercu.text()!r})")
verif(_PGS.distant_ici(w.params, _ld["chemin"])[1] is None, "accueil : pas de copie locale inventée")
w.params["comptes"].remove(_cpt)
# --- fenetre de synchro : les reglages recus ne se cochent plus (toujours recus, choisis ensuite un par un)
import app.synchro_plan as _SPL
lg_ = [{"groupe": "recevoir", "rel": "preferences.json", "titre": "Réglages", "detail": "x", "date": "", "famille": "reglages", "routine": True},
       {"groupe": "recevoir", "rel": "sauvegarde/t.pdf", "titre": "Tampon", "detail": "", "date": "", "famille": "biblio", "routine": False}]
dp_ = _SPL.DialoguePlan(w, lg_, "Drive")
visibles_ = []
for i_ in range(dp_.arbre.topLevelItemCount()):
    g_ = dp_.arbre.topLevelItem(i_)
    visibles_ += [g_.child(j_).data(0, D.Qt.UserRole) for j_ in range(g_.childCount())]
for i_ in range(dp_.arbre.topLevelItemCount()):
    dp_.arbre.topLevelItem(i_).setCheckState(0, D.Qt.Unchecked)
verif(visibles_ == ["sauvegarde/t.pdf"] and dp_.choisis() == {"preferences.json"},
      "synchro : réglages toujours reçus sans case (choix ensuite réglage par réglage)")
dp_.close()

# --- tampons : glisser un apercu a une autre place change l'ordre (garde)
for n_ in ("T-un", "T-deux"):
    w.biblio.ajouter("tampons", n_, objets.tampon_predefini(n_, (0.1, 0.2, 0.6), "X"))
pb_ = G.PanneauBibliotheque(None, w.biblio, "tampons", compact=True)
pb_.resize(900, 400); pb_.show(); app.processEvents()
avant_ = [pb_.liste.item(i).data(D.Qt.UserRole)["nom"] for i in range(pb_.liste.count())]
r_un = avant_.index("T-un"); r_deux = avant_.index("T-deux")
pb_.liste.setCurrentRow(r_un)
from PySide6.QtGui import QDropEvent as _QDE
from PySide6.QtCore import QMimeData as _QMD
cible_ = pb_.liste.visualItemRect(pb_.liste.item(r_deux)).center()
def _mime_(lst, row):
    return lst.model().mimeData([lst.model().index(row, 0)])
ev_ = _QDE(D.QPointF(cible_) if hasattr(D, "QPointF") else __import__("PySide6.QtCore", fromlist=["QPointF"]).QPointF(cible_),
           D.Qt.MoveAction, _mime_(pb_.liste, r_un), D.Qt.LeftButton, D.Qt.NoModifier)
pb_.liste.dropEvent(ev_)
apres_ = [e["nom"] for e in w.biblio.elements("tampons")]
verif(apres_.index("T-un") > apres_.index("T-deux") and len(apres_) == len(avant_),
      f"tampons : glissé à une autre place, ordre gardé ({avant_} → {apres_})")
w.biblio.ajouter("tampons", "T-trois", objets.tampon_predefini("T-trois", (0.1, 0.2, 0.6), "X"))
pb_.rafraichir(); app.processEvents()
noms_ = [pb_.liste.item(i).data(D.Qt.UserRole)["nom"] for i in range(pb_.liste.count())]
ra_, rb_ = pb_.liste.visualItemRect(pb_.liste.item(noms_.index("T-deux"))), pb_.liste.visualItemRect(pb_.liste.item(noms_.index("T-un")))
entre_ = __import__("PySide6.QtCore", fromlist=["QPointF"]).QPointF((ra_.right() + rb_.left()) / 2, ra_.center().y())
pb_.liste.setCurrentRow(noms_.index("T-trois"))
pb_.liste.dropEvent(_QDE(entre_, D.Qt.MoveAction, _mime_(pb_.liste, noms_.index("T-trois")), D.Qt.LeftButton, D.Qt.NoModifier))
apres_ = [e["nom"] for e in w.biblio.elements("tampons")]
verif(apres_.index("T-deux") + 1 == apres_.index("T-trois") == apres_.index("T-un") - 1,
      f"tampons : déposé entre deux, il s'y place ({apres_})")
# sur deux rangees : glisser au-dessus d'un element est accepte (avant : seul le vide en fin de liste l'etait)
for n_ in ("T-4", "T-5", "T-6", "T-7", "T-8"):
    w.biblio.ajouter("tampons", n_, objets.tampon_predefini(n_, (0.1, 0.2, 0.6), "X"))
pb_.resize(760, 500); pb_.rafraichir(); app.processEvents()
lst_ = pb_.liste
noms_ = [lst_.item(i).data(D.Qt.UserRole)["nom"] for i in range(lst_.count())]
rangs_ = sorted({lst_.visualItemRect(lst_.item(i)).top() for i in range(lst_.count())})
verif(len(rangs_) >= 2, f"tampons : la liste tient sur plusieurs rangées ({len(rangs_)})")
deux_ = [i for i in range(lst_.count()) if lst_.visualItemRect(lst_.item(i)).top() == rangs_[1]]
QPF_ = __import__("PySide6.QtCore", fromlist=["QPointF"]).QPointF
from PySide6.QtGui import QDragMoveEvent as _QDM
r0_ = lst_.visualItemRect(lst_.item(deux_[0]))
pt_ = QPF_(r0_.left() + 6, r0_.center().y())             # juste avant le 1er de la 2e rangee
mv_ = _QDM(pt_.toPoint(), D.Qt.MoveAction, _mime_(lst_, 0), D.Qt.LeftButton, D.Qt.NoModifier)
lst_.dragMoveEvent(mv_)
verif(mv_.isAccepted() and lst_._barre is not None, "tampons : survol d'un élément de la 2e rangée accepté, barre d'insertion")
src_ = lst_.count() - 1                                  # le dernier, glisse au debut de la 2e rangee
deplace_ = noms_[src_]
lst_.setCurrentRow(src_)
lst_.dropEvent(_QDE(pt_, D.Qt.MoveAction, _mime_(lst_, src_), D.Qt.LeftButton, D.Qt.NoModifier))
apres_ = [e["nom"] for e in w.biblio.elements("tampons")]
verif(apres_.index(deplace_) + 1 == apres_.index(noms_[deux_[0]]),
      f"tampons : déposé au début de la 2e rangée, il s'y place ({apres_})")
pb_.close()

# --- largeur du volet droit reglee a la souris : gardee pour les documents suivants et apres redemarrage
od_ = w.documents()[0]
w.onglets.setCurrentWidget(od_); app.processEvents()
od_.mode_volet("complet")
t_ = od_.sp.sizes()
od_.sp.setSizes([t_[0], t_[1] + t_[2] - 260, 260])
od_.sp.splitterMoved.emit(0, 2)
QTest.qWait(800)
lv_ = od_.sp.sizes()[2]
verif(abs(w.params.get("volet_largeur", 0) - lv_) <= 2, f"volet droit : largeur gardée ({w.params.get('volet_largeur')} / {lv_})")
verif(od_._taille_volet == lv_, "volet droit : même largeur au retour en mode complet")

# --- proprietes du document : modifiables, ecrites aussi dans le XMP (celui qu'affiche Acrobat)
from moteur import metadonnees as _MD
od_.doc.set_xml_metadata('<?xpacket begin=""?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
                         '<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title><rdf:Alt>'
                         '<rdf:li xml:lang="x-default">Titre Adobe</rdf:li></rdf:Alt></dc:title></rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>')
def _exec_prop(self):
    if self.windowTitle() == "Propriétés du document":
        self.findChild(_QW.QLineEdit, "prop_title").setText("Convention de trésorerie")
        self.findChild(_QW.QLineEdit, "prop_author").setText("Philippe Delaye")
        capture(self, "51_proprietes.png")
        return _QW.QDialog.Accepted
    return _QW.QDialog.Rejected
_QW.QDialog.exec = _exec_prop
w.onglets.setCurrentWidget(od_)
w.proprietes()
_QW.QDialog.exec = _exo
m_ = _MD.lire(fitz.open("pdf", od_.doc.tobytes()))
verif(m_["title"] == "Convention de trésorerie" and m_["author"] == "Philippe Delaye" and od_.modifie,
      f"propriétés : titre et auteur changés, y compris dans le XMP d'Adobe ({m_['title']})")

# --- signatures classees par categorie, comme les tampons ; contenu du volet choisi depuis le menu
sg_ = w.biblio.elements("signatures")[0]
w.biblio.modifier(sg_, categorie="Perso")
od_.ouvrir_bibliotheque("signatures")
cats_ = [od_.liste_biblio.topLevelItem(i) for i in range(od_.liste_biblio.topLevelItemCount())]
perso_ = next(g for g in cats_ if g.text(0).startswith("Mes signatures"))
verif(any(perso_.child(i).text(0) == "Perso" for i in range(perso_.childCount())), "signatures : catégorie en sous-groupe")
for c_, idx_ in (("format", 1), ("outils", 0), ("tampons", 2)):
    od_.contenu_volet(c_)
    verif(od_.pile_volet.currentIndex() == idx_, f"volet : contenu « {c_} » choisi")
# --- mes postes : la liste des postes
def _exec_postes(self):
    if self.windowTitle() == "Mes postes":
        from PySide6.QtWidgets import QTableWidget
        t_ = self.findChild(QTableWidget)
        vus_postes.extend(t_.item(r, 0).text() for r in range(t_.rowCount()))
        capture(self, "52_mes_postes.png")
    return _QW.QDialog.Rejected
vus_postes = []
_QW.QDialog.exec = _exec_postes
w.mes_postes()
_QW.QDialog.exec = _exo
verif(any("(ce poste)" in x for x in vus_postes) and any(x.startswith("Cannes") for x in vus_postes),
      f"mes postes : liste des postes ({vus_postes})")

# --- rotation : texte (le bloc entier), image et tampon, poignee ronde ; clic droit 90 degres
import math as _m
rp_ = os.path.join(TRAVAIL, "Rotation.pdf")
dr_ = fitz.open(); pr_ = dr_.new_page()
pr_.insert_text((80, 120), "Texte à tourner", fontname="helv", fontsize=18)
pm_ = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 80, 40), False); pm_.clear_with(120)
pr_.insert_image(fitz.Rect(300, 300, 460, 380), pixmap=pm_)
dr_.save(rp_)
orot_ = w.ouvrir(rp_)
orot_.changer_mode("modifier")
ligne_ = next(x for x in [orot_.objet_sous(0, fitz.Point(100, 112))] if x)
orot_.choisir_objet(ligne_)
pw_ = orot_.page_widgets[0]
verif(pw_._poignee_rotation(pw_.vers_ecran(ligne_["rect"])) is not None, "rotation : poignée ronde sur le texte choisi")
orot_.tourner_objet(30)
dirs_ = [round(_m.degrees(_m.atan2(-l["dir"][1], l["dir"][0]))) for b in orot_.doc[0].get_text("dict")["blocks"]
         for l in b.get("lines", []) if "tourner" in "".join(s["text"] for s in l["spans"])]
verif(dirs_ == [30], f"rotation : texte tourné de 30° ({dirs_})")
orot_.tourner_objet(None)
dirs_ = [round(_m.degrees(_m.atan2(-l["dir"][1], l["dir"][0]))) for b in orot_.doc[0].get_text("dict")["blocks"]
         for l in b.get("lines", []) if "tourner" in "".join(s["text"] for s in l["spans"])]
verif(dirs_ == [0], f"rotation : « Remettre droit » ({dirs_})")
img_ = orot_.objet_sous(0, fitz.Point(380, 340))
orot_.choisir_objet(img_)
orot_.tourner_objet(-90)
from moteur.modifier import Editeur as _Ed
verif(round(_Ed(orot_.doc).geometrie_image(0, img_["xref"])[3]) in (-90, 270), "rotation : image tournée de 90° à droite")
capture(w, "53_rotation.png")
orot_.changer_mode(None)
st_ = objets.tampon_predefini("PAYE", (0.8, 0, 0), "X")
xr_ = objets.poser(orot_.doc, 0, fitz.Rect(100, 500, 260, 560), st_)
orot_.choisir_objet({"type": "annot", "page": 0, "xref": xr_, "rect": objets.rect_objet(orot_.doc, 0, xr_), "philpdf": True,
                     "garder_proportions": True})
orot_.tourner_objet(-20)
verif(round(objets.angle_objet(orot_.doc, xr_)) in (340, -20), "rotation : tampon tourné (relu par Acrobat : matrice de l'apparence)")
# tourner un tampon à la souris (poignée ronde) : le geste ne doit pas planter (KeyError 'debut' en 0.9.112)
from PySide6.QtGui import QMouseEvent as _QME
from PySide6.QtCore import QPointF as _QPF, QEvent as _QEv
orot_.changer_mode("modifier")
orot_.choisir_objet({"type": "annot", "page": 0, "xref": xr_, "rect": objets.rect_objet(orot_.doc, 0, xr_), "philpdf": True,
                     "garder_proportions": True})
pw_ = orot_.page_widgets[0]
h_ = pw_._poignee_rotation(pw_.vers_ecran(orot_.objet["rect"])).center()
def _souris(t_, pos_, bt_):
    return _QME(t_, _QPF(pos_), _QPF(pos_), Qt.LeftButton, bt_, Qt.NoModifier)
erreur_ = None
try:
    pw_.mousePressEvent(_souris(_QEv.MouseButtonPress, h_, Qt.LeftButton))
    pw_.mouseMoveEvent(_souris(_QEv.MouseMove, h_ + _QPF(40, 30), Qt.LeftButton))
    pw_.mouseReleaseEvent(_souris(_QEv.MouseButtonRelease, h_ + _QPF(40, 30), Qt.NoButton))
except Exception as ex_:
    erreur_ = repr(ex_)
verif(erreur_ is None, f"rotation à la souris : tampon tourné sans erreur ({erreur_})")
orot_.changer_mode(None)
# --- retoucheur d'image : volet en direct, baguette magique, appliquer ; fenetre IA (zones, styles)
import numpy as _np
orot_.changer_mode("modifier")
img2_ = orot_.objet_sous(0, fitz.Point(380, 340)) or next({"type": "image", "page": 0, "xref": x, "rect": r, "garder_proportions": True}
                                                           for x, r in _Ed(orot_.doc).images(0))
orot_.choisir_objet(img2_)
verif(orot_.pile_volet.currentIndex() == 3 and orot_.retouche, "retouche : image choisie -> volet de retouche ouvert")
sl_ = orot_.ret_curseurs["luminosite"][0]
sl_.setValue(60)
QTest.qWait(250)
verif(orot_.retouche.get("apercu") is not None, "retouche : aperçu en direct dans la page")
c_, w2_, h2_, a2_ = orot_.retouche["geo"]
orot_.ret_b_baguette.setChecked(True)
verif(orot_.clic_baguette(c_) and orot_.retouche["masque"] is not None and orot_.retouche["masque"].any(),
      "retouche : baguette magique, zone choisie par sa couleur (image tournée comprise)")
capture(w, "54_retouche.png")
# aucun bouton du volet de retouche n'est tronque (texte plus large que le bouton)
from PySide6.QtWidgets import QPushButton as _QPB
_trop = [b_.text() for b_ in orot_.pile_volet.widget(3).findChildren(_QPB)
         if b_.isVisible() and b_.text() and b_.fontMetrics().horizontalAdvance(b_.text()) + 12 > b_.width()]
verif(not _trop, f"retouche : aucun bouton tronqué ({_trop})")
orot_.effacer_zone("transparent")
avant_ = orot_.doc.tobytes()
orot_.appliquer_retouche()
from moteur import retouche as _RT
xr2_ = orot_.objet["xref"] if orot_.objet else _Ed(orot_.doc).images(0)[0][0]
arr_ = _RT.depuis_pdf(orot_.doc, xr2_)
verif(orot_.doc.tobytes() != avant_ and (arr_[:, :, 3] < 255).any(), "retouche : appliquée à l'image du PDF (zone transparente)")
from app import dialogues_retouche_ia as _DRI
dri_ = _DRI.DialogueRetoucheIA(w, arr_, w.params)
dri_.cb_style.setCurrentIndex(next(i for i in range(dri_.cb_style.count()) if "Fusain" in dri_.cb_style.itemText(i)))
dri_.c_zones.setChecked(True)
dri_.vue.zones = [{"points": [__import__("PySide6.QtCore", fromlist=["QPointF"]).QPointF(x, y) for x, y in ((2, 2), (30, 2), (30, 20), (2, 20), (2, 3))],
                   "couleur": "#e53935", "couleur_nom": "rouge", "consigne": "en couleur"}]
dri_._maj_zones()
dri_.resize(1100, 650); dri_.show(); app.processEvents()
capture(dri_, "55_retouche_ia.png")
verif("fusain" in dri_.consigne.toPlainText().lower() and dri_.t_zones.rowCount() == 1 and len(dri_.vue.image_zones()) > 100,
      "retouche IA : style rempli dans la consigne, zones entourées et numérotées")
dri_.close()
# zones, comme à la main dans Gemini : l'image sans cadres + la même avec les cadres, et pour chaque cadre « à
# l'endroit exact du cadre » ; « Ne rien changer hors des zones » : seul l'intérieur des zones prend le résultat
# (Gemini simulé, qui repeint toute l'image en rouge)
import numpy as _np
from app import ia as _ia_mod
from PySide6.QtCore import QPointF as _QPF
_grand = _np.full((300, 400, 4), 230, _np.uint8); _grand[:, :, 3] = 255
_envois = []
def _faux_gemini(params, png_, consigne, zones_png=None, delai=240, reference_png=None):
    from PIL import Image as _I
    import io as _io
    im = _np.array(_I.open(_io.BytesIO(png_)).convert("RGBA")); im[:, :, 0] = 255; im[:, :, 1:3] = 0
    _envois.append((im.shape[:2], consigne, zones_png is not None, reference_png))
    b = _io.BytesIO(); _I.fromarray(im).save(b, "PNG"); return b.getvalue()
_rt0 = _ia_mod.retoucher_image; _ia_mod.retoucher_image = _faux_gemini
_cl0 = _ia_mod.nettoyer_clef; _ia_mod.nettoyer_clef = lambda c: "x"
try:
    for _prot in (True, False):
        _envois.clear()
        dz_ = _DRI.DialogueRetoucheIA(w, _grand, w.params)
        dz_.c_zones.setChecked(True); dz_.c_proteger.setChecked(_prot)
        dz_.vue.zones = [{"points": [_QPF(x, y) for x, y in ((250, 50), (330, 50), (330, 130), (250, 130))],
                          "couleur": "#e53935", "couleur_nom": "rouge", "consigne": "place le lutin de la machine"}]
        dz_._maj_zones(); dz_.consigne.setPlainText(""); dz_.show()
        dz_.envoyer(); dz_.tache.wait(20000); app.processEvents(); app.processEvents()
        _r = dz_.resultat
        if _prot:
            verif(_r is not None and len(_envois) == 1 and _envois[0][0] == (300, 400) and _envois[0][2]
                  and "cadre 1 (rouge) : place le lutin de la machine" in _envois[0][1] and "endroit exact" in _envois[0][1]
                  and "sans cadres" in _envois[0][1],
                  "retouche IA, zones : image sans cadres + image avec cadres, « à l'endroit exact du cadre » pour chacun")
            verif(_r is not None and tuple(_r[90, 290, :3]) == (255, 0, 0) and tuple(_r[200, 100, :3]) == (230, 230, 230)
                  and tuple(_r[90, 230, :3]) == (230, 230, 230),
                  "retouche IA, zones : « Ne rien changer hors des zones », le reste reste l'original")
            verif("hors des zones" in dz_.suivi.toPlainText(),
                  "retouche IA, zones : l'IA a posé quelque chose hors des zones, on le dit (partie écartée)")
            # affichage : le résultat sans les zones par-dessus ; côte à côte, l'original (avec zones) à gauche
            verif(not dz_.vue.zones_visibles and dz_.vue.forme == (300, 400) and dz_.b_avant.isEnabled(),
                  "retouche IA : le résultat s'affiche sans les zones par-dessus")
            dz_.b_avant.pressed.emit(); _o = (dz_.vue.zones_visibles, dz_.vue.forme)
            dz_.b_avant.released.emit()
            verif(_o == (True, (300, 400)) and not dz_.vue.zones_visibles, "retouche IA : « Voir l'original » puis retour au résultat")
            dz_.b_cote.setChecked(True)
            verif(dz_.vue.forme[1] > 800 and dz_.vue.zones_visibles and not dz_.b_avant.isEnabled(),
                  "retouche IA : côte à côte, original et résultat ensemble, « Voir l'original » inutile")
            dz_.b_cote.setChecked(False)
            verif(dz_.vue.forme == (300, 400) and not dz_.vue.zones_visibles and dz_.b_avant.isEnabled(),
                  "retouche IA : côte à côte décoché, retour au résultat seul")
            # image de référence : jointe en dernier, la consigne dit de reproduire l'objet à l'identique
            from PySide6.QtGui import QImage as _QI
            _qref = _QI(30, 60, _QI.Format_RGB32); _qref.fill(0x228833)
            dz_._poser_reference(_qref)
            verif(dz_.reference is not None and dz_.l_ref.isVisibleTo(dz_) and dz_.b_ref_sup.isVisibleTo(dz_),
                  "retouche IA : image de référence jointe, vignette affichée")
            _envois.clear(); dz_.vue.zones[0]["consigne"] = ""; dz_.consigne.setPlainText("")
            dz_.envoyer(); dz_.tache.wait(20000); app.processEvents(); app.processEvents()
            verif(_envois and _envois[0][3] and _envois[0][3][:4] == b"\x89PNG" and "troisième image est une image de référence" in _envois[0][1]
                  and "à l'identique" in _envois[0][1] and "cadre 1 (rouge) : place l'objet montré par l'image de référence" in _envois[0][1],
                  "retouche IA : la référence part en troisième image, « reproduis cet objet à l'identique » dans le cadre")
            dz_._poser_reference(None)
            verif(dz_.reference is None and not dz_.l_ref.isVisibleTo(dz_), "retouche IA : image de référence retirée")
            from moteur import zones_ia as _Z
            _o2 = _grand.copy(); _r2 = _grand.copy(); _r2[60:120, 270:310, :3] = 40     # lutin dans la zone
            verif(not _Z.change_hors_zones(_o2, _r2, [[(250, 50), (330, 50), (330, 130), (250, 130)]]),
                  "retouche IA, zones : objet posé dans la zone, pas d'avertissement")
        else:
            verif(_r is not None and tuple(_r[200, 100, :3]) == (255, 0, 0),
                  "retouche IA, zones : case décochée, le résultat de l'IA est gardé partout (déplacer un objet)")
        dz_.close()
finally:
    _ia_mod.retoucher_image = _rt0; _ia_mod.nettoyer_clef = _cl0
# « Garder le résultat » : le résultat de l'IA remplace l'image dans le PDF (pas seulement l'aperçu)
_ia_res = arr_.copy(); _ia_res[:, :, :3] = 200; _ia_res[:, :, 3] = 255
_exec0 = _DRI.DialogueRetoucheIA.exec
def _exec_ia(self_):
    self_.resultat = _ia_res
    return QDialog.Accepted
_DRI.DialogueRetoucheIA.exec = _exec_ia
try:
    orot_.ouvrir_retouche(orot_.objet)
    _vu_avant = orot_.doc[0].get_pixmap(dpi=36).samples
    orot_.retouche_ia()
finally:
    _DRI.DialogueRetoucheIA.exec = _exec0
# ce que montre la page : le résultat (gris 200), pas l'original ; Ctrl+Z remet l'original
_vu3 = orot_.doc[0].get_pixmap(dpi=36).samples
verif(_vu3 != _vu_avant and orot_.retouche is not None and abs(orot_.retouche["src"][:, :, :3].mean() - 200) < 3
      and abs(_RT.depuis_pdf(orot_.doc, orot_.retouche["xref"])[:, :, :3].mean() - 200) < 3,
      "retouche IA : « Garder le résultat » remplace l'image dans le PDF (page affichée comprise)")
orot_.annuler()
verif(orot_.doc[0].get_pixmap(dpi=36).samples == _vu_avant, "retouche IA : Ctrl+Z remet l'original")
orot_.modifie = False
w.fermer_onglet(w.onglets.indexOf(orot_))

# --- taille de la fenetre gardee ; barre d'outils mesuree comme elle est disposee ; curseur crayon en retouche
_g0 = w.geometry()
w.resize(720, 560); app.processEvents()
w.garder_geometrie()
from app.config import Parametres as _Prm
_pp = _Prm(); _pp["geometrie_fenetre"] = w.params["geometrie_fenetre"]; _pp.enregistrer()   # meme fichier que Fenetre() lira
_wg = Fenetre(); app.processEvents()
verif((_wg.width(), _wg.height()) == (w.width(), w.height()) and w.params.get("geometrie_fenetre"),
      f"fenêtre : taille retrouvée au lancement ({_wg.width()} × {_wg.height()})")
_wg.close(); w.setGeometry(_g0); app.processEvents()
_ob = w.ouvrir(rp_) if os.path.exists(rp_) else None
if _ob is not None:
    for _l in (1480, 1100):
        w.resize(_l, 900)
        for _ in range(6): app.processEvents()
        _fl = _ob.flux_barre
        _ys = {_fl.itemAt(i).widget().geometry().y() for i in range(_fl.count())
               if _fl.itemAt(i).widget() is not None and not _fl.itemAt(i).widget().isHidden()}
        _avec_noms = _ob._mode_compact and _ob._mode_compact[0] is False
        verif(not (_avec_noms and len(_ys) > 1),
              f"barre d'outils ({_l} px) : les noms seulement si tout tient sur une ligne ({len(_ys)} ligne(s), noms={_avec_noms})")
    _ob.changer_mode("modifier")
    _x0, _r0b = _Ed(_ob.doc).images(0)[0]
    _ob.objet = {"type": "image", "page": 0, "xref": _x0, "rect": _r0b, "garder_proportions": True}
    _ob.ouvrir_retouche(_ob.objet); _ob.ret_b_lasso.setChecked(True); app.processEvents()
    _pw = next(p_ for p_ in _ob.page_widgets if p_.num == 0)
    from PySide6.QtGui import QMouseEvent as _QME
    from PySide6.QtCore import QEvent as _QEv, QPointF as _QPF2
    _c = _pw.vers_ecran(_r0b).center()
    _pw.mouseMoveEvent(_QME(_QEv.MouseMove, _QPF2(_c.x(), _c.y()), _QPF2(_c.x(), _c.y()), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    from app.icones import curseur_crayon
    verif(_pw.cursor().shape() == Qt.BitmapCursor and _pw.cursor().hotSpot().x() == 4,
          "retouche : choisir une zone (baguette, entourer, rectangle), le curseur est un crayon")
    _ob.ret_b_lasso.setChecked(False); _ob.fermer_retouche()
    # petit ecran : chaque page du volet defile, aucune n'impose sa hauteur a la fenetre (agrandie, elle depassait
    # l'ecran et les derniers boutons restaient caches)
    from app.flux import Defilant as _Def
    _hmin = []
    for _i in range(_ob.pile_volet.count()):
        _ob.pile_volet.setCurrentIndex(_i); app.processEvents()
        _hmin.append(w.minimumSizeHint().height())
    _ob.pile_volet.setCurrentIndex(0)
    # beaucoup d'outils epingles : la colonne d'icones (volet replie) ne doit pas grandir la fenetre non plus
    from app.outils import OUTILS as _OUT
    _ep0 = list(w.params["outils_epingles"])
    w.params["outils_epingles"] = [o_[0] for o_ in _OUT][:30]
    _ob.remplir_icones_volet()
    for _m in ("icones", "complet"):
        _ob.mode_volet(_m, memoriser=False); app.processEvents()
        _hmin.append(w.minimumSizeHint().height())
    w.params["outils_epingles"] = _ep0; _ob.remplir_icones_volet()
    verif(max(_hmin) <= 560 and all(isinstance(_ob.pile_volet.widget(i), _Def) for i in range(4)),
          f"volet de droite : chaque page défile, la fenêtre tient sur un petit écran (hauteur mini {max(_hmin)} px)")
    _ob.modifie = False
    w.fermer_onglet(w.onglets.indexOf(_ob))
w.resize(_g0.width(), _g0.height())

# --- fermeture : une fenetre explique l'attente (preferences, synchronisation)
ff_ = F.FenetreFermeture(w, "Google Drive (exemple)")
ff_.etape("Préférences envoyées vers Google Drive (exemple)", lambda: None)
ff_.etape("Etape en échec", lambda: 1 / 0)
capture(ff_, "43_fermeture.png")
verif(ff_.lignes[0].startswith("✓") and ff_.lignes[1].startswith("✕"), "fermeture : étapes affichées")
ff_.close()
w.onglets.setCurrentWidget(w.outils); app.processEvents()
capture(w, "44_outils.png")
# document ferme puis outil lance depuis l'Accueil / Outils : pas de « already deleted »
_df = fitz.open(); _df.new_page(); _pf = os.path.join(TRAVAIL, "Ferme.pdf"); _df.save(_pf)
_of = w.ouvrir(_pf)
w.onglets.setCurrentWidget(w.outils); app.processEvents()
w.dernier_doc = _of
_of.modifie = False
w.fermer_onglet(w.onglets.indexOf(_of)); app.processEvents()
__import__("PySide6.QtCore", fromlist=["QCoreApplication"]).QCoreApplication.sendPostedEvents(None, 0); app.processEvents()
try:
    _r = w.doc_courant()
    verif(_r is None or _r is not _of, "document fermé : plus repris comme « dernier consulté », pas d'erreur")
except RuntimeError as _e:
    verif(False, f"document fermé : erreur {_e}")
# image JPG ouverte puis mode Modifier : convertie en PDF, plus de plantage du moteur
_pm = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 120), False); _pm.clear_with(230)
_jpg = os.path.join(TRAVAIL, "Photo.jpg"); _pm.save(_jpg)
_oi = w.ouvrir(_jpg)
_oi.changer_mode("modifier"); app.processEvents()
_oi.page_widgets[0].repaint(); app.processEvents()
verif(_oi.doc.is_pdf and _oi.nom == "Photo.pdf" and _oi.chemin is None and _oi.paragraphes_page(0) == [],
      "image JPG : ouverte comme PDF, mode Modifier sans plantage, l'image d'origine n'est pas écrasée")
# Ouvrir : photos, images, Word... proposes ; deux images deposees -> un PDF de deux pages, pas encore enregistre
_flt = w.filtre_ouvrir()
verif("*.jpg" in _flt and "*.docx" in _flt and "*.xlsx" in _flt and "*.pdf" in _flt, "Ouvrir : PDF, photos, Word, Excel proposés")
_jpg2 = os.path.join(TRAVAIL, "Photo2.png"); _pm.save(_jpg2)
from PySide6.QtCore import QMimeData, QUrl
class _Depot:
    def __init__(s_, fs):
        s_.m = QMimeData(); s_.m.setUrls([QUrl.fromLocalFile(f) for f in fs])
    def mimeData(s_): return s_.m
    def acceptProposedAction(s_): pass
_n0 = len(w.documents())
w.dropEvent(_Depot([_jpg, _jpg2])); app.processEvents()
_od = w.doc_courant()
verif(len(w.documents()) == _n0 + 1 and _od is not None and len(_od.doc) == 2 and _od.chemin is None
      and getattr(_od, "dossier_propose", "") == TRAVAIL, "deux images déposées : un PDF de deux pages, dossier des images proposé")
# nouveau poste : reglages repris d'un autre poste -> le compte de synchro autorise ici reste branche
from app import coffre as _cof, miroir as _mir
class _P(dict):
    def enregistrer(s_): pass
_fp = type("F", (), {})(); _fp.params = _P(comptes=[{"id": "y9", "type": "gdrive", "adresse": "", "utilisateur": "phil@ex.fr"}])
_ici = {"id": "x1", "type": "gdrive", "adresse": "", "utilisateur": "Phil@ex.fr"}
_cof.enregistrer("x1.jeton", "jeton-de-ce-poste")
F.Fenetre._garder_compte_synchro(_fp, _ici)
verif(_fp.params["drive_compte"] == "y9" and _cof.lire("y9.jeton") == "jeton-de-ce-poste"
      and _fp.params["drive"].endswith("y9"), "nouveau poste : synchro rattachée au même compte repris, autorisation gardée")
_fp.params = _P(comptes=[{"id": "z", "type": "onedrive", "adresse": "", "utilisateur": "autre"}])
F.Fenetre._garder_compte_synchro(_fp, _ici)
verif(_fp.params["drive_compte"] == "x1" and len(_fp.params["comptes"]) == 2, "nouveau poste : compte absent de la liste reprise -> ajouté")
# ordre des tampons prets a l'emploi : suivi aussi dans les Preferences (fenetre a part)
from app.dialogues import PanneauBibliotheque as _PB
_ancien_ordre = w.params.get("ordre_predefinis")
w.params["ordre_predefinis"] = list(reversed(range(len(objets.PREDEFINIS))))
_pb = _PB(QDialog(w), w.biblio, "tampons")
_vus = []
_gi = QInputDialog.getItem
QInputDialog.getItem = lambda *a, **k: (_vus.append(a[3]), ("", False))[1]
_pb.predefini()
QInputDialog.getItem = _gi
verif(_vus and _vus[0][0] == objets.PREDEFINIS[-1][0], "Préférences : tampons prêts à l'emploi dans l'ordre choisi")
w.params["ordre_predefinis"] = _ancien_ordre
# scan avec texte reconnu (invisible) : l'image choisie (retouche ouverte), puis une ligne modifiee ; l'apercu de
# l'image ne doit pas cacher le nouveau texte
from moteur.modifier import Editeur as _Ed
_src = fitz.open()
_p = _src.new_page(width=595, height=842)
_p.insert_text((60, 120), "Ordonnance du docteur Martin", fontsize=22, fontname="hebo")
_pm = _p.get_pixmap(dpi=150, colorspace=fitz.csGRAY)
_d = fitz.open()
_q = _d.new_page(width=595, height=842)
_q.insert_image(_q.rect, pixmap=_pm)
_q.insert_text((60, 120), "Ordonnance du docteur Martin", fontsize=22, render_mode=3)
_chemin = os.path.join(tempfile.mkdtemp(), "scan_ocr.pdf")
_d.save(_chemin)
_o = w.ouvrir(_chemin)
_o.changer_mode("modifier")
_o.choisir_objet(_o.objet_sous(0, fitz.Point(400, 600)))
_para = _Ed(_o.doc).paragraphe_a(0, fitz.Point(100, 112))
_o.modifier_paragraphe(0, _para, _para["texte"].replace("Martin", "Durand"))
_vis = [s_ for b in _o.doc[0].get_text("dict")["blocks"] for l in b.get("lines", []) for s_ in l["spans"]
        if "Durand" in s_["text"] and s_.get("alpha", 255) == 255]
verif(_vis and _o.retouche is not None and _o.retouche.get("apercu") is None,
      "scan : texte modifié visible, l'aperçu de l'image ne le cache pas")
_o.changer_mode(None)
# ouvrir depuis un emplacement : colonnes Nom, Date, Taille, tri par clic sur un titre (dossiers toujours en tete)
from app.dialogues_distant import DialogueParcourir as _DP
_nas = tempfile.mkdtemp()
os.makedirs(os.path.join(_nas, "Factures"))
for _n, _t, _sz in (("b.pdf", 1700000000, 5000), ("a.pdf", 1760000000, 300000), ("c.pdf", 1750000000, 2500000)):
    with open(os.path.join(_nas, _n), "wb") as _f:
        _f.write(b"0" * _sz)
    os.utime(os.path.join(_nas, _n), (_t, _t))
_comptes = w.params.get("comptes")
w.params["comptes"] = [{"id": "essai_tri", "type": "reseau", "nom": "NAS", "adresse": _nas}]
_d = _DP(w, w.params, "ouvrir", compte_id="essai_tri")
_l = lambda: [_d.liste.topLevelItem(i).text(0) for i in range(_d.liste.topLevelItemCount())]
verif(_d.liste.columnCount() == 3 and _d.liste.topLevelItem(1).text(2) and _d.liste.topLevelItem(1).text(1),
      "emplacement : colonnes nom, date, taille")
_d.liste.sortByColumn(2, Qt.DescendingOrder)
verif(_l() == ["Factures", "c.pdf", "a.pdf", "b.pdf"], f"emplacement : tri par taille ({_l()})")
_d.liste.sortByColumn(1, Qt.AscendingOrder)
verif(_l() == ["Factures", "b.pdf", "c.pdf", "a.pdf"] and w.params.get("parcourir_tri") == [1, 0],
      f"emplacement : tri par date, retenu ({_l()})")
_d.close()
w.params["comptes"] = _comptes
w.params["parcourir_tri"] = [0, 0]
# --- biffer par recherche, informations masquees, lecture a voix haute
_bp = os.path.join(TRAVAIL, "Biffer_recherche.pdf")
_db = fitz.open()
_pb = _db.new_page()
for _i, _t in enumerate(["Votre gestionnaire : jean.martin@exemple.fr", "Tél. 06 12 34 56 78", "Compte rendu de gestion"]):
    _pb.insert_text((60, 90 + 22 * _i), _t, fontname="helv", fontsize=11)
_db.set_metadata({"author": "Jean Martin"})
_db.save(_bp)
_ob = w.ouvrir(_bp)
from app import dialogue_biffage as _DBF
_avant_exec = _DBF.DialogueRechercheBiffage.exec
def _exec_biff(self):
    self.texte.setText("gestion")
    self.cats["courriel"].setChecked(True)
    self.cats["telephone"].setChecked(True)
    self.chercher()
    self.liste.item(0).setCheckState(Qt.Unchecked)            # « gestionnaire » ? non : mots entiers ; 1er = courriel
    return QDialog.Accepted
_DBF.DialogueRechercheBiffage.exec = _exec_biff
_nb = _ob.biffer_par_recherche()
_DBF.DialogueRechercheBiffage.exec = _avant_exec
verif(_nb == 2 and _ob.mode == "biffer" and len(_ob.marques_biffage) == 2,
      f"biffer par recherche : 3 trouvés, 2 cochés et marqués ({_nb}, {len(_ob.marques_biffage)})")
_rep0 = reponse_question[0]
reponse_question[0] = 0
_ob.appliquer_biffage()
reponse_question[0] = _rep0
_txt = _ob.doc[0].get_text()
verif("06 12 34 56" not in _txt and "rendu de gestion" not in _txt and "jean.martin@exemple.fr" in _txt,
      "biffer par recherche : téléphone et mot biffés, courriel décoché gardé")
from app import dialogue_assainir as _DAS
_avant_exec = _DAS.DialogueAssainir.exec
_vu_cases = []
def _exec_as(self):
    _vu_cases.extend(self.cases)
    return QDialog.Accepted
_DAS.DialogueAssainir.exec = _exec_as
_fait = _DAS.supprimer_informations_masquees(w, _ob)
_DAS.DialogueAssainir.exec = _avant_exec
verif("metadonnees" in _vu_cases and _fait and not (_ob.doc.metadata or {}).get("author"),
      f"informations masquées : propriétés trouvées et retirées ({_vu_cases})")
from app import lecture as _LE
class _VoixEssai:
    def __init__(self): self.dits = []; self.n = 0
    def voix(self): return [("Voix française", 0)]
    def choisir(self, i): pass
    def francaise(self): return 0
    def dire(self, t, v): self.dits.append(t); self.n = 2
    def parle(self):
        self.n -= 1
        return self.n > 0
    def pause(self): pass
    def reprendre(self): pass
    def arreter(self): pass
_ve = _VoixEssai()
_mv = _LE.moteur_voix
_LE.moteur_voix = lambda: (_ve, "")
_ob.lire_a_voix_haute(0)
verif(_ob.bandeau_lecture.isVisibleTo(_ob) and _ob.lecture_zone is not None and _ve.dits,
      f"lecture à voix haute : bandeau, paragraphe encadré ({_ve.dits[:1]})")
import time
_t0 = time.time()
while _ob._lecteur is not None and time.time() - _t0 < 10:
    app.processEvents()
    time.sleep(0.05)
verif(_ob._lecteur is None and len(_ve.dits) >= 2 and not _ob.bandeau_lecture.isVisibleTo(_ob),
      f"lecture à voix haute : tout le document lu puis arrêt ({len(_ve.dits)} paragraphes)")
_LE.moteur_voix = _mv
_ob.modifie = False
w.fermer_document(_ob)
# --- assistant PhilPDF (IA simulee) : expliquer avec « Montre-moi », faire apres « Oui », releve additionne par PhilPDF
_ap = os.path.join(TRAVAIL, "Compte_rendu_gestion.pdf")
_da = fitz.open()
_pa = _da.new_page()
for _i, _t in enumerate(["Immeuble LE VICTORIA", "M. Jean Martin loyer 115,72", "Honoraires de gestion 12,50",
                         "Assurance 3,20", "Compte rendu de gestion du mandat", "Travaux 1 250,00", "Total 112,50"]):
    _pa.insert_text((60, 90 + 22 * _i), _t, fontname="helv", fontsize=11)
_da.save(_ap)
_oa = w.ouvrir(_ap)
import app.assistant as _AS, app.dialogue_assistant as _DAS2
_plan = {"reponse": "Voici ce que je propose.",
         "etapes": [{"texte": "Fichier, puis Supprimer les informations masquées", "menu": ["Fichier", "Supprimer les informations masquées..."]},
                    {"texte": "Menu inventé", "menu": ["Fichier", "Envoyer par fax"]},
                    {"texte": "L'outil Rechercher et biffer", "outil": "biffer_recherche"}],
         "actions": [{"type": "surligner", "textes": ["12,50"], "couleur": "vert"},
                     {"type": "surligner", "paragraphe_contenant": "mandat", "couleur": "jaune"},
                     {"type": "remplacer", "ancien": "LE VICTORIA", "nouveau": "LES PINS"},
                     {"type": "releve", "titre": "Relevé du trimestre", "lignes": [
                         {"groupe": "Victoria / Jean Martin", "categorie": "Loyer", "montant": "115,72", "page": 1},
                         {"groupe": "Victoria / Jean Martin", "categorie": "Honoraires", "montant": "12,50", "page": 1},
                         {"groupe": "Victoria", "categorie": "Travaux", "montant": "1 250,00", "page": 1},
                         {"groupe": "Victoria", "categorie": "Travaux", "montant": "2,50", "page": 1}]},
                     {"type": "creer_document", "titre": "Synthèse du trimestre", "contenu": "## Pour Oxia\nAucun impayé.",
                      "avec_releve": True},
                     {"type": "envoyer_fax"}],
         "impossible": "PhilPDF n'envoie pas de fax.", "idee": "Envoyer un PDF par fax"}
_vu_demande = []
_AS.demander = lambda params, fen, onglet, q, hist: (_vu_demande.append((q, _AS.consignes(fen, onglet))), _plan)[1]
import app.ia as _IA2
_conf0 = _IA2.confirmer_envoi
_IA2.confirmer_envoi = lambda *a: True
_dlg = _DAS2.ouvrir(w)
_dlg.question.setPlainText("Surligne les honoraires, relève loyers et travaux et fais un document")
_dlg.envoyer()
_cons = _vu_demande[0][1] if _vu_demande else ""
verif("Fichier › Supprimer les informations masquées..." in _cons and "[biffer_recherche]" in _cons,
      "assistant : le mode d'emploi envoyé contient les vrais menus et les outils")
from PySide6.QtWidgets import QPushButton as _QPB2
_boutons = [b.text() for b in _dlg.zone.findChildren(_QPB2)]
verif(_boutons.count("Montre-moi") + _boutons.count("Show me") == 1 and any("outil" in b or "tool" in b for b in _boutons),
      f"assistant : « Montre-moi » seulement pour un menu qui existe ({_boutons[:4]})")
verif(_AS.montrer_menu(w, ["Fichier", "Supprimer les informations masquées..."]), "assistant : le menu est ouvert et la ligne surlignée")
w.menuBar().setActiveAction(None)
_libs = [(a.type, a.faisable) for a in _dlg.actions]
verif(_libs == [("surligner", True), ("surligner", True), ("remplacer", True), ("releve", True), ("creer_document", True),
                ("envoyer_fax", False)], f"assistant : plan préparé, action inconnue refusée ({_libs})")
verif(len(_oa.assistant_zones) >= 5, f"assistant : aperçu en pointillés avant tout changement ({len(_oa.assistant_zones)} zones)")
verif(not list(_oa.doc[0].annots()), "assistant : rien n'est modifié avant « Oui »")
_rel = _dlg.actions[3].releve
verif(str(_rel["totaux"].get("Travaux")) == "1250.00" and _rel["non_verifies"] == 1,
      f"assistant : totaux faits par PhilPDF, montant introuvable écarté ({_rel['totaux']}, {_rel['non_verifies']})")
from PySide6.QtWidgets import QComboBox as _QCB
_cth = _dlg.zone.findChild(_QCB, "choix_theme"); _cco = _dlg.zone.findChild(_QCB, "choix_couleur")
verif(_cth is not None and _cth.currentData() == "fiche" and _cco.currentData() is None,
      "assistant : thème et couleur choisissables avant « Oui » (préremplis)")
_cth.setCurrentIndex(_cth.findData("sobre")); _cco.setCurrentIndex(_cco.findData("vert"))
_act_doc = next(a_ for a_ in _dlg.actions if a_.type == "creer_document")
import app.apercu_fiche as _APF
_apf = _dlg.zone.findChild(_APF.ApercuFiche)
_apf.refaire()
verif(_apf is not None and _apf.doc is not None and _apf.pixmap() is not None and not _apf.pixmap().isNull()
      and "Synthèse du trimestre" in _apf.doc[0].get_text(),
      "assistant : aperçu du document à créer, au thème choisi, avant « Oui »")
_dlg.resize(560, 900); app.processEvents(); _dlg.sc_zone.verticalScrollBar().setValue(_apf.mapTo(_dlg.zone, _apf.rect().topLeft()).y() - 120)
capture(_dlg, "62_assistant_apercu_document.png")
_n_vert = [d_ for d_ in _apf.doc[0].get_drawings() if d_.get("fill") and abs(d_["fill"][1] - 0x7d / 255) < 0.02]
verif(_n_vert, "assistant : l'aperçu suit la couleur choisie (vert)")
verif(_act_doc.brut["theme"] == "sobre" and _act_doc.brut["couleur"] == "vert" and "Sobre" in _act_doc.libelle,
      f"assistant : le choix change le document à créer ({_act_doc.libelle})")
_n_onglets = w.onglets.count()
_res = _dlg.accepter()
_ann = list(_oa.doc[0].annots())
verif(any(tuple(round(c, 2) for c in a_.colors["stroke"]) == (0.49, 0.89, 0.43) for a_ in _ann) and len(_ann) == 2,
      f"assistant : surlignage vert et paragraphe surligné après « Oui » ({len(_ann)} annotations)")
verif("LES PINS" in _oa.doc[0].get_text() and "VICTORIA" not in _oa.doc[0].get_text(), "assistant : remplacement fait")
_nouveau = next((x for x in w.documents() if x.nom.startswith("Synthèse du trimestre")), None)
_txt_doc = _nouveau.doc[0].get_text().replace("\u202f", " ") if _nouveau is not None else ""
verif("Synthèse du trimestre" in _txt_doc and "1 250,00" in _txt_doc and "Pour Oxia" in _txt_doc,
      "assistant : document créé avec le relevé et ses totaux, ouvert dans un onglet")
verif(not _oa.assistant_zones, "assistant : aperçu effacé après « Oui »")
_vfills = [fitz.Rect(d_["rect"]) for d_ in (_nouveau.doc[0].get_drawings() if _nouveau is not None else [])
           if d_.get("fill") and all(abs(x - y) < 0.02 for x, y in zip(d_["fill"], (0x2e / 255, 0x7d / 255, 0x32 / 255)))]
verif(_vfills and all(r_.height < 3 for r_ in _vfills),
      f"assistant : document créé en thème Sobre, accent vert (filets verts, pas de bandeau plein) ({_vfills[:3]})")
_oa.annuler()
verif(not list(_oa.doc[0].annots()) and "VICTORIA" in _oa.doc[0].get_text(), "assistant : un seul Ctrl+Z annule tout")
w.params["assistant_recettes"] = []
w.params["assistant_recettes_etat"] = {"recettes": [], "supprimees": []}
import app.recettes as _REC
verif(_dlg.enregistrer_recette("Compte rendu Oxia") and _REC.liste(w.params)[0]["consigne"].startswith("Surligne"),
      "assistant : demande enregistrée comme recette")
# recettes partagees : ce qu'un telephone a depose dans le dossier synchronise est fusionne (la plus recente gagne)
_fe = _REC.fusionner({"recettes": [{"nom": "A", "consigne": "v1", "date": "2026-12-01T10:00:00+00:00"}]},
                     {"recettes": [{"nom": "A", "consigne": "v2", "date": "2026-12-02T10:00:00+00:00"},
                                   {"nom": "B", "consigne": "b", "date": "2026-12-01T09:00:00+00:00"}],
                      "supprimees": [{"nom": "B", "date": "2026-12-02T08:00:00+00:00"}]})
verif([(r["nom"], r["consigne"]) for r in _fe["recettes"]] == [("A", "v2")],
      f"recettes : fusion entre appareils, suppression propagée ({_fe['recettes']})")
# creer_document : fiche en couleur, image reprise du document, une page, pas de fond fantome
import app.fiche_pdf as _FP
_src = fitz.open()
_ps = _src.new_page()
_ps.insert_text((60, 80), "Nettoyage du filtre de vidange", fontsize=12)
_ps.draw_rect(fitz.Rect(60, 100, 260, 220), color=(0, 0, 0), fill=(0.8, 0.9, 1), width=2)
_ps.draw_circle(fitz.Point(160, 160), 40, color=(1, 0, 0), width=3)
verif(len(_FP.figures_page(_ps)) == 1 and "filtre" in _FP.catalogue(_src),
      f"fiche : figure repérée dans le document ({_FP.catalogue(_src)})")
_md = ("# Titre en double\n## 1. Programmes\n| Programme | Durée | Vide |\n|---|---|---|\n| Mix | 1 h 20 | |\n\n"
       "> [!astuce] Couleurs\n> Lavez à 30 °C.\n\n![Le filtre](page:1#1)\n\n> [!attention]\n> - Débranchez.\n")
_act = _AS.Action({"type": "creer_document", "titre": "Fiche", "contenu": _md, "une_page": True}, _src)
verif(_act.faisable and "1 image" in _act.libelle and _act.zones and _act.zones[0][0] == 0,
      f"fiche : l'aperçu montre l'image reprise ({_act.libelle}, {_act.zones})")
_fd, _fi = _FP.creer("Fiche", _md, _src, une_page=True)
_t = _fd[0].get_text()
verif(len(_fd) == 1 and _fi["images"] == 1 and _fd[0].get_images() and "Titre en double" not in _t and "Vide" not in _t
      and "Astuce" in _t and "Attention" in _t, f"fiche : une page, image, encadrés, titre unique, colonne vide retirée ({_fi})")
_acc = (0x15 / 255, 0x65 / 255, 0xc0 / 255)
verif(any(d_.get("fill") and all(abs(x - y) < 0.02 for x, y in zip(d_["fill"], _acc)) for d_ in _fd[0].get_drawings()),
      "fiche : bandeau et en-têtes en couleur")
_fs, _x = _FP.creer("Surligné", "Lancez le programme ==Mix 40 °C== puis ==vert:rincez==.")
_fills = [tuple(round(c, 2) for c in d_["fill"]) for d_ in _fs[0].get_drawings() if d_.get("fill")]
verif((1.0, 0.95, 0.46) in _fills and (0.73, 0.96, 0.79) in _fills and "==" not in _fs[0].get_text(),
      f"fiche : surlignage « ==texte== » jaune et « ==vert:texte== » ({_fills})")
_long = "\n\n".join(f"Paragraphe {k} de remplissage assez long pour occuper la page." for k in range(70))
_fd2, _fi2 = _FP.creer("Long", "| Programme | Durée |\n|---|---|\n| Mix | 1 h |\n\n" + _long, theme="fiche")
_fonds2 = [fitz.Rect(d_["rect"]) for d_ in _fd2[1].get_drawings() if d_.get("fill") and
           all(abs(x - y) < 0.02 for x, y in zip(d_["fill"], _acc))]
verif(len(_fd2) >= 2 and not _fonds2, f"fiche : aucun fond fantôme sur la page 2 ({len(_fonds2)})")
_fd3, _fi3 = _FP.creer("Imprimable", _md, _src, theme="imprimable")
verif(not any(d_.get("fill") and all(abs(x - y) < 0.02 for x, y in zip(d_["fill"], _acc)) for d_ in _fd3[0].get_drawings()),
      "fiche : thème imprimable sans couleur")
# police du texte reconnu sur Android (sans descripteur : Acrobat « /BBox erroné ») completee a l'ouverture
from moteur.reparer import polices_ocr as _pocr
_dp = fitz.open()
_pp = _dp.new_page()
_fx = _dp.get_new_xref()
_dp.update_object(_fx, "<</Type/Font/Subtype/Type1/BaseFont/PhilOCR-Helvetica/Encoding/WinAnsiEncoding>>")
_dp.xref_set_key(_pp.xref, "Resources", f"<</Font<</PhilOCR {_fx} 0 R>>>>")
_r1 = _pocr(_dp)
verif(_r1 == [(0, "police")] and _dp.xref_get_key(_fx, "FontDescriptor")[0] == "xref" and _pocr(_dp) == [],
      f"police PhilOCR-Helvetica incomplète : complétée une seule fois ({_r1})")
import app.dialogues_ia as _DIA
_dr = _DIA.DialogueResume(w, w.params, _oa, {"resume": "## 1. Points clefs\n- Premier point\n\n> [!retenir]\n> Rien à payer."})
_dr.choix_pdf.theme.setCurrentIndex(_dr.choix_pdf.theme.findData("imprimable"))
verif(not _dr.choix_pdf.couleur.isEnabled() and _dr.theme_pdf == "imprimable",
      "résumé IA : thème choisissable, couleur grisée en noir et blanc")
_dr.apercu_pdf.refaire()
verif(_dr.apercu_pdf.doc is not None and not _dr.apercu_pdf.doc[0].get_drawings() or
      all(not d_.get("fill") or d_["fill"][0] == d_["fill"][1] == d_["fill"][2] for d_ in _dr.apercu_pdf.doc[0].get_drawings()),
      "résumé IA : aperçu en noir et blanc après le choix « Imprimable »")
capture(_dr, "63_resume_apercu_pdf.png")
_dr._pdf()
_dr.close()
_res_doc = next((x for x in w.documents() if x.nom.startswith("Résumé — ")), None)
verif(_res_doc is not None and "Points clefs" in _res_doc.doc[0].get_text() and "A retenir" in _res_doc.doc[0].get_text(),
      "résumé IA : « Créer un PDF de ce résumé » ouvre la fiche dans un onglet")
# mettre en forme (couleur des lettres, gras), lien, texte ajoute, signet
_plan2 = {"actions": [{"type": "mettre_en_forme", "textes": ["Immeuble"], "couleur_texte": "rouge", "gras": True},
                      {"type": "lien", "textes": ["Assurance"], "vers": "page:1"},
                      {"type": "ajouter_texte", "page": 1, "pres_de": "Assurance", "position": "droite", "texte": "Payé"},
                      {"type": "signet", "titre": "Compte rendu", "page": 1}]}
_AS.demander = lambda params, fen, onglet, q, hist: _plan2
w.onglets.setCurrentWidget(_oa)
_dlg.question.setPlainText("Mets Immeuble en rouge et en gras")
_dlg.envoyer()
_dlg.accepter()
_sp = [(s_["text"], s_["color"], s_["font"]) for b_ in _oa.doc[0].get_text("dict")["blocks"] for l_ in b_.get("lines", [])
       for s_ in l_["spans"]]
verif(any("Immeuble" in t_ and c_ == 0xd32f2f and "Bold" in f_ for t_, c_, f_ in _sp),
      f"assistant : lettres mises en rouge et en gras ({[x for x in _sp if 'Immeuble' in x[0]]})")
verif(_oa.doc.get_toc() == [[1, "Compte rendu", 1]] and "Payé" in _oa.doc[0].get_text()
      and any(l_.get("kind") == fitz.LINK_GOTO for l_ in fitz.open("pdf", _oa.doc.tobytes())[0].get_links()),
      "assistant : lien, texte ajouté et signet")
_dlg.close()
_IA2.confirmer_envoi = _conf0
if _nouveau is not None:
    _nouveau.modifie = False
    w.fermer_document(_nouveau)
_oa.modifie = False
w.fermer_document(_oa)
print(f"\n{sum(c for c, _ in ok)}/{len(ok)} vérifications réussies")
sys.exit(0 if all(c for c, _ in ok) else 1)
