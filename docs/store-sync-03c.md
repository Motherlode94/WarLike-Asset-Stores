# STORE.SYNC.03c — Military structures and ships

Pinned Engine revision: `39995eb714a97cf3de7293f2e8089a43df252078`.

Additive import only: 30 military structures, 5 military ships, 105 state records, 175 distinct GLB files including two additional LODs per master. Existing Store IDs and assets remain intact. Missing damaged-light thumbnails must be reported, not substituted with master art.

The branch-scoped workflow imports the actual files, verifies hashes, GLB headers, states, LODs, genre recommendations, Store cards and idempotence; runs the canonical variants check and Store tests; then commits only the scoped assets and receipt. Pages build is checked separately. No R2 upload or HTTP availability certification is implied.

Do not merge until the asset commit and receipt exist and checks pass.
