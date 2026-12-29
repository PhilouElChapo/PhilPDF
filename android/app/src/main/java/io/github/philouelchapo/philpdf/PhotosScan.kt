package io.github.philouelchapo.philpdf

import com.artifex.mupdf.fitz.ColorSpace
import com.artifex.mupdf.fitz.Cookie
import com.artifex.mupdf.fitz.DrawDevice
import com.artifex.mupdf.fitz.Matrix
import com.artifex.mupdf.fitz.Page
import com.artifex.mupdf.fitz.Pixmap
import com.artifex.mupdf.fitz.Rect

/**
 * Photos contenues dans une page numerisee (catalogue, prospectus : lunettes, produits...), une par une, comme
 * photos_dans_scan sous Windows. Une photo = une masse sombre ou coloree (monture, etui, objet), agrandie aux traits
 * fins qui la touchent ; le texte (fin, en petites lettres) et les filets de tableau n'en sont pas. La page doit avoir
 * ete reconnue (OCR) : les mots lus ecartent les grands titres et les bandeaux.
 */
object PhotosScan {
    fun photos(pg: Page, mots: List<Rect>, titres: List<Rect> = mots): List<Rect> {
        if (mots.size < 10) return emptyList()
        val b = pg.bounds
        val w = Math.ceil((b.x1 - b.x0).toDouble()).toInt(); val h = Math.ceil((b.y1 - b.y0).toDouble()).toInt()
        if (w < 50 || h < 50) return emptyList()
        val pix = Pixmap(ColorSpace.DeviceRGB, 0, 0, w, h, false)
        val gris = FloatArray(w * h); val sat = FloatArray(w * h); val teinte = FloatArray(w * h)
        try {
            pix.clear(255)
            val dev = DrawDevice(pix)
            try { pg.run(dev, Matrix(1f, 0f, 0f, 1f, -b.x0, -b.y0), null as Cookie?); dev.close() } finally { dev.destroy() }
            val s = pix.samples; val n = pix.numberOfComponents; val st = pix.stride
            for (y in 0 until h) for (x in 0 until w) {
                val o = y * st + x * n
                val r = (s[o].toInt() and 255).toFloat(); val g = (s[o + 1].toInt() and 255).toFloat(); val bl = (s[o + 2].toInt() and 255).toFloat()
                val mx = maxOf(r, g, bl); val mn = minOf(r, g, bl)
                gris[y * w + x] = 0.299f * r + 0.587f * g + 0.114f * bl
                sat[y * w + x] = if (mx > 0) 255f * (mx - mn) / mx else 0f
                teinte[y * w + x] = if (mx == mn) 0f else when (mx) {
                    r -> (60f * (g - bl) / (mx - mn) + 360f) % 360f
                    g -> 60f * (bl - r) / (mx - mn) + 120f
                    else -> 60f * (r - g) / (mx - mn) + 240f
                }
            }
        } finally { pix.destroy() }
        // masses : flou (deux passes de moyenne glissante de rayon 3, proche d'un flou gaussien de 3 pt)
        val gf = flou(flou(gris, w, h, 3), w, h, 3); val sf = flou(flou(sat, w, h, 3), w, h, 3)
        val fort = BooleanArray(w * h) { gf[it] < 150f || sf[it] > 80f }
        val fond = gris.copyOf().also { it.sort() }[(0.9 * (w * h - 1)).toInt()]
        var leger = BooleanArray(w * h) { gris[it] < fond - 18f || sat[it] > 35f }
        // filets de tableau (traits de 30 pt et plus, horizontaux ou verticaux) retires
        val filet = BooleanArray(w * h)
        for (y in 0 until h) { var x = 0; while (x < w) { if (leger[y * w + x]) { val d = x; while (x < w && leger[y * w + x]) x++; if (x - d >= 30) for (k in d until x) filet[y * w + k] = true } else x++ } }
        for (x in 0 until w) { var y = 0; while (y < h) { if (leger[y * w + x]) { val d = y; while (y < h && leger[y * w + x]) y++; if (y - d >= 30) for (k in d until y) filet[k * w + x] = true } else y++ } }
        leger = BooleanArray(w * h) { leger[it] && !filet[it] }
        leger = fermer(leger, w, h, 8)
        val (lf, sfb) = composantes(fort, w, h)
        val (ll, slb) = composantes(leger, w, h)
        val out = ArrayList<Rect>()
        for (i in sfb.indices) {
            val c = sfb[i]
            if (c[4] < 400 || (c[2] - c[0] > 0.9 * w && c[3] - c[1] > 0.9 * h)) continue
            var r = Rect(c[0].toFloat(), c[1].toFloat(), c[2].toFloat() + 1, c[3].toFloat() + 1)
            val vus = HashSet<Int>()
            for (y in c[1]..c[3]) for (x in c[0]..c[2]) { val k = ll[y * w + x]; if (k > 0) vus += k }
            for (k in vus) {                                       // branches, verres clairs...
                val e = slb[k - 1]
                if (e[2] - e[0] < 0.6 * w) r = union(r, Rect(e[0].toFloat(), e[1].toFloat(), e[2].toFloat() + 1, e[3].toFloat() + 1))
            }
            val aire = (r.x1 - r.x0) * (r.y1 - r.y0)
            val couvert = titres.sumOf { m -> inter(m, r).toDouble() }
            if (couvert > 0.35 * aire) continue                    // grand titre (« 02. LUNETTES LOUPES »)
            if (r.y1 - r.y0 < 80 && aplat(gris, sat, teinte, w, r)) continue   // bandeau d'une seule couleur (« Optique »)
            if (r.y1 - r.y0 < 60 && mots.any { m -> m.x0 >= r.x0 && m.x1 <= r.x1 && m.y0 >= r.y0 && m.y1 <= r.y1 }) continue   // bandeau
            out += r
        }
        var change = true
        while (change) {                                           // monture et etui proches : une seule photo
            change = false
            loop@ for (i in out.indices) for (j in i + 1 until out.size) {
                val a = out[i]; val o = out[j]
                if (o.x0 <= a.x1 + 8 && o.x1 >= a.x0 - 8 && o.y0 <= a.y1 + 8 && o.y1 >= a.y0 - 8) {
                    out[i] = union(a, o); out.removeAt(j); change = true; break@loop
                }
            }
        }
        return out.filter { (it.x1 - it.x0) >= 40 && (it.y1 - it.y0) >= 30 && (it.x1 - it.x0) * (it.y1 - it.y0) >= 2500 }
            .map { Rect(maxOf(b.x0, it.x0 + b.x0 - 8), maxOf(b.y0, it.y0 + b.y0 - 8), minOf(b.x1, it.x1 + b.x0 + 8), minOf(b.y1, it.y1 + b.y0 + 8)) }
    }

    /** Zone surtout faite d'un aplat d'une seule couleur vive (bandeau, pastille), pas une photo. */
    private fun aplat(gris: FloatArray, sat: FloatArray, teinte: FloatArray, w: Int, r: Rect): Boolean {
        var total = 0; var encre = 0; var vifs = 0
        val classes = IntArray(61)
        for (y in r.y0.toInt() until r.y1.toInt()) for (x in r.x0.toInt() until r.x1.toInt()) {
            val i = y * w + x; total++
            if (gris[i] < 235f || sat[i] > 40f) {
                encre++
                if (sat[i] > 80f) { vifs++; classes[(teinte[i] / 6f).toInt().coerceIn(0, 60)]++ }
            }
        }
        if (encre < 50 || encre < 0.55 * total || vifs < 0.6 * encre) return false
        val k = classes.indices.maxByOrNull { classes[it] } ?: return false
        val autour = (maxOf(0, k - 1)..minOf(60, k + 1)).sumOf { classes[it] }
        if (autour < 0.6 * encre) return false
        // un bandeau porte un texte clair au milieu (« Optique » en blanc) ; un objet d'une seule couleur, non
        val hh = (r.y1 - r.y0).toInt(); val ww = (r.x1 - r.x0).toInt()
        var n = 0; var clairs = 0
        for (y in (r.y0.toInt() + hh / 5) until (r.y1.toInt() - hh / 5)) for (x in (r.x0.toInt() + ww / 6) until (r.x1.toInt() - ww / 6)) {
            val i = y * w + x; n++
            if (gris[i] > 225f && sat[i] < 40f) clairs++
        }
        return n > 0 && clairs >= 0.015 * n
    }

    private fun union(a: Rect, o: Rect) = Rect(minOf(a.x0, o.x0), minOf(a.y0, o.y0), maxOf(a.x1, o.x1), maxOf(a.y1, o.y1))
    private fun inter(a: Rect, o: Rect): Float {
        val l = minOf(a.x1, o.x1) - maxOf(a.x0, o.x0); val t = minOf(a.y1, o.y1) - maxOf(a.y0, o.y0)
        return if (l > 0 && t > 0) l * t else 0f
    }

    private fun flou(v: FloatArray, w: Int, h: Int, r: Int): FloatArray {
        val t = FloatArray(w * h); val o = FloatArray(w * h)
        for (y in 0 until h) { var s = 0f; var n = 0
            for (x in -r until w + r) {
                if (x + r < w && x + r >= 0) { s += v[y * w + x + r]; n++ }
                if (x - r - 1 >= 0 && x - r - 1 < w) { s -= v[y * w + x - r - 1]; n-- }
                if (x in 0 until w) t[y * w + x] = s / maxOf(1, n)
            } }
        for (x in 0 until w) { var s = 0f; var n = 0
            for (y in -r until h + r) {
                if (y + r < h && y + r >= 0) { s += t[(y + r) * w + x]; n++ }
                if (y - r - 1 >= 0 && y - r - 1 < h) { s -= t[(y - r - 1) * w + x]; n-- }
                if (y in 0 until h) o[y * w + x] = s / maxOf(1, n)
            } }
        return o
    }

    /** Fermeture (dilatation puis erosion) par un carre de cote k : relie les traits proches. */
    private fun fermer(m: BooleanArray, w: Int, h: Int, k: Int): BooleanArray {
        fun passe(src: BooleanArray, dil: Boolean): BooleanArray {
            val a = k / 2; val b = k - 1 - a
            val t = BooleanArray(w * h); val o = BooleanArray(w * h)
            for (y in 0 until h) for (x in 0 until w) {
                var r = !dil
                for (d in -a..b) { val xx = x + d; val v = if (xx in 0 until w) src[y * w + xx] else !dil; if (dil && v) { r = true; break }; if (!dil && !v) { r = false; break } }
                t[y * w + x] = r
            }
            for (y in 0 until h) for (x in 0 until w) {
                var r = !dil
                for (d in -a..b) { val yy = y + d; val v = if (yy in 0 until h) t[yy * w + x] else !dil; if (dil && v) { r = true; break }; if (!dil && !v) { r = false; break } }
                o[y * w + x] = r
            }
            return o
        }
        return passe(passe(m, true), false)
    }

    /** Composantes connexes (8 voisins) : etiquette par pixel (0 = fond) et [x0, y0, x1, y1, aire] de chacune. */
    private fun composantes(m: BooleanArray, w: Int, h: Int): Pair<IntArray, List<IntArray>> {
        val lab = IntArray(w * h); val stats = ArrayList<IntArray>(); val pile = IntArray(w * h)
        for (p in 0 until w * h) {
            if (!m[p] || lab[p] != 0) continue
            val id = stats.size + 1; val s = intArrayOf(w, h, 0, 0, 0)
            var top = 0; pile[top++] = p; lab[p] = id
            while (top > 0) {
                val q = pile[--top]; val x = q % w; val y = q / w
                if (x < s[0]) s[0] = x; if (y < s[1]) s[1] = y; if (x > s[2]) s[2] = x; if (y > s[3]) s[3] = y; s[4]++
                for (dy in -1..1) for (dx in -1..1) {
                    val nx = x + dx; val ny = y + dy
                    if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue
                    val r = ny * w + nx
                    if (m[r] && lab[r] == 0) { lab[r] = id; pile[top++] = r }
                }
            }
            stats += s
        }
        return lab to stats
    }
}
