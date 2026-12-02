package io.github.philouelchapo.philpdf

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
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
import kotlinx.coroutines.launch
import java.util.Locale

// ================================================================ biffer par recherche
/** Rechercher et biffer, comme sous Windows : mot ou phrase, et categories de donnees personnelles ; les occurrences
 *  cochees rejoignent les marques de l'outil Biffer (rien n'est efface avant « Biffer »). */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun RechercheBiffageUi(etat: EtatLecteur, fermer: () -> Unit) {
    val portee = rememberCoroutineScope()
    var texte by remember { mutableStateOf("") }
    var entiers by remember { mutableStateOf(true) }
    var casse by remember { mutableStateOf(false) }
    val cats = remember { mutableStateMapOf<String, Boolean>() }
    var trouves by remember { mutableStateOf<List<TrouveBiffage>?>(null) }
    val coches = remember { mutableStateMapOf<Int, Boolean>() }
    var cherche by remember { mutableStateOf(false) }
    fun chercher() {
        cherche = true
        portee.launch {
            val r = etat.doc.trouverABiffer(texte, cats.filterValues { it }.keys, casse, false, entiers)
            trouves = r; coches.clear(); r.indices.forEach { coches[it] = true }; cherche = false
        }
    }
    Fenetre(fermer) {
        Surface(Modifier.fillMaxWidth(0.96f).widthIn(max = 620.dp).fillMaxHeight(0.9f), shape = RoundedCornerShape(16.dp)) {
            Column(Modifier.padding(16.dp)) {
                Text(stringResource(R.string.rb_titre), fontWeight = FontWeight.SemiBold, fontSize = 19.sp)
                Text(stringResource(R.string.rb_explication), fontSize = 13.sp, color = Color.Gray)
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(texte, { texte = it }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text(stringResource(R.string.rb_mots)) }, placeholder = { Text(stringResource(R.string.rb_plusieurs)) })
                FlowRow {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(entiers, { entiers = it }); Text(stringResource(R.string.rb_mots_entiers), fontSize = 13.sp)
                    }
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(casse, { casse = it }); Text(stringResource(R.string.rb_casse), fontSize = 13.sp)
                    }
                }
                Text(stringResource(R.string.rb_donnees), fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Biffage.CATEGORIES.forEach { c ->
                        FilterChip(cats[c.cle] == true, { cats[c.cle] = cats[c.cle] != true }, { Text(stringResource(c.libelle)) })
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Button(onClick = { chercher() }, enabled = !cherche && (texte.isNotBlank() || cats.containsValue(true))) {
                        Text(stringResource(R.string.rb_chercher))
                    }
                    Spacer(Modifier.width(10.dp))
                    val t = trouves
                    if (cherche) CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
                    else if (t != null) Text(if (t.isEmpty()) stringResource(R.string.rb_rien)
                                             else stringResource(R.string.rb_nombre, t.size, coches.count { it.value }), fontSize = 13.sp)
                }
                val t = trouves.orEmpty()
                LazyColumn(Modifier.weight(1f).fillMaxWidth()) {
                    itemsIndexed(t) { i, x ->
                        val cat = Biffage.CATEGORIES.firstOrNull { it.cle == x.categorie }
                        Row(Modifier.fillMaxWidth().clickable { coches[i] = coches[i] != true }, verticalAlignment = Alignment.CenterVertically) {
                            Checkbox(coches[i] == true, { coches[i] = it })
                            Text(stringResource(R.string.rb_ligne, x.page + 1,
                                if (cat != null) stringResource(cat.libelle) else stringResource(R.string.rb_mot_cherche), x.texte),
                                fontSize = 13.sp)
                        }
                    }
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                    TextButton(onClick = fermer) { Text(stringResource(R.string.annuler)) }
                    val n = coches.count { it.value }
                    Button(onClick = {
                        val ch = t.filterIndexed { i, _ -> coches[i] == true }
                        etat.annot.outil = Outil.BIFFER
                        ch.forEach { x -> etat.biffage.add(x.page to com.artifex.mupdf.fitz.Rect(x.rect.x0 - 0.5f, x.rect.y0 - 0.5f, x.rect.x1 + 0.5f, x.rect.y1 + 0.5f)) }
                        ch.firstOrNull()?.let { x -> portee.launch { etat.liste.scrollToItem(x.page) } }
                        fermer()
                    }, enabled = n > 0, colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) {
                        Text(stringResource(R.string.rb_marquer))
                    }
                }
            }
        }
    }
}

// ================================================================ informations masquees
@Composable
fun AssainirUi(etat: EtatLecteur, fermer: () -> Unit) {
    val ctx = LocalContext.current
    val portee = rememberCoroutineScope()
    var analyse by remember { mutableStateOf<Pair<Map<String, Int>, List<String>>?>(null) }
    val coches = remember { mutableStateMapOf<String, Boolean>() }
    LaunchedEffect(Unit) {
        val a = etat.doc.informationsMasquees()
        Assainir.ELEMENTS.forEach { e -> if (e.cle in a.first) coches[e.cle] = e.defaut }
        analyse = a
    }
    Fenetre(fermer) {
        Surface(Modifier.fillMaxWidth(0.96f).widthIn(max = 620.dp), shape = RoundedCornerShape(16.dp)) {
            Column(Modifier.padding(16.dp)) {
                Text(stringResource(R.string.as_titre), fontWeight = FontWeight.SemiBold, fontSize = 19.sp)
                Text(stringResource(R.string.as_explication), fontSize = 13.sp, color = Color.Gray)
                Spacer(Modifier.height(8.dp))
                val a = analyse
                Column(Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState())) {
                    when {
                        a == null -> CircularProgressIndicator(Modifier.size(28.dp))
                        a.first.isEmpty() -> Text(stringResource(R.string.as_rien))
                        else -> Assainir.ELEMENTS.filter { it.cle in a.first }.forEach { e ->
                            Row(Modifier.fillMaxWidth().clickable { coches[e.cle] = coches[e.cle] != true },
                                verticalAlignment = Alignment.CenterVertically) {
                                Checkbox(coches[e.cle] == true, { coches[e.cle] = it })
                                Text(stringResource(e.libelle) + " (${a.first[e.cle]})")
                            }
                            val details = (if (e.cle == "metadonnees") a.second.take(6) else emptyList()) +
                                listOfNotNull(e.garde?.let { stringResource(R.string.as_attention, stringResource(it)) })
                            if (details.isNotEmpty()) Text(details.joinToString("\n"), Modifier.padding(start = 48.dp),
                                fontSize = 12.sp, color = Color.Gray)
                        }
                    }
                }
                Spacer(Modifier.height(6.dp))
                Text(stringResource(R.string.as_versions), fontSize = 12.sp, color = Color.Gray)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                    TextButton(onClick = fermer) { Text(stringResource(if (a?.first?.isEmpty() == true) R.string.fermer else R.string.annuler)) }
                    val ch = coches.filterValues { it }.keys
                    if (a?.first?.isNotEmpty() == true) Button(onClick = {
                        portee.launch {
                            val ok = etat.doc.supprimerInformationsMasquees(ch.toSet())
                            Journal.ecrire("informations masquées", if (ok) "retiré : ${ch.joinToString(", ")}" else "échec")
                            etat.message = ctx.getString(if (ok) R.string.as_fait else R.string.as_echec)
                            fermer()
                        }
                    }, enabled = ch.isNotEmpty(), colors = ButtonDefaults.buttonColors(containerColor = ROUGE)) {
                        Text(stringResource(R.string.as_supprimer))
                    }
                }
            }
        }
    }
}

// ================================================================ lecture a voix haute
/** Lit les blocs l'un apres l'autre avec la voix d'Android (TextToSpeech, sur le telephone). Pause = arret, la reprise
 *  relit le paragraphe en cours. */
class LectureVoix(ctx: Context, val blocs: List<BlocsLecture.Bloc>, private val surBloc: (Int) -> Unit,
                  private val fin: (String?) -> Unit) {
    var i by mutableIntStateOf(-1)
    var enPause by mutableStateOf(false)
    var vitesse by mutableFloatStateOf(1f)
    private val main = Handler(Looper.getMainLooper())
    private var tts: TextToSpeech? = null
    private var termine = false

    init {
        tts = TextToSpeech(ctx.applicationContext) { st ->
            main.post {
                val t = tts
                if (st != TextToSpeech.SUCCESS || t == null) { arreter(); fin("init") ; return@post }
                val l = Locale.getDefault()
                if (t.isLanguageAvailable(l) >= TextToSpeech.LANG_AVAILABLE) t.language = l
                else if (t.isLanguageAvailable(Locale.FRENCH) >= TextToSpeech.LANG_AVAILABLE) t.language = Locale.FRENCH
                t.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(id: String?) {}
                    override fun onDone(id: String?) { main.post { if (!enPause && id == "b$i") aller(i + 1) } }
                    @Deprecated("Deprecated in Java")
                    override fun onError(id: String?) { main.post { if (!enPause && id == "b$i") aller(i + 1) } }
                })
                aller(0)
            }
        }
    }

    fun aller(k: Int) {
        if (termine) return
        if (k !in blocs.indices) { arreter(); fin(null); return }
        i = k
        enPause = false
        tts?.setSpeechRate(vitesse)
        tts?.speak(blocs[k].texte.take(TextToSpeech.getMaxSpeechInputLength() - 1), TextToSpeech.QUEUE_FLUSH, null, "b$k")
        surBloc(k)
    }

    fun pause() { if (enPause) aller(i) else { enPause = true; tts?.stop() } }

    fun changerVitesse(v: Float) { vitesse = v; if (!enPause && i >= 0) aller(i) }

    fun arreter() {
        termine = true
        try { tts?.stop(); tts?.shutdown() } catch (_: Exception) {}
        tts = null
    }
}

/** Lance la lecture a partir de la page affichee. */
fun lireAVoixHaute(ctx: Context, etat: EtatLecteur, portee: kotlinx.coroutines.CoroutineScope, depuis: Int = etat.page) {
    etat.lecture?.arreter()
    etat.lecture = null
    portee.launch {
        val blocs = etat.doc.blocsALire(depuis)
        if (blocs.isEmpty()) { etat.message = ctx.getString(R.string.lv_rien); return@launch }
        etat.lecture = LectureVoix(ctx, blocs, surBloc = { k ->
            val b = blocs[k]
            etat.lectureZone = b.page to b.rect
            if (b.page != etat.page) portee.launch { etat.liste.animateScrollToItem(b.page) }
        }, fin = { err ->
            etat.lecture = null; etat.lectureZone = null
            if (err != null) etat.message = ctx.getString(R.string.lv_pas_de_voix)
        })
    }
}

@Composable
fun BarreLecture(etat: EtatLecteur, l: LectureVoix, modifier: Modifier) {
    fun stop() { l.arreter(); etat.lecture = null; etat.lectureZone = null }
    Column(modifier.padding(horizontal = 8.dp).background(Color(0xF0064E52), RoundedCornerShape(20.dp))
        .padding(horizontal = 12.dp, vertical = 4.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(if (l.i < 0) stringResource(R.string.lv_preparation)
             else stringResource(R.string.lv_etat, l.blocs[l.i].page + 1, l.i + 1, l.blocs.size), color = Color.White, fontSize = 12.sp)
        Row(verticalAlignment = Alignment.CenterVertically) {
            TextButton(onClick = { l.aller(maxOf(0, l.i - 1)) }) { Text("⏮", color = Color.White, fontSize = 18.sp) }
            TextButton(onClick = { l.pause() }) { Text(if (l.enPause) "▶" else "⏸", color = Color.White, fontSize = 18.sp) }
            TextButton(onClick = { l.aller(l.i + 1) }) { Text("⏭", color = Color.White, fontSize = 18.sp) }
            TextButton(onClick = { l.changerVitesse(when (l.vitesse) { 1f -> 1.35f; 1.35f -> 0.75f; else -> 1f }) }) {
                Text(stringResource(when (l.vitesse) { 1.35f -> R.string.lv_rapide; 0.75f -> R.string.lv_lente; else -> R.string.lv_normale }),
                    color = Color(0xFFB2EBF2), fontSize = 13.sp)
            }
            TextButton(onClick = { stop() }) { Text("✕", color = Color(0xFFFF8A80), fontSize = 18.sp, fontWeight = FontWeight.Bold) }
        }
    }
}
