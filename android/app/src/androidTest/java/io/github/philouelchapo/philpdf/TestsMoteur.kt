package io.github.philouelchapo.philpdf

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Typeface
import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.artifex.mupdf.fitz.Buffer
import com.artifex.mupdf.fitz.Document
import com.artifex.mupdf.fitz.Font
import com.artifex.mupdf.fitz.Image
import com.artifex.mupdf.fitz.PDFDocument
import com.artifex.mupdf.fitz.PDFPage
import com.artifex.mupdf.fitz.Point
import com.artifex.mupdf.fitz.Rect
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.ByteArrayOutputStream
import java.io.File

/**
 * Essais sur un telephone (simule par GitHub a chaque fabrication) : ce que PhilPDF ecrit dans un PDF est relu apres
 * enregistrement. Ils attrapent les defauts de la bibliotheque MuPDF Java (objet libere deux fois, champ en double,
 * fonction absente) avant qu'ils n'arrivent sur un vrai telephone. Un essai qui echoue bloque la publication.
 */
@RunWith(AndroidJUnit4::class)
class TestsMoteur {
    private val ctx: Context = InstrumentationRegistry.getInstrumentation().targetContext
    private val dossier = File(ctx.cacheDir, "essais").apply { mkdirs() }

    /** Ramasse-miettes : les objets Java liberes trop tot se voient alors (debris, plantage). */
    private fun nettoyer() { repeat(3) { System.gc(); System.runFinalization(); Thread.sleep(50) } }

    private fun police(pdf: PDFDocument, base: String) = pdf.addSimpleFont(Font(base), Font.SIMPLE_ENCODING_LATIN)

    /** PDF d'essai : une page A4 avec du texte (Helvetica gras et normal sur la meme ligne). */
    private fun pdfTexte(nom: String): File {
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val fonts = pdf.newDictionary()
        fonts.put("F1", police(pdf, "Helvetica-Bold"))
        fonts.put("F2", police(pdf, "Helvetica"))
        res.put("Font", fonts)
        val contenu = "BT /F1 12 Tf 72 720 Td (Mode de paiement : ) Tj /F2 12 Tf (Virement bancaire) Tj ET\n" +
            "BT /F2 12 Tf 72 690 Td (73 boulevard de la Republique) Tj ET"
        val page = pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, contenu)
        pdf.insertPage(-1, page)
        val f = File(dossier, nom)
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        return f
    }

    /** PDF d'essai « scanne » : le texte n'est qu'une image. */
    private fun pdfImage(nom: String, texte: String, aLEnvers: Boolean = false): File {
        val bm = Bitmap.createBitmap(1654, 400, Bitmap.Config.ARGB_8888)
        val c = Canvas(bm)
        c.drawColor(android.graphics.Color.WHITE)
        if (aLEnvers) c.rotate(180f, bm.width / 2f, bm.height / 2f)
        c.drawText(texte, 80f, 240f, Paint().apply { textSize = 110f; isAntiAlias = true; typeface = Typeface.DEFAULT_BOLD })
        val png = ByteArrayOutputStream().also { bm.compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val xo = pdf.newDictionary()
        xo.put("Im0", pdf.addImage(Image(png)))
        res.put("XObject", xo)
        val page = pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, "q 523 0 0 126 36 600 cm /Im0 Do Q")
        pdf.insertPage(-1, page)
        val f = File(dossier, nom)
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        return f
    }

    private fun ouvrir(f: File) = runBlocking { DocumentPdf.ouvrir(ctx, Uri.fromFile(f)) }

    private fun enregistrer(d: DocumentPdf, nom: String): File = runBlocking { d.ecrire(File(dossier, nom)) }

    private fun texte(f: File): String {
        val d = Document.openDocument(f.absolutePath)
        try {
            return (0 until d.countPages()).joinToString("\n") { n ->
                val p = d.loadPage(n); try { val st = p.toStructuredText(); try { st.asText() } finally { st.destroy() } } finally { p.destroy() }
            }
        } finally { d.destroy() }
    }

    /** Aucun debris (texte a la place d'un objet) dans les tableaux de la page et du formulaire. */
    private fun sansDebris(f: File) {
        val d = Document.openDocument(f.absolutePath) as PDFDocument
        try {
            for (n in 0 until d.countPages()) {
                val po = d.findPage(n)
                for (cle in listOf("Annots", "Contents")) {
                    val a = po.get(cle)
                    if (a.isArray) for (i in 0 until a.size()) assertTrue("page ${n + 1}, $cle[$i] : debris ${a.get(i)}",
                        a.get(i).isIndirect || a.get(i).isDictionary)
                }
            }
            val champs = d.getTrailer().get("Root").get("AcroForm").get("Fields")
            if (champs.isArray) for (i in 0 until champs.size()) assertTrue("Fields[$i] : ${champs.get(i)}", champs.get(i).isIndirect)
        } finally { d.destroy() }
    }

    /** Le dessin d'origine de la page est toujours la (images, texte) : rien n'est perdu a l'enregistrement. */
    private fun contenuGarde(f: File, attendu: String) {
        val d = Document.openDocument(f.absolutePath) as PDFDocument
        try {
            val c = d.findPage(0).get("Contents")
            val flux = if (c.isArray) (0 until c.size()).map { c.get(it) } else listOf(c)
            val tout = flux.joinToString("\n") { x -> try { String(x.readStream(), Charsets.ISO_8859_1) } catch (_: Exception) { "" } }
            assertTrue("contenu d'origine perdu (« $attendu » absent)", tout.contains(attendu))
        } finally { d.destroy() }
    }

    // ------------------------------------------------------------------ bibliotheque MuPDF Java
    @Test fun ajoutAUnTableauSansDebris() {
        val pdf = PDFDocument()
        val tableau = pdf.newArray()
        repeat(20) { tableau.ajouter(pdf.addStream("q Q % flux $it\n")) }
        val racine = pdf.getTrailer().get("Root")
        racine.put("EssaiPhilPDF", objetIndirect(pdf, tableau))
        nettoyer()
        val f = File(dossier, "tableau.pdf")
        pdf.addPage(Rect(0f, 0f, 100f, 100f), 0, pdf.newDictionary(), "").let { pdf.insertPage(-1, it) }
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = Document.openDocument(f.absolutePath) as PDFDocument
        try {
            val t = d.getTrailer().get("Root").get("EssaiPhilPDF")
            assertEquals(20, t.size())
            for (i in 0 until 20) {
                assertTrue("element $i : ${t.get(i)}", t.get(i).isIndirect)
                assertTrue(String(t.get(i).readStream()).contains("flux $i"))
            }
        } finally { d.destroy() }
    }

    @Test fun objetIndirectEstUneReference() {
        val pdf = PDFDocument()
        val ref = objetIndirect(pdf, pdf.newDictionary().also { it.put("Essai", 1) })
        assertTrue(ref.isIndirect)
        assertEquals(1, ref.get("Essai").asInteger())
        pdf.destroy()
    }

    // ------------------------------------------------------------------ formulaires
    @Test fun champsCreesUneSeuleFois() {
        val d = ouvrir(pdfTexte("champs.pdf"))
        runBlocking {
            assertTrue(d.creerChamps(listOf(
                ChampDetecte(0, "texte", Rect(300f, 100f, 500f, 120f), "Nom"),
                ChampDetecte(0, "case", Rect(300f, 140f, 314f, 154f), "Accord"),
                ChampDetecte(0, "liste", Rect(300f, 170f, 450f, 190f), "Ville", choix = listOf("Nice", "Cannes", "Antibes")),
                ChampDetecte(0, "signature", Rect(300f, 220f, 480f, 270f), "Signature"))))
        }
        nettoyer()
        val f = enregistrer(d, "champs-ecrits.pdf")
        sansDebris(f)
        val p = Document.openDocument(f.absolutePath) as PDFDocument
        try {
            val annots = p.findPage(0).get("Annots")
            val champs = p.getTrailer().get("Root").get("AcroForm").get("Fields")
            assertEquals(4, annots.size())
            assertEquals(4, champs.size())
            for (i in 0 until 4) assertEquals("champ $i : meme objet dans la page et dans le formulaire",
                annots.get(i).asIndirect(), champs.get(i).asIndirect())
            val pg = p.loadPage(0) as PDFPage
            try { assertEquals(listOf("Nom", "Accord", "Ville", "Signature"), pg.widgets.map { it.name }) } finally { pg.destroy() }
        } finally { p.destroy() }
    }

    @Test fun proprietesBoutonEtOrdre() {
        val d = ouvrir(pdfTexte("proprietes.pdf"))
        runBlocking {
            d.creerChamps(listOf(ChampDetecte(0, "texte", Rect(300f, 100f, 500f, 120f), "Nom"),
                ChampDetecte(0, "liste", Rect(300f, 170f, 450f, 190f), "Ville", choix = listOf("Nice", "Cannes", "Antibes")),
                ChampDetecte(0, "case", Rect(300f, 140f, 314f, 154f), "Accord")))
            val nom = d.champA(0, Point(400f, 110f))!!
            val (p0, _) = d.proprietesChamp(nom)!!
            p0.obligatoire = true; p0.info = "Votre nom"; p0.maxlen = 20; p0.alignement = 1; p0.police = "TiRo"; p0.taille = 11f
            assertTrue(d.ecrireReglesChamp(nom, Regles.vide(), null, p0))
            val ville = d.champA(0, Point(400f, 180f))!!
            val (p1, _) = d.proprietesChamp(ville)!!
            p1.trier = true; p1.defaut = "Cannes"; p1.libre = true
            assertTrue(d.ecrireReglesChamp(ville, Regles.vide(), listOf("Nice", "Cannes", "Antibes"), p1))
            assertTrue("saisie libre vue au remplissage", d.champA(0, Point(400f, 180f))!!.libre)
            assertTrue(d.remplir(d.champA(0, Point(400f, 180f))!!, "Grasse") == null)
            val accord = d.champA(0, Point(307f, 147f))!!
            val (p2, _) = d.proprietesChamp(accord)!!
            p2.style = "etoile"; p2.valeurCochee = "OK"; p2.cocheeDefaut = true
            assertTrue(d.ecrireReglesChamp(accord, Regles.vide(), null, p2))
            assertTrue(d.creerBouton(0, Rect(300f, 300f, 420f, 324f), "Imprimer", org.json.JSONObject().put("genre", "imprimer")))
            // proprietes du bouton changees ensuite : il doit rester bleu (le moteur le redessinait en blanc)
            val bouton = d.champA(0, Point(360f, 312f))!!
            val (pb, _) = d.proprietesChamp(bouton)!!
            pb.info = "Imprimer le formulaire"
            assertTrue(d.ecrireReglesChamp(bouton, Regles.vide().put("action", org.json.JSONObject().put("genre", "imprimer")), null, pb))
            assertTrue(d.poserOrdre(0, listOf(3, 2, 1, 0)))
        }
        nettoyer()
        val f = enregistrer(d, "proprietes-ecrites.pdf")
        sansDebris(f)
        val p = Document.openDocument(f.absolutePath) as PDFDocument
        try {
            val pg = p.loadPage(0) as PDFPage
            try {
                val w = pg.widgets.associateBy { it.name }
                val nom = ChampsPdf.lire(p, w.getValue("Nom"))
                assertTrue(nom.obligatoire); assertEquals("Votre nom", nom.info); assertEquals(20, nom.maxlen)
                assertEquals(1, nom.alignement); assertEquals("TiRo", nom.police)
                val ville = w.getValue("Ville")
                assertEquals(listOf("Antibes", "Cannes", "Nice"), ville.options.toList())
                assertEquals("Cannes", ChampsPdf.lire(p, ville).defaut)
                assertEquals("valeur tapee librement", "Grasse", ville.value)
                val accord = ChampsPdf.lire(p, w.getValue("Accord"))
                assertEquals("etoile", accord.style); assertEquals("OK", accord.valeurCochee); assertTrue(accord.cocheeDefaut)
                val bouton = pg.widgets.first { it.fieldType == com.artifex.mupdf.fitz.PDFWidget.TYPE_BUTTON }
                assertTrue(Regles.lire(bouton.getObject()).optJSONObject("action")?.optString("genre") == "imprimer")
                val ap = String(bouton.getObject().get("AP").get("N").readStream(), Charsets.ISO_8859_1)
                assertTrue("bouton bleu : $ap", ap.contains("0.165 0.42 0.69 rg"))
                assertEquals("ordre de tabulation", "Bouton1", pg.widgets.first().name)
            } finally { pg.destroy() }
        } finally { p.destroy() }
    }

    // ------------------------------------------------------------------ modifier le texte
    @Test fun texteMixteGardeGrasEtNormal() {
        val d = ouvrir(pdfTexte("mixte.pdf"))
        val r = runBlocking {
            val par = d.paragrapheA(0, Point(100f, 842f - 722f))
            assertNotNull("paragraphe touche", par)
            d.reecrireTexte(par!!, listOf("Mode de paiement : Prelevement"), par.lignes[0].taille, 0, par.lignes[0].gras,
                par.lignes[0].italique, false)
        }
        assertTrue(r.message, r.ok)
        nettoyer()
        val f = enregistrer(d, "mixte-ecrit.pdf")
        sansDebris(f)
        val doc = Document.openDocument(f.absolutePath)
        try {
            val pg = doc.loadPage(0)
            val polices = HashMap<String, String>()
            val st = pg.toStructuredText()
            st.walk(object : com.artifex.mupdf.fitz.StructuredTextWalker {
                val l = StringBuilder()
                override fun onImageBlock(bbox: Rect?, transform: com.artifex.mupdf.fitz.Matrix?, image: Image?) {}
                override fun beginTextBlock(bbox: Rect?, flags: Int) {}
                override fun endTextBlock() {}
                override fun beginLine(bbox: Rect?, wmode: Int, dir: Point?) {}
                override fun endLine() {}
                override fun onChar(c: Int, origin: Point?, font: Font?, size: Float, q: com.artifex.mupdf.fitz.Quad?, argb: Int, flags: Int, bidi: Int) {
                    l.appendCodePoint(c); if (c == 'M'.code || c == 'P'.code) polices[String(Character.toChars(c))] = font?.name ?: ""
                }
                override fun beginStruct(standard: String?, raw: String?, index: Int) {}
                override fun endStruct() {}
                override fun onVector(bbox: Rect?, info: com.artifex.mupdf.fitz.StructuredTextWalker.VectorInfo?, argb: Int) {}
            })
            st.destroy(); pg.destroy()
            assertTrue("« Mode » en gras : ${polices["M"]}", polices["M"]!!.contains("Bold"))
            assertFalse("« Prelevement » normal : ${polices["P"]}", polices["P"]!!.contains("Bold"))
        } finally { doc.destroy() }
        assertTrue(texte(f).contains("Prelevement"))
        assertTrue("l'autre ligne est toujours la", texte(f).contains("73 boulevard"))
    }

    @Test fun texteALEnversModifiable() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary(); val fonts = pdf.newDictionary()
        fonts.put("F1", police(pdf, "Helvetica")); res.put("Font", fonts)
        val page = pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res,
            "BT /F1 14 Tf -1 0 0 -1 400 600 Tm (ENVERS) Tj ET\nBT /F1 12 Tf 72 100 Td (Bas de page) Tj ET")
        pdf.insertPage(-1, page)
        val src = File(dossier, "envers-texte.pdf"); pdf.save(src.absolutePath, ""); pdf.destroy()
        val d = ouvrir(src)
        val r = runBlocking {
            // « ENVERS » ecrit a l'envers : il s'etend vers la gauche du point (400, 600) du PDF, soit y = 242 sur la page
            val par = d.paragrapheA(0, Point(370f, 842f - 600f + 5f))
            assertNotNull("texte a l'envers trouve sous le doigt", par)
            d.reecrireTexte(par!!, listOf("ENDROIT"), par.lignes[0].taille, 0, par.lignes[0].gras, par.lignes[0].italique, false)
        }
        assertTrue(r.message, r.ok)
        val f = enregistrer(d, "envers-texte-ecrit.pdf")
        sansDebris(f)
        assertTrue(texte(f).contains("ENDROIT"))
        assertTrue(texte(f).contains("Bas de page"))
    }

    // ------------------------------------------------------------------ reconnaissance du texte
    @Test fun ocrPoseEtRelu() {
        val d = ouvrir(pdfImage("scan.pdf", "PHILPDF ESSAI"))
        val r = runBlocking { d.reconnaitre(ctx, null, "fra", false) { _, _ -> } }
        assertTrue("mots reconnus : ${r.mots}", r.mots > 0)
        nettoyer()
        val f = enregistrer(d, "scan-ocr.pdf")
        sansDebris(f)
        assertTrue("texte relu : ${texte(f)}", texte(f).uppercase().contains("PHILPDF"))
        contenuGarde(f, "/Im0 Do")
    }

    @Test fun ocrTexteALEnvers() {
        val d = ouvrir(pdfImage("envers.pdf", "PASSPORT MISSION", aLEnvers = true))
        val r = runBlocking { d.reconnaitre(ctx, null, "fra", true) { _, _ -> } }
        assertTrue("mots reconnus : ${r.mots}", r.mots > 0)
        val f = enregistrer(d, "envers-ocr.pdf")
        sansDebris(f)
        assertTrue("texte relu : ${texte(f)}", texte(f).uppercase().contains("PASSPORT"))
        assertFalse("charabia du texte lu a l'endroit : ${texte(f)}", texte(f).uppercase().contains("NOISSIN"))
        contenuGarde(f, "/Im0 Do")
    }

    /** Texte dessine (lettres en contours, comme un PDF imprime par certains pilotes) : repere, reconnu, puis modifie
     *  avec le gras lu sur l'image ; les dessins des lettres modifiees sont retires, les filets gris restent. */
    @Test fun texteDessineReconnuEtModifie() {
        val src = File(dossier, "texte_dessine.pdf")
        InstrumentationRegistry.getInstrumentation().context.assets.open("texte_dessine.pdf").use { i -> src.outputStream().use { i.copyTo(it) } }
        val d = ouvrir(src)
        val titre = Point(120f, 64f)
        assertTrue("texte dessine repere sous le titre", runBlocking { d.texteDessineA(0, titre) })
        assertFalse("rien dans une zone vide", runBlocking { d.texteDessineA(0, Point(300f, 500f)) })
        val r = runBlocking { d.reconnaitre(ctx, listOf(0), "fra") { _, _ -> } }
        assertTrue("mots reconnus : ${r.mots}", r.mots > 0)
        val par = runBlocking { d.paragrapheA(0, titre) }
        assertNotNull("titre reconnu", par)
        val st = TexteModif.stylesDe(par!!)
        val lettres = par.texte.indices.filter { par.texte[it].isLetter() }
        assertTrue("titre lu en gras : ${par.lignes[0].fontes}", lettres.all { st.getOrNull(it)?.first == true })
        assertTrue("famille a empattements : ${par.lignes[0].fontes.firstOrNull()}", par.lignes[0].serif)
        val corps = runBlocking { d.paragrapheA(0, Point(100f, 106f)) }
        assertNotNull("paragraphe reconnu", corps)
        val stc = TexteModif.stylesDe(corps!!)
        assertTrue("paragraphe lu sans gras", stc.none { it.first })
        val l0 = par.lignes[0]
        val res = runBlocking { d.reecrireTexte(par, listOf(par.texte.replace("PEINTURE", "PEINTURE ET SOLS")), l0.taille, 0,
            l0.gras, l0.italique, false) }
        assertTrue(res.message, res.ok)
        nettoyer()
        val f = enregistrer(d, "texte_dessine_modifie.pdf")
        sansDebris(f)
        assertTrue("nouveau texte : ${texte(f).replace("\n", " / ").take(400)}", texte(f).contains("SOLS"))
        val doc = Document.openDocument(f.absolutePath)
        try {
            val pg = doc.loadPage(0) as PDFPage
            var policeS = ""
            val stx = pg.toStructuredText()
            stx.walk(object : com.artifex.mupdf.fitz.StructuredTextWalker {
                override fun onImageBlock(bbox: Rect?, transform: com.artifex.mupdf.fitz.Matrix?, image: Image?) {}
                override fun beginTextBlock(bbox: Rect?, flags: Int) {}
                override fun endTextBlock() {}
                override fun beginLine(bbox: Rect?, wmode: Int, dir: Point?) {}
                override fun endLine() {}
                override fun onChar(c: Int, origin: Point?, font: Font?, size: Float, q: com.artifex.mupdf.fitz.Quad?, argb: Int, flags: Int, bidi: Int) {
                    if (c == 'L'.code && (origin?.y ?: 0f) < 80f && font?.name?.contains("PhilOCR") != true) policeS = font?.name ?: ""
                }
                override fun beginStruct(standard: String?, raw: String?, index: Int) {}
                override fun endStruct() {}
                override fun onVector(bbox: Rect?, info: com.artifex.mupdf.fitz.StructuredTextWalker.VectorInfo?, argb: Int) {}
            })
            stx.destroy()
            assertTrue("titre ecrit en Times gras : $policeS", policeS.contains("Times") && policeS.contains("Bold"))
            // dessins restants : lettres noires dans le titre (aucune), filets gris (toujours la)
            var lettresTitre = 0; var filets = 0; val restes = ArrayList<String>()
            val dev = object : DeviceMuet() {
                override fun fillPath(path: com.artifex.mupdf.fitz.Path?, evenOdd: Boolean, ctm: com.artifex.mupdf.fitz.Matrix?,
                                      cs: com.artifex.mupdf.fitz.ColorSpace?, color: FloatArray?, alpha: Float, cp: Int) {
                    val b = TexteModif.bornes(path, ctm) ?: return
                    if (b.y0 > 52f && b.y1 < 74f) { lettresTitre++; restes += "(${b.x0.toInt()},${b.y0.toInt()})-(${b.x1.toInt()},${b.y1.toInt()})" }
                    if (b.y0 > 159f && b.y1 < 161f && (color?.firstOrNull() ?: 0f) > 0.5f) filets++
                }
            }
            try { pg.run(dev, com.artifex.mupdf.fitz.Matrix(), null as com.artifex.mupdf.fitz.Cookie?) } finally { dev.close() }
            pg.destroy()
            assertEquals("dessins des lettres du titre retires : $restes ; lignes lues ${par.lignes.map { "${it.texte} [${it.gauche.toInt()}-${it.x1.toInt()}]" }}", 0, lettresTitre)
            assertTrue("filet gris garde", filets >= 1)
        } finally { doc.destroy() }
    }

    /** Texte reconnu de plusieurs couleurs (ligne moitie rouge, moitie bleue) : modifie comme le fait la fenetre
     *  « Modifier le texte » sans toucher a la couleur, chaque mot doit garder la sienne. */
    @Test fun texteReconnuGardeSesCouleurs() {
        val src = File(dossier, "texte_couleurs.pdf")
        InstrumentationRegistry.getInstrumentation().context.assets.open("texte_couleurs.pdf").use { i -> src.outputStream().use { i.copyTo(it) } }
        val d = ouvrir(src)
        assertTrue(runBlocking { d.reconnaitre(ctx, listOf(0), "fra") { _, _ -> } }.mots > 0)
        val par = runBlocking { d.paragrapheA(0, Point(70f, 74f)) }
        assertNotNull("ligne reconnue", par)
        val l0 = par!!.lignes[0]
        val res = runBlocking { d.reecrireTexte(par, listOf(par.texte.replace("capitalisation", "capitalisation volontaire")),
            l0.taille, l0.argb, l0.gras, l0.italique, false) }
        assertTrue(res.message, res.ok)
        nettoyer()
        val f = enregistrer(d, "texte_couleurs_modifie.pdf")
        val couleurs = LinkedHashMap<String, Int>()
        val doc = Document.openDocument(f.absolutePath)
        try {
            val pg = doc.loadPage(0)
            val mot = StringBuilder(); var c0 = -1
            val stx = pg.toStructuredText()
            stx.walk(object : com.artifex.mupdf.fitz.StructuredTextWalker {
                override fun onImageBlock(bbox: Rect?, transform: com.artifex.mupdf.fitz.Matrix?, image: Image?) {}
                override fun beginTextBlock(bbox: Rect?, flags: Int) {}
                override fun endTextBlock() {}
                override fun beginLine(bbox: Rect?, wmode: Int, dir: Point?) {}
                override fun endLine() { if (mot.isNotEmpty()) couleurs[mot.toString()] = c0; mot.clear() }
                override fun onChar(c: Int, origin: Point?, font: Font?, size: Float, q: com.artifex.mupdf.fitz.Quad?, argb: Int, flags: Int, bidi: Int) {
                    if (font?.name?.contains("PhilOCR") == true) return
                    if (c == ' '.code) { if (mot.isNotEmpty()) couleurs[mot.toString()] = c0; mot.clear(); return }
                    if (mot.isEmpty()) c0 = argb and 0xFFFFFF
                    mot.appendCodePoint(c)
                }
                override fun beginStruct(standard: String?, raw: String?, index: Int) {}
                override fun endStruct() {}
                override fun onVector(bbox: Rect?, info: com.artifex.mupdf.fitz.StructuredTextWalker.VectorInfo?, argb: Int) {}
            })
            stx.destroy(); pg.destroy()
        } finally { doc.destroy() }
        fun rouge(c: Int?) = c != null && (c shr 16) and 255 > 150 && (c shr 8) and 255 < 80
        fun bleu(c: Int?) = c != null && c and 255 > 120 && (c shr 16) and 255 < 60
        val vu = "couleur lue ${"%06x".format(l0.argb and 0xFFFFFF)} ; mots : " + couleurs.entries.joinToString { "${it.key}=#${"%06x".format(it.value)}" }
        assertTrue("rouge garde : $vu", rouge(couleurs["retraite"]))
        assertTrue("bleu garde : $vu", bleu(couleurs["capitalisation"]) && bleu(couleurs["volontaire"]))
    }

    /** Couleur d'une partie seulement : « boulevard » en rouge, le reste de la ligne garde son noir ; la couleur se
     *  relit ensuite lettre par lettre (fenetre rouverte). */
    @Test fun couleurDUnePartieSeulement() {
        val d = ouvrir(pdfTexte("couleur_partie.pdf"))
        val par = runBlocking { d.paragrapheA(0, Point(100f, 148f)) }
        assertNotNull("ligne trouvee", par)
        val l0 = par!!.lignes[0]
        assertTrue("ligne lue : ${par.texte}", par.texte.startsWith("73 boulevard"))
        val k = par.texte.indexOf("boulevard")
        val teintes = TexteModif.teintesDe(par).mapIndexed { i, c -> if (i in k until k + 9) 0xd91a1a else c }
        val res = runBlocking { d.reecrireTexte(par, listOf(par.texte), l0.taille, teintes[0], l0.gras, l0.italique, false,
            null, listOf(teintes)) }
        assertTrue(res.message, res.ok)
        nettoyer()
        val f = enregistrer(d, "couleur_partie_modifie.pdf")
        val relu = ouvrir(f)
        val p2 = runBlocking { relu.paragrapheA(0, Point(100f, 148f)) }!!
        val t2 = TexteModif.teintesDe(p2)
        val vu = p2.texte.indices.joinToString(" ") { "${p2.texte[it]}=${"%06x".format(t2.getOrElse(it) { -1 })}" }
        val k2 = p2.texte.indexOf("boulevard")
        assertTrue("boulevard rouge : $vu", k2 >= 0 && (k2 until k2 + 9).all { t2[it] == 0xd91a1a })
        assertTrue("le reste noir : $vu", p2.texte.indices.filter { it !in k2 until k2 + 9 && p2.texte[it] != ' ' }.all { t2[it] == 0 })
    }

    /** Rechercher et biffer (mot entier, courriel, telephone, IBAN verifie), puis informations masquees retirees. */
    @Test fun biffageParRechercheEtInformationsMasquees() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val fonts = pdf.newDictionary()
        fonts.put("F2", police(pdf, "Helvetica"))
        res.put("Font", fonts)
        val contenu = "BT /F2 11 Tf 60 760 Td (Votre gestionnaire : jean.martin@exemple.fr) Tj ET\n" +
            "BT /F2 11 Tf 60 738 Td (Tel. 06 12 34 56 78) Tj ET\n" +
            "BT /F2 11 Tf 60 716 Td (IBAN FR76 3000 6000 0112 3456 7890 189, faux FR76 3000 6000 0112 3456 7890 188) Tj ET\n" +
            "BT /F2 11 Tf 60 694 Td (Compte rendu de gestion) Tj ET"
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, contenu))
        val info = pdf.newDictionary()
        info.put("Author", pdf.newString("Jean Martin"))
        pdf.trailer.put("Info", pdf.addObject(info))
        val f = File(dossier, "biffer_recherche.pdf")
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = ouvrir(f)
        val t = runBlocking { d.trouverABiffer("gestion", listOf("courriel", "telephone", "iban"), false, false, true) }
        val vu = t.map { it.categorie to it.texte }
        assertTrue("trouvés : $vu", vu.containsAll(listOf("courriel" to "jean.martin@exemple.fr", "telephone" to "06 12 34 56 78",
            "iban" to "FR76 3000 6000 0112 3456 7890 189", "texte" to "gestion")) && vu.size == 4)
        assertTrue("biffé", runBlocking { d.biffer(t.filter { it.categorie != "courriel" }.map { it.page to it.rect }) })
        val (avant, details) = runBlocking { d.informationsMasquees() }
        assertTrue("propriétés vues : $avant $details", "metadonnees" in avant && details.any { "Jean Martin" in it })
        assertTrue("retirées", runBlocking { d.supprimerInformationsMasquees(setOf("metadonnees")) })
        val g = enregistrer(d, "biffer_recherche_modifie.pdf")
        val relu = ouvrir(g)
        val (apres, _) = runBlocking { relu.informationsMasquees() }
        val texte = runBlocking { relu.trouverABiffer("jean.martin@exemple.fr;06 12;gestion", emptyList(), false, false, true) }
        assertTrue("après : $apres", "metadonnees" !in apres)
        assertTrue("seul le courriel reste : ${texte.map { it.texte }}", texte.map { it.texte } == listOf("jean.martin@exemple.fr"))
        val blocs = runBlocking { relu.blocsALire(0) }
        assertTrue("paragraphes à lire : ${blocs.map { it.texte }}", blocs.isNotEmpty() && blocs[0].texte.contains("gestionnaire"))
    }

    /** Assistant : un plan de l'IA (simule) est prepare (zones montrees), puis fait : surlignage vert, releve additionne
     *  par PhilPDF (montant introuvable ecarte), document cree par le moteur HTML de MuPDF. */
    @Test fun assistantPrepareEtFait() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val fonts = pdf.newDictionary()
        fonts.put("F2", police(pdf, "Helvetica"))
        res.put("Font", fonts)
        val contenu = "BT /F2 11 Tf 60 760 Td (Immeuble LE VICTORIA) Tj ET\n" +
            "BT /F2 11 Tf 60 738 Td (M. Jean Martin loyer 115,72) Tj ET\n" +
            "BT /F2 11 Tf 60 716 Td (Honoraires de gestion 12,50) Tj ET\n" +
            "BT /F2 11 Tf 60 694 Td (Travaux 1 250,00) Tj ET"
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, contenu))
        val f = File(dossier, "assistant.pdf")
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = ouvrir(f)
        val etat = EtatLecteur(d, androidx.compose.foundation.lazy.LazyListState())
        val plan = org.json.JSONObject("""{"actions": [
            {"type": "surligner", "textes": ["12,50"], "couleur": "vert"},
            {"type": "surligner", "paragraphe_contenant": "Travaux", "couleur": "jaune"},
            {"type": "releve", "titre": "Releve", "lignes": [
              {"groupe": "Victoria", "categorie": "Loyer", "montant": "115,72", "page": 1},
              {"groupe": "Victoria", "categorie": "Travaux", "montant": "1 250,00", "page": 1},
              {"groupe": "Victoria", "categorie": "Travaux", "montant": "2,50", "page": 1}]},
            {"type": "creer_document", "titre": "Synthese", "contenu": "## Pour Oxia\nAucun impayé.", "avec_releve": true},
            {"type": "envoyer_fax"}]}""")
        val actions = runBlocking { preparerActions(etat, plan, 1) }
        assertTrue("préparées : ${actions.map { it.type to it.faisable }}",
            actions.map { it.faisable } == listOf(true, true, true, true, false))
        assertTrue("zones : ${actions[0].zones}", actions[0].zones.sumOf { it.second.size } == 1 && actions[1].zones.isNotEmpty())
        val r = actions[2].releve!!
        assertTrue("totaux : ${r.total(null, "Travaux")} ${r.nonVerifies}",
            r.total(null, "Travaux")!!.compareTo(java.math.BigDecimal("1250.00")) == 0 && r.nonVerifies == 1)
        var cree: File? = null
        val res2 = runBlocking { faireActions(ctx, etat, actions.filter { it.faisable }, this, { cree = it }) }
        assertTrue("faites : $res2", res2.size == 4)
        val g = enregistrer(d, "assistant_modifie.pdf")
        val relu = PDFDocument.openDocument(g.absolutePath) as PDFDocument
        val annots = (relu.loadPage(0) as com.artifex.mupdf.fitz.PDFPage).annotations ?: emptyArray()
        assertTrue("surlignages : ${annots.size}", annots.size == 2 && annots.any { kotlin.math.abs(it.color[1] - 0.89f) < 0.02f })
        val doc2 = com.artifex.mupdf.fitz.Document.openDocument(cree!!.absolutePath)
        val t = doc2.loadPage(0).toStructuredText().asText().replace('\u202f', ' ')
        assertTrue("document créé : $t", t.contains("Synthese") && t.contains("Pour Oxia") && t.contains("1 250,00"))
    }

    /** Recherche : une page scannee (image sans texte) est reperee, une page avec du texte ne l'est pas. */
    @Test fun pagesSansTexteReperees() {
        val f = File(dossier, "scan_recherche.pdf")
        val pdf = PDFDocument()
        val img = com.artifex.mupdf.fitz.Image(com.artifex.mupdf.fitz.Pixmap(com.artifex.mupdf.fitz.ColorSpace.DeviceRGB, 0, 0, 40, 20, false).also { it.clear(200) })
        val res = pdf.newDictionary(); val xo = pdf.newDictionary()
        xo.put("Im0", pdf.addImage(img)); res.put("XObject", xo)
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, "q 400 0 0 200 50 500 cm /Im0 Do Q"))
        val res2 = pdf.newDictionary(); val fonts = pdf.newDictionary(); val f1 = pdf.newDictionary()
        f1.put("Type", pdf.newName("Font")); f1.put("Subtype", pdf.newName("Type1")); f1.put("BaseFont", pdf.newName("Helvetica"))
        fonts.put("F1", f1); res2.put("Font", fonts)
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res2, "BT /F1 12 Tf 60 760 Td (Facture) Tj ET"))
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = ouvrir(f)
        assertEquals(listOf(0) to 2, runBlocking { d.pagesSansTexte() })
    }

    /** Police du texte reconnu des versions precedentes (sans descripteur : Acrobat « /BBox erroné ») : completee
     *  a l'ouverture, une seule fois. */
    @Test fun policeOcrCompletee() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val fonts = pdf.newDictionary()
        val f1 = pdf.newDictionary()
        f1.put("Type", pdf.newName("Font")); f1.put("Subtype", pdf.newName("Type1"))
        f1.put("BaseFont", pdf.newName("PhilOCR-Helvetica")); f1.put("Encoding", pdf.newName("WinAnsiEncoding"))
        fonts.put("PhilOCR", pdf.addObject(f1)); res.put("Font", fonts)
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, "BT 3 Tr /PhilOCR 12 Tf 60 760 Td (Solde) Tj ET"))
        val f = File(dossier, "police_ocr.pdf")
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = ouvrir(f)
        assertEquals(listOf(1), runBlocking { d.reparerPolicesOcr() })
        assertEquals(emptyList<Int>(), runBlocking { d.reparerPolicesOcr() })
    }

    /** Fiche (assistant creer_document) : figure reperee dans le document, reprise en image, encadres, une page,
     *  titre unique, colonne vide retiree. */
    @Test fun ficheEnCouleurAvecImage() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val fonts = pdf.newDictionary()
        val f1 = pdf.newDictionary()
        f1.put("Type", pdf.newName("Font")); f1.put("Subtype", pdf.newName("Type1")); f1.put("BaseFont", pdf.newName("Helvetica"))
        fonts.put("F1", f1); res.put("Font", fonts)
        val contenu = "BT /F1 12 Tf 60 760 Td (Nettoyage du filtre de vidange) Tj ET\n" +
            "0.8 0.9 1 rg 0 0 0 RG 2 w 60 620 200 120 re B\n1 0 0 RG 3 w 120 680 m 200 680 l S"
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, contenu))
        val f = File(dossier, "fiche_source.pdf")
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = ouvrir(f)
        val cat = runBlocking { d.catalogueFigures() }
        assertTrue("catalogue : $cat", cat.contains("page 1 #1") && cat.contains("filtre"))
        val md = "# Titre en double\n## 1. Programmes\n| Programme | Durée | Vide |\n|---|---|---|\n| Mix | 1 h 20 | |\n\n" +
            "> [!astuce] Couleurs\n> Lavez à ==30 °C==.\n\n![Le filtre](page:1#1)\n\n> [!attention]\n> - Débranchez.\n"
        val (zones, images, manquantes) = runBlocking { d.imagesDuMarkdown(md, true) }
        assertTrue("images : $zones $manquantes", zones.size == 1 && images.size == 1 && manquantes == 0)
        val dest = File(dossier, "fiche.pdf")
        val infos = FichePdf.creer("Fiche", md, images, "fiche", null, true, dest)
        val doc = com.artifex.mupdf.fitz.Document.openDocument(dest.absolutePath)
        val t = doc.loadPage(0).toStructuredText().asText()
        assertTrue("fiche : $infos / $t", infos.pages == 1 && doc.countPages() == 1 && t.contains("Fiche") &&
            !t.contains("Titre en double") && !t.contains("Vide") && !t.contains("==") && t.contains("Programmes") && t.contains("Débranchez"))
        var nImages = 0
        val st = doc.loadPage(0).toStructuredText("preserve-images")
        st.walk(object : com.artifex.mupdf.fitz.StructuredTextWalker {
            override fun onImageBlock(bbox: Rect?, transform: com.artifex.mupdf.fitz.Matrix?, image: com.artifex.mupdf.fitz.Image?) { nImages++ }
            override fun beginTextBlock(bbox: Rect?, flags: Int) {}
            override fun endTextBlock() {}
            override fun beginLine(bbox: Rect?, wmode: Int, dir: Point?) {}
            override fun endLine() {}
            override fun onChar(c: Int, origin: Point?, font: com.artifex.mupdf.fitz.Font?, size: Float, q: com.artifex.mupdf.fitz.Quad?, argb: Int, flags: Int, bidi: Int) {}
            override fun beginStruct(standard: String?, raw: String?, index: Int) {}
            override fun endStruct() {}
            override fun onVector(bbox: Rect?, info: com.artifex.mupdf.fitz.StructuredTextWalker.VectorInfo?, argb: Int) {}
        })
        assertTrue("image dans la fiche : $nImages", nImages == 1)
    }

    /** Remplacer partout (assistant) : le mot change, la police d'origine et le gras du libelle restent ; un seul
     *  « Annuler » remet tout. */
    @Test fun remplacerToutGardeLaPolice() {
        val d = ouvrir(pdfTexte("remplacer_tout.pdf"))
        val n = runBlocking { d.remplacerTout("bancaire", "SEPA") }
        assertTrue("remplacements : $n", n == 1)
        val par = runBlocking { d.paragrapheA(0, Point(100f, 118f)) }!!
        assertTrue("texte : ${par.texte}", par.texte.contains("Virement SEPA") && !par.texte.contains("bancaire"))
        val styles = TexteModif.stylesDe(par)
        assertTrue("libellé resté en gras : $styles", styles.first().first && !styles.last().first)
        runBlocking { d.annuler() }
        val apres = runBlocking { d.paragrapheA(0, Point(100f, 118f)) }!!
        assertTrue("annulé : ${apres.texte}", apres.texte.contains("Virement bancaire"))
    }

    /** Mettre en forme (assistant) : « Virement » en rouge et en gras, le reste de la ligne inchange ; un Annuler. */
    @Test fun mettreEnFormeUnMot() {
        val d = ouvrir(pdfTexte("mise_en_forme.pdf"))
        val z = runBlocking { d.zonesTexte("Virement", emptyList()) }
        assertTrue("trouvé : $z", z.sumOf { it.second.size } == 1)
        val n = runBlocking { d.mettreEnForme(z, 0xD32F2F, true, null) }
        assertTrue("réécrit : $n", n == 1)
        val par = runBlocking { d.paragrapheA(0, Point(100f, 118f)) }!!
        val t = par.texte; val k = t.indexOf("Virement")
        val te = TexteModif.teintesDe(par); val st = TexteModif.stylesDe(par)
        val vu = t.indices.joinToString(" ") { "${t[it]}=${"%06x".format(te.getOrElse(it) { -1 })}/${st.getOrNull(it)?.first}" }
        assertTrue("Virement rouge et gras : $vu", k >= 0 && (k until k + 8).all { te[it] == 0xD32F2F && st[it].first })
        val j = t.indexOf("bancaire")
        assertTrue("bancaire inchangé : $vu", (j until j + 8).all { te[it] == 0 && !st[it].first })
        runBlocking { d.annuler() }
        val apres = runBlocking { d.paragrapheA(0, Point(100f, 118f)) }!!
        assertTrue("annulé", TexteModif.teintesDe(apres).all { it == 0 })
    }

    @Test fun listeAPlusieursChoix() {
        val d = ouvrir(pdfTexte("plusieurs.pdf"))
        runBlocking {
            d.creerChamps(listOf(ChampDetecte(0, "liste", Rect(300f, 170f, 450f, 230f), "Villes", choix = listOf("Nice", "Cannes", "Antibes"))))
            val c = d.champA(0, Point(400f, 200f))!!
            val (p0, _) = d.proprietesChamp(c)!!
            p0.plusieurs = true
            assertTrue(d.ecrireReglesChamp(c, Regles.vide(), listOf("Nice", "Cannes", "Antibes"), p0))
            val c2 = d.champA(0, Point(400f, 200f))!!
            assertTrue("liste ouverte a plusieurs choix", c2.plusieurs)
            assertTrue(d.remplirPlusieurs(c2, listOf("Antibes", "Nice")))
        }
        nettoyer()
        val f = enregistrer(d, "plusieurs-choix.pdf")
        sansDebris(f)
        val relu = ouvrir(f)
        val c3 = runBlocking { relu.champA(0, Point(400f, 200f)) }!!
        assertEquals("choix gardes, dans l'ordre de la liste", listOf("Nice", "Antibes"), c3.choisis)
    }

    @Test fun imagesDeLaPage() {
        // image placee par « q 523 0 0 126 36 600 cm /Im0 Do Q » : 523 x 126 pt, en bas a gauche a (36, 600) en PDF
        val d = ouvrir(pdfImage("images.pdf", "PHILPDF"))
        val (l, t) = runBlocking { d.images(0) }
        assertEquals("une image sur la page", 1, l.size)
        val i = l[0]
        val c = i.cadre(t)
        assertEquals("largeur", 523f, c[2] - c[0], 1f)
        assertEquals("haut de l'image (page affichee)", 842f - 726f, c[1], 1f)
        assertNotNull("trouvee sous le doigt", runBlocking { d.imageA(0, Point(300f, 180f)) })
        // deplacer de 10 pt vers la droite, tourner d'un quart de tour, miroir, puis verifier apres enregistrement
        assertTrue(runBlocking { d.transformerImage(i, ImagesPdf.M.translation(10f, 0f)) })
        val i2 = runBlocking { d.images(0) }.first.single()
        assertEquals("deplacee", c[0] + 10f, i2.cadre(t)[0], 1f)
        val cc = i2.cadre(t)
        assertTrue(runBlocking { d.transformerImage(i2, ImagesPdf.autour((cc[0] + cc[2]) / 2, (cc[1] + cc[3]) / 2, ImagesPdf.M.rotationEcran(90f))) })
        val i3 = runBlocking { d.images(0) }.first.single()
        val c3 = i3.cadre(t)
        assertEquals("tournee : largeur et hauteur echangees", 126f, c3[2] - c3[0], 1.5f)
        assertTrue(runBlocking { d.miroirImage(i3, true) })
        nettoyer()
        val f = enregistrer(d, "images-modifiees.pdf")
        sansDebris(f)
        val relu = ouvrir(f)
        val l4 = runBlocking { relu.images(0) }.first
        assertEquals("toujours une seule image", 1, l4.size)
        assertEquals("tournee apres enregistrement", 126f, l4[0].cadre(t).let { it[2] - it[0] }, 1.5f)
        // enregistrer l'image en PNG, la remplacer, la supprimer
        val png = runBlocking { relu.exporterImage(l4[0], File(dossier, "image.png")) }
        assertTrue("PNG enregistre", png != null && png.length() > 100)
        assertTrue(runBlocking { relu.remplacerImage(l4[0], png!!.readBytes()) })
        assertEquals(1, runBlocking { relu.images(0) }.first.size)
        assertTrue(runBlocking { relu.supprimerImage(runBlocking { relu.images(0) }.first.single()) })
        assertEquals("image retiree", 0, runBlocking { relu.images(0) }.first.size)
    }

    @Test fun debrisRepares() {
        // fichier abime par une version precedente : des chaines au milieu de la liste des contenus de la page
        val src = pdfImage("abime-source.pdf", "PHILPDF")
        val f = File(dossier, "abime.pdf")
        val doc = Document.openDocument(src.absolutePath) as PDFDocument
        val po = doc.findPage(0)
        val t = doc.newArray()
        t.push("debris"); t.ajouter(po.get("Contents")); t.push("debris")
        po.put("Contents", t)
        doc.save(f.absolutePath, ""); doc.destroy()
        val d = ouvrir(f)
        assertEquals(listOf(1), runBlocking { d.reparerDebris() })
        val r = enregistrer(d, "abime-repare.pdf")
        sansDebris(r)
        contenuGarde(r, "/Im0 Do")
        assertEquals(emptyList<Int>(), runBlocking { ouvrir(r).reparerDebris() })
    }

    // ------------------------------------------------------------------ signature numerique
    @Test fun certificatSignatureEtVerification() {
        val ident = runBlocking { Identites.creer(ctx, "Essai PhilPDF", "motdepasse", "", "", "", "FR", 1) }
        val (clef, chaine) = Identites.ouvrir(Identites.octets(ctx, ident.id)!!, "motdepasse")
        val d = ouvrir(pdfTexte("a-signer.pdf"))
        runBlocking { d.creerChamps(listOf(ChampDetecte(0, "signature", Rect(300f, 600f, 480f, 650f), "Signature"))) }
        val signe = runBlocking { d.signerNumerique(ctx, 0, Rect(300f, 600f, 480f, 650f), Signataire(clef, chaine), "Essai", "", null, "Signature") }
        nettoyer()
        val relu = ouvrir(signe)
        val l = runBlocking { relu.signatures(ctx) }
        assertEquals(1, l.size)
        assertTrue("empreinte intacte", l[0].intacte)
        assertEquals("Essai PhilPDF", l[0].nom)
        assertFalse("pas modifie depuis", l[0].modifieApres)
        Identites.retirer(ctx, ident.id)
    }

    /** Messages et tampons dans la langue du telephone (anglais par defaut, francais avec values-fr). */
    @Test fun messagesDansLaLangueDuTelephone() {
        Textes.demarrer(ctx)
        val l = TAMPONS
        assertEquals(8, l.size)
        assertEquals(ctx.getString(R.string.err_aucun_compte), Textes.t(R.string.err_aucun_compte))
        assertTrue(Textes.t(R.string.err_a_refuse, "Dropbox", "x").startsWith("Dropbox"))
        val t = texteTampon(l[0], Horodatage.DATE)
        assertTrue(t, t.startsWith(l[0] + " ") && !t.contains("\n"))
        assertEquals("URGENT\n", texteTampon("URGENT", Horodatage.HEURE).take(7))
    }

    /** Lecture fluide : titre reconnu, lignes recousues (mot coupe), gras garde, numero de page laisse ; scan repere. */
    @Test fun lectureFluide() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary()
        val fonts = pdf.newDictionary()
        fonts.put("F1", police(pdf, "Helvetica-Bold"))
        fonts.put("F2", police(pdf, "Helvetica"))
        res.put("Font", fonts)
        val contenu = "BT /F1 24 Tf 72 760 Td (Grand titre) Tj ET\n" +
            "BT /F2 11 Tf 72 720 Td (Ceci est un paragraphe assez long qui con-) Tj 0 -13 Td (tinue sur la ligne suivante avec ) Tj " +
            "/F1 11 Tf (du gras) Tj /F2 11 Tf ( dedans.) Tj ET\n" +
            "BT /F2 11 Tf 72 640 Td (Second paragraphe, bien separe du premier.) Tj ET\n" +
            "BT /F2 9 Tf 290 20 Td (12) Tj ET"
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, contenu))
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, pdf.newDictionary(), ""))
        val f = File(dossier, "fluide.pdf")
        pdf.save(f.absolutePath, "")
        pdf.destroy()
        val d = ouvrir(f)
        val p = runBlocking { d.texteFluide(0) }
        assertFalse(p.scannee)
        val titre = p.blocs.first()
        assertTrue("titre", titre is Fluide.Bloc.Titre && titre.texte == "Grand titre" && titre.niveau == 1)
        val paras = p.blocs.filterIsInstance<Fluide.Bloc.Para>()
        assertEquals(2, paras.size)
        val premier = paras[0].morceaux.joinToString("") { it.texte }
        assertTrue(premier, premier.contains("qui continue sur la ligne") && premier.endsWith("dedans."))
        assertTrue("gras garde", paras[0].morceaux.any { it.gras && it.texte.trim() == "du gras" })
        assertFalse("numero de page laisse", p.blocs.any { it is Fluide.Bloc.Para && it.morceaux.joinToString("") { m -> m.texte }.trim() == "12" })
        assertTrue("page vide : scannee", runBlocking { d.texteFluide(1) }.scannee)
    }

    /** Annuler / retablir : la liste des etapes est donnee (nommees), on revient de plusieurs etapes d'un coup. */
    @Test fun historiqueDesModifications() {
        val d = ouvrir(pdfTexte("historique.pdf"))
        runBlocking {
            assertTrue(d.pivoter(listOf(0), 90))
            assertTrue(d.pivoter(listOf(0), 90))
            val e = d.etapes()
            assertEquals(listOf("Pivoter", "Pivoter"), e.annulables.take(2))
            assertEquals("Pivoter", d.annuler(2))
            val e2 = d.etapes()
            assertTrue(e2.retablissables.size >= 2)
            assertEquals("Pivoter", d.retablir(1))
            assertEquals(1, d.etapes().retablissables.size)
        }
    }

    /** Numeriser : bords du document trouves sur une photo (fond sombre, feuille penchee), page redressee, noir et
     *  blanc net, PDF cree, puis le texte reconnu. */
    @Test fun numeriserUnePhoto() {
        val photo = Bitmap.createBitmap(1200, 1600, Bitmap.Config.ARGB_8888)
        val c = Canvas(photo)
        c.drawColor(android.graphics.Color.rgb(60, 50, 40))                  // table sombre
        c.save(); c.rotate(6f, 600f, 800f)
        c.drawRect(200f, 250f, 1000f, 1350f, Paint().apply { color = android.graphics.Color.rgb(235, 232, 225) })
        c.drawText("FACTURE", 300f, 600f, Paint().apply { textSize = 110f; isAntiAlias = true; typeface = Typeface.DEFAULT_BOLD; color = android.graphics.Color.rgb(40, 40, 40) })
        c.restore()
        val k = Numerisation.coins(photo)
        assertEquals(4, k.size)
        // la feuille fait environ 800 x 1100 : les coins trouves l'entourent (et pas toute la photo)
        val largeur = kotlin.math.hypot(k[1].x - k[0].x, k[1].y - k[0].y)
        assertTrue("largeur $largeur", largeur in 700f..950f)
        val page = Numerisation.redresser(photo, k)
        assertTrue(page.height > page.width)
        val nb = Numerisation.ameliorer(page, Numerisation.Modele.NOIR_BLANC)
        val px = IntArray(nb.width * nb.height).also { nb.getPixels(it, 0, nb.width, 0, 0, nb.width, nb.height) }
        assertTrue("noir et blanc", px.all { (it and 0xFFFFFF) == 0 || (it and 0xFFFFFF) == 0xFFFFFF })
        assertTrue("surtout blanc (fond)", px.count { (it and 0xFFFFFF) == 0xFFFFFF } > px.size * 0.8)
        val f = Numerisation.fabriquerPdf(listOf(Numerisation.octets(nb, Numerisation.Modele.NOIR_BLANC)), File(dossier, "scan.pdf"))
        val d = ouvrir(f)
        assertEquals(1, runBlocking { d.tailles() }.size)
        val r = runBlocking { d.reconnaitre(ctx, null, "fra") { _, _ -> } }
        assertTrue("mots reconnus : ${r.mots}", r.mots >= 1)
        val t = enregistrer(d, "scan_ocr.pdf").let { texte(it) }
        assertTrue(t, t.contains("FACTURE"))
    }

    /** Combiner : deux PDF et une image, une page vierge intercalee, un fichier illisible laisse de cote. */
    @Test fun combinerDesFichiers() {
        val a = pdfTexte("comb_a.pdf"); val b = pdfImage("comb_b.pdf", "DEUX")
        val bm = Bitmap.createBitmap(600, 400, Bitmap.Config.ARGB_8888).also { it.eraseColor(android.graphics.Color.BLUE) }
        val img = File(dossier, "comb_c.png").also { f -> f.outputStream().use { bm.compress(Bitmap.CompressFormat.PNG, 100, it) } }
        val faux = File(dossier, "comb_faux.pdf").also { it.writeText("pas un pdf") }
        val l = listOf(Combiner.Element.Fichier(Uri.fromFile(a), "a.pdf", false), Combiner.Element.PageVierge,
            Combiner.Element.Fichier(Uri.fromFile(b), "b.pdf", false), Combiner.Element.Fichier(Uri.fromFile(img), "c.png", true),
            Combiner.Element.Fichier(Uri.fromFile(faux), "faux.pdf", false))
        val dest = File(dossier, "combine.pdf")
        val illisibles = Combiner.fabriquer(ctx, l, dest) { _, _ -> }
        assertEquals(listOf("faux.pdf"), illisibles)
        val d = Document.openDocument(dest.absolutePath)
        try { assertEquals(4, d.countPages()) } finally { d.destroy() }
        assertTrue(texte(dest).contains("Virement bancaire"))
        // dans un document ouvert : plusieurs fichiers ajoutes d'un coup, une seule etape annulable
        val o = ouvrir(pdfTexte("comb_o.pdf"))
        val (n, ill) = runBlocking { o.insererFichiers(listOf(Triple(a, false, "a"), Triple(img, true, "c")), 1) }
        assertEquals(2, n); assertTrue(ill.isEmpty())
        assertEquals(3, runBlocking { o.tailles() }.size)
        runBlocking { o.annuler() }
        assertEquals(1, runBlocking { o.tailles() }.size)
    }

    /** Numeriser : une page penchee de 3 degres est remise a l'horizontale. */
    @Test fun numeriserRemetDAplomb() {
        val bm = Bitmap.createBitmap(900, 1200, Bitmap.Config.ARGB_8888)
        val c = Canvas(bm); c.drawColor(android.graphics.Color.WHITE)
        c.rotate(3f, 450f, 600f)
        val p = Paint().apply { textSize = 34f; isAntiAlias = true; color = android.graphics.Color.BLACK }
        for (y in 150..1050 step 45) c.drawText("Ligne de texte numero $y pour essayer", 70f, y.toFloat(), p)
        val a = Numerisation.inclinaison(bm)
        assertTrue("angle trouve : $a", kotlin.math.abs(kotlin.math.abs(a) - 3f) < 0.6f)
        val r = Numerisation.aplomb(bm)
        assertTrue("apres : ${Numerisation.inclinaison(r)}", kotlin.math.abs(Numerisation.inclinaison(r)) < 0.6f)
    }

    /** IA (sans reseau) : donnees sensibles reperees, clefs chiffrees, reponse JSON lue, texte recoupe, Markdown. */
    @Test fun iaSansReseau() {
        val s = Ia.sensibles("Virement sur FR76 3000 6000 0112 3456 7890 189, carte 4970 1012 3456 7893, mot de passe : azerty")
        assertTrue(s.toString(), s.size == 3)
        assertTrue(Ia.sensibles("Facture 2026-11 du 05/11/2026, total 120,00 euros").isEmpty())
        Ia.poserClef(ctx, "gemini", "  AIza-essai \n")
        assertEquals("AIza-essai", Ia.clef(ctx, "gemini"))
        assertEquals("AIza-essai", Ia.moteurs(ctx, "gemini").first().second)
        Ia.poserClef(ctx, "gemini", "")
        assertTrue(Ia.clef(ctx, "gemini").isEmpty())
        assertEquals(2, Ia.lireJson("```json\n{\"textes\": [\"a\", \"b\"]}\n```").getJSONArray("textes").length())
        val r = Ia.recouper("un deux trois quatre cinq six sept huit neuf dix", "1234567890123456\nabc")
        assertTrue(r, r.split("\n").all { it.length <= 16 } && r.replace("\n", " ") == "un deux trois quatre cinq six sept huit neuf dix")
        assertEquals("Titre\n• point **gras** fin".replace("**", ""), markdownSimple("## Titre\n- point **gras** fin").text)
    }

    /** Noir et blanc : taches isolees et trait du bord retires, lettres et point du i gardes. */
    @Test fun numeriserRetireLesTaches() {
        val w = 600; val h = 800
        val px = IntArray(w * h) { -1 }
        fun carre(x: Int, y: Int, c: Int) { for (yy in y until y + c) for (xx in x until x + c) px[yy * w + xx] = 0xFF000000.toInt() }
        for (x in 100 until 400 step 12) for (y in 300 until 330) { px[y * w + x] = 0xFF000000.toInt(); px[y * w + x + 1] = 0xFF000000.toInt() }  // « lettres »
        carre(150, 290, 2)                                   // point du i, tout pres des lettres : garde
        carre(300, 600, 2); carre(50, 700, 2)                // taches isolees : retirees
        for (y in 0 until h) px[y * w + 1] = 0xFF000000.toInt()   // trait du bord de la vitre
        val (t, b) = Numerisation.nettoyerNb(px, w, h, 0.6f)
        assertEquals(2, t); assertEquals(1, b)
        assertEquals(0xFF000000.toInt(), px[290 * w + 150])
        assertEquals(0xFF000000.toInt(), px[310 * w + 100])
        assertEquals(-1, px[600 * w + 300]); assertEquals(-1, px[400 * w + 1])
    }

    /** Redresser la page : contenu tourne (texte garde, une seule etape annulable). */
    @Test fun redresserLaPage() {
        val o = ouvrir(pdfTexte("redresser.pdf"))
        assertTrue(runBlocking { o.redresserPages(listOf(0), 2.5f, -1.5f) })
        assertTrue(runBlocking { o.texteDocument() }.contains("Virement bancaire"))
        assertEquals(false, runBlocking { o.redresserPages(listOf(0), 0f) })
        val b = Bitmap.createBitmap(300, 400, Bitmap.Config.ARGB_8888); b.eraseColor(android.graphics.Color.WHITE)
        assertEquals(300, Numerisation.tourner(b, 3f).width)
        // verticales penchees de 3 degres : mesurees, puis remises droites
        val g = Bitmap.createBitmap(900, 1200, Bitmap.Config.ARGB_8888)
        val c = Canvas(g); c.drawColor(android.graphics.Color.WHITE)
        val pt = Paint().apply { color = android.graphics.Color.BLACK; strokeWidth = 4f; textSize = 30f }
        for (x in listOf(80f, 450f, 820f)) c.drawLine(x, 60f, x, 1140f, pt)
        for (y in 120..1100 step 50) c.drawText("Texte de la ligne $y", 100f, y.toFloat(), pt)
        val penche = Numerisation.transformer(g, 0f, 3f)
        val v = Numerisation.inclinaisonVerticale(penche, 0f)
        assertTrue("verticales : $v", kotlin.math.abs(v + 3f) < 0.6f)
        assertTrue(kotlin.math.abs(Numerisation.inclinaisonVerticale(Numerisation.transformer(penche, 0f, v), 0f)) < 0.6f)
        runBlocking { o.annuler() }
        assertTrue(runBlocking { o.texteDocument() }.contains("Virement bancaire"))
    }

    /** Effacer une zone sur fond vert : texte retire, zone remplie de la couleur du fond ; « reconstituer » pose une
     *  image du fond refait ; couleur choisie ; une seule etape annulable a chaque fois. */
    @Test fun effacerZoneRemplissages() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary(); val fonts = pdf.newDictionary()
        fonts.put("F1", police(pdf, "Helvetica")); res.put("Font", fonts)
        val contenu = "0.85 0.93 0.85 rg 20 600 480 200 re f 0 g\n" +
            "BT /F1 14 Tf 40 700 Td (Texte sur fond vert) Tj ET\nBT /F1 14 Tf 40 650 Td (Autre texte) Tj ET"
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, contenu))
        val f = File(dossier, "effacer_fond.pdf"); pdf.save(f.absolutePath, ""); pdf.destroy()
        val o = ouvrir(f)
        // « Texte sur fond vert » : ligne de base y = 842 - 700 = 142 (page affichee, y vers le bas)
        assertTrue(runBlocking { o.effacerZone(0, Rect(35f, 125f, 220f, 148f), "fond") })
        assertFalse(runBlocking { o.texteDocument() }.contains("fond vert"))
        val bm = runBlocking { o.imageContenu(0, 595) }
        val c = bm.getPixel(100, 137)
        assertTrue("couleur ${Integer.toHexString(c)}", kotlin.math.abs(((c shr 8) and 255) - 237) < 6 && ((c shr 16) and 255) < 230)
        assertTrue(runBlocking { o.effacerZone(0, Rect(35f, 175f, 200f, 198f), "reconstituer") })
        assertFalse(runBlocking { o.texteDocument() }.contains("Autre texte"))
        val c2 = runBlocking { o.imageContenu(0, 595) }.getPixel(100, 187)
        assertTrue("reconstitue ${Integer.toHexString(c2)}", kotlin.math.abs(((c2 shr 8) and 255) - 237) < 6)
        assertEquals(0xFFFFFF, runBlocking { o.couleurA(0, Point(300f, 20f)) })
        assertTrue(runBlocking { o.effacerZone(0, Rect(300f, 300f, 400f, 400f), "couleur", 0x3366CC) })
        assertEquals(0x3366CC, runBlocking { o.couleurA(0, Point(350f, 350f)) })
        runBlocking { o.annuler(); o.annuler(); o.annuler() }
        assertTrue(runBlocking { o.texteDocument() }.contains("Texte sur fond vert"))
        // calcul seul : degrade horizontal prolonge sans cassure
        val w = 40; val h = 20
        val px = IntArray(w * h) { k -> val x = k % w; val g = x * 6; (0xFF shl 24) or (g shl 16) or (g shl 8) or g }
        for (y in 5 until 15) for (x in 10 until 30) px[y * w + x] = 0xFF000000.toInt()
        EffacerFond.coons(px, w, h, 10, 5, 30, 15)
        assertTrue(kotlin.math.abs(((px[10 * w + 20] shr 8) and 255) - 120) < 8)
        assertEquals(0xD9EDD9, EffacerFond.couleurFond(IntArray(100) { 0xFFD9EDD9.toInt() }, 10, 10, 3, 3, 6, 6))
    }

    /** Police reduite : les glyphes vraiment dessines se lisent dans la police (table loca) ; un glyphe vide
     *  (retire a la reduction) est reconnu, et la lettre n'est plus ecrite avec cette police-la. */
    @Test fun glyphesDessinesPoliceTrueType() {
        val f = listOf("/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans.ttf", "/system/fonts/NotoSerif-Regular.ttf")
            .map { File(it) }.firstOrNull { it.exists() } ?: return
        val b = f.readBytes()
        val l = PolicesTrueType.longueurs(b) ?: return            // police sans table loca (CFF) : rien a verifier
        assertTrue(l.size > 100)
        assertTrue(l.count { it > 0 } > 50)
        assertTrue(l.any { it == 0 })                             // au moins un glyphe vide (espace)
    }

    /** Filigrane texte non marque (« DUPLICATA » en grand, en diagonale) : trouve, propose avant la mention verticale,
     *  retire seul ; tout le reste du texte reste (avant, son cadre emportait tout le texte de la page sous Windows). */
    @Test fun filigraneTexteRetireSeul() {
        val pdf = PDFDocument()
        val res = pdf.newDictionary(); val fonts = pdf.newDictionary()
        fonts.put("F1", police(pdf, "Helvetica")); res.put("Font", fonts)
        val sb = StringBuilder()
        for (i in 0 until 40) sb.append("BT /F1 10 Tf 50 ${780 - 18 * i} Td (Ligne $i consommation 953 kWh montant 312,55 EUR) Tj ET\n")
        sb.append("BT /F1 6 Tf 0 1 -1 0 20 150 Tm (Mention legale verticale en marge) Tj ET\n")
        sb.append("0.7 g BT /F1 70 Tf 0.5736 0.8192 -0.8192 0.5736 150 150 Tm (DUPLICATA) Tj ET\n")
        for (k in 0 until 2) pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, sb.toString()))
        val f = File(dossier, "filigrane_texte.pdf"); pdf.save(f.absolutePath, ""); pdf.destroy()
        val o = ouvrir(f)
        val cand = runBlocking { o.filigranesTexte() }
        assertTrue("candidats $cand", cand.isNotEmpty() && cand[0] == "DUPLICATA" && cand.none { it.contains("verticale") })
        val avant = runBlocking { o.texteDocument() }.replace("DUPLICATA", "").split(Regex("\\s+")).filter { it.isNotEmpty() }
        val (pages, perdues) = runBlocking { o.retirerFiligraneTexte("DUPLICATA") }
        val apres = runBlocking { o.texteDocument() }.split(Regex("\\s+")).filter { it.isNotEmpty() }
        assertEquals(2, pages)
        assertEquals(0, perdues)
        assertFalse(apres.contains("DUPLICATA"))
        assertEquals(avant.sorted(), apres.sorted())
    }

    /** Page numerisee (une seule grande image + texte reconnu invisible, comme apres l'OCR) : les photos sont
     *  trouvees une par une dans l'image, nommees par le titre au-dessus ; le tableau n'en est pas une. */
    @Test fun photosDansPageNumerisee() {
        val k = 2f
        val bm = Bitmap.createBitmap((595 * k).toInt(), (842 * k).toInt(), Bitmap.Config.ARGB_8888)
        val c = Canvas(bm); c.drawColor(android.graphics.Color.WHITE)
        val texte = Paint().apply { textSize = 9 * k; isAntiAlias = true; color = android.graphics.Color.DKGRAY }
        val filet = Paint().apply { color = android.graphics.Color.rgb(150, 180, 230); strokeWidth = 1f }
        val lignes = (0 until 12).map { "60801${"%02d".format(it)}  8014579583${"%03d".format(it)}  +1,50  100" }
        lignes.forEachIndexed { i, t -> c.drawText(t, 40 * k, (120 + 16 * i) * k, texte); c.drawLine(40 * k, (124 + 16 * i) * k, 300 * k, (124 + 16 * i) * k, filet) }
        val titre = Paint().apply { textSize = 14 * k; isAntiAlias = true; color = android.graphics.Color.BLACK }
        c.drawText("GIO", 400 * k, 112 * k, titre)
        c.drawOval(360 * k, 120 * k, 520 * k, 190 * k, Paint().apply { color = android.graphics.Color.rgb(40, 75, 200); isAntiAlias = true })
        c.drawText("CHRIS", 400 * k, 262 * k, titre)
        c.drawRect(370 * k, 270 * k, 510 * k, 330 * k, Paint().apply { color = android.graphics.Color.rgb(25, 25, 25) })
        val png = ByteArrayOutputStream().also { bm.compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
        val pdf = PDFDocument()
        val res = pdf.newDictionary(); val xo = pdf.newDictionary(); val fonts = pdf.newDictionary()
        xo.put("Im0", pdf.addImage(Image(png))); res.put("XObject", xo)
        fonts.put("F1", police(pdf, "Helvetica")); res.put("Font", fonts)
        val sb = StringBuilder("q 595 0 0 842 0 0 cm /Im0 Do Q\nBT 3 Tr\n")
        lignes.forEachIndexed { i, t -> sb.append("/F1 9 Tf 1 0 0 1 40 ${842 - 120 - 16 * i} Tm (${t}) Tj\n") }
        sb.append("/F1 14 Tf 1 0 0 1 400 ${842 - 112} Tm (GIO) Tj\n/F1 14 Tf 1 0 0 1 400 ${842 - 262} Tm (CHRIS) Tj\nET\n")
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, sb.toString()))
        val f = File(dossier, "catalogue_scan.pdf"); pdf.save(f.absolutePath, ""); pdf.destroy()
        val d = Document.openDocument(f.absolutePath)
        try {
            val pg = d.loadPage(0)
            try {
                val figs = FichePdf.figuresPage(pg)
                assertEquals("figures ${figs.map { "${it.rect} ${it.pres}" }}", 2, figs.size)
                assertEquals(listOf("GIO", "CHRIS"), figs.map { it.pres })
                assertTrue(figs.all { it.rect.x0 > 330f })
            } finally { pg.destroy() }
        } finally { d.destroy() }
    }

    /** Scan qui ne couvre qu'une partie de la page, avec un bandeau de couleur non lu par l'OCR (« Optique ») :
     *  la photo est trouvee, le bandeau n'est pas pris pour une photo. */
    @Test fun photosDansScanPartiel() {
        val k = 2f
        val bm = Bitmap.createBitmap((595 * k).toInt(), (500 * k).toInt(), Bitmap.Config.ARGB_8888)
        val c = Canvas(bm); c.drawColor(android.graphics.Color.WHITE)
        c.drawRect(20 * k, 20 * k, 150 * k, 60 * k, Paint().apply { color = android.graphics.Color.rgb(30, 90, 190) })
        c.drawText("Optique", 50 * k, 46 * k, Paint().apply { textSize = 16 * k; isAntiAlias = true; color = android.graphics.Color.WHITE })
        val texte = Paint().apply { textSize = 9 * k; isAntiAlias = true; color = android.graphics.Color.DKGRAY }
        val lignes = (0 until 12).map { "60801${"%02d".format(it)}  8014579583${"%03d".format(it)}  +1,50  100" }
        lignes.forEachIndexed { i, t -> c.drawText(t, 40 * k, (150 + 16 * i) * k, texte) }
        c.drawText("RITA", 400 * k, 132 * k, Paint().apply { textSize = 14 * k; isAntiAlias = true; color = android.graphics.Color.BLACK })
        c.drawRect(370 * k, 150 * k, 510 * k, 230 * k, Paint().apply { color = android.graphics.Color.rgb(40, 40, 40) })
        val png = ByteArrayOutputStream().also { bm.compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
        val pdf = PDFDocument()
        val res = pdf.newDictionary(); val xo = pdf.newDictionary(); val fonts = pdf.newDictionary()
        xo.put("Im0", pdf.addImage(Image(png))); res.put("XObject", xo)
        fonts.put("F1", police(pdf, "Helvetica")); res.put("Font", fonts)
        val sb = StringBuilder("q 595 0 0 500 0 342 cm /Im0 Do Q\nBT 3 Tr\n")
        lignes.forEachIndexed { i, t -> sb.append("/F1 9 Tf 1 0 0 1 40 ${842 - 150 - 16 * i} Tm (${t}) Tj\n") }
        sb.append("/F1 14 Tf 1 0 0 1 400 ${842 - 132} Tm (RITA) Tj\nET\n")
        pdf.insertPage(-1, pdf.addPage(Rect(0f, 0f, 595f, 842f), 0, res, sb.toString()))
        val f = File(dossier, "catalogue_scan_partiel.pdf"); pdf.save(f.absolutePath, ""); pdf.destroy()
        val d = Document.openDocument(f.absolutePath)
        try {
            val pg = d.loadPage(0)
            try {
                val figs = FichePdf.figuresPage(pg)
                assertEquals("figures ${figs.map { "${it.rect} ${it.pres}" }}", 1, figs.size)
                assertEquals("RITA", figs[0].pres)
                assertTrue(figs[0].rect.x0 > 330f)
            } finally { pg.destroy() }
        } finally { d.destroy() }
    }

    /** Apres l'OCR : la photo du scan devient une image a part (fond blanchi dessous), le nom au-dessus reste du texte. */
    @Test fun photosSepareesApresOcr() {
        photosDansScanPartiel()                                   // fabrique catalogue_scan_partiel.pdf
        val f = File(dossier, "catalogue_scan_partiel.pdf")
        val d = Document.openDocument(f.absolutePath) as PDFDocument
        try {
            val pg = d.loadPage(0) as PDFPage
            try { assertEquals(1, PhotosScan.separer(d, pg)) } finally { pg.destroy() }
            val g = File(dossier, "catalogue_photos_separees.pdf"); d.save(g.absolutePath, "")
            val d2 = Document.openDocument(g.absolutePath)
            try {
                val p2 = d2.loadPage(0)
                try {
                    val images = ArrayList<Rect>()
                    val st = p2.toStructuredText("preserve-images")
                    try {
                        st.walk(object : com.artifex.mupdf.fitz.StructuredTextWalker {
                            override fun onImageBlock(bbox: Rect?, transform: com.artifex.mupdf.fitz.Matrix?, image: Image?) { bbox?.let { images += Rect(it) } }
                            override fun beginTextBlock(bbox: Rect?, flags: Int) {}
                            override fun endTextBlock() {}
                            override fun beginLine(bbox: Rect?, wmode: Int, dir: com.artifex.mupdf.fitz.Point?) {}
                            override fun endLine() {}
                            override fun onChar(c: Int, origin: com.artifex.mupdf.fitz.Point?, font: com.artifex.mupdf.fitz.Font?, size: Float, q: com.artifex.mupdf.fitz.Quad?, argb: Int, flags: Int, bidi: Int) {}
                            override fun beginStruct(standard: String?, raw: String?, index: Int) {}
                            override fun endStruct() {}
                            override fun onVector(bbox: Rect?, info: com.artifex.mupdf.fitz.StructuredTextWalker.VectorInfo?, argb: Int) {}
                        })
                    } finally { st.destroy() }
                    assertEquals("images ${images}", 2, images.size)
                    assertTrue(images.any { it.x0 > 330f && it.x1 - it.x0 < 300f })
                    val txt = p2.toStructuredText(); try { assertTrue(txt.asText().contains("RITA")) } finally { txt.destroy() }
                } finally { p2.destroy() }
            } finally { d2.destroy() }
        } finally { d.destroy() }
    }
}
