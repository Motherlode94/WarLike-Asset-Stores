// Suggested scene uses, not claims of ready-made gameplay or built-in vehicle rigs.
const families={
 tactical:['company','battlefield','tactical','rts'],survival:['survival','fourx'],
 horror:['horror'],simulation:['simulation','rp','lifesim','openworld'],rpg:['rpg','adventure']
};
const packs={
 tactical:new Set(['animatedtanks','ultimategun','toonshootergamekit','turretpack','zombieapocalypsekit','ultimatefantasyrts','city-kit-industrial','modular-buildings','modularstreets','downtowncitymegakit','car-kit','cars']),
 survival:new Set(['survival','survival-kit','animated-characters-survivors','nature-kit','stylizednaturemegakit','modular-cave-kit','ultimatecrops','modularscifimegakit','space-station-kit']),
 horror:new Set(['zombieapocalypsekit','graveyard-kit','ultimate-monsters','ultimatehomeinterior','modular-cave-kit']),
 simulation:new Set(['factory-kit','city-kit-commercial','city-kit-industrial','city-kit-suburban','car-kit','cars','publictransport','farmbuildings','furniture-kit','ultimatehomeinterior','sushirestaurantkit','ultimatecrops']),
 rpg:new Set(['rpgcharacters','ultimaterpg','ultimate-monsters','modular-dungeon-kit','medievalvillagemegakit','fantasypropsmegakit','retro-fantasy-kit'])
};
// Genre ids used by the Store UI. Keep original mappings as fallbacks for older licensed packs.
const extraFamilies={
 strategy:['rts','tactical','fourx'],arcade:['arcade','platformer'],racing:['racing'],
 scifi:['scifi','fourx'],farm:['farm','construction'],detective:['detective','adventure']
};
// Legacy originals without genre tags: explicit asset ids, never the entire pack.
const starterGenres=Object.freeze({
 'warlike-originals-tactical-checkpoint':['tactical','strategy'],
 'warlike-originals-guard-tower':['tactical','strategy'],
 'warlike-originals-industrial-warehouse':['simulation','farm'],
 'warlike-originals-armored-supply-crate':['tactical','survival'],
 'warlike-originals-scifi-command-console':['scifi'],
 'warlike-originals-mars-habitat':['scifi','survival'],
 'warlike-originals-concrete-road-block':['tactical','simulation'],
 'warlike-originals-farm-tractor':['farm','simulation']
});
export function recommendedGenres(asset){
 const genres=new Set(Object.keys(families).filter(id=>packs[id].has(asset.pack)||(Array.isArray(asset.genres)&&asset.genres.some(g=>families[id].includes(g)))));
 for(const [id,keywords] of Object.entries(extraFamilies))if(Array.isArray(asset.genres)&&asset.genres.some(g=>keywords.includes(g)))genres.add(id);
 if(!asset.genres?.length&&Object.hasOwn(starterGenres,asset.id))for(const id of starterGenres[asset.id])genres.add(id);
 // New Engine collections can provide an authoritative universe rather than legacy genre tags.
 // Only use the military fallback when no explicit or legacy recommendation exists.
 if(!genres.size&&asset.taxonomy?.universe==='modern-military'&&asset.theme==='military'){
  genres.add('tactical');genres.add('strategy');
 }
 return [...genres];
}
