"""PhilPDF - preuve de concept : redresser, nettoyer et reconnaitre un scan."""
import os, subprocess, tempfile
import numpy as np, cv2
import pymupdf as fitz
from PIL import Image

import sys, shutil
_BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TESS = os.environ.get("PHILPDF_TESSDATA") or (os.path.join(_BASE, "tessdata") if os.path.isdir(os.path.join(_BASE, "tessdata")) else os.path.join(_BASE, "tessdata"))


def tesseract_exe():
    """Chemin de Tesseract (installe a part sous Windows), ou None."""
    for p in (shutil.which("tesseract"), os.path.join(_BASE, "tesseract", "tesseract.exe"),
              r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
        if p and os.path.exists(p):
            return p
    return None


def angle_inclinaison(gris):
    """Angle (degres) qui rend les lignes de texte les plus horizontales (bords de la page laisses de cote)."""
    from .nettoyage import angle
    return angle(gris)


def redresser(gris, angle):
    h, w = gris.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    return cv2.warpAffine(gris, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=255)


def nettoyer(gris, dpi=300, reglages=None):
    """Noir et blanc net : fond eclairci, bords noirs effaces, taches et grain isoles retires (moteur/nettoyage.py)."""
    from . import nettoyage as N
    r = dict(N.REGLAGES, **(reglages or {}))
    nb = N.noir_blanc(gris, r["contraste"])
    if r["bords"]:
        nb, _n = N.bords(nb)
    return N.taches(nb, dpi, r["taches"])[0]


def image_de_page(d, p, dpi_defaut=300):
    """(image en gris, dpi) d'une page : l'image scannee d'origine si la page n'est qu'un scan droit,
    sinon un rendu de la page (pages sans image, plusieurs images, page tournee ou recadree)."""
    imgs = p.get_images(full=True)
    if len(imgs) == 1 and p.rotation == 0:
        try:
            r = p.get_image_rects(imgs[0][0])
            # l'image d'origine seulement si elle recouvre exactement la page : les mots lus sont places en pixels
            # de l'image, comme si elle commencait au coin de la page. Un scan pose avec une marge (catalogue
            # numerise, 9 pt a gauche, 11 en haut) decalait tous les mots, de plus en plus vers le bas de la page.
            if r and all(abs(a_ - b_) < 1.5 for a_, b_ in zip(r[0], p.rect)):
                info = d.extract_image(imgs[0][0])
                gris = cv2.imdecode(np.frombuffer(info["image"], np.uint8), cv2.IMREAD_GRAYSCALE)
                if gris is not None and gris.shape[1] > 300:
                    return gris, max(72, round(gris.shape[1] / (p.rect.width / 72)))
        except Exception:
            pass
    pm = p.get_pixmap(dpi=dpi_defaut, colorspace=fitz.csGRAY, alpha=False)
    gris = np.frombuffer(pm.samples, np.uint8).reshape(pm.height, pm.width).copy()
    return gris, dpi_defaut


def en_couleur(p):
    """Vrai si la page a de la couleur (photo, tampon, logo) : on garde alors son image telle quelle au lieu de la
    remplacer par une image noir et blanc nettoyee."""
    try:
        pm = p.get_pixmap(dpi=30, colorspace=fitz.csRGB, alpha=False)
        rgb = np.frombuffer(pm.samples, np.uint8).reshape(pm.height, pm.width, 3).astype(np.int16)
        sat = rgb.max(axis=2) - rgb.min(axis=2)
        return float((sat > 40).mean()) > 0.01
    except Exception:
        return False


def est_scan(p):
    """Vrai si la page est un scan : une image qui la couvre presque entierement (85 % au moins). Une page dont le
    texte est dessine (contours de lettres), une page de bureautique ou une page mixte n'en est pas un : elle est
    gardee telle quelle, l'OCR n'y ajoute que le texte invisible."""
    aire = abs(p.rect) or 1
    try:
        for img in p.get_images(full=True):
            for r in p.get_image_rects(img[0]):
                if abs(r & p.rect) >= 0.85 * aire:
                    return True
    except Exception:
        pass
    return False


def gris_propre(droit, nb):
    """Image en nuances de gris d'un scan redresse, au fond eclairci : les lettres gardent leur lissage (rien de
    crenele), le fond devient blanc, et ce que le nettoyage a retire (bords noirs, taches) disparait aussi."""
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))
    fond = cv2.morphologyEx(droit, cv2.MORPH_CLOSE, k)
    norm = np.clip(droit.astype(np.float32) / np.maximum(fond.astype(np.float32), 1) * 255, 0, 255).astype(np.uint8)
    garde = cv2.dilate((nb < 128).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return np.where(garde, norm, 255).astype(np.uint8)


def jpeg_gris(gris, qualite=85):
    ok, buf = cv2.imencode(".jpg", gris, [cv2.IMWRITE_JPEG_QUALITY, qualite])
    return buf.tobytes()


def page_gris(doc, jpg, largeur_pt, hauteur_pt):
    """Ajoute une page avec l'image du scan en nuances de gris (fidele)."""
    page = doc.new_page(width=largeur_pt, height=hauteur_pt)
    page.insert_image(page.rect, stream=jpg, keep_proportion=False)
    return page


def a_du_texte(p):
    return len(p.get_text("text").strip()) > 30


# ------------------------------------------------------------------ mots reconnus et apprentissage
def lire_tsv(chemin):
    """Mots reconnus par Tesseract : [{"texte", "x", "y", "l", "h", "conf", "ligne"}] (pixels de l'image)."""
    mots = []
    with open(chemin, encoding="utf-8", errors="replace") as f:
        next(f, None)
        for l in f:
            c = l.rstrip("\n").split("\t")
            if len(c) < 12 or c[0] != "5" or not c[11].strip():
                continue
            mots.append({"texte": c[11], "x": int(c[6]), "y": int(c[7]), "l": int(c[8]), "h": int(c[9]),
                         "conf": float(c[10]), "ligne": (c[2], c[3], c[4])})
    return mots


def appliquer_regles(mots, regles, seuil=2):
    """Corrections apprises : {"avant\u2192apres": {"n": k}} appliquees si validees au moins `seuil` fois.
    Renvoie [(indice, avant, apres)]."""
    table = {}
    for cle, v in (regles or {}).items():
        if "\u2192" in cle and v.get("n", 0) >= seuil:
            avant, apres = cle.split("\u2192", 1)
            if avant not in table or v["n"] > table[avant][1]:
                table[avant] = (apres, v["n"])
    faites = []
    for i, m in enumerate(mots):
        if m["texte"] in table:
            apres = table[m["texte"]][0]
            faites.append((i, m["texte"], apres))
            m["texte"] = apres
    return faites


def poser_couche_texte(page, mots, dpi, effacer=True):
    """Pose le texte invisible des mots (coordonnees en pixels de l'image a `dpi`) ; efface d'abord l'ancien."""
    if effacer and page.get_text("text").strip():
        page.add_redact_annot(page.rect)
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                              text=fitz.PDF_REDACT_TEXT_REMOVE)
    k = 72.0 / dpi
    police = os.path.join(_BASE, "fonts", "LiberationSans-Regular.ttf")
    nom_police = "helv"
    if os.path.exists(police):                         # tous les caracteres (€, œ...) : police libre embarquee
        page.insert_font(fontname="PhilOCR", fontfile=police)
        nom_police = "PhilOCR"
        mesure = fitz.Font(fontfile=police)
    else:
        mesure = fitz.Font("helv")
    lignes = {}
    for m in mots:
        lignes.setdefault(m["ligne"], []).append(m)
    for ms in lignes.values():
        rot = ms[0].get("rot", 0)
        cote = rot in (90, 270)                        # texte couche : la hauteur des lettres est en x
        a0 = min((m["x"] if cote else m["y"]) for m in ms) * k
        a1 = max((m["x"] + m["l"] if cote else m["y"] + m["h"]) for m in ms) * k
        taille = max(4.0, (a1 - a0) * 0.82)
        for m in ms:
            t = m["texte"].strip()
            if not t:
                continue
            x0, y0, x1, y1 = m["x"] * k, m["y"] * k, (m["x"] + m["l"]) * k, (m["y"] + m["h"]) * k
            longueur = max(1.0, (y1 - y0) if cote else (x1 - x0))
            lt = mesure.text_length(t, fontsize=taille) or longueur
            e = longueur / lt
            # point de depart sur la ligne de base, sens de l'ecriture, etirement dans ce sens
            if rot == 180:
                pt, mat = fitz.Point(x1, a0 + (a1 - a0) * 0.18), fitz.Matrix(e, 1)
            elif rot == 90:                            # se lit de bas en haut
                pt, mat = fitz.Point(a1 - (a1 - a0) * 0.18, y1), fitz.Matrix(1, e)
            elif rot == 270:                           # se lit de haut en bas
                pt, mat = fitz.Point(a0 + (a1 - a0) * 0.18, y0), fitz.Matrix(1, e)
            else:
                pt, mat = fitz.Point(x0, a1 - (a1 - a0) * 0.18), fitz.Matrix(e, 1)
            try:
                page.insert_text(pt, t, fontname=nom_police, fontsize=taille, render_mode=3, rotate=rot,
                                 morph=(pt, mat))
            except Exception:
                pass                                   # caractere hors police : le mot reste sans texte
    try:
        page.clean_contents()                          # un seul flux par page au lieu d'un par mot : fichier leger
    except Exception:
        pass


def qualite(mots):
    """Confiance moyenne de Tesseract, ponderee par la longueur des mots (0 a 100)."""
    n = sum(len(m["texte"]) for m in mots)
    return sum(m["conf"] * len(m["texte"]) for m in mots) / n if n else 0.0


def versions_moteurs():
    """{'PyMuPDF': '1.26.x', 'MuPDF': '...', 'Tesseract': '5.x', 'Qt': '...'} ; 'absent' si introuvable."""
    v = {}
    try:
        import pymupdf
        v["PyMuPDF"] = getattr(pymupdf, "__version__", None) or pymupdf.VersionBind
        v["MuPDF"] = pymupdf.VersionFitz
    except Exception:
        v["PyMuPDF"] = "absent"
    try:
        exe = tesseract_exe()
        r = subprocess.run([exe or "tesseract", "--version"], capture_output=True, text=True, timeout=15,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        premiere = (r.stdout or r.stderr).strip().splitlines()[0]
        v["Tesseract"] = premiere.split()[-1].lstrip("v")
    except Exception:
        v["Tesseract"] = "absent"
    try:
        import PySide6
        from PySide6.QtCore import qVersion
        v["Qt"] = qVersion()
        v["PySide6"] = PySide6.__version__
    except Exception:
        pass
    return v


def _tesseract(image, base, dpi, sorties, mots_perso=None, parallele=False):
    cmd = [tesseract_exe() or "tesseract", image, base, "-l", "fra", "--dpi", str(dpi)]
    if mots_perso:
        liste = base + ".mots.txt"
        with open(liste, "w", encoding="utf-8") as f:
            f.write("\n".join(mots_perso) + "\n")
        cmd += ["--user-words", liste]
    env = {**os.environ, "TESSDATA_PREFIX": TESS}
    if parallele:                                      # plusieurs lectures en meme temps : un coeur chacune
        env["OMP_THREAD_LIMIT"] = "1"
    r = subprocess.run(cmd + sorties, env=env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, creationflags=0x08000000 if sys.platform == "win32" else 0)
    if r.returncode != 0 or not os.path.exists(base + ".tsv"):
        raise RuntimeError("Tesseract : " + r.stderr.decode("utf-8", "replace")[-300:])


def tiff_g4(nb, dpi):
    import io
    t = io.BytesIO()
    Image.fromarray(nb).convert("1").save(t, "TIFF", compression="group4", dpi=(dpi, dpi), tiffinfo={278: nb.shape[0]})
    return t.getvalue()


def image_de_tiff(tif):
    import io
    return np.array(Image.open(io.BytesIO(tif)).convert("L"))


def page_scan(doc, tif, largeur_pt, hauteur_pt):
    """Ajoute une page avec l'image noir et blanc compressee en G4 (comme un fax : tres leger)."""
    import io
    r = Image.open(io.BytesIO(tif))
    w, h = r.size
    brut = b"".join(tif[o:o + c] for o, c in zip(r.tag_v2[273], r.tag_v2[279]))
    page = doc.new_page(width=largeur_pt, height=hauteur_pt)
    # keep_proportion=False : l'image provisoire (1 x 1) est carree ; sans cela la vraie image, posee ensuite a sa
    # place, etait tassee dans un carre (page « aplatie » apres l'OCR)
    x = page.insert_image(page.rect, pixmap=fitz.Pixmap(fitz.csGRAY, fitz.IRect(0, 0, 1, 1), False),
                          keep_proportion=False)
    doc.update_stream(x, brut, compress=False)
    for cle, val in (("Filter", "/CCITTFaxDecode"), ("DecodeParms", f"<</K -1/Columns {w}/Rows {h}/BlackIs1 true>>"),
                     ("Width", str(w)), ("Height", str(h)), ("BitsPerComponent", "1"), ("ColorSpace", "/DeviceGray")):
        doc.xref_set_key(x, cle, val)
    return page


def _lire(image, base, dpi, mots_perso, echelle, rotation=0, parallele=False):
    """Mots de l'image, lue tournee de `rotation` degres (90, 180, 270 : texte couche ou a l'envers) ; positions
    rendues dans le repere de l'image d'origine (a l'echelle 1), avec "rot" = sens du texte sur la page."""
    h0, w0 = image.shape[:2]
    if rotation:
        image = cv2.rotate(image, {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180,
                                   270: cv2.ROTATE_90_COUNTERCLOCKWISE}[rotation])
    cv2.imwrite(base + ".png", image)
    _tesseract(base + ".png", base, dpi, ["tsv"], mots_perso, parallele)
    # mot lu « debout » dans une ligne horizontale : Tesseract lit parfois aussi du texte vertical, mais sa boite
    # n'est alors pas fiable (mot place ailleurs) ; ce texte-la est lu par la passe tournee qui le met a l'endroit
    mots = [m for m in lire_tsv(base + ".tsv") if len(m["texte"]) < 3 or m["l"] >= m["h"] * 0.8]
    for m in mots:
        x, y, l, h = m["x"], m["y"], m["l"], m["h"]
        if rotation == 90:                             # image tournee d'un quart a droite : (u, v) -> (v, h0 - u)
            x, y, l, h = y, h0 - (x + l), h, l
        elif rotation == 180:
            x, y = w0 - (x + l), h0 - (y + h)
        elif rotation == 270:
            x, y, l, h = w0 - (y + h), x, h, l
        m["x"], m["y"], m["l"], m["h"] = x, y, l, h
        m["rot"] = rotation
        if echelle != 1:
            for c in ("x", "y", "l", "h"):
                m[c] = int(round(m[c] / echelle))
    return mots


SEUIL_QUALITE = 60
CONF_MINI = 25
CONF_TOURNE = 60                                   # lectures tournees : seulement les mots surs
DPI_LECTURE = 300


def fusionner(lectures):
    """Plusieurs lectures de la meme image -> une seule : a chaque endroit, le mot le plus sur est garde."""
    cand = []
    for k, ms in enumerate(lectures):
        for m in ms:
            m = dict(m)
            m["ligne"] = (k,) + tuple(m["ligne"])
            cand.append(m)
    cand.sort(key=lambda m: -m["conf"] * min(len(m["texte"]), 6))

    def commun(a, b):
        x = min(a["x"] + a["l"], b["x"] + b["l"]) - max(a["x"], b["x"])
        y = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
        return max(0, x) * max(0, y)
    garde = []
    for m in cand:
        s = max(1, m["l"] * m["h"])
        if all(commun(m, g) < 0.3 * min(s, max(1, g["l"] * g["h"])) for g in garde):
            garde.append(m)
    # ordre de lecture : par sens d'ecriture, puis par ligne (centres alignes), puis le long de la ligne
    out, n = [], 0
    for rot in (0, 90, 180, 270):
        ms = [m for m in garde if m.get("rot", 0) == rot]
        cote = rot in (90, 270)
        travers = (lambda m: m["x"] + m["l"] / 2) if cote else (lambda m: m["y"] + m["h"] / 2)
        epais = (lambda m: m["l"]) if cote else (lambda m: m["h"])
        lignes = []
        for m in sorted(ms, key=travers, reverse=rot in (180, 270)):
            c = travers(m)
            if lignes and abs(c - lignes[-1][0]) < 0.5 * max(epais(m), lignes[-1][1]):
                lignes[-1][2].append(m)
            else:
                lignes.append([c, epais(m), [m]])
        long = {0: lambda m: m["x"], 180: lambda m: -m["x"], 90: lambda m: -m["y"], 270: lambda m: m["y"]}[rot]
        for _, _, l in lignes:
            for m in sorted(l, key=long):
                m["ligne"] = (n,)                      # une ligne visuelle = une ligne de texte (copier-coller)
                out.append(m)
            n += 1
    return out


SYMETRIQUES = set("0oOsSxXzZ8lIH-=+.:%")


def ocr_image(gris, dpi, base, mots_perso=None, tourne=True, redresse=True):
    """Nettoie, redresse et reconnait une image : (tiff G4 de la page, mots, angle, qualite, image en gris propre).
    redresse=False : l'image n'est pas tournee (page gardee telle quelle : les mots restent a leur place).
    Plusieurs lectures, faites en meme temps (une par coeur du processeur) :
    - l'image nettoyee, a 300 dpi au plus (plus rapide, et Tesseract lit mieux) ;
    - l'image en gris non nettoyee : texte clair sur fond fonce ou en couleur, que le nettoyage efface ;
    - un scan peu fin (fax, 200 dpi) agrandi a 300 dpi : les petites lettres se lisent mieux (les grandes, sans
      agrandir : on garde les deux) ;
    - si `tourne` : l'image tournee d'un demi-tour et d'un quart de tour dans chaque sens (texte a l'envers ou
      couche : livret plie, page retournee) ; seuls les mots surs de ces lectures comptent.
    Si le resultat est peu sur (lettres fines ou cassees : machine a ecrire, fax, photocopie pale), d'autres
    lectures se font sur une copie aux traits epaissis. A chaque endroit, le mot le plus sur est garde.
    L'image du PDF reste l'image nettoyee, non epaissie."""
    from concurrent.futures import ThreadPoolExecutor
    a = angle_inclinaison(gris) if redresse else 0.0
    droit = redresser(gris, a) if abs(a) > 0.05 else gris
    nb = nettoyer(droit, dpi)
    echelle = min(1.0, DPI_LECTURE / dpi)
    dpi_l = int(round(dpi * echelle))

    def reduire(img):
        return img if echelle == 1 else cv2.resize(img, None, fx=echelle, fy=echelle, interpolation=cv2.INTER_AREA)
    lecture, gris_l = reduire(nb), reduire(droit)
    taches = [(lecture, base, dpi_l, echelle, 0), (gris_l, f"{base}_g", dpi_l, echelle, 0)]
    if dpi < DPI_LECTURE * 0.9:
        kg = DPI_LECTURE / dpi
        taches.append((cv2.resize(droit, None, fx=kg, fy=kg, interpolation=cv2.INTER_CUBIC), f"{base}_a",
                       DPI_LECTURE, kg, 0))
    if tourne:
        taches += [(gris_l, f"{base}_r{r}", dpi_l, echelle, r) for r in (180, 90, 270)]

    def lire(t):
        img, b, d, e, r = t
        ms = _lire(img, b, d, mots_perso, e, r, parallele=True)
        if r:
            ms = [m for m in ms if m["conf"] >= CONF_TOURNE and sum(c.isalnum() for c in m["texte"]) >= 2]
            if r == 180:                               # « 000 », « 808 », « SOS » se lisent pareil a l'envers :
                for m in ms:                           # c'est un mot a l'endroit, de la ligne ou il se trouve
                    if set(m["texte"]) <= SYMETRIQUES:
                        m["rot"] = 0
        return ms
    with ThreadPoolExecutor(max(1, min(len(taches), os.cpu_count() or 2))) as ex:
        lectures = list(ex.map(lire, taches))
    mots = fusionner(lectures)
    q = qualite(mots)
    for k in (2, 3):
        if q >= SEUIL_QUALITE:
            break
        lectures.append(_lire(cv2.erode(lecture, np.ones((k, k), np.uint8)), f"{base}_e{k}", dpi_l, mots_perso, echelle))
        mots = fusionner(lectures)
        q = qualite(mots)
    mots = [m for m in mots if m["conf"] >= CONF_MINI]
    return tiff_g4(nb, dpi), mots, a, q, (gris_propre(droit, nb) if redresse else None)


def texte_surtout_invisible(p):
    """Vrai si le texte de la page est surtout invisible : page deja reconnue (par PhilPDF ou un autre logiciel),
    rien a relire."""
    try:
        n = inv = 0
        for sp in p.get_texttrace():
            c = len(sp.get("chars", ()))
            n += c
            if sp.get("type") == 3 or sp.get("opacity", 1) == 0:
                inv += c
        return n > 0 and inv > n / 2
    except Exception:                                   # noqa: BLE001
        return False


def mots_mixtes(p, base, mots_perso=None, dpi=300):
    """Page faite d'une image (formulaire scanne) avec deja du texte ecrit dessus : mots de l'image qui ne sont pas
    deja du texte. (mots, dpi, qualite, image G4 de la page) ou None s'il n'y a rien de plus a lire. La page est rendue a 300 dpi (l'image
    d'un formulaire est souvent a 100 dpi : trop peu pour bien lire), sans la redresser : le texte existant reste a
    sa place."""
    pm = p.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY, alpha=False, annots=False)
    gris = np.frombuffer(pm.samples, np.uint8).reshape(pm.height, pm.width).copy()
    tif, mots, _a, q, _g = ocr_image(gris, dpi, base, mots_perso, tourne=False, redresse=False)
    deja = [fitz.Rect(w[:4]) for w in p.get_text("words")]
    k = 72 / dpi
    out = []
    for m in mots:
        r = fitz.Rect(m["x"] * k, m["y"] * k, (m["x"] + m["l"]) * k, (m["y"] + m["h"]) * k)
        aire = abs(r) or 1
        if not any(abs(r & d_) > 0.3 * min(aire, abs(d_) or 1) for d_ in deja):
            out.append(m)
    return (out, dpi, q, tif) if out else None


def analyser(entree, progression=None, apprentissage=None):
    """Premiere etape : reconnaissance page par page (les pages qui ont deja du texte sont gardees).
    progression(page, total, qualite_page_precedente). apprentissage = {"mots": [...], "regles": {...}}."""
    d = fitz.open(entree)
    if d.needs_pass:
        raise ValueError("document protégé par mot de passe")
    app = apprentissage or {}
    tmp = tempfile.mkdtemp()
    pages = []
    for i, p in enumerate(d):
        if progression:
            progression(i, len(d))
        if a_du_texte(p) or (p.get_text("text").strip() and est_scan(p)):
            mixte = (mots_mixtes(p, os.path.join(tmp, f"p{i:03d}"), app.get("mots"))
                     if est_scan(p) and not texte_surtout_invisible(p) else None)
            if not mixte:
                pages.append({"num": i, "garder": True})
                continue
            # formulaire scanne + texte deja ecrit par-dessus (releve, facture) : la page reste telle quelle, on lit
            # seulement ce qui est dans l'image (en-tete, libelles) et qui n'est pas deja du texte
            mots, dpi, q, tif = mixte
            pages.append({"num": i, "garder": False, "tif": tif, "mots": mots, "dpi": dpi, "angle": 0.0, "qualite": q,
                          "auto": appliquer_regles(mots, app.get("regles")), "taille": (p.rect.width, p.rect.height),
                          "couleur": False, "scan": False, "gris": None, "mixte": True})
            continue
        scan_ = est_scan(p)
        gris, dpi = image_de_page(d, p)
        tif, mots, angle, q, propre = ocr_image(gris, dpi, os.path.join(tmp, f"p{i:03d}"), app.get("mots"), redresse=scan_)
        auto = appliquer_regles(mots, app.get("regles"))
        couleur = scan_ and p.rotation == 0 and en_couleur(p)
        if couleur and abs(angle) > 0.05:              # image gardee non redressee : mots replaces sur l'image d'origine
            h, w = gris.shape
            M = cv2.getRotationMatrix2D((w / 2, h / 2), -angle, 1)
            for m in mots:
                cx, cy = m["x"] + m["l"] / 2, m["y"] + m["h"] / 2
                nx, ny = M[0, 0] * cx + M[0, 1] * cy + M[0, 2], M[1, 0] * cx + M[1, 1] * cy + M[1, 2]
                m["x"], m["y"] = int(round(nx - m["l"] / 2)), int(round(ny - m["h"] / 2))
        pages.append({"num": i, "garder": False, "tif": tif, "mots": mots, "dpi": dpi, "angle": angle, "qualite": q,
                      "auto": auto, "taille": (p.rect.width, p.rect.height), "couleur": couleur, "scan": scan_,
                      "gris": jpeg_gris(propre) if (scan_ and not couleur and propre is not None) else None})
    if progression:
        progression(len(d), len(d))
    return {"doc": d, "pages": pages, "entree": entree}


def scans_allegeables(analyse):
    """Pages scannees en noir et gris qu'on peut alleger (noir et blanc pur) : [page analysee]."""
    return [pg for pg in analyse["pages"] if not pg["garder"] and pg.get("gris")]


def tailles_allegement(analyse):
    """(octets en nuances de gris, octets en noir et blanc) des images des pages scannees."""
    pgs = scans_allegeables(analyse)
    return sum(len(pg["gris"]) for pg in pgs), sum(len(pg["tif"]) for pg in pgs)


def separer_photos(page):
    """Page scannee d'un catalogue, d'un prospectus : chaque photo (lunettes, produit...) devient une image a part,
    a la meme place, et le fond (l'image de la page) est blanchi dessous. La page garde son aspect, mais en mode
    Modifier un clic choisit une seule photo (copier, deplacer, enregistrer), et non toute la page. Les lectures
    parasites de l'OCR dans les photos sont retirees. Renvoie le nombre de photos separees (0 : page laissee telle
    quelle, par exemple une page de texte sans photo)."""
    import io
    try:
        from app.fiche_pdf import photos_dans_scan
        infos = [i for i in page.get_image_info(xrefs=True) if i.get("width", 0) > 1 and i.get("height", 0) > 1]
        if len(infos) != 1:
            return 0                                   # une seule image, le scan de la page ; sinon on ne touche a rien
        fond = infos[0]
        b = fitz.Rect(fond["bbox"])
        if b.get_area() < 0.5 * page.rect.get_area():
            return 0
        photos = photos_dans_scan(page)
        fondu = True                                   # morceaux d'une meme photo (monture, etui) : une seule image,
        while fondu:                                   # comme pour les fiches
            fondu = False
            for i in range(len(photos)):
                for j in range(i + 1, len(photos)):
                    if (photos[i] + (-5, -5, 5, 5)).intersects(photos[j]):
                        photos[i] = photos[i] | photos[j]
                        del photos[j]
                        fondu = True
                        break
                if fondu:
                    break
        photos = [r for r in photos if r.width >= 40 and r.height >= 30 and r.get_area() >= 2500
                  and r.get_area() < 0.6 * b.get_area()]
        if not photos:
            return 0
        dpi = int(max(72, min(300, fond["width"] / max(1.0, b.width) * 72)))
        rendus = []
        for r in photos:
            px = page.get_pixmap(clip=r, dpi=dpi, alpha=False)   # le texte de l'OCR est invisible : seule l'image
            o = io.BytesIO()
            Image.frombytes("RGB", (px.width, px.height), px.samples).save(o, "JPEG", quality=90)
            rendus.append((fitz.Rect(r), o.getvalue()))
        for r in photos:                               # le fond blanchi sous chaque photo
            page.add_redact_annot(r, fill=(1, 1, 1))
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS, graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                              text=fitz.PDF_REDACT_TEXT_NONE)
        for r in photos:                               # lectures parasites dans la photo (pas le nom ecrit au-dessus)
            dedans = fitz.Rect(r.x0 + 8, r.y0 + 8, r.x1 - 8, r.y1 - 8)
            if not dedans.is_empty:
                page.add_redact_annot(dedans)
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                              text=fitz.PDF_REDACT_TEXT_REMOVE)
        for r, jpg in rendus:
            page.insert_image(r, stream=jpg, keep_proportion=False)
        return len(rendus)
    except Exception:                                  # noqa: BLE001 - la page reconnue reste bonne sans cela
        return 0


def assembler(analyse, sortie, alleger=False, progression=None):
    """Ecrit le PDF reconnu. Page qui n'est pas un scan (texte dessine, bureautique, page mixte) : gardee telle quelle,
    avec le texte invisible. Scan en couleur : image d'origine gardee. Scan en noir et gris : redresse et nettoye, en
    nuances de gris (fidele) ; alleger=True : en noir et blanc pur (G4, tres leger, comme un fax)."""
    d = analyse["doc"]
    out = fitz.open()
    rapport = []
    n = len(analyse["pages"])
    for k, pg in enumerate(analyse["pages"]):
        if progression:                                # page par page : « Arreter » est entendu a chaque page
            progression(k, n, "page")
        if pg["garder"]:
            out.insert_pdf(d, from_page=pg["num"], to_page=pg["num"])
            rapport.append((pg["num"] + 1, 0.0, None))
            continue
        if pg.get("couleur") or not pg.get("scan", True):  # page gardee : son image ou ses dessins restent
            out.insert_pdf(d, from_page=pg["num"], to_page=pg["num"])
            poser_couche_texte(out[-1], pg["mots"], pg["dpi"], effacer=False)
            if not pg.get("mixte"):                    # pas une page qui avait deja son texte (bureautique)
                separer_photos(out[-1])
        elif pg.get("gris") and not alleger:
            page = page_gris(out, pg["gris"], *pg["taille"])
            poser_couche_texte(page, pg["mots"], pg["dpi"], effacer=False)
            separer_photos(page)
        else:
            page = page_scan(out, pg["tif"], *pg["taille"])
            poser_couche_texte(page, pg["mots"], pg["dpi"], effacer=False)
        rapport.append((pg["num"] + 1, pg["angle"], pg["dpi"]))
    out.set_metadata({"producer": "PhilPDF", "title": os.path.basename(analyse["entree"])})
    # seulement les lettres utilisees : fichier leger. Uniquement quand toutes les pages sont des scans refaits : avec
    # des pages gardees (notice, bureautique), le document emporte ses propres polices, parfois tres nombreuses, et la
    # reduction pouvait durer sans fin ; la police du texte invisible n'y est alors qu'une fois (environ 200 Ko).
    if all(pg.get("scan", True) and not pg["garder"] and not pg.get("couleur") for pg in analyse["pages"]):
        if progression:
            progression(n, n, "polices")
        try:
            out.subset_fonts()
        except Exception:
            pass
    if progression:
        progression(n, n, "ecriture")
    out.save(sortie, garbage=3, deflate=True)
    return rapport


def traiter(entree, sortie, dpi_source=None, progression=None, apprentissage=None, alleger=False):
    """Reconnait le texte des pages scannees ; les pages qui ont deja du texte restent telles quelles.
    Les mots personnels et les corrections apprises sont utilises. Renvoie [(page, angle, dpi ou None)]."""
    return assembler(analyser(entree, progression, apprentissage), sortie, alleger)


# ------------------------------------------------------------------ comparaison avec une autre lecture (IA)
def _norm(t):
    return t.strip().strip(".,;:!?()[]«»\"'“”").lower()


def differences(mots, texte_ia):
    """Compare les mots de Tesseract a la transcription de l'IA : [{"i1", "i2", "tesseract", "ia"}]
    (indices dans mots ; i1 == i2 : mots vus par l'IA seulement, ignores)."""
    import difflib
    jetons = texte_ia.split()
    sm = difflib.SequenceMatcher(None, [_norm(m["texte"]) for m in mots], [_norm(j) for j in jetons], autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or i1 == i2:
            continue
        if (i2 - i1) > 6 or (j2 - j1) > 8:             # passage illisible d'un cote : on ne propose pas
            continue
        out.append({"i1": i1, "i2": i2, "tesseract": " ".join(m["texte"] for m in mots[i1:i2]),
                    "ia": " ".join(jetons[j1:j2])})
    return out


def zone_mots(mots, i1, i2, marge=6):
    ms = mots[i1:i2]
    return (min(m["x"] for m in ms) - marge, min(m["y"] for m in ms) - marge,
            max(m["x"] + m["l"] for m in ms) + marge, max(m["y"] + m["h"] for m in ms) + marge)


def remplacer_mots(mots, i1, i2, texte):
    """Met texte a la place des mots i1..i2 (le premier recoit tout, les autres sont vides)."""
    for k in range(i1, i2):
        mots[k]["texte"] = texte if k == i1 else ""


def pages_sans_texte(doc):
    """Pages sans texte cherchable qui portent une image (scans, photos de documents) : la recherche n'y voit rien,
    la reconnaissance du texte est proposee."""
    out = []
    for p in doc:
        try:
            if not p.get_text("text").strip() and p.get_images(full=False):
                out.append(p.number)
        except Exception:                                         # noqa: BLE001
            pass
    return out
