"""Choix du theme et de la couleur d'un document cree (assistant « Creer un document », Résumé IA) : deux listes,
preremplies avec le choix de l'assistant ; meme choix sous Android."""
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from . import fiche_pdf
from .langue import _

NOMS_COULEURS = {"bleu": "Bleu", "vert": "Vert", "rouge": "Rouge", "orange": "Orange", "violet": "Violet",
                 "rose": "Rose", "turquoise": "Turquoise", "gris": "Gris", "marron": "Marron", "noir": "Noir"}


def _pastille(hexa):
    pm = QPixmap(14, 14)
    pm.fill(QColor(hexa))
    return QIcon(pm)


def choix_theme(theme, couleur, changer, parent=None):
    """Widget « Thème [..] Couleur [..] » ; changer(theme, couleur) a chaque choix (couleur None = celle du thème)."""
    w = QWidget(parent)
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    ct = QComboBox()
    ct.setObjectName("choix_theme")
    for t in fiche_pdf.THEMES:
        ct.addItem(fiche_pdf.nom_theme(t), t)
    cc = QComboBox()
    cc.setObjectName("choix_couleur")
    cc.addItem(_("Couleur du thème"), None)
    for k, nom in NOMS_COULEURS.items():
        cc.addItem(_pastille(fiche_pdf.ACCENTS[k]), _(nom), k)
    theme = theme if theme in fiche_pdf.THEMES else "fiche"
    ct.setCurrentIndex(fiche_pdf.THEMES.index(theme))
    c = str(couleur or "").strip().lower()
    i = cc.findData(c) if c in NOMS_COULEURS else 0
    cc.setCurrentIndex(max(0, i))

    def maj(*_a):
        cc.setEnabled(ct.currentData() != "imprimable")          # noir et blanc : pas de couleur
        changer(ct.currentData(), cc.currentData())
    ct.currentIndexChanged.connect(maj)
    cc.currentIndexChanged.connect(maj)
    cc.setEnabled(theme != "imprimable")
    h.addWidget(QLabel(_("Thème")))
    h.addWidget(ct)
    h.addSpacing(10)
    h.addWidget(QLabel(_("Couleur")))
    h.addWidget(cc)
    h.addStretch(1)
    w.theme, w.couleur = ct, cc
    return w
