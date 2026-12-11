package io.github.philouelchapo.philpdf

/**
 * Effacer une zone de la page : de quoi la remplir une fois le contenu retire (meme calcul que moteur/effacer.py
 * sous Windows).
 * - « fond » : la couleur du fond autour du rectangle (mediane d'un liseré pris juste a l'exterieur) ;
 * - « blanc » : rien (zone blanche) ;
 * - « couleur » : une couleur choisie (palette ou pipette) ;
 * - « reconstituer » : le fond refait a partir des pixels voisins (degrade, papier jauni, photo, scan).
 * Les pixels sont en ARGB (Bitmap.getPixels).
 */
object EffacerFond {
    val MODES = listOf("fond", "blanc", "couleur", "reconstituer")

    /** Couleur RGB (0xRRGGBB) mediane des pixels hors du rectangle [x0, x1[ x [y0, y1[ (bord d'un pixel ecarte). */
    fun couleurFond(px: IntArray, w: Int, h: Int, x0: Int, y0: Int, x1: Int, y1: Int): Int {
        val r = ArrayList<Int>(); val g = ArrayList<Int>(); val b = ArrayList<Int>()
        for (y in 0 until h) for (x in 0 until w) {
            if (x >= x0 - 1 && x < x1 + 1 && y >= y0 - 1 && y < y1 + 1) continue    // l'interieur ne compte pas
            val c = px[y * w + x]
            r += (c shr 16) and 255; g += (c shr 8) and 255; b += c and 255
        }
        if (r.isEmpty()) return 0xFFFFFF
        fun med(l: ArrayList<Int>): Int { l.sort(); return l[l.size / 2] }
        return (med(r) shl 16) or (med(g) shl 8) or med(b)
    }

    /** Remplit [x0, x1[ x [y0, y1[ a partir des quatre bords exterieurs (carreau de Coons) : degrades et fonds
     *  reguliers sont prolonges sans cassure. */
    fun coons(px: IntArray, w: Int, h: Int, x0: Int, y0: Int, x1: Int, y1: Int, bord: Int = 3) {
        val ww = x1 - x0; val hh = y1 - y0
        if (ww <= 0 || hh <= 0) return
        fun canal(c: Int, k: Int) = ((c shr (16 - 8 * k)) and 255).toFloat()
        // moyenne de quelques pixels juste dehors, ligne (haut / bas) ou colonne (gauche / droite) ; null si hors image
        fun ligne(ya: Int, yb: Int): Array<FloatArray>? {
            val a = maxOf(0, ya); val b = minOf(h, yb)
            if (b <= a) return null
            return Array(ww) { i -> FloatArray(3) { k -> var s = 0f; for (y in a until b) s += canal(px[y * w + x0 + i], k); s / (b - a) } }
        }
        fun colonne(xa: Int, xb: Int): Array<FloatArray>? {
            val a = maxOf(0, xa); val b = minOf(w, xb)
            if (b <= a) return null
            return Array(hh) { j -> FloatArray(3) { k -> var s = 0f; for (x in a until b) s += canal(px[(y0 + j) * w + x], k); s / (b - a) } }
        }
        fun moyenne(t: Array<FloatArray>) = FloatArray(3) { k -> t.sumOf { it[k].toDouble() }.toFloat() / t.size }
        var T = ligne(y0 - bord, y0); var B = ligne(y1, y1 + bord)
        var L = colonne(x0 - bord, x0); var R = colonne(x1, x1 + bord)
        if (T == null) T = B
        if (B == null) B = T
        if (L == null) L = R
        if (R == null) R = L
        if (T == null && L == null) return
        if (T == null) { val m = moyenne(L!!); T = Array(ww) { m.copyOf() }; B = T }
        if (L == null) { val m = moyenne(T); L = Array(hh) { m.copyOf() }; R = L }
        val t = T; val bb = B!!; val l = L; val rr = R!!
        val tl = FloatArray(3) { (t[0][it] + l[0][it]) / 2 }; val tr = FloatArray(3) { (t[ww - 1][it] + rr[0][it]) / 2 }
        val bl = FloatArray(3) { (bb[0][it] + l[hh - 1][it]) / 2 }; val br = FloatArray(3) { (bb[ww - 1][it] + rr[hh - 1][it]) / 2 }
        for (j in 0 until hh) {
            val v = if (hh > 1) j.toFloat() / (hh - 1) else 0f
            for (i in 0 until ww) {
                val u = if (ww > 1) i.toFloat() / (ww - 1) else 0f
                var c = 0xFF000000.toInt()
                for (k in 0 until 3) {
                    val x = (1 - v) * t[i][k] + v * bb[i][k] + (1 - u) * l[j][k] + u * rr[j][k] -
                        ((1 - u) * (1 - v) * tl[k] + u * (1 - v) * tr[k] + (1 - u) * v * bl[k] + u * v * br[k])
                    c = c or (x.toInt().coerceIn(0, 255) shl (16 - 8 * k))
                }
                px[(y0 + j) * w + x0 + i] = c
            }
        }
    }
}
