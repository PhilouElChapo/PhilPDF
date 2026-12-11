package io.github.philouelchapo.philpdf

import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.os.Bundle
import android.os.CancellationSignal
import android.os.ParcelFileDescriptor
import android.print.PageRange
import android.print.PrintAttributes
import android.print.PrintDocumentAdapter
import android.print.PrintDocumentInfo
import android.print.PrintManager
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.nestedscroll.NestedScrollConnection
import androidx.compose.ui.input.nestedscroll.NestedScrollSource
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.gestures.calculateCentroid
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.horizontalScroll
import androidx.compose.ui.geometry.isSpecified
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.FileProvider
import kotlinx.coroutines.launch

/** Ce que montre le volet (tablette) ou le tiroir (telephone). */
enum class Volet { VIGNETTES, SIGNETS, COMMENTAIRES, RECHERCHE, ANNOTER, SIGNER, PLUS }

/** Etat partage du lecteur : page, zoom, recherche. */
class EtatLecteur(val doc: DocumentPdf, val liste: LazyListState) {
    var echelle by mutableFloatStateOf(1f)
    var decalage by mutableStateOf(Offset.Zero)
    var recherche by mutableStateOf("")
    var trouves by mutableStateOf<List<Trouve>>(emptyList())
    var cherche by mutableStateOf(false)
    val annot = ReglagesAnnot()
    var selection by mutableStateOf<InfoAnnot?>(null)       // annotation en cours de modification (appui long)
    var noteA by mutableStateOf<Pair<Int, com.artifex.mupdf.fitz.Point>?>(null)
    /** Modifier le texte, toucher hors du texte : ajouter du texte ici, ou l'image / la reconnaissance (comme Windows). */
    var ajoutTexte by mutableStateOf<ChoixVide?>(null)
    var demandeEnregistrer by mutableStateOf(false)
    var aPoser by mutableStateOf<APoser?>(null)            // signature, paraphe ou tampon choisi
    var champ by mutableStateOf<InfoChamp?>(null)           // champ de formulaire en cours de saisie
    var fantome by mutableStateOf<Pair<Int, Offset>?>(null) // apercu de ce qui va etre pose : page, centre en points
    /** Signature ou tampon pose en cours de deplacement (appui long > Deplacer) et decalage du doigt, en points. */
    var deplacement by mutableStateOf<InfoAnnot?>(null)
    var decalageDepl by mutableStateOf(Offset.Zero)
    /** Champ de formulaire (texte, case, liste, signature...) que l'on deplace ou redimensionne : son cadre en cours,
     *  en points (x0, y0, x1, y1), applique a « Ici » ; le coin bas droit change la taille (comme les poignees Windows). */
    var champDepl by mutableStateOf<InfoChamp?>(null)
    var cadreChamp by mutableStateOf(floatArrayOf())
    fun reprendreChamp(c: InfoChamp) { if (c.cadre.size == 4) { cadreChamp = c.cadre.copyOf(); champDepl = c } }
    /** Appui long > Changer : la prochaine signature ou le prochain tampon choisi prend sa place. */
    var remplacer by mutableStateOf<InfoAnnot?>(null)
    var ouvrirSigner by mutableStateOf(false)
    /** Modifier le texte : paragraphe touche (fenetre d'edition), et petit message a montrer. */
    var paragraphe by mutableStateOf<Paragraphe?>(null)
    var message by mutableStateOf<String?>(null)
    var organiser by mutableStateOf(false)                  // ecran « Organiser les pages »
    var lectureFluide by mutableStateOf(false)              // ecran « Lecture fluide »
    var resumeIa by mutableStateOf(false)                   // « Resumer avec l'IA »
    var reglagesIa by mutableStateOf(false)
    var redresser by mutableStateOf<Int?>(null)               // « Redresser la page » : page choisie
    /** Biffer : zones marquees (page, rectangle en points), supprimees seulement a « Biffer ». */
    val biffage = androidx.compose.runtime.mutableStateListOf<Pair<Int, com.artifex.mupdf.fitz.Rect>>()
    var confirmerBiffage by mutableStateOf(false)
    var rechercheBiffage by mutableStateOf(false)            // « Rechercher et biffer »
    var assainir by mutableStateOf(false)                    // « Supprimer les informations masquees »
    var lecture by mutableStateOf<LectureVoix?>(null)        // lecture a voix haute en cours
    var lectureZone by mutableStateOf<Pair<Int, com.artifex.mupdf.fitz.Rect>?>(null)
    var assistant by mutableStateOf(false)                   // « Assistant PhilPDF »
    var envoyerCopie by mutableStateOf<Nuage?>(null)         // « Partager › Envoyer une copie sur ce compte »
    val assistantMessages = androidx.compose.runtime.mutableStateListOf<MessageAssistant>()
    var assistantZones by mutableStateOf<List<Pair<Int, com.artifex.mupdf.fitz.Rect>>>(emptyList())   // apercu (pointilles)
    var ouvrirVolet by mutableStateOf<Volet?>(null)          // « Montre-moi » : ouvrir le menu Plus...
    var surligneLigne: String?
        get() = Guide.ligne
        set(v) { Guide.ligne = v }
    var filigrane by mutableStateOf(false)                  // « Filigrane, en-tete et pied de page »
    var nettoyer by mutableStateOf<Int?>(null)              // « Nettoyer un scan » : page choisie
    var traduire by mutableStateOf(false)                   // « Traduire le document »
    var expliquer by mutableStateOf(false)                  // « Expliquer simplement »
    var remplirIa by mutableStateOf(false)                  // « Remplir avec l'IA »
    var signalerIa by mutableStateOf(false)                 // « Signaler un resultat de l'IA »
    var classer by mutableStateOf(false)                    // « Renommer et classer »
    var editerSignets by mutableStateOf(false)              // « Modifier les signets »
    var rubrique by mutableStateOf<String?>(null)           // rubrique ouverte du menu Plus
    var extraire by mutableStateOf(false)                   // « Extraire les donnees »
    var enregistrerSous by mutableStateOf<String?>(null)    // enregistrer une copie sous ce nom (selecteur d'Android)
    var quitterBiffage by mutableStateOf(false)
    var ocr by mutableStateOf<Int?>(null)                   // reconnaissance du texte proposee (page de depart)
    var ocrAuto = false                                     // document numerise : reconnaissance lancee d'office
    var ocrPages: List<Int>? = null                         // reconnaissance lancee d'office sur ces pages
    var dessine by mutableStateOf<Pair<Int, com.artifex.mupdf.fitz.Point>?>(null)   // texte dessine touche
    var apresOcr: Pair<Int, com.artifex.mupdf.fitz.Point>? = null    // paragraphe a ouvrir une fois le texte reconnu
    var choixPartage by mutableStateOf(false)               // envoyer le fichier ou un lien
    var detecter by mutableStateOf(false)                   // creer un formulaire : champs reperes a choisir
    var champOptions by mutableStateOf<InfoChamp?>(null)    // appui long sur un champ : renommer, supprimer
    var signerAvec by mutableStateOf<Identite?>(null)       // signature numerique : certificat choisi
    var cadreSignature by mutableStateOf<Pair<Int, com.artifex.mupdf.fitz.Rect>?>(null)
    var verifierSignatures by mutableStateOf(false)
    var champSignature by mutableStateOf<String?>(null)     // champ de signature vide touche : signer dedans
    var nouveauBouton by mutableStateOf<Pair<Int, com.artifex.mupdf.fitz.Rect>?>(null)     // bouton d'action a regler
    var ordreTab by mutableStateOf<Int?>(null)
    var reinitialiser by mutableStateOf(false)                 // bouton « Reinitialiser » : confirmation                // ordre de tabulation de cette page
    var nouvelleListe by mutableStateOf<Pair<Int, com.artifex.mupdf.fitz.Rect>?>(null)   // liste deroulante a remplir
    /** Outil Images : image choisie, repere de sa page (PDF -> ecran), geste en cours (apercu du cadre). */
    var image by mutableStateOf<ImagesPdf.Placee?>(null)
    var repereImage by mutableStateOf(ImagesPdf.M.I)
    var gesteImage by mutableStateOf<ImagesPdf.M?>(null)
    var texteImagePartagee = ""
    /** Portee du lecteur : une pose lancee ici va au bout meme quand l'apercu disparait de l'ecran. */
    var portee: kotlinx.coroutines.CoroutineScope? = null
    val page: Int get() = liste.firstVisibleItemIndex
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Lecteur(doc: DocumentPdf, ouvrirFichier: (java.io.File) -> Unit = {}, fermer: () -> Unit) {
    val ctx = LocalContext.current
    val etat = remember(doc) { EtatLecteur(doc, LazyListState()) }
    var quitter by remember { mutableStateOf(false) }
    var fermerApres by remember { mutableStateOf(false) }
    var avertirPartage by remember { mutableStateOf<Pair<android.net.Uri, Boolean>?>(null) }
    val portee = rememberCoroutineScope()
    etat.portee = portee
    etat.texteImagePartagee = stringResource(R.string.image_partagee)
    val erreurEcriture = stringResource(R.string.enregistrement_impossible)
    val enregistre = stringResource(R.string.enregistre)
    var dansDocuments: android.net.Uri? = null
    fun ecrireVers(u: android.net.Uri, puisFermer: Boolean) {
        portee.launch {
            try {
                doc.enregistrer(ctx, u)
                if (Distants.partage(ctx, u) != null) Distants.origine(ctx, u)?.let { (_, o) ->   // date du Drive apres envoi
                    Nuage.liste(ctx).firstOrNull { it.id == o.compte }?.let { n -> Distants.marquerPartage(ctx, u, n.modifieLe(ctx, o.id)) } }
                if (u != doc.uri) { doc.cible = u; doc.cibleCompte = null }    // « Enregistrer » y réécrira la prochaine fois
                Journal.ecrire("enregistrement", "${doc.nom} : enregistré (${if (u == doc.uri) "même fichier" else "autre nom"})")
                android.widget.Toast.makeText(ctx, if (u == dansDocuments) ctx.getString(R.string.enregistre_documents, doc.nom)
                    else enregistre, android.widget.Toast.LENGTH_SHORT).show()
                Avis.apresEnregistrement(ctx)
                if (puisFermer) fermer()
            } catch (e: ErreurCompte) {       // copie gardee sur le telephone, mais pas renvoyee au compte
                Journal.ecrire("enregistrement", "${doc.nom} : renvoi au compte impossible (${e.message})")
                android.widget.Toast.makeText(ctx, e.message, android.widget.Toast.LENGTH_LONG).show()
            } catch (e: Exception) {
                Journal.ecrire("enregistrement", "${doc.nom} : écriture impossible ($e)")
                android.widget.Toast.makeText(ctx, erreurEcriture, android.widget.Toast.LENGTH_LONG).show()
            }
        }
    }
    val autreNom = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.CreateDocument("application/pdf")) { u ->
        if (u != null) ecrireVers(u, fermerApres)
    }
    // Autre nom : le selecteur d'Android, comme avant (il garde votre tri et votre dossier) ; « Enregistrer dans le
    // cloud » ouvre le compte prefere (pCloud, kDrive, WebDAV...), on peut y changer de compte
    var sousCompte by remember { mutableStateOf<Pair<String, Nuage>?>(null) }
    val parcourables = remember { comptesParcourables(ctx) }
    // « Partager › Envoyer une copie sur un compte » : meme ecran, mais le document garde son emplacement
    var copieSeule by remember { mutableStateOf(false) }
    LaunchedEffect(etat.envoyerCopie) {
        etat.envoyerCopie?.let { c -> etat.envoyerCopie = null; copieSeule = true; sousCompte = doc.nom to c }
    }
    LaunchedEffect(etat.enregistrerSous) { etat.enregistrerSous?.let { n -> etat.enregistrerSous = null; autreNom.launch(n) } }
    fun envoyerAuCompte(c: Nuage, dossier: String, nom: String) {
            portee.launch {
                try {
                    val octets = doc.copieAJour(ctx).readBytes()
                    val chemin = c.envoyerChemin(ctx, dossier, nom, octets)
                    if (!copieSeule) { doc.cibleCompte = Triple(c, dossier, nom); doc.cible = null; doc.modifie = false }
                    Journal.ecrire("enregistrement", "${doc.nom} : copie sur ${c.fournisseur(ctx).nom} ($chemin)")
                    android.widget.Toast.makeText(ctx, ctx.getString(if (copieSeule) R.string.empl_copie_envoyee else R.string.empl_enregistre, c.fournisseur(ctx).nom, chemin),
                        android.widget.Toast.LENGTH_LONG).show()
                    Avis.apresEnregistrement(ctx)
                    if (fermerApres) fermer()
                } catch (e: Exception) {
                    Journal.ecrire("enregistrement", "${doc.nom} : envoi impossible ($e)")
                    android.widget.Toast.makeText(ctx, e.message ?: e.toString(), android.widget.Toast.LENGTH_LONG).show()
                }
            }
    }
    sousCompte?.let { (n, c0) ->
        EcranFichiers(c0, fermer = { sousCompte = null; copieSeule = false }, ouvrir = {}, nomDefaut = n, enregistrer = { c, dossier, nom ->
            envoyerAuCompte(c, dossier, nom)
        })
    }
    // retour : si le document est modifie, on demande (rien ne se perd en silence)
    BackHandler { if (doc.modifie) quitter = true else fermer() }
    val fermerDemande = { if (doc.modifie) quitter = true else fermer() }
    var deverrouille by remember(doc) { mutableStateOf(!doc.besoinMotDePasse()) }
    var tailles by remember(doc) { mutableStateOf<List<Pair<Float, Float>>?>(null) }
    LaunchedEffect(doc, deverrouille) {
        if (deverrouille) {
            val t = doc.tailles()
            tailles = t
            if (!doc.neuf) Recents.ajouter(ctx, doc.uri, doc.nom, t.size)
            if (doc.ocrAuto) { doc.ocrAuto = false; etat.ocrAuto = true; etat.ocr = 0 }
            val p = PagesLues.lire(ctx, doc.uri.toString())        // on reprend la ou on s'etait arrete
            if (p in 1 until t.size) etat.liste.scrollToItem(p)
            Miniatures.fabriquer(ctx, doc)
        }
    }
    // pages ajoutees, retirees, deplacees ou pivotees (organiser, annuler) : leurs tailles sont relues
    LaunchedEffect(doc.pagesVersion) {
        if (deverrouille && doc.pagesVersion > 0) tailles = doc.tailles()
    }
    LaunchedEffect(etat.liste.firstVisibleItemIndex) { PagesLues.ecrire(ctx, doc.uri.toString(), etat.page) }

    val t = tailles
    when {
        !deverrouille -> Box(Modifier.fillMaxSize()) { DemandeMotDePasse(doc, { deverrouille = true }, fermer) }
        t == null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text(stringResource(R.string.ouverture)) }
        else -> BoxWithConstraints(Modifier.fillMaxSize()) {
            // grand ecran (tablette, telephone a l'horizontale) : disposition Windows ; sinon : telephone
            if (maxWidth >= 720.dp) DispositionTablette(etat, t, fermerDemande) else DispositionTelephone(etat, t, fermerDemande)
        }
    }
    etat.selection?.let { FeuilleAnnotation(etat, it) { etat.selection = null } }
    etat.champ?.let { SaisieChamp(etat, it) { etat.champ = null } }
    etat.paragraphe?.let { p -> EditeurTexte(etat, p) { etat.paragraphe = null } }
    if (etat.choixPartage) ChoixPartage(etat) { etat.choixPartage = false }
    if (etat.detecter) DetectionChamps(etat) { etat.detecter = false }
    etat.cadreSignature?.let { (n, r) -> DialogueSigner(etat, n, r, etat.champSignature) {
        etat.cadreSignature = null; etat.champSignature = null; etat.annot.outil = Outil.MAIN } }
    etat.nouvelleListe?.let { (n, r) -> DialogueListe(etat, n, r) { etat.nouvelleListe = null } }
    etat.nouveauBouton?.let { (n, r) -> DialogueBouton(etat, n, r, tailles?.size ?: 1) { etat.nouveauBouton = null } }
    etat.ordreTab?.let { n -> DialogueOrdre(etat, n) { etat.ordreTab = null } }
    if (etat.reinitialiser) AlertDialog(onDismissRequest = { etat.reinitialiser = false },
        text = { Text(stringResource(R.string.reinitialiser_question)) },
        confirmButton = { TextButton(onClick = { etat.reinitialiser = false; portee.launch { doc.reinitialiserFormulaire() } }) { Text(stringResource(R.string.action_reinitialiser)) } },
        dismissButton = { TextButton(onClick = { etat.reinitialiser = false }) { Text(stringResource(R.string.annuler)) } })
    if (etat.verifierSignatures) DialogueVerifier(etat) { etat.verifierSignatures = false }
    // PDF signe : on le dit a l'ouverture (valide, approuvee, modifie depuis...)
    LaunchedEffect(doc, deverrouille) {
        if (deverrouille) try {
            val l = doc.signatures(ctx)
            if (l.isNotEmpty()) etat.message = l.joinToString("\n") { s -> ctx.getString(R.string.sig_signe_par, s.nom) + " : " + etatSignature(ctx, s).first }
        } catch (_: Exception) {}
    }
    etat.champOptions?.let { c -> OptionsChamp(etat, c) { etat.champOptions = null } }
    if (etat.organiser && t != null) OrganiserPages(etat, t) { etat.organiser = false }
    if (etat.lectureFluide && t != null) LectureFluide(etat, t.size) { n ->
        etat.lectureFluide = false
        if (n != null) portee.launch { etat.liste.scrollToItem(n) }
    }
    etat.ocr?.let { n -> DialogueOcr(etat, n) { etat.ocr = null } }
    etat.dessine?.let { (n, pt) ->
        AlertDialog(onDismissRequest = { etat.dessine = null }, title = { Text(stringResource(R.string.texte_dessine_titre)) },
            text = { Text(stringResource(R.string.texte_dessine_explication)) },
            confirmButton = { TextButton(onClick = {
                etat.dessine = null; etat.apresOcr = n to pt; etat.ocrPages = listOf(n); etat.ocr = n
            }) { Text(stringResource(R.string.texte_dessine_rendre)) } },
            dismissButton = { TextButton(onClick = { etat.dessine = null }) { Text(stringResource(R.string.annuler)) } })
    }
    if (etat.resumeIa) ResumeIa(etat, ouvrirFichier) { etat.resumeIa = false }
    if (etat.reglagesIa) ReglagesIa { etat.reglagesIa = false }
    etat.redresser?.let { n -> RedresserPage(etat, n) { etat.redresser = null } }
    if (etat.filigrane) FiligraneEnteteUi(etat) { etat.filigrane = false }
    if (etat.rechercheBiffage) RechercheBiffageUi(etat) { etat.rechercheBiffage = false }
    if (etat.assainir) AssainirUi(etat) { etat.assainir = false }
    if (etat.assistant) AssistantUi(etat, tailles?.size ?: 1, ouvrirFichier) { etat.assistant = false }
    DisposableEffect(etat) { onDispose { etat.lecture?.arreter(); etat.lecture = null } }
    etat.nettoyer?.let { n -> NettoyerScanUi(etat, n) { etat.nettoyer = null } }
    if (etat.traduire) TraduireUi(etat, ouvrirFichier) { etat.traduire = false }
    if (etat.expliquer) ExpliquerIa(etat) { etat.expliquer = false }
    if (etat.remplirIa) RemplirIa(etat) { etat.remplirIa = false }
    if (etat.signalerIa) SignalerIa("Menu Plus (dernière réponse)", Signalement.derniere) { etat.signalerIa = false }
    if (etat.classer) ClasserIa(etat) { etat.classer = false }
    if (etat.extraire) ExtraireIa(etat) { etat.extraire = false }
    if (etat.editerSignets && t != null) EditeurSignets(etat, t.size, etat.page) { etat.editerSignets = false }
    etat.message?.let { m ->
        val txt = if (m == "aucun_texte") stringResource(R.string.aucun_texte) else m
        LaunchedEffect(m) { android.widget.Toast.makeText(ctx, txt, android.widget.Toast.LENGTH_LONG).show(); etat.message = null }
    }
    etat.ajoutTexte?.let { ch -> AjoutTexte(ch, fermer = { etat.ajoutTexte = null },
        ocr = { etat.ajoutTexte = null; etat.ocr = ch.page },
        image = ch.image?.let { f -> { etat.ajoutTexte = null; f() } }) { texte, taille, couleur ->
        etat.ajoutTexte = null
        portee.launch { if (!doc.ajouterTexte(ch.page, ch.point, texte, taille, couleur)) etat.message = ctx.getString(R.string.ajout_texte_impossible) }
    } }
    etat.noteA?.let { (n, pt) -> DemandeNote({ etat.noteA = null }) { texte ->
        etat.noteA = null
        portee.launch { doc.note(n, pt, texte, etat.annot.couleur(Outil.NOTE).versPdf()) }
    } }
    avertirPartage?.let { (u, q) ->
        var ailleurs by remember { mutableStateOf(false) }
        LaunchedEffect(u) {
            val avant = Distants.partage(ctx, u) ?: ""
            val (_, o) = Distants.origine(ctx, u) ?: return@LaunchedEffect
            val n = Nuage.liste(ctx).firstOrNull { it.id == o.compte } ?: return@LaunchedEffect
            val maintenant = n.modifieLe(ctx, o.id)
            ailleurs = avant.isNotEmpty() && maintenant.isNotEmpty() && maintenant != avant
        }
        AlertDialog(onDismissRequest = { avertirPartage = null },
            title = { Text(stringResource(if (ailleurs) R.string.partage_modifie_ailleurs else R.string.partage_fichier_titre)) },
            text = { Text(stringResource(if (ailleurs) R.string.partage_modifie_ailleurs_q else R.string.partage_avertir, doc.nom)) },
            confirmButton = { TextButton(onClick = {
                avertirPartage = null
                ecrireVers(u, q)
            }) { Text(stringResource(if (ailleurs) R.string.remplacer else R.string.enregistrer)) } },
            dismissButton = { Row {
                if (ailleurs) TextButton(onClick = { avertirPartage = null; fermerApres = q
                    autreNom.launch(doc.nom.removeSuffix(".pdf") + Textes.t(R.string.suffixe_modifie) + ".pdf") }) {
                    Text(stringResource(R.string.autre_nom)) }
                TextButton(onClick = { avertirPartage = null }) { Text(stringResource(R.string.annuler)) }
            } })
    }
    // « Enregistrer » : toujours la question, meme fichier ou autre nom
    if (etat.demandeEnregistrer || quitter) {
        val q = quitter
        AlertDialog(onDismissRequest = { etat.demandeEnregistrer = false; quitter = false },
            title = { Text(stringResource(if (q) R.string.enregistrer_modifs else R.string.enregistrer)) },
            text = { Text(stringResource(if (doc.neuf && doc.cible == null && doc.cibleCompte == null) R.string.ou_enregistrer_neuf
                else R.string.ou_enregistrer, doc.nom)) },
            confirmButton = {
                Column(horizontalAlignment = Alignment.End) {
                    // « Enregistrer » d'un geste, toujours en premier : le fichier d'origine, sinon là où il a été enregistré
                    // la dernière fois, sinon (document neuf : scan, combinaison, traduction) dans Documents › PhilPDF
                    val ici = if (!doc.neuf) doc.uri else doc.cible
                    val compte = doc.cibleCompte
                    when {
                        ici != null -> TextButton(onClick = {
                            etat.demandeEnregistrer = false; quitter = false
                            // fichier partage par lien : ceux qui ont le lien verront la nouvelle version (on previent)
                            if (Distants.partage(ctx, ici) != null) avertirPartage = ici to q else ecrireVers(ici, q)
                        }) {
                            Text(stringResource(if (doc.neuf) R.string.enregistrer_meme_endroit else R.string.meme_fichier))
                        }
                        compte != null -> TextButton(onClick = {
                            etat.demandeEnregistrer = false; quitter = false; fermerApres = q
                            envoyerAuCompte(compte.first, compte.second, compte.third)
                        }) { Text(stringResource(R.string.enregistrer_meme_endroit)) }
                        android.os.Build.VERSION.SDK_INT >= 29 -> TextButton(onClick = {
                            etat.demandeEnregistrer = false; quitter = false
                            val u = creerDansDocuments(ctx, doc.nom)
                            if (u == null) { fermerApres = q; autreNom.launch(doc.nom) } else { dansDocuments = u; ecrireVers(u, q) }
                        }) { Text(stringResource(R.string.enregistrer_documents)) }
                    }
                    val nomPropose = if (doc.neuf) doc.nom else doc.nom.removeSuffix(".pdf").removeSuffix(".PDF") + Textes.t(R.string.suffixe_modifie) + ".pdf"
                    TextButton(onClick = {
                        etat.demandeEnregistrer = false; quitter = false; fermerApres = q
                        autreNom.launch(nomPropose)
                    }) { Text(stringResource(R.string.autre_nom)) }
                    if (parcourables.isNotEmpty()) TextButton(onClick = {
                        etat.demandeEnregistrer = false; quitter = false; fermerApres = q
                        sousCompte = nomPropose to parcourables.first()
                    }) {
                        Icon(Icones.get("nuage", ROUGE), null, Modifier.size(18.dp), tint = Color.Unspecified)
                        Spacer(Modifier.width(6.dp))
                        Text(stringResource(R.string.enregistrer_cloud, parcourables.first().fournisseur(ctx).nom))
                    }
                    if (q) TextButton(onClick = { quitter = false; fermer() }) {
                        Text(stringResource(R.string.ne_pas_enregistrer), color = Color(0xFFC62828))
                    }
                    // Annuler dans la même colonne : alignée à droite sous les autres, jamais par-dessus
                    TextButton(onClick = { etat.demandeEnregistrer = false; quitter = false }) { Text(stringResource(R.string.annuler)) }
                }
            })
    }
}

/** Toucher hors du texte, outil « Modifier le texte ». */
class ChoixVide(val page: Int, val point: com.artifex.mupdf.fitz.Point, val image: (() -> Unit)?, val ocr: Boolean)

/** Ajouter du texte simple a l'endroit touche (vrai texte de la page, modifiable ensuite comme le reste), avec la
 *  taille et la couleur ; si une image ou un scan est la, on peut aussi la travailler ou reconnaitre son texte. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AjoutTexte(ch: ChoixVide, fermer: () -> Unit, ocr: () -> Unit, image: (() -> Unit)?, valider: (String, Float, Int) -> Unit) {
    var t by remember { mutableStateOf("") }
    var taille by remember { mutableFloatStateOf(11f) }
    var couleur by remember { mutableIntStateOf(0x000000) }
    AlertDialog(onDismissRequest = fermer, title = { Text(stringResource(R.string.ajout_texte_titre)) },
        text = {
            Column(Modifier.verticalScroll(androidx.compose.foundation.rememberScrollState())) {
                OutlinedTextField(t, { t = it }, Modifier.fillMaxWidth(), minLines = 2,
                    placeholder = { Text(stringResource(R.string.ajout_texte_aide)) })
                Spacer(Modifier.height(8.dp))
                FlowRow(verticalArrangement = Arrangement.Center, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    for (v in listOf(9f, 11f, 14f, 18f, 24f)) FilterChip(taille == v, { taille = v }, label = { Text("${v.toInt()}") })
                }
                FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    for (c in listOf(0x000000, 0x1A4FB4, 0xC62828)) Box(Modifier.padding(vertical = 6.dp).size(30.dp)
                        .background(Color(0xFF000000.toInt() or c), androidx.compose.foundation.shape.CircleShape)
                        .border(if (couleur == c) 3.dp else 0.dp, Color(0xFFFFB300), androidx.compose.foundation.shape.CircleShape)
                        .clickable { couleur = c })
                }
                if (image != null || ch.ocr) {
                    HorizontalDivider(Modifier.padding(vertical = 8.dp))
                    if (image != null) TextButton(onClick = image) { Text(stringResource(R.string.ajout_texte_image)) }
                    if (ch.ocr) TextButton(onClick = ocr) { Text(stringResource(R.string.ocr_titre_menu)) }
                }
            }
        },
        confirmButton = { TextButton(onClick = { if (t.isNotBlank()) valider(t.trimEnd(), taille, couleur) else fermer() }, enabled = t.isNotBlank()) {
            Text(stringResource(R.string.ajout_texte_ajouter)) } },
        dismissButton = { TextButton(onClick = fermer) { Text(stringResource(R.string.annuler)) } })
}

@Composable
private fun DemandeNote(fermer: () -> Unit, valider: (String) -> Unit) {
    var t by remember { mutableStateOf("") }
    AlertDialog(onDismissRequest = fermer, title = { Text(stringResource(R.string.outil_note)) },
        text = { OutlinedTextField(t, { t = it }, Modifier.fillMaxWidth(), minLines = 3) },
        confirmButton = { TextButton(onClick = { if (t.isNotBlank()) valider(t) else fermer() }) { Text(stringResource(R.string.ok)) } },
        dismissButton = { TextButton(onClick = fermer) { Text(stringResource(R.string.annuler)) } })
}

/** Annuler, retablir, enregistrer : dans la barre du haut (tablette et telephone). */
@Composable
internal fun BoutonsEdition(etat: EtatLecteur) {
    val portee = rememberCoroutineScope()
    val d = etat.doc
    // toucher : annule (retablit) la derniere etape et dit laquelle ; appui long : liste des modifications
    BoutonHistorique(etat, retablir = false)
    BoutonHistorique(etat, retablir = true)
    IconButton(onClick = { etat.demandeEnregistrer = true }, enabled = d.modifie) {
        Icon(Icones.get("enregistrer", if (d.modifie) ROUGE else Color(0xFFBBBBBB)), stringResource(R.string.enregistrer), tint = Color.Unspecified)
    }
}

// ================================================================ tablette : barre d'outils + volets retractables
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DispositionTablette(etat: EtatLecteur, tailles: List<Pair<Float, Float>>, fermer: () -> Unit) {
    val ctx = LocalContext.current
    var gauche by remember { mutableStateOf<Volet?>(Volet.VIGNETTES) }
    var droite by remember { mutableStateOf<Volet?>(null) }
    LaunchedEffect(etat.ouvrirVolet) { etat.ouvrirVolet?.let { droite = it; etat.ouvrirVolet = null } }
    LaunchedEffect(etat.ouvrirSigner) { if (etat.ouvrirSigner) { droite = Volet.SIGNER; etat.ouvrirSigner = false } }
    var allerA by remember { mutableStateOf(false) }
    val portee = rememberCoroutineScope()
    Column(Modifier.fillMaxSize().background(Color(0xFFF3F3F3))) {
        // barre du haut : nom, puis outils (passe a la ligne si la place manque)
        Row(Modifier.fillMaxWidth().background(Color.White).padding(horizontal = 4.dp, vertical = 2.dp),
            verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = fermer) { Icon(Icons.AutoMirrored.Filled.ArrowBack, stringResource(R.string.retour)) }
            Text(etat.doc.nom, Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.SemiBold)
            FlowRow(horizontalArrangement = Arrangement.End) {
                BoutonAssistant(etat)
                BoutonsEdition(etat)
                Bouton("rechercher", stringResource(R.string.rechercher)) { droite = if (droite == Volet.RECHERCHE) null else Volet.RECHERCHE }
                Bouton("zoom_moins", stringResource(R.string.zoom_moins)) { etat.echelle = (etat.echelle / 1.25f).coerceAtLeast(1f); if (etat.echelle == 1f) etat.decalage = Offset.Zero }
                Bouton("zoom_plus", stringResource(R.string.zoom_plus)) { etat.echelle = (etat.echelle * 1.25f).coerceAtMost(5f) }
                Bouton("largeur", stringResource(R.string.ajuster)) { etat.echelle = 1f; etat.decalage = Offset.Zero }
                Bouton("oeil", stringResource(R.string.lecture_fluide)) { etat.lectureFluide = true }
                Bouton("ia", stringResource(R.string.ia_resumer)) { etat.resumeIa = true }
                Bouton("suivante", stringResource(R.string.aller_page)) { allerA = true }
                Bouton("courriel", stringResource(R.string.partager)) { etat.choixPartage = true }
                Bouton("imprimer", stringResource(R.string.imprimer)) { portee.launch { imprimer(ctx, etat.doc) } }
            }
        }
        HorizontalDivider(color = Color(0xFFE2E2E2))
        Row(Modifier.weight(1f).fillMaxWidth()) {
            // volet gauche : replie, il reste une colonne d'icones (jamais disparu)
            Rail(listOf(Volet.VIGNETTES to "organiser", Volet.SIGNETS to "liste_fichiers", Volet.COMMENTAIRES to "commentaire"), gauche) {
                gauche = if (gauche == it) null else it
            }
            gauche?.let { v ->
                Box(Modifier.width(230.dp).fillMaxHeight().background(Color(0xFFF7F7F7))) {
                    ContenuVolet(v, etat, tailles) { n -> portee.launch { etat.liste.scrollToItem(n) } }
                }
                VerticalDivider(color = Color(0xFFE2E2E2))
            }
            Box(Modifier.weight(1f).fillMaxHeight()) {
                Pages(etat, tailles, Modifier.fillMaxSize())
                IndicateurPage(etat, tailles.size, Modifier.align(Alignment.BottomEnd))
                if (etat.annot.outil == Outil.BIFFER) BarreBiffer(etat, Modifier.align(Alignment.TopCenter).padding(top = 8.dp))
                etat.lecture?.let { BarreLecture(etat, it, Modifier.align(Alignment.BottomCenter).padding(bottom = 8.dp)) }
            }
            droite?.let { v ->
                VerticalDivider(color = Color(0xFFE2E2E2))
                Box(Modifier.width(280.dp).fillMaxHeight().background(Color(0xFFF7F7F7))) {
                    ContenuVolet(v, etat, tailles) { n -> portee.launch { etat.liste.scrollToItem(n) } }
                }
            }
            Rail(listOf(Volet.RECHERCHE to "rechercher", Volet.ANNOTER to "surligner", Volet.SIGNER to "signer", Volet.PLUS to "info"), droite) {
                droite = if (droite == it) null else it
            }
        }
    }
    if (allerA) AllerALaPage(tailles.size, { allerA = false }) { n -> portee.launch { etat.liste.scrollToItem(n) } }
}

@Composable
private fun Rail(elements: List<Pair<Volet, String>>, actif: Volet?, choisir: (Volet) -> Unit) {
    Column(Modifier.width(52.dp).fillMaxHeight().background(Color.White).padding(top = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally) {
        elements.forEach { (v, icone) ->
            val oui = v == actif
            IconButton(onClick = { choisir(v) }, modifier = Modifier.background(if (oui) Color(0xFFFCEBEC) else Color.Transparent, RoundedCornerShape(8.dp))) {
                Icon(Icones.get(icone, if (oui) ROUGE else Color(0xFF444444)), libelleVolet(v), tint = Color.Unspecified)
            }
            Spacer(Modifier.height(4.dp))
        }
    }
}

@Composable
private fun Bouton(icone: String, aide: String, action: () -> Unit) {
    IconButton(onClick = action) { Icon(Icones.get(icone), aide) }
}

@Composable
private fun libelleVolet(v: Volet): String = stringResource(when (v) {
    Volet.VIGNETTES -> R.string.pages_volet
    Volet.SIGNETS -> R.string.signets
    Volet.COMMENTAIRES -> R.string.commentaires
    Volet.RECHERCHE -> R.string.rechercher
    Volet.ANNOTER -> R.string.annoter
    Volet.SIGNER -> R.string.signer
    Volet.PLUS -> R.string.plus_court
})

// ================================================================ telephone : barre du bas + tiroirs
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun DispositionTelephone(etat: EtatLecteur, tailles: List<Pair<Float, Float>>, fermer: () -> Unit) {
    var barres by remember { mutableStateOf(true) }
    var tiroir by remember { mutableStateOf<Volet?>(null) }
    // hauteur des barres du haut et du bas (mesurees : elles grandissent avec la police)
    val densite = LocalDensity.current
    var hHaut by remember { mutableStateOf(56.dp) }
    var hBas by remember { mutableStateOf(80.dp) }
    LaunchedEffect(etat.ouvrirSigner) { if (etat.ouvrirSigner) { tiroir = Volet.SIGNER; etat.ouvrirSigner = false } }
    LaunchedEffect(etat.ouvrirVolet) { etat.ouvrirVolet?.let { tiroir = it; etat.ouvrirVolet = null } }
    // un ecran ouvert depuis le menu Plus (filigrane, nettoyer, IA...) : le menu se ferme, rien ne reste par-dessus
    val ecranOuvert = etat.filigrane || etat.nettoyer != null || etat.traduire || etat.expliquer || etat.remplirIa ||
        etat.classer || etat.extraire || etat.editerSignets || etat.signalerIa || etat.redresser != null || etat.resumeIa || etat.lectureFluide || etat.organiser || etat.assistant
    LaunchedEffect(ecranOuvert) { if (ecranOuvert) tiroir = null }
    val portee = rememberCoroutineScope()
    // en faisant defiler vers le bas, les barres se cachent ; vers le haut, elles reviennent
    val defilement = remember {
        object : NestedScrollConnection {
            override fun onPreScroll(available: Offset, source: NestedScrollSource): Offset {
                if (available.y < -8) barres = false else if (available.y > 8) barres = true
                return Offset.Zero
            }
        }
    }
    Box(Modifier.fillMaxSize().background(Color(0xFFE6E6E6))) {
        Pages(etat, tailles, Modifier.fillMaxSize().nestedScroll(defilement), auToucher = { barres = !barres }, haut = hHaut, bas = hBas)
        AnimatedVisibility(barres, Modifier.align(Alignment.TopCenter)) {
            Row(Modifier.fillMaxWidth().background(Color.White)
                .onSizeChanged { if (it.height > 0) hHaut = with(densite) { it.height.toDp() } }
                .padding(horizontal = 4.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = fermer) { Icon(Icons.AutoMirrored.Filled.ArrowBack, stringResource(R.string.retour)) }
                Text(etat.doc.nom, Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.SemiBold)
                BoutonAssistant(etat)
                BoutonsEdition(etat)
            }
        }
        // outil en cours (dessin, surlignage...) : petite barre en haut, toujours visible, pour finir
        etat.lecture?.let { BarreLecture(etat, it, Modifier.align(Alignment.BottomCenter).padding(bottom = if (barres) hBas + 6.dp else 8.dp)) }
        if (etat.annot.outil == Outil.BIFFER) BarreBiffer(etat, Modifier.align(Alignment.TopCenter).padding(top = if (barres) hHaut + 4.dp else 8.dp))
        else if (etat.annot.outil != Outil.MAIN) {
            Row(Modifier.align(Alignment.TopCenter).padding(top = if (barres) 56.dp else 8.dp)
                .background(Color(0xEE2B2B2B), RoundedCornerShape(20.dp)).padding(horizontal = 10.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically) {
                Icon(Icones.get(etat.annot.outil.icone, Color.White), null, tint = Color.Unspecified)
                Spacer(Modifier.width(6.dp))
                Text(stringResource(etat.annot.outil.texte), color = Color.White, fontSize = 13.sp)
                TextButton(onClick = { tiroir = Volet.ANNOTER }) { Text(stringResource(R.string.reglages), color = Color(0xFF9CC3FF)) }
                TextButton(onClick = { etat.annot.outil = Outil.MAIN; etat.fantome = null; etat.aPoser = null }) { Text(stringResource(R.string.termine), color = Color.White) }
            }
        }
        IndicateurPage(etat, tailles.size, Modifier.align(Alignment.BottomEnd).padding(bottom = if (barres) hBas else 0.dp))
        AnimatedVisibility(barres, Modifier.align(Alignment.BottomCenter)) {
            NavigationBar(Modifier.onSizeChanged { if (it.height > 0) hBas = with(densite) { it.height.toDp() } },
                containerColor = Color.White, tonalElevation = 2.dp) {
                listOf(Volet.VIGNETTES to "organiser", Volet.RECHERCHE to "rechercher", Volet.ANNOTER to "surligner",
                    Volet.SIGNER to "signer", Volet.PLUS to "plus").forEach { (v, icone) ->
                    NavigationBarItem(selected = tiroir == v, onClick = { tiroir = v },
                        icon = { Icon(Icones.get(icone, if (tiroir == v) ROUGE else Color(0xFF444444)), null, tint = Color.Unspecified) },
                        label = { TexteAjuste(libelleVolet(v), 11.sp) })
                }
            }
        }
    }
    tiroir?.let { v ->
        ModalBottomSheet(onDismissRequest = { tiroir = null }, containerColor = Color(0xFFF7F7F7)) {
            Box(Modifier.fillMaxWidth().heightIn(min = 200.dp, max = 560.dp)) {
                if (v == Volet.ANNOTER) PanneauAnnoter(etat) { if (etat.annot.outil != Outil.MAIN) tiroir = null }
                else if (v == Volet.SIGNER) PanneauSigner(etat, tailles) { tiroir = null }
                else ContenuVolet(v, etat, tailles) { n ->
                    portee.launch { etat.liste.scrollToItem(n) }
                    if (v != Volet.RECHERCHE) tiroir = null
                }
            }
        }
    }
}

// ================================================================ contenu des volets / tiroirs
@Composable
private fun ContenuVolet(v: Volet, etat: EtatLecteur, tailles: List<Pair<Float, Float>>, aller: (Int) -> Unit) {
    val ctx = LocalContext.current
    val portee = rememberCoroutineScope()
    when (v) {
        Volet.VIGNETTES -> Vignettes(etat, tailles, aller)
        Volet.SIGNETS -> Signets(etat.doc, aller, if (etat.doc.modifiable) ({ etat.editerSignets = true }) else null)
        Volet.COMMENTAIRES -> Commentaires(etat.doc, aller)
        Volet.RECHERCHE -> Recherche(etat, aller)
        Volet.ANNOTER -> PanneauAnnoter(etat)
        Volet.SIGNER -> PanneauSigner(etat, tailles)
        Volet.PLUS -> {
            var allerA by remember { mutableStateOf(false) }
            var signets by remember { mutableStateOf(false) }
            var comms by remember { mutableStateOf(false) }
            var historique by remember { mutableStateOf(false) }
            when {
                signets -> Signets(etat.doc, aller, if (etat.doc.modifiable) ({ etat.editerSignets = true }) else null)
                comms -> Commentaires(etat.doc, aller)
                else -> Column(Modifier.padding(8.dp)) {
                    // menu Plus en rubriques : une ligne par rubrique, ses actions s'ouvrent dessous (moins touffu)
                    val m = etat.doc.modifiable
                    Rubrique("oeil", stringResource(R.string.grp_lire), etat, "lire") {
                        LigneAction("oeil", stringResource(R.string.lecture_fluide)) { etat.lectureFluide = true }
                        LigneAction("haut_parleur", stringResource(R.string.lv_menu)) { lireAVoixHaute(ctx, etat, portee) }
                        LigneAction("suivante", stringResource(R.string.aller_page)) { allerA = true }
                        LigneAction("liste_fichiers", stringResource(R.string.signets)) { signets = true }
                        LigneAction("commentaire", stringResource(R.string.commentaires)) { comms = true }
                        LigneAction("largeur", stringResource(R.string.ajuster)) { etat.echelle = 1f; etat.decalage = Offset.Zero }
                    }
                    Rubrique("ia", stringResource(R.string.grp_ia), etat, "ia") {
                        LigneAction("ia", stringResource(R.string.ia_resumer)) { etat.resumeIa = true }
                        LigneAction("aide", stringResource(R.string.expl_menu)) { etat.expliquer = true }
                        LigneAction("langue", stringResource(R.string.trad_menu)) { etat.traduire = true }
                        LigneAction("archiver", stringResource(R.string.cls_menu)) { etat.classer = true }
                        LigneAction("excel", stringResource(R.string.don_menu)) { etat.extraire = true }
                        if (m) LigneAction("formulaire", stringResource(R.string.rempl_menu)) { etat.remplirIa = true }
                        LigneAction("parametres", stringResource(R.string.ia_reglages)) { etat.reglagesIa = true }
                        LigneAction("attention", stringResource(R.string.sig_menu)) { etat.signalerIa = true }
                    }
                    if (m) Rubrique("organiser", stringResource(R.string.grp_gestion), etat, "gestion") {
                        LigneAction("organiser", stringResource(R.string.organiser_pages)) { etat.organiser = true }
                        LigneAction("liste_fichiers", stringResource(R.string.sgn_menu)) { etat.editerSignets = true }
                        LigneAction("pivoter", stringResource(R.string.redresser_menu)) { etat.redresser = etat.page }
                        LigneAction("filigrane", stringResource(R.string.fil_menu)) { etat.filigrane = true }
                        LigneAction("nettoyer", stringResource(R.string.net_menu)) { etat.nettoyer = etat.page }
                        LigneAction("biffer", stringResource(R.string.rb_menu)) { etat.rechercheBiffage = true }
                        LigneAction("ocr", stringResource(R.string.ocr_titre_menu)) { etat.ocr = etat.page }
                        Box { LigneAction("annuler", stringResource(R.string.historique_menu)) { historique = true }
                            if (historique) MenuHistorique(etat) { historique = false } }
                    }
                    Rubrique("enregistrer", stringResource(R.string.grp_fichier), etat, "fichier") {
                        LigneAction("enregistrer", stringResource(R.string.enregistrer)) { etat.demandeEnregistrer = true }
                        LigneAction("courriel", stringResource(R.string.partager)) { etat.choixPartage = true }
                        LigneAction("imprimer", stringResource(R.string.imprimer)) { portee.launch { imprimer(ctx, etat.doc) } }
                        if (m) LigneAction("nettoyer", stringResource(R.string.as_menu)) { etat.assainir = true }
                        LigneAction("certificat", stringResource(R.string.sig_verifier)) { etat.verifierSignatures = true }
                    }
                    Spacer(Modifier.height(8.dp))
                    Text(stringResource(R.string.infos_doc, etat.doc.nom, tailles.size), Modifier.padding(8.dp),
                        fontSize = 12.sp, color = Color.Gray)
                }
            }
            if (allerA) AllerALaPage(tailles.size, { allerA = false }, aller)
        }
    }
}

/** Rubrique du menu Plus : une ligne (icone, titre, fleche) ; ses actions s'ouvrent dessous. Une seule ouverte a la
 *  fois ; la derniere ouverte le reste tant que le document est ouvert. */
@Composable
private fun Rubrique(icone: String, titre: String, etat: EtatLecteur, cle: String, contenu: @Composable () -> Unit) {
    val ouverte = etat.rubrique == cle
    Row(Modifier.fillMaxWidth().clickable { etat.rubrique = if (ouverte) null else cle }
        .background(if (ouverte) Color(0xFFF4F4F4) else Color.Transparent).padding(horizontal = 12.dp, vertical = 14.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Icon(Icones.get(icone, ROUGE), null, tint = Color.Unspecified)
        Spacer(Modifier.width(14.dp))
        Text(titre, Modifier.weight(1f), fontWeight = FontWeight.SemiBold)
        Icon(Icones.get(if (ouverte) "precedente" else "suivante", Color(0xFF777777)), null,
            Modifier.graphicsLayer(rotationZ = 90f), tint = Color.Unspecified)
    }
    if (ouverte) Column(Modifier.padding(start = 18.dp)) { contenu() }
    HorizontalDivider(color = Color(0xFFEDEDED))
}

@Composable
private fun LigneAction(icone: String, texte: String, action: () -> Unit) {
    // « Montre-moi » de l'assistant : la ligne voulue clignote quelques secondes
    val montree = Guide.ligne == texte
    var allume by remember { mutableStateOf(false) }
    LaunchedEffect(montree) {
        if (montree) { repeat(6) { allume = !allume; kotlinx.coroutines.delay(450) }; allume = false; Guide.ligne = null }
    }
    Row(Modifier.fillMaxWidth().background(if (montree && allume) Color(0xFFFFE082) else if (montree) Color(0xFFFFF4CC) else Color.Transparent)
        .clickable(onClick = action).padding(horizontal = 12.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Icon(Icones.get(icone), null)
        Spacer(Modifier.width(14.dp))
        Text(texte)
    }
}

@Composable
private fun Bientot(titre: String, texte: String, icones: List<String>) {
    Column(Modifier.padding(16.dp)) {
        Text(titre, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(10.dp))
        Row { icones.forEach { Icon(Icones.get(it, Color(0xFFAAAAAA)), null, Modifier.padding(end = 12.dp), tint = Color.Unspecified) } }
        Spacer(Modifier.height(10.dp))
        Text(texte, fontSize = 13.sp, color = Color.Gray)
    }
}

@Composable
private fun Vignettes(etat: EtatLecteur, tailles: List<Pair<Float, Float>>, aller: (Int) -> Unit) {
    val largeurPx = with(LocalDensity.current) { 110.dp.toPx().toInt() }
    val courante = etat.page
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp),
        horizontalAlignment = Alignment.CenterHorizontally) {
        if (etat.doc.modifiable) item {
            OutlinedButton(onClick = { etat.organiser = true }, Modifier.fillMaxWidth()) {
                Icon(Icones.get("organiser", ROUGE), null, tint = Color.Unspecified)
                Spacer(Modifier.width(8.dp))
                TexteAjuste(stringResource(R.string.organiser_pages), 14.sp)
            }
        }
        itemsIndexed(tailles) { n, (w, h) ->
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                ImagePage(etat, n, largeurPx, w, h, Modifier.width(110.dp)
                    .border(if (n == courante) 2.dp else 1.dp, if (n == courante) ROUGE else Color(0xFFCFCFCF))
                    .clickable { aller(n) }, marques = false)
                Text("${n + 1}", fontSize = 12.sp, color = Color.Gray)
            }
        }
    }
}

@Composable
private fun Signets(doc: DocumentPdf, aller: (Int) -> Unit, modifier: (() -> Unit)? = null) {
    val liste by produceState<List<Signet>?>(null, doc, doc.version) { value = doc.signets() }
    val l = liste
    Column(Modifier.fillMaxSize()) {
    if (modifier != null) OutlinedButton(onClick = modifier, Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp)) {
        Icon(Icones.get("modifier", ROUGE), null, tint = Color.Unspecified)
        Spacer(Modifier.width(8.dp))
        TexteAjuste(stringResource(R.string.sgn_menu), 14.sp)
    }
    when {
        l == null -> Text(stringResource(R.string.ouverture), Modifier.padding(16.dp))
        l.isEmpty() -> Text(stringResource(R.string.aucun_signet), Modifier.padding(16.dp), color = Color.Gray)
        else -> LazyColumn(Modifier.fillMaxSize()) {
            items(l) { s ->
                Row(Modifier.fillMaxWidth().clickable(enabled = s.page >= 0) { aller(s.page) }
                    .padding(start = (12 + 14 * s.profondeur).dp, end = 12.dp, top = 10.dp, bottom = 10.dp)) {
                    Text(s.titre, Modifier.weight(1f), fontSize = 14.sp)
                    if (s.page >= 0) Text("${s.page + 1}", fontSize = 12.sp, color = Color.Gray)
                }
            }
        }
    }
}
}

@Composable
private fun Commentaires(doc: DocumentPdf, aller: (Int) -> Unit) {
    val liste by produceState<List<Commentaire>?>(null, doc) { value = doc.commentaires() }
    val l = liste
    when {
        l == null -> Text(stringResource(R.string.ouverture), Modifier.padding(16.dp))
        l.isEmpty() -> Text(stringResource(R.string.aucun_commentaire), Modifier.padding(16.dp), color = Color.Gray)
        else -> LazyColumn(Modifier.fillMaxSize()) {
            items(l) { c ->
                Column(Modifier.fillMaxWidth().clickable { aller(c.page) }.padding(horizontal = 12.dp, vertical = 8.dp)) {
                    Text(stringResource(R.string.page_n, c.page + 1) + if (c.auteur.isNotBlank()) " · " + c.auteur else "",
                        fontSize = 12.sp, color = Color.Gray)
                    Text(c.texte.ifBlank { "—" }, fontSize = 14.sp, maxLines = 3, overflow = TextOverflow.Ellipsis)
                }
                HorizontalDivider(color = Color(0xFFE6E6E6))
            }
        }
    }
}

@Composable
private fun Recherche(etat: EtatLecteur, aller: (Int) -> Unit) {
    val portee = rememberCoroutineScope()
    var texte by remember { mutableStateOf(etat.recherche) }
    var sansTexte by remember { mutableStateOf<List<Int>>(emptyList()) }   // scans : pages ou la recherche ne voit rien
    var demanderOcr by remember { mutableStateOf(false) }
    var relancer by remember { mutableStateOf(false) }                       // recherche relancee apres la reconnaissance
    fun lancer(apresOcr: Boolean = false) {
        etat.recherche = texte
        etat.cherche = true
        portee.launch {
            val (sans, nb) = etat.doc.pagesSansTexte()
            sansTexte = sans
            if (nb > 0 && sans.size == nb && !apresOcr) {          // document entierement en image : la question d'abord
                etat.trouves = emptyList(); etat.cherche = false; demanderOcr = true
                return@launch
            }
            etat.trouves = etat.doc.rechercher(texte)
            etat.cherche = false
            etat.trouves.firstOrNull()?.let { aller(it.page) }
        }
    }
    fun reconnaitre(pages: List<Int>?) {
        relancer = true
        if (pages == null) { etat.ocrAuto = true; etat.ocr = 0 } else { etat.ocrPages = pages; etat.ocr = pages.first() }
    }
    // reconnaissance terminee (fenetre fermee) : la recherche repart d'elle-meme
    LaunchedEffect(etat.ocr) { if (etat.ocr == null && relancer) { relancer = false; lancer(apresOcr = true) } }
    if (demanderOcr) AlertDialog(onDismissRequest = { demanderOcr = false },
        title = { Text(stringResource(R.string.recherche_scan_titre)) },
        text = { Text(stringResource(R.string.recherche_scan_texte)) },
        confirmButton = { TextButton(onClick = { demanderOcr = false; reconnaitre(null) }) { Text(stringResource(R.string.recherche_scan_ocr)) } },
        dismissButton = { TextButton(onClick = { demanderOcr = false }) { Text(stringResource(R.string.annuler)) } })
    Column(Modifier.fillMaxSize().padding(12.dp)) {
        OutlinedTextField(texte, { texte = it }, Modifier.fillMaxWidth(), singleLine = true,
            placeholder = { TexteAjuste(stringResource(R.string.rechercher_texte), 15.sp) },   // tient aussi en allemand
            trailingIcon = { IconButton(onClick = { lancer() }) { Icon(Icones.get("rechercher"), stringResource(R.string.rechercher)) } },
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { lancer() }))
        Spacer(Modifier.height(8.dp))
        when {
            etat.cherche -> Text(stringResource(R.string.recherche_en_cours), color = Color.Gray)
            etat.recherche.isNotBlank() && etat.trouves.isEmpty() -> Column {
                Text(stringResource(R.string.rien_trouve), color = Color.Gray)
                if (sansTexte.isNotEmpty()) {
                    Text(stringResource(R.string.recherche_pages_scan, sansTexte.size), color = Color.Gray, fontSize = 13.sp)
                    TextButton(onClick = { reconnaitre(sansTexte) }) { Text(stringResource(R.string.recherche_scan_ocr)) }
                }
            }
            etat.trouves.isNotEmpty() -> {
                Text(stringResource(R.string.trouve_n, etat.trouves.sumOf { it.zones.size }, etat.trouves.size), fontSize = 13.sp)
                if (sansTexte.isNotEmpty()) Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(stringResource(R.string.recherche_pages_scan, sansTexte.size), color = Color.Gray, fontSize = 12.sp,
                        modifier = Modifier.weight(1f))
                    TextButton(onClick = { reconnaitre(sansTexte) }) { Text(stringResource(R.string.recherche_scan_ocr)) }
                }
                LazyColumn(Modifier.fillMaxSize()) {
                    items(etat.trouves) { t ->
                        Text(stringResource(R.string.page_n, t.page + 1) + " · " + t.zones.size,
                            Modifier.fillMaxWidth().clickable { aller(t.page) }.padding(vertical = 10.dp))
                    }
                }
            }
        }
    }
}

// ================================================================ pages
@Composable
private fun Pages(etat: EtatLecteur, tailles: List<Pair<Float, Float>>, modifier: Modifier, auToucher: (() -> Unit)? = null,
                  haut: androidx.compose.ui.unit.Dp = 0.dp, bas: androidx.compose.ui.unit.Dp = 0.dp) {
    val lire = etat.annot.outil == Outil.MAIN && etat.deplacement == null && etat.champDepl == null
    val portee = rememberCoroutineScope()
    val hs = rememberScrollState()
    // zoom : les pages sont vraiment mises en page plus larges (nettes, pas une image agrandie) ; un doigt fait
    // defiler dans les deux sens, deux doigts zooment autour du point pince. Le pincement est lu AVANT la liste
    // (passe Initial) : il marche des le premier geste, meme quand la liste aurait commence a defiler.
    BoxWithConstraints(modifier
        .pointerInput(lire) {
            if (!lire) return@pointerInput
            awaitEachGesture {
                awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
                while (true) {
                    val ev = awaitPointerEvent(PointerEventPass.Initial)
                    if (ev.changes.none { it.pressed }) break
                    if (ev.changes.count { it.pressed } < 2) continue
                    val zoom = ev.calculateZoom()
                    val c = ev.calculateCentroid(useCurrent = true)
                    if (zoom != 1f && c.isSpecified) {
                        val avant = etat.echelle
                        val apres = (avant * zoom).coerceIn(1f, 5f)
                        if (apres != avant) {
                            val f = apres / avant
                            etat.echelle = apres
                            val x = (hs.value + c.x) * f - c.x
                            val dy = (etat.liste.firstVisibleItemScrollOffset + c.y) * (f - 1f)
                            portee.launch {
                                androidx.compose.runtime.withFrameNanos { }          // apres la nouvelle mise en page
                                hs.scrollTo(x.toInt().coerceIn(0, hs.maxValue))
                                etat.liste.scrollBy(dy)
                            }
                        }
                    }
                    ev.changes.forEach { it.consume() }
                }
            }
        }) {
        val dens = LocalDensity.current
        val largeurVue = maxWidth
        val largeur = largeurVue * etat.echelle
        // rendu : a la largeur affichee, plafonne (une page a 5x ferait une image enorme) ; au-dela, agrandie
        val largeurPx = with(dens) { minOf((largeur - 16.dp).toPx(), (largeurVue - 16.dp).toPx() * 2.5f).toInt() }
        Box(Modifier.fillMaxSize().horizontalScroll(hs, enabled = lire && etat.echelle > 1.01f)) {
            LazyColumn(state = etat.liste, userScrollEnabled = lire, modifier = Modifier.width(largeur).fillMaxHeight(),
                // haut, bas : place des barres posees par-dessus (telephone) : le debut de la premiere page et la fin de
                // la derniere ne passent jamais dessous
                contentPadding = PaddingValues(start = 8.dp, end = 8.dp, top = 8.dp + haut, bottom = 8.dp + bas),
                verticalArrangement = Arrangement.spacedBy(8.dp)) {
                itemsIndexed(tailles) { n, (w, h) ->
                    ImagePage(etat, n, largeurPx, w, h, Modifier.fillMaxWidth(), auToucher = auToucher)
                }
            }
        }
        // retour a la largeur de l'ecran : plus de decalage de cote
        LaunchedEffect(etat.echelle <= 1.01f) { if (etat.echelle <= 1.01f) hs.scrollTo(0) }
    }
}

@Composable
private fun ImagePage(etat: EtatLecteur, n: Int, largeurPx: Int, w: Float, h: Float, modifier: Modifier, marques: Boolean = true,
                      auToucher: (() -> Unit)? = null) {
    val d = etat.doc
    val portee = rememberCoroutineScope()
    val ctx = LocalContext.current
    val image by produceState<Bitmap?>(null, d, n, largeurPx, d.version) {
        value = try { d.rendre(n, largeurPx) } catch (_: Exception) { value }
    }
    // trace en cours (doigt pose) : points en pixels de la page affichee
    var trace by remember { mutableStateOf<List<Offset>>(emptyList()) }
    val r = etat.annot
    Box(modifier.aspectRatio((w / h).coerceIn(0.1f, 10f)).background(Color.White)
        .then(if (!marques) Modifier else Modifier.pointerInput(r.outil, n, etat.deplacement, etat.champDepl, r.pipette) {
            val k = { o: Offset -> com.artifex.mupdf.fitz.Point(o.x * w / size.width, o.y * w / size.width) }
            val cd = etat.champDepl
            if (cd != null) {
                // champ de formulaire : le doigt le fait glisser ; pris par le coin bas droit, il change de taille
                if (cd.page == n) awaitEachGesture {
                    val bas = awaitFirstDown()
                    val pas = w / size.width
                    val p0 = k(bas.position)
                    val r0 = etat.cadreChamp
                    val poignee = 30.dp.toPx() * pas
                    val coin = r0.size == 4 && kotlin.math.abs(p0.x - r0[2]) < poignee && kotlin.math.abs(p0.y - r0[3]) < poignee
                    var dernier = bas.position
                    while (true) {
                        val ev = awaitPointerEvent()
                        val c = ev.changes.firstOrNull() ?: break
                        if (!c.pressed) break
                        val dx = (c.position.x - dernier.x) * pas
                        val dy = (c.position.y - dernier.y) * pas
                        dernier = c.position
                        val f = etat.cadreChamp
                        if (f.size == 4) etat.cadreChamp = if (coin)
                            floatArrayOf(f[0], f[1], maxOf(f[0] + 8f, f[2] + dx), maxOf(f[1] + 8f, f[3] + dy))
                        else floatArrayOf(f[0] + dx, f[1] + dy, f[2] + dx, f[3] + dy)
                        c.consume()
                    }
                }
                return@pointerInput
            }
            val dep = etat.deplacement
            if (dep != null) {
                // deplacer une signature ou un tampon deja pose : il suit le doigt, puis « Ici »
                if (dep.page == n) awaitEachGesture {
                    val bas = awaitFirstDown()
                    var dernier = bas.position
                    while (true) {
                        val ev = awaitPointerEvent()
                        val c = ev.changes.firstOrNull() ?: break
                        if (!c.pressed) break
                        val d0 = c.position - dernier
                        dernier = c.position
                        etat.decalageDepl += Offset(d0.x * w / size.width, d0.y * w / size.width)
                        c.consume()
                    }
                }
                return@pointerInput
            }
            // Effacer une zone, pipette : toucher la page prend sa couleur pour remplir les zones effacees
            if (r.outil == Outil.EFFACER_ZONE && r.pipette) {
                detectTapGestures(onTap = { o ->
                    portee.launch {
                        d.couleurA(n, k(o))?.let { r.couleurRemplissage = it; r.remplissage = "couleur"; r.garderEffacer(ctx) }
                        r.pipette = false
                        etat.message = ctx.getString(R.string.effacer_pipette_prise)
                    }
                })
                return@pointerInput
            }
            when (r.outil) {
                Outil.MAIN -> detectTapGestures(
                    onTap = { o ->
                        // champ de formulaire touche : on le remplit ; sinon, toucher normal (barres)
                        portee.launch {
                            val c = d.champA(n, k(o))
                            when {
                                // signature, paraphe ou tampon touche : on le deplace tout de suite (cadre bleu, « Ici »)
                                c == null -> {
                                    val an = d.annotationA(n, k(o))
                                    if (an != null && an.objet && d.modifiable) { etat.decalageDepl = Offset.Zero; etat.deplacement = an }
                                    else auToucher?.invoke()
                                }
                                c.lectureSeule -> auToucher?.invoke()
                                // bouton d'action : ce qu'il fait aussi dans Acrobat
                                c.genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_BUTTON -> {
                                    val a = try { org.json.JSONObject(c.regles).optJSONObject("action") } catch (_: Exception) { null }
                                    when (a?.optString("genre")) {
                                        "page" -> etat.liste.scrollToItem((a.optInt("page", 1) - 1).coerceAtLeast(0))
                                        "imprimer" -> imprimer(ctx, etat.doc)
                                        "email" -> etat.choixPartage = true
                                        "reinitialiser" -> etat.reinitialiser = true
                                        else -> auToucher?.invoke()
                                    }
                                }
                                c.genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_CHECKBOX ||
                                    c.genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_RADIOBUTTON -> d.remplir(c, null)
                                // champ vide qui se remplit seul (date ou heure du moment) : rempli d'un toucher
                                c.genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_TEXT && c.valeur.isEmpty() &&
                                    (try { org.json.JSONObject(c.regles).optString("auto") } catch (_: Exception) { "" }).let { it.isNotEmpty() && it != "null" } ->
                                    d.valeurAuto(c)
                                c.genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_TEXT || c.options.isNotEmpty() -> etat.champ = c
                                // champ de signature : vide -> signer avec un certificat ; signe -> verifier
                                c.genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_SIGNATURE -> {
                                    val signe = d.zonesChamps(n).any { z -> z.second == c.genre && z.third &&
                                        k(o).let { p -> p.x in z.first[0]..z.first[2] && p.y in z.first[1]..z.first[3] } }
                                    if (signe) etat.verifierSignatures = true
                                    else {
                                        val ids = Identites.liste(ctx)
                                        if (ids.isEmpty()) etat.message = ctx.getString(R.string.sig_aucune)
                                        else {
                                            if (etat.signerAvec == null) etat.signerAvec = ids.first()
                                            etat.champSignature = c.nom
                                            etat.cadreSignature = n to com.artifex.mupdf.fitz.Rect()
                                        }
                                    }
                                }
                                else -> auToucher?.invoke()
                            }
                        }
                    },
                    onDoubleTap = { etat.echelle = if (etat.echelle > 1.01f) 1f else 2f; if (etat.echelle == 1f) etat.decalage = Offset.Zero },
                    onLongPress = { o -> portee.launch {
                        // un champ de formulaire : le renommer ou le supprimer ; sinon l'annotation touchee
                        val c = d.champA(n, k(o))
                        if (c != null) etat.champOptions = c else etat.selection = d.annotationA(n, k(o))
                    } })
                Outil.NOTE -> detectTapGestures(onTap = { o -> etat.noteA = n to k(o) })
                Outil.TEXTE -> detectTapGestures(onTap = { o ->
                    portee.launch {
                        val p = d.paragrapheA(n, k(o))
                        if (p != null) { etat.paragraphe = p; return@launch }
                        // pas de texte ici : on propose d'en ajouter (texte simple, comme sous Windows), et selon
                        // l'endroit de travailler l'image touchee (photo, scan) ou de reconnaitre le texte de la page
                        if (!etat.doc.modifiable) { etat.message = "aucun_texte"; return@launch }
                        val pt = k(o)
                        // texte dessine (lettres en contours) : on explique, et on propose de le rendre modifiable
                        if (d.texteDessineA(n, pt)) { etat.dessine = n to pt; return@launch }
                        val im = d.imageA(n, pt)
                        val repere = if (im != null) d.images(n).second else null
                        etat.ajoutTexte = ChoixVide(n, pt,
                            image = im?.let { i -> { etat.repereImage = repere!!; etat.image = i; r.outil = Outil.IMAGE } },
                            ocr = d.ocrPossible(n, pt))
                    }
                })
                Outil.IMAGE -> with(GestesImage) {
                    gerer(etat, n, w) { pt ->
                        portee.launch {
                            val (l, t) = d.images(n)
                            etat.repereImage = t
                            etat.image = l.filter { it.contient(t, pt.x, pt.y) }
                                .minByOrNull { x -> x.cadre(t).let { (it[2] - it[0]) * (it[3] - it[1]) } }
                            if (etat.image == null) etat.message = ctx.getString(R.string.image_aucune)
                        }
                    }
                }
                // l'apercu suit le doigt (toucher ou glisser) ; rien n'est pose avant « Poser ici »
                Outil.POSER -> awaitEachGesture {
                    val bas = awaitFirstDown()
                    val p = { o: Offset -> Offset(o.x * w / size.width, o.y * w / size.width) }
                    etat.fantome = n to p(bas.position)
                    while (true) {
                        val ev = awaitPointerEvent()
                        val c = ev.changes.firstOrNull() ?: break
                        if (!c.pressed) break
                        etat.fantome = n to p(c.position)
                        c.consume()
                    }
                }
                // gomme : toucher une annotation, ou frotter dessus, l'efface (le contenu de la page : « Effacer une zone »)
                Outil.GOMME -> awaitEachGesture {
                    val bas = awaitFirstDown()
                    val pts = arrayListOf(k(bas.position))
                    trace = listOf(bas.position)
                    while (true) {
                        val ev = awaitPointerEvent()
                        val c = ev.changes.firstOrNull() ?: break
                        if (!c.pressed) break
                        pts += k(c.position); trace = trace + c.position
                        c.consume()
                    }
                    trace = emptyList()
                    portee.launch {
                        try { if (d.supprimerAnnotationsSur(n, pts) == 0) etat.message = ctx.getString(R.string.gomme_rien) }
                        catch (e: Exception) { Journal.ecrire("gomme", e.toString()) }
                    }
                }
                else -> detectDragGestures(
                    onDragStart = { o -> trace = listOf(o) },
                    onDrag = { ch, _ -> trace = trace + ch.position },
                    onDragCancel = { trace = emptyList() },
                    onDragEnd = {
                        val pts = trace.map(k)
                        trace = emptyList()
                        val c = r.couleur().versPdf()
                        val op = r.opacite()
                        portee.launch {
                            when (r.outil) {
                                Outil.SURLIGNER -> d.annoterTexte(n, com.artifex.mupdf.fitz.PDFAnnotation.TYPE_HIGHLIGHT, pts.first(), pts.last(), c, op)
                                Outil.SOULIGNER -> d.annoterTexte(n, com.artifex.mupdf.fitz.PDFAnnotation.TYPE_UNDERLINE, pts.first(), pts.last(), c, op)
                                Outil.BARRER -> d.annoterTexte(n, com.artifex.mupdf.fitz.PDFAnnotation.TYPE_STRIKE_OUT, pts.first(), pts.last(), c, op)
                                Outil.DESSIN -> d.dessiner(n, pts, c, r.epaisseur, 1f)
                                Outil.RECTANGLE -> d.forme(n, com.artifex.mupdf.fitz.PDFAnnotation.TYPE_SQUARE, pts.first(), pts.last(), c, r.epaisseur, 1f)
                                Outil.ELLIPSE -> d.forme(n, com.artifex.mupdf.fitz.PDFAnnotation.TYPE_CIRCLE, pts.first(), pts.last(), c, r.epaisseur, 1f)
                                Outil.FLECHE -> d.forme(n, com.artifex.mupdf.fitz.PDFAnnotation.TYPE_LINE, pts.first(), pts.last(), c, r.epaisseur, 1f)
                                Outil.BIFFER -> {
                                    val a = pts.first(); val b = pts.last()
                                    if (kotlin.math.abs(b.x - a.x) > 2f && kotlin.math.abs(b.y - a.y) > 2f)
                                        etat.biffage += n to com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y), maxOf(a.x, b.x), maxOf(a.y, b.y))
                                    true
                                }
                                Outil.EFFACER_ZONE -> d.effacerZone(n, com.artifex.mupdf.fitz.Rect(minOf(pts.first().x, pts.last().x),
                                    minOf(pts.first().y, pts.last().y), maxOf(pts.first().x, pts.last().x), maxOf(pts.first().y, pts.last().y)),
                                    r.remplissage, r.couleurRemplissage)
                                Outil.CHAMP_LISTE -> {
                                    val a = pts.first(); val b = pts.last()
                                    etat.nouvelleListe = n to com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y),
                                        maxOf(a.x, b.x).coerceAtLeast(minOf(a.x, b.x) + 60f), maxOf(a.y, b.y).coerceAtLeast(minOf(a.y, b.y) + 14f))
                                    true
                                }
                                Outil.CHAMP_BOUTON -> {
                                    val a = pts.first(); val b = pts.last()
                                    etat.nouveauBouton = n to com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y), maxOf(a.x, b.x), maxOf(a.y, b.y))
                                    true
                                }
                                Outil.CHAMP_SIGNATURE -> {
                                    val a = pts.first(); val b = pts.last()
                                    val petit = kotlin.math.abs(b.x - a.x) < 40 || kotlin.math.abs(b.y - a.y) < 15
                                    val rect = if (petit) com.artifex.mupdf.fitz.Rect(a.x, a.y, a.x + 180f, a.y + 55f)
                                        else com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y), maxOf(a.x, b.x), maxOf(a.y, b.y))
                                    d.creerChamps(listOf(ChampDetecte(n, "signature", rect, ctx.getString(R.string.champ_signature_nom))))
                                }
                                Outil.SIGNER_NUM -> {
                                    val a = pts.first(); val b = pts.last()
                                    val petit = kotlin.math.abs(b.x - a.x) < 40 || kotlin.math.abs(b.y - a.y) < 15
                                    etat.cadreSignature = n to (if (petit) com.artifex.mupdf.fitz.Rect(a.x, a.y, a.x + 180f, a.y + 55f)
                                        else com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y), maxOf(a.x, b.x), maxOf(a.y, b.y)))
                                    true
                                }
                                Outil.CHAMP_TEXTE, Outil.CHAMP_CASE -> {
                                    val a = pts.first(); val b = pts.last()
                                    val case = r.outil == Outil.CHAMP_CASE
                                    val rect = if (case) {             // case : carre de 12 pt (ou la taille dessinee)
                                        val cote = maxOf(10f, minOf(kotlin.math.abs(b.x - a.x), kotlin.math.abs(b.y - a.y)).coerceAtMost(24f))
                                        com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y), minOf(a.x, b.x) + cote, minOf(a.y, b.y) + cote)
                                    } else com.artifex.mupdf.fitz.Rect(minOf(a.x, b.x), minOf(a.y, b.y),
                                        maxOf(a.x, b.x).coerceAtLeast(minOf(a.x, b.x) + 30f), maxOf(a.y, b.y).coerceAtLeast(minOf(a.y, b.y) + 14f))
                                    d.creerChamps(listOf(ChampDetecte(n, if (case) "case" else "texte", rect, "",
                                        lignes = !case && rect.y1 - rect.y0 > 30)))
                                }
                                else -> false
                            }
                        }
                    })
            }
        })
        // outils « Creer un formulaire » : toucher un champ deja pose le reprend (deplacer, taille) ; glisser en
        // cree un nouveau, comme avant
        .then(if (!marques || etat.champDepl != null || r.outil !in OUTILS_CHAMP) Modifier else Modifier.pointerInput(r.outil, n) {
            detectTapGestures(onTap = { o ->
                val pt = com.artifex.mupdf.fitz.Point(o.x * w / size.width, o.y * w / size.width)
                portee.launch { etat.doc.champA(n, pt)?.let { c -> etat.reprendreChamp(c) } }
            })
        })) {
        image?.let { Image(it.asImageBitmap(), null, Modifier.fillMaxSize()) }
        if (marques) {
            val champs by produceState(emptyList<Triple<FloatArray, Int, Boolean>>(), d, n, d.version) { value = try { d.zonesChamps(n) } catch (_: Exception) { value } }
            if (champs.isNotEmpty()) Canvas(Modifier.fillMaxSize()) {   // champs en bleu clair (a l'ecran seulement)
                val kk = size.width / w
                champs.forEach { (r, genre, signe) ->
                    val o = Offset(r[0] * kk, r[1] * kk); val t = Size((r[2] - r[0]) * kk, (r[3] - r[1]) * kk)
                    if (genre == com.artifex.mupdf.fitz.PDFWidget.TYPE_SIGNATURE && !signe) {
                        drawRect(Color(0x22F5A623), o, t)
                        drawRect(Color(0xFFF5A623), o, t, style = androidx.compose.ui.graphics.drawscope.Stroke(2f,
                            pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(10f, 6f))))
                    } else if (genre != com.artifex.mupdf.fitz.PDFWidget.TYPE_SIGNATURE) {
                        drawRect(Color(0x260F6CBD), o, t)
                        drawRect(Color(0x660F6CBD), o, t, style = androidx.compose.ui.graphics.drawscope.Stroke(1.5f))
                    }
                }
            }
        }
        val aBiffer = if (marques && r.outil == Outil.BIFFER) etat.biffage.filter { it.first == n } else emptyList()
        if (aBiffer.isNotEmpty()) Canvas(Modifier.fillMaxSize()) {   // zones a biffer : noir transparent, bord rouge
            val k = size.width / w
            aBiffer.forEach { (_, z) ->
                val o = Offset(z.x0 * k, z.y0 * k); val t = Size((z.x1 - z.x0) * k, (z.y1 - z.y0) * k)
                drawRect(Color(0xAA000000), o, t)
                drawRect(Color(0xFFD32F2F), o, t, style = androidx.compose.ui.graphics.drawscope.Stroke(2f))
            }
        }
        val aMontrer = etat.assistantZones.filter { it.first == n }
        if (aMontrer.isNotEmpty()) Canvas(Modifier.fillMaxSize()) {   // apercu de l'assistant : ce qu'il va toucher
            val k = size.width / w
            aMontrer.forEach { (_, z) ->
                val o = Offset((z.x0 - 1.5f) * k, (z.y0 - 1.5f) * k); val t = Size((z.x1 - z.x0 + 3f) * k, (z.y1 - z.y0 + 3f) * k)
                drawRect(Color(0x1E7C3AED), o, t)
                drawRect(Color(0xFF7C3AED), o, t, style = androidx.compose.ui.graphics.drawscope.Stroke(2f,
                    pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(8f, 5f))))
            }
        }
        etat.lectureZone?.takeIf { it.first == n }?.let { (_, z) ->
            Canvas(Modifier.fillMaxSize()) {                // paragraphe lu a voix haute
                val k = size.width / w
                val o = Offset((z.x0 - 3) * k, (z.y0 - 2) * k); val t = Size((z.x1 - z.x0 + 6) * k, (z.y1 - z.y0 + 4) * k)
                drawRoundRect(Color(0x1C0B7A80), o, t, androidx.compose.ui.geometry.CornerRadius(6f, 6f))
                drawRoundRect(Color(0xFF0B7A80), o, t, androidx.compose.ui.geometry.CornerRadius(6f, 6f),
                    style = androidx.compose.ui.graphics.drawscope.Stroke(2.5f))
            }
        }
        val zones = if (marques) etat.trouves.firstOrNull { it.page == n }?.zones else null
        if (!zones.isNullOrEmpty()) {
            Canvas(Modifier.fillMaxSize()) {           // resultats de la recherche surlignes
                val k = size.width / w
                zones.forEach { z ->
                    drawRect(Color(0x66FFD200), Offset(z[0] * k, z[1] * k), Size((z[2] - z[0]) * k, (z[3] - z[1]) * k))
                }
            }
        }
        if (trace.size > 1) {
            Canvas(Modifier.fillMaxSize()) {           // apercu du trait pendant que le doigt bouge
                val c = r.couleur()
                val a = trace.first()
                val b = trace.last()
                val ep = (r.epaisseur * size.width / w).coerceAtLeast(2f)
                when (r.outil) {
                    Outil.DESSIN -> for (i in 1 until trace.size) drawLine(c, trace[i - 1], trace[i], ep)
                    Outil.RECTANGLE -> drawRect(c, Offset(minOf(a.x, b.x), minOf(a.y, b.y)), Size(kotlin.math.abs(b.x - a.x), kotlin.math.abs(b.y - a.y)),
                        style = androidx.compose.ui.graphics.drawscope.Stroke(ep))
                    Outil.ELLIPSE -> drawOval(c, Offset(minOf(a.x, b.x), minOf(a.y, b.y)), Size(kotlin.math.abs(b.x - a.x), kotlin.math.abs(b.y - a.y)),
                        style = androidx.compose.ui.graphics.drawscope.Stroke(ep))
                    Outil.FLECHE -> drawLine(c, a, b, ep)
                    Outil.BIFFER -> drawRect(Color(0xAA000000), Offset(minOf(a.x, b.x), minOf(a.y, b.y)),
                        Size(kotlin.math.abs(b.x - a.x), kotlin.math.abs(b.y - a.y)))
                    Outil.EFFACER_ZONE -> drawRect(Color(0x55D32F2F), Offset(minOf(a.x, b.x), minOf(a.y, b.y)),
                        Size(kotlin.math.abs(b.x - a.x), kotlin.math.abs(b.y - a.y)))
                    Outil.GOMME -> for (i in 1 until trace.size) drawLine(Color(0x88D32F2F), trace[i - 1], trace[i], 18f)
                    Outil.SIGNER_NUM, Outil.CHAMP_TEXTE, Outil.CHAMP_CASE, Outil.CHAMP_LISTE, Outil.CHAMP_SIGNATURE, Outil.CHAMP_BOUTON -> drawRect(Color(0xFF0F6CBD), Offset(minOf(a.x, b.x), minOf(a.y, b.y)),
                        Size(kotlin.math.abs(b.x - a.x), kotlin.math.abs(b.y - a.y)), style = androidx.compose.ui.graphics.drawscope.Stroke(3f))
                    else -> drawRect(c.copy(alpha = 0.35f), Offset(minOf(a.x, b.x), minOf(a.y, b.y)),   // zone de texte choisie
                        Size(kotlin.math.abs(b.x - a.x).coerceAtLeast(4f), kotlin.math.abs(b.y - a.y).coerceAtLeast(24f)))
                }
            }
        }
        val f = etat.fantome
        val a = etat.aPoser
        if (marques && r.outil == Outil.POSER && a != null && f != null && f.first == n) Apercu(etat, a, f.second, w)
        etat.deplacement?.takeIf { marques && it.page == n }?.let { Deplacement(etat, it, w) }
        etat.champDepl?.takeIf { marques && it.page == n }?.let { CadreChamp(etat, it, w) }
        if (marques && r.outil == Outil.IMAGE) CadreImage(etat, n, w)
    }
}

/** Apercu de la signature ou du tampon a poser, avec « Poser ici » / « Annuler » juste en dessous (ou au-dessus). */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Apercu(etat: EtatLecteur, a: APoser, centre: Offset, w: Float) {
    val ctx = LocalContext.current
    val portee = rememberCoroutineScope()
    val image = remember(a) { (a as? APoser.Image)?.let { android.graphics.BitmapFactory.decodeFile(it.png.absolutePath)?.asImageBitmap() } }
    val (lw, lh) = a.taillePt()
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val dens = LocalDensity.current
        val s = with(dens) { maxWidth.toPx() } / w
        val x0 = (centre.x - lw / 2) * s
        val y0 = (centre.y - lh / 2) * s
        Canvas(Modifier.fillMaxSize()) {
            val tl = Offset(x0, y0)
            val sz = Size(lw * s, lh * s)
            drawRect(Color(0x221A73E8), tl, sz)
            when (a) {
                is APoser.Traits -> a.t.traits.forEach { t ->
                    for (i in 1 until t.size) drawLine(ENCRE, Offset(x0 + t[i - 1].first * sz.width, y0 + t[i - 1].second * sz.height),
                        Offset(x0 + t[i].first * sz.width, y0 + t[i].second * sz.height), (2f * s).coerceAtLeast(2f),
                        androidx.compose.ui.graphics.StrokeCap.Round)
                }
                is APoser.Image -> image?.let {
                    drawImage(it, dstOffset = androidx.compose.ui.unit.IntOffset(x0.toInt(), y0.toInt()),
                        dstSize = androidx.compose.ui.unit.IntSize(sz.width.toInt().coerceAtLeast(1), sz.height.toInt().coerceAtLeast(1)))
                }
                is APoser.Tampon -> {
                    drawRect(a.couleur, tl, sz, style = androidx.compose.ui.graphics.drawscope.Stroke(2f * s))
                    val peint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
                        color = android.graphics.Color.argb(255, (a.couleur.red * 255).toInt(), (a.couleur.green * 255).toInt(), (a.couleur.blue * 255).toInt())
                        textSize = a.taille * s
                        isFakeBoldText = true
                        textAlign = android.graphics.Paint.Align.CENTER
                    }
                    val lignes = a.texte.split("\n")
                    val pas = a.taille * 1.25f * s
                    val haut = y0 + (sz.height - lignes.size * pas) / 2
                    lignes.forEachIndexed { i, l ->
                        drawContext.canvas.nativeCanvas.drawText(l, x0 + sz.width / 2, haut + (i + 0.8f) * pas, peint)
                    }
                }
            }
            // cadre pointille : c'est un apercu, pas encore pose
            drawRect(Color(0xFF1A73E8), tl, sz, style = androidx.compose.ui.graphics.drawscope.Stroke(3f,
                pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(14f, 10f))))
        }
        val hautBoutons = with(dens) { 48.dp.toPx() }
        val enDessous = y0 + lh * s + hautBoutons + 8 < with(dens) { maxHeight.toPx() }
        val yb = if (enDessous) y0 + lh * s + 8 else (y0 - hautBoutons - 8).coerceAtLeast(0f)
        FlowRow(Modifier.fillMaxWidth().offset { androidx.compose.ui.unit.IntOffset(0, yb.toInt()) },
            horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally)) {
            // taille : plus petit / plus grand, avant de poser
            FilledTonalButton(onClick = { etat.aPoser = a.agrandi(1f / 1.2f) }, contentPadding = PaddingValues(horizontal = 14.dp)) { Text("−", fontSize = 20.sp) }
            FilledTonalButton(onClick = { etat.aPoser = a.agrandi(1.2f) }, contentPadding = PaddingValues(horizontal = 14.dp)) { Text("+", fontSize = 20.sp) }
            Button(onClick = {
                val f = etat.fantome ?: return@Button
                etat.fantome = null
                etat.aPoser = null
                etat.annot.outil = Outil.MAIN
                val pt = com.artifex.mupdf.fitz.Point(f.second.x, f.second.y)
                val d = etat.doc
                val n = f.first
                // pas la portee de l'apercu : il quitte l'ecran tout de suite, ce qui annulerait la pose a mi-chemin
                // (la page ne se redessinait qu'a l'action suivante)
                (etat.portee ?: portee).launch {
                    when (a) {
                        is APoser.Traits -> d.poserTraits(n, pt, a.largeur, a.t.ratio, a.t.traits, ENCRE.versPdf(),
                            if (a.t.genre == "paraphe") 1.6f else 2f)
                        is APoser.Tampon -> d.tampon(n, pt, a.texte, a.couleur.versPdf(), a.taille)
                        is APoser.Image -> d.image(n, pt, a.largeur, a.ratio, a.png.readBytes())
                    }
                }
            }, colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) { Text(stringResource(R.string.poser_ici)) }
            OutlinedButton(onClick = { etat.fantome = null; etat.aPoser = null; etat.annot.outil = Outil.MAIN },
                colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White)) { Text(stringResource(R.string.annuler)) }
        }
    }
}

private val OUTILS_CHAMP = setOf(Outil.CHAMP_TEXTE, Outil.CHAMP_CASE, Outil.CHAMP_LISTE, Outil.CHAMP_SIGNATURE, Outil.CHAMP_BOUTON)

/** Champ de formulaire repris : cadre bleu a faire glisser, poignee de taille au coin bas droit, « Ici » et « Annuler ». */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun CadreChamp(etat: EtatLecteur, c: InfoChamp, w: Float) {
    val ctx = LocalContext.current
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val dens = LocalDensity.current
        val s = with(dens) { maxWidth.toPx() } / w
        val f = etat.cadreChamp.takeIf { it.size == 4 } ?: floatArrayOf(0f, 0f, 8f, 8f)
        val x0 = f[0] * s; val y0 = f[1] * s
        val lw = (f[2] - f[0]) * s; val lh = (f[3] - f[1]) * s
        val rayon = with(dens) { 9.dp.toPx() }
        Canvas(Modifier.fillMaxSize()) {
            drawRect(Color(0x331A73E8), Offset(x0, y0), Size(lw, lh))
            drawRect(Color(0xFF1A73E8), Offset(x0, y0), Size(lw, lh), style = androidx.compose.ui.graphics.drawscope.Stroke(3f,
                pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(14f, 10f))))
            drawCircle(Color.White, rayon + 3f, Offset(x0 + lw, y0 + lh))
            drawCircle(Color(0xFF1A73E8), rayon, Offset(x0 + lw, y0 + lh))
        }
        val hb = with(dens) { 48.dp.toPx() }
        val yb = if (y0 + lh + hb + 16 < with(dens) { maxHeight.toPx() }) y0 + lh + 16 else (y0 - hb - 8).coerceAtLeast(0f)
        FlowRow(Modifier.fillMaxWidth().offset { androidx.compose.ui.unit.IntOffset(0, yb.toInt()) },
            horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally)) {
            Button(onClick = {
                val cadre = etat.cadreChamp
                etat.champDepl = null
                etat.portee?.launch {
                    if (!etat.doc.placerChamp(c, cadre)) etat.message = ctx.getString(R.string.champ_deplacement_impossible)
                }
            }, colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) { Text(stringResource(R.string.ici)) }
            OutlinedButton(onClick = { etat.champDepl = null },
                colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White)) { Text(stringResource(R.string.annuler)) }
            // renommer, proprietes, supprimer : la fenetre du champ
            OutlinedButton(onClick = { etat.champDepl = null; etat.champOptions = c },
                colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White)) { Text("⋯", fontSize = 18.sp) }
        }
        Text(stringResource(R.string.aide_deplacer_champ), Modifier.align(Alignment.TopCenter).padding(8.dp)
            .background(Color(0xCC333333), RoundedCornerShape(12.dp)).padding(horizontal = 10.dp, vertical = 4.dp),
            color = Color.White, fontSize = 12.sp)
    }
}

/** Cadre de la signature ou du tampon que l'on deplace, avec « Ici » et « Annuler ». */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Deplacement(etat: EtatLecteur, info: InfoAnnot, w: Float) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val dens = LocalDensity.current
        val s = with(dens) { maxWidth.toPx() } / w
        val d = etat.decalageDepl
        val x0 = (info.rect[0] + d.x) * s
        val y0 = (info.rect[1] + d.y) * s
        val lw = (info.rect[2] - info.rect[0]) * s
        val lh = (info.rect[3] - info.rect[1]) * s
        Canvas(Modifier.fillMaxSize()) {
            drawRect(Color(0x331A73E8), Offset(x0, y0), Size(lw, lh))
            drawRect(Color(0xFF1A73E8), Offset(x0, y0), Size(lw, lh), style = androidx.compose.ui.graphics.drawscope.Stroke(3f,
                pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(14f, 10f))))
        }
        val hb = with(dens) { 48.dp.toPx() }
        val yb = if (y0 + lh + hb + 8 < with(dens) { maxHeight.toPx() }) y0 + lh + 8 else (y0 - hb - 8).coerceAtLeast(0f)
        FlowRow(Modifier.fillMaxWidth().offset { androidx.compose.ui.unit.IntOffset(0, yb.toInt()) },
            horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally)) {
            Button(onClick = {
                val dd = etat.decalageDepl
                etat.deplacement = null
                etat.decalageDepl = Offset.Zero
                etat.portee?.launch { etat.doc.transformer(info, dd.x, dd.y, 1f) }
            }, colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) { Text(stringResource(R.string.ici)) }
            OutlinedButton(onClick = { etat.deplacement = null; etat.decalageDepl = Offset.Zero },
                colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White)) { Text(stringResource(R.string.annuler)) }
            // taille, supprimer, en mettre une autre a la place : la feuille de l'appui long
            OutlinedButton(onClick = { etat.deplacement = null; etat.decalageDepl = Offset.Zero; etat.selection = info },
                colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White)) { Text("⋯", fontSize = 18.sp) }
        }
        Text(stringResource(R.string.aide_deplacer), Modifier.align(Alignment.TopCenter).padding(8.dp)
            .background(Color(0xCC333333), RoundedCornerShape(12.dp)).padding(horizontal = 10.dp, vertical = 4.dp),
            color = Color.White, fontSize = 12.sp)
    }
}

@Composable
private fun IndicateurPage(etat: EtatLecteur, total: Int, modifier: Modifier) {
    Text(stringResource(R.string.page_sur, etat.page + 1, total),
        modifier.padding(12.dp).background(Color(0xAA000000), RoundedCornerShape(12.dp)).padding(horizontal = 10.dp, vertical = 4.dp),
        color = Color.White, fontSize = 13.sp)
}

@Composable
private fun AllerALaPage(total: Int, fermer: () -> Unit, aller: (Int) -> Unit) {
    var t by remember { mutableStateOf("") }
    AlertDialog(onDismissRequest = fermer,
        title = { Text(stringResource(R.string.aller_page)) },
        text = {
            OutlinedTextField(t, { t = it.filter(Char::isDigit) }, singleLine = true,
                label = { Text("1 – $total") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
        },
        confirmButton = {
            TextButton(onClick = { t.toIntOrNull()?.let { aller((it - 1).coerceIn(0, total - 1)) }; fermer() }) {
                Text(stringResource(R.string.ok))
            }
        },
        dismissButton = { TextButton(onClick = fermer) { Text(stringResource(R.string.annuler)) } })
}

@Composable
private fun DemandeMotDePasse(doc: DocumentPdf, ok: () -> Unit, annuler: () -> Unit) {
    var mdp by remember { mutableStateOf("") }
    var faux by remember { mutableStateOf(false) }
    AlertDialog(onDismissRequest = annuler,
        title = { Text(stringResource(R.string.mot_de_passe)) },
        text = {
            Column {
                Text(stringResource(R.string.protege, doc.nom))
                Spacer(Modifier.height(8.dp))
                ChampSecret(mdp, { mdp = it; faux = false }, stringResource(R.string.mot_de_passe), erreur = faux,
                    aide = if (faux) { { Text(stringResource(R.string.mdp_faux)) } } else null)
            }
        },
        confirmButton = { TextButton(onClick = { if (doc.motDePasse(mdp)) ok() else faux = true }) { Text(stringResource(R.string.ok)) } },
        dismissButton = { TextButton(onClick = annuler) { Text(stringResource(R.string.annuler)) } })
}

/** Page ou l'on s'etait arrete, par document (reprise a la reouverture). */
object PagesLues {
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("pages_lues", Context.MODE_PRIVATE)
    fun lire(ctx: Context, uri: String): Int = prefs(ctx).getInt(empreinte(uri), 0)
    fun ecrire(ctx: Context, uri: String, page: Int) { prefs(ctx).edit().putInt(empreinte(uri), page).apply() }
}

/** Partager : l'application e-mail d'Android, un Drive, une messagerie... (choix d'Android). */
suspend fun partager(ctx: Context, doc: DocumentPdf) {
    val f = doc.copieAJour(ctx)                     // avec les annotations, meme pas encore enregistrees
    envoyerFichier(ctx, f, "application/pdf", doc.nom, ctx.getString(R.string.partager))
}

/** Envoie un fichier a l'appli choisie (Gmail, WhatsApp...). Le droit de lecture passe par le ClipData, sur
 *  l'intention ET sur le selecteur : sans lui, Gmail (surtout par ses raccourcis vers un contact) ouvre le message
 *  sans la piece jointe. Copie dans « ouverts/partage » avec le nom du document, que Gmail affiche. */
fun envoyerFichier(ctx: Context, f: java.io.File, mime: String, sujet: String, titre: String?) {
    val dossier = java.io.File(ctx.cacheDir, "ouverts/partage").apply { mkdirs() }
    val copie = if (f.parentFile?.canonicalPath == dossier.canonicalPath) f
        else java.io.File(dossier, f.name).also { f.copyTo(it, overwrite = true) }
    val u = FileProvider.getUriForFile(ctx, ctx.packageName + ".fichiers", copie)
    val clip = android.content.ClipData.newUri(ctx.contentResolver, copie.name, u)
    val i = Intent(Intent.ACTION_SEND).setType(mime).putExtra(Intent.EXTRA_STREAM, u)
        .putExtra(Intent.EXTRA_SUBJECT, sujet).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    i.clipData = clip
    val choix = Intent.createChooser(i, titre).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    choix.clipData = clip
    Journal.ecrire("partage", "envoi de ${copie.name} (${copie.length()} octets, $mime)")
    ctx.startActivity(choix)
}

/** Imprimer : service d'impression d'Android (imprimantes du reseau, « Enregistrer au format PDF »...). */
suspend fun imprimer(ctx: Context, doc: DocumentPdf) {
    val f = doc.copieAJour(ctx)
    val pm = ctx.getSystemService(Context.PRINT_SERVICE) as PrintManager
    pm.print(doc.nom, object : PrintDocumentAdapter() {
        override fun onLayout(ancien: PrintAttributes?, nouveau: PrintAttributes?, annul: CancellationSignal?,
                              rappel: LayoutResultCallback, extras: Bundle?) {
            if (annul?.isCanceled == true) { rappel.onLayoutCancelled(); return }
            rappel.onLayoutFinished(PrintDocumentInfo.Builder(doc.nom)
                .setContentType(PrintDocumentInfo.CONTENT_TYPE_DOCUMENT).setPageCount(doc.nbPages()).build(), true)
        }

        override fun onWrite(pages: Array<out PageRange>?, destination: ParcelFileDescriptor, annul: CancellationSignal?,
                             rappel: WriteResultCallback) {
            try {
                f.inputStream().use { e ->
                    ParcelFileDescriptor.AutoCloseOutputStream(destination).use { s -> e.copyTo(s) }
                }
                rappel.onWriteFinished(arrayOf(PageRange.ALL_PAGES))
            } catch (e: Exception) {
                rappel.onWriteFailed(e.message)
            }
        }
    }, null)
}


/** Libelle qui rapetisse au lieu d'etre coupe (« Commenter » et non « Comment »), meme quand le telephone est regle
 *  en grands caracteres. lignes : sur plusieurs lignes, coupees entre les mots seulement (libelles sous une icone). */
@Composable
fun TexteAjuste(texte: String, taille: androidx.compose.ui.unit.TextUnit, minimum: Float = 7f, lignes: Int = 1,
                centre: Boolean = false) {
    var t by remember(texte, taille) { mutableStateOf(taille) }
    var pret by remember(texte, taille) { mutableStateOf(false) }
    // lignes > 1 : le texte passe a la ligne entre les mots ; un mot coupe en deux compte comme « ne tient pas »
    fun motCoupe(r: androidx.compose.ui.text.TextLayoutResult): Boolean = (0 until r.lineCount - 1).any { i ->
        val e = r.getLineEnd(i); e in 1 until texte.length && texte[e - 1].isLetterOrDigit() && texte[e].isLetterOrDigit()
    }
    Text(texte, fontSize = t, maxLines = lignes, softWrap = lignes > 1,
        textAlign = if (centre) androidx.compose.ui.text.style.TextAlign.Center else null, lineHeight = t * 1.1f,
        modifier = Modifier.drawWithContent { if (pret) drawContent() },
        onTextLayout = { r ->
            if ((r.hasVisualOverflow || motCoupe(r)) && t.value > minimum) t = (t.value * 0.9f).sp else pret = true
        })
}

/** Reconnaissance du texte (OCR) d'une page scannee ou de tout le document : le texte est pose invisible sous l'image
 *  (recherche, copie, « Modifier le texte »). Tout se fait sur le telephone ; les langues autres que le francais sont
 *  telechargees une fois, a la demande (plusieurs langues possibles pour un document mixte). */
@OptIn(ExperimentalLayoutApi::class, ExperimentalMaterial3Api::class)
@Composable
private fun DialogueOcr(etat: EtatLecteur, page: Int, fermer: () -> Unit) {
    val ctx = LocalContext.current
    val portee = rememberCoroutineScope()
    var occupe by remember { mutableStateOf(false) }
    var fait by remember { mutableStateOf(0) }
    var total by remember { mutableStateOf(0) }
    var telecharge by remember { mutableStateOf<String?>(null) }
    var erreur by remember { mutableStateOf<String?>(null) }
    var langues by remember { mutableStateOf(Ocr.choisies(ctx)) }
    var tourne by remember { mutableStateOf(Ocr.tourne(ctx)) }
    var travail by remember { mutableStateOf<kotlinx.coroutines.Job?>(null) }
    val aTelecharger = Ocr.LANGUES.filter { it.code in langues && !Ocr.disponible(ctx, it.code) }
    var lancerAuto by remember { mutableStateOf(etat.ocrAuto) }
    fun lancer(pages: List<Int>?) {
        occupe = true; erreur = null
        travail = portee.launch {
            try {
                for (l in aTelecharger) {
                    telecharge = l.nom
                    try { withContext(Dispatchers.IO) { Ocr.telecharger(ctx, l.code) } }
                    catch (x: Exception) { throw IllegalStateException(ctx.getString(R.string.ocr_telechargement_impossible, l.nom, x.message ?: x.toString())) }
                }
                telecharge = null
                Ocr.retenir(ctx, langues); Ocr.retenirTourne(ctx, tourne)
                val r = etat.doc.reconnaitre(ctx, pages, langues.joinToString("+"), tourne) { a, b -> fait = a; total = b }
                etat.message = when {
                    r.mots > 0 -> ctx.getString(R.string.ocr_fini, r.mots, r.pages)
                    r.ignorees > 0 && r.ignorees == (pages?.size ?: r.ignorees) -> ctx.getString(R.string.ocr_deja_texte)
                    tourne -> ctx.getString(R.string.ocr_rien)
                    else -> ctx.getString(R.string.ocr_rien_tourne)
                }
                // texte dessine touche : son paragraphe s'ouvre aussitot, pret a etre modifie
                val suite = etat.apresOcr
                etat.apresOcr = null
                if (suite != null && r.mots > 0) etat.doc.paragrapheA(suite.first, suite.second)?.let { etat.paragraphe = it }
                fermer()
            } catch (x: kotlinx.coroutines.CancellationException) { throw x
            } catch (x: Throwable) {
                Journal.ecrire("ocr", "reconnaissance impossible : $x")
                erreur = x.message ?: x.toString(); occupe = false; telecharge = null
            }
        }
    }
    // document numerise : la reconnaissance de tout le document part d'office (langues habituelles)
    LaunchedEffect(Unit) {
        if (lancerAuto) { lancerAuto = false; etat.ocrAuto = false; lancer(null) }
        else etat.ocrPages?.let { p -> etat.ocrPages = null; lancer(p) }    // texte dessine : cette page, d'office
    }
    AlertDialog(onDismissRequest = { if (!occupe) fermer() }, title = { Text(stringResource(R.string.ocr_titre)) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                Text(stringResource(R.string.ocr_aide), fontSize = 14.sp)
                Spacer(Modifier.height(8.dp))
                Text(stringResource(R.string.ocr_langues), fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Ocr.LANGUES.forEach { l ->
                        val oui = l.code in langues
                        FilterChip(oui, enabled = !occupe, onClick = {
                            langues = if (oui) (langues - l.code).ifEmpty { listOf("fra") } else langues + l.code
                        }, label = { Text(l.nom + if (!Ocr.disponible(ctx, l.code)) " ↓" else "", fontSize = 12.sp) })
                    }
                }
                Text(stringResource(R.string.ocr_langues_aide), fontSize = 11.sp, color = Color.Gray)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(tourne, { tourne = it }, enabled = !occupe)
                    Text(stringResource(R.string.ocr_tourne), fontSize = 13.sp)
                }
                if (aTelecharger.isNotEmpty() && !occupe) Text(stringResource(R.string.ocr_a_telecharger,
                    aTelecharger.joinToString(", ") { it.nom }, "%.1f".format(aTelecharger.sumOf { it.mo.toDouble() })),
                    fontSize = 12.sp, color = Color(0xFF0F6CBD))
                if (occupe) {
                    Spacer(Modifier.height(10.dp))
                    if (telecharge == null && total > 1) LinearProgressIndicator({ fait.toFloat() / total }, Modifier.fillMaxWidth())
                    else LinearProgressIndicator(Modifier.fillMaxWidth())
                    Text(telecharge?.let { stringResource(R.string.ocr_telechargement, it) }
                        ?: stringResource(R.string.ocr_en_cours, (fait + 1).coerceAtMost(total.coerceAtLeast(1)), total.coerceAtLeast(1)),
                        fontSize = 12.sp, color = Color.Gray)
                }
                erreur?.let { Text(it, color = Color(0xFFC62828), fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp)) }
            }
        },
        confirmButton = {
            if (!occupe) Row {
                TextButton(onClick = { lancer(listOf(page)) }) { Text(stringResource(R.string.ocr_cette_page, page + 1)) }
                TextButton(onClick = { lancer(null) }) { Text(stringResource(R.string.ocr_tout)) }
            }
        },
        dismissButton = { TextButton(onClick = { travail?.cancel(); fermer() }) { Text(stringResource(R.string.annuler)) } })
}

// ================================================================ biffer (comme sous Windows)
/** Barre de l'outil Biffer : nombre de zones marquees, « Biffer » (confirmation), « Effacer les marques », « Termine ».
 *  Rien n'est supprime avant la confirmation ; quitter l'outil avec des marques le demande d'abord. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun BarreBiffer(etat: EtatLecteur, modifier: Modifier) {
    val ctx = LocalContext.current
    val portee = rememberCoroutineScope()
    val n = etat.biffage.size
    fun quitter() { etat.biffage.clear(); etat.annot.outil = Outil.MAIN }
    FlowRow(modifier.padding(horizontal = 8.dp).background(Color(0xEE2B2B2B), RoundedCornerShape(20.dp))
        .padding(horizontal = 10.dp, vertical = 2.dp), horizontalArrangement = Arrangement.Center,
        verticalArrangement = Arrangement.Center) {
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.align(Alignment.CenterVertically)) {
            Icon(Icones.get("biffer", Color.White), null, tint = Color.Unspecified)
            Spacer(Modifier.width(6.dp))
            Text(stringResource(R.string.biffer_zones, n), color = Color.White, fontSize = 13.sp)
        }
        TextButton(onClick = { etat.rechercheBiffage = true }) {
            Text(stringResource(R.string.rb_rechercher), color = Color(0xFFFFE082))
        }
        TextButton(onClick = { etat.confirmerBiffage = true }, enabled = n > 0) {
            Text(stringResource(R.string.biffer_appliquer), color = if (n > 0) Color(0xFFFF8A80) else Color.Gray, fontWeight = FontWeight.SemiBold)
        }
        TextButton(onClick = { etat.biffage.clear() }, enabled = n > 0) {
            Text(stringResource(R.string.biffer_effacer_marques), color = if (n > 0) Color(0xFF9CC3FF) else Color.Gray)
        }
        TextButton(onClick = { if (n > 0) etat.quitterBiffage = true else quitter() }) { Text(stringResource(R.string.termine), color = Color.White) }
    }
    if (etat.confirmerBiffage) AlertDialog(onDismissRequest = { etat.confirmerBiffage = false },
        title = { Text(stringResource(R.string.biffer_titre)) },
        text = { Text(stringResource(R.string.biffer_confirmer, n)) },
        confirmButton = { Button(onClick = {
            etat.confirmerBiffage = false
            val zones = etat.biffage.toList()
            portee.launch {
                val ok = try { etat.doc.biffer(zones) } catch (e: Exception) { Journal.ecrire("biffer", e.toString()); false }
                if (ok) { quitter(); etat.message = ctx.getString(R.string.biffer_fait, zones.size) }
                else etat.message = ctx.getString(R.string.biffer_echec)
                Journal.ecrire("biffer", if (ok) "${zones.size} zone(s) biffée(s)" else "biffage impossible")
            }
        }, colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) { Text(stringResource(R.string.biffer_appliquer)) } },
        dismissButton = { TextButton(onClick = { etat.confirmerBiffage = false }) { Text(stringResource(R.string.annuler)) } })
    if (etat.quitterBiffage) AlertDialog(onDismissRequest = { etat.quitterBiffage = false },
        title = { Text(stringResource(R.string.biffer_titre)) },
        text = { Text(stringResource(R.string.biffer_quitter, n)) },
        confirmButton = { Button(onClick = { etat.quitterBiffage = false; etat.confirmerBiffage = true },
            colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) { Text(stringResource(R.string.biffer_appliquer)) } },
        dismissButton = { TextButton(onClick = { etat.quitterBiffage = false; quitter() }) { Text(stringResource(R.string.biffer_abandonner)) } })
}

/** Nouveau fichier dans Documents › PhilPDF (Android 10 et plus, sans autorisation) ; un nom déjà pris devient « nom (1) ». */
internal fun creerDansDocuments(ctx: android.content.Context, nom: String): android.net.Uri? = try {
    val v = android.content.ContentValues().apply {
        put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME, if (nom.endsWith(".pdf", true)) nom else "$nom.pdf")
        put(android.provider.MediaStore.MediaColumns.MIME_TYPE, "application/pdf")
        put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH, android.os.Environment.DIRECTORY_DOCUMENTS + "/PhilPDF")
    }
    ctx.contentResolver.insert(android.provider.MediaStore.Files.getContentUri("external"), v)
} catch (e: Exception) {
    Journal.ecrire("enregistrement", "Documents › PhilPDF impossible ($e)")
    null
}


/** Ligne du menu Plus a montrer (« Montre-moi » de l'assistant). */
object Guide { var ligne by mutableStateOf<String?>(null) }

/** Assistant PhilPDF, toujours a portee dans la barre du haut (« ✦ »). */
@Composable
fun BoutonAssistant(etat: EtatLecteur) {
    IconButton(onClick = { etat.assistant = true }) {
        Icon(Icones.get("assistant", Color(0xFF4338CA)), stringResource(R.string.ia_assistant_menu), tint = Color.Unspecified)
    }
}
