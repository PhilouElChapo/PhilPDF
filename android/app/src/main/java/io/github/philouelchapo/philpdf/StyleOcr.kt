package io.github.philouelchapo.philpdf

import com.artifex.mupdf.fitz.ColorSpace
import com.artifex.mupdf.fitz.Cookie
import com.artifex.mupdf.fitz.DrawDevice
import com.artifex.mupdf.fitz.Font
import com.artifex.mupdf.fitz.Matrix
import com.artifex.mupdf.fitz.PDFPage
import com.artifex.mupdf.fitz.Pixmap
import com.artifex.mupdf.fitz.Rect
import com.artifex.mupdf.fitz.Text

/**
 * Style du texte reconnu (OCR d'un scan, ou texte dessine en contours de lettres), comme PhilPDF Windows :
 * le texte reconnu est pose invisible, dans une seule police ; ce qu'on voit est l'image (ou les dessins). Pour le
 * modifier sans perdre son aspect, on lit sur l'image :
 *  - la famille : avec ou sans empattements (on compare les lettres de l'image au rendu de Times et d'Helvetica,
 *    mot par mot, chaque mot a sa place) ;
 *  - le gras, mot par mot : l'epaisseur des traits du mot est plus proche de celle de la famille en gras ou en normal.
 * Chaque lettre recoit alors le nom de la police standard voulue (« Times-Bold »...) : la fenetre « Modifier le texte »
 * montre le gras la ou il est, et l'ecriture prend cette police.
 */
object StyleOcr {
    private const val Z = 4f                                     // 4 pixels par point : traits mesurables
    private val FAMILLES = listOf(Triple("Helvetica", "Helvetica-Bold", false), Triple("Times-Roman", "Times-Bold", true))

    /** Image noir / blanc d'une zone de la page (ou d'un texte d'essai) : vrai = encre. */
    private class Masque(val x0: Int, val y0: Int, val w: Int, val h: Int, val px: BooleanArray) {
        fun col(xPage: Float) = ((xPage * Z).toInt() - x0).coerceIn(0, w)
        fun lig(yPage: Float) = ((yPage * Z).toInt() - y0).coerceIn(0, h)
    }

    private fun grille(zone: Rect): IntArray {
        val x0 = kotlin.math.floor(zone.x0 * Z).toInt(); val y0 = kotlin.math.floor(zone.y0 * Z).toInt()
        val w = (kotlin.math.ceil(zone.x1 * Z).toInt() - x0).coerceIn(1, 6000)
        val h = (kotlin.math.ceil(zone.y1 * Z).toInt() - y0).coerceIn(1, 2000)
        return intArrayOf(x0, y0, w, h)
    }

    private fun lire(pix: Pixmap, g: IntArray): Masque {
        val s = pix.samples
        val px = BooleanArray(g[2] * g[3]) { (s[it].toInt() and 255) < 128 }
        return Masque(g[0], g[1], g[2], g[3], px)
    }

    /** Ce qui est dessine sur la page dans la zone (le texte invisible de l'OCR ne se dessine pas), et ses couleurs
     *  (3 octets par pixel). */
    private fun masquePage(page: PDFPage, zone: Rect): Pair<Masque, ByteArray> {
        val g = grille(zone)
        val pix = Pixmap(ColorSpace.DeviceRGB, g[0], g[1], g[2], g[3], false)
        pix.clear(255)
        val dev = DrawDevice(pix)
        try { page.run(dev, Matrix(Z, 0f, 0f, Z, 0f, 0f), null as Cookie?); dev.close() } finally { dev.destroy() }
        val s = pix.samples
        val px = BooleanArray(g[2] * g[3]) { i ->
            ((s[3 * i].toInt() and 255) + (s[3 * i + 1].toInt() and 255) + (s[3 * i + 2].toInt() and 255)) < 3 * 128
        }
        pix.destroy()
        return Masque(g[0], g[1], g[2], g[3], px) to s
    }

    /** Couleur (0xRRGGBB) des pixels d'encre entre les colonnes a et b : mediane ; noir franc pour un gris fonce. */
    private fun couleur(m: Masque, rgb: ByteArray, a: Int, b: Int, h0: Int, h1: Int): Int? {
        val r = ArrayList<Int>(); val v = ArrayList<Int>(); val bl = ArrayList<Int>()
        for (y in h0 until h1) for (x in a until b) {
            val i = y * m.w + x
            if (!m.px[i]) continue
            r += rgb[3 * i].toInt() and 255; v += rgb[3 * i + 1].toInt() and 255; bl += rgb[3 * i + 2].toInt() and 255
        }
        if (r.isEmpty()) return null
        fun med(l: ArrayList<Int>) = l.sorted()[l.size / 2]
        val c = intArrayOf(med(r), med(v), med(bl))
        return if (c.max() < 77) 0 else (c[0] shl 16) or (c[1] shl 8) or c[2]
    }

    /** Rendu des mots (texte, debut x) dans la police, a la taille et sur la ligne de base donnees. */
    private fun masqueTexte(zone: Rect, mots: List<Pair<String, Float>>, fonte: Font, taille: Float, base: Float): Masque {
        val g = grille(zone)
        val pix = Pixmap(ColorSpace.DeviceGray, g[0], g[1], g[2], g[3], false)
        pix.clear(255)
        val dev = DrawDevice(pix)
        try {
            val t = Text()
            for ((m, x) in mots) t.showString(fonte, Matrix(taille, 0f, 0f, -taille, x, base), m)
            dev.fillText(t, Matrix(Z, 0f, 0f, Z, 0f, 0f), ColorSpace.DeviceGray, floatArrayOf(0f), 1f, 0)
            dev.close()
        } finally { dev.destroy() }
        return lire(pix, g).also { pix.destroy() }
    }

    /** Epaisseur moyenne des traits (pixels) entre les colonnes a et b : 2 x surface / pourtour. */
    private fun epaisseur(m: Masque, a: Int = 0, b: Int = m.w, h0: Int = 0, h1: Int = m.h): Float {
        var aire = 0; var tour = 0
        for (y in h0 until h1) for (x in a until b) {
            if (!m.px[y * m.w + x]) continue
            aire++
            if (x == a || x == b - 1 || y == h0 || y == h1 - 1 || !m.px[y * m.w + x - 1] || !m.px[y * m.w + x + 1] ||
                !m.px[(y - 1) * m.w + x] || !m.px[(y + 1) * m.w + x]) tour++
        }
        return if (aire < 4 || tour == 0) 0f else 2f * aire / tour
    }

    /** Lettres qui se recouvrent, a un pixel pres (0 a 1). */
    private fun recouvrement(a: Masque, b: Masque, h0: Int, h1: Int): Float {
        fun proche(m: Masque, x: Int, y: Int): Boolean {
            for (dy in -1..1) for (dx in -1..1) {
                val xx = x + dx; val yy = y + dy
                if (xx in 0 until m.w && yy in 0 until m.h && m.px[yy * m.w + xx]) return true
            }
            return false
        }
        var commun = 0; var total = 0
        for (y in h0 until h1) for (x in 0 until minOf(a.w, b.w)) {
            val pa = a.px[y * a.w + x]; val pb = b.px[y * b.w + x]
            if (pa) { total++; if (proche(b, x, y)) commun++ }
            if (pb) { total++; if (proche(a, x, y)) commun++ }
        }
        return if (total == 0) 0f else commun.toFloat() / total
    }

    private fun largeur(f: Font, s: String): Float = s.sumOf { c -> f.advanceGlyph(f.encodeCharacter(c.code), false).toDouble() }.toFloat()

    /** Mots d'une ligne (texte, debut, fin) d'apres le cadre de chaque lettre. */
    private fun mots(l: LigneTexte): List<Triple<String, Float, Float>> {
        val out = ArrayList<Triple<String, Float, Float>>()
        var debut = -1
        for (k in 0..l.texte.length) {
            val lettre = k < l.texte.length && !l.texte[k].isWhitespace() && k < l.cases.size
            if (lettre && debut < 0) debut = k
            if (!lettre && debut >= 0) {
                out += Triple(l.texte.substring(debut, k), l.cases[debut][0], l.cases[k - 1][1]); debut = -1
            }
        }
        return out
    }

    /**
     * Lignes d'un paragraphe reconnu, avec le style lu sur l'image : famille (serif) et police de chaque lettre
     * (« Times-Bold », « Helvetica »...). Lignes inchangees si la lecture n'est pas possible.
     */
    fun enrichir(page: PDFPage, lignes: List<LigneTexte>): List<LigneTexte> {
        if (lignes.isEmpty() || lignes.any { it.cases.size != it.texte.length || kotlin.math.abs(it.dy) > 0.05f || it.dx < 0 }) return lignes
        var famille: Triple<String, String, Boolean>? = null
        val palette = ArrayList<Int>()
        val out = ArrayList<LigneTexte>()
        for (l in lignes) {
            val ms = mots(l)
            if (ms.isEmpty()) { out += l; continue }
            val zone = Rect(l.gauche - 1.2f, l.haut - 2.4f, l.x1 + 1.2f, l.bas + 2.4f)
            val (image, rgb) = masquePage(page, zone)
            val h0 = image.lig(l.haut - 0.5f); val h1 = image.lig(l.bas + 0.5f)
            // debut de l'encre de chaque mot (le cadre lu par l'OCR deborde un peu)
            val places = ms.map { (t, a, b) ->
                val c0 = (image.col(a) - 2).coerceAtLeast(0); val c1 = (image.col(b) + 3).coerceAtMost(image.w)
                var x = -1
                loop@ for (c in c0 until c1) for (y in h0 until h1) if (image.px[y * image.w + c]) { x = c; break@loop }
                Triple(t, if (x >= 0) (image.x0 + x) / Z else a, b)
            }
            val epImage = epaisseur(image, h0 = h0, h1 = h1)
            fun essai(nom: String): Pair<Float, Masque>? = try {
                val f = Font(nom)
                val tailles = places.filter { it.first.length >= 3 }.map { (t, a, b) -> (b - a) / (largeur(f, t).takeIf { it > 0 } ?: 1f) }
                val s = if (tailles.isNotEmpty()) tailles.sorted()[tailles.size / 2] else l.taille
                s to masqueTexte(zone, places.map { it.first to it.second }, f, s, l.base)
            } catch (_: Exception) { null }
            // la famille : choisie sur la premiere ligne, gardee pour les suivantes
            if (famille == null) {
                var meilleur = -1f
                for (fam in FAMILLES) for (nom in listOf(fam.first, fam.second)) {
                    val (_, m) = essai(nom) ?: continue
                    var sc = recouvrement(image, m, h0, h1)
                    val ep = epaisseur(m, h0 = h0, h1 = h1)
                    if (epImage > 0 && ep > 0) sc *= kotlin.math.exp(-kotlin.math.abs(kotlin.math.ln(epImage / ep)))
                    if (sc > meilleur) { meilleur = sc; famille = fam }
                }
            }
            val fam = famille ?: FAMILLES[0]
            val normal = essai(fam.first)?.second; val gras = essai(fam.second)?.second
            // le gras, mot par mot : epaisseur la plus proche de celle de la famille en gras ou en normal
            val grasMot = places.map { (_, a, b) ->
                val c0 = image.col(a); val c1 = maxOf(c0 + 1, image.col(b) + 1).coerceAtMost(image.w)
                val e = epaisseur(image, c0, c1, h0, h1)
                val en = normal?.let { epaisseur(it, c0, c1, h0, h1) } ?: 0f
                val eg = gras?.let { epaisseur(it, c0, c1, h0, h1) } ?: 0f
                e > 0 && en > 0 && eg > 0 && kotlin.math.abs(kotlin.math.ln(e / eg)) < kotlin.math.abs(kotlin.math.ln(e / en))
            }
            // couleur de chaque mot, lue sur l'image ; nuances tres proches (meme encre) : une seule couleur
            val couleurMot = places.map { (_, a, b) ->
                val c0 = image.col(a); val c1 = maxOf(c0 + 1, image.col(b) + 1).coerceAtMost(image.w)
                couleur(image, rgb, c0, c1, h0, h1)
            }.toMutableList()
            for (i in couleurMot.indices) {
                val c = couleurMot[i] ?: continue
                val proche = palette.firstOrNull { p -> listOf(16, 8, 0).all { sh -> kotlin.math.abs(((p shr sh) and 255) - ((c shr sh) and 255)) < 20 } }
                if (proche == null) palette += c else couleurMot[i] = proche
            }
            // police de chaque lettre ; espaces et ponctuation : gras si leurs deux voisins le sont
            val style = arrayOfNulls<Boolean>(l.texte.length)
            val teinte = arrayOfNulls<Int>(l.texte.length)
            var k = 0
            for ((i, m) in ms.withIndex()) {
                val d = l.texte.indexOf(m.first, k).takeIf { it >= 0 } ?: continue
                for (j in d until d + m.first.length) {
                    if (l.texte[j].isLetterOrDigit()) style[j] = grasMot[i]
                    teinte[j] = couleurMot[i]
                }
                k = d + m.first.length
            }
            for (j in teinte.indices) if (teinte[j] == null)       // espaces : la couleur d'a cote
                teinte[j] = (j - 1 downTo 0).firstNotNullOfOrNull { teinte[it] } ?: (j + 1 until teinte.size).firstNotNullOfOrNull { teinte[it] }
            val fontes = l.texte.indices.map { j ->
                val g = style[j] ?: run {
                    val av = (j - 1 downTo 0).firstNotNullOfOrNull { style[it] } ?: false
                    val ap = (j + 1 until style.size).firstNotNullOfOrNull { style[it] } ?: av
                    av && ap
                }
                // la couleur voyage avec le nom de la police : « Times-Bold#d11e26 »
                (if (g) fam.second else fam.first) + (teinte[j]?.let { "#%06x".format(it) } ?: "")
            }
            val c0 = teinte.firstNotNullOfOrNull { it }
            out += l.copy(fontes = fontes, serif = fam.third, gras = grasMot.count { it } * 2 > grasMot.size,
                          argb = c0 ?: l.argb)
        }
        return out
    }
}
