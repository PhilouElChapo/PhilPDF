package io.github.philouelchapo.philpdf

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import com.artifex.mupdf.fitz.PDFAnnotation
import com.artifex.mupdf.fitz.Rect
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.math.BigDecimal

/** Assistant PhilPDF sur Android, comme sous Windows (app/assistant.py) : l'IA connait le mode d'emploi (menu Plus,
 *  outils du volet Modifier) ; elle explique et montre la ligne du menu, ou propose des actions d'une liste fermee que
 *  PhilPDF montre (pointilles violets) puis fait apres « Oui ». Les additions d'un releve sont faites par PhilPDF. */
object AssistantIa {
    val TYPES = setOf("surligner", "souligner", "barrer", "biffer", "note", "aller_page", "lire", "releve", "creer_document",
        "remplacer", "pivoter_pages", "supprimer_pages", "filigrane", "numeroter_pages", "mettre_en_forme", "lien",
        "ajouter_texte", "signet")
    /** Couleurs des LETTRES (mettre en forme, texte ajoute) : franches, pas les teintes pales du surlignage. */
    private val COULEURS_TEXTE = mapOf("rouge" to 0xD32F2F, "bleu" to 0x0F6CBD, "vert" to 0x2E7D32, "orange" to 0xE67E00,
        "violet" to 0x7B1FA2, "jaune" to 0xC9A000, "rose" to 0xC2185B, "noir" to 0x000000, "gris" to 0x666666, "blanc" to 0xFFFFFF)
    fun couleurTexte(c: String?): Int {
        val t = (c ?: "").trim().lowercase()
        if (Regex("#[0-9a-f]{6}").matches(t)) return t.substring(1).toInt(16)
        return COULEURS_TEXTE[t] ?: 0x1F1F1F
    }
    private val COULEURS = mapOf("jaune" to 0xFFE600, "vert" to 0x7EE36E, "bleu" to 0x6EC8FF, "rose" to 0xFF9DE0,
        "orange" to 0xFFA94D, "rouge" to 0xFF6B6B, "violet" to 0xC9A7FF, "gris" to 0xCFCFCF)

    /** Le menu Plus d'Android : rubrique (cle) -> titre, lignes. A garder en accord avec Lecteur.kt (ContenuVolet). */
    fun menuPlus(ctx: Context): List<Triple<String, String, List<String>>> = listOf(
        Triple("lire", ctx.getString(R.string.grp_lire), listOf(R.string.lecture_fluide, R.string.lv_menu, R.string.aller_page,
            R.string.signets, R.string.commentaires, R.string.ajuster).map { ctx.getString(it) }),
        Triple("ia", ctx.getString(R.string.grp_ia), listOf(R.string.ia_resumer, R.string.expl_menu,
            R.string.trad_menu, R.string.cls_menu, R.string.don_menu, R.string.rempl_menu, R.string.ia_reglages,
            R.string.sig_menu).map { ctx.getString(it) }),
        Triple("gestion", ctx.getString(R.string.grp_gestion), listOf(R.string.organiser_pages, R.string.sgn_menu,
            R.string.redresser_menu, R.string.fil_menu, R.string.net_menu, R.string.rb_menu, R.string.ocr_titre_menu,
            R.string.historique_menu).map { ctx.getString(it) }),
        Triple("fichier", ctx.getString(R.string.grp_fichier), listOf(R.string.enregistrer, R.string.partager, R.string.imprimer,
            R.string.as_menu, R.string.sig_verifier).map { ctx.getString(it) }),
    )

    fun manuel(ctx: Context): String = buildString {
        appendLine("# Barre du haut : retour, nom du document, ✦ (cet assistant), annuler, rétablir")
        appendLine("# Barre du bas : Pages, Rechercher, Modifier (outils d'annotation), Signer, Plus")
        appendLine("# Menu Plus (rubrique › ligne, exactes)")
        for ((cle, titre, lignes) in menuPlus(ctx)) for (l in lignes) appendLine("[$cle] $titre › $l")
        appendLine("# Volet Modifier : outils")
        appendLine(Outil.entries.filter { it != Outil.MAIN }.joinToString(" ; ") { ctx.getString(it.texte) })
        appendLine("La couleur du surlignage se choisit dans le volet Modifier, sous l'outil Surligner (pastilles) ; " +
            "appui long sur une annotation posée : la modifier (couleur, épaisseur) ou la supprimer.")
    }

    private const val CONSIGNES = """Tu es l'assistant intégré à PhilPDF pour Android. Tu parles à l'utilisateur dans sa langue
(LANGUE), simplement. Tu connais PhilPDF Android grâce au MODE D'EMPLOI ci-dessous : n'invente jamais un menu ou une fonction.
1. EXPLIQUER : réponds dans "reponse" avec des "etapes" ; une étape peut désigner une ligne EXACTE du menu Plus :
   {"texte": "...", "plus": ["<cle de rubrique entre crochets>", "<ligne exacte>"]} pour que PhilPDF la montre.
2. FAIRE : propose des "actions" UNIQUEMENT de cette liste (pages numérotées à partir de 1, "pages" facultatif) :
- {"type": "surligner"|"souligner"|"barrer", "textes": ["<texte exact>"], "paragraphe_contenant": "<mot>",
   "couleur": "jaune|vert|bleu|rose|orange|rouge|violet ou #rrggbb", "pages": [..]}
  (surligner/souligner/barrer posent une annotation PAR-DESSUS le texte, sans changer ses lettres)
- {"type": "mettre_en_forme", "textes": [...] ou "paragraphe_contenant": "<mot>", "couleur_texte": "<couleur>",
   "gras": true|false, "italique": true|false, "pages": [..]}  : change les LETTRES elles-mêmes (couleur, gras,
   italique), police d'origine gardée ; ne mets que les clefs demandées
- {"type": "remplacer", "ancien": "<texte exact>", "nouveau": "<texte>"}  (toutes les occurrences, police gardée)
- {"type": "lien", "textes": [...], "vers": "https://... | mailto:adresse | page:n"}
- {"type": "ajouter_texte", "page": n, "pres_de": "<texte exact>", "position": "dessous|dessus|droite", "texte": "...",
   "taille": 10, "couleur": "<couleur>"}
- {"type": "signet", "titre": "<titre>", "page": n}
- {"type": "biffer", "textes": [...], "categories": ["courriel","telephone","iban","carte","secu","date"]}
- {"type": "pivoter_pages", "pages": [..], "angle": 90 | 180 | 270}
- {"type": "supprimer_pages", "pages": [..]}
- {"type": "filigrane", "texte": "<texte>"}
- {"type": "numeroter_pages", "format": "Page {n} / {total}", "position": "bas_droite|bas_centre|haut_droite"}
- {"type": "note", "page": n, "pres_de": "<texte exact>", "texte": "<contenu>"}
- {"type": "aller_page", "page": n}
- {"type": "lire", "page": n}
- {"type": "releve", "titre": "...", "lignes": [{"groupe": "...", "categorie": "...", "libelle": "...",
   "montant": "<montant EXACT tel qu'écrit>", "page": n}]}  : ne calcule AUCUN total, PhilPDF additionne.
- {"type": "creer_document", "titre": "...", "contenu": "<Markdown>", "theme": "fiche|sobre|imprimable",
   "couleur": "<couleur d'accent, seulement si demandée>", "une_page": true|false, "avec_releve": true|false}
  : nouveau PDF mis en page et en couleur par PhilPDF (bandeau de titre, titres numérotés, tableaux zébrés).
  "fiche" par défaut (coloré, vivant) ; "sobre" ; "imprimable" (noir et blanc). une_page : true si l'utilisateur
  veut tout sur une page (PhilPDF réduit le texte et passe en deux colonnes). Dans le contenu (Markdown) :
  * pas de titre « # » au début (le titre est dans "titre") ; sections « ## 1. ... », sous-titres « ### » ;
  * listes, **gras**, tableaux | courts, SANS colonne vide ni colonne inutile ;
  * surlignage dans le document créé : « ==texte== » (jaune) ou « ==vert:texte== » (jaune, vert, bleu, rose,
    orange), pour faire ressortir les mots importants ;
  * encadrés : une ligne « > [!astuce] <titre facultatif> », « > [!attention] » ou « > [!retenir] », puis le texte
    sur les lignes suivantes commençant par « > » (listes « > - ... » possibles) ;
  * images reprises du document : « ![légende](page:17#2) » = figure 2 de la page 17 de la liste IMAGES DU
    DOCUMENT ; plusieurs images sur la même ligne = côte à côte (étapes 1, 2, 3) ; pour une page scannée sans
    figure repérée, zone en % de la page : « ![légende](page:5@10,20,60,50) » (gauche, haut, droite, bas).
    Ne mets une image que si elle aide vraiment à comprendre.
  avec_releve ajoute le tableau du relevé et les totaux calculés par PhilPDF (ne recopie pas de totaux).
Résumer, classer et réorganiser le contenu du document fait partie de ton travail (comme le Résumé IA) : fais-le
même si le document ne le présente pas ainsi. Si l'utilisateur demande un classement que le document ne donne pas
(par semaine, par mois, par an...), range ce que dit le document d'après ses propres mots (« après chaque lavage »,
« une fois par mois », « régulièrement ») ; si tu proposes un rythme qu'il ne précise pas, écris-le clairement comme
une suggestion (« suggestion : la notice ne le précise pas »). N'invente ni chiffre ni consigne absente du document.
Si une partie de la demande n'existe pas dans PhilPDF : "impossible" (ce qui manque) et "idee" (une phrase).
Réponds uniquement par un objet JSON :
{"reponse": "<Markdown court>", "etapes": [...], "actions": [...], "impossible": "", "idee": ""}

MODE D'EMPLOI
MANUEL

ÉTAT
ETAT"""

    fun consignes(ctx: Context, etat: EtatLecteur): String =
        CONSIGNES.replace("LANGUE", java.util.Locale.getDefault().displayLanguage).replace("MANUEL", manuel(ctx))
            .replace("ETAT", "Document : ${etat.doc.nom}, page affichée ${etat.page + 1}")

    fun couleur(c: String?): Int {
        val t = (c ?: "").trim().lowercase()
        if (Regex("#[0-9a-f]{6}").matches(t)) return t.substring(1).toInt(16)
        return COULEURS[t] ?: 0xFFE600
    }

    fun nombre(m: String?): BigDecimal? {
        var t = (m ?: "").replace("−", "-").replace(Regex("[^\\d,.\\-]"), "")
        t = if (t.contains(',')) t.replace(".", "").replace(",", ".") else if (t.count { it == '.' } > 1) t.replace(".", "") else t
        return t.toBigDecimalOrNull()
    }

    fun euros(v: BigDecimal): String {
        val s = String.format(java.util.Locale.FRANCE, "%,.2f", v)
        return s.replace(' ', ' ').replace(' ', ' ') + " €"
    }

    class LigneReleve(val groupe: String, val categorie: String, val libelle: String, val montant: BigDecimal, val page: Int?, val ok: Boolean)
    class Releve(val titre: String, val lignes: List<LigneReleve>) {
        val retenues get() = lignes.filter { it.ok }
        val categories get() = retenues.map { it.categorie }.distinct()
        val groupes get() = retenues.map { it.groupe }.distinct()
        fun total(g: String?, c: String): BigDecimal? = retenues.filter { (g == null || it.groupe == g) && it.categorie == c }
            .takeIf { it.isNotEmpty() }?.fold(BigDecimal.ZERO) { s, l -> s + l.montant }
        val nonVerifies get() = lignes.count { !it.ok }
    }

    /** Le montant tel qu'ecrit, espaces de milliers facultatifs, sans etre un morceau d'un autre nombre. */
    fun montantDans(texte: String, montant: String): Boolean {
        val c = montant.replace(Regex("[\\s  €]"), "")
        if (c.isEmpty()) return false
        val rx = Regex("(?<![\\d.,])" + c.map { Regex.escape(it.toString()) }.joinToString("[\\s  ]?") + "(?!\\d)")
        return rx.containsMatchIn(texte)
    }

    fun releve(a: JSONObject, textes: List<String>): Releve {
        val out = ArrayList<LigneReleve>()
        val l = a.optJSONArray("lignes") ?: JSONArray()
        for (i in 0 until l.length()) {
            val x = l.optJSONObject(i) ?: continue
            val brut = x.optString("montant")
            val v = nombre(brut) ?: continue
            var n = x.optInt("page", 0) - 1
            var ok = false
            for (k in if (n in textes.indices) listOf(n) else textes.indices.toList())
                if (montantDans(textes[k], brut)) { ok = true; n = k; break }
            out += LigneReleve(x.optString("groupe").ifBlank { "—" }, x.optString("categorie").ifBlank { "—" },
                x.optString("libelle"), v, if (n >= 0) n + 1 else null, ok)
        }
        return Releve(a.optString("titre").ifBlank { Textes.t(R.string.asi_releve) }, out)
    }

    fun releveMarkdown(r: Releve): String = buildString {
        val cats = r.categories
        appendLine("## ${r.titre}\n")
        appendLine("| ${Textes.t(R.string.asi_groupe)} | " + cats.joinToString(" | ") + " |")
        appendLine("|---|" + "---:|".repeat(cats.size))
        for (g in r.groupes) appendLine("| $g | " + cats.joinToString(" | ") { c -> r.total(g, c)?.let { euros(it) } ?: "—" } + " |")
        appendLine("| **${Textes.t(R.string.asi_total)}** | " + cats.joinToString(" | ") { c -> "**" + euros(r.total(null, c)!!) + "**" } + " |")
        appendLine()
        appendLine("*" + Textes.t(R.string.asi_totaux, r.retenues.size) + "*")
        val ec = r.lignes.filter { !it.ok }
        if (ec.isNotEmpty()) {
            appendLine("\n**" + Textes.t(R.string.asi_ecartes) + "**")
            ec.forEach { appendLine("- ${it.groupe} · ${it.categorie} · ${it.libelle} : ${euros(it.montant)}" + (it.page?.let { p -> " (page $p)" } ?: "")) }
        }
    }

    // Markdown -> PDF : FichePdf (themes, encadres, images du document, une page)
}

/** Une action proposee par l'IA, preparee (zones a montrer) avant tout changement. */
/** Cree le PDF d'une action creer_document dans dest : sert a l'apercu (avant « Oui ») et a la creation. */
suspend fun documentACreer(etat: EtatLecteur, b: JSONObject, actions: List<ActionAssistant>, dest: File): FichePdf.Infos {
    var md = b.optString("contenu")
    val r = actions.firstOrNull { it.type == "releve" }?.releve
    if (b.optBoolean("avec_releve") && r != null) md += "\n\n" + AssistantIa.releveMarkdown(r)
    val titre = b.optString("titre").ifBlank { "Document" }
    dest.parentFile?.mkdirs()
    val images = etat.doc.imagesDuMarkdown(md, true).second
    return kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
        FichePdf.creer(titre, md, images, b.optString("theme"), b.optString("couleur").ifBlank { null }, b.optBoolean("une_page"), dest)
    }
}

class ActionAssistant(val brut: JSONObject) {
    val type: String = brut.optString("type")
    var zones: List<Pair<Int, List<Rect>>> = emptyList()
    var erreur: String = ""
    var libelle: String = type
    var releve: AssistantIa.Releve? = null
    var cochee by mutableStateOf(true)
    var themeChoisi by mutableStateOf<String?>(null)          // creer_document : theme change dans le plan
    val faisable get() = erreur.isEmpty()
    /** Libelle affiche : le theme choisi dans le plan remplace celui de l'assistant. */
    val libelleAffiche: String get() {
        val t = themeChoisi ?: return libelle
        val avant = brut.optString("theme_ia").ifBlank { "fiche" }
        return libelle.replaceFirst(FichePdf.nomTheme(avant), FichePdf.nomTheme(t))
    }
}

private fun pagesDe(a: JSONObject, n: Int): List<Int> {
    val p = a.optJSONArray("pages") ?: return emptyList()
    return (0 until p.length()).map { p.optInt(it) - 1 }.filter { it in 0 until n }.distinct().sorted()
}

suspend fun preparerActions(etat: EtatLecteur, plan: JSONObject, nPages: Int): List<ActionAssistant> {
    val out = ArrayList<ActionAssistant>()
    val l = plan.optJSONArray("actions") ?: return out
    var textes: List<String>? = null
    for (i in 0 until l.length()) {
        val b = l.optJSONObject(i) ?: continue
        val a = ActionAssistant(b)
        val t = a.type
        if (t !in AssistantIa.TYPES) { a.erreur = Textes.t(R.string.asi_inconnue); a.libelle = t.ifBlank { "?" }; a.cochee = false; out += a; continue }
        when (t) {
            "surligner", "souligner", "barrer", "biffer" -> {
                val ps = pagesDe(b, nPages)
                val z = ArrayList<Pair<Int, List<Rect>>>()
                b.optString("paragraphe_contenant").takeIf { it.isNotBlank() }?.let { z += etat.doc.zonesParagraphe(it, ps) }
                b.optJSONArray("textes")?.let { arr -> for (k in 0 until arr.length()) z += etat.doc.zonesTexte(arr.optString(k), ps) }
                if (t == "biffer") b.optJSONArray("categories")?.let { arr ->
                    val cats = (0 until arr.length()).map { arr.optString(it) }
                    etat.doc.trouverABiffer("", cats, false, false, true).forEach { x -> z += x.page to listOf(x.rect) }
                }
                a.zones = z
                val n = z.sumOf { it.second.size }
                val quoi = b.optString("paragraphe_contenant").takeIf { it.isNotBlank() }?.let { Textes.t(R.string.asi_paragraphe, it) }
                    ?: (b.optJSONArray("textes")?.let { arr -> (0 until minOf(arr.length(), 4)).joinToString(", ") { "« ${arr.optString(it)} »" } } ?: "")
                val verbe = Textes.t(when (t) { "surligner" -> R.string.outil_surligner; "souligner" -> R.string.outil_souligner
                    "barrer" -> R.string.outil_barrer; else -> R.string.outil_biffer })
                a.libelle = Textes.t(R.string.asi_libelle_texte, verbe + (b.optString("couleur").takeIf { it.isNotBlank() && t != "biffer" }?.let { " ($it)" } ?: ""),
                    quoi, n, z.map { it.first }.distinct().size)
                if (n == 0) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
            }
            "note" -> {
                val p = b.optInt("page", 1) - 1
                a.libelle = Textes.t(R.string.asi_note, p + 1, b.optString("texte").take(80))
                if (p !in 0 until nPages) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
                else {
                    val pres = b.optString("pres_de")
                    val z = if (pres.isNotBlank()) etat.doc.zonesTexte(pres, listOf(p)) else emptyList()
                    a.zones = listOf(p to (z.firstOrNull()?.second?.take(1) ?: listOf(Rect(40f, 40f, 60f, 60f))))
                }
            }
            "remplacer" -> {
                val z = etat.doc.zonesTexte(b.optString("ancien"), emptyList())
                a.zones = z
                val n = z.sumOf { it.second.size }
                a.libelle = Textes.t(R.string.asi_remplacer, b.optString("ancien"), b.optString("nouveau"), n)
                if (n == 0) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
            }
            "mettre_en_forme", "lien" -> {
                val ps = pagesDe(b, nPages)
                val z = ArrayList<Pair<Int, List<Rect>>>()
                b.optString("paragraphe_contenant").takeIf { it.isNotBlank() }?.let { z += etat.doc.zonesParagraphe(it, ps) }
                b.optJSONArray("textes")?.let { arr -> for (k in 0 until arr.length()) z += etat.doc.zonesTexte(arr.optString(k), ps) }
                a.zones = z
                val n = z.sumOf { it.second.size }
                val quoi = b.optString("paragraphe_contenant").takeIf { it.isNotBlank() }?.let { Textes.t(R.string.asi_paragraphe, it) }
                    ?: (b.optJSONArray("textes")?.let { arr -> (0 until minOf(arr.length(), 4)).joinToString(", ") { "« ${arr.optString(it)} »" } } ?: "")
                if (a.type == "lien") {
                    a.libelle = Textes.t(R.string.asi_lien, b.optString("vers"), quoi, n)
                    if (b.optString("vers").isBlank()) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
                } else {
                    val effets = listOfNotNull(b.optString("couleur_texte").takeIf { it.isNotBlank() },
                        if (b.has("gras")) Textes.t(if (b.optBoolean("gras")) R.string.asi_gras else R.string.asi_sans_gras) else null,
                        if (b.has("italique")) Textes.t(if (b.optBoolean("italique")) R.string.asi_italique else R.string.asi_sans_italique) else null)
                    a.libelle = Textes.t(R.string.asi_forme, quoi, effets.joinToString(", ").ifBlank { "?" }, n)
                    if (effets.isEmpty()) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
                }
                if (n == 0) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
            }
            "ajouter_texte" -> {
                val p = b.optInt("page", 1) - 1
                a.libelle = Textes.t(R.string.asi_ecrire, b.optString("texte").take(60), p + 1)
                if (p !in 0 until nPages) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
                else {
                    val taille = b.optDouble("taille", 10.0).toFloat()
                    val pres = b.optString("pres_de")
                    val r = (if (pres.isNotBlank()) etat.doc.zonesTexte(pres, listOf(p)).firstOrNull()?.second?.firstOrNull() else null)
                    val cadre = when {
                        r == null -> Rect(50f, 50f, 300f, 50f + taille * 1.4f)
                        b.optString("position") == "dessus" -> Rect(r.x0, r.y0 - taille * 1.5f, r.x0 + 250f, r.y0 - 2f)
                        b.optString("position") == "droite" -> Rect(r.x1 + 6f, r.y0, r.x1 + 256f, r.y1)
                        else -> Rect(r.x0, r.y1 + 2f, r.x0 + 250f, r.y1 + taille * 1.5f)
                    }
                    a.zones = listOf(p to listOf(cadre))
                }
            }
            "signet" -> {
                a.libelle = Textes.t(R.string.asi_signet, b.optString("titre"), b.optInt("page", 1))
                if (b.optInt("page", 1) - 1 !in 0 until nPages) { a.erreur = Textes.t(R.string.asi_rien); a.cochee = false }
            }
            "pivoter_pages", "supprimer_pages" -> {
                val ps = pagesDe(b, nPages).ifEmpty { (0 until nPages).toList() }
                val l = ps.take(12).joinToString(", ") { "${it + 1}" } + if (ps.size > 12) "…" else ""
                a.libelle = if (a.type == "pivoter_pages") Textes.t(R.string.asi_pivoter, b.optInt("angle", 90), l) else Textes.t(R.string.asi_supprimer_pages, l)
                if (a.type == "supprimer_pages" && ps.size >= nPages) { a.erreur = Textes.t(R.string.asi_toutes_pages); a.cochee = false }
            }
            "filigrane" -> a.libelle = Textes.t(R.string.asi_filigrane, b.optString("texte"))
            "numeroter_pages" -> a.libelle = Textes.t(R.string.asi_numeroter, b.optString("format").ifBlank { "Page {n} / {total}" })
            "aller_page" -> a.libelle = Textes.t(R.string.asi_aller, b.optInt("page", 1))
            "lire" -> a.libelle = Textes.t(R.string.asi_lire, b.optInt("page", 1))
            "releve" -> {
                if (textes == null) textes = etat.doc.textesPages()
                val r = AssistantIa.releve(b, textes!!)
                a.releve = r
                a.libelle = Textes.t(R.string.asi_libelle_releve, r.titre, r.lignes.size) + " — " +
                    if (r.nonVerifies > 0) Textes.t(R.string.asi_ecartes_n, r.nonVerifies) else Textes.t(R.string.asi_tous)
            }
            "creer_document" -> {
                val (zones, _, manquantes) = etat.doc.imagesDuMarkdown(b.optString("contenu"), false)
                a.zones = zones.map { it.first to listOf(it.second) }
                val theme = b.optString("theme").let { if (it in FichePdf.THEMES) it else "fiche" }
                b.put("theme_ia", theme)
                val details = arrayListOf(FichePdf.nomTheme(theme))
                if (b.optBoolean("une_page")) details += Textes.t(R.string.fiche_une_page)
                if (zones.isNotEmpty()) details += Textes.t(R.string.fiche_images_reprises, zones.size)
                if (manquantes > 0) details += Textes.t(R.string.fiche_images_introuvables, manquantes)
                a.libelle = Textes.t(R.string.asi_creer, b.optString("titre").ifBlank { "Document" }) + " — " + details.joinToString(", ")
            }
        }
        out += a
    }
    return out
}

/** Fait les actions cochees ; renvoie [(libelle, message)]. Un document cree est ouvert (ouvrirFichier). */
suspend fun faireActions(ctx: Context, etat: EtatLecteur, actions: List<ActionAssistant>, portee: kotlinx.coroutines.CoroutineScope,
                         ouvrirFichier: (File) -> Unit): List<Pair<String, String>> {
    val out = ArrayList<Pair<String, String>>()
    for (a in actions) {
        val b = a.brut
        val m = try {
            when (a.type) {
                "surligner", "souligner", "barrer" -> {
                    val g = when (a.type) { "surligner" -> PDFAnnotation.TYPE_HIGHLIGHT; "souligner" -> PDFAnnotation.TYPE_UNDERLINE; else -> PDFAnnotation.TYPE_STRIKE_OUT }
                    val c = AssistantIa.couleur(b.optString("couleur").ifBlank { if (a.type == "surligner") "jaune" else if (a.type == "souligner") "bleu" else "rouge" })
                    val ok = etat.doc.annoterZones(g, a.zones, floatArrayOf(((c shr 16) and 255) / 255f, ((c shr 8) and 255) / 255f, (c and 255) / 255f), 1f)
                    if (ok) Textes.t(R.string.asi_endroits, a.zones.sumOf { it.second.size }) else Textes.t(R.string.asi_echec)
                }
                "biffer" -> if (etat.doc.biffer(a.zones.flatMap { (p, rs) -> rs.map { p to Rect(it.x0 - 0.5f, it.y0 - 0.5f, it.x1 + 0.5f, it.y1 + 0.5f) } }))
                    Textes.t(R.string.biffer_fait, a.zones.sumOf { it.second.size }) else Textes.t(R.string.asi_echec)
                "note" -> {
                    val (p, rs) = a.zones.first()
                    val r = rs.first()
                    if (etat.doc.note(p, com.artifex.mupdf.fitz.Point(r.x1 + 2f, r.y0), b.optString("texte"), floatArrayOf(1f, 0.85f, 0f)))
                        Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                }
                "mettre_en_forme" -> {
                    val n = etat.doc.mettreEnForme(a.zones, b.optString("couleur_texte").takeIf { it.isNotBlank() }?.let { AssistantIa.couleurTexte(it) },
                        if (b.has("gras")) b.optBoolean("gras") else null, if (b.has("italique")) b.optBoolean("italique") else null)
                    if (n > 0) Textes.t(R.string.asi_paragraphes, n) else Textes.t(R.string.asi_echec)
                }
                "lien" -> {
                    val v = b.optString("vers").trim()
                    val m = Regex("page\\s*:?\\s*(\\d+)", RegexOption.IGNORE_CASE).matchEntire(v)
                    val uri = when { m != null -> "#page=${m.groupValues[1]}"; Regex("^(https?|mailto):").containsMatchIn(v) -> v
                        v.contains("@") -> "mailto:$v"; else -> "https://$v" }
                    if (etat.doc.creerLiens(a.zones, uri)) Textes.t(R.string.asi_endroits, a.zones.sumOf { it.second.size }) else Textes.t(R.string.asi_echec)
                }
                "ajouter_texte" -> {
                    val (p, rs) = a.zones.first()
                    val c = AssistantIa.couleurTexte(b.optString("couleur").ifBlank { "#1f1f1f" })
                    if (etat.doc.ajouterTexte(p, com.artifex.mupdf.fitz.Point(rs[0].x0, rs[0].y0), b.optString("texte"),
                            b.optDouble("taille", 10.0).toFloat(), c)) Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                }
                "signet" -> {
                    val arbre = etat.doc.arbreSignets().toMutableList()
                    arbre += NoeudSignet(b.optString("titre").ifBlank { "?" }, "", b.optInt("page", 1) - 1, mutableListOf())
                    if (etat.doc.ecrireSignets(arbre, "Signet")) Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                }
                "remplacer" -> {
                    val n = etat.doc.remplacerTout(b.optString("ancien"), b.optString("nouveau"))
                    if (n > 0) Textes.t(R.string.asi_remplacements, n) else Textes.t(R.string.asi_echec)
                }
                "pivoter_pages" -> {
                    val ps = pagesDe(b, etat.doc.nombrePages()).ifEmpty { (0 until etat.doc.nombrePages()).toList() }
                    if (etat.doc.pivoter(ps, b.optInt("angle", 90))) Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                }
                "supprimer_pages" -> {
                    val ps = pagesDe(b, etat.doc.nombrePages())
                    if (ps.isNotEmpty() && etat.doc.supprimerPages(ps)) Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                }
                "filigrane" -> if (etat.doc.poserFiligrane((0 until etat.doc.nombrePages()).toList(),
                        ReglagesFiligrane(b.optString("texte").ifBlank { "COPIE" }, 0x999999, 0.25f, 45f))) Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                "numeroter_pages" -> {
                    val f = b.optString("format").ifBlank { "Page {n} / {total}" }.replace("{n}", "{page}").replace("{total}", "{pages}")
                    val pos = b.optString("position")
                    val align = when { pos.endsWith("gauche") -> 0; pos.endsWith("centre") -> 1; else -> 2 }
                    val r = if (pos.startsWith("haut")) ReglagesEntete(f, align, "", 1, 9f) else ReglagesEntete("", 1, f, align, 9f)
                    if (etat.doc.poserEntete(r)) Textes.t(R.string.asi_fait) else Textes.t(R.string.asi_echec)
                }
                "aller_page" -> { val p = (b.optInt("page", 1) - 1).coerceAtLeast(0); portee.launch { etat.liste.scrollToItem(p) }; Textes.t(R.string.asi_fait) }
                "lire" -> { val p = (b.optInt("page", 1) - 1).coerceAtLeast(0); lireAVoixHaute(ctx, etat, portee, p); Textes.t(R.string.asi_fait) }
                "releve" -> Textes.t(R.string.asi_totaux_faits)
                "creer_document" -> {
                    val titre = b.optString("titre").ifBlank { "Document" }
                    val dest = File(ctx.cacheDir, "ouverts/assistant/" + titre.replace(Regex("[\\\\/:*?\"<>|]+"), " ").trim().take(80) + ".pdf")
                    val infos = documentACreer(etat, b, actions, dest)
                    ouvrirFichier(dest)
                    Textes.t(R.string.asi_document_cree) +
                        if (b.optBoolean("une_page") && !infos.unePageOk) " — " + Textes.t(R.string.fiche_trop_long) else ""
                }
                else -> Textes.t(R.string.asi_inconnue)
            }
        } catch (e: Exception) { Journal.ecrire("assistant", "${a.type} : $e"); Textes.t(R.string.asi_echec) + " ($e)" }
        out += a.libelle to m
    }
    Journal.ecrire("assistant", out.joinToString(" ; ") { "${it.first} : ${it.second}" })
    return out
}

// ================================================================ ecran
class MessageAssistant(val deVous: Boolean, val texte: String)

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AssistantUi(etat: EtatLecteur, nPages: Int, ouvrirFichier: (File) -> Unit, fermer: () -> Unit) {
    val ctx = LocalContext.current
    val portee = rememberCoroutineScope()
    val messages = etat.assistantMessages
    var question by remember { mutableStateOf("") }
    var attente by remember { mutableStateOf(false) }
    var etapes by remember { mutableStateOf<List<JSONObject>>(emptyList()) }
    var actions by remember { mutableStateOf<List<ActionAssistant>>(emptyList()) }
    var idee by remember { mutableStateOf("") }
    var derniere by remember { mutableStateOf("") }
    var recettes by remember { mutableStateOf(Recettes.local(ctx).recettes) }
    LaunchedEffect(Unit) { recettes = Recettes.synchroniser(ctx).recettes }   // celles de Windows et des autres telephones
    var menuRecettes by remember { mutableStateOf(false) }
    val liste = rememberLazyListState()
    fun apercu() { etat.assistantZones = actions.filter { it.cochee && it.faisable }.flatMap { (it.zones) }.flatMap { (p, rs) -> rs.map { p to it } } }
    fun envoyer() {
        val q = question.trim()
        if (q.isEmpty() || attente) return
        if (!Ia.disponible(ctx)) { etat.message = ctx.getString(R.string.ia_e_aucune_clef); return }
        messages += MessageAssistant(true, q); question = ""; attente = true; etapes = emptyList(); actions = emptyList(); idee = ""
        etat.assistantZones = emptyList()
        derniere = q
        portee.launch {
            try {
                val texte = etat.doc.texteDocument(90_000)
                val figures = try { etat.doc.catalogueFigures() } catch (_: Exception) { "" }
                val blocFigures = if (figures.isNotBlank()) "\n\nIMAGES DU DOCUMENT (figures repérées par PhilPDF, pour creer_document)\n$figures" else ""
                val hist = messages.dropLast(1).takeLast(8).joinToString("\n") { (if (it.deVous) "Utilisateur : " else "Assistant : ") + it.texte.take(1200) }
                val r = Ia.lireJson(Ia.demander(ctx, AssistantIa.consignes(ctx, etat),
                    (if (hist.isNotBlank()) "$hist\n\n" else "") + "TEXTE DU DOCUMENT (pages numérotées)\n$texte$blocFigures\n\nDEMANDE DE L'UTILISATEUR\n$q",
                    json = true, maxJetons = 12000))
                var rep = r.optString("reponse")
                if (r.optString("impossible").isNotBlank()) rep += "\n\n" + ctx.getString(R.string.asi_impossible) + " " + r.optString("impossible")
                messages += MessageAssistant(false, rep.ifBlank { "…" })
                val e = r.optJSONArray("etapes") ?: JSONArray()
                etapes = (0 until e.length()).mapNotNull { e.optJSONObject(it) }
                actions = preparerActions(etat, r, nPages)
                idee = r.optString("idee")
                apercu()
                etat.assistantZones.firstOrNull()?.let { (p, _) -> etat.liste.scrollToItem(p) }
            } catch (ex: Exception) {
                messages += MessageAssistant(false, ctx.getString(R.string.asi_erreur, ex.message ?: ex.toString()))
            }
            attente = false
            liste.animateScrollToItem(maxOf(0, messages.size - 1))
        }
    }
    // panneau en bas (la page reste visible au-dessus : on y voit les pointilles violets)
    Fenetre({ etat.assistantZones = emptyList(); fermer() }, alignement = Alignment.BottomCenter) {
        Surface(Modifier.fillMaxWidth().fillMaxHeight(0.6f), shape = RoundedCornerShape(topStart = 18.dp, topEnd = 18.dp)) {
            Column(Modifier.padding(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.weight(1f)) { TexteAjuste("✦ " + stringResource(R.string.ia_assistant_menu), 17.sp) }
                    Box {
                        TextButton(onClick = { menuRecettes = true }, enabled = recettes.isNotEmpty()) { Text(stringResource(R.string.asi_recettes)) }
                        DropdownMenu(menuRecettes, { menuRecettes = false }) {
                            recettes.forEach { r -> DropdownMenuItem({ Text(r.nom) }, { question = r.consigne; menuRecettes = false },
                                trailingIcon = { IconButton(onClick = { menuRecettes = false
                                    portee.launch { recettes = Recettes.supprimer(ctx, r.nom).recettes } }) {
                                    Icon(Icons.Filled.Close, stringResource(R.string.supprimer)) } }) }
                        }
                    }
                    IconButton(onClick = { etat.assistantZones = emptyList(); fermer() }) {
                        Icon(Icons.Filled.Close, stringResource(R.string.fermer))
                    }
                }
                LazyColumn(Modifier.weight(1f).fillMaxWidth(), state = liste) {
                    if (messages.isEmpty()) item { Text(stringResource(R.string.asi_exemple), color = Color.Gray, fontSize = 13.sp) }
                    items(messages) { m ->
                        Text(if (m.deVous) stringResource(R.string.asi_vous) else stringResource(R.string.asi_assistant),
                            color = if (m.deVous) Color(0xFF1462C2) else Color(0xFF4338CA), fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                        Text(m.texte.replace(Regex("[#*]{1,3}"), ""), fontSize = 14.sp, modifier = Modifier.padding(bottom = 8.dp))
                    }
                    if (attente) item { Row(verticalAlignment = Alignment.CenterVertically) {
                        CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp); Spacer(Modifier.width(8.dp))
                        Text(stringResource(R.string.asi_reflechit), fontSize = 13.sp, color = Color.Gray) } }
                    items(etapes) { e ->
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("• " + e.optString("texte"), Modifier.weight(1f), fontSize = 13.sp)
                            val plus = e.optJSONArray("plus")
                            val cle = plus?.optString(0)?.trim('[', ']') ?: ""
                            val ligne = plus?.optString(1) ?: ""
                            val valide = AssistantIa.menuPlus(ctx).any { (k, _, l) -> k == cle && l.contains(ligne) }
                            if (valide) TextButton(onClick = {
                                etat.assistantZones = emptyList()
                                etat.rubrique = cle; etat.surligneLigne = ligne; etat.ouvrirVolet = Volet.PLUS
                                fermer()
                            }) { Text(stringResource(R.string.asi_montre)) }
                        }
                    }
                    if (actions.isNotEmpty()) item {
                        Text(stringResource(R.string.asi_propose), fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                    }
                    items(actions) { a ->
                        Row(verticalAlignment = Alignment.Top, modifier = Modifier.clickable(enabled = a.faisable) { a.cochee = !a.cochee; apercu() }) {
                            Checkbox(a.cochee, { a.cochee = it; apercu() }, enabled = a.faisable)
                            Column {
                                Text(a.libelleAffiche + if (a.erreur.isNotEmpty()) " — ${a.erreur}" else "", fontSize = 13.sp,
                                    color = if (a.faisable) Color.Unspecified else Color(0xFFB00020))
                                if (a.type == "creer_document" && a.faisable) {          // theme et couleur, avant « Oui »
                                    var version by remember(a) { mutableStateOf(0) }
                                    ChoixTheme(a.brut.optString("theme"), a.brut.optString("couleur").ifBlank { null }) { t, c ->
                                        a.brut.put("theme", t)
                                        if (c == null) a.brut.remove("couleur") else a.brut.put("couleur", c)
                                        a.themeChoisi = t
                                        version++
                                    }
                                    ApercuFiche(version) { dest -> documentACreer(etat, a.brut, actions, dest) }
                                }
                                a.releve?.let { r ->
                                    Text(AssistantIa.releveMarkdown(r).replace(Regex("[#*]{1,3}"), "").replace("|---|", "").replace("---:|", ""),
                                        fontSize = 11.sp, fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace)
                                }
                            }
                        }
                    }
                    if (actions.isNotEmpty()) item {
                        Row {
                            Button(onClick = {
                                val ch = actions.filter { it.cochee && it.faisable }
                                etat.assistantZones = emptyList()
                                actions = emptyList()
                                portee.launch {
                                    val res = faireActions(ctx, etat, ch, portee, ouvrirFichier)
                                    messages += MessageAssistant(false, ctx.getString(R.string.asi_fait_titre) + "\n" +
                                        res.joinToString("\n") { "- ${it.first} : ${it.second}" })
                                }
                            }, enabled = actions.any { it.cochee && it.faisable }, colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF4338CA))) {
                                Text(stringResource(R.string.asi_oui))
                            }
                            Spacer(Modifier.width(8.dp))
                            TextButton(onClick = { etat.assistantZones = emptyList(); actions = emptyList()
                                messages += MessageAssistant(false, ctx.getString(R.string.asi_rien_modifie)) }) { Text(stringResource(R.string.asi_non)) }
                        }
                    }
                    if (idee.isNotBlank()) item {
                        TextButton(onClick = {
                            val url = "https://github.com/PhilouElChapo/PhilPDF/issues/new?title=" + java.net.URLEncoder.encode("Idée : " + idee.take(80), "UTF-8") +
                                "&body=" + java.net.URLEncoder.encode("Demande faite à l'assistant (Android) :\n> $derniere\n\nFonction manquante :\n$idee", "UTF-8")
                            ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url)))
                        }) { Text(stringResource(R.string.asi_idee)) }
                    }
                    if (derniere.isNotBlank() && !attente) item {
                        TextButton(onClick = {
                            val nom = derniere.take(40)
                            portee.launch { recettes = Recettes.ajouter(ctx, nom, derniere).recettes }
                            etat.message = ctx.getString(R.string.asi_recette_ok, nom)
                        }) { Text(stringResource(R.string.asi_recette)) }
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    OutlinedTextField(question, { question = it }, Modifier.weight(1f), maxLines = 4,
                        placeholder = { Text(stringResource(R.string.asi_placeholder), fontSize = 13.sp) })
                    Spacer(Modifier.width(6.dp))
                    Button(onClick = { envoyer() }, enabled = !attente && question.isNotBlank()) { Text(stringResource(R.string.asi_envoyer)) }
                }
            }
        }
    }
}

/** Recettes de l'assistant, partagees avec Windows et les autres telephones : PhilPDF/assistant/recettes.json du
 *  compte de synchronisation (meme format et meme fusion que app/recettes.py : la plus recente gagne pour un nom,
 *  une suppression plus recente l'emporte). Une copie reste sur le telephone (sans compte, ou hors ligne). */
object Recettes {
    data class Recette(val nom: String, val consigne: String, val date: String)
    class Etat(val recettes: List<Recette>, val supprimees: Map<String, String>)

    fun maintenant(): String = java.time.OffsetDateTime.now(java.time.ZoneOffset.UTC).withNano(0).toString()

    fun depuisJson(t: String?): Etat = try {
        val o = JSONObject(t ?: "{}")
        val r = o.optJSONArray("recettes") ?: JSONArray()
        val s = o.optJSONArray("supprimees") ?: JSONArray()
        Etat((0 until r.length()).mapNotNull { r.optJSONObject(it) }.filter { it.optString("nom").isNotBlank() }
            .map { Recette(it.optString("nom"), it.optString("consigne"), it.optString("date")) },
            (0 until s.length()).mapNotNull { s.optJSONObject(it) }.associate { it.optString("nom") to it.optString("date") })
    } catch (_: Exception) { Etat(emptyList(), emptyMap()) }

    fun enJson(e: Etat): String = JSONObject()
        .put("recettes", JSONArray().apply { e.recettes.forEach { put(JSONObject().put("nom", it.nom).put("consigne", it.consigne).put("date", it.date)) } })
        .put("supprimees", JSONArray().apply { e.supprimees.forEach { (n, d) -> put(JSONObject().put("nom", n).put("date", d)) } })
        .toString(1)

    fun fusionner(vararg etats: Etat): Etat {
        val rec = LinkedHashMap<String, Recette>(); val sup = HashMap<String, String>()
        for (e in etats) {
            e.recettes.forEach { r -> val x = rec[r.nom]; if (x == null || r.date > x.date) rec[r.nom] = r }
            e.supprimees.forEach { (n, d) -> if (d > (sup[n] ?: "")) sup[n] = d }
        }
        val gardees = rec.values.filter { r -> sup[r.nom]?.let { r.date > it } ?: true }.sortedByDescending { it.date }.take(50)
        return Etat(gardees, sup.filterKeys { n -> gardees.none { it.nom == n } })
    }

    private fun prefs(ctx: Context) = ctx.getSharedPreferences("assistant", Context.MODE_PRIVATE)

    fun local(ctx: Context): Etat {
        val p = prefs(ctx)
        p.getString("recettes_etat", null)?.let { return depuisJson(it) }
        // 1.27.20 et 1.27.21 : liste simple, sans date
        val anciennes = try { JSONArray(p.getString("recettes", "[]")) } catch (_: Exception) { JSONArray() }
        return Etat((0 until anciennes.length()).mapNotNull { anciennes.optJSONObject(it) }
            .map { Recette(it.optString("nom"), it.optString("consigne"), "2026-12-02T00:00:00Z") }, emptyMap())
    }

    private fun garder(ctx: Context, e: Etat) = prefs(ctx).edit().putString("recettes_etat", enJson(e)).apply()

    /** Lit le dossier synchronise, fusionne, garde la copie locale, et renvoie l'etat a jour. */
    suspend fun synchroniser(ctx: Context, changement: Etat? = null): Etat {
        var e = fusionner(local(ctx), *(listOfNotNull(changement).toTypedArray()))
        garder(ctx, e)
        val n = try { Nuage.synchro(ctx) } catch (_: Exception) { null } ?: return e
        try {
            val distant = n.lire(ctx, "assistant/recettes.json")?.let { depuisJson(String(it, Charsets.UTF_8)) }
            val f = if (distant != null) fusionner(e, distant) else e
            garder(ctx, f)
            if (distant == null || enJson(f) != enJson(fusionner(distant))) n.deposer(ctx, "assistant", "recettes.json", enJson(f).toByteArray(Charsets.UTF_8))
            e = f
        } catch (ex: Exception) { Journal.ecrire("assistant", "recettes : dossier synchronisé injoignable ($ex)") }
        return e
    }

    suspend fun ajouter(ctx: Context, nom: String, consigne: String) =
        synchroniser(ctx, Etat(listOf(Recette(nom, consigne, maintenant())), emptyMap()))

    suspend fun supprimer(ctx: Context, nom: String) = synchroniser(ctx, Etat(emptyList(), mapOf(nom to maintenant())))
}
