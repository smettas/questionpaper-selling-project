const test=require('node:test');const assert=require('node:assert/strict');
const B=require('../src/bankStats.cjs');
// Two topics. Row order: format-major, [easy, moderate, hard] for each format.
const row=(o)=>{const v=Array(18).fill(0);for(const[k,n]of Object.entries(o)){const[f,l]=k.split(':');v[B.FORMATS.indexOf(f)*3+B.LEVELS.indexOf(l)]=n;}return v;};
const table={version:'x',topics:{'1':row({'mcq:easy':10,'mcq:hard':5,'numerical:moderate':8}),'2':row({'mcq:moderate':4,'diagram:easy':3,'statement:hard':6})}};

test('tally sums topics, formats and levels',()=>{
 const t=B.tally(table,[1,2]);assert.equal(t.total,36);assert.equal(t.formats.mcq,19);assert.equal(t.levels.easy,13);assert.equal(t.grid.mcq.hard,5);assert.deepEqual(t.topics,{'1':23,'2':13});
 const only=B.tally(table,[1,2],['mcq','diagram'],['easy']);assert.equal(only.total,13);assert.equal(only.formats.numerical,0);
 assert.equal(B.tally(table,[99]).total,0);
});

test('countsShape matches the server counts response',()=>{
 const c=B.countsShape(table,[1,2],'mcq','easy');
 assert.equal(c.total,10);assert.equal(c.buckets.mcq,10);assert.deepEqual(c.difficulty,{easy:10});
 assert.equal(c.type_counts.diagram,3);assert.equal(c.scope_total,13);assert.deepEqual(c.topics,{'1':10});
 assert.deepEqual(c.topic_breakdown['2'],{total:3,types:{diagram:3},difficulty:{easy:3}});
 const all=B.countsShape(table,[1,2],'','mixed');assert.equal(all.total,36);
});

test('share keeps the total, respects caps and weights',()=>{
 assert.deepEqual(B.share(10,['a','b'],{a:1,b:1}),{a:5,b:5});
 assert.deepEqual(B.share(10,['a','b'],{a:1,b:1},{a:2,b:100}),{a:2,b:8});
 assert.deepEqual(B.share(7,['a','b','c'],{a:30,b:50,c:20}),{a:2,b:4,c:1});
 assert.equal(B.sum(B.share(45,B.LEVELS,{easy:30,moderate:50,hard:20})),45);
});

test('jointOK finds when formats and levels cannot both be met',()=>{
 const g=B.tally(table,[1,2]).grid;
 assert.equal(B.jointOK({mcq:10,numerical:8},{easy:10,moderate:8},g),true);
 // Numericals exist only at moderate, so 8 numericals with 0 moderate is impossible.
 assert.equal(B.jointOK({mcq:10,numerical:8},{easy:10,hard:8},g),false);
});

test('plan builds the sample request the server understands',()=>{
 const stats=B.tally(table,[1,2]);
 const any=B.plan({target:20,formats:[],levels:[],stats});assert.ok(any.ok);assert.deepEqual(any.payload,{difficulty:''});
 const one=B.plan({target:8,formats:['numerical'],levels:['moderate'],stats});assert.ok(one.ok);assert.deepEqual(one.payload,{question_type:'numerical',difficulty:'moderate'});
 const mix=B.plan({target:18,formats:['mcq','numerical'],fc:{mcq:10,numerical:8},levels:['easy','moderate'],lc:{easy:10,moderate:8},stats});
 assert.ok(mix.ok,mix.problems.join());assert.equal(mix.payload.quotas.mcq,10);assert.equal(mix.payload.quotas.diagram,0);assert.deepEqual(mix.payload.difficulty_counts,{easy:10,moderate:8,hard:0});assert.equal(mix.payload.difficulty,'mixed');
 const short=B.plan({target:20,formats:['numerical'],levels:[],stats});assert.equal(short.ok,false);assert.match(short.problems[0],/Numericals: 20 wanted, 8 available/);
 const sumBad=B.plan({target:20,formats:['mcq','numerical'],fc:{mcq:5,numerical:5},stats});assert.equal(sumBad.ok,false);
 const scaled=B.plan({target:10,count:20,formats:['mcq','numerical'],fc:{mcq:6,numerical:4},stats});assert.equal(B.sum(scaled.payload.quotas),20);
});

test('review candidates never ask a format for more than it has',()=>{
 const t={version:'y',topics:{'1':row({'numerical:moderate':26,'assertion-reason:moderate':4,'mcq:moderate':25})}};
 const s=B.tally(t,[1]);
 const p=B.plan({target:30,count:60,formats:['numerical','assertion-reason'],fc:{numerical:26,'assertion-reason':4},stats:s});
 assert.equal(p.ok,true,p.problems.join());assert.equal(p.count,30);assert.equal(p.payload.quotas.numerical,26);assert.equal(p.payload.quotas['assertion-reason'],4);
 const q=B.plan({target:30,count:60,formats:['numerical','mcq'],fc:{numerical:15,mcq:15},stats:s});
 assert.equal(q.count,51);assert.ok(q.payload.quotas.numerical<=26&&q.payload.quotas.mcq<=25);assert.equal(q.payload.quotas.numerical+q.payload.quotas.mcq,51);
});
