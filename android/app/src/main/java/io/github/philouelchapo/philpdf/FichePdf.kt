package io.github.philouelchapo.philpdf

import com.artifex.mupdf.fitz.ColorSpace
import com.artifex.mupdf.fitz.Cookie
import com.artifex.mupdf.fitz.DrawDevice
import com.artifex.mupdf.fitz.Matrix
import com.artifex.mupdf.fitz.Page
import com.artifex.mupdf.fitz.Pixmap
import com.artifex.mupdf.fitz.Rect
import java.io.File
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 * Nouveau PDF clair et en couleur a partir de Markdown (assistant « creer_document », Résumé IA), comme sous Windows
 * (app/fiche_pdf.py) :
 * - themes « fiche » (bandeau de titre, titres numerotes en pastille, tableaux zebres, encadres colores), « sobre »,
 *   « imprimable » (noir et blanc) ; couleur d'accent au choix ;
 * - encadres « > [!astuce] » / « > [!attention] » / « > [!retenir] » ; images reprises du document source :
 *   « ![legende](page:17#2) » (figure reperee par PhilPDF) ou « ![legende](page:5@10,20,60,50) » (zone en %) ;
 * - « une page » : texte reduit puis deux colonnes jusqu'a ce que tout tienne.
 * La mise en page passe par le HTML de MuPDF (document reflowable), page par page : pas de fond fantome.
 */
object FichePdf {
    data class Figure(val rect: Rect, val genre: String, val pres: String)
    data class Infos(val pages: Int, val colonnes: Int, val taille: Float, val images: Int, val unePageOk: Boolean)
    /** Image prete : octets PNG, largeur et hauteur d'origine (points). */
    class ImageFiche(val png: ByteArray, val largeur: Float, val hauteur: Float)

    val THEMES = listOf("fiche", "sobre", "imprimable")
    private val SURLIGNAGES = mapOf("jaune" to "#fff176", "vert" to "#b9f6ca", "bleu" to "#b3e5fc", "rose" to "#f8bbd0", "orange" to "#ffcc80")
    val ACCENTS = mapOf("bleu" to "#1565c0", "vert" to "#2e7d32", "rouge" to "#c62828", "orange" to "#e65100",
        "violet" to "#6a1b9a", "rose" to "#ad1457", "turquoise" to "#00838f", "gris" to "#455a64", "noir" to "#212121",
        "marron" to "#6d4c41", "jaune" to "#f9a825")
    private val ENCADRES = mapOf("astuce" to ("#2e7d32" to "#e8f5e9"), "attention" to ("#e65100" to "#fff3e0"),
        "retenir" to (null to null), "info" to ("#455a64" to "#eceff1"), "note" to ("#616161" to "#f5f5f5"))
    val RE_IMAGE = Regex("!\\[([^\\]]*)\\]\\(\\s*page\\s*:\\s*(\\d+)\\s*(?:#\\s*(\\d+)|@\\s*([\\d.]+)\\s*,\\s*([\\d.]+)\\s*,\\s*([\\d.]+)\\s*,\\s*([\\d.]+))?\\s*\\)")
    private const val L = 595f
    private const val H = 842f
    private const val MARGE = 42f

    fun nomTheme(t: String): String = when (t) {
        "sobre" -> Textes.t(R.string.fiche_sobre); "imprimable" -> Textes.t(R.string.fiche_imprimable)
        else -> Textes.t(R.string.fiche_pratique)
    }

    private fun libelleEncadre(g: String): String = when (g) {
        "astuce" -> Textes.t(R.string.fiche_astuce); "attention" -> Textes.t(R.string.fiche_attention)
        "retenir" -> Textes.t(R.string.fiche_retenir); "info" -> Textes.t(R.string.fiche_info); else -> ""
    }

    fun accent(c: String?, theme: String): String {
        if (theme == "imprimable") return "#222222"
        val t = (c ?: "").trim().lowercase()
        if (Regex("#[0-9a-f]{6}").matches(t)) return t
        return ACCENTS[t] ?: if (theme == "fiche") "#1565c0" else "#2b4c7e"
    }

    private fun fonce(h: String, noir: Double): String {
        val v = (0..2).map { h.substring(1 + 2 * it, 3 + 2 * it).toInt(16) }
        return "#" + v.joinToString("") { "%02x".format(Math.round(it * (1 - noir)).toInt()) }
    }

    private fun melange(h: String, blanc: Double): String {
        val v = (0..2).map { h.substring(1 + 2 * it, 3 + 2 * it).toInt(16) }
        return "#" + v.joinToString("") { "%02x".format(Math.round(it + (255 - it) * blanc).toInt()) }
    }

    // ---------------------------------------------------------------- figures du document source
    private class Morceau(var x0: Float, var y0: Float, var x1: Float, var y1: Float, val genres: MutableSet<String>) {
        val l get() = x1 - x0
        val h get() = y1 - y0
        fun touche(o: Morceau, t: Float) = o.x0 <= x1 + t && o.x1 >= x0 - t && o.y0 <= y1 + t && o.y1 >= y0 - t
        fun absorber(o: Morceau) { x0 = min(x0, o.x0); y0 = min(y0, o.y0); x1 = max(x1, o.x1); y1 = max(y1, o.y1); genres += o.genres }
    }

    /** Illustrations d'une page (images et dessins regroupes), triees de haut en bas. */
    fun figuresPage(pg: Page): List<Figure> {
        val b = pg.bounds
        val aire = (b.x1 - b.x0) * (b.y1 - b.y0)
        val morceaux = ArrayList<Morceau>()
        val blocs = ArrayList<Pair<Rect, StringBuilder>>()
        var scan = false
        val grandes = ArrayList<Morceau>()
        fun ajouter(r: Rect?, g: String) {
            r ?: return
            val m = Morceau(max(r.x0, b.x0), max(r.y0, b.y0), min(r.x1, b.x1), min(r.y1, b.y1), mutableSetOf(g))
            if (g == "image" && m.l * m.h >= 0.8f * aire) scan = true       // page numerisee : une seule grande image
            if (g == "image" && m.l * m.h >= 0.3f * aire) grandes += m          // scan sur une partie de la page ?
            if (m.l > 0.5f && m.h > 0.5f && m.l * m.h < 0.8f * aire) morceaux += m
        }
        // dessins et images : releves par un « device » qui recoit tout ce que la page trace
        val dev = Releveur { r, g -> ajouter(r, g) }
        try { pg.run(dev, Matrix(), null as Cookie?); dev.close() } catch (_: Exception) {} finally { dev.destroy() }
        // texte (pour « pres de » et pour reconnaitre un tableau)
        val st = pg.toStructuredText()
        try {
            for (bl in st.blocks ?: emptyArray()) {
                val sb = StringBuilder()
                for (l in bl.lines ?: emptyArray()) { for (c in l.chars ?: emptyArray()) sb.appendCodePoint(c.c); sb.append(' ') }
                blocs += Rect(bl.bbox) to sb
            }
        } finally { st.destroy() }
        // page numerisee sans autre image : les photos sont cherchees DANS l'image, une par une (PhotosScan), pour
        // qu'une fiche reprenne chaque photo seule et non la page entiere
        // une grande image qui porte presque tout le texte de la page (reconnu par l'OCR) est aussi le scan de la page,
        // meme si elle ne couvre pas toute la page (catalogue scanne sur une partie de la feuille)
        if (!scan && grandes.isNotEmpty()) {
            val centres = blocs.map { (r, _) -> (r.x0 + r.x1) / 2 to (r.y0 + r.y1) / 2 }
            val g = grandes.firstOrNull { m -> centres.size >= 3 && centres.count { (x, y) -> x in m.x0..m.x1 && y in m.y0..m.y1 } >= 0.8 * centres.size }
            if (g != null) { scan = true; morceaux.remove(g) }
        }
        val motsLus = ArrayList<Pair<Rect, String>>()
        if (scan && morceaux.none { "image" in it.genres }) {
            val st2 = pg.toStructuredText()
            try {
                for (bl in st2.blocks ?: emptyArray()) for (l in bl.lines ?: emptyArray()) {
                    var r: Rect? = null; val sb = StringBuilder()
                    fun finir() { val t = sb.toString(); if (r != null && t.isNotBlank()) motsLus += r!! to t; r = null; sb.setLength(0) }
                    for (c in l.chars ?: emptyArray()) {
                        if (Character.isWhitespace(c.c)) { finir(); continue }
                        val q = c.quad.toRect()
                        r = if (r == null) Rect(q) else Rect(min(r!!.x0, q.x0), min(r!!.y0, q.y0), max(r!!.x1, q.x1), max(r!!.y1, q.y1))
                        sb.appendCodePoint(c.c)
                    }
                    finir()
                }
            } finally { st2.destroy() }
            val vrais = motsLus.filter { (r, t) -> t.count { it.isLetterOrDigit() } >= 3 && r.y1 - r.y0 < 40f }.map { it.first }
            // mots « de titre » (majuscules, chiffres : « 02. », « LUNETTES ») ; pas les lectures parasites dans les photos
            val titres = motsLus.filter { (_, t) -> Regex("[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9.'/\\-]+").matches(t) && t.count { it.isLetterOrDigit() } >= 2 }.map { it.first }
            try { for (r in PhotosScan.photos(pg, vrais, titres)) morceaux += Morceau(r.x0, r.y0, r.x1, r.y1, mutableSetOf("image", "scan")) } catch (_: Exception) {}
        }
        // regroupement des morceaux proches
        var liste: List<Morceau> = morceaux
        var change = true
        while (change) {
            change = false
            val out = ArrayList<Morceau>()
            for (m in liste) {
                val g = out.firstOrNull { it.touche(m, 5f) }
                if (g != null) { g.absorber(m); change = true } else out += Morceau(m.x0, m.y0, m.x1, m.y1, m.genres.toMutableSet())
            }
            liste = out
        }
        val textes = blocs.map { it.first to it.second.toString().replace(Regex("\\s+"), " ").trim() }.filter { it.second.length >= 4 }
        val out = ArrayList<Figure>()
        for (m in liste) {
            if (m.l < 40f || m.h < 30f || m.l * m.h < 2500f || m.l * m.h >= 0.8f * aire) continue
            if ("image" !in m.genres && m.h < 60f && m.l / m.h > 5f) continue          // bandeau ou filet decoratif
            val dedans = textes.filter { (r, _) -> (r.x0 + r.x1) / 2 in m.x0..m.x1 && (r.y0 + r.y1) / 2 in m.y0..m.y1 }
            val mots = dedans.sumOf { it.second.split(' ').size }
            val genre = if ("image" in m.genres) "image" else if (mots > 30) "tableau" else "dessin"
            var pres = ""; var meilleur = Float.MAX_VALUE
            for ((r, t) in textes) {
                if (r.x0 >= m.x0 && r.x1 <= m.x1 && r.y0 >= m.y0 && r.y1 <= m.y1) continue
                val dy = max(max(r.y0 - m.y1, m.y0 - r.y1), 0f)
                val dx = max(max(r.x0 - m.x1, m.x0 - r.x1), 0f)
                val d = dy + dx * 1.5f
                if (d < meilleur) { meilleur = d; pres = t }
            }
            if ("scan" in m.genres) {
                // photo d'un catalogue numerise : son nom est en general juste au-dessus (« GIO », « CHRIS »)
                var dessus = motsLus.filter { (r, t) -> t.length > 1 && r.y1 >= m.y0 - 40f && r.y1 <= m.y0 + max(6f, 0.25f * m.h) && r.x1 > m.x0 && r.x0 < m.x1 }
                if (dessus.isNotEmpty()) { val bas = dessus.maxOf { it.first.y1 }; dessus = dessus.filter { it.first.y1 >= bas - 4f } }   // la ligne juste au-dessus
                if (dessus.isNotEmpty()) pres = dessus.sortedWith(compareBy({ Math.round(it.first.y0) }, { it.first.x0 })).joinToString(" ") { it.second }
            }
            out += Figure(Rect(m.x0, m.y0, m.x1, m.y1), genre, pres.take(80))
        }
        return out.sortedWith(compareBy({ Math.round(it.rect.y0 / 20f) }, { it.rect.x0 }))
    }

    /** Recoit le trace d'une page : contour de chaque chemin (rempli ou trace) et de chaque image. */
    private class Releveur(val noter: (Rect, String) -> Unit) : com.artifex.mupdf.fitz.Device() {
        private fun chemin(p: com.artifex.mupdf.fitz.Path?, s: com.artifex.mupdf.fitz.StrokeState?, m: Matrix?) {
            try { p?.getBounds(s, m ?: Matrix())?.let { noter(it, "dessin") } } catch (_: Exception) {}
        }
        private fun image(m: Matrix?) { m?.let { noter(Rect(0f, 0f, 1f, 1f).transform(it), "image") } }
        override fun close() {}
        override fun fillPath(path: com.artifex.mupdf.fitz.Path?, evenOdd: Boolean, ctm: Matrix?, cs: ColorSpace?, color: FloatArray?, alpha: Float, cp: Int) = chemin(path, null, ctm)
        override fun strokePath(path: com.artifex.mupdf.fitz.Path?, stroke: com.artifex.mupdf.fitz.StrokeState?, ctm: Matrix?, cs: ColorSpace?, color: FloatArray?, alpha: Float, cp: Int) = chemin(path, stroke, ctm)
        override fun clipPath(path: com.artifex.mupdf.fitz.Path?, evenOdd: Boolean, ctm: Matrix?) {}
        override fun clipStrokePath(path: com.artifex.mupdf.fitz.Path?, stroke: com.artifex.mupdf.fitz.StrokeState?, ctm: Matrix?) {}
        override fun fillText(text: com.artifex.mupdf.fitz.Text?, ctm: Matrix?, cs: ColorSpace?, color: FloatArray?, alpha: Float, cp: Int) {}
        override fun strokeText(text: com.artifex.mupdf.fitz.Text?, stroke: com.artifex.mupdf.fitz.StrokeState?, ctm: Matrix?, cs: ColorSpace?, color: FloatArray?, alpha: Float, cp: Int) {}
        override fun clipText(text: com.artifex.mupdf.fitz.Text?, ctm: Matrix?) {}
        override fun clipStrokeText(text: com.artifex.mupdf.fitz.Text?, stroke: com.artifex.mupdf.fitz.StrokeState?, ctm: Matrix?) {}
        override fun ignoreText(text: com.artifex.mupdf.fitz.Text?, ctm: Matrix?) {}
        override fun fillShade(shd: com.artifex.mupdf.fitz.Shade?, ctm: Matrix?, alpha: Float, cp: Int) {}
        override fun fillImage(img: com.artifex.mupdf.fitz.Image?, ctm: Matrix?, alpha: Float, cp: Int) = image(ctm)
        override fun fillImageMask(img: com.artifex.mupdf.fitz.Image?, ctm: Matrix?, cs: ColorSpace?, color: FloatArray?, alpha: Float, cp: Int) = image(ctm)
        override fun clipImageMask(img: com.artifex.mupdf.fitz.Image?, ctm: Matrix?) {}
        override fun popClip() {}
        override fun beginMask(area: Rect?, luminosity: Boolean, cs: ColorSpace?, bc: FloatArray?, cp: Int) {}
        override fun endMask() {}
        override fun beginGroup(area: Rect?, cs: ColorSpace?, isolated: Boolean, knockout: Boolean, blendmode: Int, alpha: Float) {}
        override fun endGroup() {}
        override fun beginTile(area: Rect?, view: Rect?, xstep: Float, ystep: Float, ctm: Matrix?, id: Int, doc_id: Int): Int = 0
        override fun endTile() {}
        override fun renderFlags(set: Int, clear: Int) {}
        override fun setDefaultColorSpaces(dcs: com.artifex.mupdf.fitz.DefaultColorSpaces?) {}
        override fun beginLayer(name: String?) {}
        override fun endLayer() {}
        override fun beginStructure(standard: Int, raw: String?, idx: Int) {}
        override fun endStructure() {}
        override fun beginMetatext(meta: Int, text: String?) {}
        override fun endMetatext() {}
    }

    fun ligneCatalogue(page: Int, k: Int, f: Figure): String {
        val w = Math.round(f.rect.x1 - f.rect.x0); val h = Math.round(f.rect.y1 - f.rect.y0)
        return "page $page #$k : ${f.genre} ${w}×${h} pt" + if (f.pres.isNotEmpty()) ", près de « ${f.pres} »" else ""
    }

    /** Zone d'une reference « page:n#k » ou « page:n@x0,y0,x1,y1 » ; figures(n) donne les figures de la page n. */
    fun resoudre(m: MatchResult, nPages: Int, bornes: (Int) -> Rect, figures: (Int) -> List<Figure>): Pair<Int, Rect>? {
        val n = (m.groupValues[2].toIntOrNull() ?: return null) - 1
        if (n !in 0 until nPages) return null
        if (m.groupValues[4].isNotEmpty()) {
            val v = (4..7).map { (m.groupValues[it].toFloatOrNull() ?: return null) / 100f }
            val b = bornes(n)
            val w = b.x1 - b.x0; val h = b.y1 - b.y0
            val r = Rect(b.x0 + v[0] * w, b.y0 + v[1] * h, b.x0 + v[2] * w, b.y0 + v[3] * h)
            val c = Rect(max(r.x0, b.x0), max(r.y0, b.y0), min(r.x1, b.x1), min(r.y1, b.y1))
            return if (c.x1 - c.x0 > 10 && c.y1 - c.y0 > 10) n to c else null
        }
        val k = (m.groupValues[3].toIntOrNull() ?: 1) - 1
        return figures(n).getOrNull(k)?.let { n to it.rect }
    }

    /** Zone de page rendue en PNG (dessins compris), au plus ~1,5 million de pixels. */
    fun rendre(pg: Page, r: Rect): ImageFiche {
        val w = r.x1 - r.x0; val h = r.y1 - r.y0
        val z = min(170f / 72f, max(1f, sqrt(1_500_000f / max(1f, w * h))))
        val x0 = floor(r.x0 * z).toInt(); val y0 = floor(r.y0 * z).toInt()
        val pix = Pixmap(ColorSpace.DeviceRGB, x0, y0, max(1, ceil(r.x1 * z).toInt() - x0), max(1, ceil(r.y1 * z).toInt() - y0), false)
        try {
            pix.clear(255)
            val dev = DrawDevice(pix)
            try { pg.run(dev, Matrix(z, 0f, 0f, z, 0f, 0f), null as Cookie?); dev.close() } finally { dev.destroy() }
            val tmp = File.createTempFile("fiche", ".png")
            try { pix.saveAsPNG(tmp.absolutePath); return ImageFiche(tmp.readBytes(), w, h) } finally { tmp.delete() }
        } finally { pix.destroy() }
    }

    // ---------------------------------------------------------------- Markdown -> blocs
    class Bloc(val genre: String) {
        var texte = ""; var niveau = 0; var balise = "ul"; val items = ArrayList<String>()
        var entete = listOf<String>(); var lignes = listOf<List<String>>(); var type = "info"; var titre = ""
        var refs = listOf<MatchResult>()
    }

    fun enLigne(t0: String): String {
        var t = t0.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t = t.replace(Regex("\\*\\*(.+?)\\*\\*"), "<b>$1</b>").replace(Regex("__(.+?)__"), "<b>$1</b>")
        t = t.replace(Regex("(?<!\\*)\\*(?!\\s)(.+?)(?<!\\s)\\*(?!\\*)"), "<i>$1</i>")
        t = t.replace(Regex("`([^`]+)`"), "<i>$1</i>")
        // surlignage « ==texte== » (jaune) ou « ==vert:texte== »
        t = t.replace(Regex("==(?:(jaune|vert|bleu|rose|orange)\\s*:\\s*)?(.+?)==")) { m ->
            "<span class=\"sur-${m.groupValues[1].ifEmpty { "jaune" }}\">${m.groupValues[2]}</span>"
        }
        return t
    }

    fun analyser(md: String): List<Bloc> {
        val blocs = ArrayList<Bloc>(); val para = ArrayList<String>(); var liste: Bloc? = null
        val table = ArrayList<String>(); var enc: Bloc? = null
        fun finPara() { if (para.isNotEmpty()) { blocs += Bloc("para").apply { texte = para.joinToString(" ") }; para.clear() } }
        fun finListe() { liste?.let { if (it.items.isNotEmpty()) blocs += it }; liste = null }
        fun finTable() {
            if (table.isEmpty()) return
            var cases = table.filter { !Regex("\\|?[\\s:|-]+\\|?").matches(it) }.map { l -> l.trim().trim('|').split('|').map { it.trim() } }
            if (cases.isNotEmpty()) {
                val nb = cases.maxOf { it.size }
                cases = cases.map { it + List(nb - it.size) { "" } }
                val garder = (0 until nb).filter { j -> cases.size == 1 || cases.drop(1).any { it[j].isNotEmpty() } }
                cases = cases.map { c -> garder.map { c[it] } }
                blocs += Bloc("table").apply { entete = cases[0]; lignes = cases.drop(1) }
            }
            table.clear()
        }
        fun finEnc() { enc?.let { blocs += it }; enc = null }
        for (brut in md.replace("\r", "").split("\n")) {
            val s = brut.trim()
            if (s.startsWith(">")) {
                finPara(); finListe(); finTable()
                val contenu = s.substring(1).trim()
                val m = Regex("^\\[!\\s*([\\wéè]+)\\s*\\]\\s*(.*)").find(contenu)
                if (m != null) {
                    finEnc()
                    var g = m.groupValues[1].lowercase()
                    g = mapOf("tip" to "astuce", "conseil" to "astuce", "warning" to "attention", "important" to "attention",
                        "caution" to "attention", "danger" to "attention", "cle" to "retenir", "clef" to "retenir",
                        "clé" to "retenir", "a_retenir" to "retenir", "note" to "info")[g] ?: g
                    enc = Bloc("encadre").apply { type = if (g in ENCADRES) g else "info"; titre = m.groupValues[2].trim() }
                    continue
                }
                if (enc == null) enc = Bloc("encadre").apply { type = "note" }
                if (contenu.isNotEmpty()) enc!!.items += contenu
                continue
            }
            finEnc()
            if (s.startsWith("|")) { finPara(); finListe(); table += s; continue }
            finTable()
            val imgs = RE_IMAGE.findAll(s).toList()
            if (imgs.isNotEmpty() && RE_IMAGE.replace(s, "").isBlank()) {
                finPara(); finListe(); blocs += Bloc("images").apply { refs = imgs }; continue
            }
            val t = Regex("^(#{1,4})\\s+(.*)").find(s)
            if (t != null) {
                finPara(); finListe()
                blocs += Bloc("titre").apply { niveau = t.groupValues[1].length; texte = t.groupValues[2].trim().trim('#').trim() }
                continue
            }
            val li = Regex("^([-*•]|\\d+[.)])\\s+(.*)").find(s)
            if (li != null) {
                finPara()
                val g = if (li.groupValues[1][0].isDigit()) "ol" else "ul"
                if (liste?.balise != g) { finListe(); liste = Bloc("liste").apply { balise = g } }
                liste!!.items += li.groupValues[2]
                continue
            }
            if (Regex("-{3,}|\\*{3,}").matches(s)) { finPara(); finListe(); blocs += Bloc("hr"); continue }
            if (s.isEmpty()) { finPara(); finListe(); continue }
            finListe(); para += s
        }
        finPara(); finListe(); finTable(); finEnc()
        return blocs
    }

    // ---------------------------------------------------------------- rendu HTML
    private class Rendu(val theme: String, val a: String, val fs: Float, val w: Float, val hUtile: Float,
                        val images: Map<String, Pair<String, ImageFiche>>, val etroit: Boolean) {
        fun f(x: Double) = "%.2fpt".format(java.util.Locale.US, fs * x)

        fun css(): String {
            val teinte = melange(a, 0.9)
            val base = """@page { margin: 0 } body { margin: 0; font-family: sans-serif; font-size: ${f(1.0)}; color: #1f1f1f }
p { text-align: justify; margin: 0 0 ${f(.5)} 0 } li { text-align: justify; margin: 0 0 ${f(.15)} 0 }
ul, ol { margin: 0 0 ${f(.5)} 0 }
h3 { font-size: ${f(1.1)}; margin: ${f(.7)} 0 ${f(.25)} 0; color: ${if (theme == "imprimable") "#222" else a} }
h4 { font-size: ${f(1.0)}; margin: ${f(.5)} 0 ${f(.2)} 0 }
table { border-collapse: collapse; margin: ${f(.2)} 0 ${f(.7)} 0 }
td, th { padding: ${f(.28)} ${f(.5)}; font-size: ${f(if (etroit) .82 else .92)}; text-align: left }
td.n, th.n { text-align: right }
table.figs td { border: none; background-color: transparent; text-align: center; padding: 0 ${f(.4)} }
.fig { text-align: center; margin: ${f(.3)} 0 ${f(.5)} 0 }
.leg { font-size: ${f(.82)}; color: #555; font-style: italic }
hr { border: none; border-top: 0.6pt solid #bbb; margin: ${f(.4)} 0 }
.enc { padding: ${f(.45)} ${f(.7)}; margin: ${f(.3)} 0 ${f(.7)} 0 }
.enc p, .enc ul { margin: 0 }
.pied { font-size: 7pt; color: #808080 }
""" + SURLIGNAGES.entries.joinToString("") { (n, c) -> ".sur-$n { background-color: ${if (theme == "imprimable") "#e0e0e0" else c} }\n" }
            val fc = fonce(a, 0.28)
            return base + when (theme) {
                // vivant : bandeau plein, sections sur un fond teinte avec un trait, puces et gras dans la couleur
                "fiche" -> """.bandeau { background-color: $a; color: #ffffff; font-size: ${f(1.8)}; font-weight: bold; padding: ${f(.7)} ${f(.9)}; margin: 0; border-bottom: ${f(.35)} solid ${melange(a, 0.55)} }
h1 { font-size: ${f(1.45)}; color: $fc; margin: ${f(.8)} 0 ${f(.3)} 0 }
h2 { font-size: ${f(1.28)}; color: $fc; margin: ${f(1.0)} 0 ${f(.4)} 0; padding: ${f(.25)} ${f(.5)}; background-color: ${melange(a, 0.88)}; border-left: ${f(.4)} solid $a }
.pastille { background-color: $a; color: #ffffff; padding: 0 ${f(.4)} }
h3 { color: $a; padding-bottom: 1pt; border-bottom: 0.8pt solid ${melange(a, 0.6)} }
ul { list-style-type: square } li { color: $a } .lt { color: #1f1f1f } b { color: $fc }
th { background-color: $a; color: #ffffff } td { border-bottom: 0.5pt solid ${melange(a, 0.75)} } tr.z td { background-color: $teinte }
hr { border-top: 1pt solid ${melange(a, 0.5)} }
"""
                // une seule couleur, avec retenue : titres, sous-titres, puces, en-tetes de tableau, filets
                "sobre" -> """.bandeau { color: $fc; font-size: ${f(1.75)}; font-weight: bold; margin: 0 0 ${f(.2)} 0; padding-bottom: ${f(.3)}; border-bottom: 1.5pt solid $a }
h1 { font-size: ${f(1.45)}; color: $fc; margin: ${f(.8)} 0 ${f(.3)} 0 }
h2 { font-size: ${f(1.25)}; color: $fc; margin: ${f(.9)} 0 ${f(.3)} 0; padding-bottom: 1pt; border-bottom: 0.6pt solid ${melange(a, 0.5)} }
.pastille { color: $a } h3 { color: $a } li { color: $a } .lt { color: #1f1f1f }
th { background-color: ${melange(a, 0.92)}; color: $fc; border-bottom: 0.8pt solid $a } td { border-bottom: 0.5pt solid #dddddd } tr.z td { background-color: #f8f8f8 }
hr { border-top: 0.6pt solid ${melange(a, 0.5)} }
"""
                else -> """.bandeau { font-size: ${f(1.75)}; font-weight: bold; margin: 0 0 ${f(.2)} 0; padding-bottom: ${f(.3)}; border-bottom: 1.5pt solid #000 }
h1 { font-size: ${f(1.45)}; margin: ${f(.8)} 0 ${f(.3)} 0 }
h2 { font-size: ${f(1.25)}; margin: ${f(.9)} 0 ${f(.3)} 0; border-bottom: 0.8pt solid #000 }
th { background-color: #e6e6e6; border: 0.5pt solid #777 } td { border: 0.5pt solid #999 }
"""
            }
        }

        fun html(b: Bloc): String = when (b.genre) {
            "para" -> "<p>${enLigne(b.texte)}</p>"
            "hr" -> "<hr/>"
            "titre" -> {
                val n = b.niveau.coerceIn(1, 4)
                val m = if (n == 2 && theme != "imprimable") Regex("^(\\d+)[.)]?\\s+(.*)").find(b.texte) else null
                if (m != null) "<h2><span class=\"pastille\">${m.groupValues[1]}</span> ${enLigne(m.groupValues[2])}</h2>"
                else "<h$n>${enLigne(b.texte)}</h$n>"
            }
            "liste" -> "<${b.balise}>" + b.items.joinToString("") { "<li><span class=\"lt\">${enLigne(it)}</span></li>" } + "</${b.balise}>"
            "table" -> {
                val nb = b.entete.size
                val num = (0 until nb).map { j -> b.lignes.isNotEmpty() && b.lignes.all { l ->
                    Regex("[*\\s]*[-+]?[\\d\\s .,]+\\s*(€|%)?[*\\s]*").matches(l[j]) && l[j].trim('*', ' ').isNotEmpty() } }
                fun case(bal: String, j: Int, c: String) = "<$bal${if (num[j]) " class=\"n\"" else ""}>${enLigne(c)}</$bal>"
                "<table><tr>" + b.entete.mapIndexed { j, c -> case("th", j, c) }.joinToString("") + "</tr>" +
                    b.lignes.mapIndexed { k, l -> "<tr${if (k % 2 == 1) " class=\"z\"" else ""}>" + l.mapIndexed { j, c -> case("td", j, c) }.joinToString("") + "</tr>" }.joinToString("") +
                    "</table>"
            }
            "encadre" -> {
                var (coul, fond) = ENCADRES[b.type] ?: ENCADRES.getValue("info")
                val style: String
                if (theme == "imprimable") { style = "border: 0.8pt solid #444"; coul = "#000000" } else {
                    coul = coul ?: a
                    fond = fond ?: melange(a, 0.88)
                    if (theme == "sobre") { coul = a; fond = "#f7f7f7" }          // une seule couleur
                    var st = "border-left: ${"%.2f".format(java.util.Locale.US, fs * .35)}pt solid $coul; background-color: $fond"
                    if (theme == "fiche") { val l = melange(coul!!, 0.6); st += "; border-top: 0.6pt solid $l; border-right: 0.6pt solid $l; border-bottom: 0.6pt solid $l" }
                    style = st
                }
                val tete = listOf(libelleEncadre(b.type), b.titre).filter { it.isNotEmpty() }.joinToString(" — ")
                val items = b.items.map { Regex("^([-*•]|\\d+[.)])\\s+(.*)").find(it) }
                val corps = if (b.items.isNotEmpty() && items.all { it != null }) {
                    (if (tete.isNotEmpty()) "<p><b style=\"color:$coul\">${enLigne(tete)}</b></p>" else "") +
                        "<ul>" + items.joinToString("") { "<li><span class=\"lt\">${enLigne(it!!.groupValues[2])}</span></li>" } + "</ul>"
                } else "<p>" + (if (tete.isNotEmpty()) "<b style=\"color:$coul\">${enLigne(tete)}</b> : " else "") + enLigne(b.items.joinToString(" ")) + "</p>"
                "<div class=\"enc\" style=\"$style\">$corps</div>"
            }
            "images" -> {
                val refs = b.refs.mapNotNull { m -> images[m.value]?.let { m.groupValues[1] to it } }
                if (refs.isEmpty()) "" else {
                    val n = refs.size
                    val hmax = hUtile * (if (n == 1) 0.3f else 0.24f)
                    val gouttiere = 12f * (n - 1)
                    val hs: List<Float> = if (n == 1) {
                        val im = refs[0].second.second
                        val w1 = min(max(100f, im.largeur * 1.05f) * fs / 10f, w * 0.8f)
                        listOf(min(im.hauteur * w1 / im.largeur, hmax))
                    } else {
                        var h = min(hmax, refs.maxOf { it.second.second.hauteur } * fs / 10f)
                        val total = refs.sumOf { (it.second.second.largeur / it.second.second.hauteur * h).toDouble() }.toFloat()
                        if (total > w * 0.95f - gouttiere) h *= (w * 0.95f - gouttiere) / total
                        List(n) { h }
                    }
                    val cellules = refs.zip(hs).map { (r, h) ->
                        val (nom, im) = r.second
                        "<img src=\"$nom\" width=\"${Math.round(im.largeur / im.hauteur * h)}\"/>" +
                            if (r.first.isNotBlank()) "<br/><span class=\"leg\">${enLigne(r.first)}</span>" else ""
                    }
                    if (n == 1) "<p class=\"fig\">${cellules[0]}</p>"
                    else "<table class=\"figs\"><tr>" + cellules.joinToString("") { "<td>$it</td>" } + "</tr></table>"
                }
            }
            else -> ""
        }
    }

    private fun docHtml(corps: String, css: String, largeur: Float, hauteur: Float): com.artifex.mupdf.fitz.Document {
        val html = "<html><head><meta charset=\"utf-8\"/><style>$css</style></head><body>$corps</body></html>"
        val d = com.artifex.mupdf.fitz.Document.openDocument(html.toByteArray(Charsets.UTF_8), "text/html")
        d.layout(largeur, hauteur, 10f)
        return d
    }

    /** Hauteur du bandeau de titre : bas de sa derniere ligne de texte, plus la marge interieure du bandeau. */
    private fun hauteurTitre(html: String, css: String, largeur: Float, fs: Float): Float {
        val d = docHtml(html, css, largeur, 400f)
        try {
            val pg = d.loadPage(0)
            try {
                val st = pg.toStructuredText()
                try {
                    var bas = 0f
                    for (b in st.blocks ?: emptyArray()) for (l in b.lines ?: emptyArray()) bas = max(bas, l.bbox.y1)
                    return (if (bas > 0f) bas else fs * 2.5f) + fs * 0.65f + 2f
                } finally { st.destroy() }
            } finally { pg.destroy() }
        } finally { d.destroy() }
    }

    private class Plan(val colonnes: Int, val fs: Float, val pages: Int)

    /** Cree le PDF dans dest ; images : reference « ![..](page:..) » -> image prete. */
    fun creer(titre0: String, md: String, images: Map<String, ImageFiche>, theme0: String?, couleur: String?,
              unePage: Boolean, dest: File, auteur: String = "PhilPDF"): Infos {
        val theme = if (theme0 in THEMES) theme0!! else "fiche"
        val acc = accent(couleur, theme)
        var blocs = analyser(md)
        var titre = titre0.trim()
        if (blocs.isNotEmpty() && blocs[0].genre == "titre" && blocs[0].niveau == 1) {
            if (titre.isEmpty()) titre = blocs[0].texte
            blocs = blocs.drop(1)
        }
        if (titre.isEmpty()) titre = "Document"
        val noms = HashMap<String, Pair<String, ImageFiche>>()
        for ((cle, im) in images) {
            val b64 = android.util.Base64.encodeToString(im.png, android.util.Base64.NO_WRAP)
            noms[cle] = "data:image/png;base64,$b64" to im
        }
        val larg = L - 2 * MARGE
        val haut = H - 2 * MARGE - 14f
        val bandeau = "<div class=\"bandeau\">${enLigne(titre)}</div>"
        fun rendu(col: Int, fs: Float) = Rendu(theme, acc, fs, if (col == 1) larg else (larg - 16f) / 2f, haut, noms, col == 2)
        fun mesurer(col: Int, fs: Float): Plan {
            val r = rendu(col, fs); val css = r.css()
            val corps = blocs.joinToString("") { r.html(it) }
            return if (col == 1) {
                val d = docHtml(bandeau + corps, css, larg, haut)
                try { Plan(1, fs, d.countPages()) } finally { d.destroy() }
            } else {
                val hb = hauteurTitre(bandeau, css, larg, fs) + fs * 0.9f
                val d = docHtml(corps, css, r.w, haut - hb)
                try { Plan(2, fs, (d.countPages() + 1) / 2) } finally { d.destroy() }
            }
        }
        val essais = if (unePage) listOf(1 to 10f, 1 to 9.5f, 1 to 9f, 2 to 10f, 2 to 9.5f, 2 to 9f, 2 to 8.5f, 2 to 8f, 2 to 7.5f, 2 to 7f)
            else listOf(1 to 10f)
        var choix: Plan? = null
        if (unePage) for ((c, fs) in essais) { val p = mesurer(c, fs); if (p.pages == 1) { choix = p; break } }
        val ok = !unePage || choix != null
        val (col, fs) = when { choix != null -> choix.colonnes to choix.fs; unePage -> 2 to 8f; else -> 1 to 10f }
        val r = rendu(col, fs); val css = r.css()
        val corps = blocs.joinToString("") { r.html(it) }
        val jour = java.text.SimpleDateFormat("dd/MM/yyyy", java.util.Locale.FRANCE).format(java.util.Date())
        val docs = ArrayList<com.artifex.mupdf.fitz.Document>()
        var nPages = 0
        dest.parentFile?.mkdirs()
        val w = com.artifex.mupdf.fitz.DocumentWriter(dest.absolutePath, "pdf", "")
        try {
            val page = Rect(0f, 0f, L, H)
            fun poser(dev: com.artifex.mupdf.fitz.Device, d: com.artifex.mupdf.fitz.Document, i: Int, x: Float, y: Float) {
                val pg = d.loadPage(i)
                try { pg.run(dev, Matrix(1f, 0f, 0f, 1f, x, y), null as Cookie?) } finally { pg.destroy() }
            }
            if (col == 1) {
                val d = docHtml(bandeau + corps, css, larg, haut).also { docs += it }
                nPages = d.countPages()
                for (i in 0 until nPages) {
                    val dev = w.beginPage(page)
                    poser(dev, d, i, MARGE, MARGE)
                    piedDePage(dev, jour, i, nPages, css, larg, docs)
                    w.endPage()
                }
            } else {
                val hb = hauteurTitre(bandeau, css, larg, fs)
                val dt = docHtml(bandeau, css, larg, hb).also { docs += it }
                val y0 = MARGE + hb + fs * 0.9f
                val d = docHtml(corps, css, r.w, haut - hb - fs * 0.9f).also { docs += it }
                val n = d.countPages()
                nPages = max(1, (n + 1) / 2)
                for (p in 0 until nPages) {
                    val dev = w.beginPage(page)
                    if (p == 0) poser(dev, dt, 0, MARGE, MARGE)
                    for (c in 0..1) {
                        val i = 2 * p + c
                        if (i < n) poser(dev, d, i, MARGE + c * (r.w + 16f), y0)
                    }
                    piedDePage(dev, jour, p, nPages, css, larg, docs)
                    w.endPage()
                }
            }
        } finally { w.close(); docs.forEach { it.destroy() } }
        return Infos(nPages, col, fs, images.size, ok)
    }

    private fun piedDePage(dev: com.artifex.mupdf.fitz.Device, jour: String, i: Int, n: Int, css: String, larg: Float,
                           docs: MutableList<com.artifex.mupdf.fitz.Document>) {
        val t = Textes.t(R.string.fiche_pied, jour) + if (n > 1) " — ${i + 1} / $n" else ""
        val d = docHtml("<p class=\"pied\">${enLigne(t)}</p>", css, larg, 14f).also { docs += it }
        val pg = d.loadPage(0)
        try { pg.run(dev, Matrix(1f, 0f, 0f, 1f, MARGE, H - MARGE + 1f), null as Cookie?) } finally { pg.destroy() }
    }
}
