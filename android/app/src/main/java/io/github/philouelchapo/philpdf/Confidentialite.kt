package io.github.philouelchapo.philpdf

import com.artifex.mupdf.fitz.Document
import com.artifex.mupdf.fitz.Font
import com.artifex.mupdf.fitz.Image
import com.artifex.mupdf.fitz.Matrix
import com.artifex.mupdf.fitz.PDFAnnotation
import com.artifex.mupdf.fitz.PDFDocument
import com.artifex.mupdf.fitz.PDFObject
import com.artifex.mupdf.fitz.Point
import com.artifex.mupdf.fitz.Quad
import com.artifex.mupdf.fitz.Rect
import com.artifex.mupdf.fitz.StructuredTextWalker
import java.text.Normalizer

/** Une occurrence a biffer : page, zone (points), texte trouve, categorie (« texte » pour le mot cherche). */
data class TrouveBiffage(val page: Int, val rect: Rect, val texte: String, val categorie: String)

/** Biffer par recherche et par categorie, comme sous Windows (moteur/biffage.py) : un mot, une phrase, ou les
 *  courriels, telephones, IBAN, cartes bancaires, n° de securite sociale et dates de tout le document. */
object Biffage {
    class Categorie(val cle: String, val libelle: Int, val rx: Regex)

    val CATEGORIES = listOf(
        Categorie("courriel", R.string.cat_courriel, Regex("[\\p{L}\\p{N}_.+-]+@[\\p{L}\\p{N}_-]+(?:\\.[\\p{L}\\p{N}_-]+)+", RegexOption.IGNORE_CASE)),
        Categorie("telephone", R.string.cat_telephone, Regex(
            "(?<![\\p{L}\\p{N}_+])(?:(?:\\+|00)33[\\s.-]?[1-9]|0[1-9])(?:[\\s.-]?\\d{2}){4}(?!\\d)" +
            "|(?<![\\p{L}\\p{N}_+])(?:\\+|00)(?!33)\\d{2,3}(?:[\\s.-]?\\d{1,4}){3,5}(?!\\d)")),
        Categorie("iban", R.string.cat_iban, Regex("\\b[A-Z]{2}\\d{2}(?:\\s?[A-Z0-9]{4}){2,7}(?:\\s?[A-Z0-9]{1,4})?\\b")),
        Categorie("carte", R.string.cat_carte, Regex("(?<!\\d)(?:\\d{4}[\\s-]?){3}\\d{4}(?!\\d)")),
        Categorie("secu", R.string.cat_secu, Regex(
            "(?<!\\d)[12][\\s.]?\\d{2}[\\s.]?(?:0[1-9]|1[0-2]|[2-9]\\d)[\\s.]?(?:\\d{2}|2[AB])[\\s.]?\\d{3}[\\s.]?\\d{3}" +
            "(?:[\\s.]?\\d{2})?(?!\\d)")),
        Categorie("date", R.string.cat_date, Regex("(?<!\\d)\\d{1,2}[/.-]\\d{1,2}[/.-](?:\\d{4}|\\d{2})(?!\\d)")),
    )

    fun luhn(chiffres: String): Boolean {
        var s = 0; var double = false
        for (c in chiffres.reversed()) {
            var d = c - '0'
            if (double) d = if (d > 4) d * 2 - 9 else d * 2
            s += d; double = !double
        }
        return chiffres.isNotEmpty() && s % 10 == 0
    }

    fun ibanValide(t0: String): Boolean {
        val t = t0.replace(" ", "").uppercase()
        if (t.length !in 15..34) return false
        val n = (t.substring(4) + t.substring(0, 4)).map { if (it.isDigit()) it.toString() else (it - 'A' + 10).toString() }.joinToString("")
        return java.math.BigInteger(n).mod(java.math.BigInteger.valueOf(97)).toInt() == 1
    }

    private fun valide(cat: String, t: String) = when (cat) {
        "carte" -> luhn(t.filter { it.isDigit() })
        "iban" -> ibanValide(t)
        else -> true
    }

    /** Sans accents, lettre par lettre (memes positions que le texte d'origine). */
    fun sansAccents(s: String): String = buildString {
        for (c in s) append(Normalizer.normalize(c.toString(), Normalizer.Form.NFD).firstOrNull { Character.getType(it) != Character.NON_SPACING_MARK.toInt() } ?: c)
    }

    /** Lignes de la page : texte et zone de chaque caractere (meme indice). */
    fun lignes(page: com.artifex.mupdf.fitz.Page): List<Pair<String, List<Rect>>> {
        val out = ArrayList<Pair<String, List<Rect>>>()
        val st = page.toStructuredText("preserve-whitespace")
        try {
            var t = StringBuilder(); var cases = ArrayList<Rect>()
            st.walk(object : StructuredTextWalker {
                override fun onImageBlock(bbox: Rect?, transform: Matrix?, image: Image?) {}
                override fun beginTextBlock(bbox: Rect?, flags: Int) {}
                override fun endTextBlock() {}
                override fun beginStruct(standard: String?, raw: String?, index: Int) {}
                override fun endStruct() {}
                override fun onVector(bbox: Rect?, info: StructuredTextWalker.VectorInfo?, argb: Int) {}
                override fun beginLine(bbox: Rect?, wmode: Int, dir: Point?) { t = StringBuilder(); cases = ArrayList() }
                override fun endLine() { if (t.isNotBlank()) out += t.toString() to cases }
                override fun onChar(c: Int, origin: Point?, font: Font?, size: Float, q: Quad?, argb: Int, flags: Int, bidi: Int) {
                    val avant = t.length
                    t.appendCodePoint(c)
                    val r = q?.toRect() ?: Rect(0f, 0f, 0f, 0f)
                    repeat(t.length - avant) { cases += r }
                }
            })
        } finally { st.destroy() }
        return out
    }

    fun trouver(doc: Document, texte: String, categories: Collection<String>, casse: Boolean, accents: Boolean,
                motsEntiers: Boolean): List<TrouveBiffage> {
        val motifs = ArrayList<Pair<String, Regex>>()
        for (m0 in texte.split(';', '\n').map { it.trim() }.filter { it.isNotEmpty() }) {
            var m = Regex.escape(if (accents) m0 else sansAccents(m0)).replace(" ", "\\E\\s+\\Q")
            if (motsEntiers) m = "(?<![\\p{L}\\p{N}_])$m(?![\\p{L}\\p{N}_])"
            motifs += "texte" to Regex(m, if (casse) emptySet() else setOf(RegexOption.IGNORE_CASE))
        }
        CATEGORIES.filter { it.cle in categories }.forEach { motifs += it.cle to it.rx }
        val out = ArrayList<TrouveBiffage>()
        if (motifs.isEmpty()) return out
        for (n in 0 until doc.countPages()) {
            val page = doc.loadPage(n)
            try {
                val vus = ArrayList<Rect>()
                for ((ligne, cases) in lignes(page)) {
                    val cible = if (accents) ligne else sansAccents(ligne).let { if (it.length == ligne.length) it else ligne }
                    for ((cat, rx) in motifs) for (m in rx.findAll(cible)) {
                        var a = m.range.first; var b = m.range.last + 1
                        while (a < b && ligne[a].isWhitespace()) a++
                        while (b > a && ligne[b - 1].isWhitespace()) b--
                        if (b <= a || b > cases.size) continue
                        val t = ligne.substring(a, b)
                        if (!valide(cat, t)) continue
                        val r = Rect(cases[a]); for (k in a + 1 until b) r.union(cases[k])
                        if (vus.any { v -> !(r.x1 < v.x0 || r.x0 > v.x1 || r.y1 < v.y0 || r.y0 > v.y1) &&
                                kotlin.math.abs((minOf(r.x1, v.x1) - maxOf(r.x0, v.x0)) * (minOf(r.y1, v.y1) - maxOf(r.y0, v.y0)) -
                                    (r.x1 - r.x0) * (r.y1 - r.y0)) < 0.2f * (r.x1 - r.x0) * (r.y1 - r.y0) }) continue
                        vus += r
                        out += TrouveBiffage(n, r, t, cat)
                    }
                }
            } finally { page.destroy() }
        }
        return out
    }
}

/** Supprimer les informations masquees, comme sous Windows (moteur/assainir.py), sauf le texte invisible
 *  (que MuPDF ne distingue pas sur Android). Les anciennes versions disparaissent a l'enregistrement complet. */
object Assainir {
    class Element(val cle: String, val libelle: Int, val defaut: Boolean, val garde: Int? = null)

    val ELEMENTS = listOf(
        Element("metadonnees", R.string.as_metadonnees, true),
        Element("pieces_jointes", R.string.as_pieces_jointes, true),
        Element("scripts", R.string.as_scripts, true, R.string.as_scripts_garde),
        Element("commentaires", R.string.as_commentaires, true, R.string.as_commentaires_garde),
        Element("donnees_privees", R.string.as_donnees_privees, true),
        Element("vignettes", R.string.as_vignettes, true),
        Element("liens", R.string.as_liens, false),
        Element("signets", R.string.as_signets, false),
    )
    private val INFO = listOf("Title", "Author", "Subject", "Keywords", "Creator", "Producer", "CreationDate", "ModDate")

    private fun nul(o: PDFObject?) = o == null || o.isNull

    private fun estJs(o: PDFObject?): Boolean = try {
        val d = o?.resolve()
        d != null && d.isDictionary && !nul(d.get("S")) && d.get("S").isName && d.get("S").asName() == "JavaScript"
    } catch (_: Exception) { false }

    /** Objets du fichier (dictionnaires), y compris ceux des pages. */
    private fun objets(pdf: PDFDocument): Sequence<PDFObject> = sequence {
        for (i in 1 until pdf.countObjects()) {
            val o = try { pdf.newIndirect(i, 0).resolve() } catch (_: Exception) { null }
            if (o != null && !o.isNull && o.isDictionary) yield(o)
        }
    }

    /** Ce que le fichier transporte : cle -> nombre (et details pour les proprietes). */
    fun analyser(pdf: PDFDocument): Pair<Map<String, Int>, List<String>> {
        val out = LinkedHashMap<String, Int>()
        val details = ArrayList<String>()
        val tr = pdf.trailer
        val info = tr.get("Info").resolve()
        if (!nul(info)) for (k in INFO) { val v = info.get(k); if (!nul(v)) { val s = v.asString(); if (s.isNotBlank()) details += "$k : $s" } }
        val cat = tr.get("Root").resolve()
        val xmp = !nul(cat.get("Metadata"))
        if (details.isNotEmpty() || xmp) out["metadonnees"] = details.size + (if (xmp) 1 else 0)
        var jointes = if (!nul(cat.get("Names")) && !nul(cat.get("Names").get("EmbeddedFiles"))) 1 else 0
        var com = 0; var vign = 0; var priv = if (!nul(cat.get("PieceInfo"))) 1 else 0; var liens = 0
        for (n in 0 until pdf.countPages()) {
            val page = pdf.loadPage(n) as com.artifex.mupdf.fitz.PDFPage
            try {
                page.annotations?.forEach { a ->
                    when (a.type) {
                        PDFAnnotation.TYPE_FILE_ATTACHMENT -> jointes++
                        PDFAnnotation.TYPE_LINK, PDFAnnotation.TYPE_WIDGET -> {}
                        else -> com++
                    }
                }
                val po = page.`object`
                if (!nul(po.get("Thumb"))) vign++
                if (!nul(po.get("PieceInfo"))) priv++
                liens += page.links?.size ?: 0
            } finally { page.destroy() }
        }
        if (jointes > 0) out["pieces_jointes"] = jointes
        val js = objets(pdf).count { o -> estJs(o) }
        if (js > 0) out["scripts"] = js
        if (com > 0) out["commentaires"] = com
        if (priv > 0) out["donnees_privees"] = priv
        if (vign > 0) out["vignettes"] = vign
        if (liens > 0) out["liens"] = liens
        if (!nul(cat.get("Outlines"))) out["signets"] = 1
        return out to details
    }

    fun nettoyer(pdf: PDFDocument, choix: Set<String>): Boolean {
        val tr = pdf.trailer
        val cat = tr.get("Root").resolve()
        if ("metadonnees" in choix) {
            val info = tr.get("Info").resolve()
            if (!nul(info)) for (k in INFO) info.delete(k)
            cat.delete("Metadata")
        }
        if ("pieces_jointes" in choix && !nul(cat.get("Names"))) { cat.get("Names").delete("EmbeddedFiles"); cat.delete("AF") }
        if ("scripts" in choix) {
            if (!nul(cat.get("Names"))) cat.get("Names").delete("JavaScript")
            for (o in objets(pdf).toList()) {
                if (!nul(o.get("AA"))) o.delete("AA")
                for (k in listOf("A", "OpenAction")) if (estJs(o.get(k))) o.delete(k)
            }
        }
        if ("donnees_privees" in choix) cat.delete("PieceInfo")
        if ("signets" in choix) cat.delete("Outlines")
        for (n in 0 until pdf.countPages()) {
            val page = pdf.loadPage(n) as com.artifex.mupdf.fitz.PDFPage
            try {
                val po = page.`object`
                if ("vignettes" in choix) po.delete("Thumb")
                if ("donnees_privees" in choix) po.delete("PieceInfo")
                page.annotations?.toList()?.forEach { a ->
                    val g = a.type
                    if ((g == PDFAnnotation.TYPE_FILE_ATTACHMENT && "pieces_jointes" in choix) ||
                        (g != PDFAnnotation.TYPE_FILE_ATTACHMENT && g != PDFAnnotation.TYPE_LINK && g != PDFAnnotation.TYPE_WIDGET &&
                            "commentaires" in choix)) page.deleteAnnotation(a)
                }
                if ("liens" in choix) {
                    val annots = po.get("Annots").resolve()
                    if (!nul(annots) && annots.isArray) {
                        val garde = pdf.newArray()
                        for (i in 0 until annots.size()) {
                            val a = annots.get(i)
                            val st = a.resolve().get("Subtype")
                            if (nul(st) || st.asName() != "Link") garde.push(a)
                        }
                        po.put("Annots", garde)
                    }
                }
                page.update()
            } finally { page.destroy() }
        }
        return choix.isNotEmpty()
    }
}

/** Lecture a voix haute : blocs de texte dans l'ordre de lecture, coupures de mots recollees. */
object BlocsLecture {
    data class Bloc(val page: Int, val rect: Rect, val texte: String)

    fun blocs(doc: Document, depuis: Int): List<Bloc> {
        val out = ArrayList<Bloc>()
        for (n in depuis until doc.countPages()) {
            val page = doc.loadPage(n)
            try {
                val st = page.toStructuredText()
                try {
                    for (b in st.blocks ?: emptyArray()) {
                        val l = b.lines ?: continue
                        val t = l.joinToString("\n") { li -> li.chars?.joinToString("") { String(Character.toChars(it.c)) } ?: "" }
                            .replace(Regex("(\\p{L})-\\n(\\p{L})"), "$1$2").replace(Regex("\\s+"), " ").trim()
                        if (t.count { it.isLetterOrDigit() } >= 2) out += Bloc(n, Rect(b.bbox), t)
                    }
                } finally { st.destroy() }
            } finally { page.destroy() }
        }
        return out
    }
}
