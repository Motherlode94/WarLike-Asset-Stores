# Chargement des aperçus 3D

Les fiches du catalogue, le dialogue des prefabs et les cartes d'animation utilisent `model-preview-source.js`. Le téléchargement est limité pendant la lecture du flux, même sans Content-Length, et affiche sa progression. Le visualiseur externe est préparé en parallèle, seulement après une demande d'aperçu.

Pour un GLB autonome, le visualiseur lit un Blob issu des octets déjà vérifiés : le modèle ne fait plus l'objet de deux téléchargements. Un cache mémoire de quatre entrées au maximum, limité à 32 Mio, accélère une réouverture pendant la session. Les URL de Blob sont révoquées au remplacement ou à la fermeture. Un GLB avec images ou buffers externes conserve son URL d'origine afin de résoudre ses dépendances relatives ; ce cas peut encore provoquer une seconde lecture du GLB par le visualiseur.

Fermer une fiche ou changer de modèle annule sa requête et empêche un résultat ancien de remplacer le nouvel aperçu. Les cartes d'animation ne gardent qu'un visualiseur actif ; filtrer ou fermer l'aperçu libère sa session. Le catalogue et les transferts vers Library ne changent pas.

## Vérifications exécutées

- `npm test` : 114 tests réussis, dont réutilisation des octets, cache, révocation des URL, textures externes, annulation et dépassement de taille sans Content-Length.
- `npm run build` : réussi.
- `scripts/test-model-preview-browser.mjs` : vrai composant `@google/model-viewer@4.1.0`, fourni localement au test ; chargement d'un mannequin animé du catalogue, clips reconnus, une seule requête GLB, cache à la réouverture, fermeture pendant une requête retardée, dialogue prefab et cartes d'animation.

Le test navigateur produit son rapport et sa capture sous `${RUNNER_TEMP:-/tmp}/warlike-store-preview/`. Son workflow installe le visualiseur épinglé pour tester sans dépendre de l'accessibilité du CDN pendant le scénario.
