// Coding-assisted verification of pinned observations and independent scientific invariants.
const assert=require('node:assert/strict'),fs=require('node:fs'),crypto=require('node:crypto'),cp=require('node:child_process'),path=require('node:path');
const root=path.resolve(__dirname,'..');const {inputBlob,...expected}=JSON.parse(fs.readFileSync(path.join(root,"research/neid-cadence-averaging.json"),'utf8'));
const bytes=fs.readFileSync(path.join(root,"public/data/neid-solar-2459700-2459713.json"));assert.equal(crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),inputBlob);
const actual=JSON.parse(cp.execFileSync(process.execPath,[path.join(root,"scripts/neid_cadence_averaging.cjs")],{cwd:root,encoding:'utf8',maxBuffer:10*1024*1024}));
function compare(a,b,k){if(typeof a==='number'){assert.ok(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-7*Math.max(1e-12,Math.abs(b),Math.abs(a)),k+': '+a+' vs '+b);}else if(a&&typeof a==='object'){assert.deepEqual(Object.keys(a),Object.keys(b),k);for(const p of Object.keys(a))compare(a[p],b[p],k+'.'+p);}else assert.equal(a,b,k);}
compare(actual,expected,'result');
assert.equal(actual.accepted,635);for(const s of actual.scenarios.filter(s=>s.nBlocks)){assert.equal(s.nMatched,8*s.nBlocks);assert.equal(s.days.reduce((n,d)=>n+d.blocks,0),s.nBlocks);for(const v of s.scales){assert.equal(v.n*v.exposures,s.nMatched);assert.ok(v.bootstrap95[0]<=v.bootstrap95[1]);}}const strict=actual.scenarios.find(s=>s.cut===400&&s.gap===3);assert.equal(strict.nMatched,144);assert.ok(strict.scales[3].rms<strict.scales[0].rms);
console.log('Pinned observations and numerical replay passed');
