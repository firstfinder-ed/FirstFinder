<p align="center"><img src="docs/images/banner-fr.jpg" alt="FirstFinder" width="100%"></p>

<p align="center"><a href="README.md">English</a> · <b>Français</b></p>

FirstFinder est un plugin [EDMarketConnector](https://github.com/EDCD/EDMarketConnector) pour les
explorateurs. Il cherche les systèmes que personne n'a encore découverts, ou seulement en partie,
autour de toi et sur ta route, et affiche en jeu ce qui reste à faire là où tu es.

**[Télécharger la dernière version](https://github.com/firstfinder-ed/FirstFinder/releases/latest)** · [Installation](#installation) · [Changements](CHANGELOG.fr.md)

## Dans le cockpit

FirstFinder dessine ses cartes par-dessus le jeu, à gauche, sans autre plugin. Ici, juste après un saut dans un système connu qui a cinq planètes à bio :

<img src="docs/images/overlay-exploration.jpg" alt="Les cartes de FirstFinder sur le cockpit" width="100%">

<table>
<tr>
<td width="292" valign="top"><img src="docs/images/card-system.png" alt="Carte Système" width="292"></td>
<td valign="top">
<b>Système</b><br><br>
L'étoile, les planètes par type, puis la bio : <b>jusqu'à 7,8 M cr</b> à gagner ici. Chaque ligne
est une planète : <code>2 0/1 ≤1,9 M (+carto 55 k) : Bacterium (2)</code> veut dire planète 2,
aucune espèce prélevée sur 1, jusqu'à 1,9 M, plus 55 k pour la cartographier, deux espèces de
Bacterium possibles.<br><br>
La dernière ligne additionne les scans de planètes encore à faire et ce qu'ils rapportent.
</td>
</tr>
</table>

<table>
<tr>
<td width="360" valign="top"><img src="docs/images/card-to-discover.png" alt="À découvrir près de toi" width="360"></td>
<td valign="top">
<b>À découvrir près de toi</b><br><br>
Les systèmes à moins de 100 al, du plus proche au plus loin. <b>○ Non découvert</b> : connu des
bases mais jamais revendiqué, la première découverte peut encore être à toi. <b>◐ Partiel</b> :
quelqu'un est passé, mais ici 5 planètes à signaux n'ont jamais été cartographiées.<br><br>
<kbd>Ctrl</kbd>+<kbd>1</kbd> à <kbd>5</kbd> copie un nom, prêt à coller dans la carte galactique.
</td>
</tr>
</table>

<table>
<tr>
<td width="360" valign="top"><img src="docs/images/card-to-discover-2.png" alt="Systèmes inconnus" width="360"></td>
<td valign="top">
Plus loin, les systèmes <b>★ Inconnu</b> sont des noms calculés à partir de la grille de la
galaxie, qu'aucune base ne connaît : <kbd>Alt</kbd>+<kbd>1</kbd> les copie. La <b>chance d'être
vierge</b> vient de tes propres arrivées et de la densité du secteur.
</td>
</tr>
</table>

<table>
<tr>
<td width="288" valign="top"><img src="docs/images/card-route.png" alt="Carte Itinéraire" width="288"></td>
<td valign="top">
<b>Itinéraire</b><br><br>
Les prochaines étapes vers la destination (ici Sol), avec ce qu'il faut y faire : <b>NEUTRON</b>,
écoper d'abord le cône, puis un saut boosté.<br><br>
<kbd>Maj</kbd>+<kbd>1</kbd> à <kbd>3</kbd> copie une étape. La dernière ligne résume le voyage :
2 721 al en 20 sauts.
</td>
</tr>
</table>

## Ça vaut le détour

Dans un système avec un monde aquatique à anneaux, la carte <b>À voir</b> classe ce qui vaut le détour, en trois niveaux.

<img src="docs/images/ringed-world.jpg" alt="Monde aquatique à anneaux" width="100%">

<table>
<tr>
<td width="386" valign="top"><img src="docs/images/card-worth-a-look.png" alt="Carte À voir" width="386"></td>
<td valign="top">
<b>★★★</b> incontournable : sites Guardian et Thargoid, Titans, signaux non humains, phénomènes
stellaires notables. Seuls ceux-là sonnent.<br>
<b>★★</b> rare : mondes telluriques, aquatiques et à ammoniaque, terraformables, trous noirs,
étoiles à neutrons, Wolf-Rayet et autres étoiles exotiques.<br>
<b>★</b> curiosité : mégavaisseaux, balises touristiques, émissions de haute qualité, orbites très
serrées, anneaux vus du sol, atmosphères à oxygène.<br>
Les niveaux ne se mélangent jamais ; dans un niveau, le plus intéressant d'abord, puis le plus proche.<br><br>
Repliée, la carte tient sur une ligne avec le meilleur point. L'overlay montre 10 points au plus :
le bouton <b>À voir</b> de la fenêtre EDMC les liste tous.<br><br>
La distance en secondes-lumière dit combien de temps durera le trajet en supercroisière. Tu sais
où aller avant de quitter l'étoile d'arrivée.
</td>
</tr>
</table>

## La bio, prélèvement par prélèvement

<img src="docs/images/bio-sampling.jpg" alt="Prélèvement de bio à pied" width="100%">

À pied ou en SRV, le radar <b>Surface</b> apparaît en haut à droite. Il montre où tu as fait chaque prélèvement et la distance à respecter avant le suivant, qui dépend du genre.

Dans les lignes bio, chaque nom d'espèce est écrit dans la couleur de la plante à chercher au sol : prévue d'après l'étoile (ou les éléments de la planète), puis celle notée par le jeu après ton premier prélèvement. Quand plusieurs couleurs sont possibles, le nom reste blanc, avec une petite pastille par couleur.

<table>
<tr>
<td width="50%" valign="top" align="center"><img src="docs/images/radar-red.png" alt="Radar en rouge"></td>
<td width="50%" valign="top" align="center"><img src="docs/images/radar-green.png" alt="Radar en vert"></td>
</tr>
<tr>
<td valign="top"><b>Trop près.</b> Recepta Conditivus demande 150 m entre deux prélèvements. Après le premier, le cercle reste rouge : <i>2 m / 150 m : encore 148 m</i>.</td>
<td valign="top"><b>Tu peux prélever.</b> Bacterium demande 500 m. Ta traînée en points bleus t'a mené à 1,8 km du prélèvement ① et le radar dit <i>prélève !</i>. Les pastilles en haut à droite comptent les prélèvements : 1 sur 3.</td>
</tr>
</table>

La carte Système liste les espèces possibles de chaque planète avec leur valeur : tu choisis la planète où se poser avant de quitter l'orbite.

## Dans la fenêtre d'EDMC

<p align="center"><img src="docs/images/edmc-window.png" alt="Fenêtre EDMC" width="566"></p>

EDMC affiche les mêmes listes en texte, avec les commandes.

<b>Destination</b> : tape un système, choisis le mode (Auto, Rapide, Économique, Neutrons) puis <b>Calculer</b>. L'itinéraire passe par des systèmes à découvrir en route : ici 6 non découverts et 2 partiels en 14 sauts.

<b>Partir explorer</b> et <b>Carte</b> ouvrent les fenêtres ci-dessous. <b>À voir</b> liste tous les points d'intérêt du système où tu es. <b>Plus ▾</b> contient l'historique des itinéraires et l'analyse complète.

## Partir explorer

Tu ne sais pas où aller ? Cette fenêtre colore la galaxie du peu parcouru (vert) au très fréquenté (rouge) et propose trois voyages.

<img src="docs/images/explore-map.png" alt="Partir explorer" width="100%">

<b>1 Proche</b> : un système probablement vierge à quelques milliers d'années-lumière (ici 6 973 al, 15 % de chances).<br>
<b>2 Moyen</b> et <b>3 Lointain</b> : des voyages d'environ 10 000 et 40 000 al par des secteurs peu parcourus, en aller simple ou en boucle.<br>
<b>4 Manuel</b> : clique n'importe où sur la carte.<br><br>
<b>Précédent / Suivant</b> parcourt d'autres propositions, <b>Y aller</b> remplit la destination et calcule l'itinéraire.

## Vendre au plus près

<p align="center"><img src="docs/images/sell-nearest.png" alt="Vendre au plus près" width="720"></p>

Quand la soute est pleine de données : la <b>station</b> et le <b>porte-vaisseaux</b> les plus proches qui rachètent à la fois l'exploration (Cartographie universelle) et la bio (Vista Genomics), avec une plateforme assez grande pour ton vaisseau.

La carte place toi, la station, le porte-vaisseaux et Sol. <b>Y aller</b> calcule l'itinéraire. Un porte-vaisseaux appartient à un joueur : il a pu bouger depuis la date affichée et prendre une taxe.

## Installation

1. Il faut Windows et EDMarketConnector 6 ou plus récent (testé avec EDMC 6.1.2).
2. Télécharge `FirstFinder-x.y.z.zip` dans la [dernière version](https://github.com/firstfinder-ed/FirstFinder/releases/latest).
3. Dans EDMC : Fichier > Paramètres > Plugins > « Ouvrir » pour ouvrir le dossier des plugins.
4. Décompresse l'archive dans ce dossier : tu dois obtenir un dossier `FirstFinder` qui contient
   `load.py` et le dossier `firstfinder`. Le nom du dossier ne doit contenir ni tiret ni point
   (règle d'EDMC).
5. Relance EDMC. Les réglages sont dans Fichier > Paramètres > FirstFinder : mode Simple par
   défaut, mode Avancé pour tout voir. L'aide complète est dans les réglages.

**Mise à jour** : remplace `load.py`, `L10n` et le dossier `firstfinder`, sans toucher au
sous-dossier `donnees` : il garde tes analyses, itinéraires et réglages appris.

Aucun autre plugin n'est nécessaire. EDMCModernOverlay (ou EDMCOverlay) ne sert qu'au mode
overlay « legacy », facultatif ; par défaut, FirstFinder dessine son propre overlay.


## Réglages

<table>
<tr>
<td width="390" valign="top"><img src="docs/images/settings-simple.png" alt="Réglages" width="390"></td>
<td valign="top">
Fichier > Paramètres > FirstFinder. Le <b>mode Simple</b> garde l'essentiel :<br><br>
<b>Ce que tu cherches</b> : systèmes non découverts, bio jamais cartographiée, signaux sur des planètes jamais visitées, anneaux.<br>
<b>Affichage en jeu</b> : côte à côte en haut ou empilées à gauche, taille du texte. Dans la carte galactique, les bandeaux restent cachés pour ne pas couvrir les icônes de la carte : tiens Ctrl, Alt ou Maj pour les voir, à gauche.<br>
<b>Bandeaux affichés</b> : chaque carte peut être masquée.<br>
<b>Trajet</b> : combien de détours, étoiles écopables seulement, copie du prochain système à l'arrivée.<br>
<b>Étoiles acceptées</b> (Avancé > Itinéraire) : les classes d'étoile gardées pour la bulle, les boxels devinés (Alt+1), les détours et le saut auto. Un système trouvé dont l'étoile est refusée est sauté, le nom suivant est essayé. Dans les zones de naines brunes, coche L, T et Y, sinon Alt+1 ne trouve rien.<br>
<b>Sons</b> et les <b>raccourcis</b> à connaître.<br><br>
Le mode <b>Avancé</b> montre tout le reste, rangé par sujet, avec l'aide complète.<br><br>
FirstFinder est gratuit. Le lien <b>♥ Soutenir</b> en haut des réglages ouvre sa page Ko-fi si tu veux aider.
</td>
</tr>
</table>

## Options expérimentales

Réglages > Avancé > Expérimental regroupe ce qui appuie sur des touches du jeu à ta place : saut
auto après chaque arrivée, recherche de boxels en chaîne dans la carte galactique, collage
du boxel suivant après une étoile non ravitaillable, détecteur
automatique, FSS automatique, fermeture d'urgence du jeu. Le contrat de licence et le guide de
modération de Frontier interdisent en principe l'automatisation : ces options sont désactivées
par défaut et s'utilisent à tes risques. Tout le reste de FirstFinder lit seulement le journal
du jeu, l'écran (barre du FSS) et des bases publiques (EDSM, Spansh, EDAstro).

FirstFinder n'est ni affilié à Frontier Developments ni approuvé par elle.
Elite Dangerous est une marque de Frontier Developments plc.

## Données et vie privée

Tous les fichiers du plugin (analyses de bulle, systèmes connus, itinéraires) restent dans le
sous-dossier `donnees` du plugin. FirstFinder n'envoie aucune donnée personnelle : il interroge
seulement des services publics (EDSM, Spansh, EDAstro) sur des systèmes, avec des limites de
requêtes pour ménager leurs serveurs.

## Licence

FirstFinder est un logiciel libre sous licence GNU GPL version 3 (voir [LICENSE](LICENSE)).
Liste des changements : [CHANGELOG.fr.md](CHANGELOG.fr.md).

## Crédits et licences des éléments repris

FirstFinder est écrit pour ce projet ; les données et idées suivantes viennent de la
communauté, avec leurs licences :

| Élément | Origine | Licence |
|---|---|---|
| `ressources/fsd.json` (FSD, boosters guardian) | EDCD coriolis-data | MIT |
| `ressources/bio_rules.json` (règles d'apparition des espèces) | EDMC-BioScan, distribué par ED Outrider | GPL-2.0-or-later |
| Carte des régions (dans `bio_rules.json`) | EliteDangerousRegionMap | MIT |
| `ressources/bio_colours.json` (couleurs des variantes) | EDMC-ExploData | GPL-2.0-or-later |
| `ressources/bio_prix.json` (prix Vista Genomics) | table d'ED Outrider | GPL v3 |
| Façon d'évaluer les règles bio (`biorules.py`, réécrit) | ED Outrider, qui suit BioScan | GPL v3 |
| Formule de valeur cartographique | EDDiscovery | Apache 2.0 |
| Secteurs de la galaxie, systèmes connus | EDAstro (service en ligne) | — |
| Données des systèmes | EDSM, Spansh (services en ligne) | — |

Merci à leurs auteurs.

## Pour aller plus loin

<details>
<summary>Détails techniques (données locales, organisation du code, conformité EDMC, calculs)</summary>

### Données locales

Les fichiers du plugin (analyses de bulle, systèmes connus, verdicts, itinéraires) sont dans
le sous-dossier `donnees/` du plugin. Au premier démarrage, les anciens fichiers
`firstfinder_*` du dossier d'EDMC y sont déplacés.
À chaque démarrage, une purge garde dans les fichiers de bulle seulement les systèmes non
découverts, partiels et bio encore utiles (un système que tu as déjà vu n'est gardé que s'il
lui reste une planète bio que tu n'as pas cartographiée), retire la liste des systèmes déjà
scannés, supprime les fichiers vides et les sondes de débogage.

### Organisation du code

`load.py` ne contient que les points d'entrée EDMC. Le code est dans `firstfinder/` :

| Module | Rôle |
|---|---|
| `constants` | constantes, clés de réglages, thèmes, valeurs par défaut |
| `core` | état partagé, journal, accès aux réglages, notifications |
| `keys` | analyse et libellés des touches |
| `net` | limiteur de requêtes par serveur, session HTTP |
| `store` | fichiers locaux (connus, introuvables, dispositions par vaisseau) |
| `scoring` | pertinence, étoiles, portée de saut, carburant |
| `filters` | systèmes partiels : catégories d'objets restant à découvrir |
| `biorules` | estimation exobiologie (espèces possibles et prix) et valeur scan + cartographie ; données dans `ressources/` |
| `radar` | radar de surface : distance entre prélèvements bio (cercle du genre) et trajet parcouru |
| `sons` | petits sons de découverte : bio trouvée au FSS, planète tellurique / aquatique / ammoniaque scannée |
| `interet` | points d'intérêt du système actuel (carte « À voir ») : signaux du système, signaux sur les planètes, planètes remarquables, étoiles rares ; relus dans le journal |
| `clip` | presse-papiers sans historique Windows (Win+V) ; vidé à l'arrivée dans le système copié |
| `itineraire` | itinéraire saut par saut : Spansh ou carte galactique, détours par systèmes à découvrir, carburant, sauvegarde et rejeu ; données FSD dans `ressources/fsd.json` |
| `chances` | chances qu'un système sans corps connu soit vraiment non découvert : taux par distance à Sol, masse et zone, lus dans les journaux du jeu et appris à chaque arrivée (`donnees/chances.json`) ; densité Spansh pour Partir explorer |
| `sources` | EDSM, Spansh, EDAstro, Outrider |
| `scan` | analyse de la bulle, fermeture d'urgence |
| `verify` | boxels devinés et vérification dans les bases |
| `route` | itinéraire, destination, listes de systèmes |
| `inputsim` | envoi de touches au jeu (collage, saisie) |
| `binds` | touches du joueur lues dans les fichiers .binds du jeu |
| `fenetre` | barre de commandes de la fenêtre EDMC : destination, mode, saut auto, menu « Plus » |
| `bulles` | bulles d'aide au survol des boutons |
| `secteurs` | secteurs de la galaxie d'EDAstro (systèmes connus), note de virginité, noms de boxels depuis des coordonnées |
| `voyage` | grand voyage : chaîne de secteurs vierges suivie avec la route du jeu |
| `voyage_fenetre` | ancienne fenêtre du grand voyage (plus ouverte depuis 0.73.0, gardée pour revenir en arrière) |
| `carte_explorer` | fenêtre « Partir explorer » : carte de la galaxie (zoom, survol), 3 voyages proposés avec Précédent / Suivant, point manuel |
| `autotarget` | ciblage automatique : trace dans la carte galactique la route vers la prochaine étape |
| `actions` | actions des raccourcis |
| `hotkeys` | raccourcis clavier globaux (Windows) |
| `honk` | détecteur de découverte automatique |
| `gamestate` | processus du jeu, fenêtre active, vaisseau |
| `overlay` | contenu de l'overlay, EDMCOverlay |
| `native` | overlay intégré (cartes arrondies) |
| `display` | fenêtre principale d'EDMC |
| `analysis` | analyse copiable, aide, rapport développeur |
| `prefs` | fenêtre de réglages |
| `plugin` | démarrage, arrêt, journal, tableau de bord |

Un module n'importe en tête de fichier que des modules situés avant lui dans ce tableau ;
les rares appels vers un module situé après sont importés à l'intérieur de la fonction.

### Conformité avec PLUGINS.md (EDCD/EDMarketConnector)

- Points d'entrée : `plugin_start3`, `plugin_stop`, `plugin_app`, `plugin_prefs`,
  `prefs_changed`, `journal_entry`, `dashboard_entry`.
- Import des modules du plugin en relatif (`from .firstfinder import …`), avec repli vers
  un import de premier niveau pour un EDMC qui charge `load.py` seul.
- Journal : `logging.getLogger(f"{appname}.{nom du dossier du plugin}")`.
- Version : `VERSION` et `__version__`.
- Vaisseau, portée et réservoir lus dans le paramètre `state` fourni par EDMC (y compris
  l'événement `StartUp`), sans lire le journal ni les attributs internes de `monitor`.
- Drapeaux de `Status.json` via `edmc_data` (valeurs par défaut si absent).
- Requêtes via `timeout_session`, réglages préfixés `firstfinder_`, aucun appel Tk hors du
  thread principal (seul `event_generate` part des threads, jamais pendant l'arrêt).
- `plugin_stop` arrête et attend les threads.

### Valeur des bios et des planètes

Pour chaque planète à signaux bio dont les genres sont inconnus, FirstFinder liste les espèces
possibles avec leur prix (Vista Genomics, sans le bonus ×5 du premier pas), par genre, et donne
un plafond : le genre le plus rentable par signal. Il donne aussi la valeur de la planète
scannée puis cartographiée à la sonde (déjà découverte, sans première cartographie).

`biorules.py` est écrit pour FirstFinder ; sa façon d'évaluer les règles suit ED Outrider
(GPL v3), qui suit le plugin BioScan. Données de la communauté dans `ressources/` : règles
d'apparition d'EDMC-BioScan (GPL-2.0+) et carte des régions EliteDangerousRegionMap (MIT),
telles qu'ED Outrider les distribue ; couleurs d'EDMC-ExploData (GPL-2.0) ; prix Vista Genomics
(table d'ED Outrider). Valeur cartographique : formule d'EDDiscovery (après la 3.3).

### Radar de surface (exobiologie)

Près d'une planète (vaisseau à basse altitude, SRV ou à pied), une carte « SURFACE » s'affiche
sur le jeu : plan carré quadrillé centré sur toi (nord en haut, ou cap en haut au choix), ton
vaisseau en flèche et ta traînée en points. Chaque prélèvement de l'espèce en cours est un
losange numéroté, entouré en pointillés de la distance minimale entre deux colonies de son genre
(150 m pour Frutexa, 500 m pour Bacterium, 1 km pour Electricae…) : rouge tant que tu es trop
près, vert quand le prélèvement suivant est possible. En bas : pastilles 1-3 et jauge
« distance / minimum ». Réglages : Overlay > Bio.
Les prélèvements en cours sont gardés dans
`donnees/radar_prelevements.json` et effacés après l'analyse.

### Itinéraire saut par saut

Tape une destination puis « Itinéraire » : Spansh (traceur exact) calcule le trajet avec la portée
et la consommation réelles de ton vaisseau (lues dans le Loadout du jeu), en option économique,
superchargé au départ et par les étoiles à neutrons. Une route tracée dans la carte galactique sert
aussi de trajet de base. FirstFinder y glisse ensuite des systèmes à découvrir (sans corps connu,
puis partiellement découverts), avec un budget de sauts en plus réglable (20 % par défaut), et
simule le carburant : les pleins se font sur des étoiles ravitaillables connues (« PLEIN ICI
jusqu'à N t »). Chaque itinéraire est enregistré dans `donnees/itineraires/` ; le bouton
« Itinéraires… » permet de le rejouer. Réglages : onglet Itinéraire.

Caractéristiques des FSD et des boosters guardian : EDCD coriolis-data (licence MIT).

</details>
