"""Apercu du document a creer (assistant « Creer un document », Résumé IA) : vignette de la premiere page, refaite
a chaque changement de theme ou de couleur ; un clic montre toutes les pages en grand, avant de dire « Oui »."""
import pymupdf as fitz
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QLabel, QScrollArea, QVBoxLayout, QWidget)

from .langue import _


def pixmap_page(page, largeur):
    z = largeur / page.rect.width
    pix = page.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False)
    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(img)


class ApercuFiche(QLabel):
    """fabrique() -> (document, infos) ; la vignette se refait apres chaque relancer() (regroupes en 0,3 s)."""

    def __init__(self, fabrique, largeur=170, parent=None):
        super().__init__(parent)
        self.setObjectName("apercu_fiche")
        self.fabrique, self.largeur, self.doc, self.infos = fabrique, largeur, None, None
        self.setCursor(Qt.PointingHandCursor)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("QLabel#apercu_fiche{border:1px solid #c7c7d1;border-radius:4px;background:#fafafa;padding:2px}")
        self.setToolTip(_("Aperçu du document : cliquez pour le voir en grand"))
        self.setText(_("Aperçu..."))
        self.setFixedWidth(largeur + 8)
        self._minuteur = QTimer(self, singleShot=True, interval=300)
        self._minuteur.timeout.connect(self.refaire)
        self._minuteur.start()

    def relancer(self):
        self._minuteur.start()

    def refaire(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.doc, self.infos = self.fabrique()
            self.setPixmap(pixmap_page(self.doc[0], self.largeur))
            n = len(self.doc)
            self.setToolTip(_("Aperçu du document ({n} page(s)) : cliquez pour le voir en grand", n=n))
        except Exception as e:                                    # noqa: BLE001
            self.doc = None
            self.setText(_("Aperçu impossible : {e}", e=e))
        finally:
            QApplication.restoreOverrideCursor()

    def mousePressEvent(self, ev):
        if self.doc is not None:
            DialogueApercuFiche(self.doc, self.window()).exec()


class DialogueApercuFiche(QDialog):
    def __init__(self, doc, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Aperçu du document"))
        self.resize(720, 860)
        v = QVBoxLayout(self)
        zone = QScrollArea()
        zone.setWidgetResizable(True)
        conteneur = QWidget()
        vc = QVBoxLayout(conteneur)
        for p in doc:
            l = QLabel()
            l.setPixmap(pixmap_page(p, 640))
            l.setStyleSheet("border:1px solid #bbb;background:white")
            vc.addWidget(l, 0, Qt.AlignHCenter)
        zone.setWidget(conteneur)
        v.addWidget(zone)
        v.addWidget(QLabel(_("Rien n'est encore créé : changez le thème ou la couleur, ou dites « Oui, faire ».")))
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
