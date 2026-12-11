"""Retouche IA par zones : chaque zone entouree part seule chez Gemini, decoupee avec un peu d'image autour (pour le
contexte et l'echelle), puis le resultat n'est recolle QUE dans le contour trace, avec un bord adouci. Ce qui est
ajoute (« un lutin dans cette zone ») tombe donc forcement dans la zone, et le reste de l'image ne bouge pas d'un
pixel. Envoyer l'image entiere avec un plan des zones laissait Gemini poser l'objet ou bon lui semblait."""
import numpy as np


def cadre_zone(points, w, h, marge=0.35, mini=64):
    """Rectangle (x0, y0, x1, y1) a envoyer : la zone et une marge autour (au moins « mini » pixels de cote)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    mx = max((x1 - x0) * marge, (mini - (x1 - x0)) / 2, 8)
    my = max((y1 - y0) * marge, (mini - (y1 - y0)) / 2, 8)
    return (max(0, int(x0 - mx)), max(0, int(y0 - my)), min(w, int(np.ceil(x1 + mx))), min(h, int(np.ceil(y1 + my))))


def masque_zone(points, cadre, forme, adoucir=True):
    """Masque (0..1) de la zone dans le rectangle decoupe, bord legerement elargi et adouci."""
    import cv2
    x0, y0 = cadre[0], cadre[1]
    hh, ww = forme
    m = np.zeros((hh, ww), np.uint8)
    pts = np.array([[int(round(p[0] - x0)), int(round(p[1] - y0))] for p in points], np.int32)
    cv2.fillPoly(m, [pts], 255)
    if adoucir:
        k = max(3, int(min(hh, ww) * 0.02) | 1)
        m = cv2.dilate(m, np.ones((k, k), np.uint8))
        m = cv2.GaussianBlur(m, (k * 2 + 1, k * 2 + 1), 0)
    return m.astype(np.float32) / 255


def contour_sur(img, points, cadre, couleur=(229, 57, 53)):
    """Le morceau decoupe avec le contour de la zone dessine (deuxieme image envoyee : ou agir)."""
    import cv2
    x0, y0 = cadre[0], cadre[1]
    out = np.ascontiguousarray(img.copy())
    pts = np.array([[int(round(p[0] - x0)), int(round(p[1] - y0))] for p in points], np.int32)
    ep = max(2, int(max(out.shape[:2]) / 200))
    cv2.polylines(out, [pts], True, (*couleur, 255), ep, cv2.LINE_AA)
    return out


def recoller(base, morceau, cadre, points):
    """Recolle le resultat de Gemini (morceau RGBA, toute taille) dans « base », a l'interieur du contour seulement."""
    import cv2
    x0, y0, x1, y1 = cadre
    w, h = x1 - x0, y1 - y0
    if morceau.shape[:2] != (h, w):
        morceau = cv2.resize(morceau, (w, h), interpolation=cv2.INTER_AREA if morceau.shape[1] > w else cv2.INTER_CUBIC)
    m = masque_zone(points, cadre, (h, w))[:, :, None]
    out = base.copy()
    zone = out[y0:y1, x0:x1, :3].astype(np.float32)
    out[y0:y1, x0:x1, :3] = np.clip(zone * (1 - m) + morceau[:, :, :3].astype(np.float32) * m, 0, 255).astype(np.uint8)
    return out
