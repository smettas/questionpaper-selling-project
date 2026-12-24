const test=require('node:test');const assert=require('node:assert');
const P=require('../src/premium.cjs');

test('marking line, max marks and instructions',()=>{
 assert.strictEqual(P.markingLine('4,1'),'Each correct answer: +4; each wrong answer: −1; unanswered: 0.');
 assert.strictEqual(P.markingLine('1,0'),'Each correct answer: +1; no negative marking; unanswered: 0.');
 assert.strictEqual(P.markingLine('2,0.5'),'Each correct answer: +2; each wrong answer: −½; unanswered: 0.');
 assert.strictEqual(P.markingLine(''),'');
 assert.strictEqual(P.maxMarks('4,1',45),180);
 assert.strictEqual(P.maxMarks('',45),null);
 assert.strictEqual(P.composeInstructions('4,0',' Read carefully \n\n Use a pen '),'Each correct answer: +4; no negative marking; unanswered: 0.\nRead carefully\nUse a pen');
 assert.strictEqual(P.composeInstructions('',''),'');
});

test('levels shift one step and stop at the ends',()=>{
 assert.strictEqual(P.shiftLevel('easy',1),'moderate');
 assert.strictEqual(P.shiftLevel('hard',1),null);
 assert.strictEqual(P.shiftLevel('easy',-1),null);
});

test('format mix scales to the paper size',()=>{
 assert.deepStrictEqual(P.scaleQuotas({mcq:30,numerical:20,diagram:10},30),{mcq:15,numerical:10,diagram:5});
 assert.deepStrictEqual(P.scaleQuotas({mcq:1,numerical:1,diagram:1},4),{mcq:2,numerical:1,diagram:1});
 const r=P.scaleQuotas({mcq:7,numerical:0,diagram:3},20);assert.strictEqual(r.numerical,0);assert.strictEqual(r.mcq+r.diagram,20);
 assert.strictEqual(P.scaleQuotas({mcq:0},10),null);
});

test('replace requests keep what each choice promises',()=>{
 const catalog={topics:[{id:1,chapter_id:9},{id:2,chapter_id:9},{id:3,chapter_id:8}]};
 const q={id:5,chapter_id:9,topic_id:1,difficulty:'moderate',kind:'numerical',visual:''};
 assert.deepStrictEqual(P.replaceRequest(q,'similar',{subject:'physics',catalog}),{subject:'physics',chapters:[9],topics:[1],difficulty:'moderate',question_type:'numerical'});
 assert.deepStrictEqual(P.replaceRequest(q,'topic',{subject:'physics',catalog}).topics,[2]);
 assert.deepStrictEqual(P.replaceRequest(q,'harder',{subject:'physics',catalog}),{subject:'physics',chapters:[9],topics:[1,2],difficulty:'hard',question_type:''});
 assert.strictEqual(P.replaceRequest({...q,difficulty:'easy'},'easier',{subject:'physics',catalog}),null);
 assert.strictEqual(P.replaceRequest({...q,visual:'graph'},'similar',{subject:'physics',catalog}).question_type,'diagram');
});

test('replace choices explain what is unavailable',()=>{
 const easy=P.replaceChoices({difficulty:'easy'});
 assert.strictEqual(easy.find(c=>c.id==='easier').disabled,true);
 assert.strictEqual(easy.find(c=>c.id==='harder').disabled,false);
 const locked=P.replaceChoices({difficulty:'moderate'},{locked:true});
 assert.ok(locked.filter(c=>c.disabled).every(c=>['harder','easier'].includes(c.id)));
 assert.strictEqual(P.replaceChoices({difficulty:'moderate'},{preset:true}).some(c=>c.id==='topic'),false);
});

test('presets cover every kind of teacher',()=>{
 assert.ok(P.PRESETS.length>=4);
 for(const p of P.PRESETS){assert.ok(p.count>0&&p.count<=300);assert.ok(p.minutes>0);assert.ok(P.MARKING.some(m=>m.value===p.marking));}
});
