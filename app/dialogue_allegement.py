"""Pages scannees reconnues (OCR) : garder les nuances de gris (fidele) ou alleger en noir et blanc pur (tres leger,
comme un fax). Apercu cote a cote d'un morceau de la premiere page, taille des deux fichiers ; choix retenu dans les
Preferences si on le souhaite (« ocr_scans » : demander, gris, noir_blanc)."""
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QGridLayout, QLabel, QRadioButton, QVBoxLayout)

from .langue import _

CHOIX = ("demander", "gris", "noir_blanc")


def libelles():
    return {"demander": _("Me demander à chaque fois (avec un aperçu)"),
            "gris": _("Garder les nuances de gris (fidèle)"),
            "noir_blanc": _("Alléger en noir et blanc (très léger)")}


def _taille(n):
    return _("{v} Mo", v=f"{n / 1048576:.1f}".replace(".", ",")) if n >= 1048576 else _("{v} Ko", v=max(1, round(n / 1024)))


def _fenetre(nb, lw=430, lh=300):
    """(y0, x0, lh, lw) : morceau de la page le plus charge en lettres (on juge la nettete la ou il y a du texte)."""
    import cv2
    h, w = nb.shape[:2]
    lh, lw = min(h, lh), min(w, lw)
    encre = (nb < 128).astype(np.float32)
    lignes = cv2.blur(encre.sum(axis=1).reshape(-1, 1), (1, lh)).ravel()
    y0 = int(np.clip(np.argmax(lignes) - lh // 2, 0, h - lh))
    bande = encre[y0:y0 + lh].sum(axis=0).reshape(1, -1)
    cols = cv2.blur(bande, (lw, 1)).ravel()
    x0 = int(np.clip(np.argmax(cols) - lw // 2, 0, w - lw))
    return y0, x0, lh, lw


def _pixmap(gris, f):
    y0, x0, lh, lw = f
    m = np.ascontiguousarray(gris[y0:y0 + lh, x0:x0 + lw])
    q = QImage(m.data, m.shape[1], m.shape[0], m.shape[1], QImage.Format_Grayscale8)
    return QPixmap.fromImage(q.copy())


class DialogueAllegement(QDialog):
    def __init__(self, parent, analyse):
        import cv2
        from moteur import scan
        super().__init__(parent)
        self.setWindowTitle(_("Pages scannées : nuances de gris ou noir et blanc ?"))
        v = QVBoxLayout(self)
        pgs = scan.scans_allegeables(analyse)
        t = QLabel(_("{n} page(s) scannée(s) ont été redressées et nettoyées. Comment les garder dans le PDF ?",
                     n=len(pgs)))
        t.setWordWrap(True)
        v.addWidget(t)
        gris_o, nb_o = scan.tailles_allegement(analyse)
        pg = pgs[0]
        gris = cv2.imdecode(np.frombuffer(pg["gris"], np.uint8), cv2.IMREAD_GRAYSCALE)
        nb = scan.image_de_tiff(pg["tif"])
        f = _fenetre(nb)
        g = QGridLayout()
        for col, (img, titre, taille, aide) in enumerate((
                (gris, _("Nuances de gris (fidèle)"), gris_o,
                 _("Lettres lisses, photos et tampons gardés : le plus proche de l'original.")),
                (nb, _("Noir et blanc (léger)"), nb_o,
                 _("Seulement du noir et du blanc, comme un fax : fichier bien plus léger, lettres un peu crénelées, "
                   "gris et photos perdus.")))):
            ap = QLabel()
            ap.setPixmap(_pixmap(img, f))
            ap.setStyleSheet("border:1px solid #bbb;background:#fff")
            ap.setAlignment(Qt.AlignCenter)
            g.addWidget(ap, 0, col)
            r = QRadioButton(_("{t} : {s}", t=titre, s=_taille(taille)))
            r.setChecked(col == 0)
            g.addWidget(r, 1, col)
            a = QLabel(aide)
            a.setWordWrap(True)
            a.setStyleSheet("color:#555")
            g.addWidget(a, 2, col)
            if col == 0:
                self.r_gris = r
            else:
                self.r_nb = r
        v.addLayout(g)
        self.retenir = QCheckBox(_("Retenir ce choix (modifiable dans Préférences › Général)"))
        v.addWidget(self.retenir)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        from .dialogues import boutons_fr
        boutons_fr(bb)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def choix(self):
        return "noir_blanc" if self.r_nb.isChecked() else "gris"


def alleger_scans(parent, params, analyse):
    """True : pages scannees en noir et blanc ; False : en nuances de gris ; None : l'utilisateur a annule.
    Pas de question s'il n'y a pas de page scannee en noir et gris, ou si le choix est retenu dans les Preferences."""
    from moteur import scan
    if not scan.scans_allegeables(analyse):
        return False
    pref = params.get("ocr_scans", "demander")
    if pref in ("gris", "noir_blanc"):
        return pref == "noir_blanc"
    d = DialogueAllegement(parent, analyse)
    if not d.exec():
        return None
    if d.retenir.isChecked():
        params["ocr_scans"] = d.choix()
        try:
            params.enregistrer()
        except Exception:                               # noqa: BLE001
            pass
    return d.choix() == "noir_blanc"
