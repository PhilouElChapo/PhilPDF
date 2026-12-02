"""Supprimer les informations masquees : PhilPDF montre ce que le fichier transporte sans qu'on le voie (auteur,
logiciel, pieces jointes, scripts, commentaires, texte invisible...), l'utilisateur coche ce qui doit partir."""
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QCheckBox, QDialogButtonBox, QScrollArea, QWidget,
                               QFrame)

from moteur import assainir as A
from moteur.scan import est_scan
from .langue import _


class DialogueAssainir(QDialog):
    def __init__(self, parent, doc):
        super().__init__(parent)
        self.setWindowTitle(_("Supprimer les informations masquées"))
        self.resize(600, 520)
        self.analyse = A.analyser(doc)
        v = QVBoxLayout(self)
        t = QLabel(_("Avant d'envoyer ce document, retirez ce qu'il transporte sans qu'on le voie à l'écran. "
                     "Cochez ce qui doit partir ; le reste ne change pas."))
        t.setWordWrap(True)
        v.addWidget(t)
        self.cases = {}
        zone = QWidget()
        vz = QVBoxLayout(zone)
        # texte invisible d'un scan = texte reconnu par OCR : decoche par defaut (sinon la recherche ne marche plus)
        ocr = any(est_scan(p) for p in doc) if "texte_invisible" in self.analyse else False
        for cle, (lib, defaut, garde) in A.ELEMENTS.items():
            info = self.analyse.get(cle)
            if not info:
                continue
            c = QCheckBox(_("{l} ({n})", l=_(lib), n=info["nb"]))
            c.setChecked(defaut and not (cle == "texte_invisible" and ocr))
            vz.addWidget(c)
            self.cases[cle] = c
            details = [(_(x.split(" : ", 1)[0]) + " : " + x.split(" : ", 1)[1]) if " : " in x else x
                       for x in info["detail"][:6]]
            if garde:
                details.append(_("Attention : {g}.", g=_(garde)))
            if details:
                d = QLabel("\n".join(details))
                d.setWordWrap(True)
                d.setStyleSheet("color:#666;margin-left:24px")
                vz.addWidget(d)
        if not self.cases:
            vz.addWidget(QLabel(_("Rien de masqué dans ce document : il ne transporte ni propriétés, ni pièces jointes, "
                                  "ni scripts, ni commentaires, ni texte invisible.")))
        vz.addStretch(1)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setWidget(zone)
        v.addWidget(sc, 1)
        n = QLabel(_("Les anciennes versions du contenu, que certains logiciels laissent dans le fichier, disparaissent "
                     "à l'enregistrement : PhilPDF réécrit toujours le fichier en entier."))
        n.setWordWrap(True)
        n.setStyleSheet("color:#666")
        v.addWidget(n)
        bb = QDialogButtonBox()
        self.b_ok = bb.addButton(_("Supprimer"), QDialogButtonBox.AcceptRole)
        bb.addButton(_("Annuler") if self.cases else _("Fermer"), QDialogButtonBox.RejectRole)
        self.b_ok.setEnabled(bool(self.cases))
        self.b_ok.setVisible(bool(self.cases))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def choix(self):
        return [k for k, c in self.cases.items() if c.isChecked()]


def supprimer_informations_masquees(fenetre, onglet):
    d = DialogueAssainir(fenetre, onglet.doc)
    if d.exec() != QDialog.Accepted or not d.choix():
        return []
    onglet.memoriser(_("Suppression des informations masquées"))
    fait = A.nettoyer(onglet.doc, d.choix())
    onglet.apres_modif([_("Supprimé : {l}.", l=", ".join(_(f) for f in fait)),
                        _("Enregistrez le document pour que ce soit définitif.")], reconstruire=True)
    return fait
