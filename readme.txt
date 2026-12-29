PHILPDF - NOUVEAUTES
====================

Ce fichier dit ce qui a change a chaque version (le plus recent en haut).
PhilPDF Windows et Linux ont un numero (0.9.x), PhilPDF Android a le sien (1.x) :
chacun n'est republie que lorsque son propre code change.
Dans PhilPDF : Aide > Nouveautes (Windows, Linux), Accueil > Aide > Nouveautes (Android).


ANDROID
-------

1.27.38
- Photos d'un PDF numérisé (suite) : le scan est aussi reconnu quand il ne couvre qu'une partie de la page (il
  porte alors presque tout le texte lu par l'OCR) ; avant, la page entière repartait comme une seule image. Les
  grands titres (« 02. LUNETTES LOUPES ») et les bandeaux de couleur (« Optique ») ne sont plus pris pour des
  photos, et chaque photo prend le nom écrit juste au-dessus plutôt que l'en-tête du tableau.

1.27.37
- Résumé, fiche ou mise en page par l'IA d'un PDF numérisé (catalogue, prospectus : une seule grande image par
  page, texte reconnu par l'OCR) : les photos sont maintenant trouvées une par une dans l'image (chaque paire de
  lunettes avec son étui, par exemple) et nommées d'après le titre juste au-dessus (« GIO », « CHRIS »…). La fiche
  reprend chaque photo seule, et non plus la page entière. Le texte et les filets des tableaux ne sont pas pris pour
  des photos ; sans OCR, rien ne change.

1.27.36
- Affichage de bord à bord (Android 15 et plus) : PhilPDF n'utilise plus la couleur de barre d'état, devenue
  obsolète, et passe à la version de la bibliothèque Android qui gère le bord à bord sans les anciennes fonctions
  (recommandations de la Play Console).

1.27.35
- Filigrane, en-tête : PhilPDF trouve maintenant aussi les filigranes écrits dans le document par le logiciel qui
  l'a fait (« DUPLICATA », « COPIE »… en grand et en diagonale) et propose « Retirer ce filigrane ». Il est effacé
  lettre par lettre, sans toucher au reste du texte, comme sous Windows ; si une lettre d'un autre texte devait
  quand même partir, PhilPDF le dit. « Annuler » remet le filigrane.

1.27.34
- Modifier un texte : une lettre accentuée (à, é, ç…) tapée dans un PDF déjà enregistré par PhilPDF Windows
  pouvait disparaître une fois posée. La police du document annonçait la lettre sans plus la contenir (police
  réduite à l'enregistrement) ; PhilPDF vérifie maintenant que la lettre est vraiment dessinée, sinon il prend
  une police qui l'a.

1.27.33
- Effacer une zone de la page : on choisit de quoi remplir la zone effacée, comme sous Windows. « Couleur du fond
  (automatique) », par défaut, reprend la couleur qui entoure la zone (fond coloré, encadré, papier teinté) ;
  « Blanc » ; « Autre couleur… » avec la palette ou une pipette (toucher la page prend sa couleur) ; « Reconstituer
  le fond » refait le fond à partir des pixels voisins (dégradé, papier jauni, photo, scan), sans cassure. Le choix
  est gardé sur l'appareil. « Annuler » remet la zone d'un coup.

1.27.32
- Document créé (assistant et Résumé IA), thème « Fiche pratique » plus vivant : sections sur un fond teinté avec
  un trait de couleur, puces carrées et mots en gras dans la couleur, encadrés bordés, filets assortis. Thème
  « Sobre » : une seule couleur, avec retenue (titres, sous-titres, puces, en-têtes de tableau, encadrés).

1.27.31
- Document créé par l'assistant et PDF du Résumé IA : aperçu de la première page à côté des listes « Thème » et
  « Couleur », refait à chaque changement ; un clic (un appui sous Android) montre toutes les pages en grand. Rien
  n'est créé avant « Oui, faire » : on corrige le thème ou la couleur tant que le résultat ne plaît pas.

1.27.30
- Document créé par l'assistant : sous la ligne « Créer le document », deux listes « Thème » (Fiche pratique,
  Sobre, Imprimable noir et blanc) et « Couleur » (couleur du thème, bleu, vert, rouge...), préremplies avec le
  choix de l'assistant, à changer avant « Oui, faire ». Les mêmes listes accompagnent « Créer un PDF de ce
  résumé » dans le Résumé IA. En noir et blanc, la couleur est grisée.

1.27.29
- Rechercher dans un document scanné (image, sans texte) : PhilPDF propose d'abord de reconnaître le texte (OCR),
  puis la recherche reprend sur le texte reconnu. Document en partie scanné : la recherche se fait normalement, les
  pages sans texte sont signalées avec un bouton « Reconnaître le texte ». Un document qui a déjà du texte se
  cherche comme avant.

1.27.28
- Modifier le texte : dans une liste à puces, chaque élément est un paragraphe à part ; deux points voisins ne sont
  plus réécrits ensemble (interligne agrandi).

1.27.27
- Assistant, document créé : les mots importants peuvent être surlignés (jaune, vert, bleu, rose, orange).
- Assistant : il résume et classe à nouveau le contenu du document même quand celui-ci ne le présente pas ainsi
  (entretien par semaine, mois, année) ; un rythme que la notice ne précise pas est signalé comme suggestion.

1.27.26
- Texte reconnu (OCR) : la police du texte invisible est maintenant complète (descripteur et largeurs). Acrobat
  affichait « La police PhilOCR-Helvetica contient un /BBox erroné » sur les PDF reconnus par PhilPDF Android.
  Les fichiers déjà reconnus sont corrigés à l'ouverture (enregistrer pour garder la correction).

1.27.25
- Assistant, « Créer un document » : le PDF créé est une vraie fiche, claire et en couleur. Il a un bandeau de
  titre, des titres numérotés en pastille, des tableaux zébrés et des encadrés « Astuce » (vert), « Attention »
  (orange) et « A retenir ». Trois thèmes : Fiche pratique (par défaut), Sobre, Imprimable noir et blanc ; une
  couleur d'accent au choix (« en vert »).
- Les images du document sont reprises : l'assistant choisit les illustrations utiles (photo de l'appareil, étapes
  de nettoyage...), entourées en pointillés violets dans l'aperçu avant « Oui » ; plusieurs étapes côte à côte.
- « Sur une page » : le texte est réduit puis passe sur deux colonnes jusqu'à ce que tout tienne.
- Résumé IA : nouveau bouton « Créer un PDF de ce résumé », même mise en page.

1.27.24
- Partager : nouvelle ligne « Envoyer une copie sur <compte préféré> » (pCloud, NAS, Drive...) : vous choisissez le
  dossier, le PDF y est déposé tel quel, sans lien public ; un autre compte se choisit en haut de l'écran ; le
  document garde son emplacement. Le partage par lien reste sur le Drive de synchronisation.

1.27.23
- Assistant : nouvelles actions. « Mettre en forme » change les lettres elles-mêmes (couleur du texte, gras,
  italique) en gardant la police d'origine : « mets VESTA'S IMMOBILIER en rouge et en gras » (avant, le rouge ne
  pouvait être qu'un surlignage). Aussi : rendre un texte cliquable (site, adresse de courriel, page du document),
  écrire un texte près d'un autre (« écris Reçu le 02/12 sous la date »), ajouter un signet.

1.27.22
- Assistant : il sait maintenant aussi remplacer un texte partout (« remplace LE VICTORIA par LES PINS »), avec le
  moteur de « Modifier le texte » (police d'origine, gras et couleurs de chaque lettre gardés), tourner ou supprimer
  des pages, poser un filigrane et numéroter les pages ; toujours montré d'abord, fait après « Oui », une étape
  d'annulation par action.
- Assistant : recettes partagées avec PhilPDF Windows et vos autres téléphones (dossier PhilPDF synchronisé) ; une
  recette se supprime d'un toucher sur la croix, dans la liste.

1.27.21
- Le bouton de l'Assistant PhilPDF (barre du haut) a sa propre icône, comme sous Windows.

1.27.20
- Assistant PhilPDF (bouton ✦ violet dans la barre du haut du lecteur) : vous dites ce que vous voulez faire, avec vos
  mots ; l'assistant connaît le menu Plus et les outils. Pour une question, il répond et « Montre-moi » ouvre le menu
  Plus sur la bonne rubrique, la ligne à toucher clignote. Pour une demande (surligner, souligner, barrer, biffer,
  note, aller à une page, lire à voix haute, relevé de montants additionnés par PhilPDF, créer un document), il
  encadre en pointillés violets ce qu'il va toucher et rien ne change avant « Oui, faire » ; Annuler défait tout.
  Les montants introuvables dans le document sont écartés des totaux. Recettes enregistrables, idée à proposer.

1.27.19
- Rechercher et biffer (menu Plus › Gestion, ou bouton « Rechercher » de la barre Biffer) : un mot, une phrase, et les
  données personnelles choisies (courriels, téléphones, IBAN et cartes vérifiés par leur clef, n° de sécurité
  sociale, dates) dans tout le document ; vous cochez, puis « Biffer » les efface pour de vrai, comme sous Windows.
- Supprimer les informations masquées (menu Plus › Fichier) : propriétés (auteur, logiciel, dates), pièces jointes,
  scripts, commentaires, données privées d'autres logiciels, vignettes ; liens et signets en option.
- Lire à voix haute (menu Plus › Lire) : le document est lu à partir de la page affichée, avec la voix du téléphone ;
  le paragraphe lu est encadré et la page suit. Barre : précédent, pause, suivant, vitesse, arrêter.

1.27.18
- Aide : bouton « PhilPDF pour Windows et Linux », qui ouvre la page de téléchargement de la version pour ordinateur.

1.27.17
- Modifier le texte : la zone de saisie montre tout de suite la couleur, le gras et l'italique choisis (avant, il
  fallait taper une lettre pour les voir). La palette a une pastille blanche, et la pastille marquée est la couleur
  des mots sélectionnés. La fenêtre se déplace en la tirant par son titre (poignée grise en haut) : le texte à
  modifier, dessous, reste visible.

1.27.16
- Modifier le texte : la palette de couleurs ne colore que les mots selectionnes, comme sous Windows (avant, tout le
  paragraphe prenait la couleur) ; sans selection, la couleur va a tout le texte. Chaque lettre garde sa couleur
  d'origine et la zone de saisie montre les couleurs (une lettre blanche, comme dans un bandeau, sur fond gris pour
  rester lisible). « Couleur d'origine » rend a chaque lettre la sienne.

1.27.15
- Modifier un texte reconnu (scan, texte dessine) : chaque mot garde sa couleur, lue sur l'image (titre rouge,
  sous-titre bleu, mot de couleur dans une phrase). Avant, tout le texte modifie ressortait en noir. La fenetre de
  modification montre la couleur reconnue ; choisir une autre couleur l'applique a tout le paragraphe.

1.27.14
- Modifier un texte reconnu (scan, ou texte dessine en contours de lettres, comme un PDF imprime par certains
  pilotes) : le gras est lu sur l'image, mot par mot (epaisseur des traits), et garde ; la famille (avec ou sans
  empattements) aussi : le texte est reecrit en Times ou Helvetica, gras la ou il l'etait. Les dessins des anciennes
  lettres sont retires (avant, l'ancien texte restait visible sous le nouveau) ; filets et tableaux ne bougent pas.
- Toucher un texte dessine avec « Modifier le texte » : PhilPDF explique qu'il n'est pas ecrit et propose de le rendre
  modifiable ; la page est reconnue (son aspect ne change pas), puis le paragraphe touche s'ouvre, pret a etre modifie.
- Reconnaitre le texte : les mots d'une meme ligne sont poses a la meme taille et sur la meme ligne de base ; avant,
  chaque mot formait sa propre ligne et « Modifier le texte » ne trouvait qu'un morceau de la phrase.

1.27.13
- Modifier le texte : gras et italique peuvent ne toucher qu'une partie du texte. Selectionnez des mots dans la
  zone (appui long, puis les poignees), puis G ou I : seule la selection change ; sans selection, tout le texte,
  comme avant. Les parties deja en gras ou en italique s'affichent ainsi dans la zone, et le texte tape prend le
  style de la lettre d'avant. Les lettres dont le style change sont ecrites en police standard (Helvetica, Times,
  Courier), les autres gardent leur police d'origine.

1.27.12
- Accueil : nouvelle rubrique « Partagés par lien » (dossier PhilPDF › Partages de votre Drive de synchronisation, la meme
  sur tous vos appareils). Toucher : ouvrir. Appui long ou « ⋯ » : envoyer le lien, arreter le partage (le lien ne
  marche plus), partager a nouveau, supprimer du Drive (corbeille, recuperable 30 jours). Les partages de plus de
  90 jours sont signales : vous voyez la liste avant de les supprimer.
- Partager par lien : le Drive de synchronisation est propose d'abord ; « par un autre compte » reste disponible.
- Enregistrer un fichier partage : PhilPDF previent que les personnes qui ont le lien verront la nouvelle version, et
  propose « Remplacer » ou « Autre nom » s'il a ete enregistre ailleurs depuis son ouverture.
- Vos PC voient maintenant les fichiers ouverts sur ce telephone depuis un Drive (« Sur vos autres postes »), sous le
  nom de l'appareil, modifiable dans Comptes et synchronisation.

1.27.11
- PhilPDF est sur Google Play. Apres quelques enregistrements, la version Google Play propose une seule fois de la
  noter, avec la fenetre officielle de Google (etoiles, sans quitter l'appli). Aide > Noter PhilPDF reste disponible.

1.27.10
- Formulaires : un champ deja pose (texte, case a cocher, liste, bouton, champ de signature) se deplace et change
  de taille, comme sous Windows. Dans « Creer un formulaire », touchez le champ ; ailleurs, appui long sur le champ >
  « Deplacer ou redimensionner ». Faites-le glisser ; la pastille bleue en bas a droite change sa taille ; puis « Ici ».
  Un champ de signature deja signe reste en place (le deplacer rendrait la signature invalide).

1.27.9
- Signature, paraphe ou tampon deja pose : il suffit de le toucher pour le deplacer (cadre bleu, faites glisser,
  puis « Ici »). Le bouton « ⋯ » donne le reste : plus petit, plus grand, en mettre un autre a la place, supprimer.
- Modifier le texte : toucher un endroit sans texte propose « Ajouter du texte ici », comme sous Windows. Le texte
  tape (taille et couleur au choix, une ou plusieurs lignes) devient du vrai texte de la page : on le retrouve par
  la recherche et on peut le modifier ensuite. Si une image ou un scan est a cet endroit, la meme fenetre permet
  aussi de travailler l'image ou de reconnaitre le texte de la page (OCR).

1.27.8
- Enregistrer : un document neuf (numerisation, combinaison, traduction) a maintenant aussi son bouton simple,
  « Enregistrer dans Documents › PhilPDF », en premier. Une fois enregistre (la ou autre nom, ou dans le cloud),
  « Enregistrer (meme endroit) » y reecrit d'un geste, sans redemander le nom.
- La fenetre Enregistrer : « Annuler » est a sa place, sous les autres boutons (il chevauchait « Enregistrer dans le cloud »).

1.27.7
- Partager > Envoyer le fichier : avec Gmail (surtout en touchant directement un contact), le message s'ouvrait
  parfois sans le PDF. Le droit de lecture du fichier est maintenant transmis a l'appli choisie dans tous les cas.

1.27.6
- Tablettes et telephones pliables : la numerisation n'est plus bloquee en mode portrait (demande de Google Play
  pour les grands ecrans).

1.27.5
- Aide : « Noter PhilPDF » (page de notation Google Play, version Play) et « Partager PhilPDF » (message tout pret
  avec le lien, envoye par l'appli de votre choix).

1.27.4
- Ouvrir depuis le cloud et Enregistrer dans le cloud : bouton « Nouveau dossier », comme sous Windows (pCloud,
  kDrive, WebDAV, Google Drive, OneDrive, Dropbox, Box).

1.27.3
- Modifier le texte d'un releve dont la police reunit chiffres a chasse fixe et proportionnels : le style de la
  ligne d'origine est garde, comme sous Windows.

1.27.2
- Infomaniak kDrive : meme message clair que sous Windows quand l'offre ne comprend pas WebDAV (refus 403) ou quand
  le mot de passe est refuse (401 : mot de passe d'application avec la validation en deux etapes).

1.27.1
- « Nettoyer un scan » et la numerisation en noir et blanc : un scan deja en noir et blanc TRAME (fond pointille,
  papier securise d'ordonnance) est maintenant nettoye, comme sous Windows : le fond part au blanc, le texte reste.

1.27.0
- Ouvrir et Enregistrer sous reviennent au selecteur d'Android direct, comme avant (il garde votre tri et votre
  dernier dossier).
- Petit bouton nuage a cote de votre avatar sur l'Accueil : ouvre directement votre compte prefere (pCloud, kDrive,
  WebDAV...) ; « Autre compte » en haut de la liste passe a un autre compte relie.
- Enregistrer : nouveau bouton « Enregistrer dans le cloud », qui ouvre le compte prefere (choix du dossier et du nom).
- Partager : « Envoyer un lien Google Drive » en direct, et « Envoyer un lien par un autre compte » (OneDrive, Dropbox,
  Box). Le lien part dans le message de la meme facon ; le dossier PhilPDF/Partages est cree s'il manque.

1.26.0
- Ouvrir et Enregistrer sous proposent maintenant : « Ce telephone ou une autre appli » (le selecteur d'Android) ou
  chacun de vos comptes relies dans PhilPDF (pCloud, kDrive, WebDAV, OneDrive, Dropbox, Box), parcourus dans PhilPDF :
  on choisit le dossier et le nom ; un fichier du meme nom n'est jamais remplace. Le compte prefere vient en tete.
- Partager par lien : le lien passe par un compte qui sait en faire (pCloud, kDrive et WebDAV par mot de passe ne le
  peuvent pas) : Google Drive par defaut, « Changer le compte des liens » en choisit un autre, retenu ensuite.

1.25.3
- « Photo Gravatar (d'apres l'adresse e-mail) » pour tous les comptes, Google Drive, OneDrive, Dropbox et Box compris.

1.25.2
- Photo Gravatar : en touchant le rond d'un compte (pCloud, kDrive, WebDAV...), « Photo Gravatar » reprend la photo
  liee a l'adresse e-mail sur gravatar.com (seule l'empreinte de l'adresse est envoyee, et seulement a votre demande).

1.25.1
- Image de chaque compte, comme sous Windows : Comptes > « Comptes relies », toucher le rond du compte > « Choisir une
  image... » (logo, photo...) ; elle remplace la photo ou l'initiale du service (pCloud, kDrive, WebDAV compris).
  « Par defaut » revient a l'icone automatique.

1.25.0
- WebDAV, comme sous Windows : Comptes > Ajouter un compte > WebDAV (adresse complete du NAS ou du serveur,
  utilisateur, mot de passe chiffre sur le telephone), et deux comptes tout prets : pCloud (adresse e-mail et mot de
  passe) et Infomaniak kDrive (numero du kDrive, adresse e-mail, mot de passe ou mot de passe d'application). La
  connexion est essayee avant d'etre gardee.
- Compte prefere plus clair : « prefere pour les envois et la lecture » ; il vient en premier pour ouvrir, envoyer,
  partager par lien et classer.

1.24.0
- pCloud : Comptes > pCloud, avec votre adresse e-mail et votre mot de passe pCloud (acces WebDAV de pCloud, compris
  dans ses offres payantes ; serveur en Europe ou aux Etats-Unis trouve seul ; mot de passe chiffre sur le telephone).
  Parcourir et ouvrir vos PDF, « Meme fichier » pour les renvoyer, Renommer et classer, et pCloud peut etre
  l'emplacement de synchronisation avec vos PC. Le partage par lien n'est pas possible par ce chemin.
- Plusieurs comptes relies, comme sous Windows : avant, relier un compte retirait les autres. Maintenant Comptes >
  « Comptes relies » : le compte de synchronisation des reglages (Google Drive par exemple) et d'autres comptes
  (pCloud, OneDrive...) ajoutes par « Ajouter un compte », sans rien retirer. L'etoile ★ choisit le compte prefere :
  propose d'office pour partager par lien et classer (sinon celui de la synchronisation).

1.23.1
- IA : « Signaler ce resultat » sous chaque reponse de l'IA (resume, explication, texte ameliore, formulaire rempli,
  nom et dossier proposes, donnees extraites), et Plus > Intelligence artificielle > « Signaler un resultat de
  l'IA... » pour la derniere reponse (traduction comprise). Motif (choquant, dangereux, faux, autre), commentaire
  facultatif ; le texte envoye est montre et peut etre raccourci ; le document n'est jamais envoye. Le signalement
  part au developpeur sans quitter l'appli (regle de Google Play sur le contenu genere par l'IA).

1.23.0
- Signets modifiables, comme sous Windows : Plus > Gestion du document > Modifier les signets, ou le bouton
  « Signets » d'Organiser les pages, ou « Modifier les signets » en haut de la liste des signets. Ajouter (sur la
  page voulue, a sa place dans l'ordre des pages), ajouter un sous-signet, renommer, changer de page, monter,
  descendre, supprimer (avec confirmation, sous-signets compris) ; chaque changement s'annule a part.
- Menu Plus en rubriques, plus clair : « Lire et naviguer », « Intelligence artificielle », « Gestion du document »,
  « Fichier : enregistrer, partager, imprimer » ; une ligne par rubrique, ses actions s'ouvrent dessous.

1.22.1
- Lecteur : zoom a deux doigts fiable des le premier geste (le pincement passe avant le defilement) et centre sur
  le point pince ; les pages zoomees sont vraiment redessinees plus grandes (texte net) ; un doigt fait defiler
  dans les deux sens, sans jamais faire sortir la page de l'ecran (avant, elle glissait et laissait du vide).

1.22.0
- IA, comme sous Windows (menu Plus) :
  - Expliquer simplement : de quoi il s'agit, ce qu'on vous demande, avant quand, ce qu'il faut savoir, les mots
    compliques ; dates a mettre dans l'agenda, copier, partager.
  - Remplir avec l'IA : vous dites ce que l'IA doit savoir, elle propose une valeur pour chaque champ (rien
    d'invente, jamais la signature), vous cochez et corrigez, puis c'est ecrit (une seule etape a annuler) ; les
    regles des champs (format, controle) s'appliquent ; vos informations ne restent sur le telephone que si vous
    cochez la case.
  - Renommer et classer : nom propose (« Expediteur – objet – date »), dossier du Drive appris par vos postes
    (PhilPDF/apprentissage/classement.json, partage avec Windows) ou un autre dossier (cree s'il le faut) ; une copie
    y est envoyee, jamais un fichier remplace ; ou « Sur le telephone... » avec ce nom.
  - Extraire les donnees : facture, releve, courrier ou vos champs ; valeurs a verifier, puis copier ou partager en
    texte (colonnes separees par des tabulations : se colle dans un tableur).
- Fenetres ouvertes depuis le menu Plus (filigrane, nettoyer un scan, traduire, IA) : fond blanc, et le menu se
  ferme ; avant, la fenetre etait transparente et le menu restait par-dessus (illisible).

1.21.0
- IA : Traduire le document (Plus > Traduire le document), comme sous Windows : chaque paragraphe est traduit et
  pose a sa place (mise en page gardee, texte reduit s'il est plus long) dans un NOUVEAU document « nom (EN).pdf »,
  ouvert ensuite (a enregistrer ou vous voulez) ; l'original ne change pas. Anglais, espagnol, italien, allemand,
  portugais, neerlandais, francais, ou une autre langue en alphabet latin. Donnees sensibles signalees avant
  l'envoi, avancement par lot, « Annuler » a tout moment.

1.20.0
- Filigrane, en-tete et pied de page (Plus > Filigrane, en-tete et pied de page), version allegee de Windows :
  filigrane texte (CONFIDENTIEL, COPIE, BROUILLON ou le votre), couleur, opacite, en diagonale ou a l'horizontale,
  sur toutes les pages ou celle-ci ; en-tete et pied de page a gauche, au centre ou a droite, avec les codes
  {page}, {pages}, {date}. Memes marquages que sous Windows et Acrobat : « Retirer les filigranes » enleve aussi
  ceux d'Acrobat, et un en-tete pose sur le telephone se retire sous Windows (et inversement). L'en-tete deja pose
  par PhilPDF est remplace, pas double. Une seule etape a annuler.
- Nettoyer un scan (Plus > Nettoyer un scan), comme sous Windows : apercu avant / apres, noir et blanc net ou
  couleur (fond eclairci), redresser automatiquement, effacer les bords noirs et les petites taches ; cette page ou
  toutes. Les pages sont preparees d'abord (avancement affiche, « Arreter » ne change rien), puis remplacees en une
  seule etape d'annulation ; une page avec du vrai texte (pas un scan) est signalee avant (« Seulement les scans »).
  La reconnaissance du texte (OCR) est proposee ensuite.
- Accueil : « Sur vos autres postes (sur un Drive) », sous vos recents : les PDF ouverts recemment sur vos PC
  depuis un Drive relie dans PhilPDF (Google Drive, OneDrive, Dropbox, Box), avec le poste et la date. Un toucher
  le telecharge depuis le Drive et l'ouvre (« Meme fichier » l'y renvoie). Lus en arriere-plan, au plus tous les
  quarts d'heure : l'Accueil ne ralentit pas. Les fichiers du NAS ou du disque d'un PC n'y sont pas (inaccessibles
  depuis le telephone). Il faut PhilPDF 0.9.85 sur les PC pour les recents (avant : seulement les fichiers ouverts).
- Google Play : l'appareil photo et l'ecran tactile ne sont plus exiges (Numeriser utilise l'appareil photo s'il
  y en a un) ; les tablettes, ecrans et bornes sans appareil photo ne sont plus ecartes.

1.19.0
- Biffer, comme sous Windows (Modifier > Effacer > Biffer) : tracez un rectangle sur chaque passage a faire
  disparaitre (texte, image, signature...) ; les zones marquees apparaissent en noir transparent bordees de rouge.
  « Biffer » demande confirmation, puis supprime pour de vrai leur contenu du fichier et le remplace par un
  rectangle noir (une seule etape a annuler). « Effacer les marques » repart de zero ; quitter l'outil avec des
  marques non biffees le demande d'abord.
- « Effacer une zone de la page » a maintenant son icone (balai) : celle de Biffer lui etait pretee.

1.18.5
- Modifier le texte : un titre centre dans un bandeau ou une cellule (bandeau rouge d'un releve, par exemple) reste
  centre quand son texte change de longueur ; s'il ne tient plus dans le cadre, un message le dit.

1.18.4
- Lecteur (telephone) : le haut de la premiere page n'est plus cache par la barre du haut, ni la fin de la derniere
  par la barre du bas (leur hauteur est mesuree : elle grandit avec la police) ; le numero de page reste au-dessus
  de la barre du bas.

1.18.3
- Redresser : « Annuler » et « Appliquer » restent fixes en bas, au-dessus de la barre d'Android (avec une grande
  police, ils passaient dessous et se touchaient mal) ; le haut de la fenetre defile.
- Essai automatique a chaque version : police agrandie de 30 %, et tout bouton place sous la barre d'Android est
  signale.

1.18.2
- Nom propose par l'IA apres une numerisation : « Expediteur - objet - date » (la date a la fin, comme sous
  Windows : un meme document se range dans l'ordre chronologique).
- Petit telephone et telephone a l'horizontale : aucun texte coupe (essai automatique a chaque version, 5 langues) ;
  Signer a la main, Redresser, Partager, Organiser, outils Commenter et Formulaire corriges.

1.18.0
- Numeriser : case « Proposer un nom avec l'IA » en bas de l'ecran. A la fin, apres votre accord, l'IA lit la
  premiere page et propose un nom (date, expediteur, objet, ex. « 2026-11-05 CPAM - Attestation de droits.pdf ») ;
  vous le corrigez si besoin, « Garder ce nom » renomme le fichier, sinon il garde le nom d'origine.

1.17.2
- Organiser les pages (« Inserer un scan ») et Combiner des fichiers (« Numeriser ») : une page numerisee peut etre
  inseree comme un fichier.

1.17.1
- Redresser : deux reglages, « Lignes » (rotation) et « Verticales » (bords et colonnes qui penchent, feuille
  photographiee de biais), mesures tous les deux par « Auto », apercu en direct.

1.17.0
- Numerisation : par page, « Redresser » (apercu tourne sur une grille, angle au dixieme, Auto, 0°) et « Recadrer »
  (quatre coins : corrige la perspective d'une feuille photographiee de biais).
- Document : Plus > Redresser la page (cette page ou toutes) : le contenu tourne, texte, couleurs et qualite gardes,
  une etape annulable.
- Nettoyage : bandes noires collees au bord (table autour de la feuille) effacees.

1.16.1
- Numerisation en noir et blanc : sans taches ni bords noirs.

1.16.0
- Reglages IA (Accueil > IA, et menu Plus du document) : Claude ou Gemini, clefs gardees chiffrees sur le telephone,
  essai de chaque clef, reprise des clefs de vos postes Windows (fichier chiffre secrets.philpdf, phrase secrete).
- Resumer avec l'IA : consigne personnelle facultative (gardee sur demande), resume, points clefs, dates reperees
  (agenda pre-rempli), copier, partager, note sur la page 1.
- Modifier le texte : Ameliorer avec l'IA (corriger, reformuler, formel, simple, raccourcir, consigne libre), retour
  au texte d'avant.
- Lecture fluide : traduction page par page (11 langues ou une autre).
- Numeriser : modele Magnificence IA (page nettoyee par Gemini, accord demande).
- Avant chaque envoi a l'IA : donnees sensibles signalees (IBAN, carte, securite sociale, numero fiscal, mot de
  passe), attente annulable, erreur claire avec Reessayer.

1.15.1
- Accueil : Ouvrir, Numeriser et Combiner sur une seule ligne (icone et nom court), la liste des recents a plus de place.
- Numeriser : apres le recadrage, les lignes de texte sont remises a l'horizontale (page legerement penchee redressee),
  aussi pour les pages du scanner de Google.
- Fenetres plein ecran (Numeriser, Combiner, Organiser...) : elles s'arretent de nouveau au-dessus des boutons
  d'Android ; « Creer le PDF » etait colle a la barre du bas depuis l'affichage de bord a bord.

1.15.0
- Combiner des fichiers (bouton a l'Accueil), comme sous Windows : plusieurs PDF et images choisis d'un coup, ranges
  avec les fleches, pages vierges intercalees, assembles dans un nouveau PDF qui s'ouvre (pret a enregistrer). Un
  fichier illisible ou protege par un mot de passe est laisse de cote et nomme.
- Organiser les pages : « Ajouter des PDF ou images » prend plusieurs fichiers a la fois (une seule etape a annuler).

1.14.0
- Numeriser un document (bouton a l'Accueil) : le scanner de Google quand il est sur le telephone (bords trouves en
  direct), sinon l'appareil photo et le recadrage de PhilPDF (les quatre coins se reperent seuls et s'ajustent du
  doigt, la page est redressee). Pages a la suite (Page suivante, ou Importer des photos), a ranger, tourner ou
  retirer avant de valider.
- Quatre modeles : Noir et blanc (texte net, fichier tres leger), Couleur (fond eclairci, ombres retirees), Pour
  e-mail (allege au maximum), Photo (sans retouche). Le choix est garde pour la fois suivante.
- Le PDF cree s'ouvre et son texte est reconnu tout de suite (OCR) ; ensuite Enregistrer (nom propose « Scan date
  heure »), Partager, ou toute autre action.

1.13.0
- PhilPDF Android en allemand, espagnol et italien (en plus du francais et de l'anglais), selon la langue du
  telephone. Un essai automatique verifie a chaque fabrication qu'aucun texte ne manque dans aucune langue.
- Tampons prets a l'emploi dans ces langues (ERHALTEN AM, RECIBIDO EL, RICEVUTO IL...), date et heure comprises.
- Ecran de demarrage : logo, version et etape en cours (chargement du moteur PDF, ouverture du document), le temps
  que PhilPDF se prepare.

1.12.2
- Annuler / Retablir : un toucher annule la derniere modification et dit laquelle (« Annule : Deplacer ») ; un appui
  long sur le bouton montre la liste des modifications (celles a retablir, grisees, au-dessus du document actuel) :
  toucher l'une d'elles y ramene d'un coup. Aussi dans Plus > Historique des modifications.

1.12.1
- Code optimise pour Google Play (R8) : application plus legere et plus rapide a demarrer. Les essais sur telephone
  simule tournent desormais sur cette version optimisee, celle qui est distribuee.
- Affichage de bord a bord sur toutes les versions d'Android (comme Android 15 l'impose) ; rien ne passe sous les
  barres d'Android.

1.12.0
- Lecture fluide (comme le « Mode liquide » d'Acrobat) : Plus > Lecture fluide (sur tablette, bouton en haut). Le
  texte de chaque page est remis en colonne a la largeur de l'ecran : titres, paragraphes recousus (mots coupes en fin
  de ligne recolles), gras et italique, images a leur place ; numeros de page et titres courants laisses de cote.
  Reglages gardes : taille du texte (A- / A+), fond clair, sepia ou sombre, texte justifie ou non, police avec ou sans
  empattements. Toucher « Page n » ramene a cette page dans l'affichage normal. Page scannee : son image, avec la
  reconnaissance du texte proposee. Le PDF n'est pas modifie.

1.11.1
- Les derniers messages encore en francais sur un telephone en anglais sont traduits : erreurs de connexion aux
  comptes (Drive, OneDrive, Dropbox, Box), certificats, saisie refusee dans un formulaire, telechargement des
  langues de reconnaissance, page de retour du navigateur apres la connexion.
- Tampons prets a l'emploi dans la langue du telephone (RECEIVED ON, PAID ON... en anglais) ; date et heure
  « at » en anglais, « a » en francais. Noms proposes a l'enregistrement : « (modified) » / « signed » en anglais.

1.11.0
- PhilPDF en anglais sur un telephone qui n'est pas en francais (en francais sinon). Les langues de la
  reconnaissance du texte s'affichent dans la langue du telephone.
- Images de la page, comme sous Windows (Modifier > Texte et images > Images) : toucher une image la choisit ; on la
  glisse pour la deplacer, la poignee carree l'agrandit, la ronde la tourne. Boutons : quart de tour, miroir
  gauche-droite et haut-bas, reconnaitre le texte, remplacer par une autre image, enregistrer l'image, supprimer.
  Avec l'outil « Modifier le texte », toucher une image (une page scannee par exemple) la choisit aussi.
- Formulaires : liste ouverte a plusieurs choix (on coche les choix au remplissage) ; nombres : symbole avant le
  nombre, affichage des nombres negatifs (-12,50, en rouge, entre parentheses), comme sous Windows.

1.10.4
- PDF abimes par les versions 1.10.0 et precedentes (debris dans le contenu d'une page) : Acrobat montrait la page
  vide. Ils sont maintenant repares des l'ouverture, avec un message ; enregistrez pour garder la correction.
- Bouton d'action (e-mail, imprimer...) : changer ses proprietes le redessinait en blanc ; il reste bleu.
- Organiser les pages : toucher deux fois une page y conduit.

1.10.3
- Correction urgente : depuis la 1.10.1, reconnaitre ou modifier le texte d'une page faite d'un seul bloc de contenu
  effacait tout le dessin de la page (images, texte) a l'enregistrement. Repartez du fichier d'origine.
- Modifier le texte a l'envers (livret plie, texte reconnu tourne) : il est trouve sous le doigt et reecrit dans le
  meme sens.
- Nouveaux essais automatiques : la page garde ses images et son texte apres OCR ou modification ; texte a l'envers
  modifiable ; valeur tapee dans une liste a saisie libre.

1.10.2
- Reconnaissance du texte a l'envers (livret plie) : le texte lu a l'endroit (du charabia, « NOISSIN ») prenait la
  place du bon (« MISSION ») ; chaque mot garde maintenant la lecture la plus sure. Plus besoin de retourner la page.
- Liste deroulante a saisie libre : en la remplissant, une zone « Autre valeur » permet de taper la sienne.
- Essais automatiques sur un telephone simule a chaque fabrication (champs, OCR, texte modifie, signature) : une
  version qui en rate un n'est pas publiee.

1.10.1
- Texte reconnu (OCR), texte modifie, champs ajoutes : ils pouvaient disparaitre a l'enregistrement, remplaces par un
  debris (« <00000000B0EC00> ») ; c'est pourquoi le texte du livret ne se selectionnait pas. Cause : une fonction du
  moteur PDF (ajout a une liste) liberait deux fois l'objet ajoute. PhilPDF ne s'en sert plus. Les debris laisses dans
  un PDF par les versions precedentes sont retires a la modification suivante de la page.

1.10.0
- Proprietes d'un champ, comme sous Windows : info-bulle, obligatoire, lecture seule, affichage (visible, masque,
  non imprime, masque mais imprime) ; texte : plusieurs lignes, longueur maximale, alignement, valeur par defaut ;
  police, taille et couleur du texte.
- Listes deroulantes : tri par ordre alphabetique, choix montre par defaut (le 3e par exemple), saisie libre.
- Cases a cocher : signe (coche, croix, rond, carre, losange, etoile), couleur, valeur quand c'est coche, cochee par
  defaut ; le caractere ZapfDingbats d'Acrobat est garde pour les autres lecteurs.
- Boutons d'action (outil « Bouton » du groupe Formulaire) : reinitialiser le formulaire, imprimer, envoyer par
  e-mail, aller a une page ; ils marchent dans PhilPDF et dans Acrobat.
- Ordre de tabulation de la page (groupe Formulaire) : fleches pour ranger les champs, ou ordre automatique.
- JavaScript du champ, evenement par evenement : le code produit par PhilPDF, et le votre.
- Modifier le texte : un paragraphe qui melange gras et normal (« Mode de paiement : » en gras, la suite normale)
  garde ses styles ; le texte tape prend le style du texte qu'il remplace.

1.9.0
- Reconnaissance du texte (OCR) dans les images d'une page qui a deja du texte (affiche, livret, photo avec
  legende) : seules les images sont lues, le texte deja present n'est pas double. Proposee aussi quand on touche une
  image avec « Modifier le texte ».
- Option « Chercher aussi le texte couche ou a l'envers » (livret plie, texte vertical) : la page est lue dans les
  quatre sens (plus lent) ; le texte reconnu est pose dans le bon sens.
- Message clair quand rien n'est reconnu (page deja lisible, texte trop petit ou decore, texte a l'envers).
- « Modifier le texte » sur une page avec images : l'image n'est effacee sous la ligne que pour le texte reconnu.

1.8.9
- Icones en couleur : volet ouvert et outil choisi en rouge, disquette rouge quand il y a des modifications a
  enregistrer, annuler / retablir grises quand il n'y a rien a annuler (elles restaient toutes noires).

1.8.8
- Ecran des comptes (pastille en haut de l'accueil) : version installee et bouton « Rechercher une mise a jour »,
  sans attendre le prochain demarrage.

1.8.7
- Plantage a la reouverture d'un PDF signe : corrige (une autre fonction du moteur PDF, « modifie depuis la
  signature », est absente de la bibliotheque livree ; PhilPDF le calcule lui-meme).
- Tampons et signatures en favori : etoile jaune pleine (elle restait grise).

1.8.6
- Plantage a l'ouverture d'un PDF signe (donc juste apres « Enregistrer » une signature) : corrige. Le nom du
  signataire est lu directement dans le certificat (la fonction du moteur PDF prevue pour cela plantait).
- Avant de signer, les restes laisses dans le PDF par les versions precedentes (copie d'un ancien champ, debris) sont
  retires.

1.8.5
- Champs de formulaire et de signature poses sur le telephone : ils etaient enregistres en double dans le PDF (defaut
  du moteur PDF utilise, contourne). Ils sont maintenant ecrits une seule fois ; ceux deja poses sont repares au moment
  de signer.

1.8.4
- Signature dans un champ ecrit en double : correction refaite (le champ est recree proprement, une seule fois, avant
  de signer ; s'il reste illisible, un message le dit au lieu de produire un PDF mal signe).
- PDF signe par une version precedente avec ce defaut : son ouverture ne tente plus de verifier ce champ.

1.8.3
- Signature avec un certificat dans un champ de signature deja pose : le document restait « non signe » (le champ
  existait en deux exemplaires dans le PDF, la signature allait dans celui qu'on ne voit pas). Le champ est remis en un
  seul exemplaire avant de signer.
- PDF signe plus leger (l'image de signature est compressee).

1.8.2
- Mise a jour automatique : telecharge l'APK fait pour ce telephone (environ 30 Mo) au lieu de la version universelle
  (environ 80 Mo, qui contient les trois types de processeur).

1.8.1
- Certificats : ceux qu'on ne peut pas utiliser (retires sur vos postes, ou ancien doublon d'un autre, affiches
  « Certificat » sans nom) ne sont plus repris de Windows, et ceux deja la sont retires tout seuls.
- Reconnaissance du texte : choix de la langue du document (francais, anglais, espagnol, italien, allemand,
  portugais, neerlandais), plusieurs a la fois pour un document mixte. Le francais est livre avec l'appli ; les autres
  sont telechargees une seule fois (1 a 4 Mo), a la premiere utilisation. Au depart : francais et langue du telephone.

1.8.0
- Signature avec un certificat : l'application ne bloque plus (la lecture du document a signer tournait sans fin).
  « Annuler » reste possible pendant la signature.
- Creer un certificat sur le telephone (Signer > Signature numerique > Creer un certificat) : nom, e-mail,
  organisation, duree, mot de passe. Il est depose dans le dossier PhilPDF synchronise : vos postes Windows le
  reprennent (PhilPDF Windows 0.9.53 ou plus).
- Certificats : « Ranger » pour les mettre dans l'ordre voulu (fleches) ou en retirer un ; un certificat retire
  n'est plus remis par la synchronisation. Deux certificats du meme nom se distinguent (e-mail ou date).
- Reconnaissance du texte (OCR) des pages scannees, sur le telephone : proposee quand on touche une page sans texte
  avec « Modifier le texte », ou par Plus > Reconnaitre le texte. Le texte est pose invisible sous l'image : on peut
  chercher, copier, et le modifier (les lettres de l'image sont alors effacees sous la ligne).

1.7.3
- Certificats (identites numeriques) crees ou ajoutes dans PhilPDF Windows : repris tout seuls depuis le dossier
  PhilPDF synchronise, sans phrase secrete (il faut PhilPDF Windows 0.9.52 ou plus) ; leur mot de passe reste
  demande a chaque signature. La phrase secrete est aussi essayee sans espace autour et sous ses deux formes d'accents.
- Plantage : sa cause est notee dans le journal (Accueil > Aide > Journal) pour pouvoir le corriger.

1.7.2
- Mots de passe (certificat, phrase secrete, PDF protege, nouveau mot de passe) : un oeil a droite du champ montre
  ou cache ce qui est tape.

1.7.1
- Certificats de signature (identites numeriques) de vos postes : ceux qui ne sont pas encore sur le telephone
  sont montres dans le volet Signer (et pourquoi : a recuperer, ou ranges dans le magasin de Windows) ; la
  phrase secrete peut etre retenue sur le telephone : les certificats ajoutes sous Windows arrivent ensuite tout seuls.

1.7.0
- Regles des champs de formulaire, comme PhilPDF Windows (et compatibles Acrobat : meme JavaScript) :
  type devine d'apres le libelle a la creation (Date, Montant, Quantite, Telephone, Code postal, E-mail,
  N° Secu, IBAN, SIRET, RPPS, Nom en majuscules ; « Signature » devient un champ de signature).
- Appui long sur un champ > « Proprietes » : format (date, heure, nombre, montant, pourcentage, telephone, code
  postal, masque), majuscules, controle (e-mail, N° Secu, IBAN, SIRET, RPPS), valeur automatique (date ou heure au
  toucher), plage permise, calcul (somme, produit, moyenne, min, max, formule, copie, age, ecart en jours,
  date + jours), choix et liste dependante d'un autre champ, afficher d'autres champs selon une case ou une
  valeur, messages d'aide.
- Remplir : ce qui est attendu est dit sous la saisie, clavier adapte (chiffres, e-mail), « Aujourd'hui » /
  « Maintenant » pour les dates ; saisie refusee expliquee (« IBAN incorrect »...) ; montants mis en forme
  (1.234,50 €) ; calculs, listes dependantes et champs affiches mis a jour aussitot.
- Mes tampons : rangez-les comme vous voulez (« Ranger » : fleches, modifier le texte et la categorie, supprimer),
  favoris (etoile) en premier, categories repliables ; un tampon personnalise se garde dans la liste.

1.6.0
- Volet Modifier regroupe : Lire, Modifier le texte, Annoter (surligner, souligner, barrer, note, dessin,
  rectangle, ellipse, fleche), Effacer, Formulaire ; les outils d'un groupe s'affichent sous son bouton.
- Effacer : « Gomme » efface les annotations touchees ou frottees ; « Effacer une zone de la page » retire le
  texte, les images et les traits de la zone tracee (comme la retouche de Windows).
- Formulaire : liste deroulante (choix un par ligne, ou listes toutes pretes : Oui/Non, Madame/Monsieur, mois,
  jours) ; champ de signature vide, a signer ensuite avec un certificat en le touchant. Les champs sont
  montres en bleu clair a l'ecran (comme Acrobat), les champs de signature vides en pointilles orange.
- Signature numerique : choix du certificat dans la fenetre de signature ; un champ de signature touche est signe.
- Signer : tampons, signatures et paraphes de vos postes avec favoris (etoile), categories repliables et
  « Ranger » (changer l'ordre) ; paraphe de vos postes sur toutes les pages ; tampons centres (« VALIDE » seul).

1.5.0
- Signature numerique (volet Signer) : signer avec un certificat (.pfx), reconnue par Acrobat comme sous Windows ;
  on trace le cadre sur la page, on tape le mot de passe du certificat (raison, lieu, image de signature au choix) ;
  horodatage gratuit si Internet ; le PDF signe est enregistre tel quel (meme fichier ou autre nom) puis rouvert.
- Certificats : importer un fichier .pfx / .p12, ou « Recuperer ceux de vos postes » (certificats de PhilPDF Windows,
  lus dans le fichier chiffre des mots de passe partages, avec votre phrase secrete) ; gardes chiffres sur le
  telephone, mot de passe demande a chaque signature.
- Verifier les signatures (Plus, ou a l'ouverture d'un PDF signe) : intacte ou non, modifiee depuis, certificat
  approuve (les votres et ceux approuves sous Windows) ou non.

1.4.0
- Creer un formulaire (volet Modifier) : « Detecter les champs du formulaire » repere les zones a remplir de tout
  le document (pointilles, soulignes, traits, cases, cadres vides), comme PhilPDF Windows ; chaque champ prend le
  nom du texte voisin ; vous decochez, renommez, puis « Creer ». Outils « Champ texte » et « Case a cocher » pour
  dessiner un champ a la main. Appui long sur un champ : le renommer ou le supprimer. Tout s'annule avec « Annuler ».

1.3.1
- Fenetres (modifier le texte, organiser les pages, comptes, aide, signature au doigt) : elles s'arretent
  toujours au-dessus des boutons d'Android et du clavier ; « Appliquer » et les barres d'actions ne passent plus
  dessous. Modifier le texte : le texte defile, les boutons restent fixes en bas.

1.3.0
- Partager : « Envoyer le fichier » (piece jointe, comme avant) ou « Envoyer un lien » : le PDF (avec vos
  modifications) est depose dans PhilPDF/Partages de votre compte de synchronisation (Google Drive, OneDrive,
  Dropbox, Box), un lien en lecture seule est cree et part dans le texte du message ; il est aussi copie.

1.2.3
- Organiser les pages : la barre d'actions s'arrete au-dessus des boutons d'Android (retour, accueil) ;
  « Alleger » et « Mot de passe » ne sont plus caches dessous.

1.2.2
- Apres un enregistrement ou « Alleger », les modifications suivantes (texte, surlignage, soulignement...)
  n'apparaissaient plus : l'ecriture du fichier reorganisait le document ouvert. Il n'est plus touche (une copie
  est nettoyee, allegee et protegee a sa place). Un PDF protege par mot de passe le reste a l'enregistrement.
- Modifier le texte : police d'origine retrouvee quand son nom porte un prefixe (« WWIXJF+SourceSansPro... ») ;
  police de remplacement sans empattement pour les polices « Sans » (plus de Times a la place).
- Journal : une page qui ne peut pas s'afficher entierement y est notee.

1.2.1
- Modifier le texte : polices « Type3 » decoupees en morceaux (factures faites depuis un navigateur ou un site) :
  la police d'origine est gardee, en reprenant chaque lettre dans le morceau qui la contient (plus de passage
  en Helvetica) ; le gras reste du gras.
- « Alleger » remplace « Compresser » : comme PhilPDF Windows, photos et scans trop fins ramenes a la resolution
  choisie (qualite ecran, impression, tres leger pour l'e-mail, ou sans toucher aux images), taille avant et apres
  annoncee ; le texte et les images noir et blanc ne sont pas touches. « Annuler » remet tout.
- Barre du bas : « Commenter » devient « Modifier » (plus court, jamais coupe).

1.2.0
- Organiser les pages (volet Pages, ou Plus) : vignettes en grille ; toucher choisit une page, appui long puis
  glisser la deplace (avec toutes les pages choisies). Pivoter a gauche ou a droite, supprimer (avec confirmation),
  extraire dans un nouveau PDF, inserer une page blanche, ajouter les pages d'un autre PDF, compresser (sans perte,
  taille avant et apres annoncee), proteger par un mot de passe (AES 256) ou le retirer. Tout s'annule avec « Annuler ».

1.1.3
- Prete pour Google Play : vise Android 16 ; la version installee depuis Google Play est mise a jour par
  Google Play (elle ne cherche plus de nouvelle version sur GitHub). L'APK de GitHub continue de le faire.

1.1.2
- Modifier le texte : polices sans table de caracteres classique (OCR-B des releves bancaires, polices
  decrites par noms de lettres) reconnues : la police d'origine est gardee au lieu d'une police de
  remplacement ; une autre police de la page n'est plus jamais prise a sa place.

1.1.1
- Modifier le texte : la police d'origine est mieux reconnue (Helvetica et Helvetica-Bold ne sont plus
  confondues) ; polices standard sans table : seulement les lettres sures, sinon police de remplacement.

1.1.0
- Modifier le texte de la page (Commenter > « Modifier le texte », puis toucher une ligne) :
  seules les lettres sont remplacees (fond, cadres, traits et images restent, aucun rectangle blanc),
  avec la police d'origine du PDF quand elle a toutes les lettres tapees ; sinon la police standard
  la plus proche, annoncee avant d'appliquer. Taille, gras, italique, couleur, aligner a droite
  (montants, dates). « Annuler » defait la modification.

1.0.2
- Appui long sur une signature, un paraphe ou un tampon deja pose : « Deplacer » (le faire glisser,
  puis « Ici »), « - » et « + » pour la taille, « Changer » (en mettre un autre a sa place, meme endroit,
  meme largeur). Titre « Signature ou tampon » ; plus de couleur proposee pour une image.

1.0.1
- Ecran « Synchronisation avec vos postes » simplifie : un seul emplacement (celui de PhilPDF Windows),
  « Changer d'emplacement », « Deconnecter ». Les PDF s'ouvrent et s'enregistrent par le gestionnaire
  de fichiers d'Android (« Ouvrir un fichier », « Autre nom... »), qui voit deja tous vos comptes.
- Signer : la signature ou le tampon pose apparait tout de suite (il n'apparaissait qu'a l'action suivante).
- Signer : boutons « - » et « + » pour choisir la taille avant « Poser ici ».
- Signatures et tampons de vos postes : fond blanc rendu transparent (le texte de la page reste visible) ;
  touchez « Recuperer » une fois pour refaire ceux deja recuperes.

1.0.0
- Numero de version propre a Android (les versions 0.9.35 a 0.9.42 sont les premieres versions Android).
- Journal sur le telephone (Accueil > Aide > Journal) : connexions aux comptes, synchronisation,
  mises a jour proposees, erreurs ; bouton « Partager » pour l'envoyer. Jetons et codes masques.
- Nouveautes (ce fichier) consultables dans l'application.
- « Ouvrir un fichier » garde aussi le droit d'ecriture : « Meme fichier » fonctionne encore
  plusieurs jours apres sur un PDF du Drive ou d'un autre compte.

0.9.42
- Plusieurs comptes : Google Drive, OneDrive, Dropbox, Box ; puces sur l'Accueil pour parcourir
  leurs dossiers et ouvrir leurs PDF ; « Meme fichier » renvoie le PDF a sa place sur le compte.
- Un compte au choix sert a la synchronisation avec vos postes PhilPDF (autres postes,
  signatures et tampons) ; « Synchroniser avec ce compte », « Retirer ».
- Connexion par le navigateur fiabilisee : PhilPDF reste eveille (notification), termine la
  connexion une fois revenu, bouton « Revenir a PhilPDF » (plus de redirection automatique).

0.9.41
- Compte de synchronisation au choix : Google Drive du telephone, OneDrive, Dropbox, Box.

0.9.40
- Signer : apercu a faire glisser avant de poser une signature ou un tampon (« Poser ici » / « Annuler »).
- Tampons : choix « Heure » seule ; boutons « + date », « + heure », « + date et heure » dans votre texte.

0.9.39
- Rond du compte en haut a droite de l'Accueil ; lecture du dossier PhilPDF de vos postes ;
  recuperation des signatures et tampons de PhilPDF Windows (Signer > De vos postes).
- Barre du bas : les libelles rapetissent au lieu d'etre coupes (grands caracteres du telephone).

0.9.38
- Tampons : texte et cadre de la couleur choisie, fond transparent ; dates et heures pretes.
- Appui long : type de l'annotation en titre, « Supprimer » en haut, « Changer en ».
- « Annoter » devient « Commenter ».

0.9.37
- Remplir et signer : champs de formulaire, signature et paraphe dessines au doigt, tampons.

0.9.36
- Commenter : surligner, souligner, barrer, notes, dessin, formes, gomme ; annuler / retablir ;
  enregistrer dans le meme fichier ou sous un autre nom.

0.9.35
- Premiere version Android : lecture, recherche, signets, commentaires, partage, impression,
  disposition tablette (volets) et telephone (barre du bas, tiroirs).


WINDOWS ET LINUX
----------------

0.9.151
- Reconnaissance du texte (OCR) : sur un scan posé avec une marge (image un peu plus petite que la page, décalée
  de quelques points), les mots lus étaient placés comme si l'image commençait au coin de la page. Les cases de
  texte se décalaient de plus en plus vers le bas et la droite, et un mot pouvait être pris pour son voisin (le nom
  d'une paire de lunettes, par exemple). L'image d'origine n'est maintenant utilisée telle quelle que si elle
  recouvre exactement la page ; sinon la page est rendue telle qu'on la voit, et chaque mot tombe à sa place.
- Petits écrans : la colonne d'icônes du volet replié défile elle aussi (avec beaucoup d'outils épinglés, elle
  imposait sa hauteur à la fenêtre), et la fenêtre ne dépasse plus jamais l'écran : son bas ne passe plus sous la
  barre des tâches, la dernière page reste accessible.

0.9.150
- Photos d'un PDF numérisé (suite) : le scan est aussi reconnu quand il ne couvre qu'une partie de la page (il
  porte alors presque tout le texte lu par l'OCR) ; avant, la page entière repartait comme une seule image. Les
  grands titres (« 02. LUNETTES LOUPES ») et les bandeaux de couleur (« Optique ») ne sont plus pris pour des
  photos, et chaque photo prend le nom écrit juste au-dessus plutôt que l'en-tête du tableau.

0.9.149
- Résumé, fiche ou mise en page par l'IA d'un PDF numérisé (catalogue, prospectus : une seule grande image par
  page, texte reconnu par l'OCR) : les photos sont maintenant trouvées une par une dans l'image (chaque paire de
  lunettes avec son étui, par exemple) et nommées d'après le titre juste au-dessus (« GIO », « CHRIS »…). La fiche
  reprend chaque photo seule, et non plus la page entière. Le texte et les filets des tableaux ne sont pas pris pour
  des photos ; sans OCR, rien ne change.

0.9.148
- Petits écrans : le volet de droite défile sur toutes ses pages (Format en mode Modifier, outils, bibliothèque,
  retouche d'image), et sa hauteur est recalculée à chaque changement. Avant, la page Format ne défilait pas et
  imposait sa hauteur : la fenêtre agrandie dépassait l'écran, les derniers boutons restaient cachés, et il fallait
  réduire puis réagrandir la fenêtre.

0.9.147
- Retirer un filigrane texte (« DUPLICATA », « COPIE »… en grand et en diagonale) : tout le texte de la page
  disparaissait avec lui. Le cadre d'un grand texte en diagonale couvre presque toute la page, et c'est ce cadre
  qui était effacé. Le filigrane est maintenant effacé lettre par lettre, au milieu de chaque lettre, sans
  toucher au reste du texte ; si une lettre d'un autre texte devait quand même partir, PhilPDF le dit.
- Les mentions légales écrites à la verticale dans la marge ne sont plus proposées comme filigrane ; le plus
  gros texte penché est proposé en premier.

0.9.146
- Modifier un texte : les lettres accentuées (à, é, ç, ê…) tapées disparaissaient une fois le texte posé, sur
  les PDF déjà enregistrés par PhilPDF (ou faits avec PyMuPDF). À l'enregistrement, la police est réduite aux
  seules lettres utilisées, mais sa table annonce encore toutes les autres : PhilPDF croyait pouvoir écrire « à »
  avec elle, et la lettre restait invisible. Il vérifie maintenant que chaque lettre est vraiment dessinée dans la
  police, et prend sinon la même police installée sur le poste.
- Dans la foulée : un mot ou une lettre ajoutés sur une ligne ne coupent plus le paragraphe en morceaux à la
  modification suivante, et une deuxième modification n'écrase plus la police ajoutée par la première.
- Moteur PDF : PyMuPDF 2.3.

0.9.144
- Mise à jour : chaque mise à jour laissait dans le dossier temporaire de Windows le nouveau PhilPDF décompressé
  (plus de 600 Mo) et le paquet téléchargé. Ils sont maintenant effacés dès la copie faite. Au lancement, PhilPDF
  efface aussi les restes des mises à jour précédentes, et ses propres dossiers temporaires de plus de 3 jours
  (envois, numérisations, partages). Les dossiers des autres logiciels ne sont jamais touchés.

0.9.143
- La taille, la place et l'état (agrandie ou non) de la fenêtre sont gardés d'une fois sur l'autre, sur chaque
  poste (pas synchronisés : les écrans diffèrent d'un poste à l'autre).
- Barre d'outils : au lancement, elle se croyait sur une ligne et gardait les noms sous les icônes, puis passait
  sur deux lignes ; il fallait retoucher la fenêtre pour qu'elle se remette en place. Elle est maintenant mesurée
  comme elle est disposée : les noms seulement si tout tient sur une ligne, sinon les icônes seules.
- Retouche d'image : pour choisir une zone (baguette magique, entourer à la main, tracer un rectangle), le curseur
  est un crayon au-dessus de l'image, et non plus les flèches de déplacement, trompeuses.

0.9.142
- Retouche avec l'IA : bouton « Image de référence… ». On joint une image (fichier, ou celle du presse-papiers)
  qui montre l'objet à reproduire, à dupliquer, dans la photo : Gemini le recopie à l'identique (forme, couleurs,
  détails, style) au lieu d'en inventer un nouveau à chaque demande. On dit où dans la consigne ou dans les zones ;
  une zone sans consigne reçoit « place l'objet montré par l'image de référence ». Vignette et bouton « Retirer ».

0.9.141
- Retouche avec l'IA, comparaison : le résultat s'affiche sans les zones par-dessus (elles cachaient ce que l'IA
  avait posé). « Voir l'original » montre l'original tant qu'on appuie, puis revient au résultat ; en « Côte à
  côte », l'original (avec ses zones) est à gauche et le résultat à droite, sans mélange d'images.
- Zones : la consigne demande que ce qui est placé soit centré dans le cadre et l'occupe sur presque toute sa
  hauteur (sauf consigne contraire). Si l'IA pose quand même quelque chose à côté de la zone, PhilPDF le dit :
  cette partie est écartée par « Ne rien changer hors des zones » et le résultat peut être incomplet.

0.9.140
- Retouche avec l'IA, zones entourées : on envoie à Gemini, comme on le ferait à la main, l'image sans cadres et la
  même avec les cadres numérotés, et pour chaque cadre « sur l'image sans cadres, à l'endroit exact du cadre ».
  Il place ainsi les choses au bon endroit, et peut reprendre un élément visible ailleurs dans l'image.
- Nouvelle case « Ne rien changer hors des zones » (cochée) : le résultat n'est gardé que dans les zones, le reste
  reste l'original au pixel près. La décocher pour déplacer un objet (il disparaît alors de sa place d'origine).
- IA d'image : PhilPDF prend le modèle Gemini le plus récent proposé par la clef (Nano Banana 2.1, Gemini 3.1
  Flash Image, Gemini 3 Pro Image…) ; les nouveaux noms n'étaient pas reconnus et l'ancien modèle passait avant.

0.9.139
- Retouche avec l'IA, zones entourées : pour chaque zone, Gemini reçoit aussi la photo entière. Une consigne qui
  reprend un élément de l'image (« mets ici le même lutin que sur la machine ») fonctionne donc, même si cet
  élément est loin de la zone. Le résultat n'est toujours recollé que dans le contour tracé ; si Gemini renvoie
  la photo entière au lieu du morceau, le morceau y est repris au bon endroit.

0.9.138
- Retouche avec l'IA (Gemini) : « Garder le résultat » pose maintenant le résultat dans l'image du PDF (Ctrl+Z
  remet l'original). Avant, il restait dans un aperçu qui affichait… l'original, et l'on croyait le résultat perdu.
- Retouche d'image : après une première retouche, les suivantes (IA comprise) modifiaient parfois une copie
  invisible de l'image, et la page gardait l'original. Corrigé : c'est toujours l'image affichée qui change.
- Retouche avec l'IA, zones entourées : chaque zone part seule chez Gemini, découpée avec un peu d'image autour,
  et le résultat n'est recollé qu'à l'intérieur du contour tracé (bord adouci). Ce qu'on demande d'ajouter dans
  une zone (« un lutin ici ») tombe donc dans la zone, et le reste de l'image ne bouge plus d'un pixel. Une zone
  après l'autre, le suivi montre où on en est.

0.9.137
- Effacer une zone de la page : la barre « Modifier » propose « Remplir : » avec « Couleur du fond (automatique) »
  (par défaut : la zone prend la couleur qui l'entoure, plus de rectangle blanc sur un fond coloré), « Blanc »,
  « Autre couleur… » (fenêtre des couleurs, avec « Choisir une couleur à l'écran » comme pipette) et « Reconstituer
  le fond » (refait à partir des pixels voisins : dégradé, papier jauni, photo, scan). Le choix est gardé sur le
  poste. Même chose sous Android. Ctrl+Z annule.

0.9.136
- Nouvel outil « Effacer une zone de la page », comme sous Android : on trace un rectangle, tout ce qu'il couvre
  (texte, images, dessins) disparaît du fichier et la zone devient blanche, sans pavé noir. Dans Outils (groupe
  Modifier) et dans la barre « Modifier ». Ctrl+Z l'annule. Biffer reste là pour cacher sous un pavé noir.
- Fenêtre étroite : les bandeaux (Biffer, Formulaire, Modifier, Signature, Commentaires, Mesurer, Lecture à voix
  haute) passent sur deux lignes au lieu de couper leurs boutons ; leur texte va à la ligne.

0.9.135
- Outils > Biffer : la description dit maintenant qu'on trace un rectangle sur la zone à effacer (texte, image,
  signature), comme sous Android ; elle ne parlait que de sélectionner un passage.

0.9.134
- Numériser : les choix (scanner, source, mode, résolution, cases) sont gardés d'une fois sur l'autre, sur chaque
  poste.
- Numériser : « Fenêtre de numérisation de Windows » n'est plus proposée quand Windows ne connaît aucun scanner WIA
  sur le poste (elle ne pouvait qu'échouer) ; quand elle l'est, elle s'appelle « (réglages avancés) » et une bulle
  explique ce qu'elle fait.
- Numériser : les erreurs du scanner s'affichent dans une fenêtre lisible, expliquées en clair (aucun scanner WIA,
  scanner occupé ou en veille, chargeur vide, papier coincé, hors ligne, capot ouvert) ; le détail technique reste
  accessible. Une numérisation annulée n'affiche plus d'erreur.

0.9.133
- Modifier le texte, gras ou italique sur une police absente du PC (par exemple DejaVu, fréquente dans les PDF
  fabriqués par des logiciels) : le gras est maintenant appliqué, avec la police équivalente du PC (Verdana pour
  DejaVu Sans), la police du document si elle a toutes les lettres, sinon Arial. Avant, rien ne changeait.
- Une lettre absente de la police choisie (police du document réduite aux lettres qu'il utilise) n'est plus perdue
  (« Pr t » au lieu de « Prêt ») : elle est écrite avec la police d'origine, et un message le signale. Le paragraphe
  n'est plus coupé de travers à la modification suivante.
- Formulaires : l'enregistrement ne demande plus rien quand des champs obligatoires sont vides (comme Acrobat) ; un
  message dans la barre d'état les signale. Une case à cocher non cochée n'est plus comptée comme vide.

0.9.132
- Document créé (assistant et Résumé IA), thème « Fiche pratique » plus vivant : sections sur un fond teinté avec
  un trait de couleur, puces carrées et mots en gras dans la couleur, encadrés bordés, filets assortis. Thème
  « Sobre » : une seule couleur, avec retenue (titres, sous-titres, puces, en-têtes de tableau, encadrés).

- Résumé IA : le PDF du résumé a sa propre ligne encadrée (aperçu, thème, couleur, bouton), visible en entier dans
  la fenêtre.

0.9.131
- Document créé par l'assistant et PDF du Résumé IA : aperçu de la première page à côté des listes « Thème » et
  « Couleur », refait à chaque changement ; un clic (un appui sous Android) montre toutes les pages en grand. Rien
  n'est créé avant « Oui, faire » : on corrige le thème ou la couleur tant que le résultat ne plaît pas.

0.9.130
- Document créé par l'assistant : sous la ligne « Créer le document », deux listes « Thème » (Fiche pratique,
  Sobre, Imprimable noir et blanc) et « Couleur » (couleur du thème, bleu, vert, rouge...), préremplies avec le
  choix de l'assistant, à changer avant « Oui, faire ». Les mêmes listes accompagnent « Créer un PDF de ce
  résumé » dans le Résumé IA. En noir et blanc, la couleur est grisée.

0.9.129
- Rechercher dans un document scanné (image, sans texte) : PhilPDF propose d'abord de reconnaître le texte (OCR),
  puis la recherche reprend sur le texte reconnu. Document en partie scanné : la recherche se fait normalement, les
  pages sans texte sont signalées avec un bouton « Reconnaître le texte ». Un document qui a déjà du texte se
  cherche comme avant.

0.9.128
- Accueil, fichiers ouverts sur un autre poste depuis un Drive : la ligne ne dit plus « retrouvé sur ce poste »
  mais « ouvrable ici depuis Google Drive Phil » (ou « copie déjà sur ce poste ») ; la fiche de droite ne dit plus
  « Introuvable » : elle indique où il est et qu'il sera téléchargé à l'ouverture (aperçu de la copie s'il y en a une).
- Si le même fichier est déjà sur ce poste (Google Drive installé, dossier PhilPDF synchronisé), il s'ouvre par le
  fichier du poste.

0.9.127
- Modifier le texte : un clic dans le fond gris, à côté ou entre les pages, valide le texte en cours, comme un clic
  sur la page (avant, rien ne se passait et l'on croyait le logiciel bloqué).
- Pendant la mise en place d'un paragraphe modifié : sablier et message « Mise en place du texte modifié... » ; si
  elle dépasse une seconde, la durée de chaque étape est notée dans le journal.
- Dans une liste à puces, chaque élément est un paragraphe à part : deux points voisins ne sont plus réécrits
  ensemble (interligne agrandi).

0.9.126
- Assistant, document créé : les mots importants peuvent être surlignés (jaune, vert, bleu, rose, orange).
- Assistant : il résume et classe à nouveau le contenu du document même quand celui-ci ne le présente pas ainsi
  (entretien par semaine, mois, année) ; un rythme que la notice ne précise pas est signalé comme suggestion.

0.9.125
- Un PDF reconnu par PhilPDF Android (OCR) faisait afficher par Acrobat « La police PhilOCR-Helvetica contient un
  /BBox erroné » : la police est complétée à l'ouverture dans PhilPDF (enregistrer pour garder la correction).

0.9.124
- Assistant, « Créer un document » : le PDF créé est une vraie fiche, claire et en couleur. Il a un bandeau de
  titre, des titres numérotés en pastille, des tableaux zébrés et des encadrés « Astuce » (vert), « Attention »
  (orange) et « A retenir ». Trois thèmes : Fiche pratique (par défaut), Sobre, Imprimable noir et blanc ; une
  couleur d'accent au choix (« en bleu »).
- Les images du document sont reprises : l'assistant choisit les illustrations utiles (photo de l'appareil, étapes
  de nettoyage...), entourées en pointillés violets dans l'aperçu avant « Oui » ; plusieurs étapes côte à côte.
- « Sur une page » : le texte est réduit puis passe sur deux colonnes jusqu'à ce que tout tienne.
- Corrigé : le titre n'apparaît plus deux fois, les fonds gris des tableaux ne se répètent plus en fantôme sur
  les pages suivantes, les colonnes vides sont retirées et un tableau trop long est coupé avec son en-tête répété.
- Résumé IA : nouveau bouton « Créer un PDF de ce résumé », même mise en page.

0.9.123
- Reconnaissance du texte (OCR) : l'enregistrement avance page par page (« Enregistrement : page 5 sur 21... ») et
  « Arrêter » est entendu à chaque page ; la durée de chaque étape est notée dans le journal de la tâche.
- L'allègement des polices n'est plus lancé sur un document qui garde ses pages d'origine (manuel, notice) : il
  pouvait bloquer l'enregistrement de longues minutes, pour un gain négligeable.
- Assistant : les étapes affichent correctement les apostrophes (« l'outil » au lieu de « l&#x27;outil ») ;
  après « Ouvrir l'outil », l'assistant revient au premier plan, inutile de le rouvrir.

0.9.122
- « Enregistrer vers un emplacement » s'ouvre toujours sur le compte préféré (★, Préférences › Comptes), même pour
  un document ouvert depuis un autre compte ; sans préféré, sur le compte d'où vient le document.
- Fichier : « Envoyer une copie sur le compte préféré... », à côté de l'e-mail et du lien (une copie dans le dossier
  choisi, sans lien public ; le document garde son emplacement).
- Rappel : le partage par lien reste toujours sur le Drive de synchronisation, pour que tous vos appareils voient et
  puissent couper tous vos liens.

0.9.121
- Assistant : nouvelles actions. « Mettre en forme » change les lettres elles-mêmes (couleur du texte, gras,
  italique) en gardant la police d'origine : « mets VESTA'S IMMOBILIER en rouge et en gras » (avant, le rouge ne
  pouvait être qu'un surlignage). Aussi : rendre un texte cliquable (site, adresse de courriel, page du document),
  écrire un texte près d'un autre (« écris Reçu le 02/12 sous la date »), ajouter un signet.

0.9.120
- Assistant : les recettes sont partagées avec tous vos postes et vos téléphones Android (fichier assistant/recettes.json
  du dossier PhilPDF synchronisé). Une recette créée ou supprimée sur un appareil l'est partout ; pour un même nom,
  la version la plus récente gagne.

0.9.119
- L'Assistant PhilPDF a sa propre icône (bulle de conversation avec une étincelle), différente de celle de
  « Résumer avec l'IA » : on ne les confond plus dans la barre d'outils.

0.9.118
- Assistant PhilPDF (Aide › Demander à l'assistant, F2, outil, ou « Demander à l'assistant » dans le cadre Assistant IA
  du volet de droite) : vous dites ce que vous voulez faire, avec vos mots, à l'IA qui reçoit le mode d'emploi de
  PhilPDF (les vrais menus de la fenêtre et les outils) et le texte du document.
  - Pour une question (« comment changer la couleur du surlignage ? ») : la réponse, puis les étapes ; « Montre-moi »
    ouvre le vrai menu et surligne la ligne, « Ouvrir l'outil » lance l'outil. Un menu inventé n'est jamais montré.
  - Pour une demande (« surligne en vert le paragraphe qui contient gestion », « remplace X par Y », « biffe les
    IBAN ») : l'assistant propose des actions choisies dans la liste de ce que PhilPDF sait faire, encadre en
    pointillés violets ce qu'elles toucheront, et rien ne change avant « Oui, faire » ; chaque action se décoche ;
    un seul Ctrl+Z annule tout.
  - Relevé de montants (loyers, honoraires, assurances, travaux... par immeuble, par locataire) : l'IA relève les
    montants, PhilPDF vérifie chacun dans la page et fait lui-même les additions ; un montant introuvable dans le
    document est écarté des totaux et signalé.
  - Créer un document : la synthèse (texte de l'IA, tableau du relevé et totaux de PhilPDF) devient un nouveau PDF
    A4, paragraphes justifiés, ouvert dans un nouvel onglet.
  - Recettes : une demande qui revient (compte rendu trimestriel...) s'enregistre et se relance d'un clic ; elle
    suit vos réglages sur vos postes.
  - Ce que PhilPDF ne sait pas faire est dit clairement, avec « Proposer cette idée au développeur... » (page GitHub
    pré-remplie, que vous relisez et envoyez vous-même).

0.9.117
- IA : pour une longue réponse (résumé détaillé jusqu'à 16 000 jetons), PhilPDF attend jusqu'à 6 minutes et 40
  secondes au lieu de 3 minutes avant d'abandonner.

0.9.116
- Résumé par l'IA avec une consigne détaillée (par exemple un relevé de gérance résumé immeuble par immeuble) : la
  réponse n'est plus perdue avec « Réponse de l'IA illisible ». L'IA dispose de quatre fois plus de place pour
  répondre ; si elle est quand même coupée, PhilPDF garde ce qui est arrivé et le signale en tête du résumé ; si elle
  n'a pas la forme attendue, elle est montrée telle quelle. Le format de réponse est rappelé après votre consigne.

0.9.115
- Rechercher et biffer (outil, ou bouton « Rechercher et marquer... » du bandeau Biffer) : trouve dans tout le
  document un mot ou une phrase, et les données personnelles cochées (courriels, téléphones, IBAN et cartes bancaires
  vérifiés par leur clef de contrôle, n° de sécurité sociale, dates). Vous cochez ce qui doit disparaître
  (double-clic : le voir sur la page), puis « Appliquer le biffage » l'efface pour de vrai.
- Supprimer les informations masquées (Fichier, ou outil) : montre ce que le fichier transporte sans qu'on le voie
  (propriétés : auteur, logiciel, dates ; pièces jointes ; scripts ; commentaires ; texte invisible ; données privées
  d'Illustrator ou Photoshop ; vignettes ; liens et signets en option) et retire ce que vous cochez. Le texte
  invisible d'un scan (texte reconnu par OCR) est décoché d'office.
- Lire à voix haute (Affichage, Ctrl+Maj+Y, outil, ou clic droit : « Lire à voix haute à partir d'ici », ou sur un
  texte sélectionné) : PhilPDF lit le document paragraphe par paragraphe avec la voix de Windows (Linux :
  speech-dispatcher ou espeak) et encadre le paragraphe lu ; précédent, pause, suivant, vitesse, choix de la voix.
  Tout reste sur l'ordinateur.

0.9.114
- Clic droit sur un texte sélectionné : « Créer un lien... » met un lien sur ce texte (une zone par ligne), vers un
  site Internet, une adresse de courriel ou une page du document. Une adresse sélectionnée (site ou courriel) est
  proposée d'emblée. Le choix « adresse de courriel » existe aussi pour le lien tracé à la main (outil Lien).

0.9.113
- Correction : tourner un objet (tampon, image, dessin) avec sa poignée ronde affichait une erreur (« KeyError:
  'debut' ») au premier mouvement de la souris. Un essai automatique tourne maintenant un tampon à la souris.

0.9.112
- Modifier le texte : la pastille du bouton Couleur a un liseré gris (une pastille blanche se voyait mal) ; une lettre
  mise en blanc sur fond blanc (ou en noir sur le fond sombre d'un texte blanc) reçoit un fond contraire dans la zone de
  saisie, pour rester lisible. Rien ne change dans le PDF.

0.9.111
- Modifier le texte : le bouton Couleur colore seulement le texte selectionne pour tout texte, plus seulement pour un
  texte reconnu (avant, un texte ordinaire, ou un texte reconnu deja modifie une fois, prenait la couleur en entier).
  Chaque lettre garde sa couleur d'origine ; sans selection, la couleur va a tout le paragraphe.
- Correction : un message d'erreur (« Internal C++ object already deleted ») pouvait apparaitre en faisant defiler la
  page juste apres avoir valide une modification de texte.

0.9.110
- Modifier un texte reconnu (scan, texte dessine) : chaque mot garde sa couleur, lue sur l'image (titre rouge,
  sous-titre bleu, mot de couleur dans une phrase). La zone de modification montre ces couleurs au lieu de tout
  afficher en noir ; le bouton Couleur colore le texte selectionne, ou tout le paragraphe s'il n'y a pas de selection.

0.9.109
- Correction de la 0.9.108 : « Modifier le texte » n'ouvrait plus la zone de modification d'un paragraphe.

0.9.108
- Reconnaitre le texte : un formulaire scanne sur lequel des donnees sont deja ecrites en texte (releve de la CAVP,
  facture) n'etait pas lu du tout ; l'en-tete et les libelles de l'image sont maintenant reconnus, la page reste
  telle quelle et les donnees deja en texte ne sont pas doublees. Une page deja reconnue (texte invisible) reste
  passee, sans relecture.
- Correction : un scan avec quelques mots ecrits en texte (moins de 30 caracteres) etait refait a partir de son image
  seule, et ces mots disparaissaient ; ils sont gardes.
- Modifier un texte reconnu : la lecture de la police et du gras est beaucoup plus rapide (environ 10 fois sur un
  titre) ; pendant cette lecture, sablier et message en bas de la fenetre, au lieu d'une fenetre qui semblait figee.

0.9.107
- Reconnaitre le texte (OCR) : une page qui n'est pas un scan (texte dessine en contours de lettres, page de
  bureautique, page mixte) reste exactement telle quelle ; seul le texte invisible s'ajoute (on peut chercher et
  copier). Avant, elle etait refaite en image noir et blanc : lettres crenelees, filets gris devenus noirs.
- Scans : toujours redresses et nettoyes, mais gardes en nuances de gris (lettres lisses, fidele). Le noir et blanc
  pur, tres leger, devient un choix : apercu des deux cote a cote avec la taille du fichier, avant d'enregistrer.
  Le choix peut etre retenu (Preferences > General > Pages scannees reconnues).
- Modifier un texte dessine (PDF imprime par certains pilotes) : PhilPDF explique que ce texte n'est pas ecrit et
  propose de le rendre modifiable. La page est reconnue sans changer d'aspect, puis seul le paragraphe modifie est
  efface (les dessins de ses lettres) et reecrit en vrai texte ; tableaux, filets et autres paragraphes ne bougent pas.
- Texte reconnu (scan ou texte dessine) : le gras est mesure mot par mot (epaisseur des traits) et garde a la
  modification ; la police la plus ressemblante est cherchee aussi parmi celles du PC (Georgia, Cambria, Calibri,
  Segoe UI, Garamond...) et son nom est affiche dans la liste des polices (« Reconnue : ... »), modifiable.
- OCR : un nombre comme « 000 » n'est plus lu comme un mot a l'envers (il coupait la ligne en deux).
- Windows : « Ouvrir avec » affiche PhilPDF (et non PhilPDF.exe), version portable comprise ; l'onglet Details des
  proprietes du fichier est rempli (version, editeur).
- Tableaux vers Excel : avec le nouveau moteur PDF, un tableau sans traits (releve de compte) coupait
  « Operation numero 12 » en trois colonnes ; elles sont recollees.

0.9.106
- Moteur PDF mis a jour (PyMuPDF 2.2), par la veille automatique des moteurs (version non publiee : un essai
  ne passait pas, corrige en 0.9.107).

0.9.105
- Modifier le texte : gras, italique, souligne et barre peuvent ne toucher qu'une partie du paragraphe. Selectionnez
  quelques mots dans la zone, puis G, I, S ou B : seule la selection change ; sans selection, tout le paragraphe
  change, comme avant. Les mots deja en gras ou soulignes s'affichent ainsi dans la zone et le restent.
  Si ce PC n'a pas la version gras ou italique de la police, PhilPDF le dit (une autre police peut etre choisie).

0.9.104
- Accueil : nouvelle rubrique « Partagés par lien » (dossier PhilPDF › Partages de votre Drive de synchronisation).
  Double-clic : ouvrir (copie de travail, « Enregistrer » remplace le partage apres avertissement ; si le fichier a
  ete enregistre ailleurs depuis, « Remplacer » ou « Enregistrer sous »). Clic droit : copier le lien, l'envoyer par
  e-mail, arreter le partage, partager a nouveau, supprimer du Drive. Partages de plus de 90 jours signales, liste
  montree avant suppression. « Voir aussi les partages de vos autres comptes » ouvre leur dossier Partages.
- Fichier › Partager par lien (Google Drive)... : comme sur Android, le lien est copie et peut partir dans un e-mail.
- Le dossier Partages n'est plus recopie par la synchronisation (la copie deja faite est retiree) : plus de
  « mise a jour » proposee pour un PDF partage depuis le telephone.
- « Sur vos autres postes » montre aussi les fichiers ouverts sur vos telephones depuis un Drive, et les rouvre
  directement sur le Drive ; compte non relie sur ce poste : ligne grisee, un clic propose de le relier.
- Synchronisation plus legere : la liste des fichiers ouverts n'est plus renvoyee chaque minute quand rien ne change,
  ni les mots de passe a chaque demarrage.

0.9.103
- Menu Aide : « PhilPDF sur Android (Google Play)... » ouvre la page Google Play de PhilPDF. « Partager PhilPDF... »
  donne desormais aussi le lien Google Play pour Android.

0.9.102
- Menu Aide : « Partager PhilPDF... » (message tout pret avec le lien, modifiable, a copier ou envoyer par e-mail) et
  « Mettre une etoile a PhilPDF (GitHub) ».

0.9.101
- Ouvrir / Enregistrer vers un emplacement (cloud, NAS, FTP, WebDAV, dossier reseau) : bouton « Nouveau dossier »
  (Ctrl+Maj+N). Le dossier est cree dans le dossier affiche et PhilPDF y entre aussitot.

0.9.100
- Modifier le texte d'un releve (CAVP, banques...) dont la police reunit plusieurs polices en une : les lettres
  ecrites sortaient fausses (« DELAYE » devenait « Sq N74IX7 »). La table de correspondance des lettres, sous une
  forme peu courante, est maintenant bien lue.
- Dans ces polices, un meme chiffre existe a chasse fixe ET proportionnel, maigre ET gras : PhilPDF reprend celui
  du texte d'origine (un montant a chasse fixe le reste, espaces compris).

0.9.99
- Infomaniak kDrive : un refus 403 dit maintenant clairement que l'offre kDrive ne comprend pas WebDAV (kSuite Free,
  kSuite Standard, my kSuite) ; un refus 401 rappelle le mot de passe d'application (validation en deux etapes).

0.9.98
- Scan deja en noir et blanc TRAME (le pilote du scanner fait les gris avec des points ; papier securise
  d'ordonnance, photocopie d'un fond gris) : le fond pointille restait tel quel. La numerisation, « Nettoyer un scan »
  et la reconnaissance du texte le reconnaissent maintenant : les points sont lisses, le fond part au blanc, le texte
  reste net.

0.9.97
- Accueil : le sous-titre « Editeur PDF · editez, signez, allegez en toute liberte » est traduit dans chaque langue.
- Presentation du projet en anglais et en francais (page GitHub, captures d'ecran, fiche Linux et Android) pour le
  faire connaitre.

0.9.96
- Gravatar pour tous les comptes : « Photo du compte » demande la photo au service, sinon a Gravatar (la recherche
  universelle d'avatar d'apres l'adresse e-mail ; seule son empreinte est envoyee), Google Drive, OneDrive, Dropbox et
  Box compris.

0.9.95
- Photo Gravatar pour pCloud, kDrive et WebDAV : Modifier... > Icone > « Photo du compte » reprend la photo liee a
  l'adresse e-mail sur gravatar.com (seule l'empreinte de l'adresse est envoyee, et seulement a votre demande).

0.9.94
- pCloud et kDrive dessines comme les autres Drives (roue de synchro et pastille) ; leur image et leur couleur se
  changent comme pour tout compte (Modifier... > Icone > Image... / Couleur...).

0.9.93
- Infomaniak kDrive tout pret (Preferences > Comptes > Ajouter un compte) : le numero du kDrive (le nombre apres
  « /drive/ » dans son adresse), l'adresse e-mail Infomaniak et le mot de passe (ou un mot de passe d'application avec
  la validation en deux etapes). pCloud reste tout pret de la meme facon.
- Bouton « ★ Prefere pour envois et lecture » : le compte propose d'office pour envoyer, enregistrer, classer et
  ouvrir vos PDF dans le cloud.

0.9.92
- pCloud (Preferences > Comptes > Ajouter un compte > pCloud) : votre adresse e-mail et votre mot de passe pCloud
  (acces WebDAV de pCloud, compris dans ses offres payantes) ; serveur en Europe par defaut, un compte aux Etats-Unis
  est trouve seul ; mot de passe dans le coffre de Windows. Ouvrir, enregistrer, envoyer, classer sur pCloud, et
  pCloud peut etre l'emplacement de synchronisation entre vos postes. Avec la validation en deux etapes de pCloud,
  acceptez l'e-mail « New login attempt » a la premiere connexion.
- Compte prefere : Preferences > Comptes > « ★ Prefere » sur le compte choisi. Il est propose d'office, en tete de
  liste, pour enregistrer, envoyer et classer vos PDF, avant les autres comptes relies (un second clic retire ce
  choix).

0.9.91
- IA : « Signaler ce resultat » dans le resume, l'explication, le formulaire rempli, Renommer et classer et les
  donnees extraites, et l'outil Assistant IA > « Signaler un resultat de l'IA » pour la derniere reponse. Meme
  fonctionnement que sur Android : motif, commentaire, texte montre et modifiable, document jamais envoye.

0.9.90
- Creer un PDF depuis Word : Word est ferme sans jamais enregistrer son modele Normal (Normal.dotm), et le document
  sans rien enregistrer. Un Word reste cache apres une conversion plantee (il verrouillait le modele Normal, d'ou un
  modele recree) est reconnu et ferme proprement. Le Word que vous avez ouvert n'est jamais ferme, et ses reglages
  sont remis comme avant.
- Ouvrir un fichier depuis Drive / NAS : le telechargement ne bloque plus PhilPDF (« Reduire » dans la barre d'etat).
- Rappel : la fenetre de telechargement des mises a jour se reduit depuis la 0.9.89 ; elle apparait donc a partir de
  la mise a jour suivante (le telechargement est fait par la version deja installee).

0.9.89
- Fenetres d'attente qui ne bloquent plus PhilPDF : le telechargement d'une mise a jour, la conversion d'un fichier
  Word / Excel en PDF et l'export en Word se font en arriere-plan ; on continue de travailler. « Reduire » range la
  fenetre dans la barre d'etat (barre de progression + « Afficher ») ; la croix la reduit aussi (rien ne s'arrete en
  cachette). Une fois la mise a jour telechargee, PhilPDF demande avant de se fermer pour l'installer, propose
  d'enregistrer les documents modifies, puis installe.
- Creer un PDF depuis Word : si Office refuse de demarrer (« Echec de l'execution du serveur », Office du Microsoft
  Store ou deja ouvert), PhilPDF se sert de l'Office deja ouvert, sans le fermer. Et sans Office ni LibreOffice,
  PhilPDF met lui-meme en page les fichiers Word (.docx), Excel (.xlsx, .csv) et texte : titres, gras, couleurs,
  listes, tableaux (fonds de cellules, ligne d'en-tete repetee sur chaque page), images, paysage. Il le dit, avec ce
  qui n'est pas repris (en-tetes, pieds de page...).

0.9.88
- Signets : ajouter et modifier dans une vraie fenetre (nom et page), au lieu d'ecrire dans le volet trop etroit ;
  double-clic sur un signet pour le modifier, clic droit > « Renommer / changer de page... ». Le volet de gauche est
  un peu plus large au minimum : « Pages » et « Signets · n » restent lisibles.

0.9.87
- Moteur PDF mis a jour (PyMuPDF 2.1).

0.9.86
- IA : Expliquer simplement (Assistant IA) : courrier administratif, contrat, avis, ordonnance expliques en mots
  simples : de quoi il s'agit, ce qu'on vous demande, avant quand, ce qu'il faut savoir, les mots compliques.
  Meme fenetre que le resume : dates a mettre dans l'agenda ou sur l'Accueil, copier, m'envoyer, note sur la page 1.
- IA : Remplir avec l'IA (Assistant IA) : vous dites ce que l'IA doit savoir (nom, adresse, dates...), elle propose
  une valeur pour chaque champ du formulaire (rien d'invente, jamais la signature), vous cochez et corrigez dans un
  tableau, puis c'est ecrit (Ctrl+Z annule). Ce qui manque pour aller plus loin est indique. Vos informations ne
  sont gardees sur le poste que si vous cochez la case.

0.9.85
- Fichier ouvert depuis un Drive (Google Drive, OneDrive, Dropbox, Box) : son origine est gardee avec les recents
  et passe dans la session ; votre telephone (PhilPDF Android 1.20.0) le voit dans « Sur vos autres postes » et le
  rouvre directement sur le Drive.

0.9.84
- Modifier le texte, paragraphe d'une seule ligne (titre, bandeau, cellule de tableau) : un texte plus long
  s'allonge sur la ligne, dans la place libre (jusqu'au bord du cadre, au texte voisin ou a la marge), et reste
  centre s'il l'etait ; la zone de saisie s'allonge de meme pendant la frappe. Avant, il passait sur une 2e ligne
  hors du bandeau (texte blanc sur fond blanc : perdu, et impossible a reprendre). S'il ne tient vraiment pas, un
  message le dit (Ctrl+Z annule). La poignee de droite garde la largeur choisie a la main.
- Plusieurs lignes dans un cadre : si le texte d'un titre de bandeau ou de cellule ne tient pas sur une ligne, ou si
  vous tapez Entree, toutes les lignes restent DANS le cadre (sur toute sa largeur, centrees si le titre l'etait,
  le bloc centre en hauteur) ; la police est reduite si la hauteur du cadre ne suffit pas (message, jusqu'a 55 %).

0.9.83
- Scanner au pilote 32 bits (ex. Avision AD225WN en reseau) : une fois que le pilote 64 bits a plante a l'ouverture,
  PhilPDF le retient (fichier twain32.json du dossier des donnees) et passe directement par le pilote 32 bits les
  fois suivantes, sans rejouer le plantage.

0.9.82
- Scanners dont le pilote ne marche qu'en 32 bits (scanner reseau relie par le pont du fabricant, ex. Avision
  AD225WN avec « Virtual Scanner Link », ou ancien pilote) : PhilPDF numerise par une petite aide 32 bits livree
  avec lui (dossier twain32). Si le pilote 64 bits plante a l'ouverture, l'aide 32 bits prend le relais
  automatiquement (note au journal) ; les scanners connus du seul pilote 32 bits apparaissent dans la liste
  « (TWAIN 32 bits) ».

0.9.81
- Numeriser avec un scanner TWAIN dont le pilote s'arrete des l'ouverture (scanner eteint, ou scanner reseau pas
  encore relie, ex. Avision : « Virtual Scanner Link ») : message clair qui dit quoi faire, au lieu d'une erreur
  technique ; PhilPDF ne reessaie plus inutilement avec la fenetre du pilote.

0.9.80
- Nom propose par l'IA (apres une numerisation, Renommer et classer, traitement par lot) : « Expediteur - objet -
  date » (ex. « EDF - Facture electricite - 2026-10-12.pdf ») : la date a la fin, un meme document se range dans
  l'ordre chronologique. Traitement par lot : modele de nom par defaut « {nom} {date} ».

0.9.79
- Scanners TWAIN (Avision AD225WN...) : les pages passent par un fichier ecrit par le pilote (transfert « par
  fichier »), au lieu d'une image en memoire qui provoquait une « violation d'acces » avec certains pilotes
  64 bits. Le transfert en memoire reste en secours pour les pilotes qui ne savent pas ecrire de fichier.
- Journal (Aide > Journal) : en cas d'erreur TWAIN, les dernieres etapes echangees avec le pilote et l'endroit
  exact de l'erreur sont notes.

0.9.78
- Envoyer plusieurs fichiers par e-mail, joints au meme message : depuis l'Accueil (fichiers coches, « Envoyer par
  e-mail... ») et depuis le traitement par lot (action « Envoyer par e-mail a la fin » : les fichiers produits ;
  ou bouton « Envoyer par e-mail... »). Memes moyens que pour un document : logiciel de messagerie, votre adresse
  (envoi direct ou brouillon), messagerie web ; version tel quel, allegee, figee ou protegee de chaque fichier (un
  fichier signe part tel quel).
- Redresser la page (lignes et verticales) : aussi dans le menu Affichage, a cote de Pivoter, et dans Organiser
  les pages (bouton « Redresser... » et clic droit sur une page).

0.9.77
- Traitement par lot, Renommer : nom « Proposé par l'IA : date, expediteur, objet » et tri en sous-dossiers par
  expediteur, par type ou par annee. « Proposer les noms avec l'IA... » remplit la colonne « Sera enregistre sous »
  avant de lancer : vous corrigez un nom d'un double-clic. Un seul accord pour tout le lot ; les fichiers aux
  donnees sensibles sont nommes et peuvent etre laisses de cote ; pour un scan sans texte, seule l'image de la
  premiere page est envoyee. Arreter garde les noms deja proposes.
- Accueil : une case a cocher sur chaque fichier recent (comme Adobe). Des qu'un fichier est coche, une barre
  propose la meme commande pour tous : Ouvrir, Combiner, Renommer et classer avec l'IA, Traitement par lot,
  Imprimer, Envoyer une copie (Drive, NAS, FTP), Retirer de la liste, Tout cocher / Tout decocher. Un clic sur le
  nom ouvre toujours le fichier.

0.9.76
- Allemand, espagnol et italien complets : les 706 textes qui restaient en francais sont traduits (PDF/A,
  commentaires, cote a cote, e-mail, imprimante PhilPDF, formulaires, Excel, Mesure, Fractionner, Parapher,
  traitement par lot, IA, signets, synchronisation...). La fabrication echoue desormais si un texte manque dans
  une langue.

0.9.75
- Numeriser (scanner ou photos) : case « Proposer un nom avec l'IA ». A la fin, l'IA lit le texte reconnu (ou, apres
  votre accord, l'image de la premiere page) et propose un nom : date, expediteur, objet. « Enregistrer sous ce
  nom... », « Garder ce nom pour l'onglet » ou « Annuler ».
- Fichier > Envoyer une copie vers un emplacement (NAS, FTP, Drive)... : choisir le compte et le dossier precis ;
  PhilPDF retient le dernier choix et demande avant de remplacer un fichier du meme nom.
- Longues taches : fenetre d'avancement avec « Arreter » (elle n'apparait que si la tache dure) pour les
  telechargements et envois, la synchronisation, la recherche d'un fichier d'un autre poste, la connexion aux
  emplacements, l'imprimante PhilPDF, l'orthographe, la piece jointe d'un e-mail, Excel, Archiver, Fractionner et
  les photos. Pour une lecture (lister, tester, chercher), « Arreter » rend la main tout de suite ; une ecriture va
  au bout de ce qu'elle a commence, rien ne continue en cachette.
- Textes coupes : un essai ouvre chaque outil et chaque menu, en francais, anglais, allemand, espagnol et italien,
  a la taille d'ouverture puis reduite ; toute fenetre ou un texte ne tient pas fait echouer la fabrication.
  Corriges : Alleger (cases dont le texte passe a la ligne), Redresser, Nettoyer un scan, Creer un PDF.
- Mes signatures sans signature enregistree : fermer la fenetre « Gerer » la rouvrait sans fin.

0.9.74
- Scanners TWAIN (Avision...) : gestionnaire ouvert une seule fois, avec la fenetre de PhilPDF ; le rouvrir faisait
  planter le pilote (« access violation », puis « ConditionCode = 0 »). Erreur notee au journal.

0.9.73
- Partout ou l'on insere des pages, un document numerise peut etre choisi (scanner ou photos) : Organiser les pages
  (« Inserer un scan... »), clic droit sur des pages (inserer apres, remplacer), Combiner (« Numeriser... »).
- Organiser : « Inserer un fichier... » insere apres les pages choisies (il inserait toujours au debut).
- Redresser : boutons -1 / -0,1 / +0,1 / +1 a la largeur de leur texte.

0.9.72
- Scanners USB sans WIA (Avision, Fujitsu, Plustek...) : pilotes TWAIN 64 bits listes et utilises (reglages directs,
  ou fenetre du pilote du fabricant) ; chaque source notee au journal, avec la raison si rien n'est visible.
- Scanner reseau trouve : choisi d'office. Fenetre de numerisation de Windows sans scanner WIA : message clair.
- Redresser : « Lignes » (rotation) et « Verticales » (bords et colonnes qui penchent), mesures par « Auto ».

0.9.71
- Outils > Redresser une page, clic droit sur la page > Redresser la page..., et en mode Modifier, clic droit sur une
  image > Redresser l'image. Bandes noires collees au bord effacees au nettoyage.

0.9.70
- Deplacer un texte pose sur un autre (texte ajoute sur des pointilles) : c'est bien lui qui bouge, seules ses
  lettres sont effacees, les lettres voisines perdues sont reecrites a l'identique.
- Double-clic sur une petite etiquette (« Mme », « M. ») : elle s'ouvre seule ; une ligne courte au-dessus d'une plus
  longue n'est plus collee au paragraphe du dessous.
- Ajouter du texte : un clic ailleurs valide comme Ctrl+Entree, sans poser un nouveau champ.

0.9.69
- Nettoyage des scans : bords noirs et traits du bord effaces, taches et grain isoles retires (le point du i et les
  accents restent), inclinaison mesuree sans les bords ; applique a la numerisation et a la reconnaissance du texte.
- Outils > Nettoyer un scan : avant / apres page par page, redresser, bords, taches, contraste ; Ctrl+Z revient.
- Scanners : un appareil WIA illisible ne cache plus les autres (Windows 11) ; scanners reseau sans pilote (eSCL /
  AirScan) trouves et utilises directement.
- Glisser des fichiers sur la fenetre : « Deposer ici pour ouvrir ».
- Accueil : reglage a part pour ses boutons (clic droit : automatique, icone et nom, icone).

0.9.68
- Numeriser depuis des photos : modele Magnificence IA (meme consigne qu'Android).
- Lecture fluide : Traduire (page par page, le PDF n'est pas modifie).

0.9.67
- Numeriser depuis des photos : apres le recadrage, les lignes de texte sont remises a l'horizontale (comme sur
  Android).

0.9.66
- Accueil : bouton « Numeriser... » (depuis des photos de documents, ou depuis le scanner).
- Numeriser depuis le scanner : apres chaque passage, « Numeriser la suite » met la feuille suivante a la suite dans
  le meme PDF (utile avec la vitre, une feuille a la fois) ; « Terminer » ouvre le document.
- Outils, recherche : sans tenir compte des majuscules ni des accents (« numeriser » trouve « Numeriser »), et une
  faute de frappe est corrigee (« numerser » : « Resultats pour numeriser », un clic applique le mot).

0.9.65
- Combiner des fichiers : bouton « Page vierge » pour intercaler une page blanche (comme sur Android) ; un fichier
  illisible ou protege par un mot de passe est laisse de cote et nomme, au lieu d'arreter tout.

0.9.64
- Numeriser depuis des photos de documents (Fichier > Creer un PDF, comme sur PhilPDF Android) : les bords de la
  feuille sont reperes seuls (quatre coins a faire glisser pour corriger), la page est redressee, puis amelioree
  selon le modele : Noir et blanc (texte net, tres leger), Couleur (fond eclairci, ombres retirees), Pour e-mail
  (allege au maximum), Photo (sans retouche). Plusieurs photos a la suite, a ranger en glissant, tourner ou retirer ;
  apercu du resultat. Le texte est reconnu aussitot (OCR), le document s'ouvre, pret a enregistrer.
- Lecture fluide (Affichage > Lecture fluide, comme sur Android) : le texte du document remis en colonne, avec ses
  titres, ses paragraphes recousus (mots coupes recolles), le gras, l'italique et les images ; numeros de page et
  titres courants laisses de cote. Taille du texte, fond clair, sepia ou sombre, justifie ou non, police avec ou
  sans empattements (reglages gardes). Cliquer « Page n » ramene a cette page. Le PDF n'est pas modifie.

0.9.63
- Modifier le texte et les images : les petites images posees sur un fond de page (image pleine page, comme dans les
  rapports d'expertise avec photos) se choisissent enfin ; avant, le clic prenait toujours le fond. Quand plusieurs
  images se superposent, c'est la plus petite (celle que l'on vise) qui est choisie.
- Curseur : une main sur un objet que l'on peut choisir (texte, image, dessin), les quatre fleches sur l'objet deja
  choisi, que l'on peut deplacer.

0.9.62
- Dessins vectoriels : deplacer, agrandir, tourner, retourner ou supprimer un dessin garde ses degrades, ses motifs
  (quadrillages, trames) et ses transparences. PhilPDF deplace le dessin tel qu'il est ecrit dans le PDF au lieu de le
  redessiner ; il reste a sa place dans l'empilement (le texte pose dessus reste visible). Si le dessin n'est pas
  ecrit en morceaux separables, ou s'il sortirait de la zone ou le PDF le decoupe, l'ancienne methode prend le relais.
- Un degrade seul (sans contour) se choisit maintenant comme un dessin.
- Les boutons et champs de formulaire ne sont plus pris pour des dessins de la page.

0.9.61
- Retouche d'image : « Effacer » sur une grande zone (le fond blanc d'un scan choisi a la baguette magique) faisait
  planter PhilPDF ou noircissait toute l'image. La zone prend maintenant sa couleur dominante, en un instant ; les
  petites zones (une tache, un mot) sont reconstituees seulement autour d'elles, bien plus vite.
- Volet de retouche plus clair : rubrique « L'IMAGE » (tourner a gauche ou a droite, miroir, Recadrer..., Remplacer...,
  Enregistrer...) puis « RETOUCHE ». « Recadrer... » : un premier clic prepare le rectangle, on trace la partie a
  garder, un second clic recadre. Plus aucun bouton tronque (verifie par les essais automatiques).
- IA : une consigne tapee (resume, consigne libre d'un paragraphe) n'est plus gardee d'office : cochez « Garder cette
  consigne dans la liste » pour la retrouver. Les consignes deja gardees se suppriment (bouton « Supprimer »), y
  compris celles de la consigne libre ; « Mes styles » de la retouche d'image par l'IA ont un bouton « Supprimer ce
  style ».

0.9.60
- Ouvrir ou enregistrer sur un emplacement (NAS, FTP, WebDAV, Google Drive, OneDrive, Dropbox, Box) : colonnes Nom,
  Date de modification et Taille ; un clic sur un titre trie la liste (un second clic : sens inverse), les dossiers
  restent en tete. Le tri choisi est retenu.

0.9.59
- Texte d'un scan modifie : il disparaissait de l'ecran tant que le mode Modifier restait ouvert (l'apercu de
  retouche de l'image le recouvrait) et ne revenait qu'avec « Terminer ». L'apercu ne s'affiche plus que si un
  reglage de retouche est en cours, et il reprend l'image modifiee.

0.9.58
- Texte reconnu d'un scan (OCR) modifie : les lettres de l'image sont effacees sous la ligne et le nouveau texte est
  ecrit, visible, a la meme place. Avant, l'ancien texte restait a l'ecran et le nouveau, invisible ou decale, ne se
  voyait pas. La police est choisie en comparant l'image des lettres (avec ou sans empattements, normale ou grasse) ;
  taille et couleur sont celles du scan.
- Preferences > Tampons et signatures, « Mes tampons » : la liste des tampons prets a l'emploi suit l'ordre choisi.

0.9.57
- Reconnaissance du texte (OCR) : l'image de la page n'est plus tassee (elle etait aplatie dans un carre, et le texte
  reconnu ne tombait plus sur les mots). Lecture plus sure : plusieurs lectures faites en meme temps (image nettoyee,
  image d'origine, scan peu fin agrandi), le mot le plus sur est garde. Texte a l'envers ou couche (livret plie,
  page retournee) reconnu aussi. Une page en couleur garde son image d'origine (avant : passee en noir et blanc).
- Bouton « Envoyer par e-mail » d'un formulaire : il ouvre le volet d'envoi, comme Acrobat, avec le choix : logiciel
  de messagerie (PDF deja joint, carnet d'adresses), adresse e-mail reglee dans PhilPDF, ou messagerie web.
- PDF abime par PhilPDF Android 1.10.0 ou precedent (Acrobat montrait une page vide) : repare a l'ouverture, avec un
  message. Bouton d'Android affiche en blanc : redessine en bleu.
- Images : celles rangees dans un sous-objet de la page (PDF faits sur Mac, InDesign...) se tournent, se deplacent,
  se retournent maintenant comme les autres. Nouveau : miroir gauche-droite et haut-bas, recadrage (garder la zone
  tracee), enregistrer l'image dans un fichier ; boutons en haut du volet de retouche et au clic droit.
- Dessins (schemas, illustrations tracees, sans image) : en mode Modifier, un clic les choisit comme un objet ; on
  peut les deplacer, les agrandir, les tourner, les retourner, les copier ou les supprimer.
- Organiser les pages : un double-clic sur une page y conduit.

0.9.56
- Plantage signale par Windows (« pyside6.abi3.dll », c0000005) quand on ouvre un PDF alors que PhilPDF est deja
  ouvert : le second lancement, qui confie le fichier a la fenetre ouverte, s'arrete maintenant sans planter.
- Journal : la verification de la synchronisation faite chaque minute n'y ecrit plus que ses erreurs (une quinzaine de
  lignes par minute en chassaient les informations utiles, dont les plantages).

0.9.55
- Langue : en automatique, PhilPDF prend la langue du systeme s'il la connait (francais, anglais, espagnol, italien,
  allemand), sinon l'anglais. L'installateur fait de meme (francais ou anglais).

0.9.54
- Tampons prets a l'emploi (Recu, Valide, Paye...) : rangez-les dans l'ordre voulu, par clic droit dans le volet
  (En premier, Monter, Descendre, En dernier) ou dans Preferences > Tampons et signatures > « Ordre des tampons prets
  a l'emploi » (on les glisse). L'ordre suit sur vos autres postes.
- Volet des tampons et signatures : clic droit sur un de vos tampons ou un favori pour le monter ou le descendre.

0.9.53
- Certificats crees sur le telephone (PhilPDF Android 1.8.0) : repris tout seuls depuis le dossier PhilPDF
  synchronise.

0.9.52
- Identites numeriques (.pfx) : deposees dans le dossier PhilPDF synchronise (sous-dossier « identites ») ; vos
  autres postes et PhilPDF Android les reprennent sans phrase secrete. Chaque .pfx reste protege par son propre mot
  de passe, demande a chaque signature ; une identite retiree est effacee du dossier.

0.9.51
- E-mail : le mot de passe de l'adresse d'envoi (et celui d'ouverture du PDF envoye) a lui aussi son oeil pour
  voir ce qui est tape, comme les autres mots de passe de PhilPDF.

0.9.50
- Fermeture : plus d'« APPCRASH pyside6.abi3.dll » dans le Moniteur de fiabilite de Windows (Qt ecrivait encore
  au journal de PhilPDF pendant l'arret du programme) : PhilPDF s'arrete maintenant en une fois.
- Adresses d'envoi d'e-mails reglees sur un autre poste : reprises automatiquement (au demarrage, dans
  Preferences > E-mail et dans la fenetre d'envoi), mot de passe compris s'il voyage avec vos postes.
- Carnet d'adresses : groupes repliables d'un clic (par lettre, ou par serie A-C, D-F...), lettre affichee dans
  la colonne de gauche ; une personne avec plusieurs adresses = une seule ligne, l'adresse voulue se choisit a
  l'envoi (ou toutes) ; noms composes gardes entiers (Saint Martin, Dal Moro, Le Goff...).

0.9.49
- Fermeture (et fermeture pour mise a jour) : PhilPDF ne figure plus en « Fonctionnement arrete » (Qt6Core.dll)
  dans le Moniteur de fiabilite de Windows. Une tache encore active a la fermeture (verification de mise a jour,
  apercus, index, synchronisation) faisait arreter PhilPDF par Qt alors que tout etait deja enregistre.
  Si Qt signale encore un probleme grave, il est note dans Aide > Journal (ligne « qt »).

0.9.48
- Modifier un paragraphe : polices sans table de caracteres classique (OCR-B des releves bancaires,
  polices decrites par noms de lettres) reconnues : le texte ne passe plus en gras (police de
  remplacement) ; idem avec le bouton « ↻ ».

0.9.47
- Fermeture pendant une synchronisation lente (le Drive tarde a repondre) : PhilPDF ne se ferme plus
  « brutalement » (ni message de plantage au lancement suivant) ; l'envoi est reporte au demarrage suivant
  et c'est note dans Aide > Journal.

0.9.46
- Modifier un paragraphe : apres la modification, un bouton rond « ↻ » apparait a cote du paragraphe
  pendant 45 s. Si le resultat ne convient pas, il propose de refaire la modification autrement (methode
  de PhilPDF Android : chaque ligne a sa place, police d'origine, seules les lettres retirees, fond et
  cadres gardes). Ctrl+Z revient au texte d'origine dans les deux cas. La methode habituelle reste celle
  par defaut.

0.9.45
- Ouvrir depuis NAS, FTP, Drive : dossiers d'abord (en gras), puis les PDF ; bouton « Dossier parent » bien
  visible, ligne « .. » en tete, touche Retour arriere. Google Drive : si l'autorisation enregistree n'est que
  la limitee alors que « Voir tout mon Google Drive » est coche, un bandeau le dit et propose de reautoriser.
- Petit ecran : l'Accueil defile au lieu d'etre coupe en bas ; volet des tampons et signatures : apercus
  et etoiles a la taille du volet, nom complet des categories en bulle.
- Preferences > Imprimante : « Imprimer depuis PhilPDF sur » une autre imprimante que celle de Windows
  (ex. la couleur alors que Windows a la laser noir et blanc), ou la derniere utilisee dans PhilPDF.
- Carnet d'adresses en tableau : colonnes Nom, Prenom, Adresse deplacables (glisser l'en-tete) et triables
  (clic sur l'en-tete), contacts groupes par la premiere lettre de la colonne de gauche.
- Compte (NAS, FTP, Drive) ajoute sur un poste : repris automatiquement sur vos autres postes, et son
  autorisation y est demandee tout de suite.

0.9.44
- Mes tampons, mes signatures (clic droit) : « Fond blanc transparent » retire le fond blanc d'un tampon
  ou d'une signature scannes, qui cachait le texte de la page ; vos autres postes et Android le recoivent.

0.9.43
- Aide > Journal (echanges, mises a jour) : chaque etape des mises a jour y est notee
  (verification, version trouvee, acceptee ou refusee, telechargement, installation,
  nouvelle version lancee).
- Aide > Nouveautes (readme.txt).

0.9.38 a 0.9.41
- Numerotation de Bates : reprise des reglages, 8 positions, inclinaison, remplacement.
- Modifier un paragraphe : gras, italique, souligne, barre conserves.
- Retouche « effacer » : fond uni ou transparent rendu proprement (plus de flou).
- Ouvrir ou glisser une image ou un document Office : converti en PDF a l'ouverture.
- Carnet d'adresses : nettoyage des doublons, prenom et nom, tri.
- Nouveau poste : reprend la largeur des volets, l'imprimante et le compte de synchronisation.
- Accueil : recents affiches tout de suite puis completes ; rien de tronque sur petit ecran.
- Licence AGPL v3 ; version Linux (Flatpak et archive).
