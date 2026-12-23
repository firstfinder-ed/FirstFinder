# Changements de FirstFinder

[English](CHANGELOG.md) · Français

## 1.2.76 — 2026-12-23

- En anglais, la ligne de l'étoile et des planètes (« F star · Planets: … ») est de nouveau en
  haut de la carte du système ; elle tombait tout en bas, et disparaissait overlay replié.
- Aide remise à jour : Carte, Ravitaillement proche, À voir, trous noirs et Wolf-Rayet,
  historique des itinéraires, mises à jour.
- Les raccourcis sont écrits dans la langue d'EDMC (« Ctrl+Maj+J » en français, « Ctrl+Shift+J »
  en anglais), les types de planètes de la ligne « Scans planètes » aussi (« métal élevé » au
  lieu de « High metal content world »), et le radar de surface a la bonne virgule. Tant que le
  jeu n'a pas donné sa langue, les noms d'espèces suivent celle d'EDMC.
- « À découvrir près de toi » : la raison de la proposition n'est plus coupée à 40 lettres.
- Des mots restés en français dans l'interface anglaise sont traduits (anneaux dans « À voir »,
  libellés de l'itinéraire). « Partir explorer » s'appelle Carte aussi dans les réglages et messages.
- Plusieurs phrases et bulles d'aide corrigées en français.

## 1.2.75 — 2026-12-23

- Saut auto : de retour dans un système à étoile à neutrons où le FSD avait déjà été
  surchargé, l’étape suivante était visée tout de suite, sans attendre la nouvelle surcharge.
  Un saut efface maintenant toujours la surcharge.

## 1.2.74 — 2026-12-23

- Chasse aux trous noirs : un probable à étoile ordinaire (TTS, B…) ne fait plus taper le boxel
  suivant par la vérification d’étoile dans la recherche de la carte, par-dessus le nom suivant
  (noms bizarres à 1 ou 2 lettres).
- Fin d’une chasse lancée pendant l’attente de surcharge sur une étoile à neutrons : l’étape
  suivante est revisée (portée ×4) au lieu d’un nouveau calcul de l’itinéraire.

## 1.2.73 — 2026-12-23
- Carte : à l'ouverture, la vue est cadrée sur l'itinéraire actuel (ta position et les étapes restantes, jusqu'à la fin).

## 1.2.72 — 2026-12-23
- Le bouton « Ravitaillement au plus près » devient « Ravitaillement proche » et change de place avec « Carte » : « Carte » est à droite de ✕, « Ravitaillement proche » sur la deuxième ligne.

## 1.2.71 — 2026-12-23
- Boutons renommés : « Carte » (vendre au plus près) devient « Ravitaillement au plus près », et sa fenêtre s'appelle « Ravitaillement proche ». « Partir explorer » devient « Carte ».
- Dans la carte, un titre « Itinéraire » est ajouté au-dessus de Proche, Moyen, Lointain et Manuel.

## 1.2.70 — 2026-12-23
- Carte « Partir explorer » : tout l'itinéraire actuel est tracé (étapes faites en sombre, reste en rose, prochaine étape cerclée), avec le nombre d'étapes et la distance restantes. La fin de l'itinéraire reste marquée.
- Fenêtre des itinéraires enregistrés : l'itinéraire sélectionné s'affiche sur une carte (départ, étapes, fin). Molette pour zoomer, glisser pour se déplacer, double-clic pour revoir le trajet entier.

## 1.2.68 — 2026-12-22

- Carte « Partir explorer » : la fin de l'itinéraire en cours est affichée (carré rose avec son
  nom et sa distance, pointillé depuis ta position).

## 1.2.67 — 2026-12-22

- Fenêtre des trous noirs : une seule liste avec les trous noirs et Wolf-Rayet trouvés par
  FirstFinder (gardés) et ceux déjà découverts par les joueurs (Spansh, à moins de 500 al).
  Chaque ligne écrit la sorte (Trou noir / Wolf-Rayet) et un badge NON DÉCOUVERT / DÉJÀ
  DÉCOUVERT / VISITÉ PAR TOI. Deux cases, « Non découverts » et « Déjà découverts », filtrent la
  liste (retenues). ✕ retire une étoile trouvée de la liste.

## 1.2.66 — 2026-12-22

- Chasse aux trous noirs (Alt+n sur un probable) : une lettre de masse dont la chance apprise
  est sous 2 % est sautée (les boxels f en ce moment), 2 noms au plus par boxel et 15 noms au
  plus par chasse (avant : 40). Le 22/12, 30 des 39 noms étaient des boxels f à 1 %.
- Chaque trou noir et chaque Wolf-Rayet vus par le jeu sont maintenant gardés (fichier de
  données), même après une relance ; pas encore visités, ils reviennent dans « À découvrir
  près de toi ».
- « Y aller » sur un trou noir ou une Wolf-Rayet de la fenêtre des trous noirs trace un
  itinéraire rapide (sans autoroute à neutrons, pas économique), sans changer le réglage.

## 1.2.65 — 2026-12-22

- Le panneau de fin de chasse « AUCUN TROU NOIR NI WOLF-RAYET TROUVÉ » reste maintenant
  vraiment affiché au moins 3,5 s (le temps où il est masqué, carte galactique ou jeu en
  arrière-plan, ne compte pas). L’itinéraire reprend seulement après. « TROU NOIR TROUVÉ »
  reste affiché au moins 3 s.

## 1.2.64 — 2026-12-22

- Saut auto, carburant : sur une étoile à neutrons, le contrôle du carburant tournait avant la
  surcharge et jugeait le saut boosté « en plusieurs sauts » : il était sauté à chaque étoile
  (8 étoiles à neutrons de suite, 32 t → 1,8 t). Une surcharge attendue compte maintenant comme un
  saut boosté, et le détour pour écoper part quand on arriverait avec moins de deux sauts complets.

## 1.2.63 — 2026-12-22

- « Partir explorer » : les destinations sont vérifiées (autorisation) avant le départ. Un système
  refusé par le jeu (retenu dans `donnees/permis.json`), ou un nom deviné juste à côté, n'est plus
  proposé : la proposition suivante s'affiche. Une zone où Spansh connaît un système sous
  autorisation demande un second « Y aller » (tu as peut-être le permis). Limite : un système
  vierge sous autorisation est inconnu des bases, il n'est appris qu'au premier refus du jeu.

## 1.2.62 — 2026-12-22

- Le bouton « Copier #1 » (et Ctrl+chiffre dans la fenêtre EDMC) copie de nouveau dans le
  presse-papiers. Depuis la 1.2.58, rien n’était copié avec le ciblage auto. Le ciblage en jeu
  ne touche toujours pas au presse-papiers.

## 1.2.61 — 2026-12-22

- « Calculer » marche de nouveau avec la destination d'un grand voyage (la 1.2.59 gardait le
  voyage et ne calculait rien).
- Une destination refusée par Spansh (inconnue ou sous autorisation) est remplacée par le système
  connu le plus proche qui ne demande pas d'autorisation. Grand voyage : après deux refus dans le
  même secteur (zone sous autorisation), le voisin est pris dans un autre secteur, 3 essais au plus.

## 1.2.60 — 2026-12-21

- Saut auto : à l'ouverture de la carte galactique, le jeu peut retracer sa route vers une
  destination du trajet en cours (par exemple la fin d'un grand voyage). Elle était prise pour un
  détour choisi par le joueur : le saut auto se coupait et la carte restait ouverte. Le ciblage
  continue maintenant.

## 1.2.59 — 2026-12-21

- Saut auto : une longue route (des milliers d'années-lumière) peut prendre plus de 10 s au jeu.
  FirstFinder attend plus longtemps, selon la distance, et ne refait plus d'appui long, qui
  effaçait la route tout juste arrivée.
- « Calculer » avec la destination d'un grand voyage garde le voyage (avant : remplacé par un
  trajet Spansh vers le système connu le plus proche).
- Grand voyage : une étape que le jeu ne trace pas (nom deviné absent, ou système sous
  autorisation) est remplacée par le système connu de Spansh le plus proche (150 al au plus),
  puis visée.

## 1.2.58 — 2026-12-21

- Le presse-papiers n'est plus utilisé par le ciblage auto : les noms de systèmes sont tapés en
  caractères Unicode dans la recherche de la carte galactique (pas de « @ », même en AZERTY), et
  Alt+n ne copie plus le nom. Maj+1 tape le dernier nom quand il n'est pas dans le presse-papiers.

## 1.2.57 — 2026-12-21

- Le saut auto visait des étapes déjà passées : après le remplacement d'une étape, une nouvelle
  visée pouvait partir pendant le saut, ou depuis un trajet déjà remplacé. Cette visée en plus
  (1.2.53) est retirée ; l'arrivée dans le système d'origine d'une étape remplacée compte
  toujours.
- Étoile à neutrons : à l'arrivée, avant la surcharge, une étape à 0,3 al au-delà de la portée
  surchargée lançait un nouveau calcul qui ignorait la surcharge. La décision attend maintenant
  la surcharge, avec 1 % de tolérance ; si l'étape est vraiment hors de portée, le trajet est
  recalculé avec la surcharge.

## 1.2.56 — 2026-12-21

- Route tardive vers un probable ordinaire alors que le saut auto est arrêté : la cible du jeu
  d'avant la chasse est retracée (sinon un message demande de choisir une autre destination).
  Avant, la route tardive restait et pouvait être suivie par erreur.
- Une route tardive est aussi reconnue après une relance d'EDMC.

## 1.2.55 — 2026-12-21

- Une route tracée en retard par le jeu vers un probable ordinaire (souvent à la réouverture de
  la carte galactique) est maintenant remplacée : l'étape suivante de l'itinéraire est tracée par
  l'appui long (nouvelle route) au lieu d'être seulement visée, et le jeu ne revient plus à la
  route tardive.

## 1.2.54 — 2026-12-21

- Saut auto coupé par erreur : quand un nom était introuvable, l'icône « Cibler le système »
  pouvait viser le prochain saut de la route déjà tracée dans le jeu, ce qui était pris pour un
  détour choisi par toi. Tous les systèmes de cette route comptent maintenant comme ceux de
  FirstFinder.
- Saut auto repris hors du trajet, près de la destination : la destination était prise pour
  déjà atteinte et rien n'était visé. La destination est maintenant visée ; s'il ne reste
  aucune étape, un message le dit.

## 1.2.53 — 2026-12-21

- Le saut auto s'arrêtait après l'arrivée dans une étape qui venait d'être remplacée (par une
  étoile ravitaillable) : l'ancienne étape était encore visée, et à l'arrivée FirstFinder ne la
  reconnaissait plus. L'arrivée dans le système d'origine d'une étape remplacée compte
  maintenant, et quand l'étape suivante est remplacée, le saut auto vise la nouvelle.

## 1.2.52 — 2026-12-21

- Saut auto sur une étoile à neutrons : à l'arrivée, avant la surcharge, l'étape suivante (saut
  boosté) était jugée hors de portée et un nouveau calcul d'itinéraire partait. La visée
  l'attendait, environ 20 secondes après la surcharge. La surcharge à venir compte maintenant :
  la visée revient à environ 3 secondes après.

## 1.2.51 — 2026-12-21

- Le saut auto ne repartait pas : le calcul de l'itinéraire attendait derrière les nombreuses
  vérifications de noms envoyées à Spansh (étoiles rares probables). Les calculs d'itinéraire
  passent maintenant en premier. Si Spansh échoue ou est en pause, le saut auto vise quand même
  l'étape prévue (le jeu trace les sauts intermédiaires).

## 1.2.50 — 2026-12-21

- Saut auto sur une étoile à neutrons qui n'est pas une étape à neutrons du trajet (mode Auto,
  système de remplacement) : il visait tout de suite l'étape suivante. Il attend maintenant la
  surcharge du FSD, comme sur un trajet à neutrons, puis recalcule avec un premier saut boosté
  et vise environ 3 secondes après la surcharge.

## 1.2.49 — 2026-12-21

- Les probables déjà essayés et introuvables dans le jeu ne sont plus reproposés après une
  relance d'EDMC (avant, ils n'étaient sautés que jusqu'à la relance).
- Ce qui est appris sur le collage des noms dans la carte galactique est gardé entre deux
  relances. Avant, après chaque relance, chaque probable était collé puis retapé lettre par
  lettre (~21 s par nom).

## 1.2.48 — 2026-12-21

- Nouvelle case « Portée automatique » sous la portée des probables (décochée par défaut). La
  portée part alors de 500 al, monte de 100 al toutes les 30 s quand les vérifications des bases
  sont au calme, et redescend (jusqu'à 300 al) quand elles saturent. Le réglage de portée devient
  le maximum.

## 1.2.47 — 2026-12-21

- Trous noirs / Wolf-Rayet probables : la portée se règle dans Réglages > À découvrir (100 à
  1000 al, 1000 par défaut ; avant, 500 al fixe). Deux fois plus de boxels f, g, h guettés à 1000 al.

## 1.2.46 — 2026-12-21

- Réglages > À découvrir : les trous noirs et les Wolf-Rayet ont chacun deux cases, « non
  découverts » et « déjà découverts ». Coche l'une ou les deux. Les déjà découverts (le plus
  proche à moins de 500 al, d'après Spansh, ou vus par le jeu) s'affichent en gris sur la ligne
  étoile rare. Par défaut : non découverts seulement, comme avant. Pas de son pour une sorte dont
  la case « non découverts » est décochée.

## 1.2.45 — 2026-12-21

- Après une chasse aux trous noirs / Wolf-Rayet (Alt+n sur une ligne probable) sans étoile rare
  et sans itinéraire à reprendre, la cible du jeu d'avant la chasse est visée de nouveau. Avant,
  la route du jeu menait encore à la dernière étoile ordinaire trouvée (souvent une étoile B).

## 1.2.44 — 2026-12-21

- Quand une chasse aux trous noirs / Wolf-Rayet (Alt+n sur une ligne probable) a essayé tous les
  noms sans en trouver, la carte galactique se ferme toute seule, même si tu l'avais ouverte, et un
  panneau « AUCUN TROU NOIR NI WOLF-RAYET TROUVÉ » donne le nombre de noms essayés pendant
  3,5 secondes. Puis le saut auto de l'itinéraire reprend.
- Un probable lointain (plusieurs sauts) peut voir sa route tracée par le jeu bien après que
  FirstFinder l'a abandonné. Cette route tardive remplaçait ton itinéraire. Désormais : si elle
  mène à un trou noir ou une Wolf-Rayet, un panneau « TROU NOIR TROUVÉ » s'affiche, la route du jeu
  est gardée et le saut auto se met en pause ; sinon la route tardive est ignorée et ton itinéraire
  reste. Les chances apprises sont corrigées (le nom n'était pas « introuvable »).

## 1.2.43 — 2026-12-21

- Quand une chasse aux trous noirs / Wolf-Rayet se termine sans en trouver (plus de probables,
  nouvel appui sur la touche, ou carte galactique fermée), le saut auto de l'itinéraire reprend
  tout seul. Si une étoile rare est trouvée, le saut auto reste en pause pour que tu y ailles.

## 1.2.42 — 2026-12-21

- Les trous noirs / Wolf-Rayet probables sont vérifiés bien plus vite : ils passent en tête de la
  file, devant les systèmes devinés ordinaires, et la réponse de Spansh suffit (EDSM, limité à 20
  requêtes par minute et partagé avec les recherches de bulle, était le goulot).

## 1.2.41 — 2026-12-21

- Un trou noir / Wolf-Rayet probable encore « vérification… » se vise maintenant avec son
  raccourci : avant, la touche ne faisait rien tant que les bases n'avaient pas répondu (seulement
  un message dans la fenêtre d'EDMC).

## 1.2.40 — 2026-12-21

- Les trous noirs / Wolf-Rayet probables pouvaient rester « vérification… » sans fin : ils étaient
  retirés de la file de vérification à chaque saut (trop loin du nouveau système) et refusés
  quand la file était pleine. Ils y restent maintenant et passent en premier.
- Chasse encore plus rapide : quand un nom n'existe pas, l'appui long efface la route déjà tracée ;
  FirstFinder le prend aussitôt comme réponse au lieu d'attendre, et se contente de retracer ta route.

## 1.2.39 — 2026-12-21

- Chasse aux trous noirs / Wolf-Rayet plus rapide : pour chaque probable, l'attente des
  résultats de la recherche est de 1,2 s au plus et celle de la caméra de la carte de 1,5 s (au
  lieu de 3,5 s au plus et 3 s).

## 1.2.38 — 2026-12-21

- Chasse aux trous noirs / Wolf-Rayet : le raccourci de la ligne probable (Alt+2) essaie
  maintenant les probables l'un après l'autre jusqu'à trouver un trou noir ou une Wolf-Rayet,
  jusqu'à la fermeture de la carte, ou jusqu'à un nouvel appui sur la même touche (40 noms au
  plus). Une étoile ordinaire est sautée au lieu de garder la route.
- Plus rapide : quand un numéro n'existe pas dans un boxel (par exemple « f0 »), les numéros
  suivants ne sont plus essayés, et chaque probable attend 2,5 s la réponse du jeu au lieu de 4 s.

## 1.2.37 — 2026-12-21

- Boxels devinés : après un nom sans tiret comme « Pha Aeb OA-Z b0 », le nom suivant était
  deviné « b0-1 », qui n'existe pas (environ 70 s perdues à le viser). C'est maintenant « b1 ».

## 1.2.36 — 2026-12-20

- Ciblage auto : le nom du système est maintenant collé (Ctrl+V) dans la recherche de la carte
  galactique au lieu d'être tapé lettre par lettre, ce qui insérait parfois des caractères
  parasites comme « @ ». Si le jeu ignore le collage, le nom est retapé, et FirstFinder retient
  la méthode qui marche.
- Trous noirs / Wolf-Rayet probables : un nom que le jeu ne confirme pas est seulement sauté
  jusqu'à la relance d'EDMC ; tout son boxel n'est plus écarté pour de bon.
- Carte galactique : quand tu cliques sur un trou noir ou une Wolf-Rayet (par exemple avec le
  filtre par type d'étoile de la carte), un bandeau dit aussitôt s'il est NON DÉCOUVERT (avec son
  son), DÉJÀ DÉCOUVERT, ou encore en vérification.
- Probables : un seul essai par Alt+n. Chaque probable visé est noté (introuvable, étoile
  ordinaire, trou noir / Wolf-Rayet) et FirstFinder apprend la vraie chance de chaque lettre de
  masse ; la ligne l'affiche (≈30 %) et la meilleure chance passe en premier.

## 1.2.35 — 2026-12-20

- Carte itinéraire : sur une étape de plusieurs sauts (par exemple vers une étoile rare), le
  nombre de sauts restants restait figé jusqu'à l'arrivée (5 sauts tout du long). Il est
  maintenant recompté depuis ta position après chaque saut.

## 1.2.34 — 2026-12-20

- Sons trou noir et Wolf-Rayet : ils partent quand l'étoile est vraiment listée non découverte
  (inconnue des bases), et plus dès que le jeu la montre. Une étoile visée ou sur une route
  tracée dans la carte galactique sonne dès la fin de la vérification, même overlay masqué.

## 1.2.33 — 2026-12-20

- À découvrir près de toi : trous noirs, Wolf-Rayet et probables n'occupent plus qu'une ligne
  (une Wolf-Rayet confirmée d'abord,
  puis un trou noir confirmé, sinon le probable le plus proche), en 2e position (Alt+2), visible même quand l'overlay est replié. Avec 3 résultats, ils
  prenaient toutes les lignes et les systèmes à découvrir disparaissaient. Le suivant arrive
  quand le premier est visité ou écarté.

## 1.2.32 — 2026-12-20

- Saut auto : une longue route (FSD surchargé) peut mettre plus de 4 secondes à se tracer ; la
  confirmation arrivait juste après et le ciblage était compté comme raté. FirstFinder attend
  maintenant jusqu'à 6 secondes une route tracée.

## 1.2.31 — 2026-12-20

- Trous noirs / Wolf-Rayet probables (Alt+n) : un nom que le jeu ne connaît pas (boxel vide) est
  écarté pour de bon et seuls d'autres probables sont essayés, 3 au plus. Avant, la recherche
  continuait avec les boxels devinés ordinaires (jusqu'à 15 noms) et la carte galactique restait
  ouverte.

## 1.2.30 — 2026-12-20

- Saut auto : un système juste au-delà de la portée (ici 82,97 al pour 82,77 al avec 8 t de
  cargaison) était pris pour atteignable en un saut et seulement visé, sans route, donc le jeu
  refusait de sauter. Le calcul de portée garde maintenant une petite marge de sécurité, et un
  système hors de portée est toujours atteint en traçant une route.

## 1.2.29 — 2026-12-20

- Trous noirs et Wolf-Rayet probables (◇ PROBABLE) guettés en permanence autour de toi : noms
  devinés des boxels f, g et h les plus proches qui touchent une sphère de 500 al, inconnus
  des bases, avec une distance approchée et les raccourcis Alt+n. La lettre de masse d'un nom
  donne la taille de son étoile principale (trous noirs connus : 36 % e, 36 % f, 20 % g, 7 % h ;
  Wolf-Rayet : 92 % h). Une fois visé, le jeu donne la vraie étoile : rare = confirmé avec son
  son, sinon écarté.
- Aide : nouveau paragraphe sur comment et à quelles conditions les trous noirs et Wolf-Rayet
  sont repérés.
- Onglet « À découvrir » : case pour les probables.

## 1.2.28 — 2026-12-20

- Saut auto : correction de la 1.2.26. Juste après un saut, une route encore tracée dans le jeu
  était abandonnée et la fin de route (hors de portée) visée directement, donc le jeu refusait
  de sauter (« carburant insuffisant »). Une route enregistrée par le jeu n'est plus jugée
  périmée que si elle date d'avant le dernier chargement du jeu.

## 1.2.27 — 2026-12-20

- Trous noirs et Wolf-Rayet à découvrir : ils passent en tête de « À découvrir près de toi »
  avec leur repère (● TROU NOIR, ✦ WOLF-RAYET). Ceux que le jeu montre (route tracée dans la
  carte galactique, système visé) et que les bases ne connaissent pas sont marqués « sans doute
  non découvert » et prennent les premiers raccourcis Alt+1, Alt+2…
- Un son pour chaque nouveau trou noir (note grave qui tombe) et chaque nouvelle Wolf-Rayet
  (deux notes claires qui montent), une seule fois par étoile.
- Nouvel onglet de réglages « À découvrir » (mode Avancé) : ce que montre la carte (non
  découverts, partiels, noms devinés, trous noirs, Wolf-Rayet, ou seulement trous noirs et
  Wolf-Rayet) et les deux sons.
- La fenêtre « Trous noirs, Wolf-Rayet » (depuis « À voir ») liste aussi les Wolf-Rayet.

## 1.2.26 — 2026-12-20

- Saut auto après une relance du jeu : la route enregistrée par le jeu (NavRoute.json) lors de
  la session précédente était prise pour une route encore tracée ; rien n'était visé et il
  fallait retracer l'itinéraire dans la carte galactique. Elle ne compte plus que si le jeu a
  vraiment une destination sur cette route.

## 1.2.25 — 2026-12-20

- Détour : quand tu vises toi-même un système hors de l'itinéraire (même pendant que le saut
  auto tape l'étape suivante), le saut auto se coupe (« Saut auto coupé : détour vers … »).
  L'itinéraire est gardé ; le raccourci « viser maintenant » le relance depuis là où tu es.
- Saut auto plus rapide : la pause entre la saisie du nom du système et le choix du résultat
  était de 3,5 s à chaque fois. Elle commence à 1,5 s et s'adapte toute seule (de 1 à 3,5 s) :
  elle raccourcit après chaque cible confirmée et s'allonge quand le jeu n'a pas confirmé.
- Carburant sur l'autoroute à neutrons : quand l'étoile à neutrons suivante est à un saut, non
  ravitaillable, et que tu y arriverais avec moins d'un saut complet de carburant, le saut auto
  vise l'étoile ravitaillable la plus proche, puis reprend l'itinéraire. (Cas vécu : 6 étoiles
  à neutrons d'affilée, de 27,8 t à 1,9 t.)
- FSS automatique : dans un système déjà découvert, il ne s'ouvre que s'il manque des corps
  dans les bases. Avant, il s'ouvrait dans presque tous les systèmes connus.
- Overlay : masqué dès qu'une autre fenêtre est active. Le jeu est reconnu à sa propre fenêtre,
  plus à son titre (un dossier ou une page web nommés « Elite Dangerous » gardaient l'overlay).
- « À voir » : un mégavaisseau affiche son nom et sa distance depuis l'arrivée quand Spansh la
  connaît, sinon « position : panneau de navigation ».
- Fenêtre EDMC : les phrases longues passent à la ligne à la largeur de la barre de boutons
  (jusqu'à « À voir »).
- Cadres empilés (mode vertical, carte galactique) : le bordereau du système est aussi large
  que les cadres du dessous.
- Mises à jour : une fois par jour au plus, FirstFinder regarde la dernière version sur GitHub.
  Si elle est plus récente, la fenêtre EDMC le dit, et Plus ▾ > « Mettre à jour vers la
  version … » la télécharge et l'installe (ton dossier donnees est gardé, l'ancienne version
  est rangée dans donnees/maj) ; relance ensuite EDMC. Plus ▾ > « Rechercher une mise à
  jour » vérifie tout de suite.

## 1.2.24 — 2026-12-20

- Bouton « Trous noirs proches » dans la fenêtre « À voir » : les trous noirs à moins de
  500 al. « Connus de Spansh » liste ceux déjà visités ; « Vus par le jeu » liste les trous
  noirs de la route tracée dans la carte galactique ou du système visé, vérifiés dans les
  bases (« inconnu des bases : sans doute non découvert »). « Y aller » trace l'itinéraire.
- Les trous noirs non découverts ne sont dans aucune base : filtre la carte galactique par
  type d'étoile (trous noirs), puis vise-en un ou trace une route.
- « À voir » (overlay) affiche les trous noirs de la route du jeu (★★) jusqu'à ce que tu y sois.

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
