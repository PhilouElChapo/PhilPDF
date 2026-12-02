"""Biffer par recherche et par categorie : un mot, une phrase, ou les courriels, telephones, IBAN... de tout le
document. Les occurrences trouvees sont listees (cases a cocher, double-clic : voir sur la page), puis marquees ;
le biffage definitif se fait ensuite comme d'habitude (« Appliquer le biffage »), apres un dernier coup d'oeil."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit, QCheckBox,
                               QPushButton, QListWidget, QListWidgetItem, QDialogButtonBox, QGroupBox)

from moteur import biffage as B
from .langue import _


class DialogueRechercheBiffage(QDialog):
    def __init__(self, onglet):
        super().__init__(onglet)
        self.o = onglet
        self.trouves = []
        self.setWindowTitle(_("Biffer par recherche"))
        self.resize(620, 560)
        v = QVBoxLayout(self)
        v.addWidget(QLabel(_("Cherchez dans tout le document ce qui doit disparaître : un mot, une phrase, ou des "
                             "données personnelles. Vous cochez ensuite ce qu'il faut biffer.")))
        v.itemAt(0).widget().setWordWrap(True)
        h = QHBoxLayout()
        h.addWidget(QLabel(_("Mots ou phrases :")))
        self.texte = QLineEdit()
        self.texte.setPlaceholderText(_("plusieurs : séparez-les par « ; »"))
        h.addWidget(self.texte, 1)
        v.addLayout(h)
        h = QHBoxLayout()
        self.casse = QCheckBox(_("Majuscules exactes"))
        self.accents = QCheckBox(_("Accents exacts"))
        self.entiers = QCheckBox(_("Mots entiers"))
        self.entiers.setChecked(True)
        for c in (self.casse, self.accents, self.entiers):
            h.addWidget(c)
        h.addStretch(1)
        v.addLayout(h)
        g = QGroupBox(_("Données personnelles"))
        grille = QGridLayout(g)
        self.cats = {}
        for i, (cle, (lib, _rx)) in enumerate(B.CATEGORIES.items()):
            c = QCheckBox(_(lib))
            self.cats[cle] = c
            grille.addWidget(c, i // 3, i % 3)
        v.addWidget(g)
        b = QPushButton(_("Chercher"))
        b.setProperty("primaire", True)
        b.clicked.connect(self.chercher)
        self.texte.returnPressed.connect(self.chercher)
        h = QHBoxLayout()
        h.addWidget(b)
        self.lbl = QLabel()
        h.addWidget(self.lbl, 1)
        self.b_tout = QPushButton(_("Tout cocher"))
        self.b_tout.clicked.connect(lambda: self._cocher(True))
        self.b_rien = QPushButton(_("Tout décocher"))
        self.b_rien.clicked.connect(lambda: self._cocher(False))
        h.addWidget(self.b_tout)
        h.addWidget(self.b_rien)
        v.addLayout(h)
        self.liste = QListWidget()
        self.liste.itemDoubleClicked.connect(self._voir)
        self.liste.itemChanged.connect(lambda _i: self._maj())
        v.addWidget(self.liste, 1)
        aide = QLabel(_("Double-clic sur une ligne : la voir sur la page."))
        aide.setStyleSheet("color:#666")
        v.addWidget(aide)
        self.bb = QDialogButtonBox()
        self.b_ok = self.bb.addButton(_("Marquer pour le biffage"), QDialogButtonBox.AcceptRole)
        self.bb.addButton(_("Annuler"), QDialogButtonBox.RejectRole)
        self.bb.accepted.connect(self.accept)
        self.bb.rejected.connect(self.reject)
        v.addWidget(self.bb)
        self._maj()

    def chercher(self):
        textes = "\n".join(x.strip() for x in self.texte.text().split(";") if x.strip())
        cats = [k for k, c in self.cats.items() if c.isChecked()]
        self.trouves = B.trouver(self.o.doc, textes, cats, casse=self.casse.isChecked(),
                                 accents=self.accents.isChecked(), mots_entiers=self.entiers.isChecked())
        self.liste.blockSignals(True)
        self.liste.clear()
        for t in self.trouves:
            lib = _("mot cherché") if t["categorie"] == "texte" else _(B.CATEGORIES[t["categorie"]][0])
            it = QListWidgetItem(_("Page {n} · {c} · {t}", n=t["page"] + 1, c=lib, t=t["texte"]))
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked)
            self.liste.addItem(it)
        self.liste.blockSignals(False)
        if not self.trouves:
            self.lbl.setText(_("Rien trouvé.") if (textes or cats) else _("Indiquez un mot ou cochez une catégorie."))
        self._maj()

    def _cocher(self, oui):
        for i in range(self.liste.count()):
            self.liste.item(i).setCheckState(Qt.Checked if oui else Qt.Unchecked)

    def choisis(self):
        return [t for i, t in enumerate(self.trouves) if self.liste.item(i).checkState() == Qt.Checked]

    def _maj(self):
        n = len(self.choisis())
        if self.trouves:
            self.lbl.setText(_("{n} trouvé(s), {c} coché(s)", n=len(self.trouves), c=n))
        self.b_ok.setEnabled(n > 0)
        self.b_tout.setEnabled(bool(self.trouves))
        self.b_rien.setEnabled(bool(self.trouves))

    def _voir(self, it):
        t = self.trouves[self.liste.row(it)]
        self.o.aller_a(t["page"], t["rect"])


def biffer_par_recherche(onglet):
    """Ouvre la recherche ; les occurrences cochees rejoignent les marques du biffage (a appliquer ensuite)."""
    d = DialogueRechercheBiffage(onglet)
    if d.exec() != QDialog.Accepted:
        return 0
    ch = d.choisis()
    if onglet.mode != "biffer":
        onglet.changer_mode("biffer")
    onglet.marques_biffage += [(t["page"], t["rect"] + (-0.5, -0.5, 0.5, 0.5)) for t in ch]
    onglet._maj_biffer()
    if ch:
        onglet.aller_a(ch[0]["page"], ch[0]["rect"])
    return len(ch)
