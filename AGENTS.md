# Règles du dépôt — WarLike Asset Stores

## Ce dépôt

Le fournisseur d'assets statique et indépendant de l'écosystème. Le seul parcours pris en charge est **Store → WarLike Library → WarLike Engine**. Le catalogue, les GLB, images, sons et leurs licences d'origine vivent ici (`assets/`, environ 40 000 fichiers) et sont servis depuis l'origine du Store. `npm run build` assemble `dist/` ; les grandes collections sont copiées vers R2 par un workflow dédié.

## Avant de proposer un changement

```sh
npm test
npm run build
```

## Interdit ici

- Écrire dans l'IndexedDB d'Engine, dans son `localStorage` de prefabs ou dans l'état d'un projet : le Store envoie des octets à Library, c'est Library qui valide (SHA-256, signatures de fichiers), range et transmet.
- Ajouter un asset sans sa licence d'origine et sa provenance, ou retirer une licence ; présenter un asset généré ou reconstruit comme un original (WL-REPO-004, WL-HONEST-001).
- Annoncer une installation automatique ou l'exécution d'un module qui n'a pas lieu : le Store propose des téléchargements et des transferts réels, rien d'autre.
- Changer une URL d'asset déjà publiée : des projets existants s'y réfèrent, les anciennes adresses restent servies (WL-COMPAT-001).
- Modifier la barre de recherche et de filtres compacte, les sept colonnes sur bureau ou les vignettes complètes des modèles sans demande du propriétaire.
- Élargir les en-têtes CORS au-delà de `assets/free/`, ou `connect-src` au-delà de WarLike Library.
- Lancer le workflow de copie vers R2, modifier la configuration R2 ou retirer de `dist/` un fichier dont la copie R2 n'est pas attestée, sans demande du propriétaire (WL-CI-001).
- Recharger la visionneuse 3D ou une autre bibliothèque depuis un CDN : elle se range dans `vendor/`, avec sa licence et une ligne dans `THIRD_PARTY_NOTICES.md`.
- `'unsafe-inline'` pour les scripts, un `onclick="…"` dans une page (WL-WEB-004). Modifier le script écrit dans une page impose de mettre à jour son empreinte dans `_headers` : le test donne la valeur. Un nouveau script va de préférence dans un fichier.

## Autorisations

- Travail sur branche dédiée ; cinq pull requests ouvertes au plus (WL-PR-005).
- Ouvrir une PR, fusionner, modifier `main`, déployer, toucher à Cloudflare ou à R2 : autorisation explicite du propriétaire (WL-PR-006).

## Règles communes

Ce dépôt suit la bible de production WarLike (dépôt `WarLike-Bible-`). Quand les capacités changent, le README et la version changent dans la même PR (WL-WORK-004).
