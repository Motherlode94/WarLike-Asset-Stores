# WarLike Asset Stores

Independent static asset provider. The supported flow is **Store → WarLike Library → WarLike Engine**.

- The catalog, GLBs, images, audio and original licenses live in this repository and are served on the Store origin.
- Store buttons send real bytes to Library. Library validates SHA-256 and file signatures, stores resources, owns prefab configuration and sends files into Engine.
- Store never writes Engine's IndexedDB, prefab localStorage or project state.
- Preserve the compact search/filter bar, seven desktop columns and complete model thumbnails.

`npm test` checks the provider contract. `npm run build` builds a static `dist/` from this repository. No Engine checkout or runtime is required. A one-time bootstrap workflow records the historic licensed catalog's provenance in `assets/migration-receipt.json`; it is not a runtime dependency.

The origin is `https://warlike-asset-stores.pages.dev`; Library receives at `https://warlike-library.pages.dev/store-import.html`.

## WarLike Originals (8 actual GLB files)

The `assets/free/warlike-originals/` package contains eight original low-poly modular models with per-model GLB files, SVG preview illustrations, a JSON manifest, and a CC0 declaration. They are simple prototypes intended for simulation, RTS/FPS scenery, buildings and props, not animated high-fidelity characters. The binaries are committed to this repository and are served as assets, not fabricated catalog links.


### WarLike Originals · Soldats, créatures et blindés (import depuis WarLike Engine)

`node scripts/import-warlike-collections.mjs ../WarLike-Engine` copie à l'identique les collections 3D produites dans Engine, avec leurs vignettes, et les inscrit dans `assets/free/warlike-originals/models.json` :

- `military/` : 112 soldats riggés et animés (sept armées × seize rôles) et 7 armes en objets séparés ;
- `creatures/` : slimes, gobelins, squelettes, gobelins sans équipement, et leurs 9 armes ;
- `military-vehicles/` : 14 chars et blindés en pièces indépendantes.

La boutique est proche de la limite de fichiers de Cloudflare Pages : elle ne prend que le fichier principal de chaque modèle. Restent dans Engine seulement : les niveaux de détail, les épaves, l'équipement des créatures (coiffes, paquetages) et les fusiliers en camouflage désert, urbain, hiver ou forêt (les palettes du fusilier d'origine donnent ces couleurs).

Chaque entrée garde l'identifiant du modèle dans Engine (`engineId`). Relancer le script après une mise à jour d'Engine remplace ces trois dossiers.

### WarLike Originals · Kit 2 (125 modèles, 3D + 2D + 2.5D)

`assets/free/warlike-originals/kit2/` contient 125 modèles originaux CC0, dont 38 véhicules militaires et civils à taille réelle, en dix thèmes : nature, survie, RPG, aventure, action, stratégie (RTS), simulation, militaire, ville moderne et médiéval. Chaque modèle existe en trois formes :

- un GLB low-poly à taille réelle (64 px = 1 m) qui garde sa recette procédurale, rouvrable dans **Modèle procédural 3D** de WarLike Engine ;
- un sprite 2D vu de côté (`kit2/side/`), dessiné à la même échelle que tous les autres (64 px = 1 m) ;
- un sprite 2.5D isométrique (`kit2/iso/`), qui sert aussi de vignette.

Les modèles sont listés dans `models.json` (un pack par thème) et les sprites dans `sprites.json`, affiché dans l'espace 2D. WarLike Engine est la source (`scripts/assets/build-warlike-originals.mjs`). Pour mettre le Store à jour : `node scripts/import-warlike-originals-kit2.mjs <chemin du dépôt WarLike-Engine>`.


### WarLike Originals · Personnages (20 personnages riggés et animés)

`assets/free/warlike-originals/characters/` contient 20 personnages low-poly originaux, sous licence CC0 :
- militaire : soldat, officier, tireur d'élite, mitrailleur, infirmier militaire ;
- ville et simulation : ouvrier, ingénieure, médecin, infirmière, policier, civil, civile, agriculteur ;
- aventure et RPG : aventurier, exploratrice, archère, chevalier, mage ;
- survie et action : zombie, robot humanoïde.

Chaque personnage est un GLB unique :
- **squelette** humanoïde aux noms Mixamo (`mixamorig:*`), en T-Pose, avec skin à 4 influences ;
- **12 animations** : Idle, Walk, Run, Sprint, Jump, Crouch, Sit, Attack, Aim, Carry, Interact, Death ;
- **sockets d'équipement** (mains, dos, tête, hanches) ;
- **un maillage par pièce de tenue**, qu'on peut masquer ou recolorer.

La fiche de chaque personnage dans `models.json` donne : triangles, matériaux, os, sockets, pièces, clips et taille réelle. WarLike Engine est la source (`scripts/assets/build-warlike-characters.mjs`). Pour mettre le Store à jour : `node scripts/import-warlike-characters.mjs <chemin du dépôt WarLike-Engine>` (Python et Pillow servent à découper les vignettes).

## Gameplay Store — nouveaux packs Blueprint natifs (novembre 2026)

Le rayon `extensions.html` contient désormais quatre packs supplémentaires : **Plateforme 2D** (pièces, checkpoint et sortie), **Horreur / Escape Room** (clé, console, porte, extraction), **Ferme et commerce** (graines, production, ventes) et **RTS Logistique** (mine, ressources et capture). Chaque pack est un véritable fichier JSON versionné, avec **4 à 5 recettes WarNode** utilisant les événements et actions de gameplay du moteur, et non une simple fiche sans fichier.

Les utilisateurs filtrent le rayon par **application**, **catégorie**, **mode de jeu 2D/3D** et **type de ressource** (Blueprint, préréglage ou module JavaScript). Les boutons restent honnêtes : les packs Blueprint se téléchargent puis s'importent explicitement dans Engine ; le Store **n'exécute pas** de JavaScript distant et ne prétend pas installer automatiquement un module non intégré. Le pack Plateforme exige des GameObjects Collider2D configurés comme Trigger pour ses événements de contact ; l'extension RTS gère les ressources, **pas encore le spawn physique des unités** ; les cultures de la ferme sont abstraites, sans croissance graphique automatique.

Les tests `tests/gameplay-store-packs.test.mjs` vérifient que les fichiers existent, que les ressources annoncées sont uniques, que les recettes disposent d'événements/actions compatibles et que le filtrage Web est raccordé.

## Extension shelf

`extensions.html` reads `extensions/catalog.json`, exposing downloadable ES modules and JSON resource templates for WarLike Engine, Studio, Node, Monteur and MISC. JSON presets can now be sent to their matching application using an origin-checked postMessage handshake and are installed in that application's browser localStorage. Installed presets can be enabled, disabled or removed in its `extensions.html` manager. Engine uses the animation-map preset for GLB clip matching, Studio uses mastering presets, Node loads validated graph-v2 templates, Monteur applies 720/1080p export profiles and MISC displays practice plans. These flows require a separate browser integration test after deployment. JavaScript extension modules remain **download-only** and are never remotely evaluated. Unsupported formats (for example Monteur 4K/H.264) do not become supported just by installing a JSON preset.

`npm test` includes tests that check GLB signatures, their embedded mesh/material definitions, thumbnails and extension files.

## WarLike Prototyping Kit — greybox 3D, 2D et isométrique

Le catalogue actif remplace Genre Starter par un kit de prototypage CC0 original : formes géométriques, modules de level design, mannequins statiques, véhicules proxies, nature, objets interactifs visuels, surfaces de mesure, repères, routes. Les GLB utilisent des mètres et une origine au sol. Chaque GLB possède trois projections PNG transparentes (profil, dessus, isométrie) calculées depuis les mêmes triangles à 64 px/m, avec pivot documenté dans le manifeste. La vignette 3D est la vraie projection isométrique, non un cube de substitution. Les fichiers sont générés par `scripts/generate-prototype-assets.mjs` au build sous `assets/free/warlike-genre-packs/prototype/`. Ils utilisent de nouveaux identifiants ; les fichiers et manifestes historiques restent générés aux mêmes URL, mais sont retirés des catalogues actifs. Les autres collections sont inchangées. Les mannequins et véhicules sont statiques : aucun rig, animation, collider, effet dynamique ou gameplay n'est fourni par cette première version. Les surfaces sont des meshes de mesure, pas des shaders. L'import réel Library → Engine reste à certifier en navigateur.

### STORE.P02 — Mannequins de prototypage riggés

Deux nouveaux mannequins segmentés (1,80 m et 1,65 m) complètent les 49 proxies statiques, sans changer leurs IDs. Chaque GLB contient 22 articulations nommées selon la convention Mixamo, un skin rigide à une influence par sommet, des matrices inverse-bind, une T-pose et six animations originales : Idle, Walk, Run, Jump, Crouch, Interact. Les PNG restent des vues statiques de la pose de référence. Les articulations sont volontairement mécaniques ; il ne s'agit pas de personnages à skinning organique. Le retargeting Mixamo et les parcours réels Animator, Store → Library → Engine et export Web restent à certifier. Aucun script de gameplay, aucune scène imposée.

### STORE.P03 — Sprites animés et VFX de prototypage

Six nouvelles entrées de personnages animés (deux mannequins × profil, dessus et isométrie) sont calculées depuis les véritables poses des six clips GLB, via transformations hiérarchiques des articulations. Les images d'une entrée ont une taille et un pivot communs sur l'ensemble des clips. Les trois cycles locomoteurs excluent la pose finale répétée. Les métadonnées documentent les durées et cadences sources ; le lecteur du Store conserve son contrôle manuel de cadence.

Six VFX PNG animés originaux (impulsion, impact stylisé, fumée, soin, portail, étincelles) complètent le rayon 2D, catégorie Effets. Ce sont des images transparentes, pas des shaders ni des systèmes de particules 3D. Les anciennes vues statiques et GLB restent inchangés. La validation du transfert des séquences complètes et de leur lecture dans Library et Engine reste distincte des tests de fichiers.

### STORE.P04 — Grilles et architecture modulaire

Douze nouveaux proxies statiques originaux, chacun avec ses trois vues PNG : grilles métriques 1/2/8 m, murs modulaires, angle, ouvertures de porte et fenêtre, muret, escalier avec palier, toiture, passerelle et route en angle. Les matériaux de chaque proxy statique sont recensés dans le manifeste sous `materialSlots` (index, nom et valeurs PBR réelles du GLB). Les anciennes identités, géométries et textures restent inchangées. Ces surfaces de mesure sont des maillages avec matériaux simples, non des shaders ou textures autonomes ; la modification des slots dans Engine est un chantier distinct. Les tests contrôlent les dimensions, les ouvertures et les métadonnées ; validation en navigateur à confirmer.

### STORE.P05a — Contrat de transfert Store vers Library

Les références des frames PNG et les vignettes sont résolues en URL absolues du Store avant le transfert. Les références externes ou hors du répertoire autorisé sont refusées. Le test utilise les véritables fichiers générés du Prototyping Kit et contrôle les octets, SHA-256, identité, licence, dimensions et références de toutes les animations après sérialisation JSON. Le schéma v1 est conservé. Le paquet embarque uniquement le GLB ou PNG principal : les frames référencées ne sont pas encore des dépendances binaires hors ligne. La persistance des frames, pivots, cadences et matériaux dans Library ainsi que l'instanciation et l'export dans Engine restent à traiter et tester dans leurs dépôts respectifs. Aucun résultat de certification navigateur inter-applications n'est revendiqué.

## WarLike Genre Starter — archive de compatibilité (176 assets 2D/3D)

Le script `scripts/generate-genre-models.mjs` produit **88 modèles GLB autonomes** et **88 sprites PNG transparents de 64×64 pixels** sous `assets/free/warlike-genre-packs/`. Les GLB contiennent de vrais maillages, normales et matériaux PBR simples ; le catalogue est alimenté par les manifestes générés `models.json` et `sprites.json`. Le build copie les fichiers générés vers `dist/assets/free/` avant le déploiement Cloudflare.

Onze genres couverts : guerre moderne, stratégie, simulation/restauration, horreur, survie, RPG, arcade, course, science-fiction, agriculture/construction et enquête. Chaque genre comprend huit éléments statiques ; les previews SVG des GLB sont schématiques, pas des captures de leurs meshes. **Ce sont des prototypes stylisés low-poly et des sprites procéduraux simples**, pas des personnages riggés, des animations, des textures AAA ni des objets dotés de gameplay. Leur licence est CC0-1.0, leur auteur est WarLike Originals, et les fichiers sont créés localement sans dépendance réseau.

Pour reproduire le catalogue : `npm test` puis `npm run build`. Les fichiers produits sont des ressources réelles téléchargeables que Library peut recevoir via les transferts déjà existants ; l'intégration et la jouabilité dans Engine restent à valider séparément.

## WarLike Originals 2D — collections 2D / 2.5D générées par code (décembre 2026)

`assets/free/warlike-originals-2d/` contient des collections **dessinées entièrement par code** (SVG vectoriel → PNG via `rsvg-convert`), sous licence CC0. Aucune ressource externe n'est utilisée. Le générateur et ses recettes sont dans `scripts/originals2d/` :

| Collection | Contenu | Perspective / échelle |
|---|---|---|
| `population` | 29 civils animés : métiers (BTP, ingénieure, agriculteurs, commerce, cuisine, santé, police, pompier, transport, mécanique, science, cadre), familles (2 enfants, adolescente, 2 aînés), médiéval (aventurière, marchand, forgeron, villageoise), survie (survivant, réfugiée), espace (exploratrice) | profil, 64 px = 1 m |
| `military` | 7 identités de faction inspirées (congolaise, française, américaine, russe, chinoise, ukrainienne, japonaise) × 15 rôles (fusilier, fusilier lourd, officier, commandant, tireur de précision, radio, médecin, sapeur, éclaireur, forces spéciales, équipage, pilote, antichar, antiaérien, logisticien) + le fusilier de chaque faction en forêt, désert, urbain et hiver = 133 soldats | profil, 64 px = 1 m |
| `infantry` | **WAR MILITARY COLLECTION — infanterie complémentaire.** 7 rôles × 7 factions, dans la même direction artistique que `military`. Recrue ; grenadier (lance-grenades sous le canon, clip `attack_gl`, socket `muzzle_gl`) ; mitrailleur lourd (trépied : `deploy`, `idle_deployed`, `attack_deployed`, `pack`) ; opérateur mortier (mise en batterie, chargement d'obus et tir) ; ingénieur (`repair`) ; opérateur drone (`drone_control`, `drone_launch`) ; parachutiste (`freefall`, `parachute`, `parachute_land`, socket `risers`). S'y ajoute une voile de parachute à part (`deploy`, `open`, `collapse`, toile recoloriable), qui s'attache au socket `risers` dans Engine. | profil, 64 px = 1 m |
| `artillery-topdown` | **WAR MILITARY COLLECTION — artillerie, défense antiaérienne et surveillance.** 13 systèmes : mortiers léger et lourd (positions creusées), mortier automoteur, canon et obusier tractés (affûts ouverts en `idle`, attelés en `move`, `travelRotation` 180°), artillerie sur camion, canons antiaériens fixe et mobile, systèmes sol-air courte, moyenne et longue portée, radar mobile (antenne tournante), véhicule de guerre électronique. | dessus, 32 px = 1 m |
| `aircraft-topdown` | **WAR MILITARY COLLECTION — hélicoptères, avions et drones manquants.** 6 hélicoptères (léger, reconnaissance, multirôle, transport lourd à rotors en tandem, médical, convertible à rotors basculants), 8 avions (chasseur léger, chasseur furtif, intercepteur, attaque au sol, bombardier tactique, bombardier stratégique en aile volante, avion de surveillance avec radôme tournant, ravitailleur avec perche) et 10 drones (micro, FPV, hexacoptère, octocoptère, transport, guerre électronique, combat, surveillance longue portée, furtif, relais de communication). Rotors et radôme sont des pièces séparées avec leur point de montage (x, y). | dessus, 32 px = 1 m (16 px = 1 m au-delà de 32 m, indiqué dans la feuille) |
| `naval-topdown` | **WAR MILITARY COLLECTION — forces navales manquantes.** Zodiac, vedette rapide d'attaque, navire de débarquement (rampe avant, pont à véhicules), corvette, destroyer, croiseur (canons avant et arrière séparés), porte-avions (pont oblique, îlot, appareils parqués), drone naval de surface, drone sous-marin. Proportions réelles : l'échelle de chaque feuille (32, 16, 8 ou 4 px = 1 m) est indiquée dans `pixelsPerMeter`. | dessus |
| `robots-topdown` | **WAR MILITARY COLLECTION — robots terrestres.** À roues (6×6), chenillé, quadrupède (marche animée), reconnaissance, combat (poste d'armes séparé), déminage (bras manipulateur séparé qui saisit), logistique (mule), évacuation médicale (brancard). | dessus, 32 px = 1 m |
| `vehicles-iso` | **WAR MILITARY COLLECTION MIL.07 — véhicules terrestres isométriques.** Les 50 engins terrestres des collections vues de dessus (chars, blindés, véhicules légers, camions, artillerie, défense antiaérienne, surveillance, robots), mêmes identifiants et mêmes peintures, modélisés en 3D et rendus en 2:1 : `idle`, `move`, `idle_damaged`, `move_damaged`, `destroyed` × 8 directions (`move_se`…). 34 tourelles et pièces séparées (`idle`, `attack`, `idle_damaged`, `destroyed`, `radar` × 8 directions) qui tournent indépendamment de la caisse : leur pivot est le centre de la cellule, posé sur le socket du même nom de la caisse (Sprite Socket 2D), aussi donné dans `mount.byDirection`. Sockets `exhaust` et `muzzle` (angle à l'écran). 7 préréglages de faction. | isométrique 2:1, 32 px = 1 m |
| `armor-topdown` | **WAR MILITARY COLLECTION — blindés et véhicules terrestres manquants.** 17 véhicules : char de combat principal, chasseur de chars (tourelle casemate, débattement de 24°), VCI 8×8, transport de troupes chenillé, blindé amphibie (sillage), blindé de commandement (mât et antennes), blindé du génie (lame et grue) ; jeep, jeep blindée, pickup militaire, véhicule tactique léger, MRAP, moto et quad militaires ; camions de ravitaillement, ambulance militaire et camion-atelier. États intact, endommagé et détruit. Tourelles séparées avec point de montage. 7 préréglages de peinture par faction (`factionPaints`). | dessus, 32 px = 1 m |
| `vehicles-topdown` | 47 véhicules (22 militaires : chars léger/moyen/lourd, VCI, 8×8, reconnaissance, logistique, artillerie, lance-roquettes, antiaérien, dépanneuse, hélicoptères, avions, drones, patrouilleur, transport, frégate, sous-marin ; 25 civils : voitures, services, secours, utilitaires, bus, tramway, locomotive, chantier, tracteur, deux-roues, bateau, avion de ligne, futuristes) + 13 pièces séparées (tourelles, rotors, bras de pelle) | vue de dessus, 32 px = 1 m |
| `the-unseen` | Horreur paranormale, **direction artistique propre** : proportions réalistes, trait fin bleu nuit, étalonnage désaturé et froid, grain pellicule animé, palette 256 couleurs. 3 protagonistes (enquêtrice avec lampe torche, médium avec bougie, photographe avec flash) ; 6 entités à l'anatomie propre (Dame pâle, Ombre, Rampant, Poupée, Poltergeist, Veilleur en boss) avec `idle`, `move`, `appear`, `vanish`, `attack`, `hit`, `death` (+ `summon` pour le boss) ; tileset d'intérieur abandonné (plancher `block9`, étagères `platform4`, murs de fond) ; 12 décors ; 4 couches de parallaxe nocturne ; 4 effets (apparition, brume, orbes, dissipation)  **V2** : rendu « mature » (membres effilés, articulations arrondies, plis de vêtements), fantômes à transparence progressive et déformation spectrale animée (turbulence par image), monstres organiques (peau marbrée, articulations osseuses), rythme irrégulier (`grid.durations`), tremblements, apparitions et disparitions avec saccades. **Lumières séparées des sprites** : la lampe torche, la bougie et l'appareil photo sont dessinés éteints. Chaque feuille de personnage porte des **sockets** génériques (`hand`, `head`, `body`, et `light` pour l'ampoule) : une position et une direction par image, lues par le composant **Sprite Socket 2D** d'Engine (WarLike-Engine #633). Dans l'Inspector, une Light 2D attachée au socket `light` (rotation offset 90) suit la main en Play et s'allume ou s'éteint indépendamment du sprite. Le préréglage `light2dPreset` ou `lumieres.light2d.json` complète la configuration, et les sprites `lumiere-*` (faisceau on/off, flash, halo) servent aux scènes sans éclairage. | profil, 64 px = 1 m |
| `slime-adventure` | 30 slimes (10 éléments × 3 évolutions), tileset 16×5 (5 terrains `block9`, 3 plateformes `platform4`, eau, lave, pics, échelle…), 4 couches de parallaxe bouclées, 17 décors, 46 icônes | profil, tuiles de 32 px |

**Animations.** Chaque personnage, slime ou véhicule est une seule PNG en grille et un `.sprites.json` au format **`warlike.animated.sprites.v1`**, déjà lu par Engine (`js/core/animated-sprites.js`). Civils : `idle`, `walk`, `run`, `sprint`, `jump`, `fall`, `land`, `crouch`, `interact` (main nue tendue vers l'avant), `climb`, `carry`, `gather`, `attack`, `hit`, `death`, les émotions `emote_happy`, `emote_angry`, `emote_sad`, `emote_afraid` et `talk` (et `swim` / `fly` selon le personnage).

**Expressions du visage.** Sourcils, paupières, regard et bouche composent 12 expressions : neutre, joie, colère, tristesse, surprise, peur, douleur, concentration, effort, parole ouverte ou fermée, mort. Les clips les utilisent automatiquement : clignement en `idle`, effort en `sprint`, `carry` et `climb`, surprise en `fall`, concentration en `interact`, `aim` et `reload`, colère en `attack`, douleur en `hit`, yeux fermés à la fin de `death`. Les clips d'émotion ajoutent le langage corporel, qui reste lisible sous un casque, une cagoule ou une visière. Soldats : en plus, `aim`, `crouch_aim`, `attack` (tir et flamme), `reload`, `stow` / `unstow` (arme dans le dos ou dans l'étui), `idle_unarmed`, `walk_unarmed`, `climb` et `interact` avec l'arme rangée. Pendant `death`, l'arme échappe aux mains et tombe au sol séparément du corps. Slimes : `idle`, `move`, `jump`, `fall`, `land`, `attack` (effet propre à l'élément), `hit`, `death`, `transform`. Véhicules : `idle`, `move` (chenilles, roues, sillage, réacteur), `idle_damaged`, `move_damaged` (fumée), `destroyed` (épave en feu) ; tourelles `attack` (recul et flamme), rotors `spin`.

**Pivots, collisions, échelle.** Le JSON (`warlikeOriginals`) donne le pivot normalisé (les pieds ou le centre), les pixels par mètre, l'orientation (`facing`), la taille réelle et une zone de collision recommandée. Pour les pièces de véhicule, le manifeste donne aussi `mount` (décalage par rapport au pivot de la caisse).

**Matériaux et couleurs de faction.** Chaque feuille de personnage et de véhicule est accompagnée d'un `<asset>.materials.png` : la même grille, avec R/G/B = poids des emplacements 1/2/3 (personnage : tenue ou camouflage / équipement / signe de faction ; civil : haut / bas / accessoires ; véhicule : peinture / éléments secondaires / marquages). Ce masque est obtenu par un second rendu où chaque emplacement reçoit une couleur clé, puis par une différence pixel par pixel : il suit donc exactement les images. Dans l'aperçu de `2d.html`, le panneau **Matériaux** recolore en direct (trois couleurs, ou des préréglages Rouge / Bleu / Vert / Jaune / Noir / Blanc / Désert / Forêt / Urbain / Hiver) en conservant l'ombrage, puis exporte la **variante pour Engine (.zip)**.

**Sockets (points animés).** Les feuilles des civils, des militaires et des personnages de The Unseen contiennent des `sockets` : une position et une direction pour chaque image de chaque clip, en pixels de la cellule. Engine les lit avec **Sprite Socket 2D**.
- Points disponibles : `hand` (main avant), `hand_far` (main arrière), `head`, `body` (buste), `back` (dos, emplacement de l'arme rangée), `hip`.
- Selon le personnage : `muzzle` (bouche de l'arme), `item` (outil tenu) ou `light` (lampe, bougie, caméra, torche).
- Sur une image où un point n'existe pas, sa valeur est `null`.
- N'importe quel GameObject (arme, lumière, particules…) peut suivre ces points. On peut aussi les retoucher image par image dans l'éditeur de sockets d'Engine.
- L'ajout des sockets n'a modifié aucune PNG (empreintes SHA-256 identiques), aucun identifiant et aucun clip.

**Dans Engine.** Dans l'aperçu, « ⬇ Feuille animée pour Engine (.zip) » produit le zip non compressé qu'Engine importe par `Assets → Importer mes sprites PNG (ou une feuille WarLike ANIMATED)`. L'objet créé reçoit tous ses clips (Sprite Animation 2D). Pour le tileset, il faut importer l'atlas PNG dans l'onglet TileSet (16 × 5), puis utiliser « ＋ Terrain » sur la première tuile de chaque bloc. Les origines et dispositions sont listées dans `*.atlas.json` (`tilemap2d.terrains`).

**Limites connues.**
- Le passage Store → Library → Engine transmet la PNG mais **pas** les clips : Library garde `sourceFrames`, mais Engine ne le lit pas. Pour les feuilles animées, il faut passer par le zip.
- Les factions sont « inspirées » (palettes de camouflage, formes de casque, disposition de l'équipement) : aucun drapeau, insigne ni matériel réel n'est reproduit, et les armes sont des silhouettes génériques fictives.
- Les personnages de profil sont dessinés tournés vers la droite : la gauche s'obtient par `flipX`. Les véhicules vus de dessus pointent vers +x et Engine les fait tourner.
- Les collections top-down de personnages et isométriques (bâtiments, unités) ne sont pas encore produites par ce lot.
- **Les Huit Fragments de l'Être Unique** : production bloquée jusqu'à réception du canon littéraire complet (voir `docs/huit-fragments-canon.md`). Rien n'est inventé.

Reproduire : `python3 scripts/originals2d/population.py`, `military.py`, `vehicles.py`, `slime_adventure.py` (Python 3, Pillow, NumPy, `rsvg-convert` ; `pyoxipng` facultatif). Contrôles : `node --test tests/warlike-originals-2d.test.mjs`. Validation dans un vrai navigateur avec Engine : `node scripts/originals2d/validate-in-engine.mjs <chemin du dépôt WarLike-Engine>` (Playwright).

## Stockage : Pages pour le catalogue, R2 pour les collections volumineuses (décembre 2026)

Cloudflare Pages accepte 20 000 fichiers par déploiement. Le Store en compte déjà environ 18 500. L'architecture retenue garde **les mêmes URL** pour tous les assets :

- **Pages** : interface (`*.html`, `*.js`, `*.css`), catalogues et manifestes (`sprites.json`, `collection.json`, `index.json`, `models.json`, `ui.json`, `textures.json`, `preview.png`, licences).
- **R2** (bucket `warlike-asset-store`) : les fichiers lourds des dossiers listés dans `r2-offload.json` (`folders`), rangés sous la même clé que leur URL (`assets/free/<dossier>/…`).
- **Sprite atlas** : chaque personnage, slime ou véhicule regroupe toutes ses animations dans **une seule** PNG en grille (`warlike.animated.sprites.v1`), au lieu d'un fichier par image. Décors, tuiles et icônes sont regroupés en atlas par famille.
- **Compatibilité historique** : `functions/assets/free/[[path]].js` répond aux anciennes URL depuis R2, sur la même origine. Les références enregistrées dans Library, Engine et les projets restent donc valides, et les contrôles d'origine (`STORE_ORIGIN`, `/assets/free/`) ne changent pas. Si un objet est absent de R2, c'est le fichier statique de Pages qui est servi. Le workflow `r2-sync.yml` **copie sans jamais supprimer** : une ancienne URL ne disparaît pas.

**Fonctionnement.** `npm run build` lance `scripts/build-store.mjs`, puis `scripts/r2-postbuild.mjs`. Ce dernier :
- quand le déchargement est actif, retire de `dist/` **uniquement** les fichiers dont la copie R2 est attestée. Le workflow de copie publie dans R2 un reçu (`.r2-receipt.json`, avec le SHA-256 de chaque fichier) après `rclone check`. Le build lit ce reçu sur le site en ligne (`receiptOrigin`) et ne retire un fichier que si son SHA-256 correspond. Sans reçu, ou pour un fichier nouveau ou modifié pas encore copié, le fichier reste sur Pages ;
- écrit `dist/_routes.json`, qui limite la Function aux dossiers déchargés (quand le déchargement est inactif, seuls les reçus `.r2-receipt.json` lui sont envoyés) ;
- **refuse le build** au-delà de `maxPagesFiles` (19 900), au lieu de laisser partir un déploiement qui échouerait.

**Mise en service (une seule fois).**
1. Ajouter au dépôt les secrets GitHub `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` (jeton d'API R2 avec écriture sur `warlike-asset-store`) et `CLOUDFLARE_ACCOUNT_ID`. Lancer ensuite « Copy large asset collections to R2 » (`workflow_dispatch`).
2. Dans le projet Pages du Store, aller dans Settings → Bindings → R2 bucket, et ajouter la variable `STORE_R2` → `warlike-asset-store`.
3. Activer le déchargement avec la variable d'environnement Pages `WARLIKE_R2_OFFLOAD=1` (ou `"enabled": true` dans `r2-offload.json`), puis redéployer. `WARLIKE_R2_OFFLOAD=0` revient immédiatement au tout-Pages.

Pour décharger un autre dossier volumineux (par exemple `kenney`, environ 17 000 fichiers), il suffit de l'ajouter à `folders`.

**Points d'attention.** Sur l'offre gratuite de Workers, chaque fichier servi par R2 compte comme une requête de Function (100 000 par jour). Le cache HTTP (`max-age` d'un jour, ETag, `304` ; `412` si une précondition `If-Match` échoue) limite les téléchargements, mais pas les invocations. Dans les réglages Pages, l'option « Fail open » sert le statique si ce quota est atteint. Le stockage R2 gratuit couvre 10 Go.

## WarLike Gaia — Terrain Studio (prototype 0.1)

`terrain-generator.html` est un outil **indépendant, fonctionnel dans le navigateur** et visible depuis le rayon Extensions. Le module ES local `extensions/warlike-gaia.js` génère des reliefs reproductibles à partir d'une graine, avec 8 biomes (forêt, plaines, montagnes, îles, désert, canyon, toundra, marécage), grille 17–257 points, niveau d'eau, et coordonnées de placement d'arbres et rochers.

Les trois exports contiennent des **données réelles** : `.glb` = maillage 3D triangulé avec normales, couleurs de vertex et métadonnées du monde ; `.png` = heightmap 8 bits ; `.json` = configuration et liste d'instances proposées, sans exécution de scripts. Génération locale et déterministe, sans dépendance à un service tiers.

**Limites connues :** la vue est une carte du dessus 2D ; le terrain exporté n'est pas encore un composant Terrain natif de WarLike Engine. Les arbres et rochers ne sont pas inclus dans le GLB et les placements JSON ne sont pas automatiquement interprétés par Engine. L'eau est un niveau numérique de référence, sans maillage ni physique. Pas d'érosion, de peinture manuelle, de streaming ou de sauvegarde de sessions d'édition dans ce prototype. L'utilisateur importe manuellement le GLB comme asset 3D dans Library ou Engine ; collisions et matériaux doivent être vérifiés dans Engine.

## Gaia — pinceaux de sculpture et Terrain Layers (0.2)

Dans `terrain-generator.html`, l'édition au pointeur (souris / tactile) permet désormais de **monter, creuser, lisser et aplanir** le relief, ou de **peindre cinq couches** (`Herbe`, `Terre`, `Sable`, `Roche`, `Neige`) avec rayon et force réglables. Les pinceaux travaillent sur les sommets de la heightmap, avec atténuation progressive, et les tracés disposent d'un historique annuler/rétablir limité à 25 actions. Les modifications sont conservées dans la session et exportées dans les fichiers GLB (géométrie et couleurs de sommets), PNG (hauteur) et JSON (hauteurs et poids des couches).

**Limite** : cette peinture utilise des mélanges de **couleurs de sommets**, pas encore de véritables textures PBR multicouches avec splatmap, UV et matériaux terrains dans WarLike Engine. Le relief reste un GLB statique, sans système natif Terrain ni Colliders automatiquement ajoutés. Il faut intégrer les exports manuellement à Library/Engine et les tests d'interaction navigateur restent nécessaires.

## Gaia 0.3 — Terrain Tools avancés et grandes cartes

Le module `extensions/warlike-gaia-advanced.js` ajoute un bruit multi-octaves à crêtes et déformation de domaine, deux filtres d'érosion CPU (thermique et hydraulique simplifiée), et un pavage de 1 à 16 terrains avec bords continus. Chaque tuile peut être exportée en GLB ; un JSON `warlike.gaia.world.v1` contient les descripteurs de sols `warlike.terrain.heightfield.v1` (hauteurs, dimension, offset) et leurs échantillons bilinéaires. La PR Engine dédiée ajoute l'import des colliders et leur prise en compte par le solveur de physique 3D léger ; **elle ne crée pas de MeshCollider Rapier ni de streaming automatique**. Pour la scène visuelle, importer séparément les fichiers GLB et vérifier leurs positions.

## Extension Shelf — enrichissement gameplay (novembre 2026)

Le Store propose désormais **12 nouveaux packs JSON WarNode** de six recettes chacun (72 recettes) : Interaction Lab, FPS Opération, Commandement RTS, Tower Defense, Detective Stories, Survival Horror, Supermarket, Construction, RPG Donjon, stratégie au tour par tour, Farm Life et Garage. Leur contenu est réellement présent dans `extensions/` et référencé dans `extensions/catalog.json`.

### Lot de décembre 2026 : 7 packs de genres nouveaux

**7 packs Blueprint pour Engine** (43 recettes, 2D et 3D) : Convoi · Escorte et relais, Pêche · Prises et marché, Mine et forge, Énigmes · Runes et mécanismes, Station spatiale · Maintenance et oxygène, Défense de base · Alerte et renforts, Chasse au trésor · Carte et clés. Chaque pack initialise ses propres variables (un préfixe par pack), n'utilise que les actions de données acceptées par Engine et se termine par une victoire atteignable : `tests/extension-gameplay-batch-3.test.mjs` rejoue chaque pack jusqu'à la fin. Ce sont des comportements à poser sur des objets d'une scène, pas des jeux complets : ils ne créent ni ennemis, ni véhicules, ni modèles.

### Lot suivant : 7 préréglages pour Node, MISC et Monteur

- **Node** (3 packs de 4 looks) : Réseaux · Looks vifs, Rétro · VHS et pellicule, Trailer de jeu · Looks.
- **MISC** (3 parcours de 4 semaines) : Chant, Beatmaking, Claviers.
- **Monteur** (1 pack de 6 mouvements) : Réseaux · Entrées et sorties.

**Chaque logiciel n'installe que les identifiants qu'il connaît.** Publier un préréglage ici ne suffit pas : son identifiant doit aussi être ajouté dans le logiciel (`NODE_EXTENSION_IDS` dans Node, `PLAN_IDS` dans MISC, `MOTION_IDS` dans Monteur, `TRACK_CHAIN_PACKS` dans Studio), sinon le bouton « Installer » répond « Extension non autorisée ». C'était le cas de `node-cinematic-looks`, `monteur-cinematic-motions` et `misc-modern-music-course`, corrigé dans les trois logiciels en même temps que ce lot.

**Installation Engine :** télécharger un fichier depuis `extensions.html`, puis `Engine → Assets → Communauté · Plugins → Importer un pack .json`. Sélectionner ensuite un GameObject et appliquer une recette dans les outils communautaires. Chaque pack reste déclaratif, utilise uniquement les événements/actions autorisés par l'API `1.0` et n'exécute jamais de code distant.

Les **4 autres collections JSON** servent Studio (chaînes vocales Trap/Drill/Afro/R&B), Node (looks cinéma), Monteur (mouvements/keyframes) et MISC (planning pédagogique). Leurs schémas correspondent aux familles préexistantes. **Elles ne créent pas de nouveaux instruments, effets DSP, shaders, modèles, animations ou moteurs de rendu** : leur résultat dépend des fonctionnalités déjà présentes dans l'application réceptrice. Le planning MISC est une ressource de référence, et non une simulation interactive.

Les recettes RTS, tour par tour, Tower Defense et Construction pilotent des **variables et des signaux réels**, mais ne génèrent pas de troupes, constructions, ennemis ou colliders automatiquement. Pour une expérience complète, les créateurs doivent raccorder les composants et prefabs réels de leur projet dans Engine.

Tests supplémentaires : `tests/extension-catalog-growth.test.mjs` (fichiers réels, unicité, formats et 72 recettes). Les essais Play 2D/3D, import inter-application et export Web nécessitent une validation distincte après publication.

## Scènes compagnes des extensions WarNode

Les 12 nouveaux packs Engine disposent chacun d'un fichier `*.project-v2.json` qui contient une scène V2 sérialisée, un GameObject joueur, une plateforme, et six GameObjects portant exactement les séquences Blueprint du pack. Les 8 packs compatibles 2D et 3D disposent en complément d'un fichier `*.project-v2-2d.json`.

- Les fichiers sont référencés par `sceneFile` et `scene2dFile` dans `extensions/catalog.json`. La page `extensions.html` propose leurs téléchargements.
- Les GameObjects contiennent des composants `Transform`, `LegacyEntity` et, lorsqu'applicable, `sequence`. Leur propriété `interactable` est préparée pour l'Interaction System de WarLike Engine.
- Ces fichiers ne remplacent pas les packs communautaires API 1.0 : importer d'abord le pack Blueprint pour l'utiliser dans l'Inspector ; les scènes V2 constituent des **projets compagnons distincts**. Elles ne sont pas installées automatiquement.
- **Validation à poursuivre :** l'ouverture des projets V2 via le parcours de l'éditeur, le gameplay FPS/TPS, la stabilité de la physique sur la plateforme, ainsi que la parité Play / export Web. Le format structurel ne prouve pas, à lui seul, la jouabilité finale.
- Tests structurels : `tests/extension-scene-companions.test.mjs`.

## Espace 2D — 853 sprites et une interface de catalogue (décembre 2026)

Le manifeste `assets/free/kenney/sprites.json` passe de 100 à **725 sprites** avec sept packs 2D de Kenney, tous sous licence CC0 : Space Shooter Redux (177), Medieval RTS (126), Fish Pack (126), Jumper Pack (86), Tanks (75), Animal Pack Redux (30) et Platformer Characters (5 personnages, 24 poses chacun). Avec les 40 éléments d'interface et les 88 sprites de genre générés au build, la page `2d.html` propose 853 ressources, dont 27 animées.

- **Provenance.** Les fichiers viennent des archives officielles de Kenney, récupérées par le miroir `github.com/ETdoFresh/kenney.nl` (commit `45df48c`). Chaque pack garde son `LICENSE.txt` d'origine dans `assets/free/kenney/<pack>/`. Le script `scripts/import-kenney-2d-packs.mjs <dossier des packs>` refait l'import : il refuse un pack sans licence CC0, calcule dimensions et SHA-256, et ne touche qu'aux entrées de ces sept packs.
- **Noms.** Les noms français sont dérivés des noms de fichiers ; pour Fish Pack, des plages de tuiles relevées sur la planche du pack. Les 126 éléments de Medieval RTS, numérotés à l'origine, restent numérotés (« Bâtiment médiéval 12 »).
- **Interface.** Recherche sans accents sur plusieurs mots (touche `/`), catégories en français avec compteurs, parcours par pack, tri, filtres « Animés » et « Envoyés à Library », vue Cartes ou Mosaïque, téléchargement direct du PNG, et filtres conservés dans l'adresse de la page (`2d.html?pack=tanks&cat=Vehicles`).
- **Aperçu.** Navigation ← → entre les résultats, quatre fonds, zoom, bande d'images cliquable, choix du clip et de la vitesse, détails (pack, dimensions, animations, licence).
- **Code.** `sprite-catalog.js` contient les règles sans DOM (recherche, filtres, tri, état d'adresse), `sprite-preview.js` l'aperçu, `store-2d.css` les styles liés à la palette `--wl-*`.

Tests : `node --test tests/sprite-catalog-2d.test.mjs` (existence, sommes de contrôle et licences des fichiers, recherche, filtres, tri, état d'adresse). La page a été vérifiée dans Chrome en local sur le build `dist/` (recherche, filtres, aperçu, téléchargement, 390 px de large, thème clair). L'envoi vers Library n'a pas été rejoué : il dépend du site `warlike-library.pages.dev`.

**Limite Cloudflare Pages.** Le build déployé compte 17 465 fichiers ; l'offre gratuite de Pages en accepte 20 000 par site.

### STORE.P05b — Paquets hors ligne

L'extension optionnelle v1 `bundle` embarque chaque image PNG unique d'animation, son SHA-256, ainsi que pivots, échelle, cadence, durée et slots PBR disponibles. Taille brute maximale : 25 Mio, 1024 images distinctes. Les anciens paquets sans extension restent compatibles. Le transfert direct exige que Library annonce `offline-bundle-v1` et confirme l'empreinte du bundle : déployer Library avant Store. Les fichiers JSON téléchargeables contiennent aussi le bundle ; les importer dans une Library à jour. La lecture et l'export Engine, et le backup Library, restent des lots distincts.
