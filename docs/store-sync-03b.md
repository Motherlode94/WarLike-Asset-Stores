# STORE.SYNC.03b — Historical military vehicles

Pinned Engine revision: `39995eb714a97cf3de7293f2e8089a43df252078`.

26 masters / 78 state records / 130 GLBs. Refresh the 14 historical Store master IDs without deleting or overwriting their old binary paths. All new versions live under `military-vehicles/v2/`. New entries use Engine IDs. Explicit state links prevent duplicate synthetic cards. The previous pack labels and genre tags of the 14 legacy entries remain unchanged.

The branch-scoped import workflow plans, copies actual bytes, verifies the old 14 file digests, independently checks the 130 new files, tests the Store, and commits only the versioned assets and receipt. The repeated plan must have no additions. No runtime network dependency on Engine. Missing damaged-light thumbnails are reported, not substituted with master art. Cloudflare R2/Pages HTTP verification is a separate task.

Do not merge the preparation-only branch before the verified asset commit and receipt exist.
