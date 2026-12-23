package io.github.philouelchapo.philpdf

/** Lecture minimale d'une police TrueType : longueur des donnees de chaque glyphe (table loca). Un glyphe de
 *  longueur nulle n'est pas dessine (espace, ou glyphe retire quand la police a ete reduite). */
object PolicesTrueType {
    fun longueurs(b: ByteArray): IntArray? {
        fun u16(o: Int) = ((b[o].toInt() and 255) shl 8) or (b[o + 1].toInt() and 255)
        fun u32(o: Int) = (u16(o).toLong() shl 16 or u16(o + 2).toLong()).toInt()
        if (b.size < 12) return null
        val n = u16(4)
        var head = -1; var loca = -1; var maxp = -1; var locaLong = 0
        for (i in 0 until n) {
            val o = 12 + 16 * i
            if (o + 16 > b.size) return null
            val tag = String(b, o, 4, Charsets.ISO_8859_1)
            val off = u32(o + 8); val len = u32(o + 12)
            when (tag) { "head" -> head = off; "loca" -> { loca = off; locaLong = len }; "maxp" -> maxp = off }
        }
        if (head < 0 || loca < 0 || maxp < 0 || head + 52 > b.size || maxp + 6 > b.size) return null
        val long = u16(head + 50) == 1
        val nb = u16(maxp + 4)
        val pas = if (long) 4 else 2
        if (loca + (nb + 1) * pas > b.size || (nb + 1) * pas > locaLong) return null
        fun pos(i: Int) = if (long) u32(loca + 4 * i) else 2 * u16(loca + 2 * i)
        return IntArray(nb) { pos(it + 1) - pos(it) }
    }
}
