"""Supprimer les informations masquees d'un PDF avant de l'envoyer : ce que l'on ne voit pas a l'ecran mais que le
fichier transporte (auteur et logiciel, pieces jointes, scripts, commentaires, texte invisible, donnees privees
d'autres logiciels, vignettes). `analyser` dit ce qu'il y a ; `nettoyer` retire ce que l'utilisateur a coche.
Les anciennes versions du contenu disparaissent d'elles-memes : PhilPDF reecrit toujours le fichier en entier.
"""
import pymupdf as fitz

# cle -> (libelle, coche par defaut, mise en garde eventuelle)
ELEMENTS = {
    "metadonnees": ("Propriétés du document (auteur, logiciel, titre, dates)", True, ""),
    "pieces_jointes": ("Pièces jointes", True, ""),
    "scripts": ("Scripts (JavaScript) et actions automatiques", True,
                "les calculs automatiques des formulaires en font partie"),
    "commentaires": ("Commentaires, notes et annotations", True, "surlignages et tampons compris"),
    "texte_invisible": ("Texte invisible", True, "le texte reconnu par OCR d'un scan en fait partie : la recherche "
                        "dans le document ne marchera plus"),
    "donnees_privees": ("Données privées d'autres logiciels (Illustrator, Photoshop...)", True, ""),
    "vignettes": ("Vignettes de pages enregistrées", True, ""),
    "liens": ("Liens (sites, pages)", False, ""),
    "signets": ("Signets", False, ""),
}

INFO = {"title": "Titre", "author": "Auteur", "subject": "Objet", "keywords": "Mots-clefs",
        "creator": "Application d'origine", "producer": "Producteur PDF", "creationDate": "Créé le",
        "modDate": "Modifié le"}


def _valeur(k, v):
    if k in ("creationDate", "modDate"):
        from .metadonnees import lire_date
        d = lire_date(v)
        if d:
            return d.strftime("%d/%m/%Y %H:%M")
    return v


def _annots_commentaires(page):
    return [a for a in page.annots() if a.type[0] not in (fitz.PDF_ANNOT_LINK, fitz.PDF_ANNOT_WIDGET)]


def _invisibles(page):
    n = 0
    try:
        for s in page.get_texttrace():
            if s.get("type") == 3:
                n += sum(1 for c in s["chars"] if c[0] > 32)
    except Exception:                                          # noqa: BLE001
        pass
    return n


def _a_cle(doc, x, cle):
    try:
        return doc.xref_get_key(x, cle)[0] not in ("null", "none", None)
    except Exception:                                          # noqa: BLE001
        return False


def analyser(doc):
    """{cle: {"nb": nombre, "detail": [textes courts]}} pour chaque element present (absent = rien de ce genre)."""
    out = {}
    md = doc.metadata or {}
    vus = [f"{INFO[k]} : {_valeur(k, md[k])}" for k in INFO if md.get(k)]
    if vus or doc.get_xml_metadata():
        out["metadonnees"] = {"nb": len(vus) + (1 if doc.get_xml_metadata() else 0),
                              "detail": vus + (["XMP"] if doc.get_xml_metadata() else [])}
    noms = list(doc.embfile_names())
    jointes_annot = [a for p in doc for a in p.annots() if a.type[0] == fitz.PDF_ANNOT_FILE_ATTACHMENT]
    if noms or jointes_annot:
        out["pieces_jointes"] = {"nb": len(noms) + len(jointes_annot),
                                 "detail": noms + [(a.file_info or {}).get("filename", "?") for a in jointes_annot]}
    cat = doc.pdf_catalog()
    # scripts : toute action JavaScript, ou qu'elle soit (ouverture, champs et leurs calculs, liens, pages)
    js = 0
    for x in range(1, doc.xref_length()):
        try:
            o = doc.xref_object(x, compressed=True)
        except Exception:                                      # noqa: BLE001
            continue
        if "/JavaScript" in o.replace(" ", "") or "/JS" in o.replace(" ", ""):
            js += 1
    if js:
        out["scripts"] = {"nb": js, "detail": []}
    com = sum(len(_annots_commentaires(p)) for p in doc)
    if com:
        out["commentaires"] = {"nb": com, "detail": []}
    inv = {i + 1: _invisibles(p) for i, p in enumerate(doc)}
    pages_inv = [n for n, c in inv.items() if c]
    if pages_inv:
        out["texte_invisible"] = {"nb": sum(inv.values()), "detail": [f"Pages : {', '.join(map(str, pages_inv[:12]))}"
                                                                     + ("…" if len(pages_inv) > 12 else "")]}
    privees = sum(1 for p in doc if _a_cle(doc, p.xref, "PieceInfo")) + (1 if _a_cle(doc, cat, "PieceInfo") else 0)
    if privees:
        out["donnees_privees"] = {"nb": privees, "detail": []}
    vign = sum(1 for p in doc if _a_cle(doc, p.xref, "Thumb"))
    if vign:
        out["vignettes"] = {"nb": vign, "detail": []}
    liens = sum(1 for p in doc for a in p.annot_xrefs() if a[1] == fitz.PDF_ANNOT_LINK)
    if liens:
        out["liens"] = {"nb": liens, "detail": []}
    toc = doc.get_toc()
    if toc:
        out["signets"] = {"nb": len(toc), "detail": []}
    return out


def nettoyer(doc, choix):
    """Retire les elements dont la cle est dans `choix`. Renvoie la liste des libelles traites."""
    choix = set(choix)
    fait = []
    if "commentaires" in choix:
        for p in doc:
            for a in _annots_commentaires(p):
                if a.type[0] != fitz.PDF_ANNOT_FILE_ATTACHMENT or "pieces_jointes" in choix:
                    p.delete_annot(a)
    doc.scrub(attached_files="pieces_jointes" in choix, clean_pages=False,
              embedded_files="pieces_jointes" in choix, hidden_text="texte_invisible" in choix,
              javascript="scripts" in choix, metadata="metadonnees" in choix, redactions=False,
              remove_links="liens" in choix, reset_fields=False, reset_responses="commentaires" in choix,
              thumbnails="vignettes" in choix, xml_metadata="metadonnees" in choix)
    if "scripts" in choix:
        # ce que scrub laisse (actions vides des champs, OpenAction) : actions automatiques (AA) et actions
        # JavaScript (A, OpenAction) retirees partout
        for x in range(1, doc.xref_length()):
            try:
                if not doc.xref_is_stream(x) and doc.xref_object(x, compressed=True).startswith("<<"):
                    if _a_cle(doc, x, "AA"):
                        doc.xref_set_key(x, "AA", "null")
                    for cle in ("A", "OpenAction"):
                        if _a_cle(doc, x, cle) and "JavaScript" in doc.xref_get_key(x, cle)[1]:
                            doc.xref_set_key(x, cle, "null")
            except Exception:                                  # noqa: BLE001
                pass
    if "donnees_privees" in choix:
        for x in [doc.pdf_catalog()] + [p.xref for p in doc]:
            if _a_cle(doc, x, "PieceInfo"):
                doc.xref_set_key(x, "PieceInfo", "null")
    if "signets" in choix:
        doc.set_toc([])
    for c in ELEMENTS:
        if c in choix:
            fait.append(ELEMENTS[c][0])
    return fait
