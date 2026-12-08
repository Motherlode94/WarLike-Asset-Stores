import {serveStoreAsset} from '../../_r2-assets.js';
import {keptKeys} from '../../_r2-kept.generated.js';
// Only invoked on the folders listed in dist/_routes.json (written by scripts/r2-postbuild.mjs).
export const onRequestGet=context=>serveStoreAsset(context,keptKeys);
export const onRequestHead=context=>serveStoreAsset(context,keptKeys);
export const onRequestOptions=context=>serveStoreAsset(context,keptKeys);
