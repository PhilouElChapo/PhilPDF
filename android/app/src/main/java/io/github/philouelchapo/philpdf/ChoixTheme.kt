package io.github.philouelchapo.philpdf

import androidx.compose.foundation.background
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
