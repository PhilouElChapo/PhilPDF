"""Retouche d'une image d'un PDF : niveaux, lumiere, couleurs, nettete, bruit, correction automatique,
baguette magique (selection par couleur) et effacement (rempli avec le fond ou rendu transparent).

Les images sont des tableaux numpy RGBA (uint8). Tout se fait sur le poste, rien n'est envoye.
"""
import io

import numpy as np
import pymupdf as fitz

REGLAGES = {"auto": False, "luminosite": 0, "contraste": 0, "noir": 0, "blanc": 255, "gamma": 100,
            "saturation": 0, "temperature": 0, "teinte": 0, "nettete": 0, "bruit": 0, "noir_blanc": False}


def depuis_pdf(doc, xref):
    """Image du PDF -> RGBA (masque de transparence compris)."""
    pix = fitz.Pixmap(doc, xref)
    info = doc.extract_image(xref)
    if pix.n - pix.alpha >= 4 or (pix.colorspace and pix.colorspace.n not in (1, 3)):
        pix = fitz.Pixmap(fitz.csRGB, pix)
    if pix.alpha:
        pix = fitz.Pixmap(pix, 0)
    if pix.n == 1:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].copy()
    alpha = np.full(rgb.shape[:2], 255, np.uint8)
    if info.get("smask"):
        m = fitz.Pixmap(doc, info["smask"])
        a = np.frombuffer(m.samples, dtype=np.uint8).reshape(m.height, m.width, m.n)[:, :, 0]
        if a.shape == alpha.shape:
            alpha = a.copy()
        else:
            import cv2
            alpha = cv2.resize(a, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)
    return np.dstack([rgb, alpha])


def vers_png(img):
    """RGBA -> octets PNG (transparence gardee seulement si elle sert)."""
    from PIL import Image
    if (img[:, :, 3] == 255).all():
        im = Image.fromarray(img[:, :, :3], "RGB")
    else:
        im = Image.fromarray(img, "RGBA")
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def vers_jpeg(img, qualite=90):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(img[:, :, :3], "RGB").save(b, "JPEG", quality=qualite)
    return b.getvalue()


def reduire(img, cote=900):
    """Copie reduite (apercu rapide pendant que l'on bouge les curseurs)."""
    import cv2
    h, w = img.shape[:2]
    k = cote / max(h, w)
    if k >= 1:
        return img.copy()
    return cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)


def _auto(rgb):
    """Correction automatique : niveaux etires (0,5 % de chaque cote) et balance des blancs (monde gris)."""
    out = rgb.astype(np.float32)
    for c in range(3):
        bas, haut = np.percentile(out[:, :, c], (0.5, 99.5))
        if haut - bas > 8:
            out[:, :, c] = (out[:, :, c] - bas) * 255.0 / (haut - bas)
    out = np.clip(out, 0, 255)
    moy = out.reshape(-1, 3).mean(axis=0)
    g = moy.mean()
    out = out * (g / np.maximum(moy, 1))[None, None, :] * 0.5 + out * 0.5
    return np.clip(out, 0, 255)


def appliquer(img, r):
    """Applique les reglages (voir REGLAGES) a une image RGBA ; renvoie une nouvelle image RGBA."""
    import cv2
    r = dict(REGLAGES, **(r or {}))
    rgb = img[:, :, :3].astype(np.float32)
    alpha = img[:, :, 3]
    if r["auto"]:
        rgb = _auto(rgb)
    if r["bruit"] > 0:                                   # reduction du bruit (avant la nettete)
        h = 3 + r["bruit"] / 100 * 15
        rgb = cv2.fastNlMeansDenoisingColored(np.clip(rgb, 0, 255).astype(np.uint8), None, h, h, 7, 21).astype(np.float32)
    # niveaux : point noir, point blanc, tons moyens (gamma)
    noir, blanc = float(r["noir"]), float(max(r["blanc"], r["noir"] + 1))
    rgb = np.clip((rgb - noir) / (blanc - noir), 0, 1)
    g = max(0.1, r["gamma"] / 100.0)
    rgb = np.power(rgb, 1.0 / g) * 255.0
    # lumiere et contraste
    if r["contraste"]:
        k = (100 + r["contraste"]) / 100.0
        rgb = (rgb - 128) * k + 128
    if r["luminosite"]:
        rgb = rgb + r["luminosite"] * 1.28
    # temperature : plus chaud = plus de rouge, moins de bleu
    if r["temperature"]:
        t = r["temperature"] * 0.6
        rgb[:, :, 0] += t
        rgb[:, :, 2] -= t
    rgb = np.clip(rgb, 0, 255)
    if r["saturation"] or r["teinte"]:
        hsv = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        if r["teinte"]:
            hsv[:, :, 0] = (hsv[:, :, 0] + r["teinte"] * 0.9) % 180
        if r["saturation"]:
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (100 + r["saturation"]) / 100.0, 0, 255)
        rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    if r["nettete"] > 0:                                 # masque flou : plus net
        flou = cv2.GaussianBlur(rgb, (0, 0), 1.2)
        rgb = np.clip(rgb + (rgb - flou) * (r["nettete"] / 40.0), 0, 255)
    elif r["nettete"] < 0:                               # flou
        s = -r["nettete"] / 100.0 * 8
        if s > 0.2:
            rgb = cv2.GaussianBlur(rgb, (0, 0), s)
    if r["noir_blanc"]:
        gris = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        rgb = np.dstack([gris] * 3).astype(np.float32)
    return np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha])


def baguette(img, x, y, tolerance=32, masque=None):
    """Zone de couleur voisine du point (x, y) (pixels de l'image), comme la baguette magique. Ajoutee au masque
    existant s'il y en a un. Renvoie un masque booleen."""
    import cv2
    h, w = img.shape[:2]
    x, y = int(min(max(x, 0), w - 1)), int(min(max(y, 0), h - 1))
    rgb = np.ascontiguousarray(img[:, :, :3])
    m = np.zeros((h + 2, w + 2), np.uint8)
    t = (int(tolerance),) * 3
    cv2.floodFill(rgb.copy(), m, (x, y), (0, 0, 0), t, t, cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE | (255 << 8) | 8)
    sel = m[1:-1, 1:-1] > 0
    return sel if masque is None else (masque | sel)


def _anneau(masque, largeur=6):
    """Pixels qui entourent la zone (a quelques pixels du bord) : ce qu'on voit « autour » de ce qu'on efface."""
    import cv2
    m = masque.astype(np.uint8)
    pres = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
    loin = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2 + largeur)
    return (loin > 0) & ~(pres > 0)


GRANDE_ZONE = 0.2        # part de l'image au-dela de laquelle « Effacer » ne reconstruit plus (remplit)


def effacer(img, masque, mode="fond"):
    """Efface la zone choisie : « fond » = remplie avec ce qui l'entoure, « transparent », « blanc ».
    « fond » regarde d'abord l'anneau de pixels autour de la zone :
    - surtout transparent (logo sur fond transparent) -> la zone devient transparente ;
    - d'une seule couleur (fond blanc, aplat de couleur) -> remplie de cette couleur, net, sans bavure ;
    - varie (photo, degrade) -> reconstruite a partir des bords (inpainting), transparence comprise.
    Les pixels transparents ne servent jamais de couleur : leur couleur cachee (souvent noire) faisait
    des trainees grises a cote des lettres gardees."""
    import cv2
    out = img.copy()
    if masque is None or not masque.any():
        return out
    if mode == "transparent":
        out[:, :, 3][masque] = 0
        return out
    if mode == "blanc":
        out[:, :, :3][masque] = 255
        out[:, :, 3][masque] = 255
        return out
    zone = cv2.dilate(masque.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0   # bords anti-crenelage
    if zone.mean() > GRANDE_ZONE:
        # grande zone (le fond blanc d'un scan choisi a la baguette) : on ne reconstruit pas toute l'image a partir des
        # lettres qui l'entourent (tres long, et tout devenait noir) ; la zone prend sa propre couleur dominante
        coul = np.median(img[:, :, :3][zone].reshape(-1, 3), axis=0).astype(np.uint8)
        out[:, :, :3][zone] = coul
        out[:, :, 3][zone] = 255
        return out
    anneau = _anneau(zone)
    if not anneau.any():
        anneau = ~zone
    alpha = img[:, :, 3]
    vus = alpha[anneau]
    if (vus < 128).mean() > 0.5:                          # autour : transparent
        out[:, :, 3][zone] = 0
        return out
    opaques = img[:, :, :3][anneau & (alpha >= 128)].astype(np.int32)
    med = np.median(opaques, axis=0)
    proches = (np.abs(opaques - med).max(axis=1) <= 24).mean() if len(opaques) else 0
    if proches >= 0.85:                                   # autour : une seule couleur
        out[:, :, :3][zone] = med.astype(np.uint8)
        out[:, :, 3][zone] = 255
        return out
    # autour : varie -> inpainting, seulement sur le rectangle qui entoure la zone (rapide meme sur un grand scan) ;
    # la couleur cachee des pixels transparents est neutralisee avant
    ys, xs = np.nonzero(zone)
    marge = 12
    y0, y1 = max(0, ys.min() - marge), min(img.shape[0], ys.max() + 1 + marge)
    x0, x1 = max(0, xs.min() - marge), min(img.shape[1], xs.max() + 1 + marge)
    rgb = np.ascontiguousarray(img[y0:y1, x0:x1, :3]).copy()
    a = np.ascontiguousarray(alpha[y0:y1, x0:x1])
    rgb[a < 128] = med.astype(np.uint8)
    z = zone[y0:y1, x0:x1]
    m = z.astype(np.uint8) * 255
    rayon = 5 if z.sum() < 4000 else 9
    out[y0:y1, x0:x1, :3] = cv2.inpaint(rgb, m, rayon, cv2.INPAINT_TELEA)
    out[y0:y1, x0:x1, 3] = np.where(z, cv2.inpaint(a, m, rayon, cv2.INPAINT_TELEA), a)
    return out


def remplacer_dans_pdf(doc, num_page, xref, img):
    """Remet l'image retouchee a la meme place (meme taille, meme angle) dans le PDF. PyMuPDF garde le numero de
    l'image (l'objet est reecrit sur place ; la copie de travail qu'il ajoute ne sert a rien) : on renvoie donc le
    meme numero. Le chercher par la position trompait : la copie, identique, a la meme « empreinte », et la retouche
    suivante (IA comprise) modifiait cette copie invisible ; la page gardait l'original."""
    page = doc[num_page]
    avant = {i[0] for i in page.get_images()}
    page.replace_image(xref, stream=vers_png(img))
    _retirer_copies(doc, doc[num_page], avant)
    return xref


def _retirer_copies(doc, page, avant):
    """Retire des ressources de la page les images ajoutees par replace_image (copies jamais dessinees) : sinon
    PyMuPDF, qui reconnait les images a leur contenu, prend la copie pour l'image de la page."""
    for i in page.get_images():
        if i[0] in avant or not i[7]:
            continue
        nom = i[7]
        t, v = doc.xref_get_key(page.xref, "Resources")
        if t == "xref":
            doc.xref_set_key(int(v.split()[0]), "XObject/" + nom, "null")
        else:
            doc.xref_set_key(page.xref, "Resources/XObject/" + nom, "null")
