# Changements de FirstFinder

## 1.2.7 — 2026-12-15

- Itinéraire en mode Neutrons : il pouvait être remplacé par l'ancien trajet Auto. Quand on
  recalculait un itinéraire pendant que l'ancien était encore examiné en arrière-plan, l'ancien
  était réenregistré comme itinéraire en cours ; à la relance d'EDMC, c'est lui qui revenait,
  sans étoiles à neutrons et avec beaucoup plus de sauts. Seul l'itinéraire en cours est
  désormais enregistré comme actif.
- Relance d'EDMC : une autoroute à neutrons enregistrée est gardée telle quelle quand le
  vaisseau n'a pas bougé (plus de faux « trop juste en carburant », ce mode ne simule pas le
  carburant).
- Calcul d'itinéraire : un calcul terminé après un calcul plus récent est désormais jeté. À la
  relance d'EDMC, le recalcul automatique de l'ancien trajet (lent) finissait après le calcul en
  mode Neutrons demandé ensuite et le remplaçait. Un calcul demandé, ou le bouton ✕, annule
  aussi le recalcul prévu à la relance.
- Carburant : la recherche d'un plein sur le trajet ne voyait pas les étoiles ravitaillables
  connues proches dans les zones denses (sa page de résultats ne contenait que des naines
  brunes). Une petite recherche par distance s'y ajoute, seulement quand un plein est
  nécessaire.
- Saut auto arrêté faute de carburant : le message donne l'étoile ravitaillable la plus
  proche à portée du carburant restant (nom, classe, distance).
- Alt+1 (recherche de boxels, carte galactique ouverte) : quand le jeu ne connaît pas un nom
  deviné, aucune touche « à l'aveugle » n'est plus envoyée. Avant, la validation par les icônes
  (Droite ×2, Bas ×8, Valider) partait dans les panneaux de droite, dont celui du vaisseau, et
  y cliquait ; le nom suivant était ensuite tapé dans une carte dérangée. La recherche de
  boxels valide seulement par un appui long, et s'arrête si la carte se ferme au lieu de la
  rouvrir. Après un nom sans réponse du jeu, plus d'appui sur Retour (il fermait la carte).
- Carte galactique (nouvelle option, cochée par défaut) : les bandeaux sont cachés pour ne plus
  couvrir les icônes de la carte ; tant qu'une touche qui déplie l'overlay est tenue (Ctrl, Alt,
  Maj), ils apparaissent dépliés, empilés à gauche. Réglages : mode Simple (Affichage en jeu)
  et Avancé > Overlay > Général.

## 1.2.6 — 2026-12-15

- Menu du mode d'itinéraire (Auto, Rapide, Économique, Neutrons, FSD surchargé) : la coche
  est maintenant écrite après le libellé. Sous Windows, avec une mise à l'échelle de l'écran
  au-dessus de 100 %, la coche de Tk recouvrait la première lettre.

## 1.2.5 — 2026-12-15

- Saut auto : quand le jeu ne trouve pas une étape de l'itinéraire, elle est remplacée par un
  système voisin à portée de l'étape actuelle et de la suivante (de préférence ravitaillable
  si l'étape l'était), et le saut auto continue. Une seule tentative : au second échec, le
  nom est copié et le saut auto s'arrête, comme avant. La destination finale n'est jamais
  remplacée.

## 1.2.4 — 2026-12-15

- Saut auto : quand le jeu ne cible pas une étape remplacée (par exemple une étoile M connue
  mise à la place d'une étape non ravitaillable), l'étape d'origine du trajet est visée à la
  place, si le carburant le permet (au moins un saut complet à l'arrivée).
- Saut auto : un nom que le jeu n'a pas ciblé est copié dans le presse-papiers (hors
  historique Win+V), prêt à coller dans la recherche de la carte galactique.

## 1.2.3 — 2026-12-15

- Aide : phrase des repères reformulée (« Statistiques à titre indicatif : environ 1 800 sauts
  relevés lors des premières utilisations du plugin. »).

## 1.2.2 — 2026-12-15

- Aide : les repères précisent qu'ils sont les premiers relevés, faits lors des premiers
  voyages avec le plugin, à titre indicatif.

## 1.2.1 — 2026-12-15

- Aide : « Où trouver des systèmes vierges » vient juste après « À quoi ça sert ? », avec des
  repères fixes arrondis à 5 %, valables pour tous les joueurs (avant : chiffres tirés des
  journaux du joueur, en fin d'Aide).

## 1.2.0 — 2026-12-15

- Multilangue : les textes du plugin sont maintenant écrits en anglais, avec une traduction
  française complète (`L10n/fr.strings`). La langue suit celle d'EDMC, donc celle de Windows
  par défaut (mécanisme officiel des plugins EDMC). Les noms venant du jeu suivent toujours
  la langue du jeu.
- Carte « Vendre au plus près » : deux cases « Cartographie universelle (données
  d'exploration) » et « Vista Genomics (exobiologie) », cochées par défaut. Avec une seule case,
  la carte cherche aussi les stations qui n'ont que ce service.
- Les stations où tu t'es posé et que le jeu montrait en construction, endommagées ou en
  réparation (ou sans ces services) sont écartées, puis reprises dès qu'elles refonctionnent.
  Les escales des derniers journaux remplissent la liste la première fois.

## 1.1.48 — 2026-12-15

- La bulle se lance aussi quand tu apparais dans un système (connexion au jeu, saut du
  porte-vaisseaux), pas seulement après un saut. Si EDMC a démarré avant le jeu, la position
  est relue dans les journaux.

## 1.1.47 — 2026-12-15

- Aide complétée (rien ne change dans le fonctionnement) : filtres des systèmes partiels et
  types d'étoile, plein ajouté automatiquement, recalcul après un FSD surchargé, reprise de
  l'itinéraire après une relance d'EDMC, bordereau du système, voyants, bandeaux affichés,
  thèmes, menu Plus ▾ complet, presse-papiers hors historique Win+V, arrêt du saut auto par
  son raccourci, veille anti-gel, mise à jour sans toucher à donnees/, modes Simple/Avancé.
- Aide corrigée : les limites de requêtes sont dans Réglages > Expert (l'onglet « Requêtes »
  n'existe plus).

## 1.1.46 — 2026-12-15

- Aide : la carte « À voir » (points d'intérêt du système) est présentée dès le début et
  dans la partie Overlay.
- Aide : les options expérimentales (saut auto, FSS auto, boxels en chaîne, détecteur auto,
  fermeture d'urgence) sont présentées comme désactivées par défaut, avec leur onglet ; le
  démarrage rapide ne suppose plus le saut auto.
- Aide : les raccourcis affichés suivent tes réglages partout, et une touche changée montre
  la touche d'origine, par exemple « Ctrl+Shift+K (défaut : Ctrl+Shift+J) ».
- Aide : un site au sol n'apparaît dans « À voir » qu'après le scan FSS de la planète, sauf
  si le système est déjà connu de Spansh.

## 1.1.45 — 2026-12-15

- Le collage automatique du boxel suivant, quand l'étoile tracée n'est pas ravitaillable, passe
  dans Réglages > Expérimental et est désactivé par défaut pour une nouvelle installation. Le
  message « étoile NON ravitaillable » et la copie du boxel suivant restent : il suffit de le
  coller soi-même. Les réglages déjà enregistrés ne changent pas.
- Licence : FirstFinder est publié sous GNU GPL v3 (fichier `LICENSE`).
- Dossier d'installation conseillé : `FirstFinder` (sans tiret ni point, règle d'EDMC).

## 1.1.44 — 2026-12-15

- « À découvrir près de toi » montre jusqu'où l'analyse du système actuel est arrivée, par
  exemple « 42/100 al », puis « 100/100 al » quand elle est finie. Le point du titre est gris
  sous la moitié, orange de la moitié à la fin, vert à 100/100.

## 1.1.43 — 2026-12-15

- Saut auto qui s'arrêtait : quand le jeu ne trouvait pas un système deviné et visait l'étape
  d'origine à la place, l'arrivée n'était pas reconnue comme une étape. Elle l'est maintenant,
  et le saut auto continue.
- Point de « À découvrir près de toi » : vert dès que des systèmes sont affichés, gris tant
  qu'il n'y a encore rien (avec les limites de requêtes, l'analyse complète finit rarement
  avant le saut suivant).

## 1.1.42 — 2026-12-15

- Panne de carburant évitée : quand le trajet arrive sur une étape non ravitaillable avec moins
  de 2 sauts de carburant (ou ne peut pas l'atteindre), un saut de plus vers une étoile
  ravitaillable connue est ajouté. Avant, seule une étoile à portée des deux étapes voisines
  pouvait remplacer l'étape, ce qui échouait presque toujours dans les zones de naines brunes.
  Un trajet déjà infaisable refusait aussi tout essai, même celui qui ajoutait un plein.
- Le saut auto ne vise plus une étape non ravitaillable où tu arriverais avec moins d'un saut
  de carburant : il affiche une alerte pour aller écoper.
- Le point de « À découvrir près de toi » passe au vert dès que l'analyse du système est
  finie ; les vérifications de noms en fond ne le laissent plus gris.

## 1.1.41 — 2026-12-15

- Fenêtre d'EDMC plus réactive : chaque vérification ou scan en fond refaisait toute la fenêtre
  et l'overlay sur le fil principal, jusqu'à le figer (deux gels de 13-14 s relevés par la
  veille). Les mises à jour sont regroupées (une toutes les 150 ms au plus), et les lignes ne
  sont recréées que si leur texte a changé. Le log indique chaque minute le nombre de mises à
  jour et le temps passé.

## 1.1.40 — 2026-12-15

- Fermeture d'urgence : refusée seulement en combat ou en interdiction face à un autre joueur
  (« combat logging », sanctionné par Frontier). Face à un PNJ, ou si le jeu est figé, elle
  reste permise. Le joueur est reconnu par le journal du jeu (interdiction par un joueur, joueur
  ciblé, victoire contre un joueur), et oublié au saut suivant. Expliqué dans l'onglet de
  réglages et dans l'Aide.

## 1.1.39 — 2026-12-15

- Nouvel onglet Réglages « Expérimental » (mode Avancé), avec un avertissement : saut auto après
  chaque arrivée, recherche de boxels en chaîne dans la carte, détecteur automatique, FSS
  automatique et fermeture d'urgence du jeu. Ces options appuient sur des touches du jeu à ta
  place ; les règles de Frontier interdisent en principe l'automatisation. Toutes sont
  désactivées sur une nouvelle installation (un réglage déjà enregistré ne change pas).
- Le bouton « Saut auto » de la fenêtre demande de confirmer l'avertissement avant de l'activer.
- La recherche de boxels en chaîne (jusqu'à 15 noms) a sa propre case ; décochée, Alt+1… fait
  un seul essai. Qui avait déjà le saut auto activé la garde.
- La fermeture d'urgence est refusée si le vaisseau est en danger ou en interdiction.
- L'onglet « Détecteur et sons » devient « Sons » ; le mode Simple n'affiche plus le détecteur.

## 1.1.38 — 2026-12-15

- FSD surchargé puis EDMC relancé : la surcharge est relue dans le journal du jeu, et
  l'itinéraire est recalculé avec un premier saut x4. Avant, la relance l'oubliait et le saut
  auto visait une étape à 44 al.

## 1.1.37 — 2026-12-15

- Voyants d'état dans l'overlay : le point du titre de l'itinéraire est vert quand la prochaine
  étape a été examinée (recherche de systèmes vierges faite), gris sinon. Le point de « À découvrir
  près de toi » est gris pendant la recherche, vert quand elle est finie. Les autres cartes ne
  changent pas.
- Itinéraire déplié : ligne « Examen du trajet : 8/31 étapes » sous le pied du saut auto.
- Une étape pas encore examinée affiche « pas encore examinée » au lieu de « connu ».

## 1.1.36 — 2026-12-15

- FSD surchargé sur une étoile à neutrons alors que le trajet ne s'en sert pas (mode Auto,
  Rapide ou Économique) : l'itinéraire est recalculé depuis ici avec un premier saut x4, au lieu
  de garder une étape à 40 al. Tout calcul lancé depuis un système où le FSD est surchargé en
  profite aussi.

## 1.1.35 — 2026-12-15

- Veille anti-gel : si la fenêtre d'EDMC ne répond plus pendant 12 s, le plugin écrit ce que
  faisait chaque fil dans le log et dans `donnees/gels/`, pour trouver la cause d'un gel.

## 1.1.34 — 2026-12-15

- Itinéraire avec « que des ravitaillables » : une étape non ravitaillable (naine brune L, T, Y…)
  n'était plus jamais remplacée si EDSM était en pause pendant sa recherche. Elle est maintenant
  réessayée au saut suivant ; si rien n'est trouvé, le log le dit.

## 1.1.33 — 2026-12-15

- Moins de requêtes vers Spansh : 60 systèmes détaillés au plus par analyse (au lieu de 200),
  soit environ 70 requêtes au lieu de 210 avec la bulle de 100 al.
- Sur une route à neutrons (autoroute), la bulle du système suivant n'est plus préchargée
  pendant le saut. Un itinéraire normal qui passe par une étoile à neutrons la précharge toujours.
- Au premier démarrage, une seule fois : limite Spansh ramenée à 30/min, EDAstro à 20/min et
  analyse à 60 systèmes si les valeurs enregistrées étaient plus hautes (on peut les remonter).

## 1.1.32 — 2026-12-15

- Nouvelle installation : les réglages de l'auteur deviennent les réglages par défaut (bulle 100 al,
  3 résultats, boxels, mode Neutrons, étoiles L/T/Y écartées, ravitaillables, filtres Surface et
  Signaux, overlay vertical sans titre, disposition par vaisseau, overlay en carte galactique,
  bio en vaisseau et détaillée, radar cap en haut, saut auto plus rapide…). Restent prudents :
  Réglages en mode Simple, détecteur auto et fermeture du jeu désactivés, limites des sites.
- Au premier démarrage, chaque réglage jamais enregistré reçoit sa valeur par défaut : le
  plugin se comporte comme ce qu'affichent les Réglages. Un réglage déjà enregistré ne change pas.
- `donnees/mes_reglages.json` lit maintenant `config.toml` (EDMC récents).

## 1.1.31 — 2026-12-15

- Au démarrage, les réglages actuels sont recopiés dans `donnees/mes_reglages.json` (lecture
  seule du registre), pour pouvoir en faire les réglages par défaut d'une installation.

## 1.1.30 — 2026-12-14

- Carte de vente : un seul choix par système (celui le plus près de l'arrivée), pour les
  stations comme pour les porte-vaisseaux.

## 1.1.29 — 2026-12-14

- Carte de vente : 3 stations et 3 porte-vaisseaux, chacun avec son « Y aller », numérotés
  sur la carte (pointillés vers le plus proche de chaque sorte). Carte plus large, étiquettes
  placées sans se chevaucher.
- FSS auto : abandonné dès que le FSD charge un saut (le jeu refuse alors le FSS) au lieu
  d'insister 20 s.

## 1.1.28 — 2026-12-14

- Pendant le calcul d'un itinéraire, la carte itinéraire de l'overlay affiche
  « Itinéraire > destination » et « Calcul en cours… », comme la fenêtre EDMC.

## 1.1.27 — 2026-12-14

- Le bouton « Carte » passe sur la ligne Destination, à droite de la croix.
- Le « Y aller » vers Sol suit directement le texte « retour au centre de la bulle ».
- Après le détecteur, le FSS ne s'ouvre plus tout seul quand le détecteur a déjà tout trouvé
  (100 %, par exemple une étoile seule ou plusieurs étoiles sans planète) : rien à y lire.

## 1.1.26 — 2026-12-14

- « Vendre au plus près » quitte le menu Plus ▾ : nouveau bouton « Carte » dans la fenêtre EDMC.
- La carte montre Sol (ou une flèche vers Sol s'il est hors de la vue), avec un « Y aller »
  vers Sol sous la carte.
- À l'ouverture (et au double-clic), la carte se cadre pour montrer toi, Sol, la station et le
  porte-vaisseaux ensemble ; les étiquettes ne se chevauchent plus.

## 1.1.25 — 2026-12-14

- Mini carte de « Vendre au plus près » : zoom à la molette, déplacement en glissant,
  double-clic pour recadrer sur toi, la station et le porte-vaisseaux.

## 1.1.24 — 2026-12-14

- « Vendre au plus près » : une mini carte sous les deux choix montre ta position, la station
  et le porte-vaisseaux (pointillés et distances), avec l'échelle et la direction de Sgr A*.

## 1.1.23 — 2026-12-14

- Ligne Spectre : un monde trouvé par le balayage automatique à l'arrivée (avant le FSS) est
  maintenant affiché. Il n'apparaît plus en pic sur la barre du FSS, et le plugin l'oubliait.

## 1.1.22 — 2026-12-14

- Nouveau : Plus ▾ > « Vendre au plus près ». Une fenêtre montre la station fixe et le
  porte-vaisseaux les plus proches qui rachètent à la fois l'exploration (Cartographie
  universelle) et l'exobiologie (Vista Genomics), avec une plateforme à ta taille. « Y aller »
  calcule l'itinéraire. Données Spansh.

## 1.1.21 — 2026-12-14

- Spectre du FSS : un aquatique placé juste au-dessus de l'ammoniaque (pic 0,580) n'était plus
  reconnu depuis la 1.1.19. Corrigé.

## 1.1.20 — 2026-12-14

- Statut d'un système vierge en cours de scan : « NON DÉCOUVERT · 3/45 scannés » au lieu de
  « DÉCOUVERTE PARTIELLE 3/45 », qui faisait croire à un système déjà découvert.

## 1.1.19 — 2026-12-14

- Spectre du FSS : position du monde tellurique corrigée d'après un vrai tellurique scanné
  (Phylur RU-G c10-12 1 : 0,548 au lieu de 0,532). Ammoniaque décalé de la même façon (0,570).

## 1.1.18 — 2026-12-14

- Spectre du FSS recalé sur 38 systèmes scannés : un pic de rocheux glacés n'est plus pris pour
  un monde tellurique, les géantes gazeuses ne passent plus pour des mondes précieux, et les
  tellurique / ammoniaque ne sont annoncés que sur un pic très proche de leur position.

## 1.1.17 — 2026-12-14

- Détecteur de découverte automatique : si une autre fenêtre est active à l'arrivée, il attend
  ton retour dans le jeu (jusqu'à 90 s) au lieu d'abandonner pour ce système.

## 1.1.16 — 2026-12-14

- Ligne « Scans planètes » et carte « À voir » : un numéro de planète s'écrit « n°7 » pour ne
  plus être lu comme un nombre (« 7 AQUATIQUE » ressemblait à « 7 aquatiques »).

## 1.1.15 — 2026-12-14

- Détecteur de découverte automatique : il retient le groupe de tir où il a marché, pour chaque
  vaisseau, et y revient avant d'appuyer. Avant, après un scan de planète aux sondes, la touche
  ouvrait le scanner de surface au lieu du détecteur. Un groupe qui a ouvert le scanner de surface
  est évité les fois suivantes.

## 1.1.14 — 2026-12-14

- Bio : les noms des genres et des espèces s'affichent comme dans le jeu (en français :
  « Touradon » au lieu de « Tussock », « Céphalobore roseum », « Tubercules sinueux… »).
  Les noms viennent du jeu lui-même et sont retenus au fil des scans ; un jeu en anglais
  garde les noms anglais.

## 1.1.13 — 2026-12-14

- Réglages (mode Simple, Automatismes) : « Son quand je trouve de la bio » (avant : « Petit son… »).

## 1.1.12 — 2026-12-14

- Réglages : bloc « Bandeaux affichés » (mode Simple et Avancé > Overlay > Texte) qui réunit une
  case par bandeau de l'overlay. Nouvelles cases : Planètes, Bio et Valeur des scans du système.

## 1.1.11 — 2026-12-14

- Mode sondes (DSS) : la planète sondée (cible du jeu, sinon planète proche) passe en tête de la
  liste bio du bordereau.

## 1.1.10 — 2026-12-14

- Pendant le scan d'une planète avec les sondes (DSS), l'overlay montre le bordereau du système
  avec sa bio (sans bulle ni itinéraire). Case dans Réglages > Overlay > Bio, cochée par défaut.

## 1.1.9 — 2026-12-14

- Saut auto sur une étoile à neutrons du trajet : il attend que le FSD soit surchargé (cône
  écopé, événement JetConeBoost du jeu) avant de viser l'étape suivante, 5 minutes au plus.

## 1.1.8 — 2026-12-14

- Détecteur de découverte automatique : si le HUD est en mode Combat, il passe d'abord en mode
  Analyse (touche « Mode du HUD » du jeu), puis le détecteur est lancé. Sans touche clavier
  pour ce mode, le détecteur n'est pas lancé et un message le dit.

## 1.1.7 — 2026-12-14

- Bio du système : la planète près de laquelle tu es (comme le mini radar) reste en tête de la
  liste, même après une espèce terminée ; avant, seul un prélèvement en cours la gardait en tête.

## 1.1.6 — 2026-12-13

- Corrigé (1.1.4) : des dizaines de noms devinés restaient « À VÉRIFIER » sans jamais être
  vérifiés. Seuls les noms dont la vérification est vraiment en cours sont montrés (3 au plus),
  le préchargement ne vérifie d'avance que les 12 noms les plus proches de l'arrivée, et le
  budget de 240 par heure ne compte plus que les requêtes EDSM (Spansh et EDAstro continuent).

## 1.1.5 — 2026-12-13

- Avec le saut auto, le prochain système n'est plus copié dans le presse-papiers à chaque
  arrivée : le saut auto tape le nom touche par touche, et Windows gardait les noms copiés
  dans l'historique Win+V. Sans saut auto, la copie automatique reste.

## 1.1.4 — 2026-12-13

- Bulle plus rapide en voyage : Spansh répond d'abord, EDSM est interrogé en parallèle et n'est
  plus attendu que quelques secondes (avant, une pause d'EDSM bloquait toute la recherche).
- Les noms devinés s'affichent tout de suite, marqués « ★ À VÉRIFIER », au lieu de rester cachés
  jusqu'à la fin de la vérification ; ceux du nouveau système sont vérifiés en premier.
- La bulle de l'étape suivante est cherchée pendant le saut (cible du jeu) et s'affiche dès l'arrivée.

## 1.1.3 — 2026-12-13

- Partir explorer, carte « Proche » : affiche le vrai système d'arrivée (le plus vierge près du
  point), cherché dès l'affichage ; « Y aller » part vers ce système. Avant, la carte montrait
  un nom deviné et l'itinéraire partait vers un autre système, à ~80 al.

## 1.1.2 — 2026-12-13

- Aide et bulle du menu Mode : chaque mode dit s'il cherche des systèmes vierges en route
  (Économique le meilleur, Neutrons aucun).

## 1.1.1 — 2026-12-13

- Corrigé : pendant le saut auto, une route retracée par le jeu (ancienne destination)
  remplaçait l'itinéraire en cours (l'autoroute vers Phiele JT-O d7-0 est devenue une route
  vers Sifi MJ-H d10-18). Les routes écrites pendant le ciblage auto sont maintenant ignorées.

## 1.1.0 — 2026-12-13

- Itinéraire : une étape n'est plus remplacée que par mieux (un système vierge du trajet n'est
  plus échangé contre un partiel ou un connu) ; les détours ne vont plus vers un système connu.
- Itinéraire : les étapes connues peuvent être remplacées par des boxels devinés (61 % de systèmes
  vierges mesurés). Si le jeu ne trouve pas le boxel, l'étape d'origine est visée à la place.
  Avec « Seulement des étoiles où écoper », un boxel reste permis si le carburant suffit sans
  y écoper (expliqué dans l'Aide et la bulle de la case).

## 1.0.1 — 2026-12-13

- Corrigé : « Calculer » ne faisait rien quand EDSM était saturé ; la route du jeu restait
  affichée à la place de l'itinéraire demandé (ex. Économique). Spansh prend le relais.

## 1.0.0 — 2026-12-12

Première version stable, testée en jeu. Par rapport à 0.74.1 : numéro de version, README
(installation, crédits et licences), ce fichier, message d'erreur d'installation de `load.py`
mis à jour. Aucun changement de fonctionnement.

## Avant la 1.0 (résumé)

### 0.70 à 0.74 — interface pour débutant (2026-12-12)
- Réglages en mode Simple (≈15 réglages) ou Avancé (tout, rangé par onglets) ; onglet « Position ».
- Carte unique « À découvrir près de toi » (★ inconnu, ○ non découvert, ◐ partiel).
- Fenêtre « Partir explorer » : carte de la galaxie, 3 voyages proposés, point manuel.
- Une couleur par genre bio ; destination de l'itinéraire en orange clair.
- Thèmes refaits : chaque thème a sa propre matière de carte (fond, bord, coins).
- Disposition par vaisseau appliquée depuis les réglages ; Ctrl+Maj+J arrête aussi le saut auto.
- Corrigé : page de réglages vide sous Windows (0.72.2).

### 0.60 à 0.69 — le système actuel en un coup d'œil (2026-12-10 / 11)
- Mondes importants en couleur et leur position (« AMMONIAQUE 1 (A 2) »).
- Sons doux de découverte : bio au FSS, monde tellurique / aquatique / ammoniaque, point d'intérêt.
- Overlay masqué dans le FSS ; bordereau replié / déplié (Ctrl, Alt ou Maj tenue).
- Carte « À voir » : signaux, planètes remarquables, étoiles rares.
- Filtre par type d'étoile ; presse-papiers hors historique Windows (Win+V).

### 0.50 à 0.59 — spectre du FSS et affichage centré (2026-12-09 / 10)
- Lecture de la barre du FSS pour deviner les types de planètes présents.
- Overlay plié par défaut, mode horizontal centré, lignes Scans / Bio permanentes.
- FSS automatique (gaz à zéro puis 100 %) ; filtre « Signaux » via Spansh.

### 0.40 à 0.49 — itinéraire et chances réelles (2026-12-07 / 09)
- Alerte carburant, chances chiffrées qu'un système soit vraiment non découvert.
- Ciblage automatique dans la carte galactique, saut auto à deux vitesses.
- Fenêtre EDMC allégée avec bulles d'aide ; grand voyage en zone vierge.
- Bandeau « SYSTÈME NON DÉCOUVERT » et statut à côté du nom.
- Bio et statut aussi dans un système non découvert (lus dans le journal).
- Corrigé : EDMC figé au démarrage (verrou, 0.46.1).

### 0.30 à 0.39 — exobiologie et itinéraire Spansh (2026-12-06 / 07)
- Radar de surface pour les prélèvements bio, valeur des espèces et des planètes.
- Itinéraire saut par saut : traceur Spansh + détours par des systèmes à découvrir,
  carburant simulé, sauvegarde et rejeu ; autoroute à neutrons et copie auto.
- Thème « Graphite cyan » par défaut.

### 0.1 à 0.29 — les bases (jusqu'au 2026-12-06)
- Recherche des systèmes non découverts et partiels (EDSM, Spansh, EDAstro).
- Filtres par catégorie (corps, bio, signaux, anneaux), détecteur de découverte automatique.
- Overlay intégré, raccourcis globaux, données dans `donnees/` avec purge au démarrage.

Le détail de chaque version est dans le journal de développement du projet.
