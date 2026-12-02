"""Assistant PhilPDF (0.9.118) : on lui parle comme a quelqu'un qui connait PhilPDF.

Demande de Philippe (02/12) : « on est en conversation avec Claude qui a le mode d'emploi ; en lui disant ce que l'on veut
faire il te dit quoi faire puis te montre sur le menu ou aller » (mode manuel), et « surligner en vert le paragraphe
contenant le mot gestion, il le fait ; le mieux serait qu'avant on dise oui ou non » (mode automatique).

Principes :
- l'IA recoit le vrai mode d'emploi : les menus reels de la fenetre, la liste des outils, l'etat du document ;
- elle ne touche jamais au fichier : elle choisit dans une LISTE FERMEE d'actions que PhilPDF sait faire ; PhilPDF les
  prepare, montre ce qu'elles toucheront (pointilles, nombre d'endroits), et n'execute qu'apres « Oui » ; Ctrl+Z annule ;
- les additions d'un releve chiffre sont faites par PhilPDF, jamais par l'IA ; chaque montant est verifie dans la page ;
- un chemin de menu invente par l'IA n'est jamais montre ;
- ce qui n'existe pas est dit, avec la possibilite de le proposer comme idee.
"""
import io
import re
import unicodedata
from decimal import Decimal, InvalidOperation

import pymupdf as fitz

from .langue import _

# couleurs des LETTRES (mettre en forme, texte ajoute) : franches et lisibles, pas les teintes pales du surlignage
COULEURS_TEXTE = {"rouge": "#d32f2f", "bleu": "#0f6cbd", "vert": "#2e7d32", "orange": "#e67e00", "violet": "#7b1fa2",
                  "jaune": "#c9a000", "rose": "#c2185b", "noir": "#000000", "gris": "#666666", "blanc": "#ffffff"}
COULEURS = {"jaune": "#ffe600", "vert": "#7ee36e", "bleu": "#6ec8ff", "bleu clair": "#6ec8ff", "rose": "#ff9de0",
            "orange": "#ffa94d", "rouge": "#ff6b6b", "violet": "#c9a7ff", "gris": "#cfcfcf"}
GENRES_TEXTE = ("surligner", "souligner", "barrer")
TYPES = GENRES_TEXTE + ("mettre_en_forme", "remplacer", "biffer", "note", "lien", "ajouter_texte", "signet",
                        "pivoter_pages", "supprimer_pages", "filigrane", "numeroter_pages", "aller_page", "lire", "releve",
                        "creer_document")
MAX_TEXTE = 90000                   # caracteres du document envoyes au plus


# ------------------------------------------------------------------ le mode d'emploi (menus reels)
def _norm(t):
    t = (t or "").replace("&", "").replace("…", "").replace("...", "").strip()
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()


def _texte_action(a):
    return re.sub(r"\s+", " ", (a.text() or "").replace("&&", "\0").replace("&", "").replace("\0", "&")).strip()


def parcourir_menu(menu, chemin=(), profondeur=0):
    """[(chemin, info-bulle)] de toutes les lignes d'un menu (sous-menus compris)."""
    out = []
    if menu is None or profondeur > 5:
        return out
    try:
        menu.aboutToShow.emit()
    except (RuntimeError, AttributeError):
        pass
    for a in menu.actions():
        if a.isSeparator() or not a.isVisible():
            continue
        t = _texte_action(a)
        if not t:
            continue
        c = tuple(chemin) + (t,)
        if a.menu() is not None:
            out += parcourir_menu(a.menu(), c, profondeur + 1)
        else:
            out.append((c, (a.toolTip() or "").strip() if _norm(a.toolTip()) != _norm(t) else ""))
    return out


def menus_barre(fenetre):
    out = []
    for a in fenetre.menuBar().actions():
        if a.menu() is not None and a.isVisible():
            out += parcourir_menu(a.menu(), (_texte_action(a),))
    return out


def _trouver(actions, texte):
    n = _norm(texte)
    for a in actions:
        if not a.isSeparator() and a.isVisible() and _norm(_texte_action(a)) == n:
            return a
    for a in actions:                        # l'IA a un peu abrege : debut de ligne, assez long pour ne pas se tromper
        if a.isSeparator() or not a.isVisible():
            continue
        t = _norm(_texte_action(a))
        if len(n) > 6 and (t.startswith(n) or (n.startswith(t) and len(t) > 6)):
            return a
    return None


def action_du_chemin(barre, chemin):
    actions, a = barre.actions(), None
    for k, bout in enumerate(chemin):
        a = _trouver(actions, bout)
        if a is None:
            return None
        if k < len(chemin) - 1:
            if a.menu() is None:
                return None
            try:
                a.menu().aboutToShow.emit()
            except (RuntimeError, AttributeError):
                pass
            actions = a.menu().actions()
    return a


def etape_valide(fenetre, e):
    """Une etape {"menu": [...]} ou {"outil": "id"} existe-t-elle vraiment ?"""
    from .outils import outil
    if not isinstance(e, dict):
        return False
    if isinstance(e.get("menu"), list) and e["menu"]:
        a = action_du_chemin(fenetre.menuBar(), [str(x) for x in e["menu"]])
        return a is not None and a.menu() is None
    if e.get("outil"):
        return outil(str(e["outil"])) is not None
    return False


def montrer_menu(fenetre, chemin):
    """Ouvre le menu de la barre et surligne la ligne du chemin (sous-menus ouverts un par un)."""
    from PySide6.QtCore import QTimer
    mb = fenetre.menuBar()
    top = _trouver(mb.actions(), chemin[0]) if chemin else None
    if top is None or top.menu() is None:
        return False

    def surligner(menu, reste):
        if not reste or menu is None:
            return
        a = _trouver(menu.actions(), reste[0])
        if a is None:
            return
        menu.setActiveAction(a)
        if a.menu() is not None and len(reste) > 1:
            r = menu.actionGeometry(a)
            a.menu().popup(menu.mapToGlobal(r.topRight()))
            QTimer.singleShot(180, lambda: surligner(a.menu(), reste[1:]))
    mb.setActiveAction(top)
    QTimer.singleShot(200, lambda: surligner(top.menu(), list(chemin[1:])))
    return True


def manuel(fenetre):
    """Le mode d'emploi envoye a l'IA : menus reels, outils, clic droit."""
    from .outils import OUTILS
    lignes = ["# Menus de la fenêtre (chemins exacts)"]
    for c, bulle in menus_barre(fenetre):
        lignes.append(" › ".join(c) + (f" — {bulle}" if bulle else ""))
    lignes.append("\n# Outils (onglet Outils ; identifiant entre crochets)")
    for o in OUTILS:
        lignes.append(f"[{o[0]}] {o[3]} — {o[4]}. {o[5]}")
    lignes.append("\n# Clic droit sur un texte sélectionné\n" + " ; ".join([
        _("Copier"), _("Surligner"), _("Souligner"), _("Souligner (ondulé)"), _("Barrer"), _("Ajouter une note"),
        _("Couleurs et style..."), _("Modifier le texte"), _("Lire à voix haute"), _("Créer un lien..."),
        _("Biffer (effacer pour de vrai)")]))
    lignes.append(_("« Couleurs et style... » : couleur du surlignage, du soulignement et du barré (jaune par défaut), "
                    "style du soulignement, opacité. Clic droit sur une annotation posée : « Couleur et style de "
                    "l'annotation... »."))
    lignes.append("\n# Clic droit sur la page (sans sélection)\n" + " ; ".join([
        _("Coller"), _("Ajouter du texte ici"), _("Lire à voix haute à partir d'ici"), _("Redresser la page...")]))
    return "\n".join(lignes)


def etat(onglet):
    if onglet is None:
        return _("Aucun document ouvert.")
    s = onglet.selection
    t = [f"Document : {onglet.nom} — {len(onglet.doc)} page(s), page affichée {onglet.page_courante() + 1}",
         f"Mode : {onglet.mode or 'lecture'}"]
    if s and s.get("texte"):
        t.append(f"Texte sélectionné (page {s['page'] + 1}) : « {s['texte'][:400]} »")
    return "\n".join(t)


CONSIGNES = """Tu es l'assistant intégré à PhilPDF, éditeur PDF libre (Windows et Linux). Tu parles à l'utilisateur dans
sa langue ({langue}), simplement, comme un formateur patient. Tu connais PhilPDF grâce au MODE D'EMPLOI ci-dessous (menus
réels de la fenêtre et outils) : n'invente jamais un menu, un bouton ou une fonction qui n'y figure pas.

Deux façons d'aider, selon la demande :
1. EXPLIQUER (« comment faire… ? ») : réponds dans "reponse" et donne des "etapes" ; chaque étape peut désigner un chemin
   de menu EXACT copié du mode d'emploi ("menu": ["Fichier", "Supprimer les informations masquées..."]) ou un outil
   ("outil": "<identifiant entre crochets>"), pour que PhilPDF le montre à l'utilisateur.
2. FAIRE (« surligne… », « remplace… », « fais un résumé… et génère un document ») : propose des "actions" choisies
   UNIQUEMENT dans la liste ci-dessous. PhilPDF les montre à l'utilisateur, qui dit oui ou non avant toute modification.
   Une demande en plusieurs parties donne plusieurs actions, dans l'ordre.

Actions possibles (pages numérotées à partir de 1 ; "pages" facultatif = tout le document) :
- {{"type": "surligner" | "souligner" | "barrer", "textes": ["<texte exact tel qu'écrit dans le document>", ...],
   "paragraphe_contenant": "<mot>" (à la place de textes : tout le paragraphe qui contient ce mot),
   "couleur": "jaune|vert|bleu|rose|orange|rouge|violet ou #rrggbb", "pages": [..]}}
  (surligner/souligner/barrer posent une annotation PAR-DESSUS le texte, sans changer ses lettres)
- {{"type": "mettre_en_forme", "textes": [...] ou "paragraphe_contenant": "<mot>", "couleur_texte": "<couleur>",
   "gras": true|false, "italique": true|false, "pages": [..]}}  : change les LETTRES elles-mêmes (couleur de la
   police, gras, italique), police d'origine gardée ; ne mets que les clefs demandées
- {{"type": "remplacer", "ancien": "<texte exact>", "nouveau": "<texte>"}}  (toutes les occurrences, police gardée)
- {{"type": "lien", "textes": [...], "vers": "https://... | mailto:adresse | page:n"}}  : rend ce texte cliquable
- {{"type": "ajouter_texte", "page": n, "pres_de": "<texte exact>", "position": "dessous|dessus|droite",
   "texte": "<texte à écrire>", "taille": 10, "couleur": "<couleur>"}}
- {{"type": "signet", "titre": "<titre>", "page": n}}
- {{"type": "biffer", "textes": [...], "categories": ["courriel","telephone","iban","carte","secu","date"]}}  (effacé pour de vrai)
- {{"type": "note", "page": n, "pres_de": "<texte exact>", "texte": "<contenu de la note>"}}
- {{"type": "pivoter_pages", "pages": [..], "angle": 90 | 180 | 270}}
- {{"type": "supprimer_pages", "pages": [..]}}
- {{"type": "filigrane", "texte": "<texte>"}}
- {{"type": "numeroter_pages", "format": "Page {{n}} / {{total}}", "position": "bas_droite|bas_centre|haut_droite"}}
- {{"type": "aller_page", "page": n}}
- {{"type": "lire", "page": n}}  (lecture à voix haute à partir de cette page)
- {{"type": "releve", "titre": "<titre>", "lignes": [{{"groupe": "<immeuble, locataire, fournisseur...>",
   "categorie": "<loyer, honoraires, assurance, travaux...>", "libelle": "<court>", "montant": "<montant EXACT tel
   qu'écrit dans le document, ex. 1 234,56>", "page": n}}]}}  : relevé de montants. Ne calcule AUCUN total toi-même :
   PhilPDF vérifie chaque montant dans la page et fait les additions (par groupe et par catégorie).
- {{"type": "creer_document", "titre": "<titre>", "contenu": "<texte en Markdown : titres #, listes, tableaux |>",
   "avec_releve": true|false}}  : nouveau PDF ; avec_releve ajoute le tableau du relevé et les totaux calculés par
   PhilPDF ; ne recopie pas de totaux dans le contenu, écris seulement le texte (analyse, consignes, remarques).

Si une partie de la demande n'existe pas dans PhilPDF, ne fais pas semblant : dis-le dans "impossible", propose ce qui
s'en approche le plus, et décris la fonction manquante en une phrase dans "idee".

Réponds uniquement par un objet JSON :
{{"reponse": "<Markdown court>", "etapes": [{{"texte": "...", "menu": [...] ou "outil": "..."}}],
 "actions": [ ... ], "impossible": "", "idee": ""}}

MODE D'EMPLOI
{manuel}

ÉTAT
{etat}"""


def consignes(fenetre, onglet):
    from .langue import LANGUE
    nom = {"fr": "français", "en": "anglais", "de": "allemand", "es": "espagnol", "it": "italien"}.get(LANGUE, "français")
    return CONSIGNES.format(langue=nom, manuel=manuel(fenetre), etat=etat(onglet))


def texte_demande(question, historique, onglet):
    morceaux = []
    for q, r in historique[-6:]:
        morceaux.append(f"Utilisateur : {q}\nAssistant : {r[:1500]}")
    if onglet is not None:
        from . import ia
        morceaux.append("TEXTE DU DOCUMENT (pages numérotées)\n" + ia.texte_document(onglet.doc, max_car=MAX_TEXTE))
    morceaux.append("DEMANDE DE L'UTILISATEUR\n" + question)
    return "\n\n".join(morceaux)


# ------------------------------------------------------------------ preparer les actions (rien ne change encore)
def _pages(a, doc):
    p = a.get("pages")
    if isinstance(p, list) and p:
        out = []
        for x in p:
            try:
                n = int(x) - 1
            except (TypeError, ValueError):
                continue
            if 0 <= n < len(doc):
                out.append(n)
        return sorted(set(out))
    return list(range(len(doc)))


def couleur(c, texte=False):
    c = str(c or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}", c):
        return c
    if texte:
        return COULEURS_TEXTE.get(c, "#1f1f1f")
    return COULEURS.get(c, "#ffe600")


def variante_span(sp, gras, italique):
    """Police de la meme famille en gras / italique (comme la fenetre « Modifier le texte »)."""
    from . import polices
    fam = polices._famille_pdf((sp or {}).get("font", ""))
    for f in [fam] + polices.EQUIVALENTS.get(fam, []):
        for p in polices.liste():
            if polices._norme(p["famille"]) == f and p["gras"] == gras and p["italique"] == italique:
                return p["fichier"]
    return None


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def zones_texte(doc, a):
    """[(page, [rects])] que touche une action surligner / souligner / barrer / biffer."""
    out = []
    pages = _pages(a, doc)
    if a.get("paragraphe_contenant"):
        mot = _norm(a["paragraphe_contenant"])
        for n in pages:
            page = doc[n]
            for b in page.get_text("dict")["blocks"]:
                lignes = [l for l in b.get("lines", []) if "".join(s["text"] for s in l["spans"]).strip()]
                texte = " ".join("".join(s["text"] for s in l["spans"]) for l in lignes)
                if mot and mot in _norm(texte):
                    out.append((n, [fitz.Rect(l["bbox"]) for l in lignes]))
        return out
    for t in [str(x) for x in (a.get("textes") or []) if str(x).strip()]:
        for n in pages:
            rs = doc[n].search_for(t)
            if rs:
                out.append((n, [fitz.Rect(r) for r in rs]))
    return out


def _nombre(montant):
    t = re.sub(r"[^\d,.\-]", "", str(montant or "").replace("−", "-"))
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def _sans_espaces(t):
    return re.sub(r"[\s  €]", "", t or "")


def releve(doc, a):
    """Verifie chaque montant dans sa page et fait les additions : {"lignes": [...avec ok], "categories": [...],
    "groupes": {groupe: {categorie: total}}, "totaux": {categorie: total}, "non_verifies": n}."""
    lignes, cats, groupes, totaux = [], [], {}, {}
    textes = {}
    for l in a.get("lignes") or []:
        if not isinstance(l, dict):
            continue
        v = _nombre(l.get("montant"))
        if v is None:
            continue
        try:
            n = int(l.get("page")) - 1
        except (TypeError, ValueError):
            n = -1
        ok = False
        cible = _sans_espaces(str(l.get("montant")))
        # le montant tel qu'ecrit, espaces de milliers facultatifs, sans etre un morceau d'un autre nombre (12,50 dans 112,50)
        rx = re.compile(r"(?<![\d.,])" + r"[\s\u00a0\u202f]?".join(re.escape(c) for c in cible) + r"(?![\d])") if cible else None
        for k in ([n] if 0 <= n < len(doc) else range(len(doc))):
            if k not in textes:
                textes[k] = doc[k].get_text()
            if rx is not None and rx.search(textes[k]):
                ok, n = True, k
                break
        g = str(l.get("groupe") or "—").strip()
        c = str(l.get("categorie") or "—").strip()
        if ok:                                   # un montant absent du document (erreur de l'IA) n'entre pas dans les totaux
            if c not in cats:
                cats.append(c)
            groupes.setdefault(g, {})
            groupes[g][c] = groupes[g].get(c, Decimal(0)) + v
            totaux[c] = totaux.get(c, Decimal(0)) + v
        lignes.append({"groupe": g, "categorie": c, "libelle": str(l.get("libelle") or ""), "montant": v,
                       "page": n + 1 if n >= 0 else None, "ok": ok})
    return {"titre": str(a.get("titre") or _("Relevé")), "lignes": lignes, "categories": cats, "groupes": groupes,
            "totaux": totaux, "non_verifies": sum(1 for l in lignes if not l["ok"])}


def euros(v):
    s = f"{v:,.2f}".replace(",", " ").replace(".", ",")
    return s.replace(" ", " ") + " €"


def releve_markdown(r):
    cats = r["categories"]
    md = [f"## {r['titre']}", "", "| " + _("Groupe") + " | " + " | ".join(cats) + " |",
          "|---|" + "---:|" * len(cats)]
    for g, d in r["groupes"].items():
        md.append(f"| {g} | " + " | ".join(euros(d[c]) if c in d else "—" for c in cats) + " |")
    md.append("| **" + _("Total") + "** | " + " | ".join(f"**{euros(r['totaux'][c])}**" for c in cats) + " |")
    md.append("")
    md.append("*" + _("Totaux calculés par PhilPDF à partir de {n} montant(s), chacun retrouvé dans le document.",
                      n=len(r["lignes"]) - r["non_verifies"]) + "*")
    ecartes = [l for l in r["lignes"] if not l["ok"]]
    if ecartes:
        md.append("")
        md.append("**" + _("Montant(s) proposé(s) par l'IA mais introuvable(s) dans le document, écarté(s) des totaux :") + "**")
        for l in ecartes:
            md.append(f"- {l['groupe']} · {l['categorie']} · {l['libelle']} : {euros(l['montant'])}"
                      + (f" (page {l['page']})" if l["page"] else ""))
    return "\n".join(md)


class Action:
    """Une action prete a etre montree puis faite."""
    def __init__(self, brut, doc):
        self.brut = brut
        self.type = str(brut.get("type") or "")
        self.zones = []                          # [(page, [rects])] a encadrer dans l'apercu
        self.erreur = ""
        self.releve = None
        self.libelle = ""
        self._preparer(doc)

    def _preparer(self, doc):
        a, t = self.brut, self.type
        if t not in TYPES:
            self.erreur = _("action inconnue de PhilPDF")
            self.libelle = t or "?"
            return
        if doc is None and t != "creer_document":
            self.erreur = _("aucun document ouvert")
        if t in GENRES_TEXTE or t == "biffer":
            if doc is not None:
                self.zones = zones_texte(doc, a)
                if t == "biffer" and a.get("categories"):
                    from moteur import biffage as B
                    for x in B.trouver(doc, "", [str(c) for c in a["categories"]]):
                        self.zones.append((x["page"], [x["rect"]]))
            n = sum(len(r) for _p, r in self.zones)
            quoi = (_("le paragraphe contenant « {m} »", m=a["paragraphe_contenant"]) if a.get("paragraphe_contenant")
                    else ", ".join(f"« {x} »" for x in (a.get("textes") or [])[:4]) + ("…" if len(a.get("textes") or []) > 4 else ""))
            if t == "biffer" and a.get("categories"):
                quoi = (quoi + " + " if quoi else "") + ", ".join(str(c) for c in a["categories"])
            verbe = {"surligner": _("Surligner"), "souligner": _("Souligner"), "barrer": _("Barrer"), "biffer": _("Biffer")}[t]
            coul = f" ({a.get('couleur')})" if a.get("couleur") and t in GENRES_TEXTE else ""
            self.libelle = _("{v}{c} {q} — {n} endroit(s), {p} page(s)", v=verbe, c=coul, q=quoi, n=n,
                             p=len({p for p, _r in self.zones}))
            if not n and not self.erreur:
                self.erreur = _("rien trouvé dans le document")
        elif t == "mettre_en_forme":
            if doc is not None:
                self.zones = zones_texte(doc, a)
            n = sum(len(r) for _p, r in self.zones)
            quoi = (_("le paragraphe contenant « {m} »", m=a["paragraphe_contenant"]) if a.get("paragraphe_contenant")
                    else ", ".join(f"« {x} »" for x in (a.get("textes") or [])[:4]))
            effets = [x for x in ((_("couleur {c}", c=a["couleur_texte"]) if a.get("couleur_texte") else ""),
                                  (_("gras") if a.get("gras") is True else _("sans gras") if a.get("gras") is False else ""),
                                  (_("italique") if a.get("italique") is True else _("sans italique") if a.get("italique") is False else ""))
                      if x]
            self.libelle = _("Mettre en forme {q} ({e}) — {n} endroit(s)", q=quoi, e=", ".join(effets) or "?", n=n)
            if not n and not self.erreur:
                self.erreur = _("rien trouvé dans le document")
            elif not effets and not self.erreur:
                self.erreur = _("aucune mise en forme demandée")
        elif t == "lien":
            if doc is not None:
                self.zones = zones_texte(doc, a)
            n = sum(len(r) for _p, r in self.zones)
            self.libelle = _("Lien vers {v} sur {q} — {n} endroit(s)", v=a.get("vers") or "?",
                             q=", ".join(f"« {x} »" for x in (a.get("textes") or [])[:3]), n=n)
            if not a.get("vers") and not self.erreur:
                self.erreur = _("destination du lien manquante")
            elif not n and not self.erreur:
                self.erreur = _("rien trouvé dans le document")
        elif t == "ajouter_texte":
            self.libelle = _("Écrire « {t} » page {p}", t=str(a.get("texte") or "")[:60], p=a.get("page") or 1)
            if doc is not None:
                n = self._page(doc, a.get("page") or 1)
                if n is None:
                    self.erreur = _("page inexistante")
                else:
                    self.zones = [(n, [_cadre_ajout(doc[n], a)])]
        elif t == "signet":
            self.libelle = _("Signet « {t} » vers la page {p}", t=a.get("titre") or "?", p=a.get("page") or 1)
            if doc is not None and self._page(doc, a.get("page") or 1) is None:
                self.erreur = _("page inexistante")
        elif t == "remplacer":
            n = 0
            if doc is not None and a.get("ancien"):
                for k in range(len(doc)):
                    rs = doc[k].search_for(str(a["ancien"]))
                    if rs:
                        self.zones.append((k, rs))
                        n += len(rs)
            self.libelle = _("Remplacer « {a} » par « {b} » — {n} endroit(s)", a=a.get("ancien"), b=a.get("nouveau"), n=n)
            if not n and not self.erreur:
                self.erreur = _("rien trouvé dans le document")
        elif t == "note":
            self.libelle = _("Note page {p} : « {t} »", p=a.get("page"), t=str(a.get("texte") or "")[:80])
            if doc is not None:
                n = self._page(doc, a.get("page"))
                rs = doc[n].search_for(str(a["pres_de"])) if a.get("pres_de") and n is not None else []
                if n is not None:
                    self.zones = [(n, rs[:1] or [fitz.Rect(40, 40, 60, 60)])]
        elif t in ("pivoter_pages", "supprimer_pages"):
            ps = _pages(a, doc) if doc is not None else []
            self.libelle = (_("Tourner de {a}° les pages {l}", a=a.get("angle", 90), l=_liste(ps)) if t == "pivoter_pages"
                            else _("Supprimer les pages {l}", l=_liste(ps)))
            if doc is not None and t == "supprimer_pages" and len(ps) >= len(doc):
                self.erreur = _("un document ne peut pas perdre toutes ses pages")
        elif t == "filigrane":
            self.libelle = _("Filigrane « {t} » sur toutes les pages", t=a.get("texte"))
        elif t == "numeroter_pages":
            self.libelle = _("Numéroter les pages : « {f} »", f=a.get("format") or "Page {n} / {total}")
        elif t == "aller_page":
            self.libelle = _("Aller à la page {p}", p=a.get("page"))
        elif t == "lire":
            self.libelle = _("Lire à voix haute à partir de la page {p}", p=a.get("page") or 1)
        elif t == "releve":
            if doc is not None:
                self.releve = releve(doc, a)
                for l in self.releve["lignes"]:
                    if l["page"]:
                        rs = doc[l["page"] - 1].search_for(_brut_montant(a, l))
                        if rs:
                            self.zones.append((l["page"] - 1, rs[:1]))
                nv = self.releve["non_verifies"]
                self.libelle = _("Relevé « {t} » : {n} montant(s), additionnés par PhilPDF", t=self.releve["titre"],
                                 n=len(self.releve["lignes"])) + (
                    " — " + _("{k} introuvable(s) dans le document, écarté(s) des totaux", k=nv) if nv
                    else " — " + _("tous retrouvés dans le document"))
        elif t == "creer_document":
            self.libelle = _("Créer le document « {t} »", t=a.get("titre") or _("Document"))

    @staticmethod
    def _page(doc, p):
        try:
            n = int(p) - 1
        except (TypeError, ValueError):
            return None
        return n if 0 <= n < len(doc) else None

    @property
    def faisable(self):
        return not self.erreur


def _brut_montant(a, l):
    for x in a.get("lignes") or []:
        if isinstance(x, dict) and _nombre(x.get("montant")) == l["montant"]:
            return str(x.get("montant"))
    return str(l["montant"])


def _liste(ps):
    return ", ".join(str(p + 1) for p in ps[:12]) + ("…" if len(ps) > 12 else "")


def preparer(plan, doc):
    return [Action(a, doc) for a in (plan.get("actions") or []) if isinstance(a, dict)]


# ------------------------------------------------------------------ faire (apres « Oui »)
def faire(actions, onglet, fenetre):
    """Execute les actions acceptees, en une seule etape d'annulation. Renvoie [(action, message)] ; un document cree
    est ouvert dans un nouvel onglet."""
    out = []
    doc = onglet.doc if onglet is not None else None
    a_modifier = [a for a in actions if a.faisable and a.type not in ("aller_page", "lire", "releve", "creer_document")]
    reconstruire = False
    if a_modifier and onglet is not None:
        onglet.memoriser(_("Assistant"))
    dernier_releve = None
    for a in actions:
        if not a.faisable:
            out.append((a, _("non fait : {e}", e=a.erreur)))
            continue
        b, t = a.brut, a.type
        try:
            if t in GENRES_TEXTE:
                coul = _rgb(couleur(b.get("couleur")) if b.get("couleur") else onglet.couleurs_annot()[t])
                n = 0
                for p, rs in a.zones:
                    page = doc[p]
                    an = (page.add_highlight_annot(rs) if t == "surligner" else
                          page.add_underline_annot(rs) if t == "souligner" else page.add_strikeout_annot(rs))
                    an.set_colors(stroke=coul)
                    if t == "surligner":
                        an.set_opacity(float(onglet.params.get("opacite_surlignage", 1.0)))
                    an.set_info(title=onglet.params.get("auteur") or onglet.params.get("machine") or "PhilPDF")
                    an.update()
                    n += len(rs)
                out.append((a, _("{n} endroit(s)", n=n)))
            elif t == "biffer":
                for p, rs in a.zones:
                    for r in rs:
                        doc[p].add_redact_annot(r + (-0.5, -0.5, 0.5, 0.5), fill=(0, 0, 0))
                for p in {p for p, _r in a.zones}:
                    doc[p].apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS,
                                            graphics=getattr(fitz, "PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED", 2))
                out.append((a, _("{n} zone(s) biffée(s)", n=sum(len(r) for _p, r in a.zones))))
            elif t == "mettre_en_forme":
                n = mettre_en_forme(doc, a.zones, b)
                out.append((a, _("{n} paragraphe(s) réécrit(s)", n=n)))
            elif t == "lien":
                v = str(b.get("vers") or "").strip()
                m = re.fullmatch(r"page\s*:?\s*(\d+)", v, re.I)
                lien = ({"kind": fitz.LINK_GOTO, "page": int(m.group(1)) - 1, "to": fitz.Point(0, 0)} if m else
                        {"kind": fitz.LINK_URI, "uri": v if re.match(r"(https?|mailto):", v) else
                         ("mailto:" + v if "@" in v else "https://" + v)})
                for p, rs in a.zones:
                    for r in rs:
                        doc[p].insert_link(dict(lien, **{"from": fitz.Rect(r)}))
                out.append((a, _("{n} endroit(s)", n=sum(len(r) for _p, r in a.zones))))
            elif t == "ajouter_texte":
                p, rs = a.zones[0]
                r = rs[0]
                taille = float(b.get("taille") or 10)
                doc[p].insert_text(fitz.Point(r.x0, r.y0 + taille), str(b.get("texte") or ""), fontname="helv",
                                   fontsize=taille, color=_rgb(couleur(b.get("couleur"), texte=True) if b.get("couleur") else "#1f1f1f"))
                out.append((a, _("fait")))
            elif t == "signet":
                toc = doc.get_toc(simple=True)
                toc.append([1, str(b.get("titre") or "?"), int(b.get("page") or 1)])
                doc.set_toc(toc)
                out.append((a, _("fait")))
            elif t == "remplacer":
                from moteur.modifier import Editeur
                ed = Editeur(doc)
                n = ed.remplacer_tout(str(b["ancien"]), str(b.get("nouveau") or ""))
                out.append((a, _("{n} remplacement(s)", n=n)))
            elif t == "note":
                p, rs = a.zones[0]
                r = rs[0]
                an = doc[p].add_text_annot(fitz.Point(r.x1 + 2, r.y0), str(b.get("texte") or ""), icon="Comment")
                an.set_info(title=onglet.params.get("auteur") or "PhilPDF")
                an.update()
                out.append((a, _("note posée")))
            elif t == "pivoter_pages":
                for p in _pages(b, doc):
                    doc[p].set_rotation((doc[p].rotation + int(b.get("angle") or 90)) % 360)
                reconstruire = True
                out.append((a, _("fait")))
            elif t == "supprimer_pages":
                doc.delete_pages(_pages(b, doc))
                reconstruire = True
                out.append((a, _("fait")))
            elif t == "filigrane":
                from moteur import objets
                objets.appliquer_filigrane(doc, list(range(len(doc))), texte=str(b.get("texte") or ""))
                out.append((a, _("fait")))
            elif t == "numeroter_pages":
                from moteur import entete
                f = str(b.get("format") or "Page {n} / {total}")
                pos = str(b.get("position") or "bas_droite")
                for k, page in enumerate(doc):
                    entete.poser(page, f.replace("{n}", str(k + 1)).replace("{total}", str(len(doc))), position=pos)
                out.append((a, _("fait")))
            elif t == "aller_page":
                n = Action._page(doc, b.get("page"))
                if n is not None:
                    onglet.aller_a(n)
                out.append((a, _("fait")))
            elif t == "lire":
                n = Action._page(doc, b.get("page")) or 0
                onglet.lire_a_voix_haute(n)
                out.append((a, _("lecture lancée")))
            elif t == "releve":
                dernier_releve = a.releve
                out.append((a, _("totaux calculés")))
            elif t == "creer_document":
                md = str(b.get("contenu") or "")
                if b.get("avec_releve") and (dernier_releve or _releve_du_plan(actions)):
                    md += "\n\n" + releve_markdown(dernier_releve or _releve_du_plan(actions))
                titre = str(b.get("titre") or _("Document"))
                nouveau = pdf_depuis_markdown(titre, md)
                if fenetre is not None:
                    from .document import OngletDocument
                    fenetre.ajouter_onglet(OngletDocument(fenetre.params, biblio=fenetre.biblio, doc=nouveau,
                                                          nom=re.sub(r'[\\/:*?"<>|]+', " ", titre).strip()[:80] + ".pdf"))
                out.append((a, _("document créé ({n} page(s)), ouvert dans un nouvel onglet", n=len(nouveau))))
        except Exception as e:                                   # noqa: BLE001
            out.append((a, _("échec : {e}", e=e)))
    if a_modifier and onglet is not None:
        onglet.apres_modif([_("Assistant : {l}", l="; ".join(f"{a.libelle} ({m})" for a, m in out if a in a_modifier))],
                           reconstruire=reconstruire)
    return out


def _cadre_ajout(page, a):
    """Ou ecrire le texte ajoute : sous / au-dessus / a droite du texte de repere, sinon en haut a gauche."""
    taille = float(a.get("taille") or 10)
    rs = page.search_for(str(a["pres_de"])) if a.get("pres_de") else []
    if not rs:
        return fitz.Rect(50, 50, 300, 50 + taille * 1.4)
    r = rs[0]
    pos = str(a.get("position") or "dessous")
    if pos == "dessus":
        return fitz.Rect(r.x0, r.y0 - taille * 1.5, r.x0 + 250, r.y0 - 2)
    if pos == "droite":
        return fitz.Rect(r.x1 + 6, r.y0, r.x1 + 256, r.y1)
    return fitz.Rect(r.x0, r.y1 + 2, r.x0 + 250, r.y1 + taille * 1.5)


def mettre_en_forme(doc, zones, b):
    """Couleur des lettres, gras, italique : chaque paragraphe touche est reecrit (police d'origine gardee), seules
    les lettres visees changent. Renvoie le nombre de paragraphes reecrits."""
    from moteur.modifier import Editeur
    ed = Editeur(doc)
    coul = _rgb(couleur(b["couleur_texte"], texte=True)) if b.get("couleur_texte") else None
    faits = 0
    for p in sorted({p for p, _r in zones}):
        cibles = [fitz.Rect(r) for q, rs in zones if q == p for r in rs]
        vus = []
        for r in cibles:
            c = fitz.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            if any(v.contains(c) for v in vus):
                continue
            para = ed.paragraphe_a(p, c)
            if not para:
                continue
            para = dict(para, num=p)
            vus.append(fitz.Rect(para["rect"]) + (-2, -2, 2, 2))
            texte, infos = ed.caracteres_paragraphe(para)
            teintes = ed.couleurs_paragraphe(para) or [None] * len(texte)
            dans = [r2 for r2 in cibles if fitz.Rect(para["rect"]).intersects(r2)]
            formats = []
            for k, (g, i_, boite) in enumerate(infos):
                touche = boite is not None and any(fitz.Rect(boite).intersects(z) and
                                                   (fitz.Rect(boite) & z).get_area() > 0.3 * fitz.Rect(boite).get_area()
                                                   for z in dans)
                if not touche:
                    formats.append(None)
                    continue
                f = {"gras": g if b.get("gras") is None else bool(b["gras"]),
                     "italique": i_ if b.get("italique") is None else bool(b["italique"]),
                     "souligne": False, "barre": False}
                c2 = coul or (teintes[k] if k < len(teintes) else None)
                if c2:
                    f["couleur"] = tuple(c2)
                formats.append(f)
            if any(formats):
                ed.modifier_paragraphe(p, para, texte, formats=formats, variante=variante_span)
                faits += 1
    return faits


def _releve_du_plan(actions):
    for a in actions:
        if a.type == "releve" and a.releve:
            return a.releve
    return None


# ------------------------------------------------------------------ creer un document (Markdown -> PDF)
def _inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", t)
    return t


def markdown_html(md):
    """Markdown simple (titres, listes, tableaux, gras, italique, paragraphes) en HTML pour la mise en page PDF."""
    out, para, liste, table = [], [], None, []

    def fin_para():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()

    def fin_liste():
        nonlocal liste
        if liste:
            balise = "ol" if liste[0] == "ol" else "ul"
            out.append(f"<{balise}>" + "".join(f"<li>{_inline(x)}</li>" for x in liste[1]) + f"</{balise}>")
        liste = None

    def fin_table():
        if table:
            lignes = [l for l in table if not re.fullmatch(r"\|?[\s:|-]+\|?", l)]
            html = ["<table>"]
            for k, l in enumerate(lignes):
                cases = [c.strip() for c in l.strip().strip("|").split("|")]
                bal = "th" if k == 0 else "td"
                html.append("<tr>" + "".join(
                    f'<{bal}{" class=n" if re.fullmatch(r"[*\s]*-?[\d\s .,]+\s*€?[*\s]*", c) and c.strip("* ") else ""}>'
                    f"{_inline(c)}</{bal}>" for c in cases) + "</tr>")
            html.append("</table>")
            out.append("".join(html))
            table.clear()
    for brut in (md or "").replace("\r", "").split("\n"):
        l = brut.rstrip()
        if l.strip().startswith("|"):
            fin_para(), fin_liste()
            table.append(l.strip())
            continue
        fin_table()
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        if m:
            fin_para(), fin_liste()
            k = len(m.group(1))
            out.append(f"<h{k}>{_inline(m.group(2))}</h{k}>")
            continue
        m = re.match(r"^\s*([-*•]|\d+[.)])\s+(.*)", l)
        if m:
            fin_para()
            genre = "ol" if m.group(1)[0].isdigit() else "ul"
            nonlocal_liste = liste
            if nonlocal_liste is None or nonlocal_liste[0] != genre:
                fin_liste()
                liste = (genre, [])
            liste[1].append(m.group(2))
            continue
        if re.fullmatch(r"\s*-{3,}\s*", l):
            fin_para(), fin_liste()
            out.append("<hr/>")
            continue
        if not l.strip():
            fin_para(), fin_liste()
            continue
        fin_liste()
        para.append(l.strip())
    fin_para(), fin_liste(), fin_table()
    return "\n".join(out)


CSS = """body {font-family: sans-serif; font-size: 10pt; color: #1f1f1f}
h1 {font-size: 18pt; color: #c9252d; margin: 0 0 8pt 0}
h2 {font-size: 13pt; color: #333; margin: 12pt 0 4pt 0}
h3 {font-size: 11pt; margin: 10pt 0 3pt 0}
p {text-align: justify; margin: 0 0 6pt 0}
li {text-align: justify}
table {border-collapse: collapse; width: 100%; margin: 4pt 0 8pt 0}
th {background-color: #eeeeee; border: 0.5pt solid #999; padding: 3pt; font-size: 9pt; text-align: left}
td {border: 0.5pt solid #bbb; padding: 3pt; font-size: 9pt}
td.n, th.n {text-align: right}
.pied {font-size: 8pt; color: #777}"""


def pdf_depuis_markdown(titre, md):
    """Nouveau document PDF A4 (paragraphes justifies) a partir du titre et du Markdown."""
    import datetime
    html = (f"<h1>{_inline(titre)}</h1>" + markdown_html(md) +
            f'<p class="pied">{_inline(_("Document créé par l’assistant PhilPDF le {d}", d=datetime.date.today().strftime("%d/%m/%Y")))}</p>')
    story = fitz.Story(html=html, user_css=CSS)
    tampon = io.BytesIO()
    w = fitz.DocumentWriter(tampon)
    a4 = fitz.paper_rect("a4")
    cadre = a4 + (50, 50, -50, -55)
    plus = 1
    while plus:
        dev = w.begin_page(a4)
        plus, _f = story.place(cadre)
        story.draw(dev)
        w.end_page()
    w.close()
    return fitz.open("pdf", tampon.getvalue())


# ------------------------------------------------------------------ appel
def demander(params, fenetre, onglet, question, historique):
    from . import ia
    return ia.demander(params, consignes(fenetre, onglet), texte_demande(question, historique, onglet),
                       json_attendu=True, max_jetons=16000)
