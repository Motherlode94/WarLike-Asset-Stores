import {serveFromR2} from '../../_r2-assets.js';
// Only invoked on the folders listed in dist/_routes.json (written by scripts/r2-postbuild.mjs).
export const onRequestGet=context=>serveFromR2(context);
export const onRequestHead=context=>serveFromR2(context);
export const onRequestOptions=context=>serveFromR2(context);
