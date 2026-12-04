"""Session partagee entre machines (doctrine validee le 22/10/2026).

Le Drive ne sert que de BOITE AUX LETTRES : il contient <Drive>/PhilPDF/session.json, la liste
des fichiers ouverts sur chaque machine. Les PDF eux-memes ne sont jamais copies.

Chaque machine a un ALIAS ("Pharmacie", "Maison"...) et declare ses RACINES (dossiers ou sont
ses documents : C:\\Users\\Phil, D:\\Documents, le NAS...). Pour chaque fichier, la session note :
chemin d'origine, chemin relatif au dossier utilisateur, racine d'origine et chemin relatif a
elle, nom, taille, empreinte, page affichee, machine et date.

Reprise sur une autre machine, en cascade :
  0. correspondance de dossiers deja apprise entre ces deux machines ;
  1. le chemin exact ;
  2. le meme chemin transpose sur le dossier utilisateur de cette machine ;
  3. le meme chemin relatif sous chacune des racines declarees ici ;
  4. recherche par nom dans les racines, confirmee par l'empreinte ;
  5. recherche par empreinte (fichier renomme), plus longue, en arriere-plan ;
  6. sinon : "introuvable sur <alias> (ouvert sur <machine> le <date>)".
Toute correspondance trouvee est APPRISE (dossier source -> dossier ici) et partagee via le Drive :
la fois suivante, c'est immediat.
"""
import datetime, hashlib, json, os, subprocess, sys, time
from .langue import _

_HOTES = {}                        # \\NAS-xxx : joignable ? (verifie une fois, garde 5 minutes)


def joignable(chemin):
    """Faux tout de suite si le chemin est sur un NAS / PC du reseau qui ne repond pas (sinon Windows attend
    de longues secondes par fichier) ; vrai pour un chemin local."""
    c = (chemin or "").replace("/", "\\")
    if not c.startswith("\\\\"):
        return True
    hote = c[2:].split("\\", 1)[0].lower()
    if not hote:
        return True
    connu = _HOTES.get(hote)
    if connu and time.time() - connu[1] < 300:
        return connu[0]
    import socket
    ok = False
    try:
        with socket.create_connection((hote, 445), timeout=0.6):
            ok = True
    except OSError:
        ok = False
    _HOTES[hote] = (ok, time.time())
    return ok


def existe(chemin, fichier=False):
    """os.path.exists / isfile, sans attendre un NAS injoignable."""
    if not chemin or not joignable(chemin):
        return False
    return os.path.isfile(chemin) if fichier else os.path.exists(chemin)


def en_nuage(chemin):
    """Vrai pour un fichier OneDrive (ou autre nuage) « disponible en ligne uniquement » : le lire le
    telecharge. On ne l'ouvre donc pas pour une miniature ou une verification."""
    if sys.platform != "win32":
        return False
    try:
        a = os.stat(chemin).st_file_attributes
    except (OSError, AttributeError):
        return False
    return bool(a & (0x400000 | 0x40000 | 0x1000))     # RECALL_ON_DATA_ACCESS, RECALL_ON_OPEN, OFFLINE


LIMITE_FICHIERS = 30_000           # recherche rapide et silencieuse : quelques secondes au plus
DELAI_SILENCIEUX = 8               # secondes, verification au demarrage
IGNORES = {"AppData", "node_modules", "Windows", "Program Files", "Program Files (x86)", "ProgramData",
           "__pycache__", "System Volume Information", "Library", "snap"}
CONNUS = (("documents", _('Documents')), ("telechargements", _('Téléchargements')), ("bureau", _('Bureau')),
          ("nas", "NAS"), ("maison", _('Dossier utilisateur')))


def _dossier_windows(guid):
    """Dossier connu de Windows (suit les deplacements : Documents sur D:, sur OneDrive...)."""
    import ctypes
    from ctypes import wintypes
    class GUID(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]
    g = guid.strip("{}").split("-")
    v = GUID(int(g[0], 16), int(g[1], 16), int(g[2], 16),
             (ctypes.c_ubyte * 8)(*bytes.fromhex(g[3] + g[4])))
    p = ctypes.c_wchar_p()
    if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(v), 0, None, ctypes.byref(p)) != 0:
        return None
    r = p.value
    ctypes.windll.ole32.CoTaskMemFree(p)
    return r


def _dossier_linux(nom, defauts):
    """Dossier XDG (~/Documents, ~/Téléchargements...) : equivalent Linux des dossiers Windows."""
    try:
        r = subprocess.run(["xdg-user-dir", nom], capture_output=True, text=True, timeout=2).stdout.strip()
        if r and r != os.path.expanduser("~"):
            return r
    except (OSError, subprocess.SubprocessError):
        pass
    for d in defauts:
        p = os.path.join(os.path.expanduser("~"), d)
        if os.path.isdir(p):
            return p
    return None


_cache_connus = {}


def dossiers_connus(params=None):
    """{clef: chemin} des dossiers par defaut de CETTE machine. Les memes clefs designent l'equivalent
    sur chaque machine et chaque systeme : %USERPROFILE%\\Documents sous Windows = ~/Documents sous Linux."""
    if not _cache_connus:
        maison = os.path.expanduser("~")
        if sys.platform == "win32":
            for clef, guid in (("documents", "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}"),
                               ("telechargements", "{374DE290-123F-4565-9164-39C4925E467B}"),
                               ("bureau", "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}")):
                try:
                    _cache_connus[clef] = _dossier_windows(guid)
                except Exception:
                    _cache_connus[clef] = None
        else:
            _cache_connus["documents"] = _dossier_linux("DOCUMENTS", ["Documents"])
            _cache_connus["telechargements"] = _dossier_linux("DOWNLOAD", ["Téléchargements", "Downloads"])
            _cache_connus["bureau"] = _dossier_linux("DESKTOP", ["Bureau", "Desktop"])
        _cache_connus["maison"] = maison
    d = {k: v for k, v in _cache_connus.items() if v and os.path.isdir(v)}
    if params is not None and params.get("nas") and os.path.isdir(params["nas"]):
        d["nas"] = params["nas"]
    return d


JOURS_RECENTS = 30          # recents montres sur l'Accueil : 30 derniers jours,
NB_RECENTS = 30             # 30 fichiers au plus, tous postes confondus
_RESOLUS = {}               # (poste, chemin la-bas, empreinte) -> chemin ici (ou None) : recherche faite une fois


def _dossier_autre(chemin):
    """Dossier d'un chemin ecrit sur un autre systeme (C:\\... ou /home/...)."""
    i = max(chemin.rfind("\\"), chemin.rfind("/"))
    return chemin[:i] if i > 0 else ""


def retenir_trouve(machine, e, chemin):
    """Fichier d'un autre poste retrouve ici par une recherche plus longue (ou designe a la main)."""
    _RESOLUS[(machine, e.get("chemin"), e.get("empreinte"))] = chemin
    _memoriser(machine, e, chemin)


# Fichiers des autres postes deja retrouves ici, gardes d'un lancement a l'autre : au lancement suivant,
# un simple coup d'oeil a la taille et a la date suffit (rien n'est relu).
_CONNUS_DISQUE = None


def _fichier_resolus():
    from .config import dossier_donnees
    return os.path.join(dossier_donnees(), "recents_retrouves.json")


def _resolus_disque():
    global _CONNUS_DISQUE
    if _CONNUS_DISQUE is None:
        try:
            with open(_fichier_resolus(), encoding="utf-8") as f:
                _CONNUS_DISQUE = json.load(f)
        except (OSError, ValueError):
            _CONNUS_DISQUE = {}
    return _CONNUS_DISQUE


def _cle_disque(machine, e):
    return f"{machine}|{e.get('chemin') or ''}|{e.get('empreinte') or ''}"


def _memoriser(machine, e, chemin):
    d = _resolus_disque()
    try:
        st = os.stat(chemin) if chemin and not chemin.startswith("distant:") else None
    except OSError:
        st = None
    k = _cle_disque(machine, e)
    if st:
        d[k] = [chemin, st.st_size, st.st_mtime_ns]
    else:
        d.pop(k, None)
    if len(d) > 2000:                                  # garde les plus recents
        for x in list(d)[:len(d) - 2000]:
            d.pop(x, None)


def enregistrer_resolus():
    if _CONNUS_DISQUE is None:
        return
    try:
        t = _fichier_resolus() + ".tmp"
        with open(t, "w", encoding="utf-8") as f:
            json.dump(_CONNUS_DISQUE, f, ensure_ascii=False)
        os.replace(t, _fichier_resolus())
    except OSError:
        pass


def _deja_retrouve(machine, e):
    """Chemin ici deja confirme a un lancement precedent, si le fichier n'a pas change depuis."""
    x = _resolus_disque().get(_cle_disque(machine, e))
    if not x or not joignable(x[0]):
        return None
    try:
        st = os.stat(x[0])
    except OSError:
        return None
    return x[0] if (st.st_size, st.st_mtime_ns) == (x[1], x[2]) else None


def empreinte(chemin):
    """Empreinte rapide : taille + debut + fin du fichier (suffit a reconnaitre un PDF)."""
    try:
        t = os.path.getsize(chemin)
        h = hashlib.sha1(str(t).encode())
        with open(chemin, "rb") as f:
            h.update(f.read(65536))
            if t > 131072:
                f.seek(-65536, 2)
                h.update(f.read(65536))
        return h.hexdigest()
    except OSError:
        return None


def _norm(p):
    return os.path.normcase(os.path.normpath(p))


def _relatif(chemin, base):
    try:
        if base and _norm(chemin).startswith(_norm(base) + os.sep):
            return os.path.relpath(chemin, base)
    except ValueError:
        pass
    return None


def _decouper(rel):
    """Chemin relatif ecrit sous Windows ou Linux -> liste de morceaux."""
    return [x for x in rel.replace("\\", "/").split("/") if x]


class Session:
    def __init__(self, params, chemin_session, chemin_corresp):
        self.params = params
        self.chemin = chemin_session
        self.chemin_corresp = chemin_corresp

    # ------------------------------------------------------------ ou chercher sur cette machine
    def racines(self):
        """Dossiers par defaut (Documents, Telechargements, Bureau, NAS, dossier utilisateur) puis ceux
        ajoutes en mode avance ; les plus precis d'abord, sans doublon."""
        r = []
        for x in [v for k, v in dossiers_connus(self.params).items() if k != "maison"] + \
                 [x for x in self.params.get("racines", []) if x and os.path.isdir(x)] + [os.path.expanduser("~")]:
            if not any(_norm(x) == _norm(y) for y in r):
                r.append(x)
        return r

    # ------------------------------------------------------------ lecture / ecriture
    def lire(self, avec_appareils=True):
        try:
            with open(self.chemin, encoding="utf-8") as f:
                d = json.load(f)
            # ancienne forme 0.1 : {machine: [chemins]}
            d = {m: (v if isinstance(v, dict) else {"maj": "", "fichiers": [{"chemin": c, "nom": os.path.basename(c)} for c in v]})
                 for m, v in d.items()}
        except (OSError, ValueError):
            d = {}
        if avec_appareils:
            # telephones et tablettes Android : chacun ecrit son fichier appareils/<id>.json (jamais session.json, que
            # les PC fusionnent) ; seuls les fichiers ouverts depuis un Drive y figurent (un PC peut les rouvrir)
            dossier = os.path.join(os.path.dirname(self.chemin), "appareils")
            try:
                noms = sorted(os.listdir(dossier))
            except OSError:
                noms = []
            for n in noms:
                if not n.endswith(".json"):
                    continue
                try:
                    with open(os.path.join(dossier, n), encoding="utf-8") as f:
                        x = json.load(f)
                except (OSError, ValueError):
                    continue
                for m, v in (x.items() if isinstance(x, dict) else []):
                    if isinstance(v, dict) and m not in d:
                        d[m] = v
        return d

    def ma_date(self):
        return self.lire().get(self.params["machine"], {}).get("maj", "")

    def ecrire(self, ouverts):
        """ouverts = [(chemin, page, zoom[, distant])] des documents ouverts ici. Pour un fichier ouvert
        depuis un NAS, un FTP ou un Drive, `distant` = {"cle", "chemin", "lieu"} : l'autre poste le
        rouvrira directement la-bas s'il a le meme compte."""
        maison = os.path.expanduser("~")
        connus = dossiers_connus(self.params)
        fichiers = []
        for ligne in ouverts:
            chemin, page, zoom = ligne[:3]
            dist = ligne[3] if len(ligne) > 3 else None
            if not chemin or not existe(chemin):
                continue
            e = self._decrire(chemin, maison, connus)
            e.update(page=page, zoom=zoom)
            if dist:
                e["distant"] = {"cle": dist.get("cle"), "chemin": dist.get("chemin"), "lieu": dist.get("lieu")}
                e["nom"] = os.path.basename(dist.get("chemin") or chemin)
            fichiers.append(e)
        # recents de ce poste (30 jours, 30 fichiers) : ils apparaissent aussi sur vos autres postes
        recents = []
        dates = self.params.get("recents_dates") or {}
        limite = (datetime.datetime.now() - datetime.timedelta(days=JOURS_RECENTS)).isoformat(timespec="minutes")
        for p in self.params.get("recents", []):
            q = dates.get(p, "")
            if len(recents) >= NB_RECENTS or (q and q < limite) or not existe(p, fichier=True):
                continue
            e = self._decrire(p, maison, connus)
            e["date"] = q
            dist = (self.params.get("recents_distants") or {}).get(p)
            if dist:                                      # copie d'un fichier d'un Drive : l'autre poste l'y rouvre
                e["distant"] = {"cle": dist.get("cle"), "chemin": dist.get("chemin"), "lieu": dist.get("lieu")}
                e["nom"] = os.path.basename(dist.get("chemin") or p)
            recents.append(e)
        d = self.lire(avec_appareils=False)
        nouveau = {"maison": maison, "systeme": sys.platform, "fichiers": fichiers, "recents": recents}
        avant = d.get(self.params["machine"]) or {}
        if avant and {k: v for k, v in avant.items() if k != "maj"} == nouveau:
            return                     # rien n'a change : le fichier n'est pas reecrit (sinon renvoye a chaque minute)
        d[self.params["machine"]] = dict(maj=datetime.datetime.now().isoformat(timespec="minutes"), **nouveau)
        try:
            with open(self.chemin, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
        except OSError:
            pass

    def _decrire(self, chemin, maison, connus):
        """Ce qu'il faut pour retrouver un fichier sur un autre poste (jamais le fichier lui-meme)."""
        e = {"chemin": chemin, "nom": os.path.basename(chemin), "taille": os.path.getsize(chemin),
             "modifie": int(os.path.getmtime(chemin)),
             "empreinte": empreinte(chemin), "relatif_maison": _relatif(chemin, maison)}
        # dossier par defaut le plus precis qui le contient (Documents plutot que dossier utilisateur)
        for clef, base in sorted(connus.items(), key=lambda kv: -len(kv[1])):
            rel = _relatif(chemin, base)
            if rel:
                e["connu"], e["relatif_connu"] = clef, rel
                break
        for r in self.params.get("racines", []):
            rel = _relatif(chemin, r)
            if rel:
                e["racine"], e["relatif_racine"] = r, rel
                break
        return e

    def recents_communs(self, jours=None, n=None, rapide=False):
        """Recents en une liste : d'abord ceux de CE poste (dans leur ordre), puis ceux de vos autres postes, plus bas.
        Un fichier d'un autre poste retrouve parmi les recents d'ici n'est pas repete : la ligne d'ici le signale
        (« aussi sur Bureau »). Ceux des autres postes retrouves sur ce PC sont utilisables ; les autres sont grises.
        [{chemin (ici, ou None), nom, dossier, date, poste, ouvert_sur, aussi_sur, autre_poste, machine, e}].
        Recherche instantanee seulement (pas de parcours du disque).
        rapide : les recents de ce poste seulement, sans toucher au reseau (affichage immediat)."""
        jours, n = jours or JOURS_RECENTS, n or NB_RECENTS
        moi = self.params.get("machine", "")
        limite = (datetime.datetime.now() - datetime.timedelta(days=jours)).isoformat(timespec="minutes")
        dates = self.params.get("recents_dates") or {}
        ici_l, autres, par_chemin = [], [], {}
        for i, p in enumerate(self.params.get("recents", [])):
            q = dates.get(p) or ""
            if q and q < limite:
                continue
            k = _norm(p)
            if k in par_chemin:                           # meme fichier ecrit deux fois (C:/ et C:\)
                continue
            ici_ok = (os.path.exists(p) if not p.replace("/", "\\").startswith("\\\\") else True) if rapide else existe(p)
            l = {"chemin": p if ici_ok else None, "chemin_origine": p, "nom": os.path.basename(p),
                 "dossier": os.path.normpath(os.path.dirname(p)), "date": q or "", "rang": i, "poste": moi,
                 "ouvert_sur": [], "aussi_sur": [], "chemins_autres": {}, "autre_poste": False, "machine": moi, "e": None,
                 "introuvable_ici": not ici_ok}
            par_chemin[k] = l
            ici_l.append(l)
            if len(ici_l) >= n:
                break
        vus_autres = {}
        for m, v in ({} if rapide else self.lire()).items():
            if m == moi or not isinstance(v, dict):
                continue
            ouverts = {(f.get("empreinte"), f.get("nom")) for f in v.get("fichiers", [])}
            entrees = [dict(f, date=f.get("date") or "") for f in v.get("recents", [])]
            for f in v.get("fichiers", []):             # ouverts la-bas, a la date de sa session
                if not any((x.get("empreinte"), x.get("nom")) == (f.get("empreinte"), f.get("nom")) for x in entrees):
                    entrees.append(dict(f, date=v.get("maj", "")))
            for e in entrees:
                if e["date"] and e["date"] < limite:
                    continue
                ouvert = (e.get("empreinte"), e.get("nom")) in ouverts
                cle = (m, e.get("chemin"), e.get("empreinte"))
                if cle not in _RESOLUS:
                    deja = _deja_retrouve(m, e)
                    _RESOLUS[cle] = deja or self.retrouver_direct(m, e)[0]
                    if not deja:
                        _memoriser(m, e, _RESOLUS[cle])
                trouve = _RESOLUS[cle]
                k = _norm(trouve) if trouve else None
                if k and k in par_chemin:                 # deja dans les recents d'ici : signale a cote
                    x = par_chemin[k]
                    if m not in x["aussi_sur"]:
                        x["aussi_sur"].append(m)
                    x.setdefault("chemins_autres", {})[m] = e.get("chemin") or ""
                    if ouvert and m not in x["ouvert_sur"]:
                        x["ouvert_sur"].append(m)
                    continue
                kk = k or ("?", e.get("empreinte") or "", e.get("nom") or "")
                date = e["date"] if not ouvert else max(e["date"], v.get("maj", ""))
                if kk in vus_autres:                      # vu sur deux autres postes : une ligne
                    x = vus_autres[kk]
                    if m not in x["aussi_sur"] and m != x["poste"]:
                        x["aussi_sur"].append(m)
                        x.setdefault("chemins_autres", {})[m] = e.get("chemin") or ""
                    if ouvert and m not in x["ouvert_sur"]:
                        x["ouvert_sur"].append(m)
                    continue
                l = {"chemin": trouve, "chemin_origine": e.get("chemin"), "nom": e.get("nom") or "?",
                     "dossier": _dossier_distant(e, trouve) if e.get("distant") else
                                os.path.normpath(os.path.dirname(trouve)) if trouve else _dossier_autre(e.get("chemin") or ""),
                     "date": date, "rang": 999, "poste": m, "ouvert_sur": [m] if ouvert else [], "aussi_sur": [],
                     "chemins_autres": {},
                     "autre_poste": True, "machine": m, "e": e, "introuvable_ici": not trouve}
                vus_autres[kk] = l
                autres.append(l)
        # autres postes : retrouves ici d'abord, puis les introuvables (grises), chacun du plus recent au plus ancien
        autres.sort(key=lambda l: l["date"] or "", reverse=True)
        autres = autres[:n]
        # trois sections : trouves sur ce poste, trouves venant des autres postes, puis tous les introuvables
        for l in ici_l + autres:
            l["section"] = "introuvable" if not l["chemin"] else ("autres" if l["autre_poste"] else "ici")
        rang = {"ici": 0, "autres": 1, "introuvable": 2}
        if not rapide:
            enregistrer_resolus()
        return sorted(ici_l + autres, key=lambda l: rang[l["section"]])     # tri stable : l'ordre de chacun reste

    def autres_machines(self):
        """[(machine, date, nb_fichiers)] des autres machines, la plus recente d'abord."""
        out = [(m, v.get("maj", ""), len(v.get("fichiers", []))) for m, v in self.lire().items()
               if m != self.params["machine"] and v.get("fichiers")]
        return sorted(out, key=lambda x: x[1], reverse=True)

    def discordance(self, ouverts=()):
        """Autre machine dont la session est plus recente que la notre ET differente de ce qui est ouvert
        ici. Renvoie (machine, date, fichiers) ou None."""
        autres = self.autres_machines()
        if not autres:
            return None
        m, date, _x = autres[0]
        if date <= self.ma_date():
            return None
        fichiers = self.lire()[m]["fichiers"]
        ici = {empreinte(c) for c in ouverts if c}
        if fichiers and all(e.get("empreinte") in ici for e in fichiers):
            return None
        return m, date, fichiers

    # ------------------------------------------------------------ correspondances apprises
    def _corresp(self):
        try:
            with open(self.chemin_corresp, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _ecrire_corresp(self, c):
        try:
            with open(self.chemin_corresp, "w", encoding="utf-8") as f:
                json.dump(c, f, ensure_ascii=False, indent=1)
        except OSError:
            pass

    def apprendre(self, machine, dossier_source, dossier_ici):
        c = self._corresp()
        c.setdefault(f"{machine} -> {self.params['machine']}", {})[dossier_source.replace("\\", "/")] = dossier_ici
        self._ecrire_corresp(c)

    def correspondances(self):
        """[(machine_source, dossier_source, dossier_ici)] apprises pour cette machine."""
        out = []
        for cle, d in self._corresp().items():
            src, _x, ici = cle.partition(" -> ")
            if ici == self.params["machine"]:
                out += [(src, a, b) for a, b in d.items()]
        return sorted(out)

    def oublier(self, machine, dossier_source):
        c = self._corresp()
        c.get(f"{machine} -> {self.params['machine']}", {}).pop(dossier_source, None)
        self._ecrire_corresp(c)

    # ------------------------------------------------------------ recherche
    def _confirme(self, chemin, e):
        if not existe(chemin, fichier=True):
            return False
        if e.get("taille") is not None and os.path.getsize(chemin) != e["taille"]:
            return False
        if e.get("modifie") is not None and abs(int(os.path.getmtime(chemin)) - e["modifie"]) <= 2:
            return True                               # meme nom, meme taille, meme date : c'est lui (rien n'est relu)
        if en_nuage(chemin):                          # en ligne seulement : ne pas le telecharger pour verifier
            return True
        return not e.get("empreinte") or empreinte(chemin) == e["empreinte"]

    def retrouver_direct(self, machine, e):
        """Etapes sans parcours de disque (instantanees). Renvoie (chemin, comment) ou (None, None)."""
        # 0. fichier d'un NAS, d'un FTP ou d'un Drive : meme compte ici -> on le rouvre la-bas
        dist = e.get("distant")
        if dist:
            from .distant import cle_compte, libelle
            comptes = self.params.get("comptes", [])
            c = next((c for c in comptes if cle_compte(c) == dist.get("cle")), None)
            genre = (dist.get("cle") or "").split("|")[0]
            if c is None and genre:
                # telephone Android : il ne connait que le genre du Drive (et son e-mail dans « lieu ») ; un seul
                # compte de ce genre ici, ou celui dont l'adresse figure dans « lieu »
                memes = [x for x in comptes if x.get("type") == genre]
                lieu = (dist.get("lieu") or "").lower()
                c = next((x for x in memes if x.get("utilisateur") and x["utilisateur"].lower() in lieu), None) or \
                    (memes[0] if len(memes) == 1 else None)
            if c:
                # le meme fichier deja sur ce poste : il s'ouvre par le fichier du poste
                parts = [x for x in (dist.get("chemin") or "").split("/") if x]
                cands = []
                if c.get("type") == "gdrive" and self.params.get("drive") and os.path.isdir(self.params["drive"]):
                    cands.append((os.path.join(self.params["drive"], *parts), _("Google Drive de ce PC")))
                try:
                    from . import miroir
                    cs = miroir.compte_drive(self.params)
                    if cs and cs.get("id") == c.get("id") and parts[:1] == ["PhilPDF"]:
                        cands.append((os.path.join(miroir.dossier_miroir(cs), *parts), _("copie synchronisée de ce PC")))
                except Exception:                     # noqa: BLE001
                    pass
                for cand, comment in cands:
                    if parts and self._confirme(cand, e):
                        return cand, comment
                return f"distant:{c['id']}:{dist['chemin']}", _("sur {lieu}", lieu=libelle(c))
            return None, None
        src = e["chemin"].replace("\\", "/")
        # 1. correspondance apprise (le dossier lui-meme ou un dossier parent)
        appris = self._corresp().get(f"{machine} -> {self.params['machine']}", {})
        for d_src, d_ici in sorted(appris.items(), key=lambda x: -len(x[0])):
            if src.lower().startswith(d_src.lower().rstrip("/") + "/"):
                cand = os.path.join(d_ici, *_decouper(src[len(d_src.rstrip("/")) + 1:]))
                if self._confirme(cand, e):
                    return cand, _("dossier déjà appris")
        # 2. chemin exact
        if self._confirme(e["chemin"], e):
            return e["chemin"], _("même emplacement")
        # 3. meme dossier par defaut ici (Documents, Telechargements, NAS... meme d'un systeme a l'autre)
        connus = dossiers_connus(self.params)
        if e.get("connu") in connus:
            cand = os.path.join(connus[e["connu"]], *_decouper(e["relatif_connu"]))
            if self._confirme(cand, e):
                return cand, _("{dossier} de ce PC", dossier=dict(CONNUS).get(e["connu"], e["connu"]))
        # 4. dossier utilisateur transpose (C:\Users\A -> C:\Users\B ou /home/b)
        if e.get("relatif_maison"):
            cand = os.path.join(os.path.expanduser("~"), *_decouper(e["relatif_maison"]))
            if self._confirme(cand, e):
                return cand, _("dossier utilisateur de ce PC")
        # 5. emplacements ajoutes en mode avance
        if e.get("relatif_racine"):
            for r in self.params.get("racines", []):
                cand = os.path.join(r, *_decouper(e["relatif_racine"]))
                if self._confirme(cand, e):
                    return cand, _("sous {dossier}", dossier=r)
        return None, None

    def retrouver_tous(self, machine, fichiers, arret=lambda: False, delai=None, progression=None):
        """Toute la cascade pour une liste de fichiers. Les etapes directes d'abord, puis UN SEUL
        parcours des dossiers pour tous les fichiers manquants : par le nom (confirme par l'empreinte),
        sinon par la taille puis l'empreinte (fichier renomme). Limite : LIMITE_FICHIERS et `delai`.
        Renvoie [(chemin ou None, comment)] dans l'ordre des fichiers."""
        res = [self.retrouver_direct(machine, e) for e in fichiers]
        manquants = [i for i, (c, _x) in enumerate(res) if not c]
        self.doublons = {}                     # i -> [chemins] quand le meme fichier est a plusieurs endroits ici
        if progression:
            for i, (c, cm) in enumerate(res):
                progression(i, c, cm or "")
        if not manquants:
            return res
        par_nom, par_taille = {}, {}
        for i in manquants:
            par_nom.setdefault(fichiers[i]["nom"].lower(), []).append(i)
            if fichiers[i].get("taille") is not None and fichiers[i].get("empreinte"):
                par_taille.setdefault(fichiers[i]["taille"], []).append(i)
        debut, n, vus = time.monotonic(), 0, set()
        complet = True
        for r in self.racines():
            for base, dossiers, noms in os.walk(r):
                nb = _norm(base)
                if nb in vus:
                    dossiers[:] = []
                    continue
                vus.add(nb)
                dossiers[:] = [d for d in dossiers if not d.startswith((".", "$", "~")) and d not in IGNORES]
                for f in noms:
                    n += 1
                    fl = f.lower()
                    if fl in par_nom:
                        p = os.path.join(base, f)
                        for i in list(par_nom[fl]):
                            if self._confirme(p, fichiers[i]):
                                self.doublons.setdefault(i, [])
                                if _norm(p) not in {_norm(x) for x in self.doublons[i]}:
                                    self.doublons[i].append(p)
                                if not res[i][0]:
                                    res[i] = (p, _("retrouvé par son nom"))
                                    progression and progression(i, p, res[i][1])
                    if par_taille and fl.endswith(".pdf"):
                        p = os.path.join(base, f)
                        try:
                            t = os.path.getsize(p)
                        except OSError:
                            continue
                        for i in par_taille.get(t, []):
                            if not res[i][0] and empreinte(p) == fichiers[i]["empreinte"]:
                                res[i] = (p, _("renommé, retrouvé par son contenu"))
                                progression and progression(i, p, res[i][1])
                tout = all(res[i][0] for i in manquants)
                if tout and time.monotonic() - debut > 2:
                    break                               # tout est trouve ; on a continue 2 s pour reperer les doublons
                if arret() or n > LIMITE_FICHIERS or (delai and time.monotonic() - debut > delai):
                    complet = tout
                    break
            if not complet or (all(res[i][0] for i in manquants) and time.monotonic() - debut > 2):
                break
        for i in manquants:
            if not res[i][0]:
                res[i] = (None, _("introuvable") if complet else _("introuvable (recherche limitée)"))
                progression and progression(i, None, res[i][1])
        self.doublons = {i: v for i, v in self.doublons.items() if len(v) > 1}
        for i, v in self.doublons.items():
            res[i] = (res[i][0], _("trouvé à {n} endroits : choisissez lequel", n=len(v)))
        return res

    def apprendre_depuis(self, machine, e, trouve):
        """Retient dossier source -> dossier trouve, et aussi la racine commune : si
        C:/Users/A/Documents/Ordo est en fait /home/b/Documents/Ordo, on apprend aussi
        C:/Users/A -> /home/b, qui servira pour tous les autres fichiers de A."""
        if trouve.startswith("distant:") or e.get("distant"):
            return
        src = e["chemin"].replace("\\", "/")
        d_src = src.rsplit("/", 1)[0]
        d_ici = os.path.dirname(trouve)
        if _norm(d_src) == _norm(d_ici):
            return
        self.apprendre(machine, d_src, d_ici)
        a, b = _decouper(d_src), _decouper(d_ici.replace("\\", "/"))
        k = 0
        while k < min(len(a), len(b)) - 1 and a[-1 - k].lower() == b[-1 - k].lower():
            k += 1
        if k:
            pa, pb = d_src, d_ici
            for _x in range(k):
                pa, pb = pa.rsplit("/", 1)[0], os.path.dirname(pb)
            if pa and pb and _norm(pa) != _norm(pb):
                self.apprendre(machine, pa, pb)


def _dossier_distant(e, trouve):
    """Ligne d'un fichier ouvert depuis un Drive sur un autre poste ou un telephone : ou il est, et si ce poste
    peut l'ouvrir (meme compte relie ici) ou non."""
    d = e.get("distant") or {}
    lieu = d.get("lieu") or (d.get("cle") or "").split("|")[0]
    dossier = posixpath_dirname(d.get("chemin") or "")
    if trouve:
        return _("{lieu} : {dossier}", lieu=lieu, dossier=dossier)
    return _("{lieu} : compte non relié sur ce poste (Préférences › Comptes)", lieu=lieu)


def posixpath_dirname(ch):
    return ch.rsplit("/", 1)[0] or "/" if "/" in ch else ""


def date_fr(iso):
    """'2026-10-22T18:12' -> '22/10 à 18h12' (avec l'annee si ce n'est pas l'annee en cours)."""
    try:
        d = datetime.datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return _('date inconnue')
    if d.year == datetime.date.today().year:
        return _("{jour:02d}/{mois:02d} à {heure}h{minute:02d}", jour=d.day, mois=d.month, heure=d.hour, minute=d.minute)
    return _("{jour:02d}/{mois:02d}/{annee} à {heure}h{minute:02d}", jour=d.day, mois=d.month, annee=d.year,
             heure=d.hour, minute=d.minute)


def nb_fichiers(n):
    return _("{n} fichier", n=n) if n <= 1 else _("{n} fichiers", n=n)


def session_de(params):
    """Session rangee sur le Drive (ou en local si aucun Drive n'est indique)."""
    p = params.chemin_session()
    return Session(params, p, os.path.join(os.path.dirname(p), "correspondances.json"))
