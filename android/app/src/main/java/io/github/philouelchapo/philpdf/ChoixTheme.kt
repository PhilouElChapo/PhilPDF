package io.github.philouelchapo.philpdf

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.ui.graphics.asImageBitmap
import java.io.File
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Couleurs proposees (cle du theme -> texte), dans cet ordre ; null = couleur du theme. */
private val COULEURS = listOf("bleu" to R.string.couleur_bleu, "vert" to R.string.couleur_vert, "rouge" to R.string.couleur_rouge,
    "orange" to R.string.couleur_orange, "violet" to R.string.couleur_violet, "rose" to R.string.couleur_rose,
    "turquoise" to R.string.couleur_turquoise, "gris" to R.string.couleur_gris, "marron" to R.string.couleur_marron,
    "noir" to R.string.couleur_noir)

@Composable
private fun Pastille(hexa: String?) {
    Box(Modifier.size(12.dp).background(if (hexa == null) Color.LightGray else Color(android.graphics.Color.parseColor(hexa)), CircleShape))
}

/** « Thème [..]  Couleur [..] » d'un document cree (assistant, Résumé IA), comme sous Windows ; changer(theme, couleur). */
@Composable
fun ChoixTheme(theme0: String?, couleur0: String?, changer: (String, String?) -> Unit) {
    var theme by remember { mutableStateOf(if (theme0 in FichePdf.THEMES) theme0!! else "fiche") }
    var couleur by remember { mutableStateOf(couleur0?.lowercase()?.takeIf { c -> COULEURS.any { it.first == c } }) }
    var menuT by remember { mutableStateOf(false) }
    var menuC by remember { mutableStateOf(false) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box {
            OutlinedButton(onClick = { menuT = true }) { Text(FichePdf.nomTheme(theme), fontSize = 12.sp) }
            DropdownMenu(menuT, { menuT = false }) {
                for (t in FichePdf.THEMES) DropdownMenuItem(text = { Text(FichePdf.nomTheme(t)) }, onClick = {
                    menuT = false; theme = t; changer(theme, couleur)
                })
            }
        }
        Spacer(Modifier.width(6.dp))
        Box {
            OutlinedButton(onClick = { menuC = true }, enabled = theme != "imprimable") {
                Pastille(couleur?.let { FichePdf.ACCENTS[it] })
                Spacer(Modifier.width(6.dp))
                Text(couleur?.let { c -> stringResource(COULEURS.first { it.first == c }.second) } ?: stringResource(R.string.couleur_theme), fontSize = 12.sp)
            }
            DropdownMenu(menuC, { menuC = false }) {
                DropdownMenuItem(text = { Text(stringResource(R.string.couleur_theme)) }, leadingIcon = { Pastille(null) },
                    onClick = { menuC = false; couleur = null; changer(theme, null) })
                for ((c, nom) in COULEURS) DropdownMenuItem(text = { Text(stringResource(nom)) }, leadingIcon = { Pastille(FichePdf.ACCENTS[c]) },
                    onClick = { menuC = false; couleur = c; changer(theme, c) })
            }
        }
    }
}

/** Pages d'un PDF en images (largeur en pixels). */
private fun pagesEnImages(f: File, largeur: Int, max: Int = 6): List<android.graphics.Bitmap> {
    val d = com.artifex.mupdf.fitz.Document.openDocument(f.absolutePath)
    try {
        return (0 until minOf(d.countPages(), max)).map { i ->
            val p = d.loadPage(i)
            try {
                val b = p.bounds
                val z = largeur / (b.x1 - b.x0)
                val bm = android.graphics.Bitmap.createBitmap(largeur, ((b.y1 - b.y0) * z).toInt().coerceAtLeast(1), android.graphics.Bitmap.Config.ARGB_8888)
                bm.eraseColor(android.graphics.Color.WHITE)
                val dev = com.artifex.mupdf.fitz.android.AndroidDrawDevice(bm, 0, 0)
                try { p.run(dev, com.artifex.mupdf.fitz.Matrix(z, z), null as com.artifex.mupdf.fitz.Cookie?); dev.close() } finally { dev.destroy() }
                bm
            } finally { p.destroy() }
        }
    } finally { d.destroy() }
}

/** Apercu du document a creer (assistant, Résumé IA), comme sous Windows : vignette de la premiere page, refaite a
 *  chaque changement de cle (theme, couleur) ; un appui montre les pages en grand. fabriquer(dest) ecrit le PDF. */
@Composable
fun ApercuFiche(cle: Any, fabriquer: suspend (File) -> Unit) {
    val ctx = androidx.compose.ui.platform.LocalContext.current
    var pages by remember { mutableStateOf<List<android.graphics.Bitmap>>(emptyList()) }
    var erreur by remember { mutableStateOf<String?>(null) }
    var grand by remember { mutableStateOf(false) }
    androidx.compose.runtime.LaunchedEffect(cle) {
        kotlinx.coroutines.delay(300)
        try {
            val f = File(ctx.cacheDir, "apercu_fiche/apercu.pdf")
            fabriquer(f)
            pages = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) { pagesEnImages(f, 900) }
            erreur = null
        } catch (e: Exception) { erreur = e.toString(); Journal.ecrire("assistant", "aperçu : $e") }
    }
    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 4.dp)) {
        Box(Modifier.width(96.dp).border(1.dp, Color(0xFFC7C7D1)).background(Color(0xFFFAFAFA)).clickable(enabled = pages.isNotEmpty()) { grand = true },
            contentAlignment = Alignment.Center) {
            val p = pages.firstOrNull()
            if (p != null) androidx.compose.foundation.Image(p.asImageBitmap(), stringResource(R.string.apercu_document), Modifier.fillMaxWidth())
            else Text(if (erreur != null) "!" else "…", fontSize = 12.sp, modifier = Modifier.padding(24.dp))
        }
        Spacer(Modifier.width(8.dp))
        Text(stringResource(R.string.apercu_document_aide), fontSize = 11.sp, color = Color.Gray)
    }
    if (grand) androidx.compose.ui.window.Dialog(onDismissRequest = { grand = false },
        properties = androidx.compose.ui.window.DialogProperties(usePlatformDefaultWidth = false)) {
        androidx.compose.material3.Surface(Modifier.fillMaxSize(), color = Color(0xFFE5E5EA)) {
            androidx.compose.foundation.layout.Column {
                Row(Modifier.fillMaxWidth().background(Color.White).padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(stringResource(R.string.apercu_document), fontSize = 16.sp, modifier = Modifier.weight(1f))
                    androidx.compose.material3.TextButton(onClick = { grand = false }) { Text(stringResource(R.string.fermer)) }
                }
                androidx.compose.foundation.lazy.LazyColumn(Modifier.weight(1f).padding(8.dp),
                    verticalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(8.dp)) {
                    items(pages.size) { i ->
                        androidx.compose.foundation.Image(pages[i].asImageBitmap(), null, Modifier.fillMaxWidth().background(Color.White))
                    }
                }
                Text(stringResource(R.string.apercu_document_rien), fontSize = 12.sp, color = Color.DarkGray,
                    modifier = Modifier.fillMaxWidth().background(Color.White).padding(8.dp))
            }
        }
    }
}
