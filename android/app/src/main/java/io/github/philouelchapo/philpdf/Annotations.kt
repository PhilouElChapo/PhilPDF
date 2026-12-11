@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package io.github.philouelchapo.philpdf

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.artifex.mupdf.fitz.PDFAnnotation
import kotlinx.coroutines.launch

/** Outils d'annotation (comme sous Windows). MAIN = lire, faire defiler ; appui long sur une annotation = la modifier. */
enum class Outil(val icone: String, val texte: Int) {
    MAIN("oeil", R.string.outil_lire),
    TEXTE("modifier", R.string.outil_texte),        // modifier le texte de la page (police d'origine gardee)
    IMAGE("image", R.string.outil_image),           // images de la page : deplacer, agrandir, tourner, miroir...
    SURLIGNER("surligner", R.string.outil_surligner),
    SOULIGNER("souligner", R.string.outil_souligner),
    BARRER("barrer", R.string.outil_barrer),
    NOTE("commentaire", R.string.outil_note),
    DESSIN("modifier", R.string.outil_dessin),
    RECTANGLE("tout", R.string.outil_rectangle),
    ELLIPSE("aucun", R.string.outil_ellipse),
    FLECHE("suivante", R.string.outil_fleche),
    GOMME("supprimer", R.string.outil_gomme),               // effacer des annotations (toucher ou frotter)
    EFFACER_ZONE("nettoyer", R.string.outil_effacer_zone),   // effacer le contenu de la page dans une zone
    BIFFER("biffer", R.string.outil_biffer),                 // biffer : zones marquees, puis supprimees pour de vrai (noir)
    CHAMP_TEXTE("formulaire", R.string.outil_champ_texte),   // creer un formulaire : zone de texte dessinee
    CHAMP_CASE("valide", R.string.outil_champ_case),         // creer un formulaire : case a cocher
    CHAMP_LISTE("liste_fichiers", R.string.outil_champ_liste), // creer un formulaire : liste deroulante
    CHAMP_SIGNATURE("champ_signature", R.string.outil_champ_signature), // champ de signature vide
    CHAMP_BOUTON("tout", R.string.outil_champ_bouton),        // bouton d'action (reinitialiser, imprimer, e-mail, page)
    SIGNER_NUM("certificat", R.string.outil_signer_num),     // signature numerique : tracer le cadre
    POSER("signer", R.string.outil_poser);          // signature, paraphe ou tampon a poser d'un toucher

    val texteSurligne: Boolean get() = this == SURLIGNER || this == SOULIGNER || this == BARRER
    val forme: Boolean get() = this == RECTANGLE || this == ELLIPSE || this == FLECHE
    val champ: Boolean get() = this == CHAMP_TEXTE || this == CHAMP_CASE || this == CHAMP_LISTE || this == CHAMP_SIGNATURE || this == CHAMP_BOUTON
    /** Outils qui se tracent comme un cadre (rectangle du doigt). */
    val cadre: Boolean get() = champ || this == EFFACER_ZONE || this == SIGNER_NUM || this == BIFFER
}

/** Groupes du volet Modifier : un bouton par groupe, ses outils s'affichent dessous (rien n'est noye). */
enum class GroupeOutils(val icone: String, val texte: Int, val outils: List<Outil>) {
    LIRE("oeil", R.string.outil_lire, listOf(Outil.MAIN)),
    TEXTE("modifier", R.string.groupe_texte_images, listOf(Outil.TEXTE, Outil.IMAGE)),
    ANNOTER("surligner", R.string.groupe_annoter, listOf(Outil.SURLIGNER, Outil.SOULIGNER, Outil.BARRER, Outil.NOTE,
        Outil.DESSIN, Outil.RECTANGLE, Outil.ELLIPSE, Outil.FLECHE)),
    EFFACER("supprimer", R.string.groupe_effacer, listOf(Outil.GOMME, Outil.EFFACER_ZONE, Outil.BIFFER)),
    FORMULAIRE("formulaire", R.string.groupe_formulaire, listOf(Outil.CHAMP_TEXTE, Outil.CHAMP_CASE, Outil.CHAMP_LISTE, Outil.CHAMP_SIGNATURE, Outil.CHAMP_BOUTON));

    companion object { fun de(o: Outil) = entries.firstOrNull { o in it.outils } ?: LIRE }
}

/** Couleurs proposees (memes teintes par defaut que PhilPDF Windows). */
val PALETTE = listOf(0xFFFFE600, 0xFF0F6CBD, 0xFFD32F2F, 0xFF2E7D32, 0xFFFF9800, 0xFF8E24AA, 0xFF000000, 0xFF9E9E9E, 0xFFFFFFFF)   // blanc : texte d'un bandeau, cache
    .map { Color(it) }

fun couleurDefaut(o: Outil): Color = when (o) {
    Outil.SURLIGNER, Outil.NOTE -> PALETTE[0]
    Outil.SOULIGNER -> PALETTE[1]
    Outil.BARRER -> PALETTE[2]
    else -> PALETTE[2]
}

fun Color.versPdf(): FloatArray = floatArrayOf(red, green, blue)
fun FloatArray.versCouleur(): Color = when (size) {
    1 -> Color(this[0], this[0], this[0])
    3 -> Color(this[0], this[1], this[2])
    4 -> Color((1 - this[0]) * (1 - this[3]), (1 - this[1]) * (1 - this[3]), (1 - this[2]) * (1 - this[3]))
    else -> Color.Black
}

/** Reglages de l'outil choisi : couleur, epaisseur, opacite (gardes par outil pendant la session). */
class ReglagesAnnot {
    var outil by mutableStateOf(Outil.MAIN)
    private val couleurs = mutableStateMapOf<Outil, Color>()
    var epaisseur by mutableFloatStateOf(2f)
    var opaciteSurlignage by mutableFloatStateOf(0.45f)
    fun couleur(o: Outil = outil): Color = couleurs[o] ?: couleurDefaut(o)
    fun choisirCouleur(c: Color) { couleurs[outil] = c }
    fun opacite(o: Outil = outil): Float = if (o == Outil.SURLIGNER) opaciteSurlignage else 1f
    /** Effacer une zone : de quoi remplir la zone (EffacerFond.MODES), couleur choisie (0xRRGGBB), pipette en cours.
     *  Gardes sur l'appareil, comme sous Windows. */
    var remplissage by mutableStateOf("fond")
    var couleurRemplissage by mutableIntStateOf(0xFFFFFF)
    var pipette by mutableStateOf(false)
    private var charge = false
    fun chargerEffacer(ctx: android.content.Context) {
        if (charge) return
        charge = true
        val p = ctx.getSharedPreferences("effacer_zone", android.content.Context.MODE_PRIVATE)
        remplissage = p.getString("remplissage", "fond")?.takeIf { it in EffacerFond.MODES } ?: "fond"
        couleurRemplissage = p.getInt("couleur", 0xFFFFFF)
    }
    fun garderEffacer(ctx: android.content.Context) {
        ctx.getSharedPreferences("effacer_zone", android.content.Context.MODE_PRIVATE).edit()
            .putString("remplissage", remplissage).putInt("couleur", couleurRemplissage).apply()
    }
}

/** Volet (tablette) ou tiroir (telephone) « Annoter » : outils, couleur, epaisseur, opacite. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PanneauAnnoter(etat: EtatLecteur, choisi: () -> Unit = {}) {
    val r = etat.annot
    if (!etat.doc.modifiable) {
        Text(stringResource(R.string.non_modifiable), Modifier.padding(16.dp), color = Color.Gray)
        return
    }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(12.dp)) {
        Text(stringResource(R.string.annoter_titre), fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(8.dp))
        // 1. les groupes (Lire, Modifier le texte, Annoter, Effacer, Formulaire)
        var ouvert by remember { mutableStateOf(GroupeOutils.de(r.outil)) }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            GroupeOutils.entries.forEach { g ->
                val actif = ouvert == g
                val plusieurs = g.outils.size > 1
                Column(Modifier.width(76.dp).background(if (actif) Color(0xFFFCEBEC) else Color.White, RoundedCornerShape(8.dp))
                    .border(1.dp, if (actif) ROUGE else Color(0xFFE2E2E2), RoundedCornerShape(8.dp))
                    .clickable {
                        ouvert = g
                        if (!plusieurs) { r.outil = g.outils[0]; choisi() }
                    }.padding(vertical = 8.dp),
                    horizontalAlignment = Alignment.CenterHorizontally) {
                    // groupe a plusieurs outils : l'icone de l'outil en cours, et une fleche
                    val ic = if (plusieurs && r.outil in g.outils) r.outil.icone else g.icone
                    Icon(Icones.get(ic, if (actif) ROUGE else Color(0xFF444444)), null, tint = Color.Unspecified)
                    TexteAjuste(stringResource(g.texte) + if (plusieurs) " ▾" else "", 11.sp)
                }
            }
        }
        // 2. les outils du groupe ouvert
        if (ouvert.outils.size > 1) {
            Spacer(Modifier.height(8.dp))
            FlowRow(Modifier.fillMaxWidth().background(Color(0xFFF0F0F0), RoundedCornerShape(8.dp)).padding(6.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                ouvert.outils.forEach { o ->
                    val actif = r.outil == o
                    Column(Modifier.width(72.dp).background(if (actif) Color(0xFFFCEBEC) else Color.White, RoundedCornerShape(8.dp))
                        .border(1.dp, if (actif) ROUGE else Color(0xFFE2E2E2), RoundedCornerShape(8.dp))
                        .clickable { r.outil = o; choisi() }.padding(vertical = 6.dp),
                        horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icones.get(o.icone, if (actif) ROUGE else Color(0xFF444444)), null, tint = Color.Unspecified)
                        TexteAjuste(stringResource(o.texte), 10.sp, lignes = 2, centre = true)   // « Kontrollkästchen » : plus petit, jamais coupe
                    }
                }
            }
        }
        // creer un formulaire : reperer les zones a remplir de tout le document
        if (ouvert == GroupeOutils.FORMULAIRE) {
        Spacer(Modifier.height(10.dp))
        OutlinedButton(onClick = { etat.detecter = true; choisi() }, Modifier.fillMaxWidth()) {
            Icon(Icones.get("formulaire", ROUGE), null, tint = Color.Unspecified)
            Spacer(Modifier.width(8.dp))
            TexteAjuste(stringResource(R.string.detecter_champs), 14.sp)
        }
        OutlinedButton(onClick = { etat.ordreTab = etat.page; choisi() }, Modifier.fillMaxWidth()) {
            Icon(Icones.get("organiser", ROUGE), null, tint = Color.Unspecified)
            Spacer(Modifier.width(8.dp))
            TexteAjuste(stringResource(R.string.ordre_tabulation), 14.sp)
        }
        }
        if (r.outil == Outil.EFFACER_ZONE) RemplissageEffacer(r, choisi)
        if (r.outil != Outil.MAIN && r.outil != Outil.GOMME && r.outil != Outil.POSER && r.outil != Outil.TEXTE && !r.outil.cadre) {
            Spacer(Modifier.height(14.dp))
            Text(stringResource(R.string.couleur), fontSize = 13.sp)
            Palette(r.couleur()) { r.choisirCouleur(it) }
            if (r.outil == Outil.DESSIN || r.outil.forme) {
                Spacer(Modifier.height(10.dp))
                Text(stringResource(R.string.epaisseur, r.epaisseur.toInt()), fontSize = 13.sp)
                Slider(r.epaisseur, { r.epaisseur = it }, valueRange = 1f..12f, steps = 10)
            }
            if (r.outil == Outil.SURLIGNER) {
                Spacer(Modifier.height(10.dp))
                Text(stringResource(R.string.opacite, (r.opaciteSurlignage * 100).toInt()), fontSize = 13.sp)
                Slider(r.opaciteSurlignage, { r.opaciteSurlignage = it }, valueRange = 0.15f..1f)
            }
        }
        Spacer(Modifier.height(12.dp))
        Text(stringResource(aideOutil(r.outil)), fontSize = 12.sp, color = Color.Gray)
    }
}

/** Effacer une zone : remplir avec la couleur du fond (par defaut), du blanc, une autre couleur (palette ou pipette
 *  sur la page) ou le fond reconstitue, comme sous Windows. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun RemplissageEffacer(r: ReglagesAnnot, choisi: () -> Unit) {
    val ctx = LocalContext.current
    LaunchedEffect(Unit) { r.chargerEffacer(ctx) }
    Spacer(Modifier.height(14.dp))
    Text(stringResource(R.string.effacer_remplir), fontSize = 13.sp)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
        listOf("fond" to R.string.effacer_fond_auto, "blanc" to R.string.effacer_blanc,
            "couleur" to R.string.effacer_autre_couleur, "reconstituer" to R.string.effacer_reconstituer).forEach { (m, t) ->
            FilterChip(selected = r.remplissage == m, onClick = { r.remplissage = m; r.pipette = false; r.garderEffacer(ctx) },
                label = { Text(stringResource(t), fontSize = 12.sp) })
        }
    }
    if (r.remplissage == "couleur") {
        Palette(Color(0xFF000000.toInt() or r.couleurRemplissage)) {
            r.couleurRemplissage = (it.value shr 32).toInt() and 0xFFFFFF; r.pipette = false; r.garderEffacer(ctx)
        }
        Spacer(Modifier.height(6.dp))
        OutlinedButton(onClick = { r.pipette = true; choisi() }) {
            Icon(Icones.get("pipette", ROUGE), null, tint = Color.Unspecified)
            Spacer(Modifier.width(8.dp))
            TexteAjuste(stringResource(if (r.pipette) R.string.effacer_pipette_attente else R.string.effacer_pipette), 13.sp)
        }
    }
    Spacer(Modifier.height(4.dp))
    Text(stringResource(when (r.remplissage) {
        "blanc" -> R.string.effacer_aide_blanc
        "couleur" -> R.string.effacer_aide_couleur
        "reconstituer" -> R.string.effacer_aide_reconstituer
        else -> R.string.effacer_aide_fond
    }), fontSize = 12.sp, color = Color.Gray)
}

fun aideOutil(o: Outil): Int = when {
    o == Outil.MAIN -> R.string.aide_main
    o.texteSurligne -> R.string.aide_texte
    o == Outil.NOTE -> R.string.aide_note
    o == Outil.GOMME -> R.string.aide_gomme
    o == Outil.POSER -> R.string.aide_poser
    o == Outil.TEXTE -> R.string.aide_texte_modif
    o == Outil.IMAGE -> R.string.aide_image
    o.champ -> R.string.aide_champ
    o == Outil.EFFACER_ZONE -> R.string.aide_effacer_zone
    o == Outil.BIFFER -> R.string.aide_biffer
    o == Outil.SIGNER_NUM -> R.string.aide_signer_num
    else -> R.string.aide_dessin
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Palette(actuelle: Color, choisir: (Color) -> Unit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp),
        modifier = Modifier.padding(top = 6.dp)) {
        PALETTE.forEach { c ->
            val oui = c.value == actuelle.value
            Box(Modifier.size(34.dp).background(c, CircleShape)
                .border(if (oui) 3.dp else 1.dp, if (oui) Color(0xFF1462C2) else Color(0xFFBDBDBD), CircleShape)
                .clickable { choisir(c) })
        }
    }
}

/** Nom de ce qui est sous le doigt (titre de la feuille d'appui long). */
fun nomGenre(g: Int): Int = when (g) {
    PDFAnnotation.TYPE_HIGHLIGHT -> R.string.g_surlignage
    PDFAnnotation.TYPE_UNDERLINE, PDFAnnotation.TYPE_SQUIGGLY -> R.string.g_soulignement
    PDFAnnotation.TYPE_STRIKE_OUT -> R.string.g_barre
    PDFAnnotation.TYPE_TEXT -> R.string.g_note
    PDFAnnotation.TYPE_INK -> R.string.g_trace
    PDFAnnotation.TYPE_SQUARE -> R.string.outil_rectangle
    PDFAnnotation.TYPE_CIRCLE -> R.string.outil_ellipse
    PDFAnnotation.TYPE_LINE -> R.string.outil_fleche
    PDFAnnotation.TYPE_FREE_TEXT -> R.string.g_tampon
    PDFAnnotation.TYPE_STAMP -> R.string.g_image
    else -> R.string.g_autre
}

/** Appui long sur un marquage, un dessin, une note, un tampon : le changer ou le supprimer. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FeuilleAnnotation(etat: EtatLecteur, info: InfoAnnot, fermer: () -> Unit) {
    val portee = rememberCoroutineScope()
    var couleur by remember(info) { mutableStateOf(info.couleur.versCouleur()) }
    var epaisseur by remember(info) { mutableFloatStateOf(info.epaisseur.coerceIn(1f, 12f)) }
    var opacite by remember(info) { mutableFloatStateOf(info.opacite.coerceIn(0.15f, 1f)) }
    var texte by remember(info) { mutableStateOf(info.texte) }
    var genre by remember(info) { mutableIntStateOf(info.genre) }
    val marquage = info.genre in listOf(PDFAnnotation.TYPE_HIGHLIGHT, PDFAnnotation.TYPE_UNDERLINE,
        PDFAnnotation.TYPE_SQUIGGLY, PDFAnnotation.TYPE_STRIKE_OUT)
    val trait = info.genre == PDFAnnotation.TYPE_INK || info.genre == PDFAnnotation.TYPE_SQUARE ||
        info.genre == PDFAnnotation.TYPE_CIRCLE || info.genre == PDFAnnotation.TYPE_LINE || info.genre == PDFAnnotation.TYPE_FREE_TEXT
    val avecTexte = info.genre == PDFAnnotation.TYPE_TEXT || info.genre == PDFAnnotation.TYPE_FREE_TEXT
    ModalBottomSheet(onDismissRequest = fermer, containerColor = Color(0xFFF7F7F7),
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)) {
        Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 4.dp)) {
            // en tete : ce que c'est, et le supprimer tout de suite
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(stringResource(nomGenre(info.genre)), Modifier.weight(1f), fontWeight = FontWeight.SemiBold, fontSize = 17.sp)
                OutlinedButton(onClick = { portee.launch { etat.doc.supprimerAnnotation(info); fermer() } }) {
                    Icon(Icones.get("supprimer", Color(0xFFC62828)), null, tint = Color.Unspecified)
                    Spacer(Modifier.width(6.dp))
                    Text(stringResource(R.string.supprimer), color = Color(0xFFC62828))
                }
            }
            if (marquage) {
                Spacer(Modifier.height(10.dp))
                Text(stringResource(R.string.changer_en), fontSize = 13.sp)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    for ((g, o) in listOf(PDFAnnotation.TYPE_HIGHLIGHT to Outil.SURLIGNER, PDFAnnotation.TYPE_UNDERLINE to Outil.SOULIGNER,
                        PDFAnnotation.TYPE_STRIKE_OUT to Outil.BARRER)) {
                        FilterChip(selected = genre == g || (g == PDFAnnotation.TYPE_UNDERLINE && genre == PDFAnnotation.TYPE_SQUIGGLY),
                            onClick = { genre = g; if (g == PDFAnnotation.TYPE_HIGHLIGHT && opacite > 0.9f) opacite = 0.45f
                                else if (g != PDFAnnotation.TYPE_HIGHLIGHT) opacite = 1f },
                            label = { Text(stringResource(o.texte)) },
                            leadingIcon = { Icon(Icones.get(o.icone), null, Modifier.size(18.dp)) })
                    }
                }
            }
            if (info.objet) {
                // signature, paraphe, tampon : deplacer, taille, en mettre un autre a la place
                Spacer(Modifier.height(10.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { etat.decalageDepl = androidx.compose.ui.geometry.Offset.Zero; etat.deplacement = info; fermer() }) {
                        Text(stringResource(R.string.deplacer))
                    }
                    OutlinedButton(onClick = { (etat.portee ?: portee).launch { etat.doc.transformer(info, 0f, 0f, 1f / 1.2f) } }) { Text("−") }
                    OutlinedButton(onClick = { (etat.portee ?: portee).launch { etat.doc.transformer(info, 0f, 0f, 1.2f) } }) { Text("+") }
                    OutlinedButton(onClick = { etat.remplacer = info; etat.ouvrirSigner = true; fermer() }) {
                        Text(stringResource(R.string.changer))
                    }
                }
            }
            // une image (signature ou tampon de vos postes) n'a pas de couleur a changer
            if (info.genre != PDFAnnotation.TYPE_STAMP) {
                Spacer(Modifier.height(10.dp))
                Text(stringResource(R.string.couleur), fontSize = 13.sp)
                Palette(couleur) { couleur = it }
            }
            if (trait) {
                Spacer(Modifier.height(10.dp))
                Text(stringResource(R.string.epaisseur, epaisseur.toInt()), fontSize = 13.sp)
                Slider(epaisseur, { epaisseur = it }, valueRange = 1f..12f, steps = 10)
            }
            Spacer(Modifier.height(10.dp))
            Text(stringResource(R.string.opacite, (opacite * 100).toInt()), fontSize = 13.sp)
            Slider(opacite, { opacite = it }, valueRange = 0.15f..1f)
            if (avecTexte) {
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(texte, { texte = it }, Modifier.fillMaxWidth(), label = { Text(stringResource(R.string.texte_note)) },
                    minLines = 2)
            }
            Spacer(Modifier.height(14.dp))
            FlowRow(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp, Alignment.End)) {   // passe a la ligne, jamais coupe
                TextButton(onClick = fermer) { Text(stringResource(R.string.annuler)) }
                Button(onClick = {
                    portee.launch {
                        if (marquage && genre != info.genre) etat.doc.changerGenre(info, genre, couleur.versPdf(), opacite)
                        else etat.doc.modifierAnnotation(info, if (info.genre == PDFAnnotation.TYPE_STAMP) null else couleur.versPdf(), opacite, if (trait) epaisseur else null,
                            if (avecTexte && texte != info.texte) texte else null)
                        fermer()
                    }
                }, colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) { Text(stringResource(R.string.appliquer)) }
            }
            Spacer(Modifier.height(16.dp))
        }
    }
}
