# Changements de FirstFinder

[English](CHANGELOG.md) · Français

## 1.2.23 — 2026-12-17

- Interface anglaise : plus aucun mot français quand EDMC est en anglais. Les noms des thèmes,
  les touches du pavé numérique dans les raccourcis (Fin, Bas, Gauche…), la pertinence
  (haute, moyenne, basse), les filtres de l'onglet Analyse, les mentions EDAstro et « Spansh
  seul » de la fenêtre EDMC, « largeur » et « position inconnue » sur la carte d'exploration,
  les atmosphères de « À voir » (azote, fer…) et le message d'erreur d'installation passent
  par la traduction. Le thème enregistré ne change pas.
- Les nombres à virgule suivent la langue : « 2,1 M » en français, « 2.1 M » en anglais.
- Français : 91 phrases retrouvent leurs accents (« vérifié », « réessaie », « systèmes »…),
  « route only » est traduit.
- Filtres de l'onglet Analyse en anglais : « not checked » et « pending » filtrent de nouveau
  les boxels (ils étaient sans effet hors du français).
- README (anglais et français) : les 3 niveaux de « À voir », le bouton « À voir » et le lien
  « ♥ Soutenir ». La liste des changements existe maintenant en anglais (CHANGELOG.md) et en
  français (CHANGELOG.fr.md).

## 1.2.22 — 2026-12-17

- « À voir » replié tient sur une seule ligne : « À voir ★★ Mars 831 ls », sans le nombre de
  points ni le détail.
- « À voir » déplié : le détail se colle au nom de sa ligne (avant, il commençait après le
  nom le plus long et partait loin à droite) ; le cadre est plus étroit.
- Alerte carburant de l'autoroute corrigée : quand la route tracée par le jeu vers l'étape a
  été vérifiée et suffit (étoile à neutrons comprise), l'alerte du pire cas disparaît. Sans
  route tracée, elle dit « Carburant à vérifier » au lieu de « fais le plein avant de sauter ».
  Cas vécu : HIP 31223 → Sol, 19,2 t, alerte alors que la route du jeu était bonne.

## 1.2.21 — 2026-12-17

- « À voir » dans l'overlay : 10 points au plus, puis une ligne « +n autres : bouton « À voir »
  dans EDMC ».
- Nouveau bouton « À voir » dans la fenêtre EDMC, à droite de « Carte » : il ouvre la liste
  complète des points du système actuel, classée par intérêt, mise à jour toutes les 2 s.

## 1.2.20 — 2026-12-17

- « À voir » : un site incontournable (Thargoid, Guardian…) reste affiché, marqué « ici »,
  tant que tu es sur sa planète. Avant, il disparaissait dès la sonde ou l'approche, donc
  au moment où tu le cherchais. Il part quand tu quittes la planète. Les autres points
  disparaissent toujours dès la visite.

## 1.2.19 — 2026-12-17

- Carte « À voir » classée en 4 niveaux qui ne se mélangent jamais : ★★★ incontournable
  (sites Guardian, sites Thargoid, Titan, signal non humain, phénomène stellaire notable),
  ★★ rare (tellurique, aquatique, ammoniaque, terraformable, trou noir, étoile exotique, à
  neutrons, Wolf-Rayet, carbonée), ★ à voir (mégavaisseau, installation, poste d'écoute,
  balise touristique, émissions de haute qualité, orbites serrées, anneaux vus du sol,
  atmosphère oxygène), puis le reste sans étoile. Avant, une planète qui cumulait des
  détails pouvait passer devant un site Thargoid. Dans un niveau : le plus intéressant,
  puis le plus proche. Replié, la carte montre donc toujours un site incontournable s'il y
  en a un.
- Son : seuls les sites incontournables sonnent, une fois par site, dès que le jeu les
  signale (signal, scan FSS, sonde), même pendant le FSS ou carte cachée. Une tellurique ne
  déclenche plus deux sons (seulement celui des mondes).
- Nouveau son des sites incontournables : trois notes graves et douces qui descendent.

## 1.2.18 — 2026-12-17

- Français des bordereaux revu : « fais le plein » au lieu de « écope », « passe dans le
  cône » pour les étoiles à neutrons, et plus jamais deux fois le même mot dans une alerte
  (avant : « ÉCOPE ICI … → écope à Y »). Le morceau ajouté au bout d'une alerte n'a plus de
  verbe, et rien n'est ajouté quand l'alerte dit déjà de faire le plein ici.
- Accords : « 1 saut », « 4 sauts » au lieu de « saut(s) », calculés selon le nombre (aussi
  en anglais) ; tournures sans accord douteux (« tu arriverais à X »).
- Virgule décimale partout en français (« 3,5 t »).
- 76 phrases corrigées : accents oubliés, « scoopable » remplacé, majuscules seulement sur le
  premier mot des alertes, « lune d'une lune ».

## 1.2.17 — 2026-12-16

- Saut auto : le 1er essai attend la fin de la recherche du jeu (3,5 s) avant de choisir le
  résultat. Avant, il validait souvent un résultat encore grisé et seul l'essai lent marchait.
- Saut auto : si le nom n'est toujours pas trouvé, un 3e essai tape les caractères eux-mêmes,
  quelle que soit la langue du clavier de Windows (un clavier passé en anglais donnait « @ »
  au lieu d'un chiffre). La langue du clavier est notée dans le journal à chaque saisie.
- Saut auto : une capture d'écran (jeu au second plan moins de 2,5 s) ne l'arrête plus ;
  aucune touche n'est envoyée tant que le jeu n'est pas revenu.
- Carte Itinéraire : le détail passe à la ligne au lieu d'être coupé ; saut boosté en phrase
  courte (« écope le cône d'abord », puis « FSD surchargé ✓ »).
- Aide : garder la même langue de clavier dans Windows pendant le jeu.

## 1.2.16 — 2026-12-16

- FSS auto (option expérimentale) sur une étoile à neutrons : il ne part plus juste après le
  klaxon. Il attend la surcharge du FSD (cône écopé), s'ouvre environ 3 s après, lit le
  spectre et se referme ; le saut auto vise ensuite l'étape suivante (la pause de 3 s après la
  surcharge n'est pas comptée deux fois). Sans surcharge, pas de FSS auto. « Viser
  maintenant » (Ctrl+Maj+J) annule le FSS en attente. Rien ne change sur les autres étoiles.
- Réglages : lien « ♥ Soutenir » dans le bandeau du haut (page Ko-fi, ouverte dans le
  navigateur).
- Aide : phrase sur le FSS auto des étoiles à neutrons.

## 1.2.15 — 2026-12-16

- Saut auto : quand le jeu ne confirme pas un nom, un second essai plus lent est fait (carte
  refermée puis rouverte, 3,5 s d'attente de la liste des résultats). Le résultat de la
  recherche pouvait encore être grisé quand il était sélectionné, et rien n'était visé.
- Autoroute à neutrons : si une étape reste introuvable, la route du jeu est tracée vers
  l'étape suivante (l'étape introuvable est retirée). Avant, le remplacement cherchait un
  voisin à portée des deux étapes, impossible à 300 al et plus, et le saut auto s'arrêtait.
- Saut auto : environ 3 s de pause après la surcharge du FSD (cône d'une étoile à neutrons)
  avant d'ouvrir la carte galactique.
- Saisie du nom : si Ctrl ou Alt est tenu (touches qui déplient l'overlay), la saisie attend
  qu'il soit relâché (4 s au plus), sinon elle s'arrête. Ctrl+Alt = AltGr donnait des « @ ».
- Carburant : quand il faut écoper avant le saut pour continuer, une ligne rouge le dit dans
  la carte Itinéraire de l'overlay, même repliée (autoroute à neutrons comprise, avec le
  carburant nécessaire jusqu'à l'étape suivante, et l'étoile ravitaillable la plus proche si
  elle est connue). Le saut auto n'est plus bloqué par ce contrôle.
- Aide : phrases sur ces points.

## 1.2.14 — 2026-12-16

- Saut auto : quand la route tracée dans le jeu va déjà vers l'étape suivante (par exemple
  après une relance d'EDMC au milieu d'une route vers une étoile à neutrons), le plugin ne
  la recible plus. Valider de nouveau ce système dans la carte galactique effaçait la route
  (NavRouteClear) au lieu de la confirmer, et le saut auto s'arrêtait. L'étape compte comme
  visée, « route du jeu déjà tracée » est écrit dans le log, et le carburant est contrôlé sur
  cette route.
- Filet de sécurité : si la route est quand même effacée juste après la validation, un seul
  appui long de plus la retrace au lieu d'abandonner.
- Aide : une phrase sur ce cas.

## 1.2.13 — 2026-12-16

- Saut auto en autoroute à neutrons : l'étoile à neutrons suivante est de nouveau visée. Le
  contrôle de carburant de la 1.1.42 portait sur toute la distance jusqu'à elle (388 al pour
  92 al de portée), la jugeait hors d'atteinte et arrêtait le saut auto. Il ne s'applique plus
  qu'aux étapes à un seul saut (réservoir plein).
- Nouveau contrôle sur la route réellement tracée par le jeu (NavRoute), y compris pendant le
  ciblage auto : carburant simulé saut par saut depuis le niveau actuel, avec la classe de
  chaque étoile, plein supposé à chaque étoile ravitaillable (K G B F O A M). Si l'on arrive
  sur une étoile non ravitaillable avec moins d'un saut de réserve, ou en panne : alerte et
  étoile ravitaillable la plus proche (ou « Écope ici » si l'étoile de départ l'est).
  Résultat écrit dans le log. Rien n'est bloqué.
- Aide : une phrase sur ce contrôle.

## 1.2.12 — 2026-12-16

- Bio : le nom de chaque espèce est écrit dans la couleur réelle de la plante à chercher au
  sol, sans écrire le nom de la couleur. La couleur est prévue d'après l'étoile autour de
  laquelle tourne la planète (ou ses éléments, pour les espèces qui en dépendent), puis
  remplacée par celle notée par le jeu après le premier prélèvement (relue dans le journal à
  la relance d'EDMC). Quand plusieurs couleurs sont possibles (barycentre de deux étoiles,
  éléments pas encore scannés), le nom reste blanc avec une petite pastille par couleur
  (3 au plus). La couleur par genre de la 0.70.0 n'est plus utilisée sur les noms.
- Aide et README : explication des couleurs des plantes.

## 1.2.11 — 2026-12-16

- Saut auto sur une route tracée dans la carte du jeu : dès que le saut auto (Ctrl+Maj+J) vise
  une étape de cette route, il la reprend en main et vise aussi les étapes suivantes, en
  attendant la surcharge sur les étoiles à neutrons. Avant, son ciblage remplaçait la route du
  jeu par un seul saut, puis plus personne ne visait l'étape suivante.

## 1.2.10 — 2026-12-16

- Saut auto : un raccourci de choix (Alt+n, Ctrl+n ou Maj+n) le met en pause. Le système
  choisi est ciblé, un ciblage automatique en cours est arrêté, et l'itinéraire est gardé. Sous
  l'itinéraire, l'overlay affiche « Saut auto en pause : Ctrl+Maj+J pour reprendre ». Avant, le
  saut auto restait enclenché et pouvait recibler l'itinéraire pendant une recherche manuelle.
- Ctrl+Maj+J après une pause relance le saut auto depuis l'endroit où l'on est : il vise
  l'étape de l'itinéraire la plus proche devant soi, ou recalcule l'itinéraire si l'étape
  suivante est hors de portée.
- Aide : la pause du saut auto est expliquée.

## 1.2.9 — 2026-12-16

- Raccourcis de ciblage (Alt+1, Ctrl+1, Ctrl+Maj+n, viser maintenant) dans une carte galactique
  déjà ouverte par le joueur : la recherche démarre directement dans cette carte. Avant, le
  ciblage attendait la fermeture de la carte (« un panneau ou une carte est ouvert »), puis la
  rouvrait lui-même. La carte ouverte par le joueur reste ouverte à la fin. Le ciblage
  automatique de l'itinéraire attend toujours que la carte soit fermée.
- Aide : le tableau des chances par tranche de distance est remplacé par une phrase de repère
  (presque 0 % à moins de 1 000 al de Sol, 40 à 60 % au-delà de 5 000 al hors des routes).

## 1.2.8 — 2026-12-16

- FSS automatique (option expérimentale) : il s'ouvre aussi dans les systèmes partiels, quand
  le détecteur trouve moins de 100 % des corps. Avant, un système déjà découvert était toujours
  sauté, même avec beaucoup de planètes encore à trouver.
- Itinéraire : une petite route tracée dans la carte galactique (1 ou 2 sauts vers un système
  voisin) ne remplace plus l'itinéraire en cours vers une autre destination. C'est un détour :
  l'itinéraire est gardé et repart de l'endroit où l'on arrive. Avant, l'arrivée à ce voisin
  terminait l'itinéraire, qui était perdu. Le remplacement d'un itinéraire par une route du jeu
  est désormais écrit dans le log.
- Carte galactique : les bandeaux dépliés sont placés plus à droite (9 % de la largeur de
  l'écran au lieu de 5 %) pour ne plus couvrir la colonne d'icônes du jeu.
- Aide : la ligne de repère « plus de 20 000 al » est retirée.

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
