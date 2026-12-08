"""Dialogues : bibliotheque de tampons et signatures, import de zone, signature dessinee,
filigrane, en-tete et pied de page, numerisation, export."""
import datetime, os, sys
import pymupdf as fitz
from PySide6.QtCore import Qt, Signal, QRectF, QPointF, QSize, QPoint, QRect, QTimer
from PySide6.QtGui import QImage, QPainter, QColor, QPen, QPixmap, QPainterPath, QIcon
from PySide6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QListWidgetItem,
                               QFileDialog, QInputDialog, QDialogButtonBox, QCheckBox, QComboBox, QSpinBox,
                               QLineEdit, QFormLayout, QWidget, QColorDialog, QSlider, QRadioButton, QButtonGroup,
                               QGroupBox, QMessageBox, QScrollArea, QDoubleSpinBox, QTabWidget)
from moteur import objets
from .icones import icone
from .langue import _


def _pix_depuis_png(octets, h=56):
    pm = QPixmap()
    pm.loadFromData(octets, "PNG")
    return pm.scaledToHeight(h, Qt.SmoothTransformation) if not pm.isNull() else pm


def etoile_jaune(taille=16):
    """Petite etoile jaune (favori), dessinee : aucune police ni emoji necessaires."""
    import math
    from PySide6.QtGui import QPainter, QPolygonF, QColor, QPen
    from PySide6.QtCore import QPointF
    pm = QPixmap(taille, taille)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c, r1, r2 = taille / 2, taille / 2 - 0.8, taille / 5
    pts = [QPointF(c + (r1 if i % 2 == 0 else r2) * math.sin(i * math.pi / 5),
                   c + 0.6 - (r1 if i % 2 == 0 else r2) * math.cos(i * math.pi / 5)) for i in range(10)]
    p.setPen(QPen(QColor("#b07800"), 1))
    p.setBrush(QColor("#f5b800"))
    p.drawPolygon(QPolygonF(pts))
    p.end()
    return pm


def avec_etoile(pm, taille=16):
    """Apercu d'un tampon avec l'etoile jaune des favoris en haut a gauche."""
    from PySide6.QtGui import QPainter
    out = QPixmap(max(pm.width(), taille) + 4, max(pm.height(), taille))
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.drawPixmap(4, 0, pm)
    p.drawPixmap(0, 0, etoile_jaune(taille))
    p.end()
    return out


def boutons_fr(bb):
    """Libelles francais pour les boutons standard."""
    noms = {QDialogButtonBox.Ok: "OK", QDialogButtonBox.Cancel: _('Annuler'), QDialogButtonBox.Save: _('Enregistrer'),
            QDialogButtonBox.Discard: _('Ne pas enregistrer'), QDialogButtonBox.Close: _('Fermer'),
            QDialogButtonBox.Yes: "Oui", QDialogButtonBox.No: "Non", QDialogButtonBox.Apply: _('Appliquer')}
    for k, v in noms.items():
        b = bb.button(k)
        if b:
            b.setText(v)
    return bb


# ------------------------------------------------------------------ choix d'une zone
class SelecteurZone(QDialog):
    """Affiche une page (PDF) ou une image ; on trace a la souris la zone a importer."""

    def __init__(self, parent, chemin):
        super().__init__(parent)
        self.setWindowTitle(_('Choisir la zone à importer'))
        self.resize(900, 760)
        self.chemin, self.num, self.zone = chemin, 0, None
        self.est_pdf = chemin.lower().endswith(".pdf")
        self.doc = fitz.open(chemin) if self.est_pdf else None
        v = QVBoxLayout(self)
        aide = QLabel(_('Tracez un rectangle autour du tampon ou de la signature. ')
                      + (_('Les tampons Acrobat trouvés dans le fichier sont proposés ci-dessous.') if self.est_pdf else ""))
        aide.setWordWrap(True)
        v.addWidget(aide)
        h = QHBoxLayout()
        self.tampons = objets.tampons_du_pdf(chemin) if self.est_pdf else []
        if self.tampons:
            h.addWidget(QLabel(_('Tampons du fichier :')))
            for pg, r, nom in self.tampons:
                b = QPushButton(nom)
                b.clicked.connect(lambda _x=False, pg=pg, r=r: self._choisir(pg, r))
                h.addWidget(b)
        h.addStretch()
        if self.est_pdf and len(self.doc) > 1:
            self.pg = QSpinBox()
            self.pg.setRange(1, len(self.doc))
            self.pg.valueChanged.connect(lambda n: (setattr(self, "num", n - 1), self._rendre()))
            h.addWidget(QLabel(_('Page')))
            h.addWidget(self.pg)
        v.addLayout(h)
        self.toile = QLabel()
        self.toile.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.toile.setMouseTracking(True)
        self.toile.mousePressEvent = self._press
        self.toile.mouseMoveEvent = self._move
        self.toile.mouseReleaseEvent = lambda e: None
        sc = QScrollArea()
        sc.setWidget(self.toile)
        sc.setWidgetResizable(False)
        v.addWidget(sc, 1)
        self.transparent = QCheckBox(_('Rendre le fond blanc transparent (pour un scan ou une photo)'))
        self.transparent.setChecked(not self.est_pdf)
        v.addWidget(self.transparent)
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self._debut = None
        self._rendre()

    def _rendre(self):
        if self.est_pdf:
            p = self.doc[self.num]
            self.k = min(820 / p.rect.width, 1.6)
            pm = p.get_pixmap(matrix=fitz.Matrix(self.k, self.k), annots=True)
            self.base = QPixmap.fromImage(QImage(pm.samples, pm.width, pm.height, pm.stride, QImage.Format_RGB888).copy())
        else:
            self.base = QPixmap(self.chemin)
            self.k = min(820 / max(1, self.base.width()), 1.0)
            self.base = self.base.scaledToWidth(int(self.base.width() * self.k), Qt.SmoothTransformation)
        self._dessiner()

    def _dessiner(self):
        pm = QPixmap(self.base)
        if self.zone:
            p = QPainter(pm)
            p.setPen(QPen(QColor("#1462c2"), 2, Qt.DashLine))
            p.setBrush(QColor(20, 98, 194, 40))
            z = self.zone
            p.drawRect(QRectF(z[0] * self.k, z[1] * self.k, (z[2] - z[0]) * self.k, (z[3] - z[1]) * self.k))
            p.end()
        self.toile.setPixmap(pm)
        self.toile.resize(pm.size())

    def _press(self, e):
        self._debut = (e.position().x() / self.k, e.position().y() / self.k)

    def _move(self, e):
        if self._debut and e.buttons() & Qt.LeftButton:
            x, y = e.position().x() / self.k, e.position().y() / self.k
            x0, y0 = self._debut
            self.zone = (min(x0, x), min(y0, y), max(x0, x), max(y0, y))
            self._dessiner()

    def _choisir(self, pg, r):
        self.num = pg
        self._rendre()
        self.zone = (r.x0, r.y0, r.x1, r.y1)
        self._dessiner()

    def resultat(self):
        """PDF d'une page correspondant a la zone (ou a tout si rien n'est trace)."""
        if self.est_pdf:
            zone = self.zone or tuple(self.doc[self.num].rect)
            pdf = objets.pdf_depuis_zone(self.chemin, self.num, zone)
            if self.transparent.isChecked():   # scan colle dans un PDF : on passe par l'image
                p = fitz.open("pdf", pdf)[0]
                pdf = objets.pdf_depuis_image(p.get_pixmap(dpi=200).tobytes("png"), True)
            return pdf
        return objets.pdf_depuis_image(self.chemin, self.transparent.isChecked(), self.zone)


# ------------------------------------------------------------------ signature dessinee
class PaveSignature(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(_('Dessiner votre signature'))
        self.traits, self.courant = [], None
        v = QVBoxLayout(self)
        v.addWidget(QLabel(_('Signez avec la souris, le pavé tactile ou un stylet.')))
        self.zone = QLabel()
        self.zone.setFixedSize(600, 220)
        self.zone.setStyleSheet("background:#fff;border:1px solid #cfcfcf;border-radius:8px")
        self.zone.mousePressEvent = lambda e: self._ajout(e, True)
        self.zone.mouseMoveEvent = lambda e: self._ajout(e, False)
        v.addWidget(self.zone)
        h = QHBoxLayout()
        self.coul = QComboBox()
        self.coul.addItems([_('Bleu'), _('Noir')])
        h.addWidget(QLabel(_('Encre')))
        h.addWidget(self.coul)
        eff = QPushButton(_('Effacer'))
        eff.clicked.connect(lambda: (self.traits.clear(), self._dessiner()))
        h.addWidget(eff)
        h.addStretch()
        v.addLayout(h)
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self._dessiner()

    def _ajout(self, e, nouveau):
        pt = (e.position().x(), e.position().y())
        if nouveau or not self.traits:
            self.traits.append([pt])
        else:
            self.traits[-1].append(pt)
        self._dessiner()

    def _encre(self):
        return (0.08, 0.2, 0.62) if self.coul.currentIndex() == 0 else (0.05, 0.05, 0.05)

    def _dessiner(self):
        pm = QPixmap(600, 220)
        pm.fill(Qt.white)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        c = self._encre()
        p.setPen(QPen(QColor.fromRgbF(*c), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for t in self.traits:
            for a, b in zip(t, t[1:]):
                p.drawLine(QPointF(*a), QPointF(*b))
        p.setPen(QPen(QColor("#dddddd"), 1, Qt.DashLine))
        p.drawLine(30, 170, 570, 170)
        p.end()
        self.zone.setPixmap(pm)

    def resultat(self):
        """Signature vectorielle (traits) en PDF d'une page."""
        pts = [q for t in self.traits for q in t]
        if not pts:
            return None
        x0, y0 = min(p[0] for p in pts) - 4, min(p[1] for p in pts) - 4
        x1, y1 = max(p[0] for p in pts) + 4, max(p[1] for p in pts) + 4
        k = 0.5
        d = fitz.open()
        page = d.new_page(width=(x1 - x0) * k, height=(y1 - y0) * k)
        sh = page.new_shape()
        for t in self.traits:
            if len(t) > 1:
                sh.draw_polyline([((x - x0) * k, (y - y0) * k) for x, y in t])
        sh.finish(color=self._encre(), width=1.3, lineCap=1, lineJoin=1, closePath=False)
        sh.commit()
        return d.tobytes(garbage=3, deflate=True)


# ------------------------------------------------------------------ bibliotheque (tampons / signatures)
class _ListeOrdonnable(QListWidget):
    """Grille d'apercus que l'on reordonne en glissant un element a sa nouvelle place."""

    def __init__(self, rappel):
        super().__init__()
        self.rappel = rappel
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QListWidget.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)

    def place_depot(self, pos):
        """(index d'insertion, element voisin) pour un depot a cet endroit : sur un element, ou entre deux
        (l'element le plus proche ; a gauche de son milieu = avant lui, a droite = apres)."""
        if self.count() == 0:
            return 0, None
        proche, dmin = None, None
        for i in range(self.count()):
            r = self.visualItemRect(self.item(i))
            c = r.center()
            dist = (c.x() - pos.x()) ** 2 + ((c.y() - pos.y()) * 2) ** 2      # la rangee compte plus que la colonne
            if dmin is None or dist < dmin:
                proche, dmin = i, dist
        r = self.visualItemRect(self.item(proche))
        return (proche if pos.x() < r.center().x() else proche + 1), self.item(proche)

    # Qt refuse le depot quand la souris passe SUR un element (les elements ne sont pas « deposables ») : seul
    # l'espace vide en fin de liste acceptait. On accepte partout et on dessine nous-memes la barre d'insertion.
    def _interne(self, ev):
        return ev.source() is self or (ev.source() is None and
                                       ev.mimeData().hasFormat("application/x-qabstractitemmodeldatalist"))

    def dragEnterEvent(self, ev):
        if self._interne(ev):
            ev.setDropAction(Qt.MoveAction)
            ev.accept()
        else:
            super().dragEnterEvent(ev)

    def dragMoveEvent(self, ev):
        if not self._interne(ev):
            return super().dragMoveEvent(ev)
        ev.setDropAction(Qt.MoveAction)
        ev.accept()
        self._barre = self._rect_barre(ev.position().toPoint())
        self.viewport().update()
        # defilement automatique pres des bords
        y, h = ev.position().y(), self.viewport().height()
        sb = self.verticalScrollBar()
        if y < 20:
            sb.setValue(sb.value() - 12)
        elif y > h - 20:
            sb.setValue(sb.value() + 12)

    def dragLeaveEvent(self, ev):
        self._barre = None
        self.viewport().update()
        super().dragLeaveEvent(ev)

    def _rect_barre(self, pos):
        """Barre verticale bleue la ou l'element sera insere."""
        i, _it = self.place_depot(pos)
        if self.count() == 0:
            return None
        if i < self.count():
            r = self.visualItemRect(self.item(i))
            x = r.left() - 3
        else:
            r = self.visualItemRect(self.item(self.count() - 1))
            x = r.right() + 3
        return QRect(x - 2, r.top() + 4, 4, r.height() - 8)

    def paintEvent(self, ev):
        super().paintEvent(ev)
        if getattr(self, "_barre", None) is not None:
            p = QPainter(self.viewport())
            p.fillRect(self._barre, QColor("#1462c2"))
            p.end()

    def dropEvent(self, ev):
        self._barre = None
        self.viewport().update()
        if not self._interne(ev):
            return super().dropEvent(ev)
        src = self.currentRow()
        dst, it = self.place_depot(ev.position().toPoint())
        ev.setDropAction(Qt.IgnoreAction)
        ev.accept()
        if src < 0 or dst in (src, src + 1):
            return
        ids = [self.item(i).data(Qt.UserRole)["id"] for i in range(self.count())]
        x = ids.pop(src)
        ids.insert(dst - 1 if dst > src else dst, x)
        cat = (it.data(Qt.UserRole) or {}).get("categorie", "") if it is not None else None
        self.rappel(ids, x, cat)


class PanneauBibliotheque(QWidget):
    """Liste des tampons ou des signatures avec ses boutons : sert dans la fenetre « Mes tampons »
    et dans l'onglet Tampons et signatures des Preferences."""
    choisi_double = Signal()

    def __init__(self, parent, biblio, genre, auteur="", compact=False):
        super().__init__(parent)
        self.b, self.genre, self.auteur = biblio, genre, auteur
        v = QHBoxLayout(self) if compact else QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.liste = _ListeOrdonnable(self._deplace)
        self.liste.setViewMode(QListWidget.IconMode)
        self.liste.setIconSize(QSize(150, 50) if compact else QSize(200, 70))
        self.liste.setGridSize(QSize(176, 104) if compact else QSize(220, 128))
        self.liste.setWordWrap(True)                 # nom, etoile et categorie sur deux lignes, sans « ... »
        self.liste.setTextElideMode(Qt.ElideNone)
        self.liste.setResizeMode(QListWidget.Adjust)
        self.liste.setMovement(QListWidget.Snap)          # « Static » empecherait de glisser
        self.liste.setDragDropMode(QListWidget.InternalMove)
        self.liste.setToolTip(_("Glissez un élément pour le placer où vous voulez (classés par catégorie)"))
        self.liste.itemDoubleClicked.connect(lambda _x: self.choisi_double.emit())
        v.addWidget(self.liste, 1)
        h = QVBoxLayout() if compact else QHBoxLayout()
        h.setSpacing(4)
        if genre == "tampons":
            b = QPushButton(_("Prêt à l'emploi..."))
            b.setToolTip(_('Payé, Vu, Reçu, Approuvé… datés automatiquement'))
            b.clicked.connect(self.predefini)
            h.addWidget(b)
            b = QPushButton(_('Texte personnalisé...'))
            b.clicked.connect(self.texte_perso)
            h.addWidget(b)
        else:
            b = QPushButton(_('Dessiner...'))
            b.clicked.connect(self.dessiner)
            h.addWidget(b)
        b = QPushButton(_('Importer un fichier...'))
        b.setToolTip(_('Image (PNG, JPG…) ou PDF de ce PC, avec choix de la zone'))
        b.clicked.connect(self.importer)
        h.addWidget(b)
        if True:                                          # tampons et signatures se classent pareil
            b = QPushButton(_('Catégorie et date...') if genre == "tampons" else _('Catégorie...'))
            b.setToolTip(_("Ranger le tampon dans une catégorie, et choisir s'il porte la date (jamais, toujours, ou demandée à chaque pose) et où"))
            b.clicked.connect(self.proprietes)
            h.addWidget(b)
        for txt, f in [(_('Renommer'), self.renommer), (_('Supprimer'), self.supprimer)]:
            b = QPushButton(txt)
            b.clicked.connect(f)
            h.addWidget(b)
        self.b_favori = QPushButton(QIcon(etoile_jaune(16)), _(" Favori"))
        self.b_favori.setToolTip(_("Ajouter aux favoris ou les retirer : les favoris sont en tête du volet, "
                                   "un clic suffit pour les poser, même si leur catégorie est repliée"))
        self.b_favori.clicked.connect(self.defaut)
        h.addWidget(self.b_favori)
        self.liste.setContextMenuPolicy(Qt.CustomContextMenu)
        self.liste.customContextMenuRequested.connect(self._menu)
        from . import bibliotheque as _bib                # renomme ailleurs (volet, autre fenetre) : la liste suit
        self._ecoute = lambda: self.rafraichir(self.courant()) if self.isVisible() else None
        _bib.CHANGEMENTS.append(self._ecoute)
        self.destroyed.connect(lambda *_a, f=self._ecoute: f in _bib.CHANGEMENTS and _bib.CHANGEMENTS.remove(f))
        h.addStretch()
        v.addLayout(h)
        if compact:                                  # la colonne de boutons n'est jamais coupee en bas
            self.setMinimumHeight(h.sizeHint().height() + 4)
        self.rafraichir()

    def rafraichir(self, choisir=None):
        self.liste.clear()
        self.b.favoris(self.genre)                    # ancien « par defaut » devenu favori
        for e in self.b.elements(self.genre):
            est_defaut = bool(e.get("favori"))
            date = e.get("horodatage", "non") != "non"
            pm = _pix_depuis_png(objets.apercu(self.b.lire(e), 70), 70)
            it = QListWidgetItem(QIcon(avec_etoile(pm, 18) if est_defaut else pm),
                                 e["nom"] + (" 🕓" if date else "")
                                 + (f"\n{e['categorie']}" if e.get("categorie") else ""))
            it.setToolTip("<b>" + e["nom"] + "</b>"
                          + ("<br>★ " + _("Favori") if est_defaut else "")
                          + ("<br>" + _("Catégorie : {c}", c=e["categorie"]) if e.get("categorie") else "")
                          + ("<br>" + _("Porte la date") if date else ""))
            it.setData(Qt.UserRole, e)
            self.liste.addItem(it)
            if choisir and e["id"] == choisir["id"]:
                self.liste.setCurrentItem(it)

    def courant(self):
        it = self.liste.currentItem()
        return it.data(Qt.UserRole) if it else None

    def _deplace(self, ids, ident, categorie=None):
        """Element glisse a une autre place : l'ordre est garde (et suit sur vos autres postes). Depose sur un
        element d'une autre categorie, il rejoint cette categorie."""
        e = next((x for x in self.b.elements(self.genre) if x["id"] == ident), None)
        if e is not None and categorie is not None and categorie != e.get("categorie", ""):
            self.b.modifier(e, categorie=categorie)
        self.b.reordonner(self.genre, ids)
        self.rafraichir(next((e for e in self.b.elements(self.genre) if e["id"] == ident), None))

    def _params(self):
        """Reglages de PhilPDF (ordre des tampons prets a l'emploi...) : ce panneau est aussi dans les Preferences et
        dans « Mes tampons », des fenetres a part ; on remonte jusqu'a la fenetre principale."""
        from PySide6.QtWidgets import QApplication
        w = self
        while w is not None:
            if getattr(w, "params", None) is not None and hasattr(w.params, "get"):
                return w.params
            w = w.parentWidget()
        for top in QApplication.topLevelWidgets():
            if getattr(top, "params", None) is not None and hasattr(top.params, "get") and hasattr(top, "onglets"):
                return top.params
        return None

    def predefini(self):
        noms = [n for _i, n, _x, _y in objets.predefinis_ordonnes(self._params())]
        nom, ok = QInputDialog.getItem(self, _("Tampon prêt à l'emploi"), _('Tampon :'), noms, 0, False)
        if ok:
            n, t, c = next(x for x in objets.PREDEFINIS if x[0] == nom)
            e = self.b.ajouter("tampons", nom, objets.tampon_predefini(t, c, self.auteur), dynamique=True, texte=t,
                               couleur=list(c))
            self.rafraichir(e)

    def texte_perso(self):
        d = DialogueTamponTexte(self, self.auteur)
        if d.exec() == QDialog.Accepted and d.texte.text().strip():
            t = d.texte.text().strip().upper()
            rgb = d.couleur.getRgbF()[:3]
            e = self.b.ajouter("tampons", d.texte.text().strip(), objets.tampon_predefini(t, rgb, self.auteur, d.date.isChecked()),
                               dynamique=True, texte=t, couleur=list(rgb), date=d.date.isChecked())
            self.rafraichir(e)

    def dessiner(self):
        d = PaveSignature(self)
        if d.exec() == QDialog.Accepted and d.resultat():
            nom, ok = QInputDialog.getText(self, _('Nom'), _('Nom de cette signature :'), text=_('Signature'))
            e = self.b.ajouter("signatures", nom if ok and nom else _('Signature'), d.resultat())
            self.rafraichir(e)

    def importer(self):
        f, _x = QFileDialog.getOpenFileName(self, _('Importer'), "", _('Images et PDF (*.png *.jpg *.jpeg *.bmp *.tif *.pdf)'))
        if not f:
            return
        z = SelecteurZone(self, f)
        if z.exec() != QDialog.Accepted:
            return
        nom, ok = QInputDialog.getText(self, _('Nom'), _('Nom :'), text=os.path.splitext(os.path.basename(f))[0])
        e = self.b.ajouter(self.genre, nom if ok and nom else _('Importé'), z.resultat())
        self.rafraichir(e)

    def renommer(self):
        e = self.courant()
        if e:
            nom, ok = QInputDialog.getText(self, _('Renommer'), _('Nouveau nom :'), text=e["nom"])
            if ok and nom:
                self.b.renommer(e, nom)
                self.rafraichir(e)

    def supprimer(self):
        e = self.courant()
        if e and QMessageBox.question(self, _('Supprimer'), _('Supprimer « {nom} » de la bibliothèque ?', nom=e['nom'])) == QMessageBox.Yes:
            self.b.supprimer(e)
            self.rafraichir()

    def defaut(self):
        """Etoile : ajoute aux favoris ou les retire."""
        e = self.courant()
        if e:
            self.b.basculer_favori(e)
            self.rafraichir(e)

    def _menu(self, pos):
        it = self.liste.itemAt(pos)
        if not it:
            return
        self.liste.setCurrentItem(it)
        e = it.data(Qt.UserRole)
        from PySide6.QtWidgets import QMenu
        m = QMenu(self)
        m.addAction(QIcon(etoile_jaune(16)), _("Retirer des favoris") if e.get("favori") else _("Ajouter aux favoris"), self.defaut)
        m.addAction(_("Renommer"), self.renommer)
        m.addAction(_("Catégorie et date...") if self.genre == "tampons" else _("Catégorie..."), self.proprietes)
        m.addAction(_("Fond blanc transparent"), self.transparent)
        m.addSeparator()
        m.addAction(_("Supprimer"), self.supprimer)
        m.exec(self.liste.mapToGlobal(pos))

    def transparent(self):
        """Le fond blanc (scan, zone decoupee) cachait le texte sous la signature ou le tampon : on le retire."""
        e = self.courant()
        if not e:
            return
        try:
            n = self.b.rendre_transparent(e)
        except Exception as ex:
            QMessageBox.warning(self, _("Fond blanc transparent"), _("Impossible : {e}", e=ex))
            return
        self.rafraichir(n)

    def proprietes(self):
        e = self.courant()
        if not e:
            QMessageBox.information(self, _("Tampons"), _("Choisissez d'abord un élément dans la liste."))
            return
        d = QDialog(self)
        sig = self.genre != "tampons"
        d.setWindowTitle(_("Signature « {nom} »", nom=e["nom"]) if sig else _("Tampon « {nom} »", nom=e["nom"]))
        f = QFormLayout(d)
        cat = QComboBox()
        cat.setEditable(True)
        cat.addItem("")
        cat.addItems(self.b.categories(self.genre))
        cat.setCurrentText(e.get("categorie", ""))
        cat.lineEdit().setPlaceholderText(_("ex. Pharmacie, SCI, Personnel (vide = sans catégorie)"))
        f.addRow(_("Catégorie"), cat)
        hor = QComboBox()
        for k, t in (("non", _("Sans date")), ("auto", _("Date du jour, automatiquement")),
                     ("demander", _("Demander la date à chaque pose"))):
            hor.addItem(t, k)
        hor.setCurrentIndex(max(0, hor.findData(e.get("horodatage", "non"))))
        f.addRow(_("Date"), hor)
        pos = QComboBox()
        for k, t in (("dessous", _("Sous le tampon")), ("dessus", _("Au-dessus")), ("droite", _("A droite"))):
            pos.addItem(t, k)
        pos.setCurrentIndex(max(0, pos.findData(e.get("position_date", "dessous"))))
        f.addRow(_("Position de la date"), pos)
        if sig:                                           # une signature n'a qu'une categorie
            f.setRowVisible(hor, False)
            f.setRowVisible(pos, False)
        ap = QLabel()
        ap.setAlignment(Qt.AlignCenter)
        ap.setMinimumHeight(90)
        ap.setStyleSheet("background:#fff;border:1px solid #e5e5e5;border-radius:6px")
        f.addRow(ap)

        def maj(*_a):
            brut = self.b.lire(e)
            pdf = brut if sig else objets.horodater(brut, hor.currentData() != "non", self.auteur, pos.currentData())
            ap.setPixmap(_pix_depuis_png(objets.apercu(pdf, 80), 80))
            pos.setEnabled(hor.currentData() != "non")
        hor.currentIndexChanged.connect(maj)
        pos.currentIndexChanged.connect(maj)
        maj()
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(d.accept)
        bb.rejected.connect(d.reject)
        f.addRow(bb)
        if d.exec() == QDialog.Accepted:
            if sig:
                self.b.modifier(e, categorie=cat.currentText().strip())
            else:
                self.b.modifier(e, categorie=cat.currentText().strip(), horodatage=hor.currentData(), position_date=pos.currentData())
            self.rafraichir(e)

    def synchroniser(self):
        from . import miroir, distant
        from PySide6.QtGui import QCursor
        c = miroir.compte_drive(self.b.params)
        f = self.parentWidget()
        while f is not None and not hasattr(f, "synchro_manuelle"):
            f = f.parentWidget()
        if c and f is not None:         # meme fenetre que partout : ce qui va etre recu et envoye, a cocher
            f.synchro_manuelle(parent=self.window(), apres=self.rafraichir)
            return
        if c:                           # Drive en direct, NAS, FTP : on envoie et on recoit tout de suite
            from .dialogues_ia import en_tache
            try:
                en_tache(self, _("Synchronisation"), _("Envoi et réception avec {lieu}...", lieu=miroir.libelle_compte(c)),
                         lambda: (self.b.synchroniser_drive(), miroir.synchroniser(self.b.params, c)))
            except InterruptedError:
                return
            except distant.ErreurDistant as ex:
                QMessageBox.warning(self, "Drive", _("Emplacement de synchronisation injoignable : {raison}", raison=ex))
                return
        r = self.b.synchroniser_drive()
        if r is None:
            QMessageBox.information(self, "Drive", _("Choisissez d'abord votre Drive (Préférences › Drive et dossiers)."))
        else:
            QMessageBox.information(self, "Drive", _('{x} élément(s) reçu(s) de vos autres postes, {x2} envoyé(s) sur le Drive.', x=r[0], x2=r[1]))
        self.rafraichir()

    def choisi(self):
        """(element, octets PDF) a poser ; les tampons a date sont regeneres au jour."""
        e = self.courant() or self.b.par_defaut(self.genre)
        if not e:
            return None, None
        if e.get("dynamique") or (self.genre == "tampons" and e.get("horodatage", "non") != "non"):
            pdf = tampon_a_poser(self, e, self.auteur, self.b)
            return (e, pdf) if pdf else (None, None)
        return e, self.b.lire(e)


def tampon_a_poser(parent, e, auteur="", biblio=None):
    """PDF du tampon a poser. Tampon date : on demande la date (du jour, autre, ou aucune). None si abandon.
    Tampon perso : selon son reglage, sans date, date du jour automatique, ou date demandee a chaque pose."""
    if not e.get("dynamique"):
        brut = biblio.lire(e)
        mode = e.get("horodatage", "non")
        if mode == "auto":
            return objets.horodater(brut, True, auteur, e.get("position_date", "dessous"))
        if mode != "demander":
            return brut
        d = DialogueDateTampon(parent, e, auteur,
                               fabriquer=lambda date: objets.horodater(brut, date, auteur, e.get("position_date", "dessous")))
        return d.resultat() if d.exec() == QDialog.Accepted else None
    if not e.get("date", True):
        return objets.tampon_predefini(e["texte"], tuple(e["couleur"]), auteur, False)
    d = DialogueDateTampon(parent, e, auteur)
    if d.exec() != QDialog.Accepted:
        return None
    return objets.tampon_predefini(e["texte"], tuple(e["couleur"]), auteur, d.date_choisie())


class DialogueDateTampon(QDialog):
    """Au moment de poser un tampon date : date du jour (par defaut), autre date ou sans date ; apercu."""
    memoire = "jour"

    def __init__(self, parent, e, auteur="", fabriquer=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QDateEdit
        from PySide6.QtCore import QDate
        self.e, self.auteur = e, auteur
        self.fabriquer = fabriquer or (lambda date: objets.tampon_predefini(e["texte"], tuple(e["couleur"]), auteur, date))
        self.setWindowTitle(_("Date du tampon « {nom} »", nom=e.get("nom", "")))
        self.setMinimumWidth(380)
        v = QVBoxLayout(self)
        self.r_jour = QRadioButton(_("Date du jour ({date})", date=datetime.date.today().strftime("%d/%m/%Y")))
        self.r_autre = QRadioButton(_("Autre date :"))
        self.r_sans = QRadioButton(_("Sans date"))
        self.quand = QDateEdit(QDate.currentDate())
        self.quand.setCalendarPopup(True)
        self.quand.setDisplayFormat("dd/MM/yyyy")
        self.quand.setMinimumWidth(150)
        self.quand.calendarWidget().setMinimumSize(320, 240)     # le calendrier deroulant n'est plus coupe
        v.addWidget(self.r_jour)
        h = QHBoxLayout()
        h.addWidget(self.r_autre)
        h.addWidget(self.quand)
        h.addStretch()
        v.addLayout(h)
        v.addWidget(self.r_sans)
        {"jour": self.r_jour, "autre": self.r_autre, "sans": self.r_sans}[DialogueDateTampon.memoire].setChecked(True)
        self.apercu = QLabel()
        self.apercu.setAlignment(Qt.AlignCenter)
        self.apercu.setMinimumHeight(90)
        self.apercu.setStyleSheet("background:#fff;border:1px solid #e5e5e5;border-radius:6px")
        v.addWidget(self.apercu)
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.button(QDialogButtonBox.Ok).setText(_("Poser"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        for r in (self.r_jour, self.r_autre, self.r_sans):
            r.toggled.connect(self._maj)
        self.quand.dateChanged.connect(lambda *_a: (self.r_autre.setChecked(True), self._maj()))
        self._maj()

    def date_choisie(self):
        if self.r_sans.isChecked():
            return None
        if self.r_autre.isChecked():
            q = self.quand.date()
            return datetime.date(q.year(), q.month(), q.day())
        return True

    def _maj(self, *_a):
        DialogueDateTampon.memoire = "sans" if self.r_sans.isChecked() else "autre" if self.r_autre.isChecked() else "jour"
        pdf = self.fabriquer(self.date_choisie())
        self.apercu.setPixmap(_pix_depuis_png(objets.apercu(pdf, 70), 70))

    def resultat(self):
        return self.fabriquer(self.date_choisie())


class DialogueTamponTexte(QDialog):
    """Nouveau tampon texte : texte, couleur, et date en option (choisie a la pose)."""

    def __init__(self, parent, auteur=""):
        super().__init__(parent)
        self.auteur = auteur
        self.setWindowTitle(_('Tampon personnalisé'))
        f = QFormLayout(self)
        self.texte = QLineEdit()
        self.texte.setPlaceholderText(_("ex. SAISI, A TRAITER, TRANSMIS"))
        f.addRow(_('Texte du tampon :'), self.texte)
        self.couleur = QColor("#c9252d")
        self.b_coul = QPushButton()
        self.b_coul.clicked.connect(self._coul)
        f.addRow(_('Couleur'), self.b_coul)
        self.date = QCheckBox(_("Tampon daté (la date est choisie au moment de le poser)"))
        f.addRow(self.date)
        self.apercu = QLabel()
        self.apercu.setAlignment(Qt.AlignCenter)
        self.apercu.setMinimumHeight(90)
        self.apercu.setStyleSheet("background:#fff;border:1px solid #e5e5e5;border-radius:6px")
        f.addRow(self.apercu)
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)
        self.texte.textChanged.connect(self._maj)
        self.date.toggled.connect(self._maj)
        self._maj()

    def _coul(self):
        c = QColorDialog.getColor(self.couleur, self, _('Couleur du tampon'))
        if c.isValid():
            self.couleur = c
            self._maj()

    def _maj(self, *_a):
        self.b_coul.setStyleSheet(f"background:{self.couleur.name()};min-height:22px;border:1px solid #999;border-radius:4px")
        t = self.texte.text().strip().upper() or _("TAMPON")
        pdf = objets.tampon_predefini(t, self.couleur.getRgbF()[:3], self.auteur, self.date.isChecked())
        self.apercu.setPixmap(_pix_depuis_png(objets.apercu(pdf, 70), 70))


class DialogueBibliotheque(QDialog):
    """Fenetre « Mes tampons » / « Mes signatures »."""

    def __init__(self, parent, biblio, genre, auteur=""):
        super().__init__(parent)
        self.setWindowTitle(_('Mes tampons') if genre == "tampons" else _('Mes signatures'))
        self.resize(760, 520)
        v = QVBoxLayout(self)
        info = QLabel(_('Rangés sur ce PC') + (_(' et synchronisés avec le Drive (vos autres postes les reçoivent).') if biblio.params.get("drive") else
                                            _('. Indiquez votre Drive dans Préférences pour les retrouver sur vos autres PC.')))
        info.setStyleSheet("color:#555")
        v.addWidget(info)
        self.panneau = PanneauBibliotheque(self, biblio, genre, auteur)
        self.panneau.choisi_double.connect(self.accept)
        v.addWidget(self.panneau, 1)
        bb = QDialogButtonBox()
        if biblio.params.get("drive"):
            b = bb.addButton(_(' Synchroniser avec le Drive'), QDialogButtonBox.ActionRole)
            b.setIcon(icone("synchro", "#0f6cbd"))
            b.clicked.connect(self.panneau.synchroniser)
        self.b_utiliser = bb.addButton(_('Utiliser'), QDialogButtonBox.AcceptRole)
        self.b_utiliser.setDefault(True)
        bb.addButton(_('Fermer'), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.liste = self.panneau.liste

    def courant(self):
        return self.panneau.courant()

    def choisi(self):
        return self.panneau.choisi()

    def rafraichir(self, choisir=None):
        self.panneau.rafraichir(choisir)


# ------------------------------------------------------------------ filigrane
class Apercu(QLabel):
    """Apercu en direct (WYSIWYG) : la page courante du document, avec la modification appliquee
    sur une copie. Rien n'est change dans le document tant qu'on n'a pas valide."""

    def __init__(self, doc, num, appliquer, largeur=320):
        super().__init__()
        self.doc, self.num, self.appliquer, self.largeur = doc, num, appliquer, largeur
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(largeur + 16, int(largeur * 1.414) + 16)
        self.setStyleSheet("background:#e6e6e6;border-radius:6px")
        from PySide6.QtCore import QTimer
        self._t = QTimer(self)
        self._t.setSingleShot(True)
        self._t.timeout.connect(self._rendre)

    def maj(self, *_x):
        self._t.start(120)

    def _rendre(self):
        if self.doc is None:
            return
        tmp = fitz.open()
        tmp.insert_pdf(self.doc, from_page=self.num, to_page=self.num)
        try:
            self.appliquer(tmp)
        except Exception:
            pass
        page = tmp[0]
        k = min(self.largeur / page.rect.width, self.largeur * 1.414 / page.rect.height)
        pm = page.get_pixmap(matrix=fitz.Matrix(k, k), alpha=False)
        img = QImage(pm.samples, pm.width, pm.height, pm.stride, QImage.Format_RGB888).copy()
        self.setPixmap(QPixmap.fromImage(img))


def _avec_apercu(dlg, form_widget, apercu):
    """Formulaire a gauche, apercu a droite."""
    h = QHBoxLayout(dlg)
    form_widget.setMinimumWidth(380)
    h.addWidget(form_widget, 1)
    v = QVBoxLayout()
    t = QLabel(_('Aperçu'))
    t.setStyleSheet("color:#616161;font-weight:600")
    v.addWidget(t)
    v.addWidget(apercu)
    v.addStretch()
    h.addLayout(v)


class DialogueFiligrane(QDialog):
    def __init__(self, parent, params, nb_pages, page_courante, doc=None):
        super().__init__(parent)
        self.params = params
        self.setWindowTitle(_('Filigrane'))
        corps = QWidget()
        f = QFormLayout(corps)
        f.setContentsMargins(0, 0, 0, 0)
        self.modele = QComboBox()
        self.modele.addItems(objets.FILIGRANES + params.get("filigranes_perso", []) + [_('Texte personnalisé...'), _('Image...')])
        f.addRow(_('Modèle'), self.modele)
        self.texte = QLineEdit()
        self.texte.setPlaceholderText(_('Votre texte (sera mémorisé)'))
        f.addRow(_('Texte'), self.texte)
        self.image = None
        self.modele.currentTextChanged.connect(self._modele)
        self.date = QCheckBox(_('Ajouter la date du jour'))
        f.addRow(self.date)
        self.coul = QPushButton()
        self.couleur = QColor("#999999")
        self._maj_coul()
        self.coul.clicked.connect(self._choisir_coul)
        f.addRow(_('Couleur'), self.coul)
        self.opa = QSlider(Qt.Horizontal)
        self.opa.setRange(5, 100)
        self.opa.setValue(25)
        f.addRow(_('Opacité'), self.opa)
        self.angle = QSpinBox()
        self.angle.setRange(-90, 90)
        self.angle.setValue(45)
        self.angle.setSuffix(" °")
        f.addRow(_('Angle'), self.angle)
        self.pos = QComboBox()
        self.pos.addItems([_('Centre (en diagonale)'), _('Haut'), _('Bas')])
        f.addRow(_('Position'), self.pos)
        self.dessous = QCheckBox(_('Derrière le contenu de la page'))
        f.addRow(self.dessous)
        self.pages = QComboBox()
        self.pages.addItems([_('Toutes les pages'), _('Page courante ({x})', x=page_courante + 1)])
        f.addRow(_('Pages'), self.pages)
        self.nb, self.pc = nb_pages, page_courante
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)
        self.apercu = Apercu(doc, page_courante, lambda d: self.appliquer(d, [0]))
        _avec_apercu(self, corps, self.apercu)
        for sig in (self.modele.currentTextChanged, self.texte.textChanged, self.date.toggled, self.opa.valueChanged,
                    self.angle.valueChanged, self.pos.currentIndexChanged, self.dessous.toggled):
            sig.connect(self.apercu.maj)
        self._modele(self.modele.currentText())
        self.apercu.maj()

    def _maj_coul(self):
        self.coul.setStyleSheet(f"background:{self.couleur.name()};min-height:22px;border:1px solid #999;border-radius:4px")

    def _choisir_coul(self):
        c = QColorDialog.getColor(self.couleur, self)
        if c.isValid():
            self.couleur = c
            self._maj_coul()
            self.apercu.maj()

    def _modele(self, m):
        self.texte.setEnabled(m == _("Texte personnalisé..."))
        if m == _("Image..."):
            f, _x = QFileDialog.getOpenFileName(self, _('Image du filigrane'), "", _('Images (*.png *.jpg *.jpeg)'))
            self.image = f or None

    def _texte(self, memoriser=False):
        m = self.modele.currentText()
        texte = None
        if m == _("Texte personnalisé..."):
            texte = self.texte.text().strip() or None
            if texte and memoriser:
                perso = [x for x in self.params.get("filigranes_perso", []) if x != texte] + [texte]
                self.params["filigranes_perso"] = perso[-12:]
                self.params.enregistrer()
        elif m != _("Image..."):
            texte = m
        if texte and self.date.isChecked():
            texte += " – " + datetime.date.today().strftime("%d/%m/%Y")
        return texte

    def appliquer(self, doc, pages=None):
        apercu = pages is not None
        texte = self._texte(memoriser=not apercu)
        m = self.modele.currentText()
        if pages is None:
            pages = list(range(self.nb)) if self.pages.currentIndex() == 0 else [self.pc]
        if not texte and not (m == _("Image...") and self.image):
            return
        objets.appliquer_filigrane(doc, pages, texte=texte, image=self.image if m == _("Image...") else None,
                                   couleur=self.couleur.getRgbF()[:3], opacite=self.opa.value() / 100,
                                   angle=self.angle.value(), position=["centre", "haut", "bas"][self.pos.currentIndex()],
                                   dessous=self.dessous.isChecked())


# ------------------------------------------------------------------ en-tete et pied de page
class DialogueEntete(QDialog):
    """En-tete, pied de page et numerotation Bates. Reprend ce qui est deja dans le document : reglages poses
    par PhilPDF la fois d'avant, ou numerotation Bates d'un autre logiciel (reconnue, et remplacable)."""
    POSITIONS = (("bas_droite", "En bas à droite"), ("bas_centre", "En bas au centre"), ("bas_gauche", "En bas à gauche"),
                 ("haut_droite", "En haut à droite"), ("haut_centre", "En haut au centre"), ("haut_gauche", "En haut à gauche"),
                 ("marge_gauche", "Marge gauche (verticale)"), ("marge_droite", "Marge droite (verticale)"))

    def __init__(self, parent, doc=None, page_courante=0):
        super().__init__(parent)
        from moteur import entete as EN
        self.setWindowTitle(_('En-tête et pied de page'))
        self.doc = doc
        avant = (EN.reglages(doc) if doc is not None else None) or {}
        self.pose_philpdf = bool(doc is not None and EN.deja_pose(doc))
        self.bates_trouve = None if (doc is None or self.pose_philpdf) else EN.chercher_bates(doc)
        corps = QWidget()
        f = QFormLayout(corps)
        f.setContentsMargins(0, 0, 0, 0)
        f.setRowWrapPolicy(QFormLayout.WrapLongRows)
        # ce qui est deja dans le document
        self.remplacer = None
        if self.pose_philpdf or self.bates_trouve:
            bt = self.bates_trouve
            info = QLabel(_("Ce document a déjà un en-tête, un pied de page ou une numérotation posés par PhilPDF : "
                            "les réglages d'alors sont repris ci-dessous.") if self.pose_philpdf else
                          _("Numérotation Bates trouvée dans le document : {a} à {b} ({n} page(s)). Elle est reprise "
                            "ci-dessous.", a=f"{bt['prefixe']}{bt['premier']:0{bt['chiffres']}d}{bt['suffixe']}",
                            b=f"{bt['prefixe']}{bt['dernier']:0{bt['chiffres']}d}{bt['suffixe']}", n=bt["pages"]))
            info.setWordWrap(True)
            info.setStyleSheet("background:#e6f0fc;border-radius:4px;padding:6px")
            f.addRow(info)
            self.remplacer = QCheckBox(_("Remplacer ce qui y est déjà (sinon, ajouté par-dessus)"))
            self.remplacer.setChecked(True)
            f.addRow(self.remplacer)
        aide = QLabel(_('Codes : {page} numéro de page, {pages} nombre de pages, {date} date du jour, '
                        '{bates} numéro Bates (réglé plus bas).'))
        aide.setWordWrap(True)
        aide.setStyleSheet("color:#616161")
        f.addRow(aide)
        self.champs = {}
        champs_avant = avant.get("champs") or {}
        for cle, lib, defaut in [("hg", _('En-tête gauche'), ""), ("hc", _('En-tête centre'), ""), ("hd", _('En-tête droite'), ""),
                                 ("bg", _('Pied gauche'), ""), ("bc", _('Pied centre'), _('Page {page} / {pages}')), ("bd", _('Pied droite'), "")]:
            e = QLineEdit(champs_avant.get(cle, defaut if not (avant or self.bates_trouve) else ""))
            self.champs[cle] = e
            f.addRow(lib, e)
        self.taille = QSpinBox()
        self.taille.setRange(6, 24)
        self.taille.setValue(int(avant.get("taille", 9)))
        f.addRow(_('Taille (pt)'), self.taille)
        self.marge = QSpinBox()
        self.marge.setRange(10, 80)
        self.marge.setValue(int(avant.get("marge", 36)))
        self.marge.setSuffix(" pt")
        f.addRow(_('Marge'), self.marge)
        # numerotation Bates : un numero unique et continu sur chaque page (pieces d'un dossier, avocats, expertises)
        tb = QLabel("<b>" + _("Numérotation Bates") + "</b>")
        f.addRow(tb)
        bv = avant.get("bates") or {}
        bt = self.bates_trouve or {}
        self.b_actif = QCheckBox(_("Numéroter chaque page"))
        self.b_actif.setObjectName("bates_actif")
        self.b_actif.setChecked(bool(bv.get("position")) or bool(bt))
        f.addRow(self.b_actif)
        self.b_prefixe = QLineEdit(bv.get("prefixe", bt.get("prefixe", "")))
        self.b_prefixe.setObjectName("bates_prefixe")
        self.b_prefixe.setPlaceholderText(_("ex. DOSSIER-"))
        f.addRow(_("Préfixe"), self.b_prefixe)
        self.b_debut = QSpinBox()
        self.b_debut.setObjectName("bates_debut")
        self.b_debut.setRange(0, 99999999)
        self.b_debut.setValue(int(bv.get("debut", bt.get("premier", 1))))
        f.addRow(_("Premier numéro"), self.b_debut)
        self.b_chiffres = QSpinBox()
        self.b_chiffres.setObjectName("bates_chiffres")
        self.b_chiffres.setRange(1, 12)
        self.b_chiffres.setValue(int(bv.get("chiffres", bt.get("chiffres", 6))))
        f.addRow(_("Nombre de chiffres"), self.b_chiffres)
        self.b_suffixe = QLineEdit(bv.get("suffixe", bt.get("suffixe", "")))
        self.b_suffixe.setPlaceholderText(_("ex. -A"))
        f.addRow(_("Suffixe"), self.b_suffixe)
        self.b_position = QComboBox()
        self.b_position.setObjectName("bates_position")
        for k, lib in self.POSITIONS:
            self.b_position.addItem(_(lib), k)
        pos = bv.get("position") or self._position_trouvee() or "bas_droite"
        self.b_position.setCurrentIndex(max(0, self.b_position.findData(pos)))
        f.addRow(_("Position"), self.b_position)
        self.b_angle = QSpinBox()
        self.b_angle.setObjectName("bates_angle")
        self.b_angle.setRange(-180, 180)
        self.b_angle.setSuffix(" °")
        self.b_angle.setValue(int(bv.get("angle", 0)))
        self.b_angle.setToolTip(_("Inclinaison du numéro, en degrés (positif : vers le haut). Les marges gauche et "
                                  "droite sont déjà à la verticale."))
        f.addRow(_("Inclinaison"), self.b_angle)
        self.b_exemple = QLabel()
        self.b_exemple.setStyleSheet("color:#1462c2")
        self.b_exemple.setWordWrap(True)
        f.addRow(self.b_exemple)
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)
        self.total = len(doc) if doc is not None else 1
        self.page_courante = page_courante
        self.apercu = Apercu(doc, page_courante, lambda d: self.appliquer(d, premier=page_courante + 1, total=self.total,
                                                                          apercu=True))
        _avec_apercu(self, corps, self.apercu)
        for e in self.champs.values():
            e.textChanged.connect(self.apercu.maj)
        for w in (self.taille, self.marge, self.b_angle):
            w.valueChanged.connect(self.apercu.maj)
        for w in (self.b_prefixe, self.b_suffixe):
            w.textChanged.connect(self._maj_bates)
        for w in (self.b_debut, self.b_chiffres):
            w.valueChanged.connect(self._maj_bates)
        self.b_position.currentIndexChanged.connect(self._maj_bates)
        self.b_actif.toggled.connect(self._maj_bates)
        if self.remplacer is not None:
            self.remplacer.toggled.connect(self.apercu.maj)
        self._maj_bates()
        self.apercu.maj()

    def _position_trouvee(self):
        """Position de la numerotation trouvee : bas / haut, gauche / centre / droite, ou marge verticale."""
        bt = self.bates_trouve
        if not bt or self.doc is None:
            return None
        n, rs = next(iter(bt["rects"].items()))
        r, R = fitz.Rect(rs[0]), self.doc[int(n)].rect
        if r.height > r.width * 1.5:
            return "marge_gauche" if r.x0 < R.width / 2 else "marge_droite"
        cote = "haut" if r.y1 < R.height / 2 else "bas"
        cx = (r.x0 + r.x1) / 2
        return cote + "_" + ("gauche" if cx < R.width / 3 else "droite" if cx > R.width * 2 / 3 else "centre")

    def bates(self, n):
        """Numero Bates de la n-ieme page numerotee (0 = la premiere)."""
        return f"{self.b_prefixe.text()}{self.b_debut.value() + n:0{self.b_chiffres.value()}d}{self.b_suffixe.text()}"

    def _maj_bates(self, *_a):
        actif = self.b_actif.isChecked()
        for w in (self.b_prefixe, self.b_debut, self.b_chiffres, self.b_suffixe, self.b_position, self.b_angle):
            w.setEnabled(actif)
        self.b_exemple.setText(_("Pages : {a} à {b}", a=self.bates(0), b=self.bates(max(0, self.total - 1)))
                               if actif else _("Pas de numérotation (le code {bates} reste utilisable dans les champs)."))
        self.apercu.maj()

    def dernier_bates(self):
        """Prochain numero libre apres ce document (pour continuer sur le document suivant)."""
        return self.b_debut.value() + self.total

    def reglages(self):
        return {"champs": {k: e.text() for k, e in self.champs.items()}, "taille": self.taille.value(),
                "marge": self.marge.value(),
                "bates": {"prefixe": self.b_prefixe.text(), "debut": self.b_debut.value(),
                          "chiffres": self.b_chiffres.value(), "suffixe": self.b_suffixe.text(),
                          "position": self.b_position.currentData() if self.b_actif.isChecked() else "",
                          "angle": self.b_angle.value()}}

    def appliquer(self, doc, premier=1, total=None, apercu=False):
        from moteur import entete as EN
        date = datetime.date.today().strftime("%d/%m/%Y")
        t, m = self.taille.value(), self.marge.value()
        total = total or len(doc)
        if self.remplacer is not None and self.remplacer.isChecked():
            if self.pose_philpdf:
                EN.retirer(doc)
            elif self.bates_trouve:
                EN.effacer_bates(doc, self.bates_trouve, decalage=premier - 1)
        for n, page in enumerate(doc):
            avant = page.get_contents()
            for cle, e in self.champs.items():
                try:
                    txt = e.text().format(page=premier + n, pages=total, date=date,
                                          bates=self.bates(premier - 1 + n)) if e.text() else ""
                except (KeyError, IndexError, ValueError):
                    txt = e.text()
                if txt:
                    EN.poser(page, txt, ("haut_" if cle[0] == "h" else "bas_") +
                             {"g": "gauche", "c": "centre", "d": "droite"}[cle[1]], t, m)
            if self.b_actif.isChecked():
                EN.poser(page, self.bates(premier - 1 + n), self.b_position.currentData(), t, m,
                         angle=self.b_angle.value(), couleur=(0.15, 0.15, 0.15))
            EN.marquer(page, avant)
        if not apercu:
            EN.enregistrer_reglages(doc, self.reglages())


# ------------------------------------------------------------------ arriere-plan
class DialogueFond(QDialog):
    def __init__(self, parent, doc, page_courante):
        super().__init__(parent)
        self.setWindowTitle(_('Arrière-plan'))
        corps = QWidget()
        f = QFormLayout(corps)
        f.setContentsMargins(0, 0, 0, 0)
        self.couleur = QColor("#fff8e1")
        self.coul = QPushButton()
        self.coul.clicked.connect(self._choisir)
        f.addRow(_('Couleur'), self.coul)
        self.pages = QComboBox()
        self.pages.addItems([_('Toutes les pages'), _('Page courante ({x})', x=page_courante + 1)])
        f.addRow(_('Pages'), self.pages)
        self.nb, self.pc = len(doc), page_courante
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)
        self.apercu = Apercu(doc, page_courante, lambda d: self.appliquer(d, [0]))
        _avec_apercu(self, corps, self.apercu)
        self._maj()

    def _maj(self):
        self.coul.setStyleSheet(f"background:{self.couleur.name()};min-height:22px;border:1px solid #999;border-radius:4px")
        self.apercu.maj()

    def _choisir(self):
        c = QColorDialog.getColor(self.couleur, self, _('Couleur de fond des pages'))
        if c.isValid():
            self.couleur = c
            self._maj()

    def appliquer(self, doc, pages=None):
        if pages is None:
            pages = range(self.nb) if self.pages.currentIndex() == 0 else [self.pc]
        for n in pages:
            p = doc[n]
            p.draw_rect(p.rect, color=None, fill=self.couleur.getRgbF()[:3], overlay=False)


# ------------------------------------------------------------------ numerisation
class DialogueNumeriser(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        from moteur import scanner
        self.sc = scanner
        self.setWindowTitle(_('Numériser'))
        self.setMinimumWidth(560)
        v = QVBoxLayout(self)
        f = QFormLayout()
        self.app = QComboBox()
        try:
            fen = int(parent.winId()) if parent is not None else None
        except Exception:                               # noqa: BLE001
            fen = None
        self.liste = scanner.scanners(reseau=False, fenetre=fen)
        for i, n in self.liste:
            self.app.addItem(n, i)
        if sys.platform == "win32" and any(not str(i).startswith(("twain", "escl", "http")) for i, _n in self.liste):
            # la fenetre de Windows ne connait que les scanners WIA : proposee seulement s'il y en a un sur ce poste
            self.app.addItem(_('Fenêtre de numérisation de Windows (réglages avancés)...'), None)
            self.app.setItemData(self.app.count() - 1,
                                 _("La fenêtre standard de Windows pour les scanners WIA : aperçu, zone à numériser, "
                                   "réglages du scanner. Une page à la fois."), Qt.ToolTipRole)
        f.addRow(_('Scanner'), self.app)
        # scanners du reseau sans pilote (eSCL) : cherches a cote, ajoutes des qu'ils repondent
        self.etat_reseau = QLabel(_("Recherche des scanners du réseau..."))
        self.etat_reseau.setStyleSheet("color:#666")
        f.addRow("", self.etat_reseau)
        import threading
        self._reseau = None
        threading.Thread(target=lambda: setattr(self, "_reseau", scanner.scanners_reseau()), daemon=True).start()
        self._t_reseau = QTimer(self, interval=300, timeout=self._reseau_trouve)
        self._t_reseau.start()
        self.source = QComboBox()
        self.source.addItems([_('Chargeur, recto-verso'), _('Chargeur, recto'), _('Vitre')])
        self.source.setCurrentIndex(1)
        f.addRow(_('Source'), self.source)
        v.addLayout(f)
        g = QGroupBox(_('Mode'))
        gv = QVBoxLayout(g)
        self.modes = QButtonGroup(self)
        for i, (cle, titre, desc) in enumerate([
                ("auto", _('Automatique (conseillé)'), _('Texte en noir et blanc net, logos et photos gardés en couleur')),
                ("nb", _('Noir et blanc (monochrome)'), _('Courriers, factures, contrats : le plus léger')),
                ("gris", _('Niveaux de gris'), _('Tampons, signatures, documents pâles ou tramés')),
                ("couleur", _('Couleur'), _('Photos, plans, documents en couleur'))]):
            from .cases import RadioLong
            r = RadioLong(f"{titre}  —  {desc}")        # passe a la ligne (allemand...)
            r.setProperty("cle", cle)
            if i == 0:
                r.setChecked(True)
            self.modes.addButton(r, i)
            gv.addWidget(r)
        v.addWidget(g)
        h = QHBoxLayout()
        h.addWidget(QLabel(_('Résolution')))
        self.dpi = QComboBox()
        self.dpi.addItems(["150", "200", "300", "600"])
        self.dpi.setCurrentText("300")
        h.addWidget(self.dpi)
        h.addWidget(QLabel(_('dpi · 300 conseillé pour la reconnaissance du texte')))
        h.addStretch()
        v.addLayout(h)
        self.ocr = QCheckBox(_('Reconnaître le texte (OCR français)'))
        self.ocr.setChecked(True)
        self.blanches = QCheckBox(_('Supprimer les pages blanches'))
        self.blanches.setChecked(True)
        self.redresser = QCheckBox(_('Redresser les pages'))
        self.redresser.setChecked(True)
        self.interface = QCheckBox(_("Ouvrir la fenêtre du pilote du scanner (réglages du fabricant)"))
        self.interface.setToolTip(_("Pour un scanner TWAIN : si la numérisation directe ne marche pas, la fenêtre de son pilote s'ouvre."))
        from . import ia as _ia
        self.nommer = QCheckBox(_("Proposer un nom avec l'IA (expéditeur, objet, date)"))
        self.nommer.setToolTip(_("A la fin, l'IA lit le document et propose un nom ; rien n'est envoyé sans votre accord."))
        self.nommer.setChecked(_ia.disponible(parent.params) and parent.params.get("scan_nommer", True)
                               if hasattr(parent, "params") else False)
        self.nommer.setVisible(hasattr(parent, "params") and _ia.disponible(parent.params))
        for c in (self.ocr, self.blanches, self.redresser, self.interface, self.nommer):
            v.addWidget(c)
        self.app.currentIndexChanged.connect(lambda _i: self.interface.setVisible(str(self.app.currentData() or "").startswith("twain:")))
        self.interface.setVisible(str(self.app.currentData() or "").startswith("twain:"))
        self.estimation = QLabel()
        self.estimation.setStyleSheet("background:#f7f7f7;border-radius:8px;padding:10px")
        v.addWidget(self.estimation)
        self.modes.buttonClicked.connect(self._estimer)
        self.dpi.currentTextChanged.connect(self._estimer)
        bb = QDialogButtonBox()
        bb.addButton(_('Numériser'), QDialogButtonBox.AcceptRole)
        bb.addButton(_('Annuler'), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self._choix = (getattr(parent, "params", None) or {}).get("numeriser") or {}
        self._remettre_choix()
        self._estimer()

    # -- choix gardes d'une fois sur l'autre, propres a ce poste (parametres locaux, non synchronises)
    def _remettre_choix(self):
        c = self._choix
        if not c:
            return
        i = self.app.findText(c.get("scanner") or "")
        if i >= 0:
            self.app.setCurrentIndex(i)
        if 0 <= int(c.get("source", -1)) < self.source.count():
            self.source.setCurrentIndex(int(c["source"]))
        for b in self.modes.buttons():
            if b.property("cle") == c.get("mode"):
                b.setChecked(True)
        if str(c.get("dpi", "")) in [self.dpi.itemText(k) for k in range(self.dpi.count())]:
            self.dpi.setCurrentText(str(c["dpi"]))
        for cle, case in (("ocr", self.ocr), ("blanches", self.blanches), ("redresser", self.redresser),
                          ("interface", self.interface)):
            if cle in c:
                case.setChecked(bool(c[cle]))

    def memoriser_choix(self, params):
        params["numeriser"] = {"scanner": self.app.currentText(), "source": self.source.currentIndex(), "mode": self.mode(),
                               "dpi": self.dpi.currentText(), "ocr": self.ocr.isChecked(),
                               "blanches": self.blanches.isChecked(), "redresser": self.redresser.isChecked(),
                               "interface": self.interface.isChecked()}
        try:
            params.enregistrer()
        except Exception:                               # noqa: BLE001
            pass

    def _reseau_trouve(self):
        if self._reseau is None:
            return
        self._t_reseau.stop()
        connus = {n for _i, n in self.liste}
        nouveaux = [(i, n) for i, n in self._reseau if n not in connus]
        fenetre_windows = self.app.currentData() is None
        for i, n in nouveaux:
            self.app.insertItem(self.app.count() - (1 if sys.platform == "win32" else 0), n, i)
        self.liste += nouveaux
        if nouveaux and fenetre_windows and self.app.currentData() is None:
            self.app.setCurrentIndex(0)                 # un vrai scanner plutot que la fenetre de Windows
        voulu = self._choix.get("scanner") if getattr(self, "_choix", None) else None
        if voulu and self.app.findText(voulu) >= 0:      # scanner du reseau choisi la derniere fois
            self.app.setCurrentIndex(self.app.findText(voulu))
        self.etat_reseau.setText(_("{n} scanner(s) trouvé(s) sur le réseau.", n=len(self._reseau)) if self._reseau else
                                 _("Aucun scanner réseau sans pilote trouvé (voir Aide > Journal pour le détail)."))
        if not self.liste:
            self.etat_reseau.setText(self.etat_reseau.text() + " " + _("Aucun scanner détecté : la fenêtre de Windows reste possible."))

    def mode(self):
        return self.modes.checkedButton().property("cle")

    def _estimer(self, *_x):
        m, dpi = self.mode(), int(self.dpi.currentText())
        self.estimation.setText(_('Estimation : <b>≈ {estimer_ko} Ko par page</b> · format conseillé : <b>PDF A4, {x} dpi, mode {x2}</b>', estimer_ko=self.sc.estimer_ko(m, dpi), x=self.sc.DPI_CONSEILLE[m], x2='automatique' if m == 'auto' else self.modes.checkedButton().text().split('  ')[0].lower()))

    def numeriser(self):
        ident = self.app.currentData()
        src = ["recto_verso", "chargeur", "vitre"][self.source.currentIndex()]
        dpi = int(self.dpi.currentText())
        if ident is None:
            images = self.sc.dialogue_windows()
        else:
            fen = int(self.parent().winId()) if self.parent() is not None else None
            try:
                images = self.sc.numeriser(ident, self.mode(), dpi, src, fenetre=fen, interface=self.interface.isChecked())
            except Exception as e:
                from moteur.scanner import OuvertureImpossible
                if isinstance(e, OuvertureImpossible) or not str(ident).startswith("twain:") or self.interface.isChecked():
                    raise
                # pilote TWAIN qui refuse la numerisation directe : on reessaie avec sa propre fenetre
                images = self.sc.numeriser(ident, self.mode(), dpi, src, fenetre=fen, interface=True)
        return self.sc.assembler(images, self.mode(), dpi, self.blanches.isChecked(), self.redresser.isChecked())


# ------------------------------------------------------------------ export
class DialogueExporter(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(_('Exporter'))
        f = QFormLayout(self)
        self.format = QComboBox()
        self.format.addItems([_('Word (.docx)'), _('Images JPG'), _('Images PNG'), _('Texte (.txt)'),
                              _('Excel (.xlsx) : les tableaux')])
        f.addRow(_('Format'), self.format)
        self.dpi = QComboBox()
        self.dpi.addItems(["96", "150", "200", "300"])
        self.dpi.setCurrentText("150")
        f.addRow(_('Résolution des images (dpi)'), self.dpi)
        self.qualite = QSpinBox()
        self.qualite.setRange(30, 100)
        self.qualite.setValue(85)
        f.addRow(_('Qualité JPG'), self.qualite)
        bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)


# ------------------------------------------------------------------ synchronisation des sessions
from PySide6.QtCore import QThread
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView


class TacheRecherche(QThread):
    """Recherche en cascade en arriere-plan ; `etape` a chaque fichier resolu."""
    etape = Signal(int, str, str)          # indice, chemin trouve ("" si non), comment
    fini = Signal(list)

    def __init__(self, session, machine, fichiers, delai=None):
        super().__init__()
        self.s, self.machine, self.fichiers, self.delai, self.stop = session, machine, fichiers, delai, False

    def run(self):
        res = self.s.retrouver_tous(self.machine, self.fichiers, arret=lambda: self.stop, delai=self.delai,
                                    progression=lambda i, c, cm: self.etape.emit(i, c or "", cm))
        self.fini.emit(res)


class DialogueSynchro(QDialog):
    """Synchronisation manuelle : etat de chaque fichier de l'autre poste, designation a la main des
    introuvables (PhilPDF apprend), et table des correspondances de dossiers apprises."""

    def __init__(self, parent, session, machine=None, resultats=None, fichiers_ouverts=0):
        super().__init__(parent)
        from .session import date_fr, nb_fichiers
        self.s, self._df, self._nb = session, date_fr, nb_fichiers
        self.setWindowTitle(_('Synchroniser les fichiers ouverts entre postes'))
        self.resize(900, 520)
        v = QVBoxLayout(self)
        h = QHBoxLayout()
        h.addWidget(QLabel(_('Ce poste : <b>{machine}</b>.  Reprendre les fichiers de :', machine=session.params['machine'])))
        self.machines = QComboBox()
        for m, d, n in session.autres_machines():
            self.machines.addItem(_('{m} — {nb}, le {date}', m=m, nb=nb_fichiers(n), date=date_fr(d)), m)
        if machine:
            self.machines.setCurrentIndex(max(0, self.machines.findData(machine)))
        h.addWidget(self.machines, 1)
        v.addLayout(h)
        self.onglets = QTabWidget()
        v.addWidget(self.onglets, 1)
        # --- onglet fichiers
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([_('Fichier'), _('Emplacement sur ce poste'), _('Comment'), ""])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.verticalHeader().hide()
        self.onglets.addTab(self.table, _('Fichiers'))
        # --- onglet correspondances
        w = QWidget()
        vc = QVBoxLayout(w)
        vc.setContentsMargins(0, 6, 0, 0)
        expl = QLabel(_("Correspondances de dossiers apprises : quand un fichier de l'autre poste est retrouvé ailleurs ici, PhilPDF retient le lien entre les deux dossiers et leur racine commune (ex. C:\\Users\\Phil → C:\\Users\\Autre)."))
        expl.setWordWrap(True)
        expl.setStyleSheet("color:#555")
        vc.addWidget(expl)
        self.corr = QTableWidget(0, 4)
        self.corr.setHorizontalHeaderLabels([_('Poste'), _("Dossier sur l'autre poste"), _('Dossier ici'), ""])
        self.corr.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.corr.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.corr.verticalHeader().hide()
        vc.addWidget(self.corr, 1)
        self.onglets.addTab(w, _('Correspondances apprises'))
        # --- bas
        self.remplacer = QCheckBox(_('Remplacer les fichiers ouverts ici'))
        self.remplacer.setChecked(True)
        self.remplacer.setVisible(fichiers_ouverts > 0)
        v.addWidget(self.remplacer)
        bb = QDialogButtonBox()
        self.b_ouvrir = bb.addButton(_('Ouvrir les fichiers cochés'), QDialogButtonBox.AcceptRole)
        self.b_relancer = bb.addButton(_('Relancer la recherche'), QDialogButtonBox.ActionRole)
        bb.addButton(_('Fermer'), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        self.b_relancer.clicked.connect(lambda: self.charger(None))
        v.addWidget(bb)
        self.t = None
        self.machines.currentIndexChanged.connect(lambda _x: self.charger(None))
        self.remplir_corr()
        self.charger(resultats)

    # ------------------------------------------------------------ fichiers
    def machine(self):
        return self.machines.currentData()

    def charger(self, resultats):
        self._arreter()
        m = self.machine()
        self.fichiers = self.s.lire().get(m, {}).get("fichiers", []) if m else []
        self.date = self._df(self.s.lire().get(m, {}).get("maj", "")) if m else ""
        self.trouves = {}
        self.table.setRowCount(len(self.fichiers))
        for i, e in enumerate(self.fichiers):
            it = QTableWidgetItem(e["nom"])
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked)
            it.setToolTip(_('Sur {m} : {chemin}', m=m, chemin=e['chemin']))
            self.table.setItem(i, 0, it)
            self.table.setItem(i, 1, QTableWidgetItem(_("recherche...")))
            self.table.setItem(i, 2, QTableWidgetItem(""))
            b = QPushButton(_('Désigner...'))
            b.setToolTip(_('Indiquer à la main où est ce fichier sur ce poste ; PhilPDF retiendra le dossier'))
            b.clicked.connect(lambda _x=False, i=i: self.designer(i))
            self.table.setCellWidget(i, 3, b)
        if resultats is not None and len(resultats) == len(self.fichiers):
            for i, (c, cm) in enumerate(resultats):
                self._etape(i, c or "", cm)
        elif self.fichiers:
            self.t = TacheRecherche(self.s, m, self.fichiers)
            self.t.etape.connect(self._etape)
            self.t.start()
        self.table.resizeColumnToContents(0)

    def _etape(self, i, chemin, comment):
        if i >= self.table.rowCount():
            return
        gris, vert = QColor("#999999"), QColor("#1d5a2b")
        if chemin:
            self.trouves[i] = chemin
            self.table.item(i, 0).setCheckState(Qt.Checked)
            self.table.item(i, 1).setText(chemin)
            self.table.item(i, 2).setText(comment)
            for c in (0, 1, 2):
                self.table.item(i, c).setForeground(vert)
        elif comment:
            self.table.item(i, 1).setText(_('introuvable sur {machine} (ouvert sur {machine2} le {date})', machine=self.s.params['machine'], machine2=self.machine(), date=self.date))
            self.table.item(i, 2).setText(_("recherche limitée") if comment == _("introuvable (recherche limitée)") else "")
            for c in (0, 1, 2):
                self.table.item(i, c).setForeground(gris)
        else:
            self.table.item(i, 1).setText(_("recherche..."))

    def designer(self, i):
        from .session import empreinte
        e = self.fichiers[i]
        f, _x = QFileDialog.getOpenFileName(self, _('Où est « {nom} » sur ce poste ?', nom=e['nom']), "", _('PDF (*.pdf);;Tous (*)'))
        if not f:
            return
        if e.get("empreinte") and empreinte(f) != e["empreinte"]:
            if QMessageBox.question(self, _('Synchroniser'), _("Ce fichier n'a pas le même contenu que celui ouvert sur {machine}. L'utiliser quand même ?", machine=self.machine())) != QMessageBox.Yes:
                return
        self.s.apprendre_depuis(self.machine(), e, f)
        self._etape(i, f, _('désigné à la main (appris)'))
        self.remplir_corr()

    # ------------------------------------------------------------ correspondances
    def remplir_corr(self):
        lignes = self.s.correspondances()
        self.corr.setRowCount(len(lignes))
        for r, (m, a, b) in enumerate(lignes):
            for c, t in enumerate((m, a, b)):
                self.corr.setItem(r, c, QTableWidgetItem(t))
            bo = QPushButton(_('Oublier'))
            bo.clicked.connect(lambda _x=False, m=m, a=a: (self.s.oublier(m, a), self.remplir_corr()))
            self.corr.setCellWidget(r, 3, bo)
        self.corr.resizeColumnToContents(0)

    # ------------------------------------------------------------ resultat
    def choisis(self):
        """[(chemin, page, zoom)] a ouvrir ; les correspondances trouvees sont apprises."""
        out = []
        for i, c in sorted(self.trouves.items()):
            if self.table.item(i, 0).checkState() == Qt.Checked:
                e = self.fichiers[i]
                self.s.apprendre_depuis(self.machine(), e, c)
                out.append((c, e.get("page", 0), e.get("zoom")))
        return out

    def _arreter(self):
        if self.t:
            self.t.stop = True
            self.t.wait(3000)
            self.t = None

    def done(self, r):
        self._arreter()
        super().done(r)



def oeil(champ):
    """Champ de mot de passe masque, avec un oeil a droite pour l'afficher ou le masquer."""
    from .icones import icone
    champ.setEchoMode(QLineEdit.Password)
    a = champ.addAction(icone("oeil", "#555555"), QLineEdit.TrailingPosition)
    a.setToolTip(_("Afficher le mot de passe"))

    def basculer():
        visible = champ.echoMode() == QLineEdit.Password
        champ.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password)
        a.setIcon(icone("oeil_barre" if visible else "oeil", "#555555"))
        a.setToolTip(_("Masquer le mot de passe") if visible else _("Afficher le mot de passe"))
    a.triggered.connect(basculer)
    return champ


def demander_secret(parent, titre, texte, indice="", avec_indice=False):
    """Comme QInputDialog.getText en mode mot de passe, avec l'oeil et un indice eventuel. Renvoie (texte, ok) ;
    avec_indice (aucun indice encore) : un champ pour en ecrire un, renvoie (texte, ok, indice)."""
    d = QDialog(parent)
    d.setWindowTitle(titre)
    d.setMinimumWidth(420)
    v = QVBoxLayout(d)
    lb = QLabel(texte)
    lb.setWordWrap(True)
    v.addWidget(lb)
    if indice:
        li = QLabel(_("Indice : {indice}", indice=indice))
        li.setWordWrap(True)
        li.setStyleSheet("color:#8a5a00")
        v.addWidget(li)
    champ = oeil(QLineEdit())
    v.addWidget(champ)
    ind = None
    if avec_indice and not indice:
        li = QLabel(_("Indice pour vous souvenir du mot de passe principal (facultatif, enregistré en clair et envoyé à vos "
                      "autres postes ; jamais le mot de passe lui-même) :"))
        li.setWordWrap(True)
        li.setStyleSheet("color:#555;font-size:12px")
        v.addWidget(li)
        ind = QLineEdit()
        ind.setPlaceholderText(_("ex. « le code du carnet bleu »"))
        v.addWidget(ind)
    bb = boutons_fr(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
    bb.accepted.connect(d.accept)
    bb.rejected.connect(d.reject)
    v.addWidget(bb)
    champ.setFocus()
    ok = d.exec() == QDialog.Accepted
    if avec_indice:
        return champ.text(), ok, (ind.text().strip() if ind is not None else "")
    return champ.text(), ok


class DialogueOrdrePredefinis(QDialog):
    """Ordre des tampons prets a l'emploi dans le volet : on les glisse a la place voulue."""

    def __init__(self, parent, params):
        super().__init__(parent)
        from PySide6.QtWidgets import QListWidget, QAbstractItemView, QListWidgetItem, QDialogButtonBox
        self.params = params
        self.setWindowTitle(_("Ordre des tampons prêts à l'emploi"))
        self.resize(360, 460)
        v = QVBoxLayout(self)
        l = QLabel(_("Glissez les tampons dans l'ordre voulu (le volet les montre dans cet ordre) :"))
        l.setWordWrap(True)
        v.addWidget(l)
        self.liste = QListWidget()
        self.liste.setObjectName("ordre_predefinis")
        self.liste.setDragDropMode(QAbstractItemView.InternalMove)
        for i, nom, t, c in objets.predefinis_ordonnes(params):
            it = QListWidgetItem(nom)
            it.setData(Qt.UserRole, i)
            self.liste.addItem(it)
        v.addWidget(self.liste, 1)
        h = QHBoxLayout()
        b = QPushButton(_("Ordre d'origine"))
        b.clicked.connect(self._origine)
        h.addWidget(b)
        h.addStretch(1)
        v.addLayout(h)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self._valider)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def _origine(self):
        items = sorted((self.liste.takeItem(0) for _i in range(self.liste.count())), key=lambda it: it.data(Qt.UserRole))
        for it in items:
            self.liste.addItem(it)

    def _valider(self):
        self.params["ordre_predefinis"] = [self.liste.item(i).data(Qt.UserRole) for i in range(self.liste.count())]
        self.params.enregistrer()
        from . import bibliotheque as _bib
        for f in list(getattr(_bib, "CHANGEMENTS", [])):  # volets ouverts : ils suivent
            try:
                f()
            except Exception:                             # noqa: BLE001
                pass
        self.accept()
