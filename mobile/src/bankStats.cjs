// OJAS_BANK_STATS: every count on the Create screen comes from one small table
// per subject, downloaded once and cached on the phone. Tapping formats or
// difficulty never calls the server.
const FORMATS=['mcq','numerical','assertion-reason','statement','matching','diagram'];
const LEVELS=['easy','moderate','hard'];
const W=FORMATS.length*LEVELS.length;
const at=(f,l)=>f*LEVELS.length+l;

// Sum the chosen topics. formats / levels: arrays to keep, or null for all.
function tally(table,topicIds,formats=null,levels=null){
 const out={total:0,formats:{},levels:{},grid:{},topics:{}};
 FORMATS.forEach(f=>{out.formats[f]=0;out.grid[f]={easy:0,moderate:0,hard:0};});LEVELS.forEach(l=>{out.levels[l]=0;});
 const rows=table&&table.topics||{};
 for(const id of topicIds||[]){const v=rows[String(id)];if(!v||v.length!==W)continue;let n=0;
  FORMATS.forEach((f,i)=>{if(formats&&!formats.includes(f))return;LEVELS.forEach((l,j)=>{if(levels&&!levels.includes(l))return;const c=v[at(i,j)]||0;if(!c)return;out.formats[f]+=c;out.levels[l]+=c;out.grid[f][l]+=c;n+=c;});});
  if(n){out.topics[String(id)]=n;out.total+=n;}}
 return out;
}

// The old server "counts" shape, so existing components keep working offline.
function countsShape(table,topicIds,kind='',difficulty=''){
 const lv=LEVELS.includes(difficulty)?[difficulty]:null;
 const typed=tally(table,topicIds,kind?[kind]:null,lv),all=tally(table,topicIds,null,lv);
 const breakdown={};const rows=table&&table.topics||{};
 for(const id of topicIds||[]){const t=tally({topics:{[id]:rows[String(id)]}},[id],null,lv);if(!t.total)continue;const types={},difficulty={};FORMATS.forEach(f=>{if(t.formats[f])types[f]=t.formats[f];});LEVELS.forEach(l=>{if(t.levels[l])difficulty[l]=t.levels[l];});breakdown[String(id)]={total:t.total,types,difficulty};}
 const nz=o=>Object.fromEntries(Object.entries(o).filter(([,n])=>n));
 return{total:typed.total,buckets:{...typed.formats},difficulty:nz(typed.levels),type_counts:{...all.formats},scope_total:all.total,topics:typed.topics,topic_breakdown:breakdown};
}

// Share n across keys by weight (largest remainder), never above a cap.
function share(n,keys,weights,caps){
 n=Math.max(0,Math.floor(Number(n)||0));const w=keys.map(k=>Math.max(0,Number(weights[k])||0));const cap=keys.map(k=>caps?Math.max(0,Number(caps[k])||0):Infinity);
 const out=keys.map(()=>0);let left=n;
 for(let round=0;round<8&&left>0;round++){
  const open=keys.map((_,i)=>i).filter(i=>out[i]<cap[i]&&w[i]>0);const sum=open.reduce((a,i)=>a+w[i],0);if(!open.length||!sum)break;
  const want=open.map(i=>({i,x:left*w[i]/sum}));let used=0;
  for(const p of want){const add=Math.min(cap[p.i]-out[p.i],Math.floor(p.x));out[p.i]+=add;used+=add;p.r=p.x-Math.floor(p.x);}
  left-=used;want.sort((a,b)=>b.r-a.r);
  for(const p of want){if(!left)break;if(out[p.i]<cap[p.i]){out[p.i]++;left--;}}
 }
 return Object.fromEntries(keys.map((k,i)=>[k,out[i]]));
}
const even=keys=>Object.fromEntries(keys.map(k=>[k,1]));
const sum=o=>Object.values(o||{}).reduce((a,b)=>a+(Number(b)||0),0);

// Can format counts F and level counts L both be met with cell capacities grid?
// A tiny max-flow (6 formats x 3 levels).
function jointOK(F,L,grid){
 const fs=FORMATS.filter(f=>F[f]>0),ls=LEVELS.filter(l=>L[l]>0);const need=sum(F);if(need!==sum(L))return false;
 const cap={};fs.forEach(f=>ls.forEach(l=>{cap[f+'|'+l]=grid[f]?.[l]||0;}));
 const fr=Object.fromEntries(fs.map(f=>[f,F[f]])),lr=Object.fromEntries(ls.map(l=>[l,L[l]]));const flow={};let total=0;
 while(true){
  // BFS source->format->level->sink with residuals (and reverse edges level->format).
  const prev={};const q=[];fs.forEach(f=>{if(fr[f]>0){prev['f'+f]=['s'];q.push('f'+f);}});let end=null;
  while(q.length&&!end){const u=q.shift();
   if(u[0]==='f'){const f=u.slice(1);for(const l of ls){const k=f+'|'+l;if(cap[k]-(flow[k]||0)>0&&!prev['l'+l]){prev['l'+l]=[u,k,1];if(lr[l]>0){end='l'+l;break;}q.push('l'+l);}}}
   else{const l=u.slice(1);for(const f of fs){const k=f+'|'+l;if((flow[k]||0)>0&&!prev['f'+f]){prev['f'+f]=[u,k,-1];q.push('f'+f);}}}}
  if(!end)break;
  let amt=lr[end.slice(1)],v=end;const path=[];while(prev[v][0]!=='s'){const[p,k,d]=prev[v];path.push([k,d]);amt=Math.min(amt,d>0?cap[k]-(flow[k]||0):flow[k]);v=p;}amt=Math.min(amt,fr[v.slice(1)]);
  for(const[k,d]of path)flow[k]=(flow[k]||0)+d*amt;fr[v.slice(1)]-=amt;lr[end.slice(1)]-=amt;total+=amt;
 }
 return total===need;
}

// Turn the teacher's choices into a sample request and a list of problems.
// formats / levels: chosen keys ([] = any). fc / lc: counts for each chosen key.
function plan({target,count,formats=[],fc={},levels=[],lc={},stats}){
 const n=Number(target),c=Number(count||target),problems=[];
 if(!Number.isInteger(n)||n<1||n>300)problems.push('Choose 1–300 questions.');
 if(!Number.isInteger(c)||c<1||c>300)problems.push('Choose 1–300 candidates.');
 const s=stats||tally(null,[]);
 const F={},L={};formats.forEach(f=>{F[f]=Number(fc[f])||0;});levels.forEach(l=>{L[l]=Number(lc[l])||0;});
 if(formats.length>1&&sum(F)!==n)problems.push('Format counts add up to '+sum(F)+', not '+n+'.');
 if(levels.length>1&&sum(L)!==n)problems.push('Difficulty counts add up to '+sum(L)+', not '+n+'.');
 if(formats.length===1)F[formats[0]]=n;if(levels.length===1)L[levels[0]]=n;
 const keepLv=levels.length?levels:null;
 formats.forEach(f=>{const have=LEVELS.filter(l=>!keepLv||keepLv.includes(l)).reduce((a,l)=>a+(s.grid[f]?.[l]||0),0);if(F[f]>have)problems.push(label(f)+': '+F[f]+' wanted, '+have+' available.');});
 levels.forEach(l=>{const have=FORMATS.filter(f=>!formats.length||formats.includes(f)).reduce((a,f)=>a+(s.grid[f]?.[l]||0),0);if(L[l]>have)problems.push(cap(l)+': '+L[l]+' wanted, '+have+' available.');});
 const pool=FORMATS.filter(f=>!formats.length||formats.includes(f)).reduce((a,f)=>a+LEVELS.filter(l=>!keepLv||keepLv.includes(l)).reduce((b,l)=>b+(s.grid[f]?.[l]||0),0),0);
 if(!problems.length&&pool<n)problems.push('Only '+pool+' questions match. Add chapters or allow more formats.');
 if(!problems.length&&formats.length>1&&levels.length>1&&!jointOK(F,L,s.grid))problems.push('This format and difficulty mix is not available together. Use Auto split.');
 // Reviewing loads extra candidates, but never more than each format and
 // difficulty actually has: the extras shrink to what the bank can supply.
 const fCap=Object.fromEntries(formats.map(f=>[f,LEVELS.filter(l=>!keepLv||keepLv.includes(l)).reduce((a,l)=>a+(s.grid[f]?.[l]||0),0)]));
 const lCap=Object.fromEntries(levels.map(l=>[l,FORMATS.filter(f=>!formats.length||formats.includes(f)).reduce((a,f)=>a+(s.grid[f]?.[l]||0),0)]));
 let room=pool;if(formats.length>1)room=Math.min(room,sum(fCap));if(levels.length>1)room=Math.min(room,sum(lCap));
 const used=c>n?Math.max(n,Math.min(c,room)):c;
 const scale=(o,caps)=>used===n?o:share(used,Object.keys(o),o,caps);
 const payload={};
 if(formats.length===1)payload.question_type=formats[0];
 else if(formats.length>1)payload.quotas={...Object.fromEntries(FORMATS.map(f=>[f,0])),...scale(F,fCap)};
 if(levels.length===1)payload.difficulty=levels[0];
 else if(levels.length>1){const d=scale(L,lCap);payload.difficulty='mixed';payload.difficulty_counts={easy:d.easy||0,moderate:d.moderate||0,hard:d.hard||0};}
 else payload.difficulty='';
 if(payload.quotas&&sum(payload.quotas)!==used)problems.push('Format counts must add up to the candidates.');
 const fBad=problems.some(x=>/^Format|Numericals|MCQs|reason|Statement|Match|Diagrams/.test(x)),lBad=problems.some(x=>/^Difficulty|^Easy|^Moderate|^Hard/.test(x));
 return{ok:!problems.length,problems,payload,count:used,mixed:payload.difficulty==='mixed'?payload.difficulty_counts:null,formatsOK:!fBad,levelsOK:!lBad};
}
// Keep the teacher's ratios when the paper size changes.
function rescale(n,keys,counts,caps){const w=Object.fromEntries(keys.map(k=>[k,Number(counts&&counts[k])||0]));return share(n,keys,sum(w)?w:caps,caps);}
const NAMES={mcq:'Standard MCQs',numerical:'Numericals','assertion-reason':'Assertion–reason',statement:'Statement questions',matching:'Match the following',diagram:'Diagrams & graphs'};
const label=f=>NAMES[f]||f;const cap=s=>s[0].toUpperCase()+s.slice(1);
// Ratio presets teachers ask for most.
const LEVEL_PRESETS=[{id:'balanced',label:'Balanced',hint:'30 · 50 · 20',w:{easy:30,moderate:50,hard:20}},{id:'even',label:'Even',hint:'⅓ each',w:{easy:1,moderate:1,hard:1}},{id:'board',label:'School test',hint:'50 · 35 · 15',w:{easy:50,moderate:35,hard:15}},{id:'entrance',label:'Entrance',hint:'20 · 45 · 35',w:{easy:20,moderate:45,hard:35}}];
module.exports={FORMATS,LEVELS,NAMES,LEVEL_PRESETS,tally,countsShape,share,even,sum,jointOK,plan,rescale};
