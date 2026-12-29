"""Nouveau PDF clair et en couleur a partir de Markdown : assistant (« creer_document ») et Résumé IA.

- Themes : « fiche » (bandeau de titre, titres numerotes en pastille, tableaux zebres, encadres colores), « sobre »,
  « imprimable » (noir et blanc) ; couleur d'accent au choix.
- Markdown : titres, listes, tableaux, gras, italique, encadres « > [!astuce] » / « > [!attention] » / « > [!retenir] »,
  images reprises du document source : « ![legende](page:17#2) » (figure 2 de la page 17, reperee par PhilPDF) ou
  « ![legende](page:5@10,20,60,50) » (zone en % de la page) ; plusieurs images sur une ligne = cote a cote.
- « Une page » : texte reduit puis deux colonnes jusqu'a ce que tout tienne.
- Mise en page bloc par bloc (une Story MuPDF par cadre) : les fonds d'une page ne reapparaissent plus en fantome
  sur les suivantes, un tableau ou une liste trop longs sont coupes proprement (en-tete repete).
"""
import datetime
import io
import re

import pymupdf as fitz

from .langue import _

ACCENTS = {"bleu": "#1565c0", "vert": "#2e7d32", "rouge": "#c62828", "orange": "#e65100", "violet": "#6a1b9a",
           "rose": "#ad1457", "turquoise": "#00838f", "gris": "#455a64", "noir": "#212121", "marron": "#6d4c41",
           "jaune": "#f9a825"}
THEMES = ("fiche", "sobre", "imprimable")
SURLIGNAGES = {"jaune": "#fff176", "vert": "#b9f6ca", "bleu": "#b3e5fc", "rose": "#f8bbd0", "orange": "#ffcc80"}
ENCADRES = {"astuce": ("#2e7d32", "#e8f5e9"), "attention": ("#e65100", "#fff3e0"), "retenir": (None, None),
            "info": ("#455a64", "#eceff1"), "note": ("#616161", "#f5f5f5")}
A4 = fitz.paper_rect("a4")
MARGE = 42


def libelle_encadre(genre):
    return {"astuce": _("Astuce"), "attention": _("Attention"), "retenir": _("A retenir"), "info": _("Info"),
            "note": ""}.get(genre, "")


def nom_theme(t):
    return {"fiche": _("Fiche pratique"), "sobre": _("Sobre"), "imprimable": _("Imprimable noir et blanc")}.get(t, t)


def accent(c, theme="fiche"):
    if theme == "imprimable":
        return "#222222"
    c = str(c or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}", c):
        return c
    return ACCENTS.get(c, "#1565c0" if theme == "fiche" else "#2b4c7e")


def _fonce(h, part_noir):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    m = lambda x: round(x * (1 - part_noir))          # noqa: E731
    return f"#{m(r):02x}{m(g):02x}{m(b):02x}"


def _melange(h, part_blanc):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    m = lambda x: round(x + (255 - x) * part_blanc)          # noqa: E731
    return f"#{m(r):02x}{m(g):02x}{m(b):02x}"


# ------------------------------------------------------------------ figures du document source
def _aplat(img, r, z):
    """Vrai si la zone est surtout un aplat d'une seule couleur vive (bandeau, pastille), pas une photo : la plupart
    des pixels non blancs ont la meme teinte, bien saturee (les ombres, verres et etuis gris d'une photo non)."""
    import numpy as np
    import cv2
    x0, y0, x1, y1 = int(r.x0 * z), int(r.y0 * z), int(r.x1 * z), int(r.y1 * z)
    zone = np.ascontiguousarray(img[y0:y1, x0:x1])
    if zone.size == 0:
        return False
    hsv = cv2.cvtColor(zone, cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(np.int16)
    encre = hsv[(hsv[:, 2] < 235) | (hsv[:, 1] > 40)]
    if len(encre) < 50 or len(encre) < 0.55 * len(hsv):
        return False                                   # un bandeau remplit son cadre ; une monture rouge, non
    vifs = encre[encre[:, 1] > 80]
    if len(vifs) < 0.6 * len(encre):
        return False
    teinte = np.bincount(vifs[:, 0] // 6, minlength=31)
    k = int(teinte.argmax())
    if teinte[max(0, k - 1):k + 2].sum() < 0.6 * len(encre):
        return False
    # un bandeau porte un texte clair au milieu (« Optique » en blanc) ; un objet d'une seule couleur, non
    h, w = zone.shape[:2]
    milieu = cv2.cvtColor(np.ascontiguousarray(zone[h // 5:h - h // 5, w // 6:w - w // 6]), cv2.COLOR_RGB2HSV).reshape(-1, 3)
    return len(milieu) > 0 and ((milieu[:, 2] > 225) & (milieu[:, 1] < 40)).mean() >= 0.015


def photos_dans_scan(page, dpi=72):
    """Photos contenues dans une page numerisee (catalogue, prospectus : lunettes, produits...), une par une.
    Une photo = une masse sombre ou coloree (monture, etui, objet), agrandie aux traits fins qui la touchent ; le
    texte (fin, en petites lettres) et les filets de tableau n'en sont pas. Il faut que la page ait ete reconnue
    (OCR) : les mots lus servent a ecarter les grands titres et les bandeaux (« Optique »)."""
    import re as _re
    import numpy as np
    import cv2
    # mots « de titre » (majuscules, chiffres : « 02. », « LUNETTES ») ; les lectures parasites de l'OCR dans une
    # photo (« illld », « Legi=LA1h ») n'en sont pas
    tous = [fitz.Rect(w[:4]) for w in page.get_text("words")
            if _re.fullmatch(r"[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9.'/\-]+", w[4]) and len(_re.sub(r"[^\w]", "", w[4])) >= 2]
    mots = [m for m in tous if m.height < 40]
    if len(mots) < 10:
        return []                                      # page non reconnue : on ne devine pas
    z = dpi / 72
    pix = page.get_pixmap(dpi=dpi)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3]
    flou = cv2.GaussianBlur(img, (0, 0), 3 * z)
    fort = ((cv2.cvtColor(flou, cv2.COLOR_RGB2GRAY) < 150) |
            (cv2.cvtColor(flou, cv2.COLOR_RGB2HSV)[:, :, 1] > 80)).astype(np.uint8)
    g0 = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    s0 = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)[:, :, 1]
    leger = ((g0 < np.percentile(g0, 90) - 18) | (s0 > 35)).astype(np.uint8) * 255
    filets = cv2.bitwise_or(
        cv2.morphologyEx(leger, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(30 * z), 1))),
        cv2.morphologyEx(leger, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(30 * z)))))
    leger = cv2.morphologyEx(cv2.subtract(leger, filets), cv2.MORPH_CLOSE, np.ones((int(8 * z), int(8 * z)), np.uint8))
    nf, _lf, sf, _ = cv2.connectedComponentsWithStats(fort)
    _nl, ll, sl, _ = cv2.connectedComponentsWithStats(leger)
    out = []
    for i in range(1, nf):
        x, y, w, h, a = sf[i]
        if a < 400 * z * z or (w > 0.9 * pix.w and h > 0.9 * pix.h):
            continue
        r = fitz.Rect(x / z, y / z, (x + w) / z, (y + h) / z)
        for k in set(np.unique(ll[y:y + h, x:x + w]).tolist()) - {0}:      # branches, verres clairs...
            X, Y, W, H, _A = sl[k]
            if W < 0.6 * pix.w:
                r |= fitz.Rect(X / z, Y / z, (X + W) / z, (Y + H) / z)
        if sum((m & r).get_area() for m in tous if m.intersects(r)) > 0.35 * r.get_area():
            continue                                   # grand titre (« 02. LUNETTES LOUPES »), quelle que soit sa taille
        if r.height < 60 and any(r.contains(m) for m in mots):
            continue                                   # bandeau avec un mot dedans
        if r.height < 80 and _aplat(img, r, z):
            continue                                   # bandeau d'une seule couleur (« Optique » non lu par l'OCR)
        out.append(r)
    change = True
    while change:                                      # monture et etui proches : une seule photo
        change = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                if (out[i] + (-8, -8, 8, 8)).intersects(out[j]):
                    out[i] |= out[j]
                    del out[j]
                    change = True
                    break
            if change:
                break
    return [(r + (-8, -8, 8, 8)) & page.rect for r in out if r.width >= 40 and r.height >= 30 and r.get_area() >= 2500]


def figures_page(page):
    """Illustrations d'une page (images et dessins regroupes), triees de haut en bas : [{rect, genre, pres}]."""
    doc = page.parent
    cache = getattr(doc, "_philpdf_figures", None)
    if cache is None:
        cache = {}
        try:
            doc._philpdf_figures = cache
        except Exception:                                         # noqa: BLE001
            pass
    if page.number in cache:
        return cache[page.number]
    aire = page.rect.get_area()
    morceaux = []
    try:
        for x in page.get_image_info():
            r = fitz.Rect(x["bbox"]) & page.rect
            if not r.is_empty and r.width >= 6 and r.height >= 6:
                morceaux.append([r, {"image"}])
    except Exception:                                             # noqa: BLE001
        pass
    try:
        for r in page.cluster_drawings(x_tolerance=4, y_tolerance=4):
            r = fitz.Rect(r) & page.rect
            if not r.is_empty and r.width >= 6 and r.height >= 6:
                morceaux.append([r, {"dessin"}])
    except Exception:                                             # noqa: BLE001
        pass
    # page numerisee : une grande image (scan) qui porte le texte reconnu par l'OCR. Elle ne couvre pas toujours
    # toute la page (catalogue scanne sur une demi-page) : on la reconnait aussi a ce qu'elle contient le texte.
    mots_ocr = page.get_text("words")
    def _porte_le_texte(r):
        dedans = sum(1 for w in mots_ocr if r.contains(fitz.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)))
        return len(mots_ocr) >= 20 and dedans >= 0.8 * len(mots_ocr)
    grandes = [m for m in morceaux if "image" in m[1] and
               (m[0].get_area() >= 0.8 * aire or (m[0].get_area() >= 0.3 * aire and _porte_le_texte(m[0])))]
    scan = bool(grandes)
    morceaux = [m for m in morceaux if m[0].get_area() < 0.8 * aire and m not in grandes]
    if scan and not any("image" in m[1] for m in morceaux):
        # page numerisee (une seule grande image) : les photos sont cherchees DANS l'image, une par une, pour qu'une
        # fiche reprenne chaque photo seule et non la page entiere
        try:
            morceaux += [[r, {"image", "scan"}] for r in photos_dans_scan(page)]
        except Exception:                                         # noqa: BLE001 - au pire, comme avant
            pass
    change = True
    while change:
        change = False
        for i in range(len(morceaux)):
            for j in range(i + 1, len(morceaux)):
                if (morceaux[i][0] + (-5, -5, 5, 5)).intersects(morceaux[j][0]):
                    morceaux[i][0] |= morceaux[j][0]
                    morceaux[i][1] |= morceaux[j][1]
                    del morceaux[j]
                    change = True
                    break
            if change:
                break
    blocs = []
    try:
        blocs = [(fitz.Rect(b[:4]), " ".join(b[4].split())) for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
    except Exception:                                             # noqa: BLE001
        pass
    out = []
    for r, genres in morceaux:
        if r.width < 40 or r.height < 30 or r.get_area() < 2500:
            continue
        if "image" not in genres and r.height < 60 and r.width / r.height > 5:
            continue                                   # bandeau ou filet decoratif
        mots = len(page.get_text("words", clip=r))
        genre = "image" if "image" in genres else ("tableau" if mots > 30 else "dessin")
        pres = ""
        meilleur = None
        for rb, t in blocs:
            if r.contains(rb) or len(t) < 4:
                continue
            dy = max(rb.y0 - r.y1, r.y0 - rb.y1, 0)
            dx = max(rb.x0 - r.x1, r.x0 - rb.x1, 0)
            d = dy + dx * 1.5
            if meilleur is None or d < meilleur:
                meilleur, pres = d, t
        if "scan" in genres:
            # photo d'un catalogue numerise : son nom est en general juste au-dessus (« GIO », « CHRIS »)
            dessus = [w for w in page.get_text("words")
                      if r.y0 - 40 <= w[3] <= r.y0 + max(6, 0.25 * r.height) and w[2] > r.x0 and w[0] < r.x1 and len(w[4]) > 1]
            if dessus:
                bas = max(w[3] for w in dessus)            # la ligne juste au-dessus (pas l'en-tete du tableau)
                dessus = [w for w in dessus if w[3] >= bas - 4]
                pres = " ".join(w[4] for w in sorted(dessus, key=lambda w: (round(w[1]), w[0])))
        out.append({"rect": r, "genre": genre, "pres": pres[:80]})
    out.sort(key=lambda f: (round(f["rect"].y0 / 20), f["rect"].x0))
    cache[page.number] = out
    return out


def catalogue(doc, max_pages=60, max_figures=90):
    """Liste des figures pour l'IA : « page 17 #2 : dessin 346×110 pt, près de « ... » »."""
    lignes = []
    for n in range(min(len(doc), max_pages)):
        for k, f in enumerate(figures_page(doc[n]), 1):
            r = f["rect"]
            lignes.append(f"page {n + 1} #{k} : {f['genre']} {round(r.width)}×{round(r.height)} pt"
                          + (f", près de « {f['pres']} »" if f["pres"] else ""))
            if len(lignes) >= max_figures:
                return "\n".join(lignes)
    return "\n".join(lignes)


RE_IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*page\s*:\s*(\d+)\s*(?:#\s*(\d+)|@\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+))?\s*\)")


def resoudre(doc, m):
    """Correspondance RE_IMAGE -> (page, rect) dans le document source, ou None."""
    if doc is None:
        return None
    n = int(m.group(2)) - 1
    if not 0 <= n < len(doc):
        return None
    page = doc[n]
    if m.group(4):
        x0, y0, x1, y1 = (float(m.group(k)) / 100 for k in (4, 5, 6, 7))
        R = page.rect
        r = fitz.Rect(R.x0 + x0 * R.width, R.y0 + y0 * R.height, R.x0 + x1 * R.width, R.y0 + y1 * R.height) & R
        return (n, r) if r.width > 10 and r.height > 10 else None
    figs = figures_page(page)
    k = int(m.group(3) or 1) - 1
    if 0 <= k < len(figs):
        return n, figs[k]["rect"]
    return None


def images_du_markdown(doc, md):
    """[(page, rect)] des images citees et le nombre de references introuvables (apercu de l'assistant)."""
    trouvees, manquantes = [], 0
    for m in RE_IMAGE.finditer(md or ""):
        r = resoudre(doc, m)
        if r:
            trouvees.append(r)
        else:
            manquantes += 1
    return trouvees, manquantes


# ------------------------------------------------------------------ Markdown -> blocs
def _inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"__(.+?)__", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<i>\1</i>", t)
    # surlignage « ==texte== » (jaune) ou « ==vert:texte== »
    t = re.sub(r"==(?:(jaune|vert|bleu|rose|orange)\s*:\s*)?(.+?)==",
               lambda m: f'<span class="sur-{m.group(1) or "jaune"}">{m.group(2)}</span>', t)
    return t


def analyser(md):
    """Markdown -> liste de blocs {"genre": titre|para|liste|table|encadre|images|hr, ...}."""
    blocs, para, liste, table, enc = [], [], None, [], None

    def fin_para():
        if para:
            blocs.append({"genre": "para", "texte": " ".join(para)})
            para.clear()

    def fin_liste():
        nonlocal liste
        if liste and liste["items"]:
            blocs.append(liste)
        liste = None

    def fin_table():
        if table:
            lignes = [l for l in table if not re.fullmatch(r"\|?[\s:|-]+\|?", l)]
            cases = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lignes]
            if cases:
                nb = max(len(c) for c in cases)
                cases = [c + [""] * (nb - len(c)) for c in cases]
                # colonnes vides partout (hors en-tete) : retirees
                garder = [j for j in range(nb) if len(cases) == 1 or any(c[j] for c in cases[1:])]
                cases = [[c[j] for j in garder] for c in cases]
                blocs.append({"genre": "table", "entete": cases[0], "lignes": cases[1:]})
            table.clear()

    def fin_enc():
        nonlocal enc
        if enc:
            blocs.append(enc)
        enc = None

    def fin_tout():
        fin_para(), fin_liste(), fin_table(), fin_enc()

    for brut in (md or "").replace("\r", "").split("\n"):
        l = brut.rstrip()
        s = l.strip()
        if s.startswith(">"):
            fin_para(), fin_liste(), fin_table()
            contenu = s[1:].strip()
            m = re.match(r"^\[!\s*(\w+)\s*\]\s*(.*)", contenu)
            if m:
                fin_enc()
                g = m.group(1).lower()
                g = {"tip": "astuce", "conseil": "astuce", "warning": "attention", "important": "attention",
                     "caution": "attention", "danger": "attention", "cle": "retenir", "clef": "retenir",
                     "clé": "retenir", "a_retenir": "retenir", "note": "info"}.get(g, g)
                enc = {"genre": "encadre", "type": g if g in ENCADRES else "info", "titre": m.group(2).strip(),
                       "lignes": []}
                continue
            if enc is None:
                enc = {"genre": "encadre", "type": "note", "titre": "", "lignes": []}
            if contenu:
                enc["lignes"].append(contenu)
            continue
        fin_enc()
        if s.startswith("|"):
            fin_para(), fin_liste()
            table.append(s)
            continue
        fin_table()
        imgs = list(RE_IMAGE.finditer(s))
        if imgs and not RE_IMAGE.sub("", s).strip():
            fin_para(), fin_liste()
            blocs.append({"genre": "images", "refs": imgs})
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", s)
        if m:
            fin_para(), fin_liste()
            blocs.append({"genre": "titre", "niveau": len(m.group(1)), "texte": m.group(2).strip().strip("#").strip()})
            continue
        m = re.match(r"^([-*•]|\d+[.)])\s+(.*)", s)
        if m:
            fin_para()
            g = "ol" if m.group(1)[0].isdigit() else "ul"
            if liste is None or liste["balise"] != g:
                fin_liste()
                liste = {"genre": "liste", "balise": g, "items": []}
            liste["items"].append(m.group(2))
            continue
        if re.fullmatch(r"-{3,}|\*{3,}", s):
            fin_para(), fin_liste()
            blocs.append({"genre": "hr"})
            continue
        if not s:
            fin_para(), fin_liste()
            continue
        fin_liste()
        para.append(s)
    fin_tout()
    return blocs


# ------------------------------------------------------------------ mise en page
class _Rendu:
    def __init__(self, theme, acc, fs, largeur, hauteur, images):
        self.theme, self.a, self.fs, self.W, self.H, self.images = theme, acc, fs, largeur, hauteur, images

    def css(self):
        a, fs, t = self.a, self.fs, self.theme
        teinte = _melange(a, 0.9)
        f = lambda x: f"{fs * x:.2f}pt"                  # noqa: E731
        base = (f"body {{font-family: sans-serif; font-size: {f(1)}; color: #1f1f1f}}\n"
                f"p {{text-align: justify; margin: 0 0 {f(.5)} 0}}\n"
                f"li {{text-align: justify; margin: 0 0 {f(.15)} 0}}\n"
                f"ul, ol {{margin: 0 0 {f(.5)} 0}}\n"
                f"h3 {{font-size: {f(1.1)}; margin: {f(.7)} 0 {f(.25)} 0; color: {'#222' if t == 'imprimable' else a}}}\n"
                f"h4 {{font-size: {f(1)}; margin: {f(.5)} 0 {f(.2)} 0}}\n"
                f"table {{border-collapse: collapse; margin: {f(.2)} 0 {f(.7)} 0}}\n"
                f"td, th {{padding: {f(.28)} {f(.5)}; font-size: {f(.92)}; text-align: left}}\n"
                f"td.n, th.n {{text-align: right}}\n"
                f"table.figs td {{border: none; background-color: transparent; text-align: center; padding: 0 {f(.4)}}}\n"
                f".fig {{text-align: center; margin: {f(.3)} 0 {f(.5)} 0}}\n"
                f".leg {{font-size: {f(.82)}; color: #555; font-style: italic}}\n"
                f"hr {{border: none; border-top: 0.6pt solid #bbb; margin: {f(.4)} 0}}\n"
                f".enc {{padding: {f(.45)} {f(.7)}; margin: {f(.3)} 0 {f(.7)} 0}}\n"
                f".enc p, .enc ul {{margin: 0}}\n"
                + "".join(f".sur-{n} {{background-color: {'#e0e0e0' if t == 'imprimable' else c}}}\n"
                          for n, c in SURLIGNAGES.items()))
        fonce = _fonce(a, 0.28)
        if t == "fiche":
            # vivant : bandeau plein, sections sur un fond teinte avec un trait, puces et gras dans la couleur
            return base + (
                f".bandeau {{background-color: {a}; color: #ffffff; font-size: {f(1.8)}; font-weight: bold; "
                f"padding: {f(.7)} {f(.9)}; margin: 0; border-bottom: {f(.35)} solid {_melange(a, 0.55)}}}\n"
                f"h1 {{font-size: {f(1.45)}; color: {fonce}; margin: {f(.8)} 0 {f(.3)} 0}}\n"
                f"h2 {{font-size: {f(1.28)}; color: {fonce}; margin: {f(1)} 0 {f(.4)} 0; padding: {f(.25)} {f(.5)}; "
                f"background-color: {_melange(a, 0.88)}; border-left: {f(.4)} solid {a}}}\n"
                f".pastille {{background-color: {a}; color: #ffffff; padding: 0 {f(.4)}}}\n"
                f"h3 {{color: {a}; padding-bottom: 1pt; border-bottom: 0.8pt solid {_melange(a, 0.6)}}}\n"
                f"ul {{list-style-type: square}}\n"
                f"li {{color: {a}}}\n"
                f".lt {{color: #1f1f1f}}\n"
                f"b {{color: {fonce}}}\n"
                f"th {{background-color: {a}; color: #ffffff}}\n"
                f"td {{border-bottom: 0.5pt solid {_melange(a, 0.75)}}}\n"
                f"tr.z td {{background-color: {teinte}}}\n"
                f"hr {{border-top: 1pt solid {_melange(a, 0.5)}}}\n")
        if t == "sobre":
            # une seule couleur, avec retenue : titres, sous-titres, puces, en-tetes de tableau, filets
            return base + (
                f".bandeau {{color: {fonce}; font-size: {f(1.75)}; font-weight: bold; margin: 0 0 {f(.2)} 0; "
                f"padding-bottom: {f(.3)}; border-bottom: 1.5pt solid {a}}}\n"
                f"h1 {{font-size: {f(1.45)}; color: {fonce}; margin: {f(.8)} 0 {f(.3)} 0}}\n"
                f"h2 {{font-size: {f(1.25)}; color: {fonce}; margin: {f(.9)} 0 {f(.3)} 0; padding-bottom: 1pt; "
                f"border-bottom: 0.6pt solid {_melange(a, 0.5)}}}\n"
                f".pastille {{color: {a}}}\n"
                f"h3 {{color: {a}}}\n"
                f"li {{color: {a}}}\n"
                f".lt {{color: #1f1f1f}}\n"
                f"th {{background-color: {_melange(a, 0.92)}; color: {fonce}; border-bottom: 0.8pt solid {a}}}\n"
                f"td {{border-bottom: 0.5pt solid #dddddd}}\n"
                f"tr.z td {{background-color: #f8f8f8}}\n"
                f"hr {{border-top: 0.6pt solid {_melange(a, 0.5)}}}\n")
        return base + (
            f".bandeau {{font-size: {f(1.75)}; font-weight: bold; margin: 0 0 {f(.2)} 0; padding-bottom: {f(.3)}; "
            f"border-bottom: 1.5pt solid #000}}\n"
            f"h1 {{font-size: {f(1.45)}; margin: {f(.8)} 0 {f(.3)} 0}}\n"
            f"h2 {{font-size: {f(1.25)}; margin: {f(.9)} 0 {f(.3)} 0; border-bottom: 0.8pt solid #000}}\n"
            f"th {{background-color: #e6e6e6; border: 0.5pt solid #777}}\n"
            f"td {{border: 0.5pt solid #999}}\n")

    # -- html des blocs
    def titre_doc(self, titre):
        return f'<div class="bandeau">{_inline(titre)}</div>'

    def html(self, b):
        g = b["genre"]
        if g == "para":
            return f"<p>{_inline(b['texte'])}</p>"
        if g == "hr":
            return "<hr/>"
        if g == "titre":
            n = min(4, max(1, b["niveau"]))
            t = b["texte"]
            if n == 2 and self.theme != "imprimable":
                m = re.match(r"^(\d+)[.)]?\s+(.*)", t)
                if m:
                    return f'<h2><span class="pastille">{m.group(1)}</span> {_inline(m.group(2))}</h2>'
            return f"<h{n}>{_inline(t)}</h{n}>"
        if g == "liste":
            return f"<{b['balise']}>" + "".join(f'<li><span class="lt">{_inline(x)}</span></li>' for x in b["items"]) + f"</{b['balise']}>"
        if g == "table":
            nb = len(b["entete"])
            num = [bool(b["lignes"]) and all(re.fullmatch(r"[*\s]*[-+]?[\d\s .,]+\s*(€|%)?[*\s]*", l[j]) and l[j].strip("* ")
                                          for l in b["lignes"]) for j in range(nb)]
            e = b.get("echelle", 1)
            st = f' style="font-size:{self.fs * .92 * e:.2f}pt"' if e != 1 else ""

            def case(bal, j, c):
                return f'<{bal}{" class=n" if num[j] else ""}{st}>{_inline(c)}</{bal}>'
            h = ["<table>", "<tr>" + "".join(case("th", j, c) for j, c in enumerate(b["entete"])) + "</tr>"]
            for k, l in enumerate(b["lignes"]):
                h.append(f"<tr{' class=z' if k % 2 else ''}>" + "".join(case("td", j, c) for j, c in enumerate(l)) + "</tr>")
            return "".join(h) + "</table>"
        if g == "encadre":
            coul, fond = ENCADRES.get(b["type"], ENCADRES["info"])
            if self.theme == "imprimable":
                style = "border: 0.8pt solid #444"
                coul = "#000000"
            else:
                coul = coul or self.a
                fond = fond or _melange(self.a, 0.88)
                if self.theme == "sobre":                      # une seule couleur
                    coul, fond = self.a, "#f7f7f7"
                style = f"border-left: {self.fs * .35:.2f}pt solid {coul}; background-color: {fond}"
                if self.theme == "fiche":
                    style += f"; border-top: 0.6pt solid {_melange(coul, 0.6)}; border-right: 0.6pt solid {_melange(coul, 0.6)}; " \
                             f"border-bottom: 0.6pt solid {_melange(coul, 0.6)}"
            tete = " — ".join(x for x in (libelle_encadre(b["type"]), b["titre"]) if x)
            items = [re.match(r"^([-*•]|\d+[.)])\s+(.*)", l) for l in b["lignes"]]
            if b["lignes"] and all(items):
                corps = "<ul>" + "".join(f'<li><span class="lt">{_inline(m.group(2))}</span></li>' for m in items) + "</ul>"
                tete_html = f'<p><b style="color:{coul}">{_inline(tete)}</b></p>' if tete else ""
            else:
                texte = _inline(" ".join(b["lignes"]))
                tete_html = ""
                debut = '<b style="color:%s">%s</b> : ' % (coul, _inline(tete)) if tete else ""
                corps = f"<p>{debut}{texte}</p>"
            return f'<div class="enc" style="{style}">{tete_html}{corps}</div>'
        if g == "images":
            refs = [(m.group(1), self.images.get(m.group(0))) for m in b["refs"]]
            refs = [(leg, im) for leg, im in refs if im]
            if not refs:
                return ""
            n = len(refs)
            hmax = self.H * (0.3 if n == 1 else 0.24)
            gouttiere = 12 * (n - 1)
            if n == 1:
                nom, rw, rh = refs[0][1]
                w = min(max(100.0, rw * 1.05) * self.fs / 10, self.W * 0.8)
                hs = [min(rh * w / rw, hmax)]
            else:
                # meme hauteur pour toutes : la rangee remplit au plus la largeur
                h = min(hmax, max(rh for _l, (_n, rw, rh) in refs) * self.fs / 10)
                total = sum(rw / rh * h for _l, (_n, rw, rh) in refs)
                if total > self.W * 0.95 - gouttiere:
                    h *= (self.W * 0.95 - gouttiere) / total
                hs = [h] * n
            cellules = []
            for (leg, (nom, rw, rh)), h in zip(refs, hs):
                w = rw / rh * h
                cellules.append(f'<img src="{nom}" width="{w:.0f}"/>'
                                + (f'<br/><span class="leg">{_inline(leg)}</span>' if leg.strip() else ""))
            if n == 1:
                return f'<p class="fig">{cellules[0]}</p>'
            return '<table class="figs"><tr>' + "".join(f"<td>{c}</td>" for c in cellules) + "</tr></table>"
        return ""


def _ajuster_tableaux(blocs, rendu, css, arch):
    """Un tableau plus large que la colonne passe en plus petit (jusqu'a 70 %)."""
    cadre = fitz.Rect(0, 0, rendu.W, 5000)
    for b in blocs:
        if b["genre"] != "table":
            continue
        for e in (1, .9, .8, .7):
            b["echelle"] = e
            _ok, _s, r = _tient([rendu.html(b)], css, arch, cadre)
            if r.width <= rendu.W + 0.5:
                break


def _tient(htmls, css, arch, cadre):
    s = fitz.Story(html="".join(htmls) or "<p></p>", user_css=css, archive=arch)
    plus, rempli = s.place(cadre)
    return (not plus), s, fitz.Rect(rempli)


def _paginer(blocs, rendu, css, arch, cadres_page, titre_html, dessiner=None):
    """Remplit les cadres successifs (cadres_page(k, hauteur_titre) -> [rects]) ; renvoie le nombre de pages."""
    file = [dict(b) for b in blocs]
    _ajuster_tableaux(file, rendu, css, arch)
    k_page = 0
    reste = None                                   # Story d'un bloc plus grand qu'un cadre, a poursuivre
    while True:
        h_titre = 0
        if k_page == 0 and titre_html:
            plein = fitz.Rect(MARGE, MARGE, A4.width - MARGE, A4.height - MARGE)
            ok, s, rempli = _tient([titre_html], css, arch, plein)
            h_titre = rempli.height + rendu.fs * 0.9
            if dessiner:
                dessiner(k_page, s)
        for cadre in cadres_page(k_page, h_titre):
            if reste is not None:
                plus, _r = reste.place(cadre)
                if dessiner:
                    dessiner(k_page, reste)
                if not plus:
                    reste = None
                continue
            if not file:
                break
            html_de = [rendu.html(b) for b in file]
            # nombre de blocs entiers qui tiennent (recherche dichotomique)
            bas, haut = 0, len(file)
            while bas < haut:
                m = (bas + haut + 1) // 2
                if _tient(html_de[:m], css, arch, cadre)[0]:
                    bas = m
                else:
                    haut = m - 1
            k = bas
            # image trop haute pour un cadre vide : reduite jusqu'a tenir
            while k == 0 and file[0]["genre"] == "images" and rendu.H > 60:
                rendu.H *= 0.7
                html_de[0] = rendu.html(file[0])
                if _tient(html_de[:1], css, arch, cadre)[0]:
                    k = 1
            # un titre ne reste pas seul en bas de cadre
            while 1 < k < len(file) and file[k - 1]["genre"] == "titre":
                k -= 1
            suite = None
            if k < len(file) and file[k]["genre"] in ("table", "liste"):
                b = file[k]
                cle = "lignes" if b["genre"] == "table" else "items"
                tous = b[cle]
                bas, haut = 0, len(tous) - 1
                while bas < haut:
                    m = (bas + haut + 1) // 2
                    part = dict(b, **{cle: tous[:m]})
                    if _tient(html_de[:k] + [rendu.html(part)], css, arch, cadre)[0]:
                        bas = m
                    else:
                        haut = m - 1
                if bas >= 2 or (bas >= 1 and k == 0):
                    file[k] = dict(b, **{cle: tous[:bas]})
                    suite = dict(b, **{cle: tous[bas:]})
                    k += 1
            if k == 0:                   # bloc plus grand qu'un cadre vide : poursuivi dans les cadres suivants
                s = fitz.Story(html=html_de[0], user_css=css, archive=arch)
                plus, _r = s.place(cadre)
                if dessiner:
                    dessiner(k_page, s)
                if plus:
                    reste = s
                file = file[1:]
                continue
            morceau = html_de[:k - 1] + [rendu.html(file[k - 1])] if suite else html_de[:k]
            ok, s, _r = _tient(morceau, css, arch, cadre)
            if dessiner:
                dessiner(k_page, s)
            file = file[k:]
            if suite:
                file.insert(0, suite)
        k_page += 1
        if not file and reste is None:
            return k_page
        if k_page > 300:
            return k_page


def creer(titre, md, doc_source=None, theme="fiche", couleur=None, une_page=False, auteur="PhilPDF"):
    """Renvoie (document, infos) ; infos = {pages, colonnes, taille, images, une_page_ok}."""
    theme = theme if theme in THEMES else "fiche"
    acc = accent(couleur, theme)
    blocs = analyser(md)
    titre = str(titre or "").strip()
    if blocs and blocs[0]["genre"] == "titre" and blocs[0]["niveau"] == 1:
        if not titre:
            titre = blocs[0]["texte"]
        blocs = blocs[1:]
    titre = titre or _("Document")
    # images extraites du document source
    arch = fitz.Archive()
    images = {}
    for b in blocs:
        if b["genre"] != "images":
            continue
        for m in b["refs"]:
            if m.group(0) in images:
                continue
            r = resoudre(doc_source, m)
            if not r:
                continue
            n, rect = r
            dpi = max(72, min(170, int(72 * (2_400_000 / max(1.0, rect.get_area())) ** 0.5)))
            pix = doc_source[n].get_pixmap(clip=rect, dpi=dpi, alpha=False)
            nom = f"fig{len(images) + 1}.png"
            data = pix.tobytes("png")
            if len(data) > 500_000:
                nom = nom[:-3] + "jpg"
                data = pix.tobytes("jpg", jpg_quality=85)
            arch.add((data, nom))
            images[m.group(0)] = (nom, rect.width, rect.height)
    larg = A4.width - 2 * MARGE
    haut = A4.height - 2 * MARGE - 14

    def cadres(colonnes):
        def f(k, h_titre):
            y0 = MARGE + h_titre
            if colonnes == 1:
                return [fitz.Rect(MARGE, y0, A4.width - MARGE, A4.height - MARGE - 14)]
            g = 16
            w = (larg - g) / 2
            return [fitz.Rect(MARGE, y0, MARGE + w, A4.height - MARGE - 14),
                    fitz.Rect(MARGE + w + g, y0, A4.width - MARGE, A4.height - MARGE - 14)]
        return f

    essais = [(1, 10)]
    if une_page:
        essais = [(1, 10), (1, 9.5), (1, 9), (2, 10), (2, 9.5), (2, 9), (2, 8.5), (2, 8), (2, 7.5), (2, 7)]
    choix, ok_une = essais[0], True
    if une_page:
        ok_une = False
        for col, fs in essais:
            w = larg if col == 1 else (larg - 16) / 2
            r = _Rendu(theme, acc, fs, w, haut, images)
            if _paginer(blocs, r, r.css(), arch, cadres(col), r.titre_doc(titre)) == 1:
                choix, ok_une = (col, fs), True
                break
        if not ok_une:
            choix = (2, 8)
    col, fs = choix
    rendu = _Rendu(theme, acc, fs, larg if col == 1 else (larg - 16) / 2, haut, images)
    css = rendu.css()
    tampon = io.BytesIO()
    w = fitz.DocumentWriter(tampon)
    etat = {"page": -1, "dev": None}

    def dessiner(k, story):
        if k != etat["page"]:
            if etat["dev"] is not None:
                w.end_page()
            etat["dev"], etat["page"] = w.begin_page(A4), k
        story.draw(etat["dev"])

    _paginer(blocs, rendu, css, arch, cadres(col), rendu.titre_doc(titre), dessiner)
    if etat["dev"] is not None:
        w.end_page()
    w.close()
    doc = fitz.open("pdf", tampon.getvalue())
    pied = _("Document créé par PhilPDF le {d}", d=datetime.date.today().strftime("%d/%m/%Y"))
    for p in doc:
        texte = pied + (f" — {p.number + 1} / {len(doc)}" if len(doc) > 1 else "")
        try:
            p.insert_text((MARGE, A4.height - MARGE + 8), texte, fontsize=7, fontname="helv", color=(0.5, 0.5, 0.5))
        except Exception:                                         # noqa: BLE001
            pass
    doc.set_metadata({"title": titre, "author": auteur, "creator": "PhilPDF", "producer": "PhilPDF"})
    return doc, {"pages": len(doc), "colonnes": col, "taille": fs, "images": len(images), "une_page_ok": ok_une,
                 "theme": theme}
