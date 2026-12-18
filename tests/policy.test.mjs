// The security policy of the site, and what the pages must respect for it to hold.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const read = file => readFileSync(path.join(root, file), 'utf8');
const pages = ["2d.html", "3d-departments.html", "animation.html", "asset-qa.html", "asset-tools.html", "collections.html", "extensions.html", "guide.html", "index.html", "library-installed.html", "media.html", "prefabs.html", "terrain-generator.html", "vfx.html"];
const policy = read('_headers').match(/Content-Security-Policy: (.+)/)[1];
const directive = name => policy.match(new RegExp(`(?:^|; )${name} ([^;]+)`))?.[1] ?? null;

test('the policy only runs scripts served by this site', () => {
  assert.equal(directive('default-src'), "'self'");
  assert.doesNotMatch(directive('script-src'), /'unsafe-inline'|'unsafe-eval'|https?:|\*/);
  assert.equal(directive('object-src'), "'none'");
});

test('no page writes a handler in its HTML, and a script written in a page is allowed by its hash only', () => {
  for (const page of pages) {
    const html = read(page);
    assert.doesNotMatch(html, /\son[a-z]+\s*=\s*["']/, page);
    for (const [, body] of html.matchAll(/<script(?![^>]*\ssrc=)[^>]*>([^]*?)<\/script>/g)) {
      const hash = `'sha256-${createHash('sha256').update(body).digest('base64')}'`;
      assert.ok(directive('script-src').includes(hash), `${page}: a script written in the page is not allowed by the policy. Move it to a file, or add ${hash} to _headers.`);
    }
  }
});

test('no page loads a script or a stylesheet from another site', () => {
  for (const page of pages) assert.doesNotMatch(read(page), /<(script|link)[^>]+(src|href)=["']https?:/, page);
});

test('the 3D viewer is served by this site and shipped by the build', () => {
  for (const file of [...pages, 'model-preview.js']) assert.doesNotMatch(read(file), /https?:\/\/[^'"\s]*(jsdelivr|unpkg|cdnjs|googleapis)/, file);
  assert.ok(read('vendor/model-viewer/model-viewer.min.js').length > 100000);
  assert.match(read('vendor/model-viewer/LICENSE'), /Apache License/);
  assert.match(read('scripts/build-store.mjs'), /'vendor'/);
});

test('the only other site the Store may call is WarLike Library, and the policy line fits the host limit', () => {
  assert.deepEqual(directive('connect-src').split(' ').filter(source => /^https?:/.test(source)), ['https://warlike-library.pages.dev']);
  assert.ok(read('_headers').split('\n').every(line => line.length < 2000), 'Cloudflare refuses a header line of 2,000 characters or more');
});

test('the version is declared', () => {
  assert.match(JSON.parse(read('package.json')).version, /^\d+\.\d+\.\d+$/);
});
