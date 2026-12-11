# STORE.SYNC.01 — Universal 3D collection synchronizer

This additive import tool consumes the generated Engine collection registry from a trusted, clean local checkout. It is not a network dependency or a replacement for the historical import scripts.

## Usage (Node 22+, Git, Python 3 + Pillow for atlas crops)

```sh
# Read-only plan: one family or the entire registered 3D catalog
node scripts/sync-warlike-collections.mjs ../WarLike-Engine --family civilian-vehicles
# Explicitly add one family to the local Store checkout
node scripts/sync-warlike-collections.mjs ../WarLike-Engine --family civilian-vehicles --apply
npm test
npm run build
```

Repeat --family for several related folders. Apply requires explicit selection. The plan reads actual GLBs, verifies declared hashes and sizes, validates self-contained GLB headers/JSON, retains metadata, and resolves atlas coordinates. Apply crops real previews (Pillow), refuses differing destination files, preserves existing Store records/IDs and writes the manifest last. Missing source thumbnails are reported, not invented. Existing identities are inventory matches, not a byte-for-byte certification or an update. Legacy IDs are preserved through engineId and explicit original/character naming aliases.

The new records use the existing warlike-originals asset root, so the existing R2 workflow can handle them after review; no R2 uploads or Pages activation are made by this script. Do not merge an asset batch until Store tests, file budget, R2 receipts and HTTP delivery pass. The manifest contains the metadata, but end-to-end Library support for all fields remains a separate certification.

Scope: registered 3D GLBs, declared states/LODs, existing aliases, local files and previews. 2D/2.5D manifests, ground atlases, unregistered assets, historical record refresh, and actual publication are separate lots. Source revision is reported in the plan; commit that provenance with each asset batch. No binary assets are added in this tooling-only PR.
