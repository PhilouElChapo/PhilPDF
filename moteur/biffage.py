"""Biffer par recherche et par categorie : trouver dans tout le document un mot, une phrase, ou une categorie de
donnees personnelles (courriels, telephones, IBAN, cartes bancaires, numeros de securite sociale, dates), pour les
marquer avant le biffage definitif. Rien n'est efface ici : on renvoie les zones trouvees, l'utilisateur choisit.
"""
import re
import unicodedata

import pymupdf as fitz

# categorie -> (libelle, expression). Les expressions cherchent dans le texte de la page, ligne par ligne.
CATEGORIES = {
    "courriel": ("Adresses de courriel", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "telephone": ("Numéros de téléphone",
                  r"(?<![\w+])(?:(?:\+|00)33[\s.-]?[1-9]|0[1-9])(?:[\s.-]?\d{2}){4}(?!\d)"
                  r"|(?<![\w+])(?:\+|00)(?!33)\d{2,3}(?:[\s.-]?\d{1,4}){3,5}(?!\d)"),
    "iban": ("IBAN", r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?\b"),
    "carte": ("Cartes bancaires", r"(?<!\d)(?:\d{4}[\s-]?){3}\d{4}(?!\d)"),
    "secu": ("N° de sécurité sociale",
             r"(?<!\d)[12][\s.]?\d{2}[\s.]?(?:0[1-9]|1[0-2]|[2-9]\d)[\s.]?(?:\d{2}|2[AB])[\s.]?\d{3}[\s.]?\d{3}"
             r"(?:[\s.]?\d{2})?(?!\d)"),
    "date": ("Dates", r"(?<!\d)\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})(?!\d)"),
}


def _luhn(chiffres):
    s, double = 0, False
    for c in reversed(chiffres):
        d = int(c)
        if double:
            d = d * 2 - 9 if d > 4 else d * 2
        s += d
        double = not double
    return s % 10 == 0


def _iban_valide(t):
    t = t.replace(" ", "").upper()
    if not 15 <= len(t) <= 34:
        return False
    n = "".join(str(int(c, 36)) for c in t[4:] + t[:4])
    return int(n) % 97 == 1


def _valide(cat, t):
    if cat == "carte":
        return _luhn(re.sub(r"\D", "", t))
    if cat == "iban":
        return _iban_valide(t)
    return True


def _sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _lignes(page):
    """[(texte de la ligne, [(debut, fin, rect du caractere)])] ; une ligne = une ligne de texte de la page."""
    out = []
    for b in page.get_text("rawdict", flags=fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_PRESERVE_LIGATURES)["blocks"]:
        for l in b.get("lines", []):
            texte, cases = "", []
            for sp in l["spans"]:
                for ch in sp["chars"]:
                    cases.append(fitz.Rect(ch["bbox"]))
                    texte += ch["c"]
            if texte.strip():
                out.append((texte, cases))
    return out


def _zone(cases, a, b):
    r = fitz.Rect(cases[a])
    for c in cases[a + 1:b]:
        r |= c
    return r


def trouver(doc, texte="", categories=(), casse=False, accents=False, mots_entiers=False, pages=None):
    """Occurrences a biffer : [{"page", "rect", "texte", "categorie"}], dans l'ordre des pages.
    `texte` : mot ou phrase cherche (plusieurs, separes par des retours a la ligne) ; `categories` : cles de CATEGORIES.
    `casse` / `accents` : distinguer majuscules / accents ; `mots_entiers` : ne pas trouver « gest » dans « gestion »."""
    motifs = []
    for t in [x.strip() for x in (texte or "").splitlines() if x.strip()]:
        cle = t if accents else _sans_accents(t)
        m = re.escape(cle).replace(r"\ ", r"\s+")
        if mots_entiers:
            m = r"(?<!\w)" + m + r"(?!\w)"
        motifs.append(("texte", re.compile(m, 0 if casse else re.IGNORECASE)))
    for c in categories:
        if c in CATEGORIES:
            motifs.append((c, re.compile(CATEGORIES[c][1], re.IGNORECASE if c == "courriel" else 0)))
    if not motifs:
        return []
    out = []
    for n in (pages if pages is not None else range(len(doc))):
        vus = []
        for ligne, cases in _lignes(doc[n]):
            # la recherche sans accents doit garder les memes positions : on enleve l'accent lettre par lettre
            cible = ligne if accents else "".join(_sans_accents(c) or c for c in ligne)
            if len(cible) != len(ligne):
                cible = ligne
            for cat, rx in motifs:
                for m in rx.finditer(cible):
                    a, b = m.start(), m.end()
                    while a < b and ligne[a].isspace():
                        a += 1
                    while b > a and ligne[b - 1].isspace():
                        b -= 1
                    if b <= a or b > len(cases):
                        continue
                    t = ligne[a:b]
                    if not _valide(cat, t):
                        continue
                    r = _zone(cases, a, b)
                    if any(r.intersects(v) and abs((r & v).get_area() - r.get_area()) < 0.2 * r.get_area() for v in vus):
                        continue
                    vus.append(r)
                    out.append({"page": n, "rect": r, "texte": t, "categorie": cat})
    return out
