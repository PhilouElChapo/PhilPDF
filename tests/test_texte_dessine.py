"""Texte dessine (lettres converties en contours, comme un PDF imprime par certains pilotes) et scans :
- l'OCR garde une page qui n'est pas un scan exactement telle quelle (seul le texte invisible s'ajoute) ;
- « Modifier » sur ce texte le reconnait et le reecrit : un titre en gras reste en gras, un paragraphe normal reste
  normal, les filets gris d'un tableau restent gris ;
- un scan est redresse et garde en nuances de gris par defaut ; en noir et blanc pur seulement sur demande.
Exemple neutre : Jean Martin."""
import os, sys, tempfile
racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, racine)
os.environ.setdefault("PHILPDF_TESSDATA", os.path.join(racine, "tessdata"))
import numpy as np
import pymupdf as fitz
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from moteur import scan, texte_ocr
from moteur.modifier import Editeur

ok_total, n_total = 0, 0


def verif(cond, texte):
    global ok_total, n_total
    n_total += 1
    ok_total += bool(cond)
    print("OK   " if cond else "ECHEC", texte)


if not scan.tesseract_exe():
    print("Tesseract absent : test saute")
    sys.exit(0)

POLICES = os.path.join(racine, "fonts")


class _Plume(BasePen):
    """Contours d'une lettre (unites de la police) -> dessin PyMuPDF a la bonne place et a la bonne taille."""

    def __init__(self, glyphes, forme, x, y, k):
        super().__init__(glyphes)
        self.f, self.x, self.y, self.k, self.cur = forme, x, y, k, None

    def _p(self, pt):
        return fitz.Point(self.x + pt[0] * self.k, self.y - pt[1] * self.k)

    def _moveTo(self, pt):
        self.cur = self._p(pt)

    def _lineTo(self, pt):
        p = self._p(pt)
        self.f.draw_line(self.cur, p)
        self.cur = p

    def _curveToOne(self, a, b, c):
        p = self._p(c)
        self.f.draw_bezier(self.cur, self._p(a), self._p(b), p)
        self.cur = p

    def _closePath(self):
        pass


def dessiner(page, x, y, texte, fichier, taille):
    """Ecrit le texte en contours de lettres (aucune police, aucun caractere dans le PDF)."""
    tt = TTFont(fichier)
    cmap, gs, hmtx = tt.getBestCmap(), tt.getGlyphSet(), tt["hmtx"]
    k = taille / tt["head"].unitsPerEm
    for ch in texte:                                   # un dessin par lettre, comme un PDF imprime en contours
        g = cmap.get(ord(ch))
        if g is None:
            continue
        if ch.strip():
            f = page.new_shape()
            gs[g].draw(_Plume(gs, f, x, y, k))
            f.finish(color=None, fill=(0, 0, 0), even_odd=False, closePath=True)
            f.commit()
        x += hmtx[g][0] * k


tmp = tempfile.mkdtemp()
serif, serif_gras = os.path.join(POLICES, "LiberationSerif-Regular.ttf"), os.path.join(POLICES, "LiberationSerif-Bold.ttf")
src = fitz.open()
p = src.new_page(width=595, height=842)
dessiner(p, 50, 70, "DEVIS DE JEAN MARTIN - PEINTURE", serif_gras, 16)
dessiner(p, 50, 110, "Travaux de peinture du salon et de la cuisine, murs et plafonds,", serif, 11)
dessiner(p, 50, 125, "fournitures comprises, pour Jean Martin a Cannes.", serif, 11)
for y in (160, 185, 210):                              # filets gris clair du tableau
    p.draw_rect(fitz.Rect(50, y, 545, y + 0.4), color=None, fill=(0.73, 0.73, 0.73))
dessiner(p, 50, 178, "Peinture du salon", serif, 11)
dessiner(p, 400, 178, "850 euros", serif, 11)
dessiner(p, 50, 203, "Total a payer", serif_gras, 11)
dessiner(p, 400, 203, "1250 euros", serif_gras, 11)
entree, sortie = os.path.join(tmp, "dessine.pdf"), os.path.join(tmp, "dessine_OCR.pdf")
src.save(entree)
d0 = fitz.open(entree)
verif(not d0[0].get_text().strip() and not d0[0].get_images(), "exemple : texte uniquement dessiné (ni police ni image)")
verif(not scan.est_scan(d0[0]), "une page dessinée n'est pas prise pour un scan")
verif(texte_ocr.texte_dessine_sous(d0[0], fitz.Point(120, 64)), "texte dessiné repéré sous le titre")
verif(not texte_ocr.texte_dessine_sous(d0[0], fitz.Point(300, 500)), "rien de repéré dans une zone vide")

# 1. OCR : la page reste exactement la meme, le texte devient cherchable
scan.traiter(entree, sortie)
d = fitz.open(sortie)
a = np.frombuffer(d0[0].get_pixmap(dpi=100).samples, np.uint8).astype(int)
b = np.frombuffer(d[0].get_pixmap(dpi=100).samples, np.uint8).astype(int)
verif(a.shape == b.shape and np.abs(a - b).max() == 0, "après l'OCR, la page est identique à l'original")
verif(not d[0].get_images(), "aucune image ajoutée (pas de page refaite en image)")
verif("MARTIN" in d[0].get_text() and "peinture" in d[0].get_text(), "texte reconnu et cherchable")

# 2. Modifier : le titre gras reste gras, le paragraphe normal reste normal, les filets restent gris
ed = Editeur(d)
r = d[0].search_for("DEVIS")[0]
para = ed.paragraphe_a(0, fitz.Point(r.x0 + 2, (r.y0 + r.y1) / 2))
_anc, infos = ed.caracteres_paragraphe(para)
lettres = [g for (g, _i, _b), ch in zip(infos, _anc) if ch.isalnum()]
verif(lettres and all(lettres), f"titre lu en gras ({sum(lettres)}/{len(lettres)} lettres)")
famille = texte_ocr.analyser_ligne(d[0], para["lignes"][0])["famille"]["nom"]
verif(famille == "Liberation Serif", f"police reconnue : {famille}")
ed.modifier_paragraphe(0, para, para["texte"].replace("PEINTURE", "PEINTURE ET SOLS"))
r = d[0].search_for("DEVIS")[0]
para = ed.paragraphe_a(0, fitz.Point(r.x0 + 2, (r.y0 + r.y1) / 2))
spans = [s for b_ in d[0].get_text("dict")["blocks"] for l in b_.get("lines", []) for s in l["spans"]
         if "SOLS" in s["text"] and s.get("alpha", 255) == 255]
verif(spans and "Bold" in spans[0]["font"], f"titre modifié écrit en gras ({spans[0]['font'] if spans else None})")
r = d[0].search_for("Travaux")[0]
para = ed.paragraphe_a(0, fitz.Point(r.x0 + 2, (r.y0 + r.y1) / 2))
_anc, infos = ed.caracteres_paragraphe(para)
verif(not any(g for g, _i, _b in infos), "paragraphe normal lu sans gras")
ed.modifier_paragraphe(0, para, para["texte"].replace("cuisine", "chambre"))
spans = [s for b_ in d[0].get_text("dict")["blocks"] for l in b_.get("lines", []) for s in l["spans"]
         if "chambre" in s["text"] and s.get("alpha", 255) == 255]
verif(spans and "Bold" not in spans[0]["font"], f"paragraphe modifié écrit sans gras ({spans[0]['font'] if spans else None})")
r = d[0].search_for("Total")[0]
para = ed.paragraphe_a(0, fitz.Point(r.x0 + 2, (r.y0 + r.y1) / 2))
_anc, infos = ed.caracteres_paragraphe(para)
lettres = [g for (g, _i, _b), ch in zip(infos, _anc) if ch.isalnum()]
verif(lettres and all(lettres), "ligne grasse du tableau lue en gras")
ed.modifier_paragraphe(0, para, para["texte"].replace("Total", "Total TTC"))
pm = d[0].get_pixmap(dpi=200, clip=fitz.Rect(300, 159, 340, 161.5), colorspace=fitz.csGRAY)
filet = np.frombuffer(pm.samples, np.uint8)
verif(filet.min() > 150 and filet.min() < 230, f"filet gris resté gris (niveau {filet.min()})")
pm = d[0].get_pixmap(dpi=200, clip=fitz.Rect(300, 184, 340, 186.5), colorspace=fitz.csGRAY)
filet = np.frombuffer(pm.samples, np.uint8)
verif(filet.min() > 150 and filet.min() < 230, f"filet sous la ligne modifiée resté gris (niveau {filet.min()})")
mots = d[0].get_text()
verif("cuisine" not in mots and "SOLS" in mots and "TTC" in mots, "anciens mots retirés, nouveaux écrits")
dessins = sum(1 for x in d[0].get_drawings() if x.get("fill") == (0.0, 0.0, 0.0) and
              x["rect"].intersects(fitz.Rect(50, 55, 545, 75)))
verif(dessins == 0, f"dessins des lettres du titre retirés ({dessins} restant)")

# 3. Scan : redresse, en nuances de gris par defaut ; noir et blanc pur seulement sur demande
pm = src[0].get_pixmap(dpi=200, colorspace=fitz.csGRAY)
sc = fitz.open()
q = sc.new_page(width=595, height=842)
q.insert_image(q.rect, pixmap=pm)
e2 = os.path.join(tmp, "scan.pdf")
sc.save(e2)
verif(scan.est_scan(fitz.open(e2)[0]), "une page faite d'une image pleine page est un scan")
for alleger, attendu in ((False, 8), (True, 1)):
    s2 = os.path.join(tmp, f"scan_{alleger}.pdf")
    scan.traiter(e2, s2, alleger=alleger)
    img = fitz.open(s2)[0].get_images(full=True)
    bits = img[0][4] if img else None
    verif(bits == attendu, ("noir et blanc demandé" if alleger else "par défaut") +
          f" : image du scan en {bits} bit(s) (attendu {attendu})")

# 4. Formulaire : image de fond (100 dpi) + donnees deja ecrites en texte (releve, facture) : l'en-tete de l'image est
#    lu, la page ne change pas, les donnees deja en texte ne sont pas doublees
fond = fitz.open()
f0 = fond.new_page(width=595, height=842)
dessiner(f0, 60, 90, "RELEVE DE SITUATION", serif_gras, 24)
dessiner(f0, 60, 130, "Caisse de retraite de Jean Martin", serif, 14)
img = f0.get_pixmap(dpi=100)
fo = fitz.open()
q = fo.new_page(width=595, height=842)
q.insert_image(q.rect, pixmap=img)
q.insert_text((60, 200), "Dossier 7351", fontsize=11)
e3, s3 = os.path.join(tmp, "formulaire.pdf"), os.path.join(tmp, "formulaire_OCR.pdf")
fo.save(e3)
scan.traiter(e3, s3)
t3 = fitz.open(s3)[0].get_text()
verif("RELEVE" in t3 and "retraite" in t3, "formulaire : en-tête de l'image reconnu")
verif(t3.count("7351") == 1, f"formulaire : donnée déjà en texte non doublée ({t3.count('7351')})")
a3 = np.frombuffer(fitz.open(e3)[0].get_pixmap(dpi=60).samples, np.uint8).astype(int)
b3 = np.frombuffer(fitz.open(s3)[0].get_pixmap(dpi=60).samples, np.uint8).astype(int)
verif(a3.shape == b3.shape and np.abs(a3 - b3).max() <= 16, "formulaire : page gardée telle quelle")

print()
print(f"{ok_total}/{n_total} vérifications du texte dessiné réussies")
sys.exit(0 if ok_total == n_total else 1)
