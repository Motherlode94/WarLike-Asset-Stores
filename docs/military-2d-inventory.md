# WAR MILITARY COLLECTION — inventaire 2D et 2.5D (décembre 2026)

Inventaire des assets militaires **2D et 2.5D** déjà présents dans WarLike Asset Stores, WarLike Library et WarLike Engine, comparé aux 146 éléments demandés (120 unités, 26 infrastructures). Il a été vérifié sur les fichiers réels (feuilles PNG, `.sprites.json`, catalogues), pas seulement dans les manifestes.

## Périmètre et règles de classement

- **2D profil** : vue de côté, pour side-scroller et TPS 2D. Format `warlike.animated.sprites.v1` : clips, matériaux R/G/B, sockets, collisions.
- **2D dessus** : top-down, pour RTS et shooters vus de haut. Même format, avec les variantes endommagée et détruite et les parties mobiles en feuilles séparées.
- **2.5D iso** : isométrique 2:1, pour RTS, tactique et city-builder.
- **✔** : feuille originale animée, avec matériaux recoloriables et métadonnées. **◐** : image statique, ou modèle civil/générique (pas d'animation, de dégâts ni de matériaux). **—** : rien.
- **Existant** : les trois vues sont ✔. **Incomplet** : au moins une vue existe. **Manquant** : aucune.
- Les GLB 3D (dont les 12 modèles Meshy *Iron Defiance* de Library) sont conservés tels quels. Ils ne sont pas comptés ici, car cette commande porte sur la 2D et la 2.5D.

## Sources inventoriées

| Source | Contenu militaire 2D/2.5D |
|---|---|
| Store `warlike-originals-2d/military` | 133 feuilles de profil animées : 7 factions × 15 rôles, plus 4 environnements de camouflage pour le fusilier. Matériaux R/G/B, expressions, sockets. |
| Store `warlike-originals-2d/vehicles-topdown` | 22 véhicules militaires vus de dessus, animés (déplacement, endommagé, détruit), avec 13 tourelles, rotors et bras séparés. Matériaux R/G/B. |
| Store et Engine `warlike-originals` kit2 | Rendus statiques profil et iso des modèles procéduraux d'Engine : tank, apc, armored-car, artillery-gun, rocket-launcher, helicopter, attack-helicopter, fighter-jet, scout-jeep, patrol-4x4, military-truck, patrol-boat, barracks, command-center, field-bunker, watchtower, defense-tower, sandbag-wall, concrete-barrier, barbed-wire-fence, checkpoint-flag… |
| Store `kenney` (pack *tanks*) et Library (Kenney top-down shooter/tanks) | Ressources tierces CC0 de style arcade. Elles ne sont pas comptées comme originales WarLike. |
| Library `catalog.json` (469 entrées) | Aucune feuille militaire 2D originale en plus de celles ci-dessus. |

## 01 — Infanterie

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Recrue | — | — | — | **manquant** |  |
| Fusilier | ✔ military (7 factions + 4 environnements) | — | — | **incomplet** |  |
| Grenadier | — | — | — | **manquant** | lance-grenades à ajouter au rig |
| Mitrailleur léger | ✔ military `fusilier-lourd` (mitrailleuse légère) | — | — | **incomplet** |  |
| Mitrailleur lourd | — | — | — | **manquant** | arme collective sur trépied : déploiement + tir |
| Tireur de précision | ✔ military `tireur-elite` | — | — | **incomplet** |  |
| Éclaireur | ✔ military `eclaireur` | — | — | **incomplet** |  |
| Soldat antichar | ✔ military `antichar` | — | — | **incomplet** |  |
| Soldat antiaérien | ✔ military `antiaerien` | — | — | **incomplet** |  |
| Opérateur mortier | — | — | — | **manquant** | mortier léger porté, mise en batterie |
| Médecin militaire | ✔ military `medecin` | — | — | **incomplet** |  |
| Ingénieur militaire | — | — | — | **manquant** | `sapeur` porte un détecteur : c'est le démineur ; l'ingénieur (outils, charge) manque |
| Démineur | ✔ military `sapeur` (détecteur) | — | — | **incomplet** |  |
| Opérateur radio | ✔ military `radio` | — | — | **incomplet** |  |
| Opérateur drone | — | — | — | **manquant** | tablette/console + drone lancé (socket) |
| Officier | ✔ military `officier`, `commandant` | — | — | **incomplet** |  |
| Forces spéciales | ✔ military `forces-speciales` | — | — | **incomplet** |  |
| Parachutiste | — | — | — | **manquant** | clip de descente sous voile + atterrissage |
| Équipage de blindé | ✔ military `tankiste` | — | — | **incomplet** |  |
| Pilote militaire | ✔ military `pilote` | — | — | **incomplet** |  |

## 02 — Chars et blindés

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Char léger | — | ✔ vehicles-topdown `char-leger` (+ tourelle) | — | **incomplet** |  |
| Char moyen | ◐ kit2 statique `tank` | ✔ vehicles-topdown `char-moyen` (+ tourelle) | ◐ kit2 statique `tank` | **incomplet** |  |
| Char lourd | — | ✔ vehicles-topdown `char-lourd` (+ tourelle) | — | **incomplet** |  |
| Char de combat principal (MBT) | — | — | — | **manquant** |  |
| Chasseur de chars | — | — | — | **manquant** |  |
| IFV chenillé | — | ✔ vehicles-topdown `vbci-chenille` (+ tourelle) | — | **incomplet** |  |
| IFV à roues | ◐ kit2 statique `armored-car` | — | ◐ kit2 statique `armored-car` | **incomplet** |  |
| APC chenillé | — | — | — | **manquant** |  |
| APC à roues | ◐ kit2 statique `apc` | ✔ vehicles-topdown `vtt-8x8` (+ tourelle) | ◐ kit2 statique `apc` | **incomplet** |  |
| Blindé amphibie | — | — | — | **manquant** |  |
| Blindé de reconnaissance | — | ✔ vehicles-topdown `blinde-reco` (+ tourelle) | — | **incomplet** |  |
| Blindé de commandement | — | — | — | **manquant** |  |
| Blindé de dépannage | — | ✔ vehicles-topdown `depanneuse-blindee` (+ grue) | — | **incomplet** |  |
| Blindé du génie | — | — | — | **manquant** |  |

## 03 — Véhicules terrestres

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Jeep militaire | ◐ kit2 statique `scout-jeep` | — | ◐ kit2 statique `scout-jeep` | **incomplet** |  |
| Jeep blindée | — | — | — | **manquant** |  |
| Pickup militaire | — | — | — | **manquant** | `rusty-pickup` (kit2) est civil |
| Véhicule tactique léger | ◐ kit2 statique `patrol-4x4` | — | ◐ kit2 statique `patrol-4x4` | **incomplet** |  |
| MRAP | — | — | — | **manquant** |  |
| Moto militaire | — | — | — | **manquant** | `moto` (dessus) est civile |
| Quad militaire | — | — | — | **manquant** | `quad-bike` (kit2) est civil |
| Camion de transport | ◐ kit2 statique `military-truck` | ✔ vehicles-topdown `camion-logistique` | ◐ kit2 statique `military-truck` | **incomplet** |  |
| Camion de ravitaillement | — | — | — | **manquant** |  |
| Camion-citerne | ◐ kit2 statique `fuel-tanker` (civil) | ✔ vehicles-topdown `camion-citerne-mil` | ◐ kit2 statique `fuel-tanker` | **incomplet** |  |
| Ambulance militaire | — | ◐ vehicles-topdown `ambulance` (civile) | — | **incomplet** |  |
| Camion-atelier | — | — | — | **manquant** |  |

## 04 — Artillerie

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Mortier léger | — | — | — | **manquant** |  |
| Mortier lourd | — | — | — | **manquant** |  |
| Mortier automoteur | — | — | — | **manquant** |  |
| Canon tracté | ◐ kit2 statique `artillery-gun` | — | ◐ kit2 statique `artillery-gun` | **incomplet** |  |
| Obusier tracté | — | — | — | **manquant** |  |
| Artillerie automotrice | — | ✔ vehicles-topdown `artillerie-mobile` (+ tourelle) | — | **incomplet** |  |
| Lance-roquettes multiple | ◐ kit2 statique `rocket-launcher` | ✔ vehicles-topdown `lance-roquettes` (+ tourelle) | ◐ kit2 statique `rocket-launcher` | **incomplet** |  |
| Artillerie sur camion | — | — | — | **manquant** |  |

## 05 — Défense antiaérienne et surveillance

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Canon antiaérien fixe | ◐ kit2 statique `turret-base` (générique) | — | ◐ kit2 statique `turret-base` (générique) | **incomplet** |  |
| Canon antiaérien mobile | — | — | — | **manquant** |  |
| Blindé antiaérien | — | ✔ vehicles-topdown `antiaerien-chenille` (+ tourelle) | — | **incomplet** |  |
| Système antiaérien courte portée | — | — | — | **manquant** |  |
| Système antiaérien moyenne portée | — | — | — | **manquant** |  |
| Système antiaérien longue portée | — | — | — | **manquant** |  |
| Radar mobile | — | — | — | **manquant** | `radar-station` (GLB stratégie) est fixe |
| Véhicule de guerre électronique | — | — | — | **manquant** |  |

## 06 — Hélicoptères

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Hélicoptère léger | ◐ kit2 statique `helicopter` | — | ◐ kit2 statique `helicopter` | **incomplet** |  |
| Hélicoptère de reconnaissance | — | — | — | **manquant** |  |
| Hélicoptère d'attaque | ◐ kit2 statique `attack-helicopter` | ✔ vehicles-topdown `helico-combat` (+ rotor) | ◐ kit2 statique `attack-helicopter` | **incomplet** |  |
| Hélicoptère multirôle | — | — | — | **manquant** |  |
| Hélicoptère de transport | — | ✔ vehicles-topdown `helico-transport` (+ rotors) | — | **incomplet** |  |
| Hélicoptère de transport lourd | — | — | — | **manquant** |  |
| Hélicoptère médical | — | — | — | **manquant** |  |
| Aéronef à rotors basculants | — | — | — | **manquant** |  |

## 07 — Avions militaires

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Chasseur léger | — | — | — | **manquant** |  |
| Chasseur multirôle | ◐ kit2 statique `fighter-jet` | ✔ vehicles-topdown `avion-chasse` | ◐ kit2 statique `fighter-jet` | **incomplet** |  |
| Chasseur furtif | — | — | — | **manquant** |  |
| Intercepteur | — | — | — | **manquant** |  |
| Avion d'attaque au sol | — | — | — | **manquant** |  |
| Bombardier tactique | — | — | — | **manquant** |  |
| Bombardier stratégique | — | — | — | **manquant** |  |
| Avion de transport | — | ✔ vehicles-topdown `avion-transport-mil` | — | **incomplet** |  |
| Avion de surveillance | — | — | — | **manquant** |  |
| Avion ravitailleur | — | — | — | **manquant** |  |

## 08 — Drones aériens

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Microdrone | — | — | — | **manquant** |  |
| Drone FPV | — | — | — | **manquant** |  |
| Quadricoptère de reconnaissance | — | ✔ vehicles-topdown `drone-quadri` | — | **incomplet** |  |
| Drone hexacoptère | — | — | — | **manquant** |  |
| Drone octocoptère | — | — | — | **manquant** |  |
| Drone de combat | — | — | — | **manquant** |  |
| Drone à aile fixe | — | ✔ vehicles-topdown `drone-reco` | — | **incomplet** |  |
| Drone de surveillance longue portée | — | — | — | **manquant** |  |
| Drone furtif | — | — | — | **manquant** |  |
| Drone de transport | — | — | — | **manquant** |  |
| Drone de communication | — | — | — | **manquant** |  |
| Drone de guerre électronique | — | — | — | **manquant** |  |

## 09 — Robots terrestres

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Robot terrestre à roues | — | — | — | **manquant** |  |
| Robot terrestre chenillé | — | — | — | **manquant** |  |
| Robot quadrupède | — | — | — | **manquant** |  |
| Robot de reconnaissance | — | — | — | **manquant** |  |
| Robot de combat | — | — | — | **manquant** |  |
| Robot de déminage | — | — | — | **manquant** |  |
| Robot logistique | — | — | — | **manquant** |  |
| Robot d'évacuation médicale | — | — | — | **manquant** |  |

## 10 — Forces navales

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Zodiac militaire | — | — | — | **manquant** |  |
| Vedette rapide | ◐ kit2 statique `speedboat` (civil) | — | ◐ kit2 statique `speedboat` | **incomplet** |  |
| Patrouilleur | ◐ kit2 statique `patrol-boat` | ✔ vehicles-topdown `patrouilleur` | ◐ kit2 statique `patrol-boat` | **incomplet** |  |
| Navire de débarquement | — | ◐ vehicles-topdown `navire-transport` (transport, sans rampe) | — | **incomplet** |  |
| Corvette | — | — | — | **manquant** |  |
| Frégate | — | ✔ vehicles-topdown `fregate` | — | **incomplet** |  |
| Destroyer | — | — | — | **manquant** |  |
| Croiseur | — | — | — | **manquant** |  |
| Porte-avions | — | — | — | **manquant** |  |
| Sous-marin | — | ✔ vehicles-topdown `sous-marin` | — | **incomplet** |  |
| Drone naval de surface | — | — | — | **manquant** |  |
| Drone sous-marin | — | — | — | **manquant** |  |

## 11 — Unités militaires futuristes

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Soldat avec exosquelette | — | — | — | **manquant** |  |
| Soldat en armure motorisée | — | — | — | **manquant** |  |
| Mécha léger | — | — | — | **manquant** |  |
| Mécha lourd | — | — | — | **manquant** |  |
| Char antigravité | — | — | — | **manquant** |  |
| Véhicule autonome futuriste | — | — | — | **manquant** |  |
| Vaisseau de transport tactique | — | — | — | **manquant** |  |
| Android militaire | — | — | — | **manquant** |  |

## 12 — Infrastructures militaires

| Élément | 2D profil | 2D dessus | 2.5D iso | Statut | Note |
|---|---|---|---|---|---|
| Quartier général | ◐ kit2 statique `command-center` | — | ◐ kit2 statique `command-center` | **incomplet** | GLB stratégie `command-bunker` |
| Caserne | ◐ kit2 statique `barracks` | — | ◐ kit2 statique `barracks` | **incomplet** |  |
| Poste de commandement | — | — | — | **manquant** |  |
| Centre de communication | ◐ kit2 statique `radio-antenna` (mât seul) | — | ◐ kit2 statique `radio-antenna` | **incomplet** |  |
| Usine de véhicules légers | — | — | — | **manquant** |  |
| Usine de blindés | — | — | — | **manquant** |  |
| Atelier de réparation | — | — | — | **manquant** |  |
| Centre de production de drones | — | — | — | **manquant** |  |
| Hangar aéronautique | — | — | — | **manquant** |  |
| Aérodrome | — | — | — | **manquant** |  |
| Héliport | — | — | — | **manquant** |  |
| Chantier naval | — | — | — | **manquant** |  |
| Port militaire | — | — | — | **manquant** |  |
| Bunker | ◐ kit2 statique `field-bunker` | — | ◐ kit2 statique `field-bunker` | **incomplet** |  |
| Tour de garde | ◐ kit2 statique `watchtower`, `defense-tower` | — | ◐ kit2 statique `watchtower`, `defense-tower` | **incomplet** | GLB `guard-tower` |
| Poste de contrôle | ◐ kit2 statique `checkpoint-flag` | — | ◐ kit2 statique `checkpoint-flag` | **incomplet** | GLB `tactical-checkpoint` |
| Hôpital de campagne | ◐ kit2 statique `health-station` (générique) | — | ◐ kit2 statique `health-station` | **incomplet** |  |
| Dépôt de munitions | ◐ kit2 statique `ammo-box` (caisse seule) | — | ◐ kit2 statique `ammo-box` | **incomplet** |  |
| Dépôt de carburant | ◐ kit2 statique `fuel-drum` (fût seul) | — | ◐ kit2 statique `fuel-drum` | **incomplet** |  |
| Entrepôt logistique | ◐ kit2 statique `resource-depot` | — | ◐ kit2 statique `resource-depot` | **incomplet** | GLB `industrial-warehouse`, `supply-depot` |
| Centre radar | — | — | — | **manquant** | GLB stratégie `radar-station` |
| Fortifications modulaires | ◐ kit2 statique `wall-segment`, `cover-wall` | — | ◐ kit2 statique `wall-segment`, `cover-wall` | **incomplet** |  |
| Barricades | ◐ kit2 statique `concrete-barrier`, `barbed-wire-fence` | — | ◐ kit2 statique `concrete-barrier`, `barbed-wire-fence` | **incomplet** | GLB `concrete-road-block` |
| Sacs de sable | ◐ kit2 statique `sandbag-wall` | — | ◐ kit2 statique `sandbag-wall` | **incomplet** |  |
| Tranchées modulaires | — | — | — | **manquant** |  |
| Pont militaire mobile | — | — | — | **manquant** |  |

## Bilan

146 éléments : **0 existants**, **56 incomplets**, **90 manquants**.

Aucune unité n'est encore complète dans les trois vues. L'infanterie n'existe qu'en profil, les véhicules qu'en vue de dessus, et l'isométrique n'a que des images statiques du kit2.

## Ordre de production (une PR par famille)

1. **Infanterie, profil** : les 7 rôles manquants (recrue, grenadier, mitrailleur lourd, opérateur mortier, ingénieur, opérateur drone, parachutiste) × 7 factions, avec le rig, les matériaux et les sockets existants. Aucun personnage existant n'est régénéré.
2. **Blindés et véhicules terrestres, dessus** : les manquants, sur le modèle de `vehicles-topdown` (animés, endommagés, détruits, tourelles séparées, matériaux de faction).
3. **Artillerie, antiaérien, radars, dessus.**
4. **Aéronefs (hélicoptères, avions, drones), dessus**, avec rotors et hélices séparés.
5. **Naval et robots, dessus.**
6. **Infanterie 2.5D iso** : rig isométrique 8 directions, réutilisé par toutes les factions.
7. **Véhicules 2.5D iso** : 8 directions, pour toutes les familles.
8. **Infrastructures 2.5D iso et dessus** : modules, états intact, endommagé et détruit.
9. **Futuristes** : en dernier, avec leur propre direction artistique.

Les factions sont des variantes de matériaux (masques R/G/B) et d'équipements, pas des géométries dupliquées. Les identifiants `free-wlo2d-*` existants ne changent pas.
