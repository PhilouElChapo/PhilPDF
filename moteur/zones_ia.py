"""Retouche IA par zones : Gemini recoit la photo sans cadres et la meme avec les cadres numerotes, avec, pour chaque
cadre, ce qu'il faut faire « a l'endroit exact du cadre » (c'est ainsi qu'il place bien les choses). Son resultat
peut ensuite n'etre garde qu'a l'interieur des zones : le reste de l'image reste l'original au pixel pres."""
import numpy as np


def masque_zones(zones, forme):
    """Masque (0..1) des zones (listes de points en pixels de l'image), bord legerement elargi et adouci."""
    import cv2
    h, w = forme
    m = np.zeros((h, w), np.uint8)
    for pts in zones:
        if len(pts) >= 3:
            cv2.fillPoly(m, [np.array([[int(round(x)), int(round(y))] for x, y in pts], np.int32)], 255)
    k = max(3, int(min(h, w) * 0.01) | 1)
    m = cv2.dilate(m, np.ones((k, k), np.uint8))
    m = cv2.GaussianBlur(m, (k * 2 + 1, k * 2 + 1), 0)
    return m.astype(np.float32) / 255


def recoller_zones(origine, resultat, zones):
    """Image d'origine, avec le resultat de l'IA (meme taille) seulement dans les zones."""
    m = masque_zones(zones, origine.shape[:2])[:, :, None]
    out = origine.copy()
    out[:, :, :3] = np.clip(origine[:, :, :3].astype(np.float32) * (1 - m) + resultat[:, :, :3].astype(np.float32) * m,
                            0, 255).astype(np.uint8)
    return out


def change_hors_zones(origine, resultat, zones, seuil=60):
    """Vrai si l'IA a pose quelque chose de net HORS des zones (a cote, ou qui deborde) : ce serait ecarte par
    « Ne rien changer hors des zones ». Les petites differences de rendu partout (Gemini redessine toute l'image) et
    les bords fins decales ne comptent pas."""
    import cv2
    h, w = origine.shape[:2]
    d = np.abs(origine[:, :, :3].astype(np.int16) - resultat[:, :, :3].astype(np.int16)).max(axis=2) > seuil
    d = cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    dedans = masque_zones(zones, (h, w)) > 0.02
    hors = d & ~dedans
    return hors.sum() > max(0.002 * h * w, 0.25 * max(1, (d & dedans).sum()))
