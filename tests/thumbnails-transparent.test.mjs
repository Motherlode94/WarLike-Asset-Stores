// Store cards: the thumbnails of the imported WarLike collections have no background, like the Kit 2 ones.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const models=JSON.parse(readFileSync(new URL('../assets/free/warlike-originals/models.json',import.meta.url),'utf8'));
test('imported previews are RGBA PNG files with a transparent corner',()=>{
 const previews=models.filter(m=>/\/previews\/[^/]+\.png$/.test(m.thumbnailUrl||''));assert.ok(previews.length>=190,String(previews.length));
 for(const m of previews){const b=readFileSync(new URL('../'+m.thumbnailUrl.replace(/^\.\//,''),import.meta.url));assert.equal(b.toString('latin1',1,4),'PNG',m.id);assert.equal(b[25],6,m.id+' is not RGBA (run scripts/matte-previews.py)')}
});
