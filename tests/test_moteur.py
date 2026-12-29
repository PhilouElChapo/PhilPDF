"""Test du moteur Modifier sur un PDF fabrique a la volee (aucun fichier personnel)."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import annotations  # noqa: F401  (erreurs lisibles sur GitHub)
os.environ["PHILPDF_LANGUE"] = "fr"       # les tests verifient les textes francais
import pymupdf as fitz
from moteur.modifier import Editeur

d = fitz.open()
p = d.new_page()
p.insert_text((72, 100), "Net à payer : 130,00 EUR", fontname="hebo", fontsize=12)
p.insert_text((72, 130), "Facture du 10-05-2026", fontname="helv", fontsize=10)
src = os.path.join(tempfile.mkdtemp(), "test.pdf")
d.save(src)

e = Editeur(src)
e.remplacer(0, "Net à payer", "Montant payé")
e.remplacer(0, "10-05-2026", "10-09-2026")
out = src.replace(".pdf", "_ok.pdf")
e.enregistrer(out)
t = fitz.open(out)[0].get_text()
assert "Montant payé : 130,00 EUR" in t, t
assert "10-09-2026" in t, t
polices = {f[3] for f in fitz.open(out)[0].get_fonts()}
assert polices <= {"Helvetica", "Helvetica-Bold"}, polices
print("Moteur Modifier : OK (", "; ".join(e.journal), ")")

# autre methode (bouton « ↻ », celle de PhilPDF Android) : lettres seules retirees, police d'origine, cadre garde
from moteur import methode_lignes
d = fitz.open()
p = d.new_page()
p.draw_rect(fitz.Rect(60, 60, 400, 100), color=(0, 0, 0), fill=(0.9, 0.95, 1))
p.insert_text((72, 85), "Avis d'opération de virement", fontname="hebo", fontsize=14)
src2 = os.path.join(tempfile.mkdtemp(), "avis.pdf")
d.save(src2)
d = fitz.open(src2)
para = Editeur(d).paragraphe_a(0, fitz.Point(80, 80))
assert para, "paragraphe non trouve"
res = methode_lignes.reecrire(d, 0, para, "Avis de virement modifié")
t = d[0].get_text()
assert "Avis de virement modifié" in t and "opération" not in t, t
assert res["originale"] and res["police"] == "Helvetica-Bold", res
pix = d[0].get_pixmap(clip=fitz.Rect(300, 70, 390, 90))
assert pix.pixel(40, 10)[:3] != (255, 255, 255), "le fond bleu du cadre doit rester"
print("Autre methode (Android) : OK (", res, ")")

# --- fichier abime par une ancienne version Android : debris dans Contents, retires sans rien perdre
from moteur import reparer
d = fitz.open()
p = d.new_page()
p.insert_text((72, 100), "Texte garde", fontsize=20)
x = p.get_contents()[0]
d.xref_set_key(p.xref, "Contents", f"[<00000000B0EC00>{x} 0 R<00000000B0EC00><00000000B0EC00>]")
src3 = os.path.join(tempfile.mkdtemp(), "abime.pdf")
d.save(src3)
d = fitz.open(src3)
assert reparer.debris(d) == [(0, "contenu")], "debris non vus"
assert d.xref_get_key(d[0].xref, "Contents") == ("array", f"[{x} 0 R]"), d.xref_get_key(d[0].xref, "Contents")
assert "Texte garde" in d[0].get_text() and reparer.debris(d) == []
print("Debris d'Android retires : OK")

# --- image rangee dans un sous-objet (PDF Mac, InDesign...) : tourner, retourner, recadrer, deplacer
import numpy as np
from moteur import retouche as R, dessins
src = fitz.open()
sp = src.new_page(width=300, height=200)
pm = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 40), False)
pm.set_rect(fitz.IRect(0, 0, 30, 40), (220, 30, 30))
pm.set_rect(fitz.IRect(30, 0, 60, 40), (30, 30, 220))
sp.insert_image(fitz.Rect(50, 50, 250, 150), pixmap=pm)
d = fitz.open()
p = d.new_page(width=400, height=300)
p.show_pdf_page(fitz.Rect(50, 50, 350, 250), src, 0)          # l'image est dans un sous-objet de la page
ed = Editeur(d)
x = ed.images(0)[0][0]
assert any(im[9] for im in d[0].get_images(full=True)), "image attendue dans un sous-objet"
ed.tourner_image(0, x, 90)
assert abs(ed.geometrie_image(0, x)[3] - 90) < 0.5, ed.geometrie_image(0, x)
ed.tourner_image(0, x, -90)
ed.retourner_image(0, x, True)
r = ed.images(0)[0][1]
pix = d[0].get_pixmap(clip=fitz.Rect(r.x0 + 5, r.y0 + 5, r.x0 + 15, r.y0 + 15))
assert pix.pixel(2, 2)[2] > 150 and pix.pixel(2, 2)[0] < 100, ("apres miroir, le bleu doit etre a gauche", pix.pixel(2, 2))
img = R.depuis_pdf(d, x)
nx = ed.recadrer_image(0, x, (0, 0, img.shape[1] // 2, img.shape[0]), img)
r2 = next(rr for xx, rr in ed.images(0) if xx == nx)
# image retournee : la moitie gauche des pixels est a droite sur la page, et y reste
assert abs(r2.width - r.width / 2) < 2 and abs(r2.x1 - r.x1) < 2, (r, r2)
ed.deplacer_image(0, nx, fitz.Rect(10, 10, 60, 60))
assert abs(next(rr for xx, rr in ed.images(0) if xx == nx).x0 - 10) < 1
print("Image dans un sous-objet : tournee, retournee, recadree, deplacee : OK")

# --- dessin vectoriel (schema) : choisi comme un objet, deplace sans changer d'aspect, tourne, supprime
d = fitz.open()
p = d.new_page()
p.draw_rect(fitz.Rect(100, 100, 200, 160), color=(0, 0, 0), fill=(0.8, 0.8, 0.8), width=1.5)
p.draw_line(fitz.Point(100, 130), fitz.Point(200, 130), color=(0, 0, 0))
p.draw_circle(fitz.Point(400, 600), 30, color=(1, 0, 0), fill=(0, 0, 1))
g = dessins.groupes(p)
assert len(g) == 2, g
avant = np.frombuffer(p.get_pixmap(dpi=40).samples, np.uint8).astype(int)
for r in g:
    dessins.deplacer(d[0], r, r)
apres = np.frombuffer(d[0].get_pixmap(dpi=40).samples, np.uint8).astype(int)
assert np.abs(avant - apres).mean() < 0.5, np.abs(avant - apres).mean()
cadre = next(r for r in dessins.groupes(d[0]) if r.x0 < 300)
nouveau = dessins.deplacer(d[0], cadre, cadre + (200, 300, 200, 300))
assert any(abs(r.x0 - nouveau.x0) < 2 for r in dessins.groupes(d[0])), "dessin deplace introuvable"
dessins.tourner(d[0], nouveau, 90)
dessins.supprimer(d[0], next(r for r in dessins.groupes(d[0]) if r.y0 > 500 and r.x0 > 350))
assert len(dessins.groupes(d[0])) == 1
print("Dessins vectoriels : deplaces, tournes, supprimes : OK")

# --- dessins avec degrades et motifs : deplaces tels qu'ecrits dans le PDF (rien n'est redessine ni perdu)
d = fitz.open()
p = d.new_page(width=420, height=300)
fn = d.get_new_xref(); d.update_object(fn, "<</FunctionType 2/Domain[0 1]/C0[0.1 0.3 0.9]/C1[1 0.8 0.1]/N 1>>")
sh = d.get_new_xref(); d.update_object(sh, f"<</ShadingType 2/ColorSpace/DeviceRGB/Coords[40 160 160 260]/Function {fn} 0 R/Extend[true true]>>")
sh2 = d.get_new_xref(); d.update_object(sh2, f"<</ShadingType 3/ColorSpace/DeviceRGB/Coords[260 210 0 260 210 60]/Function {fn} 0 R/Extend[true true]>>")
pat = d.get_new_xref(); d.update_object(pat, f"<</PatternType 2/Shading {sh2} 0 R/Matrix[1 0 0 1 0 0]>>")
c = d.get_new_xref(); d.update_object(c, "<<>>")
d.update_stream(c, b"q 40 160 120 100 re W n /Sh1 sh Q 0 0 0 RG 2 w 40 160 120 100 re S\nq /Pattern cs /P1 scn 200 150 120 120 re f Q")
d.xref_set_key(p.xref, "Contents", f"{c} 0 R")
d.xref_set_key(p.xref, "Resources", f"<</Shading<</Sh1 {sh} 0 R>>/Pattern<</P1 {pat} 0 R>>>>")
g = dessins.groupes(d[0])
assert any(abs(r.x0 - 200) < 1 and abs(r.y0 - 30) < 1 for r in g), ("degrade seul (motif) choisi comme un dessin", g)
def _px(page):
    pm = page.get_pixmap(dpi=72)
    return np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n).astype(int)
av = _px(d[0])
for r in g:
    dessins.deplacer(d[0], r, fitz.Rect(r) + (10, 20, 10, 20) if r.x0 < 100 else fitz.Rect(r) + (60, 100, 60, 100))
ap = _px(d[0])
assert np.abs(av[40:140, 40:160] - ap[60:160, 50:170]).mean() < 1, "le degrade suit le dessin"
assert np.abs(av[30:150, 200:320] - ap[130:250, 260:380]).mean() < 1, "le motif suit le dessin"
dessins.tourner(d[0], fitz.Rect(260, 130, 380, 250), 90)
ap2 = _px(d[0])
assert ap2[190, 320, 2] > 150 and ap2[190, 320, 0] < 120, "centre du degrade tourne : toujours bleu"
print("Dessins avec degrades et motifs : deplaces et tournes sans rien perdre : OK")

# --- retouche : « Effacer » sur le fond d'un scan choisi a la baguette (grande zone) : rapide, et pas noirci
import time as _t
_img = np.full((2300, 1650, 4), 255, np.uint8)
_img[500:540, 200:900, :3] = 0                                     # une ligne de « texte » noir
_m = R.baguette(_img, 10, 10, 30)
_d0 = _t.time()
_o = R.effacer(_img, _m, "fond")
assert _t.time() - _d0 < 5 and _o[:, :, :3][_m].mean() > 240, ("grande zone : remplie de sa couleur", _t.time() - _d0)
assert _o[520, 500, 0] == 0, "le texte hors zone reste"
print("Retouche, grande zone effacee : OK")

# --- numeriser depuis des photos (comme Android) : feuille penchee sur une table sombre, avec une ombre
import cv2 as _cv
from moteur import photo_doc as _P
_img = np.full((1600, 1200, 3), (40, 50, 60), np.uint8)
_img[250:1350, 200:1000] = (225, 232, 235)
_cv.putText(_img, "FACTURE", (280, 550), _cv.FONT_HERSHEY_SIMPLEX, 3, (40, 40, 40), 8)
_img = _cv.warpAffine(_img, _cv.getRotationMatrix2D((600, 800), 6, 1), (1200, 1600), borderValue=(40, 50, 60))
_img = (_img * np.linspace(0.6, 1, 1200)[None, :, None]).astype(np.uint8)
_c = _P.coins(_img)
_l = np.linalg.norm(_c[1] - _c[0])
assert 700 < _l < 950, ("coins de la feuille", _c)
_pg = _P.redresser(_img, _c)
assert _pg.shape[0] > _pg.shape[1]
_nb = _P.ameliorer(_pg, "nb")
assert set(np.unique(_nb)) <= {0, 255} and (_nb == 255).mean() > 0.8, "noir et blanc net, fond blanc"
_d = _P.pdf([_P.octets(_nb, "nb"), _P.octets(_P.ameliorer(_pg, "email"), "email")])
assert len(_d) == 2 and abs(_d[0].rect.width - 595) < 1
print("Numeriser depuis des photos : bords, redressement, modeles, PDF : OK")

# --- lecture fluide : titre, paragraphe recousu (mot coupe), gras, numero de page laisse
from moteur import fluide as _F
_d = fitz.open()
_p = _d.new_page()
_p.insert_text((72, 80), "Grand titre", fontsize=24, fontname="hebo")
_p.insert_text((72, 120), "Ceci est un paragraphe assez long qui con-", fontsize=11)
_p.insert_text((72, 133), "tinue sur la ligne suivante.", fontsize=11)
_p.insert_text((72, 200), "Second paragraphe, bien separe.", fontsize=11)
_p.insert_text((290, 830), "12", fontsize=9)
_b, _s = _F.page(_p)
assert not _s and _b[0] == ("titre", 1, "Grand titre"), _b[:1]
_paras = [b for b in _b if b[0] == "para"]
_t0 = "".join(m[0] for m in _paras[0][2])
assert len(_paras) == 2 and "qui continue sur la ligne" in _t0, _paras
assert not any("".join(m[0] for m in b[2]).strip() == "12" for b in _paras), "numero de page laisse"
assert _F.page(_d.new_page())[1], "page vide : scannee"
print("Lecture fluide : titre, paragraphes, numero de page : OK")
# traduction de la lecture fluide : textes dans l'ordre, puis remis a leur place
_tx = _F.textes(_b)
assert _tx[0] == "Grand titre" and len(_tx) == len([b for b in _b if b[0] in ("titre", "para")])
_r = _F.remplacer(_b, ["Big title"] + ["X"] * (len(_tx) - 1))
assert _r[0] == ("titre", 1, "Big title") and all(b[2] == [("X", False, False)] for b in _r if b[0] == "para")
# Magnificence IA : apercu sur le poste comme Couleur, envoi en JPEG reduit, reponse relue
import numpy as _np
_img = _np.full((3000, 2000, 3), 200, _np.uint8)
assert _P.ameliorer(_img, "magnificence").shape[0] == 2200
_j = _P.jpeg_envoi(_img)
assert _j[:2] == b"\xff\xd8" and max(_P.decoder(_j).shape[:2]) == 2000
print("Lecture fluide traduite, Magnificence IA (apercu, envoi) : OK")
# formulaire : une etiquette courte (« Mme ») n'est pas collee aux lignes du dessous ; un texte pose sur des
# pointilles se deplace seul, sans emporter ni effacer les pointilles
from moteur.modifier import Editeur as _Ed
_d = fitz.open()
_p = _d.new_page()
_p.insert_text((60, 100), "Mme", fontsize=11)
_p.insert_text((40, 116), "Prénom(s) :", fontsize=11)
_p.insert_text((40, 132), "Nom d'usage ou nom marital :", fontsize=11)
_p.insert_text((40, 180), "Ville de naissance : " + "." * 90, fontsize=11)
_e = _Ed(_d)
assert _e.paragraphe_a(0, fitz.Point(66, 97))["texte"] == "Mme"
_n0 = _p.get_text().count(".")
_e.ajouter_texte(0, fitz.Point(150, 176), "Cannes", 11)
_z = next(l["bbox"] for b in _p.get_text("dict")["blocks"] for l in b.get("lines", []) if "".join(s["text"] for s in l["spans"]).strip() == "Cannes")
_e.deplacer_ligne(0, _z, 30, -12)
_t = _p.get_text()
assert _t.count(".") == _n0 and "Ville de naissance" in _t, (_t.count("."), _n0)
_c = next(l["bbox"] for b in _p.get_text("dict")["blocks"] for l in b.get("lines", []) if "Cannes" in "".join(s["text"] for s in l["spans"]))
assert abs(_c[0] - 180) < 1 and _c[1] < _z[1] - 10, _c
print("Formulaire : etiquette courte a part, texte sur pointilles deplace seul : OK")
# texte ordinaire : la couleur choisie ne va qu'aux lettres selectionnees (« DELAYE » en rouge, le reste noir)
_d = fitz.open()
_p = _d.new_page()
_p.insert_text((72, 100), "M. DELAYE PHILIPPE", fontname="helv", fontsize=11)
_p.insert_text((72, 114), "PHARMACIEN", fontname="helv", fontsize=11)
_e = _Ed(_d)
_pa = dict(_e.paragraphe_a(0, fitz.Point(80, 97)), num=0)
_t, _i = _e.caracteres_paragraphe(_pa)
_cs = _e.couleurs_paragraphe(_pa)
assert _cs and len(_cs) == len(_t) and set(_cs) == {(0.0, 0.0, 0.0)}, _cs
_k = _t.index("DELAYE")
_fm = [None] * len(_t)
for _j in range(_k, _k + 6):
    _fm[_j] = {"gras": False, "italique": False, "souligne": False, "barre": False, "couleur": (0.85, 0.1, 0.1)}
_e.modifier_paragraphe(0, _pa, _t, formats=_fm)
_sp = [(s["text"].strip(), s["color"]) for b in _p.get_text("dict")["blocks"] for l in b.get("lines", [])
       for s in l["spans"] if s["text"].strip()]
assert ("DELAYE", 0xd91a1a) in _sp and all(c == 0 for x, c in _sp if x != "DELAYE"), _sp
print("Couleur d'une partie d'un texte ordinaire : OK")
# biffer par recherche et par categorie ; informations masquees
from moteur import biffage as _B, assainir as _A
_d = fitz.open()
_p = _d.new_page()
for _i, _t in enumerate(["Gestionnaire : Jean Martin, jean.martin@exemple.fr", "Tél. 06 12 34 56 78 ou +33 4 93 00 00 00",
                         "IBAN FR76 3000 6000 0112 3456 7890 189", "Carte 4970 1012 3456 7893, faux 1234 5678 9012 3456",
                         "Sécu 1 73 02 06 088 123 45", "Le 26/11/2026, la gestion du dossier", "Compte rendu de GESTION"]):
    _p.insert_text((50, 80 + 20 * _i), _t, fontname="helv", fontsize=10)
_tr = _B.trouver(_d, "gestion", list(_B.CATEGORIES), mots_entiers=True)
_vu = {(x["categorie"], x["texte"]) for x in _tr}
for _att in [("courriel", "jean.martin@exemple.fr"), ("telephone", "06 12 34 56 78"), ("telephone", "+33 4 93 00 00 00"),
             ("iban", "FR76 3000 6000 0112 3456 7890 189"), ("carte", "4970 1012 3456 7893"),
             ("secu", "1 73 02 06 088 123 45"), ("date", "26/11/2026"), ("texte", "gestion"), ("texte", "GESTION")]:
    assert _att in _vu, (_att, _vu)
assert ("carte", "1234 5678 9012 3456") not in _vu and ("texte", "Gestion") not in _vu, _vu   # Luhn ; mots entiers
assert ("texte", "Gestion") in {(x["categorie"], x["texte"]) for x in _B.trouver(_d, "gestion", mots_entiers=False)}
print("Biffer par recherche et par catégorie : OK")
_d = fitz.open()
_p = _d.new_page()
_p.insert_text((50, 50), "visible")
_p.insert_text((50, 80), "texte cache", render_mode=3)
_d.set_metadata({"author": "Jean Martin", "producer": "Logiciel X"})
_d.embfile_add("secret.txt", b"abc")
_p.add_text_annot((100, 100), "note")
_p.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(10, 10, 40, 20), "uri": "https://exemple.fr"})
_d.xref_set_key(_p.xref, "PieceInfo", "<</Illustrator<</Private 1>>>>")
_d.xref_set_key(_d.pdf_catalog(), "OpenAction", "<</S/JavaScript/JS(app.alert\\(1\\))>>")
_an = _A.analyser(_d)
assert set(_an) >= {"metadonnees", "pieces_jointes", "scripts", "commentaires", "texte_invisible", "donnees_privees", "liens"}, _an
_A.nettoyer(_d, [k for k, v in _A.ELEMENTS.items() if v[1]])
_d2 = fitz.open("pdf", _d.tobytes(garbage=4))
assert set(_A.analyser(_d2)) == {"liens"}, _A.analyser(_d2)
assert _d2[0].get_text().strip() == "visible" and not (_d2.metadata or {}).get("author")
print("Supprimer les informations masquées : OK")


# Gras demande sur une police absente du PC (DejaVu sous Windows) : police du document si elle a toutes les
# lettres, sinon police courante du PC ; aucune lettre perdue (« Pr t » au lieu de « Prêt »).
def _gras_sans_police():
    import glob
    reg = (glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True) or [None])[0]
    gras = (glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True) or [None])[0]
    if not reg or not gras:
        print("Gras sans police installée : ignoré (DejaVu absente)")
        return
    d = fitz.open()
    p = d.new_page()
    p.insert_font(fontname="R", fontfile=reg)
    p.insert_font(fontname="B", fontfile=gras)
    p.insert_text((72, 100), "PRÊT RELAIS", fontname="B", fontsize=9)
    p.insert_text((72, 112), "Prêt bancaire adossé à la part de chacun.", fontname="R", fontsize=9)
    d.subset_fonts()
    d = fitz.open("pdf", d.tobytes())
    from moteur.modifier import Editeur
    ed = Editeur(d)
    para = ed.paragraphe_a(0, fitz.Point(75, 109))
    nouveau = para["texte"].replace("Prêt bancaire", "Prêt hypothécaire")
    fm = [{"gras": j < 17} for j in range(len(nouveau))]
    var = lambda sp, g, i: gras if (sp or {}).get("font") == "Helvetica" and g and not i else None   # noqa: E731
    res = ed.modifier_paragraphe(0, para, nouveau, formats=fm, variante=var)
    t = d[0].get_text()
    spans = [s for b in d[0].get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]
             if "hypoth" in s["text"]]
    assert "Prêt hypothécaire adossé" in t.replace("\n", " "), t
    assert spans and all("Bold" in s["font"] for s in spans), spans
    assert not res.get("variantes_manquantes"), res
    print("Gras sans police installée : police de remplacement, aucune lettre perdue : OK")


_gras_sans_police()

# --- police reduite qui annonce toutes les lettres mais n'en dessine que quelques-unes (PDF deja enregistre par
# PhilPDF ou PyMuPDF) : « à », « é », « ç » tapes doivent apparaitre, et rester apres un second passage
import glob as _glob
_dv = (_glob.glob("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") + _glob.glob("C:/Windows/Fonts/arial.ttf"))
if _dv:
    import tempfile as _tf
    _dossier = _tf.mkdtemp()
    _d = fitz.open(); _p = _d.new_page(); _p.insert_font(fontname="R", fontfile=_dv[0])
    _p.insert_text((72, 100), "Bonjour Paris, le dossier est complet.", fontname="R", fontsize=11)
    _d.subset_fonts(); _src = os.path.join(_dossier, "reduite.pdf"); _d.save(_src); _d.close()

    def _encre(page, ch):
        """Chaque occurrence de ch est vraiment dessinee (des pixels sombres dans sa boite)."""
        vus = 0
        for b in page.get_text("rawdict")["blocks"]:
            for l in b.get("lines", []):
                for sp in l["spans"]:
                    for c in sp["chars"]:
                        if c["c"] == ch:
                            pm = page.get_pixmap(dpi=200, clip=fitz.Rect(c["bbox"]))
                            if min(pm.samples) > 128:
                                return False
                            vus += 1
        return vus > 0
    _e = Editeur(fitz.open(_src))
    _pa = _e.paragraphe_a(0, fitz.Point(100, 97))
    # (Arial de Windows : l'espace revient en espace insecable, la table de la police reduite les confond)
    _e.modifier_paragraphe(0, _pa, _pa["texte"].replace("\xa0", " ").replace("Bonjour Paris", "Bonjour à Paris"))
    _e1 = os.path.join(_dossier, "e1.pdf"); _e.enregistrer(_e1)
    _d1 = fitz.open(_e1)
    if not _encre(_d1[0], "à"):                       # de quoi comprendre sur la machine ou ca echoue
        import moteur.modifier as _MM
        _ds = fitz.open(_src)
        for _f in _ds[0].get_fonts(full=True):
            _pp = _MM.PolicePDF(_ds, _f[0], _f[4])
            print("DIAG police", _f, "annonce à :", "à" in _pp.code_of, "code", _pp.code_of.get("à"),
                  "lettres", len(_pp.code_of))
            _desc = int(_ds.xref_get_key(_f[0], "DescendantFonts")[1].strip("[] ").split()[0])
            _fd = int(_ds.xref_get_key(_desc, "FontDescriptor")[1].split()[0])
            print("DIAG desc", _ds.xref_object(_desc)[:400].replace("\n", " "))
            print("DIAG fd", _ds.xref_object(_fd)[:400].replace("\n", " "))
            _pr = _MM._glyphes_presents(_ds, _f[0], "Type0", _fd)
            print("DIAG verif", _pr, _pr and [(c, _pr(_pp.codes_of.get(c, [0])[0], c)) for c in "aBàé"])
        print("DIAG journal", _e.journal)
        print("DIAG apres", [(sp["font"], sp["text"]) for b in _d1[0].get_text("dict")["blocks"] for l in b.get("lines", [])
                             for sp in l["spans"]][:12], [(f[3], f[4]) for f in _d1[0].get_fonts()])
    assert _encre(_d1[0], "à"), "« à » invisible (glyphe absent de la police reduite)"
    _e = Editeur(_d1)
    _pa = _e.paragraphe_a(0, fitz.Point(100, 97))
    assert _pa["texte"].replace("\xa0", " ").startswith("Bonjour à Paris"), _pa["texte"]
    _e.modifier_paragraphe(0, _pa, _pa["texte"].replace("\xa0", " ").replace("complet", "complété, reçu"))
    _e2 = os.path.join(_dossier, "e2.pdf"); _e.enregistrer(_e2)
    _d2 = fitz.open(_e2)
    assert all(_encre(_d2[0], c) for c in "àéç"), "accents perdus au second passage"
    print("Police reduite : lettres accentuees dessinees, aussi apres un second passage : OK")

# --- filigrane texte non marque (« DUPLICATA » en diagonale, 150 pt) : lui seul est retire, tout le reste du
# texte reste ; une mention verticale en marge n'est pas proposee comme filigrane
from moteur import objets as _obj
_d = fitz.open()
for _k in range(2):
    _p = _d.new_page()
    for _i in range(40):
        _p.insert_text((50, 60 + 18 * _i), f"Ligne {_i} : consommation 953 kWh, montant 312,55 EUR", fontsize=10)
    _p.insert_text((20, 700), "Mention legale verticale en marge", fontsize=6, rotate=90)
    _p.insert_text((110, 720), "DUPLICATA", fontsize=70, color=(0.7, 0.7, 0.7), morph=(fitz.Point(110, 720), fitz.Matrix(55)))
_cand = _obj.filigranes_texte_probables(_d)
assert _cand and _cand[0] == "DUPLICATA" and not any("verticale" in c for c in _cand), _cand
_avant = [pg.get_text().replace("DUPLICATA", "").split() for pg in _d]
_perdues = _obj.retirer_texte_penche(_d, "DUPLICATA")
_apres = [pg.get_text().split() for pg in _d]
assert _perdues == 0 and _avant == _apres and not any("DUPLICATA" in pg.get_text() for pg in _d), (_perdues, len(_avant[0]), len(_apres[0]))
print("Filigrane DUPLICATA retire seul, tout le texte garde, mention verticale non proposee : OK")

# --- page numerisee (une seule grande image, texte reconnu par l'OCR) : les photos sont trouvees une par une dans
# l'image, nommees par le titre au-dessus ; le texte et les filets du tableau n'en sont pas
from app.fiche_pdf import figures_page as _figs
_src = fitz.open(); _sp = _src.new_page()
for _i in range(12):
    _sp.insert_text((40, 120 + 16 * _i), f"60801{_i:02d}  8014579583{_i:03d}  +1,50  100", fontsize=9)
    _sp.draw_line((40, 124 + 16 * _i), (300, 124 + 16 * _i), color=(0.6, 0.7, 0.9), width=0.5)
_sp.insert_text((400, 112), "GIO", fontsize=14)
_sp.draw_oval(fitz.Rect(360, 120, 520, 190), color=(0.1, 0.2, 0.6), fill=(0.15, 0.3, 0.8))
_sp.insert_text((400, 262), "CHRIS", fontsize=14)
_sp.draw_rect(fitz.Rect(370, 270, 510, 330), color=None, fill=(0.1, 0.1, 0.1))
_pix = _sp.get_pixmap(dpi=150)
_scan = fitz.open(); _pg = _scan.new_page(width=_sp.rect.width, height=_sp.rect.height)
_pg.insert_image(_pg.rect, pixmap=_pix)
for _w in _sp.get_text("words"):                     # couche de texte invisible, comme apres l'OCR
    _pg.insert_text((_w[0], _w[3]), _w[4], fontsize=9, render_mode=3)
_f = _figs(_pg)
assert len(_f) == 2 and [f["pres"] for f in _f] == ["GIO", "CHRIS"], [(f["rect"], f["pres"]) for f in _f]
assert all(f["rect"].x0 > 330 for f in _f), "le tableau ne doit pas etre pris pour une photo"
assert fitz.Rect(360, 120, 520, 190) in _f[0]["rect"] + (1, 1, -1, -1) or _f[0]["rect"].contains(fitz.Rect(362, 122, 518, 188))
print("Page numerisee : photos trouvees une par une, nommees, sans le tableau : OK")

# --- meme chose quand le scan ne couvre qu'une partie de la page, avec un bandeau de couleur non lu par l'OCR
# (« Optique ») et un grand titre lu par l'OCR (« 02. LUNETTES ») : ni l'un ni l'autre ne sont des photos
_src = fitz.open(); _sp = _src.new_page(width=595, height=500)
_sp.draw_rect(fitz.Rect(20, 20, 150, 60), color=None, fill=(0.12, 0.35, 0.75))
_sp.insert_text((50, 46), "Optique", fontsize=14, color=(1, 1, 1))
_sp.insert_text((40, 112), "02. LUNETTES", fontsize=30, color=(0.1, 0.3, 0.7))
for _i in range(12):
    _sp.insert_text((40, 150 + 16 * _i), f"60801{_i:02d}  8014579583{_i:03d}  +1,50  100", fontsize=9)
_sp.insert_text((400, 132), "RITA", fontsize=14)
_sp.draw_rect(fitz.Rect(360, 140, 520, 210), color=(0.8, 0.1, 0.15), width=3)
_sp.draw_oval(fitz.Rect(380, 160, 440, 200), color=(0.75, 0.1, 0.1), width=4)
_sp.draw_rect(fitz.Rect(370, 220, 510, 260), color=None, fill=(0.85, 0.2, 0.3))
_pix = _sp.get_pixmap(dpi=150)
_scan = fitz.open(); _pg = _scan.new_page(width=595, height=842)
_pg.insert_image(fitz.Rect(0, 0, 595, 500), pixmap=_pix)
for _w in _sp.get_text("words"):
    if _w[4] != "Optique":                          # le bandeau n'a pas ete lu par l'OCR
        _pg.insert_text((_w[0], _w[3]), _w[4], fontsize=max(6, (_w[3] - _w[1]) * 0.8), render_mode=3)
_f = _figs(_pg)
assert len(_f) == 1 and _f[0]["pres"] == "RITA" and _f[0]["rect"].x0 > 330, [(f["rect"], f["pres"]) for f in _f]
print("Scan sur une partie de la page, bandeau et grand titre ecartes : OK")

# --- apres « Reconnaitre le texte » : chaque photo devient une image a part (un clic en mode Modifier n'en prend
# qu'une), le fond est blanchi dessous, la page garde son aspect, le nom au-dessus et le tableau restent du texte
from moteur.scan import separer_photos as _sep
_avant_txt = _pg.get_text("words")
_rendu0 = _pg.get_pixmap(dpi=40)
assert _sep(_pg) == 1
_pg = fitz.open("pdf", _scan.tobytes())[0]           # relu comme a l'ouverture du fichier reconnu
_imgs = sorted(_pg.get_image_info(), key=lambda i: fitz.Rect(i["bbox"]).get_area())
assert len(_imgs) == 2 and fitz.Rect(_imgs[0]["bbox"]).x0 > 330, _imgs
assert "RITA" in _pg.get_text() and len(_pg.get_text("words")) == len(_avant_txt)
_rendu1 = _pg.get_pixmap(dpi=40)
import numpy as _np
_ecart = _np.abs(_np.frombuffer(_rendu0.samples, _np.uint8).astype(int) - _np.frombuffer(_rendu1.samples, _np.uint8)).mean()
assert _ecart < 2, _ecart
_texte = fitz.open(); _tp = _texte.new_page()
_tp.insert_text((50, 80), "Lettre sans photo", fontsize=12)
assert _sep(_tp) == 0
print("Photos du scan separees en images, page identique, texte garde : OK")

