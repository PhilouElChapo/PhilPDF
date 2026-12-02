"""Lecture a voix haute : PhilPDF lit le document paragraphe par paragraphe, avec la voix du systeme (Windows :
voix SAPI installees ; Linux : speech-dispatcher ou espeak), et encadre sur la page le paragraphe lu. Tout se passe
sur l'ordinateur : aucun texte n'est envoye ailleurs."""
import re
import shutil
import subprocess
import sys

import pymupdf as fitz
from PySide6.QtCore import QObject, QTimer, Signal

VITESSES = {"lente": -3, "normale": 0, "rapide": 3}          # echelle SAPI (-10..10)


def blocs(doc, depuis_page=0, jusqu_a=None):
    """[(page, rect, texte)] dans l'ordre de lecture ; coupures de mots en fin de ligne recollees."""
    out = []
    for n in range(depuis_page, len(doc) if jusqu_a is None else jusqu_a):
        for b in doc[n].get_text("blocks", sort=True):
            if b[6] != 0:
                continue
            t = re.sub(r"(\w)-\n(\w)", r"\1\2", b[4])
            t = re.sub(r"\s+", " ", t).strip()
            if len(re.sub(r"\W", "", t)) >= 2:
                out.append((n, fitz.Rect(b[:4]), t))
    return out


class _VoixWindows:
    def __init__(self):
        import win32com.client as wc
        self.v = wc.Dispatch("SAPI.SpVoice")
        self._pause = False

    def voix(self):
        out = []
        tokens = self.v.GetVoices()
        for i in range(tokens.Count):
            t = tokens.Item(i)
            out.append((t.GetDescription(), i))
        return out

    def choisir(self, i):
        if i is not None:
            self.v.Voice = self.v.GetVoices().Item(i)

    def francaise(self):
        """Indice d'une voix francaise installee (Hortense, Julie, Paul...), sinon None."""
        tokens = self.v.GetVoices()
        for i in range(tokens.Count):
            try:
                if tokens.Item(i).GetAttribute("Language").lower().split(";")[0] in ("40c", "c0c", "80c", "100c"):
                    return i
            except Exception:                                  # noqa: BLE001
                pass
        return None

    def dire(self, texte, vitesse):
        self.v.Rate = vitesse
        if self._pause:
            self.v.Resume()
            self._pause = False
        self.v.Speak(texte, 1 | 2)                             # asynchrone, en coupant ce qui etait en cours

    def parle(self):
        return self.v.Status.RunningState == 2 or self._pause

    def pause(self):
        self.v.Pause()
        self._pause = True

    def reprendre(self):
        self.v.Resume()
        self._pause = False

    def arreter(self):
        if self._pause:
            self.v.Resume()
            self._pause = False
        self.v.Speak("", 1 | 2)


class _VoixCommande:
    """Linux : spd-say (speech-dispatcher) ou espeak-ng / espeak. Pause = arret, la reprise relit le paragraphe."""
    def __init__(self, prog):
        self.prog = prog
        self.p = None

    def voix(self):
        return []

    def choisir(self, i):
        pass

    def francaise(self):
        return None

    def dire(self, texte, vitesse):
        self.arreter()
        if self.prog == "spd-say":
            cmd = ["spd-say", "-w", "-l", "fr", "-r", str(vitesse * 20), texte]
        else:
            cmd = [self.prog, "-v", "fr", "-s", str(170 + vitesse * 25), texte]
        self.p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def parle(self):
        return self.p is not None and self.p.poll() is None

    def pause(self):
        self.arreter()

    def reprendre(self):
        pass

    def arreter(self):
        if self.p is not None and self.p.poll() is None:
            self.p.terminate()
            if self.prog == "spd-say":
                subprocess.run(["spd-say", "-S"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.p = None


def moteur_voix():
    """La voix du systeme, ou None (avec la raison) si aucune n'est disponible."""
    if sys.platform == "win32":
        try:
            return _VoixWindows(), ""
        except Exception as ex:                                # noqa: BLE001
            return None, str(ex)
    for prog in ("spd-say", "espeak-ng", "espeak"):
        if shutil.which(prog):
            return _VoixCommande(prog), ""
    return None, "speech-dispatcher (spd-say) ou espeak-ng"


class Lecteur(QObject):
    """Lit une liste de blocs l'un apres l'autre ; signale le bloc en cours (pour l'encadrer) et la fin."""
    bloc_change = Signal(int)
    fini = Signal()

    def __init__(self, voix, liste, vitesse=0):
        super().__init__()
        self.voix, self.liste, self.vitesse = voix, liste, vitesse
        self.i = -1
        self.en_pause = False
        self.t = QTimer(self)
        self.t.setInterval(150)
        self.t.timeout.connect(self._veiller)
        self._attente = 0

    def lancer(self, i=0):
        self.aller(i)
        self.t.start()

    def aller(self, i):
        if not 0 <= i < len(self.liste):
            self.arreter()
            self.fini.emit()
            return
        self.i = i
        self.en_pause = False
        self._attente = 3                                      # laisser la voix demarrer avant de surveiller
        self.voix.dire(self.liste[i][2], self.vitesse)
        self.bloc_change.emit(i)

    def _veiller(self):
        if self.en_pause:
            return
        if self._attente > 0:
            self._attente -= 1
            return
        if not self.voix.parle():
            self.aller(self.i + 1)

    def pause(self):
        if self.en_pause:
            self.en_pause = False
            if isinstance(self.voix, _VoixCommande):
                self.aller(self.i)                            # Linux : le paragraphe est relu depuis son debut
            else:
                self.voix.reprendre()
        else:
            self.en_pause = True
            self.voix.pause()

    def changer_vitesse(self, v):
        self.vitesse = v
        if self.i >= 0 and not self.en_pause:
            self.aller(self.i)

    def arreter(self):
        self.t.stop()
        try:
            self.voix.arreter()
        except Exception:                                      # noqa: BLE001
            pass
