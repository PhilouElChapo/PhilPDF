"""Modifier le texte d'un scan (texte reconnu par l'OCR).

Sur une page scannee, ce qu'on voit est l'image ; le texte reconnu est pose dessus, invisible. Modifier ce texte comme
un texte ordinaire ne change donc rien a l'ecran. Ici, comme Acrobat :
- les lettres de l'image sont effacees sous la ligne (remplies avec la couleur du fond du scan) ;
- le nouveau texte est ecrit, visible, a la meme place ;
- sa police est choisie en comparant l'image des lettres a chaque police (avec ou sans empattements, normale ou
  grasse), sa taille et sa couleur sont celles des lettres de l'image.
"""
import numpy as np
import pymupdf as fitz

ZOOM = 4
MARGE = 1.2


def texte_dessine_sous(page, pt):
    """Vrai si, sous le point, il n'y a pas de texte mais des dessins remplis (lettres converties en contours : PDF
    imprime par certains pilotes, logos, documents « aplatis ») : rien a modifier tel quel, mais on peut le
    reconnaitre et le reecrire en vrai texte."""
    pt = fitz.Point(pt)
    zone = fitz.Rect(pt.x - 3, pt.y - 3, pt.x + 3, pt.y + 3)
    try:
        if page.get_text("words", clip=zone + (-6, -4, 6, 4)):
            return False
        for d in page.get_drawings():
            r = d.get("rect")
            if r is not None and d.get("fill") is not None and r.intersects(zone + (-4, -2, 4, 2)) and r.height < 120:
                return True
    except Exception:                                   # noqa: BLE001
        pass
    return False


def est_ocr(lignes):
    """Vrai si toutes les lettres des lignes sont invisibles (texte reconnu pose sur une image)."""
    vis = [sp for l in lignes for c, sp in l["chars"] if c["c"].strip()]
    return bool(vis) and all(sp.get("alpha", 255) == 0 for sp in vis)


# familles de polices essayees : (nom, fichiers normal, fichiers gras, avec empattements) ; fournies avec PhilPDF
# (Liberation, Carlito, Caladea) puis celles du systeme (Windows, Linux) quand elles sont presentes
FAMILLES = [
    ("Liberation Sans", ["LiberationSans-Regular.ttf"], ["LiberationSans-Bold.ttf"], False),
    ("Liberation Serif", ["LiberationSerif-Regular.ttf"], ["LiberationSerif-Bold.ttf"], True),
    ("Liberation Mono", ["LiberationMono-Regular.ttf"], ["LiberationMono-Bold.ttf"], False),
    ("Carlito", ["Carlito-Regular.ttf"], ["Carlito-Bold.ttf"], False),
    ("Caladea", ["Caladea-Regular.ttf"], ["Caladea-Bold.ttf"], True),
    ("Arial", ["arial.ttf"], ["arialbd.ttf"], False),
    ("Calibri", ["calibri.ttf"], ["calibrib.ttf"], False),
    ("Segoe UI", ["segoeui.ttf"], ["segoeuib.ttf"], False),
    ("Verdana", ["verdana.ttf"], ["verdanab.ttf"], False),
    ("Tahoma", ["tahoma.ttf"], ["tahomabd.ttf"], False),
    ("Trebuchet MS", ["trebuc.ttf"], ["trebucbd.ttf"], False),
    ("Century Gothic", ["GOTHIC.TTF", "gothic.ttf"], ["GOTHICB.TTF", "gothicb.ttf"], False),
    ("Times New Roman", ["times.ttf"], ["timesbd.ttf"], True),
    ("Georgia", ["georgia.ttf"], ["georgiab.ttf"], True),
    ("Cambria", ["cambria.ttc"], ["cambriab.ttf"], True),
    ("Constantia", ["constan.ttf"], ["constanb.ttf"], True),
    ("Palatino Linotype", ["pala.ttf"], ["palab.ttf"], True),
    ("Book Antiqua", ["BKANT.TTF", "bkant.ttf"], ["ANTQUAB.TTF", "antquab.ttf"], True),
    ("Garamond", ["GARA.TTF", "gara.ttf"], ["GARABD.TTF", "garabd.ttf"], True),
    ("Bookman Old Style", ["BOOKOS.TTF", "bookos.ttf"], ["BOOKOSB.TTF", "bookosb.ttf"], True),
    ("DejaVu Sans", ["DejaVuSans.ttf"], ["DejaVuSans-Bold.ttf"], False),
    ("DejaVu Serif", ["DejaVuSerif.ttf"], ["DejaVuSerif-Bold.ttf"], True),
]
_familles_trouvees = None


def _dossiers_polices():
    import os
    from .modifier import FONT_DIR
    return [FONT_DIR, os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
            "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/truetype/dejavu",
            "/usr/share/fonts/truetype/msttcorefonts", os.path.expanduser("~/.local/share/fonts")]


def familles():
    """Familles presentes sur ce poste : [{"nom", "normal", "gras" (ou None), "empattements"}]."""
    global _familles_trouvees
    if _familles_trouvees is None:
        import os
        dossiers = [d for d in _dossiers_polices() if d and os.path.isdir(d)]

        def trouver(noms):
            for d in dossiers:
                for n in noms:
                    p = os.path.join(d, n)
                    if os.path.exists(p):
                        return p
            return None
        out = []
        for nom, normal, gras, serif in FAMILLES:
            fn = trouver(normal)
            if fn:
                try:
                    fitz.Font(fontfile=fn)
                except Exception:
                    continue
                out.append({"nom": nom, "normal": fn, "gras": trouver(gras), "empattements": serif})
        _familles_trouvees = out
    return _familles_trouvees


def _candidats():
    """[(nom affiche, fichier, famille, gras)] : chaque famille en normal et en gras."""
    out = []
    for f in familles():
        out.append((f["nom"], f["normal"], f, False))
        if f["gras"]:
            out.append((f["nom"] + " Bold", f["gras"], f, True))
    return out


def epaisseur(masque):
    """Epaisseur moyenne des traits de l'encre (en pixels) : 2 x surface / pourtour. Une lettre grasse a des traits
    plus epais pour la meme taille."""
    import cv2
    m = masque.astype(np.uint8)
    aire = float(m.sum())
    if aire < 4:
        return 0.0
    contours, _h = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    tour = sum(cv2.arcLength(c, True) for c in contours)
    return 2 * aire / tour if tour else 0.0


def _encre(page, zone):
    """(masque de l'encre, couleur de l'encre, couleur du fond) de l'image dans la zone (texte invisible exclu)."""
    pm = page.get_pixmap(clip=zone, matrix=fitz.Matrix(ZOOM, ZOOM), colorspace=fitz.csRGB, alpha=False, annots=False)
    rgb = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, 3).astype(np.int16)
    gris = rgb.mean(axis=2)
    seuil = min(160, (gris.min() + np.median(gris)) / 2 + 10)
    masque = gris < seuil
    fond = np.median(rgb[~masque], axis=0) / 255 if (~masque).any() else np.array([1.0, 1.0, 1.0])
    encre = np.median(rgb[masque], axis=0) / 255 if masque.any() else np.array([0.0, 0.0, 0.0])
    if encre.max() < 0.3:                              # noir de scan (gris fonce) : noir franc
        encre = np.array([0.0, 0.0, 0.0])
    if fond.min() > 0.85:
        fond = np.array([1.0, 1.0, 1.0])
    return masque, tuple(float(x) for x in encre), tuple(float(x) for x in fond), rgb


def _boite(m):
    ys, xs = np.nonzero(m)
    if not len(ys):
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def _ligne_de_base(masque, zone):
    """Ligne de base des lettres de l'image : bas de la bande de rangees la plus chargee d'encre (les jambages des
    p, q, g et les soulignements, peu charges ou separes, n'y comptent pas)."""
    prof = masque.sum(axis=1)
    if not prof.any():
        return None
    fort = prof >= 0.25 * prof.max()
    bandes, debut = [], None
    for i, f in enumerate(list(fort) + [False]):
        if f and debut is None:
            debut = i
        elif not f and debut is not None:
            bandes.append((int(prof[debut:i].sum()), debut, i))
            debut = None
    _poids, _d, fin = max(bandes)
    return zone.y0 + fin / ZOOM


_cache = {}


def _cle(page, ligne, famille):
    r = fitz.Rect(ligne["rect"])
    return (id(page.parent), page.number, round(r.x0, 1), round(r.y0, 1), round(r.x1, 1), round(r.y1, 1),
            "".join(c["c"] for c, _sp in ligne["chars"]), famille)


def _mots(ligne):
    """[(texte, cadre)] des mots d'une ligne reconnue."""
    out, cur = [], []
    for c, _sp in list(ligne["chars"]) + [({"c": " ", "bbox": None}, None)]:
        if c["c"].strip() and c.get("bbox"):
            cur.append(c)
            continue
        if cur:
            r = fitz.Rect(cur[0]["bbox"])
            for x in cur[1:]:
                r |= fitz.Rect(x["bbox"])
            out.append(("".join(x["c"] for x in cur), r))
            cur = []
    return out


_polices_pil = {}
_fonts = {}


def _font(fichier):
    if fichier not in _fonts:
        _fonts[fichier] = fitz.Font(fontfile=fichier)
    return _fonts[fichier]


def _police_pil(fichier, px):
    """Police Pillow (taille en pixels), gardee en memoire : dessiner un mot ne relit pas le fichier."""
    from PIL import ImageFont
    cle = (fichier, round(px * 4) / 4)
    if cle not in _polices_pil:
        if len(_polices_pil) > 300:
            _polices_pil.clear()
        _polices_pil[cle] = ImageFont.truetype(fichier, size=max(1.0, cle[1]), index=0,
                                               layout_engine=ImageFont.Layout.BASIC)
    return _polices_pil[cle]


def _rendu_mots(zone, mots, fichier, taille, base, forme=None):
    """Rendu de chaque mot a sa place (debut de son encre) : la comparaison ne derive pas le long de la ligne.
    Dessine directement en pixels (Pillow) sur la meme grille que l'image de la page : rapide, meme avec les
    dizaines de polices d'un PC. Repli sur MuPDF si Pillow ne sait pas lire la police."""
    import math
    x0p, y0p = math.floor(zone.x0 * ZOOM), math.floor(zone.y0 * ZOOM)
    if forme is None:
        forme = (math.ceil(zone.y1 * ZOOM) - y0p, math.ceil(zone.x1 * ZOOM) - x0p)
    try:
        from PIL import Image, ImageDraw
        im = Image.new("L", (forme[1], forme[0]), 255)
        dr = ImageDraw.Draw(im)
        f = _police_pil(fichier, taille * ZOOM)
        for t, x in mots:
            dr.text((x * ZOOM - x0p, base * ZOOM - y0p), t, font=f, fill=0, anchor="ls")
        return np.asarray(im) < 128
    except Exception:                                   # noqa: BLE001
        tmp = fitz.open()
        pg = tmp.new_page(width=zone.x1 + 50, height=zone.y1 + 50)
        pg.insert_font(fontname="cand", fontfile=fichier)
        for t, x in mots:
            pg.insert_text((x, base), t, fontname="cand", fontsize=taille)
        pm = pg.get_pixmap(clip=zone, matrix=fitz.Matrix(ZOOM, ZOOM), colorspace=fitz.csGRAY, alpha=False)
        b = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w) < 128
        out = np.zeros(forme, bool)
        h, w = min(forme[0], b.shape[0]), min(forme[1], b.shape[1])
        out[:h, :w] = b[:h, :w]
        return out


def analyser_ligne(page, ligne, famille=None):
    """Police (famille, normal ou gras), taille, origine (x, ligne de base), couleur, fond et zone a effacer d'une ligne
    du scan ou du texte dessine. famille : ne chercher que dans cette famille (lignes suivantes d'un paragraphe).
    Le choix compare l'image des lettres au rendu de chaque police : forme (recouvrement) et epaisseur des traits
    (le gras se reconnait meme sur une image un peu floue)."""
    import cv2
    import math
    cle = _cle(page, ligne, famille and famille["nom"])
    if cle in _cache:
        return _cache[cle]
    texte = "".join(c["c"] for c, _sp in ligne["chars"]).strip()
    r = fitz.Rect(ligne["rect"])
    zone = r + (-MARGE, -MARGE * 2, MARGE, MARGE * 2)
    masque, encre, fond, rgb = _encre(page, zone)
    # encre de la ligne seulement : les rangees de la ligne lue (une ligne voisine deborde dans la zone)
    h0 = int(round((r.y0 - 0.5 - zone.y0) * ZOOM))
    h1 = int(round((r.y1 + 0.5 - zone.y0) * ZOOM))
    seule = np.zeros_like(masque)
    seule[max(0, h0):h1] = masque[max(0, h0):h1]
    bi = _boite(seule)
    ep_i = epaisseur(seule)
    base = ligne["base"]
    x0 = ligne["x0"]
    taille0 = ligne["taille"]
    lb0 = _ligne_de_base(seule, zone)
    base_encre = lb0 if (lb0 is not None and abs(lb0 - base) < r.height * 0.6) else base
    # debut de l'encre de chaque mot (le cadre lu par l'OCR deborde un peu)
    mots = []
    for t, w in _mots(ligne):
        a0 = max(0, int((w.x0 - zone.x0) * ZOOM) - 2)
        a1 = min(seule.shape[1], int((w.x1 - zone.x0) * ZOOM) + 3)
        cols = np.nonzero(seule[:, a0:a1].any(axis=0))[0] if a1 > a0 else []
        mots.append((t, w, zone.x0 + (a0 + cols[0]) / ZOOM if len(cols) else w.x0))
    k3 = np.ones((3, 3), np.uint8)
    a_ = seule.astype(np.uint8)
    meilleur = None
    for nom, fichier, fam, gras in _candidats():
        if famille is not None and fam["nom"] != famille["nom"]:
            continue
        try:
            f = _font(fichier)
            tailles = [w.width / (f.text_length(t, fontsize=1) or 1) for t, w, _x in mots if len(t) >= 3]
            s = float(np.median(tailles)) if tailles else ((r.width / (f.text_length(texte, fontsize=1) or 1))
                                                         if r.width > 2 else taille0)
            b = _rendu_mots(zone, [(t, x) for t, _w, x in mots], fichier, s, base_encre, seule.shape)
        except Exception:                               # noqa: BLE001
            continue
        b_ = b.astype(np.uint8)
        tot = int(a_.sum() + b_.sum())
        # lettres qui se recouvrent (a un pixel pres) : forme de la police
        score = float((a_ & cv2.dilate(b_, k3)).sum() + (b_ & cv2.dilate(a_, k3)).sum()) / max(1, tot)
        ep_c = epaisseur(b)
        if ep_i > 0 and ep_c > 0:
            score *= math.exp(-1.0 * abs(math.log(ep_i / ep_c)))   # epaisseur des traits : normal ou gras
        if meilleur is None or score > meilleur[0]:
            meilleur = (score, nom, fichier, s, _boite(b), fam, gras)
    if meilleur is None:                                # aucune police utilisable : Liberation Sans
        fam = familles()[0]
        meilleur = (0.0, fam["nom"], fam["normal"], taille0, None, fam, False)
    score, nom, fichier, s, bc, fam, gras = meilleur
    # epaisseur des traits de cette famille, en normal et en gras, a cette taille : pour lire le gras mot par mot
    ep = {}
    for g_, fi in ((False, fam["normal"]), (True, fam["gras"])):
        if fi:
            try:
                ep[g_] = epaisseur(_rendu_mots(zone, [(t, x) for t, _w, x in mots], fi, s, base_encre, seule.shape))
            except Exception:                           # noqa: BLE001
                pass
    # debut de la ligne : l'encre du premier mot ; ligne de base : le bas de la plupart des lettres de l'image
    ox, oy = (mots[0][2] if mots else x0), base_encre
    # zone effacee : des accents aux jambages, sur la largeur des mots (pas la ligne voisine, ni un filet proche)
    haut, bas = oy - s * 0.92, oy + s * 0.24
    efface = fitz.Rect(r.x0, haut, r.x1, bas)
    if bi is not None:
        efface |= fitz.Rect(zone.x0 + bi[0] / ZOOM, max(haut, zone.y0 + bi[1] / ZOOM),
                            zone.x0 + bi[2] / ZOOM, min(bas, zone.y0 + bi[3] / ZOOM))
    res = {"police": nom, "fichier": fichier, "famille": fam, "gras": gras, "taille": s, "origine": fitz.Point(ox, oy),
           "couleur": encre, "fond": fond, "efface": efface + (-0.8, -0.5, 0.8, 0.5), "ressemblance": score,
           "epaisseurs": ep, "masque": seule, "zone": zone, "rgb": rgb}
    if len(_cache) > 400:
        _cache.clear()
    _cache[cle] = res
    return res


def analyser_paragraphe(page, lignes):
    """Analyse de chaque ligne : la premiere choisit la famille parmi toutes, les suivantes la gardent."""
    infos = [analyser_ligne(page, lignes[0])]
    for l in lignes[1:]:
        infos.append(analyser_ligne(page, l, infos[0]["famille"]))
    return infos


def _couleur_encre(rgb, masque):
    """Couleur (r, g, b de 0 a 1) des pixels d'encre ; noir franc pour un gris tres fonce (encre de scan)."""
    if rgb is None or not masque.any():
        return None
    c = np.median(rgb[masque], axis=0) / 255
    return (0.0, 0.0, 0.0) if c.max() < 0.3 else tuple(round(float(x), 3) for x in c)


def couleurs_mots(page, lignes):
    """[(cadre, couleur)] de chaque mot reconnu : un titre rouge et un sous-titre bleu dans le meme paragraphe gardent
    chacun leur couleur."""
    out = []
    for ligne, info in zip(lignes, analyser_paragraphe(page, lignes)):
        zone, seule, rgb = info["zone"], info["masque"], info.get("rgb")
        for _t, r in _mots(ligne):
            x0 = max(0, int((r.x0 - zone.x0) * ZOOM))
            x1 = min(seule.shape[1], int((r.x1 - zone.x0) * ZOOM) + 1)
            c = _couleur_encre(rgb[:, x0:x1] if rgb is not None else None, seule[:, x0:x1]) if x1 > x0 else None
            out.append((r, c or info["couleur"]))
    return out


def mots_gras(page, lignes):
    """Cadres (points PDF) des mots en gras : l'epaisseur des traits du mot est plus proche de celle de la famille en
    gras que de celle en normal (meme taille). Un titre gras, un montant en gras dans un tableau gardent leur gras."""
    import math
    out = []
    for ligne, info in zip(lignes, analyser_paragraphe(page, lignes)):
        ep = info["epaisseurs"]
        if True not in ep or False not in ep or not ep[True] or not ep[False]:
            continue
        zone, seule = info["zone"], info["masque"]
        mot = []
        for c, _sp in list(ligne["chars"]) + [({"c": " ", "bbox": None}, None)]:
            if c["c"].strip() and c.get("bbox"):
                mot.append(fitz.Rect(c["bbox"]))
                continue
            if mot:
                r = mot[0]
                for x in mot[1:]:
                    r |= x
                x0 = max(0, int((r.x0 - zone.x0) * ZOOM))
                x1 = min(seule.shape[1], int((r.x1 - zone.x0) * ZOOM) + 1)
                e = epaisseur(seule[:, x0:x1]) if x1 > x0 else 0
                if e > 0 and abs(math.log(e / ep[True])) < abs(math.log(e / ep[False])):
                    out.append(r)
                mot = []
    return out


def reecrire(doc, num_page, lignes, nouveau, taille=None, couleur=None, police=None, interligne=None, gras=None,
             couleurs=None):
    """Remplace le texte de ces lignes du scan (ou du texte dessine) par `nouveau` (une ligne par retour a la ligne).
    gras : pour chaque caractere de `nouveau`, vrai s'il s'ecrit en gras (famille reconnue, version grasse).
    couleurs : pour chaque caractere, sa couleur (r, g, b) ou None (couleur lue sur la ligne) ; `couleur` les impose.
    Renvoie (nombre de lignes ecrites, ligne de base de la derniere, journal)."""
    page = doc[num_page]
    infos = analyser_paragraphe(page, lignes)
    for i in infos:
        page.add_redact_annot(i["efface"], fill=i["fond"])
    # image : les pixels des lettres sont effaces ; texte dessine (contours) : les dessins des lettres entierement dans
    # la zone sont retires (un filet de tableau qui la traverse reste)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS, graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
                          text=fitz.PDF_REDACT_TEXT_REMOVE)
    pas = interligne or ((infos[1]["origine"].y - infos[0]["origine"].y) if len(infos) > 1 else infos[0]["taille"] * 1.25)
    alias = {}
    y = infos[0]["origine"].y
    # retour a la ligne a la largeur des lignes d'origine (le paragraphe d'un scan arrive en un seul morceau)
    largeur = max(fitz.Rect(l["rect"]).x1 for l in lignes) - min(fitz.Rect(l["rect"]).x0 for l in lignes) + 2
    if gras is None or len(gras) != len(nouveau):
        gras = [infos[0]["gras"]] * len(nouveau)
    if couleurs is None or len(couleurs) != len(nouveau):
        couleurs = [None] * len(nouveau)
    fam = infos[0]["famille"]

    def fichier_de(g_, i):
        if police:
            return police
        if g_ and fam.get("gras"):
            return fam["gras"]
        return fam["normal"] if not g_ else i["fichier"]
    polices = {}

    def font(fi):
        if fi not in polices:
            polices[fi] = fitz.Font(fontfile=fi)
        return polices[fi]

    def largeur_mot(mot, t_, i):
        return sum(font(fichier_de(g_[0], i)).text_length(ch, fontsize=t_) for ch, g_ in mot)
    # caracteres (lettre, gras) de chaque ligne a ecrire, coupes aux espaces a la largeur d'origine
    textes = []
    k = 0
    for morceau in nouveau.split("\n"):
        car = [(ch, (gras[k + n], couleurs[k + n])) for n, ch in enumerate(morceau)]
        k += len(morceau) + 1
        i = infos[min(len(textes), len(infos) - 1)]
        t_ = taille or i["taille"]
        ligne, mot = [], []
        for ch, g_ in car + [(" ", (False, None))]:
            if ch != " ":
                mot.append((ch, g_))
                continue
            essai = ligne + ([(" ", (False, None))] if ligne else []) + mot
            if ligne and len(lignes) > 1 and largeur_mot(essai, t_, i) > largeur:
                textes.append(ligne)
                ligne = list(mot)
            else:
                ligne = essai
            mot = []
        textes.append(ligne)
    for k_, t in enumerate(textes):
        i = infos[min(k_, len(infos) - 1)]
        org = i["origine"] if k_ < len(infos) else fitz.Point(infos[-1]["origine"].x, y)
        y = org.y
        t_ = taille or i["taille"]
        x = org.x
        # suites de lettres de meme graisse et de meme couleur, ecrites l'une apres l'autre (une espace prend le
        # style de la lettre d'avant)
        morceaux = []
        for ch, st in t:
            if morceaux and (morceaux[-1][1] == st or ch == " "):
                morceaux[-1][0] += ch
            else:
                morceaux.append([ch, st])
        for txt, (g_, c_) in morceaux:
            fichier = fichier_de(g_, i)
            if fichier not in alias:
                import hashlib
                alias[fichier] = "PhilScan" + hashlib.md5(fichier.encode("utf-8")).hexdigest()[:6]
                page.insert_font(fontname=alias[fichier], fontfile=fichier)
            if txt.strip():
                page.insert_text(fitz.Point(x, y), txt, fontname=alias[fichier], fontsize=t_,
                                 color=couleur or c_ or i["couleur"])
            x += font(fichier).text_length(txt, fontsize=t_)
        y += pas
    journal = [f"texte du scan remplacé : lettres de l'image effacées, police {infos[0]['famille']['nom']}"
               f"{' (gras)' if any(gras) else ''} "
               f"({infos[0]['taille']:.1f} pt)"]
    return len(textes), y - pas, journal
