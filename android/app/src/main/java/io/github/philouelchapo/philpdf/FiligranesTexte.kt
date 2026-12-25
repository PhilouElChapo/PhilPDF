package io.github.philouelchapo.philpdf

import com.artifex.mupdf.fitz.Document
import com.artifex.mupdf.fitz.Font
import com.artifex.mupdf.fitz.Image
import com.artifex.mupdf.fitz.Matrix
import com.artifex.mupdf.fitz.PDFAnnotation
import com.artifex.mupdf.fitz.PDFDocument
import com.artifex.mupdf.fitz.PDFPage
import com.artifex.mupdf.fitz.Page
import com.artifex.mupdf.fitz.Point
import com.artifex.mupdf.fitz.Quad
import com.artifex.mupdf.fitz.Rect
import com.artifex.mupdf.fitz.StructuredTextWalker

/**
 * Filigranes texte non marques (« DUPLICATA », « COPIE »... ecrits en grand et en diagonale par le logiciel qui a
 * fait le PDF), comme sous Windows : on les trouve (texte penche repete sur la plupart des pages) et on les efface
 * lettre par lettre, par un point minuscule au milieu de chaque lettre, la ou aucun autre texte ne se trouve. Le
 * cadre d'un grand texte en diagonale couvre presque toute la page : l'effacer par ce cadre emporterait tout le texte.
 */
object FiligranesTexte {
    class Ligne(val texte: String, val dirY: Float, val taille: Float, val lettres: List<Pair<Int, Quad>>)

    fun lignes(page: Page): List<Ligne> {
        val out = ArrayList<Ligne>()
        val st = page.toStructuredText()
        try {
            var sb = StringBuilder(); var dy = 0f; var taille = 0f; var lettres = ArrayList<Pair<Int, Quad>>()
            st.walk(object : StructuredTextWalker {
                override fun onImageBlock(bbox: Rect?, transform: Matrix?, image: Image?) {}
                override fun beginTextBlock(bbox: Rect?, flags: Int) {}
                override fun endTextBlock() {}
                override fun beginStruct(standard: String?, raw: String?, index: Int) {}
                override fun endStruct() {}
                override fun onVector(bbox: Rect?, info: StructuredTextWalker.VectorInfo?, argb: Int) {}
                override fun beginLine(bbox: Rect?, wmode: Int, dir: Point?) {
                    sb = StringBuilder(); dy = dir?.y ?: 0f; taille = 0f; lettres = ArrayList()
                }
                override fun endLine() { if (lettres.isNotEmpty()) out += Ligne(sb.toString(), dy, taille, lettres) }
                override fun onChar(c: Int, origin: Point?, font: Font?, size: Float, q: Quad?, argb: Int, flags: Int, bidi: Int) {
                    sb.appendCodePoint(c)
                    if (size > taille) taille = size
                    if (q != null) lettres += c to q
                }
            })
        } finally { st.destroy() }
        return out
    }

    private fun penche(l: Ligne) = kotlin.math.abs(l.dirY) > 0.2f && (kotlin.math.abs(l.dirY) < 0.97f || l.taille >= 36f)

    /** Textes penches repetes sur au moins la moitie des pages, les plus gros d'abord. Une mention verticale en petit
     *  (marge) n'est pas proposee. */
    fun probables(doc: Document): List<String> {
        val compte = HashMap<String, Int>(); val taille = HashMap<String, Float>()
        val n = doc.countPages()
        for (i in 0 until n) {
            val page = doc.loadPage(i)
            try {
                val vus = HashSet<String>()
                for (l in lignes(page)) {
                    val t = l.texte.trim()
                    if (t.isNotEmpty() && penche(l) && vus.add(t)) {
                        compte[t] = (compte[t] ?: 0) + 1
                        taille[t] = maxOf(taille[t] ?: 0f, l.taille)
                    }
                }
            } finally { page.destroy() }
        }
        return compte.filter { it.value >= maxOf(1, n / 2) }.keys.sortedByDescending { taille[it] ?: 0f }
    }

    private fun lettresHors(lignes: List<Ligne>, texte: String) =
        lignes.filter { !(kotlin.math.abs(it.dirY) > 0.2f && it.texte.trim() == texte) }
            .sumOf { l -> l.lettres.count { !Character.isWhitespace(it.first) } }

    /** Efface le texte penche donne sur toutes les pages. Renvoie (pages touchees, lettres d'autres textes perdues). */
    fun retirer(pdf: PDFDocument, texte: String): Pair<Int, Int> {
        var pages = 0; var perdues = 0
        for (i in 0 until pdf.countPages()) {
            val page = pdf.loadPage(i) as PDFPage
            try {
                val ls = lignes(page)
                val cibles = ArrayList<Quad>(); val autres = ArrayList<Rect>()
                for (l in ls) {
                    val est = kotlin.math.abs(l.dirY) > 0.2f && l.texte.trim() == texte
                    for ((c, q) in l.lettres) {
                        if (est) { if (!Character.isWhitespace(c)) cibles += q }
                        else autres += q.toRect()                     // espaces compris : en perdre un colle deux mots
                    }
                }
                if (cibles.isEmpty()) continue
                val avant = lettresHors(ls, texte)
                for (q in cibles) {
                    val hx = (q.ul_x + q.ur_x) / 2; val hy = (q.ul_y + q.ur_y) / 2
                    val bx = (q.ll_x + q.lr_x) / 2; val by = (q.ll_y + q.lr_y) / 2
                    val gx = (q.ul_x + q.ll_x) / 2; val gy = (q.ul_y + q.ll_y) / 2
                    val dx = (q.ur_x + q.lr_x) / 2; val dy = (q.ur_y + q.lr_y) / 2
                    val essais = listOf(0.5f, 0.35f, 0.65f, 0.25f, 0.75f).map { f -> Point(bx + (hx - bx) * f, by + (hy - by) * f) } +
                        listOf(0.3f, 0.7f).map { f -> Point(gx + (dx - gx) * f, gy + (dy - gy) * f) }
                    val pt = essais.firstOrNull { e -> autres.none { r -> e.x >= r.x0 && e.x <= r.x1 && e.y >= r.y0 && e.y <= r.y1 } } ?: essais[0]
                    val an = page.createAnnotation(PDFAnnotation.TYPE_REDACT)
                    an.setRect(Rect(pt.x - 0.25f, pt.y - 0.25f, pt.x + 0.25f, pt.y + 0.25f))
                    an.update()
                }
                // images et dessins gardes (0 = ne pas toucher), texte retire
                page.applyRedactions(false, 0, 0, PDFPage.REDACT_TEXT_REMOVE)
                page.update()
                pages++
                perdues += maxOf(0, avant - lettresHors(lignes(page), texte))
            } finally { page.destroy() }
        }
        return pages to perdues
    }
}
