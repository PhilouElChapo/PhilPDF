"""Disposition « en flux » des bandeaux (biffer, formulaire, signature, commentaires, mesure, lecture...) : sur une
fenetre etroite, les boutons passent a la ligne au lieu de sortir de l'ecran. S'emploie comme un QHBoxLayout
(addWidget avec etirement, addStretch, addSpacing, addLayout)."""
from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtWidgets import QFrame, QLayout, QScrollArea, QSizePolicy, QSpacerItem, QWidget, QWidgetItem


class FluxBandeau(QLayout):
    def __init__(self, parent=None, espace=8):
        super().__init__(parent)
        if parent is not None:              # PySide : garder l'objet Python en vie (sinon ses methodes sont perdues)
            parent._flux_layout = self
        self._items = []
        self._etire = set()                 # elements « etirement 1 » : prennent la place restante de leur ligne
        self.setSpacing(espace)

    # -- API facon QHBoxLayout
    def addWidget(self, w, stretch=0, alignment=None):          # noqa: N802
        from PySide6.QtWidgets import QLabel
        if isinstance(w, QLabel):
            w.setWordWrap(True)             # un long libelle passe a la ligne au lieu d'etre coupe
        super().addWidget(w)
        if stretch:
            self._etire.add(id(self._items[-1]))

    def addStretch(self, stretch=0):                            # noqa: N802
        pass                                # en flux, l'espace libre reste a droite

    def addSpacing(self, n):                                    # noqa: N802
        self.addItem(QSpacerItem(n, 1, QSizePolicy.Fixed, QSizePolicy.Minimum))

    def addLayout(self, lay, stretch=0):                        # noqa: N802
        w = QWidget()
        w.setLayout(lay)
        lay.setContentsMargins(0, 0, 0, 0)
        self.addWidget(w, stretch)

    def insertWidget(self, index, w, stretch=0):                # noqa: N802
        self.addChildWidget(w)
        it = QWidgetItem(w)
        self._items.insert(max(0, min(index, len(self._items))), it)
        if stretch:
            self._etire.add(id(it))
        self.invalidate()

    # -- QLayout
    def addItem(self, item):                                    # noqa: N802
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):                                        # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):                                        # noqa: N802
        if 0 <= i < len(self._items):
            it = self._items.pop(i)
            self._etire.discard(id(it))
            return it
        return None

    def expandingDirections(self):                              # noqa: N802
        return Qt.Orientations(0)

    def hasHeightForWidth(self):                                # noqa: N802
        return True

    def heightForWidth(self, largeur):                          # noqa: N802
        return self._disposer(QRect(0, 0, largeur, 0), placer=False)

    def setGeometry(self, rect):                                # noqa: N802
        super().setGeometry(rect)
        self._disposer(rect, placer=True)

    def sizeHint(self):                                         # noqa: N802
        m = self.contentsMargins()
        l = sum(it.sizeHint().width() for it in self._visibles()) + self.spacing() * max(0, len(self._visibles()) - 1)
        h = max([it.sizeHint().height() for it in self._visibles()] or [0])
        return QSize(l + m.left() + m.right(), h + m.top() + m.bottom())

    def minimumSize(self):                                      # noqa: N802
        m = self.contentsMargins()
        l = max([min(it.minimumSize().width(), 160) for it in self._visibles()] or [0])
        return QSize(l + m.left() + m.right(), self.heightForWidth(l + m.left() + m.right()))

    # -- placement
    def _visibles(self):
        return [it for it in self._items if not (it.widget() and it.widget().isHidden())]

    def _taille(self, it, dispo):
        """Largeur et hauteur d'un element, sans depasser la largeur disponible (texte qui passe a la ligne)."""
        s = it.sizeHint()
        w = min(s.width(), dispo)
        h = s.height()
        if it.hasHeightForWidth():
            h = max(h if w >= s.width() else 0, it.heightForWidth(w))
        return w, h

    def _disposer(self, rect, placer):
        m = self.contentsMargins()
        zone = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        dispo = max(1, zone.width())
        esp = self.spacing()
        lignes, ligne, l_ligne = [], [], 0
        for it in self._visibles():
            w, h = self._taille(it, dispo)
            if ligne and l_ligne + esp + w > dispo:
                lignes.append(ligne)
                ligne, l_ligne = [], 0
            ligne.append([it, w, h])
            l_ligne += (esp if len(ligne) > 1 else 0) + w
        if ligne:
            lignes.append(ligne)
        y = zone.y()
        for ligne in lignes:
            # un element « etire » prend la place restante de sa ligne (le libelle du bandeau)
            reste = dispo - (sum(w for _it, w, _h in ligne) + esp * (len(ligne) - 1))
            etires = [e for e in ligne if id(e[0]) in self._etire]
            if etires and reste > 0:
                e = etires[0]
                e[1] += reste
                if e[0].hasHeightForWidth():
                    e[2] = max(e[0].sizeHint().height() if e[1] >= e[0].sizeHint().width() else 0,
                               e[0].heightForWidth(e[1]))
            h_ligne = max(h for _it, _w, h in ligne)
            x = zone.x()
            for it, w, h in ligne:
                if placer:
                    it.setGeometry(QRect(QPoint(x, y + (h_ligne - h) // 2), QSize(w, h)))
                x += w + esp
            y += h_ligne + esp
        return (y - esp - zone.y() if lignes else 0) + m.top() + m.bottom()


class Defilant(QScrollArea):
    """Page du volet de droite qui defile quand elle ne tient pas en hauteur (petit ecran, fenetre agrandie).
    La hauteur du contenu est recalculee pour la largeur reelle du volet, a chaque changement de taille et chaque
    fois que le contenu change (boutons qui passent a la ligne, elements montres ou caches). Sans cela, la zone
    gardait une hauteur calculee pour une autre largeur : les derniers boutons restaient hors d'atteinte, malgre
    l'ascenseur, jusqu'a ce qu'on reduise puis agrandisse la fenetre."""

    def __init__(self, contenu, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)     # le contenu suit la largeur du volet
        contenu.setMinimumWidth(10)
        self.setWidget(contenu)
        contenu.installEventFilter(self)
        self._prevu = False

    def ajuster(self):
        try:                                           # onglet ferme entre-temps : rien a faire
            self._prevu = False
            c = self.widget()
        except RuntimeError:
            return
        lay = c.layout() if c is not None else None
        if lay is None:
            return
        larg = max(10, self.viewport().width())
        h = lay.totalHeightForWidth(larg) if lay.hasHeightForWidth() else lay.totalSizeHint().height()
        h = max(h, lay.totalMinimumSize().height())
        if c.minimumHeight() != h:
            c.setMinimumHeight(h)

    def _plus_tard(self):
        if not self._prevu:
            self._prevu = True
            QTimer.singleShot(0, self, self.ajuster)   # lie au volet : annule s'il est detruit avant

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._plus_tard()

    def showEvent(self, e):
        super().showEvent(e)
        self._plus_tard()

    def eventFilter(self, o, e):
        if o is self.widget() and e.type() in (QEvent.LayoutRequest, QEvent.Show):
            self._plus_tard()
        return False
