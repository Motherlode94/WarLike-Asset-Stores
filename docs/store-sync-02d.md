# STORE.SYNC.02d — VEH.10–12

Pinned Engine source: `6401b23473cec7af59bfe98c1b8a02de9a5ebed7`.

This branch-scoped one-time workflow uses the merged synchronizer to plan, import and independently verify the three families. It commits real files to the feature branch only after the Store test suite passes. It does not publish to R2, deploy Pages or push to main. The last workflow step independently checks the Pages build/file budget; do not merge if it fails. If the branch changes concurrently, the non-force push rejects the update. The second dry run checks idempotence; the generated receipt gives source revision and hashes. The 45 masters require their real thumbnails; damaged-light records may lack individual thumbnails, and these are reported separately.

No 2D assets, no source changes, no gameplay changes. The workflow run and resulting asset commit (not just this orchestration commit) must be reviewed before merge. If GitHub prevents the workflow from writing, run the same commands in a local trusted clone and push to this branch.
