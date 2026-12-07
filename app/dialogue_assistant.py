"""Fenetre « Assistant PhilPDF » : une conversation a cote du document (non bloquante).

- Expliquer : la reponse et ses etapes ; « Montre-moi » ouvre le vrai menu et surligne la ligne, « Ouvrir l'outil »
  lance l'outil. Une etape dont le chemin n'existe pas dans PhilPDF n'a pas de bouton.
- Faire : les actions proposees sont listees (case a cocher chacune), ce qu'elles touchent est encadre en pointilles
  sur les pages ; rien ne change avant « Oui, faire ». Ctrl+Z annule tout d'un coup.
- Recettes : une demande qui revient (compte rendu trimestriel...) s'enregistre et se relance d'un clic.
- Idee : ce que PhilPDF ne sait pas faire peut etre propose au developpeur (page GitHub pre-remplie, vous validez).
"""
import html
import re
import urllib.parse

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut, QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QTextBrowser,
                               QWidget, QCheckBox, QComboBox, QInputDialog, QMessageBox, QScrollArea, QFrame)

from . import assistant as A
from .langue import _

EXEMPLE = _("Ex. : « surligne en vert le paragraphe qui contient gestion », « comment changer la couleur du "
            "surlignage ? », « relève loyers, honoraires et travaux par locataire puis fais-en un document »")


class DialogueAssistant(QDialog):
    def __init__(self, fenetre, question=""):
        super().__init__(fenetre)
        self.fenetre = fenetre
        self.params = fenetre.params
        self.setWindowTitle(_("Assistant PhilPDF"))
        self.setWindowFlag(Qt.WindowMinimizeButtonHint, True)
        self.resize(500, 760)
        self.historique = []
        self.actions = []
        self.onglet_plan = None
        self.derniere_question = ""
        v = QVBoxLayout(self)
        intro = QLabel(_("Dites ce que vous voulez faire, avec vos mots. L'assistant vous montre où cliquer, ou le fait "
                         "pour vous : il vous montre d'abord ce qu'il va toucher, et rien ne change sans votre « Oui ». "
                         "Le texte du document part à l'IA seulement quand vous cliquez sur « Envoyer »."))
        intro.setWordWrap(True)
        intro.setStyleSheet("color:#444")
        v.addWidget(intro)
        h = QHBoxLayout()
        h.addWidget(QLabel(_("Recette :")))
        self.recettes = QComboBox()
        self.recettes.activated.connect(self._choisir_recette)
        h.addWidget(self.recettes, 1)
        self.b_sup_recette = QPushButton(_("Supprimer"))
        self.b_sup_recette.clicked.connect(self._supprimer_recette)
        h.addWidget(self.b_sup_recette)
        v.addLayout(h)
        self.fil = QTextBrowser()
        self.fil.setOpenLinks(False)
        v.addWidget(self.fil, 3)
        self._premier = True
        # zone des etapes (« Montre-moi ») et du plan (actions a cocher, Oui / Non)
        self.zone = QWidget()
        self.vz = QVBoxLayout(self.zone)
        self.vz.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setWidget(self.zone)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)     # tout passe a la ligne, rien ne deborde
        self.sc_zone = sc
        sc.hide()
        v.addWidget(sc, 4)
        self.question = QPlainTextEdit(question)
        self.question.setPlaceholderText(EXEMPLE)
        self.question.setMaximumHeight(92)
        v.addWidget(self.question)
        h = QHBoxLayout()
        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        self.etat.setStyleSheet("color:#666")
        h.addWidget(self.etat, 1)
        b = QPushButton(_("Nouvelle discussion"))
        b.clicked.connect(self.nouvelle)
        h.addWidget(b)
        self.b_envoyer = QPushButton(_("Envoyer"))
        self.b_envoyer.setProperty("primaire", True)
        self.b_envoyer.setToolTip(_("Ctrl + Entrée"))
        self.b_envoyer.clicked.connect(self.envoyer)
        h.addWidget(self.b_envoyer)
        v.addLayout(h)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.envoyer)
        self._maj_recettes()
        self._accueil()

    # ---------------------------------------------------------------- fil de la conversation
    def _accueil(self):
        self.fil.setHtml("<p style='color:#666'>" + html.escape(EXEMPLE) + "</p>")

    def _ajouter(self, qui, md, couleur):
        from PySide6.QtGui import QTextDocument
        if self._premier:                                   # l'exemple d'accueil laisse la place a la conversation
            self.fil.clear()
            self._premier = False
        d = QTextDocument()
        d.setMarkdown(md or "")
        corps = d.toHtml()
        corps = corps[corps.find("<body"):]
        corps = corps[corps.find(">") + 1:corps.rfind("</body>")]
        self.fil.append(f"<p style='color:{couleur};margin-top:10px'><b>{html.escape(qui)}</b></p>{corps}")
        self.fil.verticalScrollBar().setValue(self.fil.verticalScrollBar().maximum())

    def nouvelle(self):
        self.historique.clear()
        self._premier = True
        self._vider_zone()
        self._effacer_apercu()
        self._accueil()

    # ---------------------------------------------------------------- recettes
    def _maj_recettes(self):
        from . import recettes as R
        self.recettes.clear()
        rs = R.liste(self.params)                         # partagees avec les autres postes et les telephones
        self.recettes.addItem(_("— demandes enregistrées —") if rs else _("— aucune pour l'instant —"), None)
        for r in rs:
            self.recettes.addItem(r.get("nom", "?"), r)
        self.recettes.setEnabled(bool(rs))
        self.b_sup_recette.setEnabled(bool(rs))

    def _choisir_recette(self, i):
        r = self.recettes.itemData(i)
        if r:
            self.question.setPlainText(r.get("consigne", ""))

    def _supprimer_recette(self):
        from . import recettes as R
        r = self.recettes.currentData()
        if not r:
            return
        R.supprimer(self.params, r["nom"])
        self._maj_recettes()

    def enregistrer_recette(self, nom=None):
        if not self.derniere_question:
            return False
        if nom is None:
            nom, ok = QInputDialog.getText(self, _("Enregistrer comme recette"),
                                           _("Nom de la recette (ex. « Compte rendu Oxia ») :"))
            if not ok or not nom.strip():
                return False
        from . import recettes as R
        R.ajouter(self.params, nom.strip(), self.derniere_question)
        self._maj_recettes()
        return True

    # ---------------------------------------------------------------- envoi
    def envoyer(self):
        q = self.question.toPlainText().strip()
        if not q:
            return
        from . import dialogues_ia as DIA, ia
        if not DIA.verifier_cle(self, self.params):
            return
        o = self.fenetre.doc_courant()
        if o is not None and not ia.confirmer_envoi(self, ia.texte_document(o.doc, max_car=A.MAX_TEXTE), ia.nom_moteur(self.params)):
            return
        self._vider_zone()
        self._effacer_apercu()
        self._ajouter(_("Vous"), q, "#1462c2")
        self.question.clear()
        self.b_envoyer.setEnabled(False)
        self.etat.setText(_("L'assistant réfléchit..."))
        try:
            r = DIA.executer(self, _("L'assistant lit votre demande et le document..."),
                             lambda: A.demander(self.params, self.fenetre, o, q, self.historique))
        except Exception as e:                                   # noqa: BLE001
            self.etat.setText("")
            self.b_envoyer.setEnabled(True)
            DIA.montrer_erreur(self, e)
            return
        finally:
            ia.MOTEUR_FORCE = None
        self.b_envoyer.setEnabled(True)
        self.etat.setText("")
        self.derniere_question = q
        self.recevoir(r, o)

    def recevoir(self, r, o):
        """Affiche la reponse (dict JSON de l'IA) : texte, etapes a montrer, actions a accepter."""
        if not isinstance(r, dict):
            r = {"reponse": str(r)}
        rep = str(r.get("reponse") or "")
        if r.get("impossible"):
            rep += "\n\n**" + _("Ce que PhilPDF ne sait pas faire :") + "** " + str(r["impossible"])
        self._ajouter(_("Assistant"), rep or "…", "#4338ca")
        self.historique.append((self.derniere_question, rep))
        self.onglet_plan = o
        etapes = [e for e in (r.get("etapes") or []) if isinstance(e, dict)]
        for k, e in enumerate(etapes, 1):
            self._ligne_etape(k, e)
        self.actions = A.preparer(r, o.doc if o is not None else None)
        if self.actions:
            self._plan()
        if r.get("idee"):
            b = QPushButton(_("Proposer cette idée au développeur..."))
            b.setToolTip(str(r["idee"]))
            b.clicked.connect(lambda _x=False, i=str(r["idee"]): self.proposer_idee(i))
            self.vz.addWidget(b)
        if self.derniere_question and (self.actions or etapes):
            b = QPushButton(_("Enregistrer cette demande comme recette..."))
            b.clicked.connect(lambda: self.enregistrer_recette())
            self.vz.addWidget(b)
        self.sc_zone.setVisible(self.vz.count() > 0)

    def _ligne_etape(self, k, e):
        h = QHBoxLayout()
        l = QLabel(f"{k}. " + str(e.get("texte") or ""))
        l.setTextFormat(Qt.PlainText)          # texte brut : une apostrophe reste une apostrophe
        l.setWordWrap(True)
        h.addWidget(l, 1)
        if A.etape_valide(self.fenetre, e):
            if e.get("menu"):
                b = QPushButton(_("Montre-moi"))
                b.clicked.connect(lambda _x=False, c=[str(x) for x in e["menu"]]: A.montrer_menu(self.fenetre, c))
            else:
                b = QPushButton(_("Ouvrir l'outil"))
                b.clicked.connect(lambda _x=False, i=str(e["outil"]): self._ouvrir_outil(i))
            h.addWidget(b)
        w = QWidget()
        w.setLayout(h)
        self.vz.addWidget(w)

    def _ouvrir_outil(self, ident):
        """Ouvre l'outil puis ramene l'assistant au premier plan : la conversation continue sans le rouvrir."""
        try:
            self.fenetre.lancer_outil(ident)
        finally:
            if self.isVisible():
                self.raise_()
                self.activateWindow()

    # ---------------------------------------------------------------- plan : apercu, Oui / Non
    def _plan(self):
        t = QLabel("<b>" + _("Ce que l'assistant propose de faire") + "</b> — " +
                   _("encadré en pointillés violets sur les pages ; décochez ce que vous ne voulez pas."))
        t.setWordWrap(True)
        self.vz.addWidget(t)
        self.cases = []
        for a in self.actions:
            c = QCheckBox()
            c.setChecked(a.faisable)
            c.setEnabled(a.faisable)
            c.toggled.connect(self._maj_apercu)
            self.cases.append(c)
            lib = QLabel(html.escape(a.libelle) + (f" — <span style='color:#b00020'>{html.escape(a.erreur)}</span>"
                                                    if a.erreur else ""))
            lib.setTextFormat(Qt.RichText)
            lib.setWordWrap(True)
            lib.mousePressEvent = lambda _e, c=c: c.setChecked(not c.isChecked()) if c.isEnabled() else None
            h = QHBoxLayout()
            h.setContentsMargins(0, 0, 0, 0)
            h.addWidget(c, 0, Qt.AlignTop)
            h.addWidget(lib, 1)
            w = QWidget()
            w.setLayout(h)
            self.vz.addWidget(w)
            if a.type == "creer_document":            # theme et couleur : choisis ici, avant « Oui, faire »
                from .choix_theme import choix_theme
                from . import fiche_pdf

                from .apercu_fiche import ApercuFiche
                from .assistant import document_a_creer
                o_ = self.fenetre.doc_courant()
                apercu = ApercuFiche(lambda a=a, o_=o_: document_a_creer(a.brut, self.actions, o_.doc if o_ else None),
                                     largeur=140)

                def changer(t, c, a=a, lib=lib, apercu=apercu):
                    a.brut["theme"], a.brut["couleur"] = t, c
                    a.libelle = re.sub(re.escape(fiche_pdf.nom_theme(a.theme_affiche)), fiche_pdf.nom_theme(t), a.libelle, 1)
                    a.theme_affiche = t
                    lib.setText(html.escape(a.libelle))
                    apercu.relancer()
                a.theme_affiche = a.brut.get("theme") if a.brut.get("theme") in fiche_pdf.THEMES else "fiche"
                ch = choix_theme(a.theme_affiche, a.brut.get("couleur"), changer)
                bloc = QWidget()
                vb = QVBoxLayout(bloc)
                vb.setContentsMargins(22, 0, 0, 0)
                vb.addWidget(ch)
                hb = QHBoxLayout()
                hb.addWidget(apercu, 0, Qt.AlignTop)
                indic = QLabel(_("Cliquez sur l'aperçu pour voir le document en grand ; changez le thème ou la couleur "
                                 "si quelque chose ne vous plaît pas."))
                indic.setWordWrap(True)
                indic.setStyleSheet("color:#666")
                hb.addWidget(indic, 1, Qt.AlignTop)
                vb.addLayout(hb)
                self.vz.addWidget(bloc)
            if a.releve is not None:
                bl = QLabel()
                bl.setWordWrap(True)
                bl.setTextFormat(Qt.MarkdownText)
                bl.setText(A.releve_markdown(a.releve))
                bl.setStyleSheet("margin-left:22px")
                self.vz.addWidget(bl)
        h = QHBoxLayout()
        self.b_oui = QPushButton(_("Oui, faire"))
        self.b_oui.setProperty("primaire", True)
        self.b_oui.clicked.connect(self.accepter)
        b_non = QPushButton(_("Non"))
        b_non.clicked.connect(self.refuser)
        h.addWidget(self.b_oui)
        h.addWidget(b_non)
        h.addStretch(1)
        w = QWidget()
        w.setLayout(h)
        self.vz.addWidget(w)
        self._maj_apercu()

    def choisies(self):
        return [a for a, c in zip(self.actions, getattr(self, "cases", [])) if c.isChecked() and a.faisable]

    def _maj_apercu(self):
        o = self.onglet_plan
        if o is None:
            return
        zones = [(p, r) for a in self.choisies() for p, rs in a.zones for r in rs]
        o.assistant_zones = zones
        if zones:
            o.aller_a(zones[0][0], zones[0][1])
        o.rafraichir_pages()
        if hasattr(self, "b_oui"):
            self.b_oui.setEnabled(bool(self.choisies()))

    def _effacer_apercu(self):
        o = self.onglet_plan
        if o is not None and getattr(o, "assistant_zones", None):
            try:
                o.assistant_zones = []
                o.rafraichir_pages()
            except RuntimeError:
                pass

    def accepter(self):
        ch = self.choisies()
        if not ch:
            return
        o = self.onglet_plan
        self._effacer_apercu()
        res = A.faire(ch, o, self.fenetre)
        self._ajouter(_("Fait"), "\n".join(f"- {a.libelle} : {m}" for a, m in res) +
                      ("\n\n" + _("Ctrl+Z annule ces modifications.") if any(a.type not in ("aller_page", "lire", "releve", "creer_document") for a in ch) else ""),
                      "#2a7a3b")
        self._vider_zone(garder_recette=True)
        return res

    def refuser(self):
        self._effacer_apercu()
        self._ajouter(_("Assistant"), _("D'accord, rien n'a été modifié."), "#4338ca")
        self._vider_zone(garder_recette=True)

    def _vider_zone(self, garder_recette=False):
        recette = garder_recette and bool(self.derniere_question)
        while self.vz.count():
            it = self.vz.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.actions, self.cases = [], []
        if recette:
            b = QPushButton(_("Enregistrer cette demande comme recette..."))
            b.clicked.connect(lambda: self.enregistrer_recette())
            self.vz.addWidget(b)
        self.sc_zone.setVisible(self.vz.count() > 0)

    # ---------------------------------------------------------------- idee
    def proposer_idee(self, idee):
        """Page « nouvelle demande » du projet, pre-remplie : l'utilisateur la relit et l'envoie lui-meme."""
        corps = _("Demande faite à l'assistant :\n> {q}\n\nFonction manquante (proposée par l'assistant) :\n{i}",
                  q=self.derniere_question.replace("\n", "\n> "), i=idee)
        url = ("https://github.com/PhilouElChapo/PhilPDF/issues/new?" +
               urllib.parse.urlencode({"title": _("Idée : {i}", i=idee[:80]), "body": corps}))
        from .journal import ecrire
        ecrire("assistant", "idée proposée : " + idee)
        QDesktopServices.openUrl(QUrl(url))

    def closeEvent(self, ev):
        self._effacer_apercu()
        super().closeEvent(ev)


_ouverte = None


def ouvrir(fenetre, question=""):
    """Une seule fenetre d'assistant, placee a droite de la fenetre principale."""
    global _ouverte
    try:
        if _ouverte is not None and _ouverte.isVisible():
            _ouverte.raise_()
            _ouverte.activateWindow()
            if question:
                _ouverte.question.setPlainText(question)
            return _ouverte
    except RuntimeError:
        pass
    _ouverte = DialogueAssistant(fenetre, question)
    g = fenetre.frameGeometry()
    ecran = fenetre.screen().availableGeometry() if fenetre.screen() else None
    x = g.right() - _ouverte.width() - 20
    if ecran is not None:
        x = min(x, ecran.right() - _ouverte.width())
    _ouverte.move(max(0, x), g.top() + 90)
    _ouverte.show()
    return _ouverte
