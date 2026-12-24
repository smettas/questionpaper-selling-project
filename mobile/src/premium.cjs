// OJAS_PREMIUM_BUILDER: presets, smart replace, marking and instructions.
// Pure logic, shared by the screens and the unit tests.
const PRESETS=[
 {id:'class',title:'Class test',who:'School · tuition',count:20,minutes:40,marking:'1,0'},
 {id:'weekly',title:'Weekly test',who:'Coaching batches',count:30,minutes:60,marking:'4,1'},
 {id:'unit',title:'Unit test',who:'Colleges · lecturers',count:45,minutes:90,marking:'4,1'},
 {id:'revision',title:'Chapter revision',who:'Practice sheet',count:60,minutes:120,marking:''},
 {id:'mock',title:'Full practice',who:'Entrance mock',count:90,minutes:180,marking:'4,1'},
];
const MARKING=[
 {value:'',label:'Not printed'},
 {value:'4,1',label:'+4 / −1'},
 {value:'4,0',label:'+4 / 0'},
 {value:'1,0',label:'+1 / 0'},
 {value:'2,0.5',label:'+2 / −½'},
];
const LEVELS=['easy','moderate','hard'];
const STANDARD_INSTRUCTIONS=['Read every question carefully before answering.','Each question has exactly one correct answer.','Use only a blue or black ball-point pen to mark answers.','Rough work must be done only in the space provided.','Electronic devices are not permitted in the examination hall.'];
function parseMarking(code){const[c,w]=String(code||'').split(',').map(Number);return code&&c>0?{correct:c,wrong:w||0}:null;}
function markingLine(code){const m=parseMarking(code);if(!m)return'';const wrong=m.wrong?'; each wrong answer: −'+(m.wrong===.5?'½':m.wrong):'; no negative marking';return 'Each correct answer: +'+m.correct+wrong+'; unanswered: 0.';}
function maxMarks(code,count){const m=parseMarking(code);return m?Math.round(m.correct*count*100)/100:null;}
// The text printed under "Instructions": marking first, then the teacher's lines.
function composeInstructions(code,text){const lines=[markingLine(code),...String(text||'').split('\n')].map(s=>s.trim()).filter(Boolean);return lines.slice(0,12).join('\n');}
function shiftLevel(level,dir){const i=LEVELS.indexOf(level);if(i<0)return null;const j=i+dir;return j>=0&&j<LEVELS.length?LEVELS[j]:null;}
// Scale a format mix to a new total, keeping its proportions (largest remainder).
function scaleQuotas(quotas,total){const keys=Object.keys(quotas);const have=keys.map(k=>Math.max(0,Number(quotas[k])||0));const sum=have.reduce((a,b)=>a+b,0);const n=Number(total);if(!sum||!Number.isInteger(n)||n<1)return null;if(sum===n)return Object.fromEntries(keys.map((k,i)=>[k,have[i]]));const raw=have.map(h=>n*h/sum),out=raw.map(Math.floor);let left=n-out.reduce((a,b)=>a+b,0);keys.map((_,i)=>i).sort((a,b)=>(raw[b]-out[b])-(raw[a]-out[a])).forEach(i=>{if(left>0&&have[i]){out[i]++;left--;}});return Object.fromEntries(keys.map((k,i)=>[k,out[i]]));}
// What a replacement may be, for each replace choice. Returns the request
// scope for a manual (non-preset) paper, or null when the choice cannot apply.
const REPLACE_CHOICES=[
 {id:'similar',title:'Similar question',description:'Same topic, format and level · different question'},
 {id:'topic',title:'From another topic',description:'Same chapter and level · any format'},
 {id:'harder',title:'Make it harder',description:'Same chapter · one level up'},
 {id:'easier',title:'Make it easier',description:'Same chapter · one level down'},
];
function chapterTopics(catalog,chapterId){return(catalog?.topics||[]).filter(t=>t.chapter_id===chapterId).map(t=>t.id);}
function replaceRequest(q,how,{subject,catalog}){
 if(!q||!q.chapter_id||!q.topic_id)return null;
 const format=q.visual?'diagram':q.kind||'';
 if(how==='similar')return{subject,chapters:[q.chapter_id],topics:[q.topic_id],difficulty:q.difficulty||'',question_type:format};
 const topics=chapterTopics(catalog,q.chapter_id);const all=topics.length?topics:[q.topic_id];
 if(how==='topic'){const others=all.filter(t=>t!==q.topic_id);return{subject,chapters:[q.chapter_id],topics:others.length?others:all,difficulty:q.difficulty||'',question_type:''};}
 const level=shiftLevel(q.difficulty,how==='harder'?1:how==='easier'?-1:0);
 if(!level||!['harder','easier'].includes(how))return null;
 return{subject,chapters:[q.chapter_id],topics:all,difficulty:level,question_type:''};
}
// Choices the teacher may use for this question right now.
function replaceChoices(q,{locked=false,preset=false}={}){return REPLACE_CHOICES.map(c=>{let reason='';if(['harder','easier'].includes(c.id)){if(locked)reason='The paper keeps an exact difficulty mix.';else if(!shiftLevel(q?.difficulty,c.id==='harder'?1:-1))reason=c.id==='harder'?'Already the hardest level.':'Already the easiest level.';}if(preset&&c.id==='similar')return{...c,description:'Same section and level · different question'};return{...c,disabled:!!reason,reason};}).filter(c=>!(preset&&c.id==='topic'));}
// A short readiness list for the Paper tab.
function readiness({count,details,plan,targetsOK}){return[
 {ok:count>0,label:count?count+' questions selected':'Add questions'},
 {ok:!!String(details.institution||'').trim(),label:'Institution name',optional:true},
 {ok:!!String(details.title||'').trim(),label:'Paper title',optional:true},
 {ok:!plan||targetsOK,label:plan?'Every test position filled':'Paper structure'},
];}
module.exports={PRESETS,MARKING,LEVELS,STANDARD_INSTRUCTIONS,REPLACE_CHOICES,parseMarking,markingLine,maxMarks,composeInstructions,shiftLevel,scaleQuotas,replaceRequest,replaceChoices,readiness};
