package io.github.philouelchapo.philpdf

import android.content.Context
import android.graphics.Bitmap
import com.artifex.mupdf.fitz.Font
import com.artifex.mupdf.fitz.PDFDocument
import com.artifex.mupdf.fitz.PDFPage
import com.googlecode.tesseract.android.TessBaseAPI
import java.io.File

/**
 * Reconnaissance du texte des pages scannees (OCR), comme PhilPDF Windows : Tesseract, langue francaise, sur le
 * telephone (rien n'est envoye). Le texte reconnu est pose INVISIBLE sur l'image, a la place de chaque mot : la page
 * garde son aspect, mais on peut chercher, copier, et modifier le texte (« Modifier le texte » efface alors aussi les
 * lettres de l'image sous la ligne).
 */
object Ocr {
    /** Nom de la police du texte reconnu : « Modifier le texte » la reconnait (lettres de l'image a effacer aussi). */
    const val POLICE = "PhilOCR"

    /** Mot reconnu, dans le repere de la page (ou de l'image avant mise a l'echelle) : boite droite (x0..y1), et pour
     *  le placer : debut de la ligne de base (ox, oy), sens d'ecriture (dx, dy), vers le haut des lettres (ux, uy),
     *  longueur et hauteur. Un mot tourne (livret plie, texte vertical) a un sens autre que (1, 0). */
    data class Mot(val texte: String, val x0: Float, val y0: Float, val x1: Float, val y1: Float,
                   val ox: Float, val oy: Float, val dx: Float, val dy: Float, val ux: Float, val uy: Float,
                   val l: Float, val h: Float, val confiance: Float) {
        fun echelle(k: Float) = Mot(texte, x0 * k, y0 * k, x1 * k, y1 * k, ox * k, oy * k, dx, dy, ux, uy, l * k, h * k, confiance)
    }

    /** Langues proposees (code Tesseract, nom, taille approximative a telecharger). Le francais est livre avec l'appli. */
    data class Langue(val code: String, val nomFr: String, val mo: Float, val iso: String) {
        /** Nom de la langue dans la langue du telephone (Français, English, Español…). */
        val nom: String get() = java.util.Locale(iso).getDisplayLanguage(java.util.Locale.getDefault())
            .replaceFirstChar { it.titlecase(java.util.Locale.getDefault()) }.ifBlank { nomFr }
    }
    val LANGUES = listOf(
        Langue("fra", "Français", 1.1f, "fr"), Langue("eng", "Anglais", 4.0f, "en"), Langue("spa", "Espagnol", 2.2f, "es"),
        Langue("ita", "Italien", 2.4f, "it"), Langue("deu", "Allemand", 1.5f, "de"), Langue("por", "Portugais", 1.9f, "pt"),
        Langue("nld", "Néerlandais", 1.8f, "nl"))

    private fun dossier(ctx: Context) = File(ctx.filesDir, "tesseract")
    private fun fichier(ctx: Context, code: String) = File(dossier(ctx), "tessdata/$code.traineddata")

    fun disponible(ctx: Context, code: String) = code == "fra" || fichier(ctx, code).let { it.exists() && it.length() > 0 }

    /** Langues choisies la derniere fois ; au depart : le francais, et la langue du telephone si elle est proposee. */
    fun choisies(ctx: Context): List<String> {
        ctx.getSharedPreferences("ocr", Context.MODE_PRIVATE).getString("langues", null)?.split("+")?.filter { c -> LANGUES.any { it.code == c } }
            ?.takeIf { it.isNotEmpty() }?.let { return it }
        val tel = java.util.Locale.getDefault().language
        return (listOf("fra") + listOfNotNull(LANGUES.firstOrNull { it.iso == tel }?.code)).distinct()
    }
    /** Chercher aussi le texte couche ou a l'envers (livret plie, texte vertical) : plus lent. */
    fun tourne(ctx: Context) = ctx.getSharedPreferences("ocr", Context.MODE_PRIVATE).getBoolean("tourne", false)
    fun retenirTourne(ctx: Context, oui: Boolean) = ctx.getSharedPreferences("ocr", Context.MODE_PRIVATE).edit().putBoolean("tourne", oui).apply()
    fun retenir(ctx: Context, codes: List<String>) =
        ctx.getSharedPreferences("ocr", Context.MODE_PRIVATE).edit().putString("langues", codes.joinToString("+")).apply()

    /** Telecharge le modele d'une langue (projet Tesseract, version rapide) ; une seule fois, garde ensuite. */
    fun telecharger(ctx: Context, code: String) {
        if (disponible(ctx, code)) return
        val f = fichier(ctx, code); f.parentFile?.mkdirs()
        val tmp = File(f.parentFile, "$code.part")
        var url = java.net.URL("https://github.com/tesseract-ocr/tessdata_fast/raw/main/$code.traineddata")
        repeat(5) {                                          // github -> raw.githubusercontent.com (redirections)
            val c = url.openConnection() as java.net.HttpURLConnection
            c.instanceFollowRedirects = false; c.connectTimeout = 10000; c.readTimeout = 30000
            when (c.responseCode) {
                in 300..399 -> { url = java.net.URL(url, c.getHeaderField("Location")); c.disconnect() }
                200 -> {
                    c.inputStream.use { e -> tmp.outputStream().use { e.copyTo(it) } }
                    if (tmp.length() < 100_000) { tmp.delete(); throw IllegalStateException(Textes.t(R.string.err_langue_incomplete)) }
                    tmp.renameTo(f)
                    Journal.ecrire("ocr", "langue $code téléchargée (${f.length() / 1024} Ko)")
                    return
                }
                else -> throw IllegalStateException(Textes.t(R.string.err_telechargement_refuse, c.responseCode))
            }
        }
        throw IllegalStateException(Textes.t(R.string.err_telechargement))
    }

    private fun donnees(ctx: Context): String {
        val f = fichier(ctx, "fra")
        if (!f.exists() || f.length() == 0L) {
            f.parentFile?.mkdirs()
            ctx.assets.open("tessdata/fra.traineddata").use { e -> f.outputStream().use { e.copyTo(it) } }
        }
        return dossier(ctx).absolutePath
    }

    /** Mots reconnus dans l'image, lue tournee de « rotation » degres (0, 90, 180, 270 : texte couche ou a l'envers).
     *  Les positions sont rendues dans le repere de l'image d'origine. */
    fun mots(ctx: Context, bm: Bitmap, langues: String = "fra", rotation: Int = 0): List<Mot> {
        val w = bm.width.toFloat(); val hh = bm.height.toFloat()
        val img = if (rotation == 0) bm
            else Bitmap.createBitmap(bm, 0, 0, bm.width, bm.height, android.graphics.Matrix().apply { postRotate(rotation.toFloat()) }, true)
        // point de l'image tournee -> point de l'image d'origine
        fun orig(u: Float, v: Float): Pair<Float, Float> = when (rotation) {
            90 -> v to hh - u
            180 -> w - u to hh - v
            270 -> w - v to u
            else -> u to v
        }
        val t = TessBaseAPI()
        try {
            if (!t.init(donnees(ctx), langues)) throw IllegalStateException(Textes.t(R.string.err_langue_introuvable, langues))
            t.pageSegMode = TessBaseAPI.PageSegMode.PSM_AUTO
            t.setImage(img)
            t.getUTF8Text()                                  // lance la reconnaissance
            val out = ArrayList<Mot>()
            val it = t.resultIterator ?: return out
            try {
                it.begin()
                do {
                    val texte = it.getUTF8Text(TessBaseAPI.PageIteratorLevel.RIL_WORD)?.trim() ?: continue
                    if (texte.none { c -> c.isLetterOrDigit() }) continue
                    val conf = it.confidence(TessBaseAPI.PageIteratorLevel.RIL_WORD)
                    val r = it.getBoundingRect(TessBaseAPI.PageIteratorLevel.RIL_WORD)
                    val h = (r.bottom - r.top).toFloat().coerceAtLeast(1f); val l = (r.right - r.left).toFloat().coerceAtLeast(1f)
                    val base = r.bottom - h * 0.18f
                    val (sx, sy) = orig(r.left.toFloat(), base)
                    val (ex, ey) = orig(r.right.toFloat(), base)
                    val (tx, ty) = orig(r.left.toFloat(), base - h)
                    val coins = listOf(orig(r.left.toFloat(), r.top.toFloat()), orig(r.right.toFloat(), r.top.toFloat()),
                        orig(r.left.toFloat(), r.bottom.toFloat()), orig(r.right.toFloat(), r.bottom.toFloat()))
                    out += Mot(texte, coins.minOf { it.first }, coins.minOf { it.second }, coins.maxOf { it.first }, coins.maxOf { it.second },
                        sx, sy, (ex - sx) / l, (ey - sy) / l, (tx - sx) / h, (ty - sy) / h, l, h, conf)
                } while (it.next(TessBaseAPI.PageIteratorLevel.RIL_WORD))
            } finally { it.delete() }
            return out
        } finally { t.recycle(); if (img !== bm) img.recycle() }
    }

    /** Largeurs d'Helvetica (codes 32 a 255, WinAnsi), en millemes de corps. */
    private val LARGEURS = intArrayOf(278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584, 0, 556, 278, 222, 556, 333, 1000, 556, 556, 333, 1000, 667, 333, 1000, 278, 611, 278, 278, 222, 222, 333, 333, 350, 556, 1000, 333, 1000, 500, 333, 944, 278, 500, 667, 278, 333, 556, 556, 556, 556, 260, 556, 333, 737, 370, 556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 556, 537, 278, 333, 333, 365, 556, 834, 834, 834, 611, 667, 667, 667, 667, 667, 667, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722, 778, 778, 778, 778, 778, 584, 778, 722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 500, 556, 556, 556, 556, 278, 278, 278, 278, 556, 556, 556, 556, 556, 556, 556, 584, 611, 556, 556, 556, 556, 500, 556, 500)

    /** « PhilOCR-Helvetica » n'est pas une des 14 polices standard : sans descripteur ni largeurs, Acrobat la refuse
     *  (« La police PhilOCR-Helvetica contient un /BBox erroné »). Mesures d'Helvetica, la police affichee. */
    fun completerPolice(pdf: PDFDocument, fobj: com.artifex.mupdf.fitz.PDFObject) {
        val desc = pdf.newDictionary()
        desc.put("Type", pdf.newName("FontDescriptor"))
        desc.put("FontName", pdf.newName(fobj.get("BaseFont").asName() ?: "PhilOCR-Helvetica"))
        desc.put("Flags", 32)
        val bb = pdf.newArray(); for (v in intArrayOf(-166, -225, 1000, 931)) bb.push(v)
        desc.put("FontBBox", bb)
        desc.put("ItalicAngle", 0); desc.put("Ascent", 718); desc.put("Descent", -207)
        desc.put("CapHeight", 718); desc.put("XHeight", 523); desc.put("StemV", 88)
        fobj.put("FontDescriptor", pdf.addObject(desc))
        fobj.put("FirstChar", 32); fobj.put("LastChar", 255)
        val w = pdf.newArray(); for (v in LARGEURS) w.push(v)
        fobj.put("Widths", w)
    }

    /** Police de texte reconnu laissee incomplete par une version precedente. */
    fun policeIncomplete(f: com.artifex.mupdf.fitz.PDFObject): Boolean =
        f.isDictionary && (f.get("BaseFont").asName() ?: "").startsWith("PhilOCR") && f.get("Subtype").asName() == "Type1" &&
            f.get("FontDescriptor").isNull && f.get("FontFile").isNull

    /** Pose le texte reconnu, invisible, sur la page (mots en points de la page, y vers le bas). */
    fun poser(pdf: PDFDocument, page: PDFPage, mots: List<Mot>) {
        if (mots.isEmpty()) return
        val pobj = page.getObject()
        var res = pobj.get("Resources")
        if (res.isNull) { res = pobj.getInheritable("Resources"); if (res.isNull) res = pdf.newDictionary(); pobj.put("Resources", res) }
        var fonts = res.get("Font")
        if (fonts.isNull) { fonts = pdf.newDictionary(); res.put("Font", fonts) }
        var nom = POLICE; var i = 1
        while (!fonts.get(nom).isNull) nom = POLICE + (i++)
        val police = Font("Helvetica")
        val fobj = pdf.addSimpleFont(police, Font.SIMPLE_ENCODING_LATIN)
        fobj.put("BaseFont", pdf.newName("PhilOCR-Helvetica"))   // « Modifier le texte » reconnait ainsi le texte reconnu
        completerPolice(pdf, fobj)                                // sans quoi Acrobat refuse : « /BBox erroné »
        fonts.put(nom, fobj)
        val cp = java.nio.charset.Charset.forName("windows-1252")
        val inv = page.getTransform().invert()
        val flux = StringBuilder("q BT 3 Tr\n")             // 3 Tr : texte invisible (l'image reste ce qu'on voit)
        // vecteur de la page (y vers le bas) -> repere PDF (y vers le haut)
        fun vec(x: Float, y: Float): Pair<Float, Float> = (x * inv.a + y * inv.c) to (x * inv.b + y * inv.d)
        // mots a l'endroit d'une meme ligne : meme taille et meme ligne de base, de gauche a droite. Sinon chaque mot
        // forme sa propre ligne de texte et « Modifier le texte » n'en trouve qu'un morceau (comme sous Windows)
        val droits = mots.filter { kotlin.math.abs(it.dy) < 0.05f && it.dx > 0 }
        val lignes = ArrayList<MutableList<Mot>>()
        for (m in droits.sortedBy { (it.y0 + it.y1) / 2 }) {
            val c = (m.y0 + m.y1) / 2
            val l = lignes.lastOrNull()
            if (l != null && kotlin.math.abs(c - l.map { (it.y0 + it.y1) / 2 }.average().toFloat()) < 0.5f * maxOf(m.h, l.maxOf { it.h })) l += m
            else lignes += mutableListOf(m)
        }
        val reglage = HashMap<Mot, Pair<Float, Float>>()        // mot -> (taille, ligne de base) communes a sa ligne
        for (l in lignes) {
            val hs = l.map { it.h }.sorted(); val bs = l.map { it.oy }.sorted()
            for (m in l) reglage[m] = hs[hs.size / 2] to bs[bs.size / 2]
        }
        val ordre = lignes.flatMap { l -> l.sortedBy { it.x0 } } + mots.filter { it !in reglage }
        for (m0 in ordre) {
            val r = reglage[m0]
            val m = if (r != null) m0.copy(h = r.first, oy = r.second) else m0
            val taille = m.h * 0.95f
            val naturel = m.texte.sumOf { c -> police.advanceGlyph(police.encodeCharacter(c.code), false).toDouble() }.toFloat() * taille
            val tz = if (naturel > 0) (100f * m.l / naturel).coerceIn(20f, 400f) else 100f
            val (ax, ay) = vec(m.dx, m.dy)
            val (bx, by) = vec(m.ux, m.uy)
            val ox = m.ox * inv.a + m.oy * inv.c + inv.e
            val oy = m.ox * inv.b + m.oy * inv.d + inv.f
            val hex = m.texte.toByteArray(cp).joinToString("") { "%02X".format(it.toInt() and 255) }
            flux.append("/$nom ${f(taille)} Tf ${f(tz)} Tz ${f(ax)} ${f(ay)} ${f(bx)} ${f(by)} ${f(ox)} ${f(oy)} Tm <$hex> Tj\n")
        }
        flux.append("ET Q\n")
        val contenu = pobj.get("Contents")
        val tableau = pdf.newArray()
        tableau.ajouter(pdf.addStream("q\n"))
        // contenu d'origine (un flux ou une liste de flux) ; debris laisses par une version precedente : ecartes
        if (contenu.isArray) { for (k in 0 until contenu.size()) contenu.get(k).takeIf { it.isIndirect }?.let { tableau.ajouter(it) } }
        else if (!contenu.isNull) tableau.ajouter(contenu)
        tableau.ajouter(pdf.addStream("Q\n"))
        tableau.ajouter(pdf.addStream(flux.toString()))
        pobj.put("Contents", tableau)
        pobj.put("PhilPDF_OCR", true)                     // « Modifier le texte » effacera aussi les lettres de l'image
    }

    private fun f(v: Float) = String.format(java.util.Locale.US, "%.3f", v)
}
