"""Effacer une zone de la page : le contenu couvert (texte, images, dessins) disparait du fichier, puis la zone est
remplie selon le choix :
- « fond » : la couleur du fond autour du rectangle (mediane d'un liseré pris juste a l'exterieur) ;
- « blanc » : rien (zone blanche) ;
- « couleur » : une couleur choisie ;
- « reconstituer » : le fond refait a partir des pixels voisins (degrade, papier jauni, photo, scan).
Meme fonctionnement sous Android (Moteur.effacerZone)."""
import io

import numpy as np
import pymupdf as fitz

MODES = ("fond", "blanc", "couleur", "reconstituer")


def _rendu(page, zone, max_px=2_000_000):
    zone = fitz.Rect(zone) & page.rect
    z = min(4.0, max(1.0, (max_px / max(1.0, zone.width * zone.height)) ** 0.5))
    pix = page.get_pixmap(matrix=fitz.Matrix(z, z), clip=zone, alpha=False, colorspace=fitz.csRGB)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).copy()
    return img, zone, z


def couleur_du_fond(page, r):
    """Couleur (r, g, b entre 0 et 1) du fond juste autour du rectangle : mediane d'un liseré exterieur."""
    m = 5
    img, zone, z = _rendu(page, fitz.Rect(r) + (-m, -m, m, m), 400_000)
    h, w = img.shape[:2]
    x0 = int(round((r.x0 - zone.x0) * z)); y0 = int(round((r.y0 - zone.y0) * z))
    x1 = int(round((r.x1 - zone.x0) * z)); y1 = int(round((r.y1 - zone.y0) * z))
    masque = np.ones((h, w), bool)
    masque[max(0, y0 - 1):min(h, y1 + 1), max(0, x0 - 1):min(w, x1 + 1)] = False   # l'interieur ne compte pas
    px = img[masque]
    if not len(px):
        return (1, 1, 1)
    med = np.median(px, axis=0)
    return tuple(float(c) / 255 for c in med)


def coons(img, x0, y0, x1, y1, bord=3):
    """Remplit img[y0:y1, x0:x1] a partir des quatre bords exterieurs (carreau de Coons) : degrades et fonds
    reguliers sont prolonges sans cassure. Meme calcul sous Android."""
    h, w = img.shape[:2]
    f = img.astype(np.float32)
    def ligne(ya, yb):
        ya, yb = max(0, ya), min(h, yb)
        return f[ya:yb, x0:x1].mean(axis=0) if yb > ya else None
    def colonne(xa, xb):
        xa, xb = max(0, xa), min(w, xb)
        return f[y0:y1, xa:xb].mean(axis=1) if xb > xa else None
    T, B = ligne(y0 - bord, y0), ligne(y1, y1 + bord)
    L, R = colonne(x0 - bord, x0), colonne(x1, x1 + bord)
    T = T if T is not None else B
    B = B if B is not None else T
    L = L if L is not None else R
    R = R if R is not None else L
    if T is None and L is None:
        return
    if T is None:
        T = B = np.repeat(L.mean(axis=0, keepdims=True), x1 - x0, axis=0)
    if L is None:
        L = R = np.repeat(T.mean(axis=0, keepdims=True), y1 - y0, axis=0)
    hh, ww = y1 - y0, x1 - x0
    u = np.linspace(0, 1, ww, dtype=np.float32)[None, :, None]
    v = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]
    TL, TR, BL, BR = (T[0] + L[0]) / 2, (T[-1] + R[0]) / 2, (B[0] + L[-1]) / 2, (B[-1] + R[-1]) / 2
    c = ((1 - v) * T[None] + v * B[None] + (1 - u) * L[:, None] + u * R[:, None]
         - ((1 - u) * (1 - v) * TL + u * (1 - v) * TR + (1 - u) * v * BL + u * v * BR))
    img[y0:y1, x0:x1] = np.clip(c, 0, 255).astype(np.uint8)


def fond_reconstitue(page, r):
    """Image PNG du fond refait dans le rectangle a partir des pixels autour."""
    import cv2
    m = 6.0
    img, zone, z = _rendu(page, fitz.Rect(r) + (-m, -m, m, m))
    h, w = img.shape[:2]
    x0 = max(0, int((r.x0 - zone.x0) * z)); y0 = max(0, int((r.y0 - zone.y0) * z))
    x1 = min(w, int(np.ceil((r.x1 - zone.x0) * z))); y1 = min(h, int(np.ceil((r.y1 - zone.y0) * z)))
    coons(img, x0, y0, x1, y1)
    ok, png = cv2.imencode(".png", cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_RGB2BGR))
    return png.tobytes() if ok else None


def effacer_zone(page, r, remplissage="fond", couleur=None):
    """Efface pour de vrai ce que couvre r, puis remplit selon « remplissage ». Renvoie le mode applique."""
    r = fitz.Rect(r) & page.rect
    if r.is_empty or r.width < 1 or r.height < 1:
        return None
    remplissage = remplissage if remplissage in MODES else "fond"
    png = None
    fill = False
    if remplissage == "reconstituer":
        try:
            png = fond_reconstitue(page, r + (-0.5, -0.5, 0.5, 0.5))
        except Exception:                                         # noqa: BLE001
            png = None
        if png is None:
            remplissage = "fond"
    if remplissage == "fond":
        fill = couleur_du_fond(page, r)
        if all(c > 0.985 for c in fill):            # fond blanc : rien a peindre
            fill = False
    elif remplissage == "couleur" and couleur:
        fill = tuple(couleur)
    page.add_redact_annot(r, fill=False)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS,
                          graphics=getattr(fitz, "PDF_REDACT_LINE_ART_REMOVE_IF_COVERED", 1))
    # le remplissage deborde d'un demi-point : pas de liseré blanc au bord (pixels d'image coupes)
    large = (r + (-0.5, -0.5, 0.5, 0.5)) & page.rect
    if png:
        page.insert_image(large, stream=png, overlay=True)
    elif fill:
        page.draw_rect(large, color=None, fill=fill, overlay=True)
    return remplissage
