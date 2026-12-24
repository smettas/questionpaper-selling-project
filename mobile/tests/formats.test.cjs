const test=require('node:test');const assert=require('node:assert');
const{autoSplit,countsFor,bucketOf,chapterRows}=require('../src/studio.cjs');
const{TYPES}=require('../src/domain.cjs');
const{TYPE_LABELS,TYPE_OPTIONS}=require('../src/patternTools.cjs');
test('six faculty sections with diagrams and graphs merged',()=>{assert.deepStrictEqual(TYPES.map(t=>t[0]),['mcq','numerical','assertion-reason','statement','matching','diagram']);});
test('graph and diagram questions count as one section',()=>{assert.deepStrictEqual(countsFor([{kind:'mcq',visual:'graph'},{kind:'numerical',visual:'diagram'},{kind:'numerical',visual:''},{kind:'mcq',visual:''}]),{diagram:2,numerical:1,mcq:1});assert.strictEqual(bucketOf({kind:'matching',visual:'graph'}),'diagram');});
test('auto split follows availability and never over-asks',()=>{const r=autoSplit(20,{mcq:40,numerical:30,diagram:5,matching:0},['mcq','numerical','diagram','matching']);assert.strictEqual(Object.values(r).reduce((a,b)=>a+b,0),20);assert.strictEqual(r.matching,0);assert.ok(r.mcq>=r.numerical&&r.numerical>=r.diagram);assert.deepStrictEqual(autoSplit(70,{a:40,b:30},['a','b']),{a:40,b:30});assert.strictEqual(autoSplit(71,{a:40,b:30},['a','b']),null);});
test('saved patterns with graph slots still open',()=>{assert.strictEqual(TYPE_LABELS.graph,'Graph');assert.ok(!TYPE_OPTIONS.some(o=>o[0]==='graph'));assert.ok(TYPE_OPTIONS.some(o=>o[0]==='numerical'));});
test('chapter coverage is sorted by count',()=>{assert.deepStrictEqual(chapterRows([{chapter_id:1,chapter:'A'},{chapter_id:2,chapter:'B'},{chapter_id:2,chapter:'B'}]).map(c=>[c.name,c.count]),[['B',2],['A',1]]);});
