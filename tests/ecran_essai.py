"""Ecran virtuel de bureau (1920 x 1080) pour les essais « offscreen » : l'ecran par defaut fait 800 x 800, et
PhilPDF garde sa fenetre dans l'ecran. A importer avant de creer la QApplication. Les essais de petit ecran
reglent leur propre taille."""
import os
import tempfile

# pas sous Windows : le chemin « C:\... » contient deux-points, que Qt prend pour un separateur d'options (la
# plateforme ne se charge plus) ; les essais Windows passent avec l'ecran par defaut
if os.environ.get("QT_QPA_PLATFORM", "") == "offscreen" and os.name != "nt":
    _cfg = os.path.join(tempfile.gettempdir(), "philpdf_ecran_essai.json")
    with open(_cfg, "w") as _f:
        _f.write('{"synchronousWindowSystemEvents": false, "windowFrameMargins": false, '
                 '"screens": [{"name": "essai", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96}]}')
    os.environ["QT_QPA_PLATFORM"] = "offscreen:configfile=" + _cfg
