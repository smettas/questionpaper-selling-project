// Ready-made test series: catalogue cache, search, explore page, subject / chapter / series screens.
// Students never build a test: every test has a fixed number (Test 1, Test 2, ...) and starts in one tap.
import React,{useEffect,useMemo,useRef,useState} from 'react';
import {View,Text,TextInput,ScrollView,Pressable,useWindowDimensions,Keyboard,Modal} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {useSafeAreaInsets} from 'react-native-safe-area-context';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {api} from '../api';
import {FadeUp,Tap,Badge,Shine,Float,Pulse,Pop,Spin,Bar,CountUp,Rotator,fmt} from './motion';
import {P,SUBJ,subj,LV,FORMAT,FMT,FMT_KEYS,Icon,IconTile,LevelMeter,Card,Section,Chip,GButton,Skeleton,SkeletonCard,tone,plural} from './kit';

// ---- data -------------------------------------------------------------------
const MEM={};
const store=e=>'ojas.series.'+e;
// Catalogue is cached on the phone; the server sends it again only when the question bank changed.
export async function peekSeries(exam){
 if(MEM[exam])return MEM[exam];
 try{const v=JSON.parse(await AsyncStorage.getItem(store(exam))||'null');if(v&&v.catalogue){MEM[exam]=v;return v;}}catch{}
 return null;
}
export async function loadSeries(exam){
 const cached=await peekSeries(exam);
 const r=await api('student-series',{query:{exam,v:cached?cached.version+':'+exam:''}});
 const keep={version:r.version,catalogue:r.catalogue||cached?.catalogue,progress:r.progress||{}};
 MEM[exam]=keep;AsyncStorage.setItem(store(exam),JSON.stringify(keep)).catch(()=>{});
 return keep;
}
export function cachedSeries(exam){return MEM[exam]?.catalogue||null;}
// After a test the phone updates its own progress: no extra request to the server.
export function markProgress(exam,progress,result){
 const s=result?.series;if(!s||!s.key)return progress;
 const row={...(progress[s.key]||{}),[String(s.n)]:[result.id,!!result.submitted,result.percent||0]};
 const next={...progress,[s.key]:row};
 if(MEM[exam]){MEM[exam]={...MEM[exam],progress:next};AsyncStorage.setItem(store(exam),JSON.stringify(MEM[exam])).catch(()=>{});}
 return next;
}

const kindOf=k=>k.startsWith('speed')?'speed':k.startsWith('level')?'level':k.startsWith('type')?'type':'full';
// Every series as one flat list, for search, rails and screens.
export function flatten(cat){
 if(!cat)return[];
 const sec=cat.seconds||60;const mins=(n,f=1)=>Math.max(1,Math.round(n*sec*f/60));
 const out=[];
 cat.mocks.forEach(m=>{const s=m.key.includes(':')?m.key.split(':')[1]:'';const S=subj(s);out.push({key:m.key,kind:'mock',title:m.title,short:'Full mock',line:m.size+' questions · '+m.minutes+' min · real pattern',tests:m.tests,size:m.size,minutes:m.minutes,icon:'flag',color:'#4a2db8',soft:'#ede9fe',grad:P.night,subject:s,words:'mock full test paper exam pattern grand '+m.title+' '+S.label});});
 cat.subjects.forEach(s=>{
  const S=subj(s.key);
  s.series.forEach(x=>{
   const k=kindOf(x.key);const parts=x.key.split(':');let icon='albums',color=S.c,soft=S.soft,grad=S.g,lvl=null,short=x.title;
   if(k==='level'){lvl=parts[2];const L=LV[lvl];color=L.c;soft=L.soft;grad=[L.c+'cc',L.c];short=L.label+' ladder';}
   else if(k==='type'){const F=FMT[parts[2]];icon=F?F.icon:'help';short=F?F.label:x.title;if(F){color=F.c;soft=F.soft;grad=F.g;}}
   else if(k==='speed'){icon='flash';color='#ea580c';soft='#fff1e6';grad=['#fb923c','#ea580c'];short='Speed drills';}
   else if(x.key.startsWith('class')){icon='school';short='Class '+parts[2];}
   else{icon='library';short='Full syllabus';}
   out.push({key:x.key,kind:k,format:k==='type'?parts[2]:null,title:S.label+' · '+short,short,line:x.line,tests:x.tests,size:x.size,minutes:mins(x.size,k==='speed'?.6:1),icon,color,soft,grad,lvl,subject:s.key,
    words:S.label+' '+x.title+' '+short+' '+x.line+(k==='speed'?' speed fast drill quick timer':'')+(x.key.includes(':11')?' class 11 first year':'')+(x.key.includes(':12')?' class 12 second year':'')});
  });
  s.chapters.forEach(c=>{
   out.push({key:'chapter:'+c.id,kind:'chapter',chapter:c.id,chapterName:c.name,title:c.name,short:'Mixed',line:S.label+' · Class '+c.level+' · all levels',tests:c.tests.mix,size:20,minutes:mins(20),icon:S.icon,color:S.c,soft:S.soft,grad:S.g,lvl:'mix',subject:s.key,level:c.level,words:S.label+' '+c.name+' chapter class '+c.level+' mixed'});
   ['easy','moderate','hard'].forEach(l=>{if(c.tests[l]){const L=LV[l];out.push({key:'chapter:'+c.id+':'+l,kind:'chapter-level',chapter:c.id,chapterName:c.name,lvl:l,title:c.name+' · '+L.label,short:L.label,line:S.label+' · Class '+c.level+' · '+L.label+' questions',tests:c.tests[l],size:15,minutes:mins(15),icon:S.icon,color:L.c,soft:L.soft,grad:[L.c+'cc',L.c],subject:s.key,level:c.level,words:S.label+' '+c.name+' chapter '+l+' class '+c.level});}});
   const fItem=(key,kind,F,f,extra)=>({key,kind,format:f,chapter:c.id,chapterName:c.name,short:F.label,size:10,minutes:mins(10),icon:F.icon,color:F.c,soft:F.soft,grad:F.g,subject:s.key,level:c.level,...extra});
   Object.entries(c.types||{}).forEach(([f,n])=>{const F=FMT[f];if(F)out.push(fItem('ctype:'+c.id+':'+f,'chapter-type',F,f,{title:c.name+' · '+F.label,line:S.label+' · only '+F.label+' questions',tests:n,words:S.label+' '+c.name+' chapter '+F.label+' '+f+' class '+c.level}));});
   c.topics.forEach(t=>Object.entries(t.types||{}).forEach(([f,n])=>{const F=FMT[f];if(F)out.push(fItem('ttype:'+t.id+':'+f,'topic-type',F,f,{topic:t.id,topicName:t.name,title:t.name+' · '+F.label,line:c.name+' · only '+F.label,tests:n,words:S.label+' '+c.name+' '+t.name+' topic '+F.label+' '+f}));}));
   c.topics.forEach(t=>out.push({key:'topic:'+t.id,kind:'topic',chapter:c.id,chapterName:c.name,title:t.name,short:t.name,line:c.name+' · topic test',tests:t.tests,size:10,minutes:mins(10),icon:'locate',color:'#0891b2',soft:'#e0f5fa',grad:['#22d3ee','#0891b2'],subject:s.key,level:c.level,words:S.label+' '+c.name+' '+t.name+' topic'}));
  });
 });
 out.forEach(x=>{x.exam=cat.exam;x.version=cat.version;});
 return out;
}

const SYN={easy:'easy',simple:'easy',basic:'easy',beginner:'easy',medium:'moderate',moderate:'moderate',average:'moderate',hard:'hard',difficult:'hard',tough:'hard',advanced:'hard',topper:'hard',
 assertion:'assertion-reason',reason:'assertion-reason',ar:'assertion-reason',statement:'statement',statements:'statement',match:'matching',matching:'matching',diagram:'diagram',diagrams:'diagram',graph:'diagram',graphs:'diagram',numerical:'numerical',numericals:'numerical',numeric:'numerical',problems:'numerical',
 physics:'physics',phy:'physics',chemistry:'chemistry',chem:'chemistry',biology:'biology',bio:'biology',botany:'biology',zoology:'biology',maths:'mathematics',math:'mathematics',mathematics:'mathematics'};
const STOP=['test','tests','series','class','paper','papers','questions','question','of','the','and','for','on','in','chapter','chapters','topic','topics'];
const norm=s=>s.toLowerCase().replace(/[^a-z0-9 ]+/g,' ').replace(/\s+/g,' ').trim();

// "thermo hard", "assertion chemistry", "class 12 bio", "mock" ...
export function search(items,query){
 const q=norm(query);if(!q)return[];
 const tokens=q.split(' ');let level=null,format=null,subject=null,cls=null;const rest=[];
 tokens.forEach(t=>{const m=SYN[t];if(['easy','moderate','hard'].includes(m))level=m;else if(['physics','chemistry','biology','mathematics'].includes(m))subject=m;else if(m)format=m;else if(t==='11'||t==='12')cls=+t;else if(!STOP.includes(t))rest.push(t);});
 const scored=[];
 items.forEach(it=>{
  if(subject&&it.subject!==subject)return;
  if(cls&&it.level!==cls&&!(it.key.endsWith(':'+cls)))return;
  if(level&&!(it.lvl===level||it.key.endsWith(':'+level)))return;
  if(format&&!it.key.endsWith(':'+format))return;
  if(!format&&(it.kind==='chapter-type'||it.kind==='topic-type'))return;
  const hay=norm(it.title+' '+it.words);const words=hay.split(' ');let score=0;
  for(const r of rest){if(words.some(w=>w===r))score+=6;else if(words.some(w=>w.startsWith(r)))score+=4;else if(r.length>=3&&hay.includes(r))score+=2;else return;}
  if(rest.length&&norm(it.title).startsWith(rest.join(' ')))score+=8;
  if(cls&&it.key.endsWith(':'+cls))score+=6;
  score+=({mock:5,chapter:4,'chapter-level':3,'chapter-type':4,full:3,level:3,type:3,speed:2,topic:1,'topic-type':2})[it.kind]||0;
  scored.push([score,it]);
 });
 scored.sort((a,b)=>b[0]-a[0]||b[1].tests-a[1].tests);
 return scored.slice(0,80).map(x=>x[1]);
}

// Search hits grouped: one card per chapter (its level tests and matching topics), other series on their own.
export function groupHits(items,rows){
 const out=[],byChapter={};
 rows.forEach(it=>{
  if(!it.chapter||it.format){out.push({type:'series',key:it.key,it});return;}
  let g=byChapter[it.chapter];
  if(!g){g=byChapter[it.chapter]={type:'chapter',key:'g'+it.chapter,chapter:it.chapter,name:it.chapterName,subject:it.subject,level:it.level,hit:{},topics:[]};out.push(g);}
  if(it.kind==='topic'){if(g.topics.length<4)g.topics.push(it);}else g.hit[it.lvl]=true;
 });
 out.forEach(g=>{if(g.type!=='chapter')return;g.levels=['mix','easy','moderate','hard'].map(l=>items.find(x=>x.key==='chapter:'+g.chapter+(l==='mix'?'':':'+l))).filter(Boolean);g.tests=g.levels.reduce((n,x)=>n+x.tests,0);});
 return out;
}

export function doneOf(progress,key){const p=progress[key]||{};let done=0,best=null,live=null;Object.entries(p).forEach(([n,[id,sub,pct]])=>{if(sub){done++;if(best===null||pct>best)best=pct;}else live=+n;});return {done,best,live};}
export function nextOf(progress,key,tests){const p=progress[key]||{};for(let n=1;n<=tests;n++){const x=p[String(n)];if(!x||!x[1])return n;}return 1;}

// ---- small pieces -----------------------------------------------------------
export const HINTS=['Search any chapter or topic','Try “thermodynamics hard”','Try “assertion reason biology”','Try “class 12 chemistry”','Try “full mock”','Try “speed drill physics”'];
export function SearchBar({value,onChange,onFocus,autoFocus,dark,hints}){
 const[focus,setFocus]=useState(false);
 return <View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:18,paddingHorizontal:14,minHeight:52,borderWidth:2,borderColor:focus?'#a78bfa':dark?'#ffffff00':P.line,elevation:focus?10:4,shadowColor:'#1b1446',shadowOpacity:.16,shadowRadius:12,shadowOffset:{width:0,height:6}}}>
  <Icon name="search" size={20} color={focus?P.brand:'#8b90a8'}/>
  <View style={{flex:1,marginLeft:10,justifyContent:'center'}}>
   {!value&&<View pointerEvents="none" style={{position:'absolute',left:0,right:0}}><Rotator items={hints||HINTS} style={{color:'#9aa0b8',fontSize:15}}/></View>}
   <TextInput value={value} onChangeText={onChange} autoFocus={autoFocus} onFocus={()=>{setFocus(true);onFocus?.();}} onBlur={()=>setFocus(false)} returnKeyType="search" onSubmitEditing={()=>Keyboard.dismiss()} autoCorrect={false} accessibilityLabel="Search tests" style={{fontSize:15,color:P.ink,minHeight:48,paddingVertical:0}}/>
  </View>
  {!!value&&<Pressable onPress={()=>onChange('')} accessibilityLabel="Clear search" hitSlop={10} style={{padding:4}}><Icon name="close-circle" size={22} color="#b3b8cc"/></Pressable>}
 </View>;
}
const QUICK=[['Full mock','flag'],['Hard','barbell'],['Speed drill','flash'],['Assertion','git-compare'],['Statements','list'],['Class 12','school'],['Diagram','image']];
export function QuickChips({onPick,dark}){return <ScrollView horizontal showsHorizontalScrollIndicator={false} keyboardShouldPersistTaps="handled" contentContainerStyle={{gap:8,paddingTop:12}}>{QUICK.map(([l,i])=><Chip key={l} label={l} icon={i} dark={dark} onPress={()=>onPick(l.toLowerCase())}/>)}</ScrollView>;}

export function ItemIcon({it,size=46}){
 if(it.lvl)return <IconTile soft={it.soft} size={size}><LevelMeter level={it.lvl} size={size*.4}/></IconTile>;
 return <IconTile name={it.icon} color={it.color} soft={it.soft} size={size}/>;
}

export function SeriesRow({it,progress,onOpen,delay=0,flat}){
 const d=doneOf(progress,it.key);const pct=it.tests?d.done/it.tests:0;
 const body=<View style={{flexDirection:'row',alignItems:'center',paddingVertical:flat?11:12,paddingHorizontal:flat?0:12}}>
  <ItemIcon it={it} size={44}/>
  <View style={{flex:1,marginLeft:12}}>
   <Text numberOfLines={1} style={{fontWeight:'800',color:P.ink,fontSize:14.5}}>{it.title}</Text>
   <Text numberOfLines={1} style={{fontSize:12,color:P.sub,marginTop:2}}>{fmt(it.tests)} tests · {it.size} Qs · {it.minutes} min</Text>
   {d.done>0&&<View style={{marginTop:7,flexDirection:'row',alignItems:'center'}}><View style={{flex:1}}><Bar value={pct} colors={[it.color+'aa',it.color]} height={4}/></View><Text style={{fontSize:10,fontWeight:'800',color:it.color,marginLeft:8}}>{d.done} done</Text></View>}
  </View>
  {d.live?<View style={{backgroundColor:P.soft,borderRadius:12,paddingHorizontal:10,paddingVertical:6,flexDirection:'row',alignItems:'center'}}><Icon name="play" size={11} color={P.brand}/><Text style={{color:P.brand,fontWeight:'900',fontSize:11,marginLeft:3}}>Test {d.live}</Text></View>:<Icon name="chevron-forward" size={18} color="#b3b8cc"/>}
 </View>;
 if(flat)return <Tap label={it.title} onPress={()=>onOpen(it)} scale={.98}>{body}</Tap>;
 return <FadeUp delay={delay}><Tap label={it.title} onPress={()=>onOpen(it)} scale={.98}><Card pad={0} style={{marginBottom:10}}>{body}</Card></Tap></FadeUp>;
}

// Compact white card for horizontal rails.
export function MiniCard({it,progress,onOpen,width=156,delay=0}){
 const d=doneOf(progress,it.key);
 return <FadeUp delay={delay}><Tap label={it.title} onPress={()=>onOpen(it)}><Card pad={14} style={{width,minHeight:150}}>
  <ItemIcon it={it} size={42}/>
  <Text numberOfLines={2} style={{fontWeight:'900',color:P.ink,fontSize:14,marginTop:10,lineHeight:18}}>{it.kind==='level'||it.kind==='type'||it.kind==='speed'?subj(it.subject).label+'\n'+it.short:it.title}</Text>
  <View style={{flex:1}}/>
  <View style={{flexDirection:'row',alignItems:'center',marginTop:8}}><Text style={{fontSize:12,fontWeight:'800',color:it.color}}>{fmt(it.tests)} tests</Text>{d.done>0&&<Text style={{fontSize:11,color:P.sub,marginLeft:6}}>· {d.done} done</Text>}</View>
 </Card></Tap></FadeUp>;
}

export function Rail({title,sub,children,action,onAction,icon}){
 return <View>
  <View style={{paddingHorizontal:16}}><Section title={title} sub={sub} action={action} onAction={onAction} icon={icon}/></View>
  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:12,paddingHorizontal:16,paddingBottom:8}}>{children}</ScrollView>
 </View>;
}

// Subject tile: gradient, icon in a glass circle, tests and chapters.
export function SubjectTile({s,width,onPress,delay=0,progress}){
 const S=subj(s.key);
 return <FadeUp delay={delay} style={{width}}><Tap label={S.label} onPress={onPress}><View style={{borderRadius:24,overflow:'hidden',elevation:5,shadowColor:S.c,shadowOpacity:.35,shadowRadius:12,shadowOffset:{width:0,height:6}}}><LinearGradient colors={S.g} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:16,height:146}}>
  <View style={{position:'absolute',right:-30,bottom:-30,width:120,height:120,borderRadius:60,backgroundColor:'#ffffff1a'}}/>
  <Float style={{position:'absolute',right:14,top:14}} range={5} duration={2400+delay}><Icon name={S.icon} size={30} color="#ffffffdd"/></Float>
  <View style={{flex:1}}/>
  <Text style={{color:'#fff',fontWeight:'900',fontSize:18}}>{S.label}</Text>
  <Text style={{color:'#ffffffeb',fontWeight:'800',fontSize:13,marginTop:2}}>{fmt(s.tests)} tests</Text>
  <Text style={{color:'#ffffffc4',fontSize:11,marginTop:1}}>{plural(s.chapters.length,'chapter')}</Text>
 </LinearGradient><Shine width={width}/></View></Tap></FadeUp>;
}

// ---- search results ---------------------------------------------------------
function ChapterHit({g,progress,onOpenSeries,onOpenChapter,delay}){
 const S=subj(g.subject);
 return <FadeUp delay={delay}><Card pad={0} style={{marginBottom:12,overflow:'hidden'}}>
  <Tap label={g.name} onPress={()=>onOpenChapter(g)} scale={.99}><View style={{flexDirection:'row',alignItems:'center',padding:14,paddingBottom:10}}>
   <IconTile name={S.icon} color={S.c} soft={S.soft} size={42}/>
   <View style={{flex:1,marginLeft:12}}><Text numberOfLines={2} style={{fontWeight:'900',color:P.ink,fontSize:15}}>{g.name}</Text><Text style={{fontSize:12,color:P.sub,marginTop:1}}>{S.label} · Class {g.level} · {fmt(g.tests)} tests</Text></View>
   <Icon name="chevron-forward" size={18} color="#b3b8cc"/>
  </View></Tap>
  <View style={{flexDirection:'row',gap:8,paddingHorizontal:14,paddingBottom:14}}>{g.levels.map(x=>{const L=LV[x.lvl];const on=!!g.hit[x.lvl];const d=doneOf(progress,x.key);return <Tap key={x.key} label={x.title} onPress={()=>onOpenSeries(x)} scale={.94} style={{flex:1}}><View style={{borderRadius:14,paddingVertical:9,alignItems:'center',backgroundColor:on?L.c:L.soft,borderWidth:1,borderColor:on?L.c:'transparent'}}><LevelMeter level={x.lvl} size={13} light={on}/><Text style={{fontSize:11,fontWeight:'900',color:on?'#fff':L.c,marginTop:5}}>{L.label}</Text><Text style={{fontSize:10,fontWeight:'700',color:on?'#ffffffd0':P.sub}}>{d.done?d.done+'/':''}{fmt(x.tests)}</Text></View></Tap>;})}</View>
  {g.topics.length>0&&<View style={{borderTopWidth:1,borderColor:P.line,paddingHorizontal:14}}>{g.topics.map(t=><SeriesRow key={t.key} it={t} progress={progress} onOpen={onOpenSeries} flat/>)}</View>}
 </Card></FadeUp>;
}

export function SearchResults({items,query,progress,onOpen,onChapter,onClear}){
 const groups=useMemo(()=>groupHits(items,search(items,query)),[items,query]);
 if(!groups.length)return <FadeUp><View style={{alignItems:'center',padding:30}}><IconTile name="telescope" size={72} color={P.brand}/><Text style={{fontWeight:'900',color:P.ink,fontSize:17,marginTop:14}}>No tests for “{query}”</Text><Text style={{color:P.sub,textAlign:'center',marginTop:6,lineHeight:19}}>Try a chapter like “optics”, a level like “hard”, or a format like “assertion”.</Text><View style={{marginTop:16}}><GButton title="Clear search" icon="close" light onPress={onClear}/></View></View></FadeUp>;
 const total=groups.reduce((n,g)=>n+(g.type==='chapter'?g.tests:g.it.tests),0);
 return <View style={{paddingHorizontal:16}}>
  <FadeUp><View style={{flexDirection:'row',alignItems:'center',marginBottom:14}}><Pop><LinearGradient colors={P.brandG} style={{borderRadius:14,paddingHorizontal:12,paddingVertical:7,flexDirection:'row',alignItems:'center'}}><Icon name="sparkles" size={14} color="#fff"/><Text style={{color:'#fff',fontWeight:'900',marginLeft:5}}>{fmt(total)} tests</Text></LinearGradient></Pop><Text style={{color:P.sub,marginLeft:10,flex:1}} numberOfLines={1}>for “{query}”</Text></View></FadeUp>
  {groups.map((g,i)=>g.type==='chapter'?<ChapterHit key={g.key} g={g} progress={progress} onOpenSeries={onOpen} onOpenChapter={onChapter} delay={Math.min(i,8)*50}/>:<SeriesRow key={g.key} it={g.it} progress={progress} onOpen={onOpen} delay={Math.min(i,8)*50}/>)}
 </View>;
}

// ---- tests of one series ----------------------------------------------------
// Big "up next" card: the one test the student should take now.
export function UpNext({it,progress,onTest}){
 const n=nextOf(progress,it.key,it.tests);const[rows,state]=useOutline(it,[pageOf(n)]);const o=rows[n];const[open,setOpen]=useState(false);
 const chapterKind=!!it.chapterName;const x=(progress[it.key]||{})[String(n)];const live=x&&!x[1];const d=doneOf(progress,it.key);const allDone=d.done>=it.tests;
 return <FadeUp delay={120}><Card style={{marginHorizontal:16,marginTop:-34,padding:16}}>
  <View style={{flexDirection:'row',alignItems:'center'}}>
   <View style={{flex:1}}>
    <Text style={{fontSize:11,fontWeight:'900',letterSpacing:1,color:it.color}}>{allDone?'ALL DONE · TAKE AGAIN':live?'CONTINUE':'UP NEXT'}</Text>
    <Text style={{fontSize:24,fontWeight:'900',color:P.ink,marginTop:2}}>{it.kind==='mock'?'Mock':'Test'} {n}</Text>
    {chapterKind&&<Text numberOfLines={1} style={{fontSize:13,fontWeight:'800',color:it.color,marginTop:1}}>{it.chapterName}</Text>}
    {o&&<Text numberOfLines={2} style={{fontSize:12,color:P.sub,marginTop:3,lineHeight:17}}>{it.kind==='mock'&&o.subjects?o.subjects.map(([l,c])=>l+' '+c).join(' · '):o.groups.map(g=>g[0]).join(' · ')+(o.more?' +'+o.more+' more':'')}</Text>}
    <View style={{flexDirection:'row',alignItems:'center',marginTop:4,gap:12}}><View style={{flexDirection:'row',alignItems:'center'}}><Icon name="help-circle" size={14} color={P.sub}/><Text style={{fontSize:12,color:P.sub,marginLeft:3}}>{it.size} questions</Text></View><View style={{flexDirection:'row',alignItems:'center'}}><Icon name="time" size={14} color={P.sub}/><Text style={{fontSize:12,color:P.sub,marginLeft:3}}>{it.minutes} min</Text></View></View>
   </View>
   <Pulse scale={1.06} duration={1000}><Tap label={(live?'Resume':'Start')+' test '+n} onPress={()=>setOpen(true)}><LinearGradient colors={it.grad} start={{x:0,y:0}} end={{x:1,y:1}} style={{width:68,height:68,borderRadius:34,alignItems:'center',justifyContent:'center',elevation:6,shadowColor:it.color,shadowOpacity:.45,shadowRadius:10,shadowOffset:{width:0,height:5}}}><Icon name="play" size={30} color="#fff" style={{marginLeft:4}}/></LinearGradient></Tap></Pulse>
  </View>
  <View style={{marginTop:14}}><Bar value={it.tests?d.done/it.tests:0} colors={[it.color+'99',it.color]} height={6}/></View>
  <Text style={{fontSize:11,color:P.sub,marginTop:6}}>{d.done} of {fmt(it.tests)} finished{d.best!==null?' · best '+d.best+'%':''}</Text>
  <TestSheet it={it} n={open?n:null} x={x} o={o} state={state} onClose={()=>setOpen(false)} onStart={retake=>{setOpen(false);onTest(it,n,x,retake);}}/>
 </Card></FadeUp>;
}

// What each test covers (chapters / topics / level mix), 30 tests a page; kept on the phone per question-bank version.
export const PAGE=30;
const OUT={};const outKey=it=>'ojas.outline.'+it.exam+'.'+it.key;
export const pageOf=n=>Math.floor((Math.max(1,n)-1)/PAGE)*PAGE+1;
const FLY={};
function outlinePage(it,first){
 const f=outKey(it)+'@'+first;
 if(!FLY[f])FLY[f]=fetchPage(it,first).finally(()=>{delete FLY[f];});
 return FLY[f];
}
async function fetchPage(it,first){
 const k=outKey(it);let box=OUT[k];
 if(!box){try{box=JSON.parse(await AsyncStorage.getItem(k)||'null');}catch{}box=box&&box.v===it.version?box:{v:it.version,pages:{}};OUT[k]=box;}
 if(box.pages[first])return box.pages[first];
 const r=await api('student-outline',{query:{exam:it.exam,key:it.key,from:first}});
 if(r.version!==box.v){box={v:r.version,pages:{}};OUT[k]=box;}
 box.pages[first]=r.tests||[];AsyncStorage.setItem(k,JSON.stringify(box)).catch(()=>{});
 return box.pages[first];
}
// {n: outline row} for the given pages; 'loading' / 'failed' while not known.
export function useOutline(it,pages){
 const[rows,setRows]=useState({});const[state,setState]=useState('loading');const want=pages.join(',');
 useEffect(()=>{let live=true;setState('loading');
  Promise.all(pages.map(p=>outlinePage(it,p))).then(list=>{if(!live)return;const m={};list.flat().forEach(r=>{m[r.n]=r;});setRows(m);setState('ok');}).catch(()=>{if(live)setState('failed');});
  return()=>{live=false;};},[it.key,it.exam,want]);
 return [rows,state];
}
const nameOf=g=>g[0];
// Easy / moderate / hard share of one test, as one thin bar.
function LevelSplit({lv}){
 const t=(lv[0]+lv[1]+lv[2])||1;
 return <View style={{flexDirection:'row',alignItems:'center',marginTop:8}}>
  <View style={{flexDirection:'row',height:6,borderRadius:3,overflow:'hidden',width:84,backgroundColor:P.line}}>{[0,1,2].map(i=>lv[i]?<View key={i} style={{flex:lv[i],backgroundColor:[LV.easy.c,LV.moderate.c,LV.hard.c][i]}}/>:null)}</View>
  <Text style={{fontSize:10,color:P.sub,marginLeft:8,fontWeight:'700'}}>{[['E',0],['M',1],['H',2]].filter(([,i])=>lv[i]).map(([l,i])=>l+' '+lv[i]).join(' · ')}</Text>
 </View>;
}
// One test as a list row: number box, what it covers, status.
function TestRow({it,n,x,o,state,isNext,onPick,first,focus,reveal}){
 const ref=useRef(null);
 useEffect(()=>{if(!focus)return;const t=setTimeout(()=>{ref.current?.measureInWindow?.((_,y)=>reveal&&reveal(y));},350);return()=>clearTimeout(t);},[focus]);
 const done=x&&x[1],live=x&&!x[1];const chapterKind=!!it.chapterName;
 let box;
 if(done)box=<View><View style={[rowBox,{backgroundColor:'#fff',borderWidth:2,borderColor:DONE.c}]}><Text style={{color:DONE.c,fontSize:8,fontWeight:'900',letterSpacing:.6}}>{it.kind==='mock'?'MOCK':'TEST'}</Text><Text style={{color:DONE.ink,fontSize:n>999?14:18,fontWeight:'900'}}>{n}</Text></View><View style={{position:'absolute',right:-6,top:-6,width:24,height:24,borderRadius:12,backgroundColor:DONE.c,alignItems:'center',justifyContent:'center',borderWidth:2,borderColor:'#fff'}}><Icon name="checkmark" size={14} color="#fff"/></View></View>;
 else if(isNext)box=<LinearGradient colors={it.grad} start={{x:0,y:0}} end={{x:1,y:1}} style={rowBox}><Icon name="play" size={18} color="#fff" style={{marginLeft:2}}/><Text style={{color:'#fff',fontSize:12,fontWeight:'900'}}>{n}</Text></LinearGradient>;
 else box=<View style={[rowBox,{backgroundColor:live?P.soft:it.soft}]}><Text style={{color:live?P.brand:it.color,fontSize:8,fontWeight:'900',letterSpacing:.6}}>{it.kind==='mock'?'MOCK':'TEST'}</Text><Text style={{color:live?P.brand:it.color,fontSize:n>999?15:19,fontWeight:'900'}}>{n}</Text></View>;
 const status=done?null:live?['Resume',P.brand,P.soft]:isNext?['Up next',it.color,it.soft]:null;const sc=done?tone(x[2]||0):null;
 const groups=o?o.groups:[];
 const what=o?(groups.map(nameOf).join(' · ')+(o.more?'  +'+o.more+' more':'')):'';
 const header=it.kind==='mock'?(o&&o.subjects?o.subjects.map(([l,c])=>l+' '+c).join(' · '):null):chapterKind?it.chapterName:o?plural(groups.length+o.more,'chapter'):null;
 return <Tap label={'Test '+n+' details'} onPress={()=>onPick(n)} scale={.98}>
  <View ref={ref} collapsable={false} style={{flexDirection:'row',alignItems:'center',paddingVertical:12,paddingHorizontal:12,borderTopWidth:first?0:1,borderColor:done?'#bbf0d6':P.line,backgroundColor:focus?'#fff7d6':done?DONE.bg:isNext?it.soft+'66':'transparent',borderLeftWidth:focus||done?5:0,borderLeftColor:focus?'#f59e0b':DONE.c}}>
   {box}
   <View style={{flex:1,marginLeft:12}}>
    <View style={{flexDirection:'row',alignItems:'center'}}>
     <Text style={{fontSize:15,fontWeight:'900',color:P.ink}}>{it.kind==='mock'?'Mock':'Test'} {n}</Text>
     {status&&<View style={{marginLeft:8,paddingHorizontal:8,paddingVertical:2,borderRadius:10,backgroundColor:status[2]}}><Text style={{fontSize:10,fontWeight:'900',color:status[1]}}>{status[0]}</Text></View>}
     {done&&<View style={{marginLeft:8,flexDirection:'row',alignItems:'center',paddingHorizontal:8,paddingVertical:3,borderRadius:10,backgroundColor:DONE.c}}><Icon name="checkmark-done" size={11} color="#fff"/><Text style={{fontSize:10,fontWeight:'900',color:'#fff',marginLeft:3}}>COMPLETED</Text></View>}
     <View style={{flex:1}}/>
     {done?<View style={{alignItems:'flex-end'}}><Text style={{fontSize:17,fontWeight:'900',color:sc.c}}>{x[2]}%</Text><Text style={{fontSize:8,fontWeight:'900',color:P.sub}}>YOUR SCORE</Text></View>
      :<Text style={{fontSize:11,color:P.sub,fontWeight:'700'}}>{(o?o.questions:it.size)} Qs · {it.minutes} min</Text>}
    </View>
    {header?<View style={{flexDirection:'row',alignItems:'center',marginTop:3}}><Icon name={it.kind==='mock'?'layers':chapterKind?'book':'albums'} size={12} color={it.color}/><Text numberOfLines={1} style={{flex:1,fontSize:12,fontWeight:'800',color:it.color,marginLeft:4}}>{header}</Text></View>:null}
    {o?<Text numberOfLines={2} style={{fontSize:12,color:P.sub,marginTop:3,lineHeight:17}}>{(it.kind==='topic'||it.topicName?'Topic: ':chapterKind?'Topics: ':'Chapters: ')+what}</Text>
     :state==='loading'?<View><Skeleton width="85%" height={10} style={{marginTop:7}}/><Skeleton width="55%" height={10} style={{marginTop:6}}/></View>
     :<Text style={{fontSize:12,color:P.sub,marginTop:3}}>{it.line}</Text>}
    {o&&<LevelSplit lv={o.levels}/>}
   </View>
   {done?<View style={{marginLeft:6,alignItems:'center'}}><Icon name="stats-chart" size={16} color={DONE.c}/><Text style={{fontSize:8,fontWeight:'900',color:DONE.c,marginTop:1}}>RESULT</Text></View>:<Icon name="chevron-forward" size={18} color="#b4b9cc" style={{marginLeft:6}}/>}
  </View>
 </Tap>;
}
const DONE={c:'#059669',bg:'#ecfdf5',ink:'#065f46'};
const rowBox={width:54,height:54,borderRadius:16,alignItems:'center',justifyContent:'center'};

// Details of one test before it starts: what it covers, level mix, time, last score; Start / Resume / Result.
function TestSheet({it,n,x,o,state,onClose,onStart}){
 const ins=useSafeAreaInsets();const open=!!n;
 const done=x&&x[1],live=x&&!x[1];const chapterKind=!!it.chapterName;
 const groups=o?o.groups:[];const qs=o?o.questions:it.size;const top=groups.length?groups[0][1]:1;
 const what=it.kind==='topic'||it.topicName?'Topic':chapterKind?'Topics in this test':'Chapters in this test';
 const stat=(icon,v,l)=><View style={{flex:1,alignItems:'center',paddingVertical:10}}><Icon name={icon} size={18} color={it.color}/><Text style={{fontSize:16,fontWeight:'900',color:P.ink,marginTop:3}}>{v}</Text><Text style={{fontSize:10,color:P.sub,fontWeight:'700'}}>{l}</Text></View>;
 return <Modal visible={open} transparent animationType="slide" onRequestClose={onClose} statusBarTranslucent navigationBarTranslucent>
  <Pressable style={{flex:1,backgroundColor:'#0b1030aa'}} onPress={onClose} accessibilityLabel="Close"/>
  {open&&<View style={{backgroundColor:'#fff',borderTopLeftRadius:28,borderTopRightRadius:28,paddingHorizontal:18,paddingTop:10,paddingBottom:18+ins.bottom,maxHeight:'86%'}}>
   <View style={{alignSelf:'center',width:44,height:5,borderRadius:3,backgroundColor:P.line,marginBottom:14}}/>
   <ScrollView showsVerticalScrollIndicator={false} bounces={false}>
    <View style={{flexDirection:'row',alignItems:'center'}}>
     <LinearGradient colors={done?tone(x[2]||0).g:it.grad} start={{x:0,y:0}} end={{x:1,y:1}} style={{width:64,height:64,borderRadius:20,alignItems:'center',justifyContent:'center'}}>
      <Text style={{color:'#ffffffd8',fontSize:9,fontWeight:'900',letterSpacing:.6}}>{it.kind==='mock'?'MOCK':'TEST'}</Text><Text style={{color:'#fff',fontSize:n>999?17:22,fontWeight:'900'}}>{n}</Text>
     </LinearGradient>
     <View style={{flex:1,marginLeft:14}}>
      <Text style={{fontSize:22,fontWeight:'900',color:P.ink}}>{it.kind==='mock'?'Mock':'Test'} {n}</Text>
      <Text numberOfLines={2} style={{fontSize:12,color:P.sub,marginTop:2}}>{it.title}</Text>
     </View>
     <Pressable onPress={onClose} hitSlop={12} accessibilityLabel="Close"><Icon name="close-circle" size={28} color="#c3c7d6"/></Pressable>
    </View>
    {chapterKind&&<View style={{flexDirection:'row',alignItems:'center',marginTop:14,backgroundColor:it.soft,borderRadius:14,padding:10}}><Icon name="book" size={16} color={it.color}/><View style={{flex:1,marginLeft:8}}><Text style={{fontSize:10,fontWeight:'900',color:it.color,letterSpacing:.6}}>CHAPTER</Text><Text style={{fontSize:14,fontWeight:'900',color:P.ink}}>{it.chapterName}</Text></View>{it.lvl&&<LevelMeter level={it.lvl} size={16}/>}</View>}
    <View style={{flexDirection:'row',marginTop:12,backgroundColor:'#f6f7fb',borderRadius:16}}>
     {stat('help-circle',qs,'questions')}{stat('time',it.minutes+' min','time')}{stat(done?'trophy':live?'play-circle':'sparkles',done?x[2]+'%':live?'Started':'New',done?'last score':'status')}
    </View>
    {o&&it.kind==='mock'&&o.subjects&&<View style={{flexDirection:'row',gap:8,marginTop:12}}>{o.subjects.map(([l,c])=><View key={l} style={{flex:1,borderRadius:14,borderWidth:1,borderColor:P.line,padding:10,alignItems:'center'}}><Text style={{fontSize:16,fontWeight:'900',color:P.ink}}>{c}</Text><Text style={{fontSize:11,color:P.sub,fontWeight:'700'}}>{l}</Text></View>)}</View>}
    <Text style={{fontSize:13,fontWeight:'900',color:P.ink,marginTop:16,marginBottom:6}}>{what}</Text>
    {o?<View>{groups.map(([g,c])=><View key={g} style={{marginBottom:9}}>
      <View style={{flexDirection:'row',alignItems:'center'}}><Text numberOfLines={2} style={{flex:1,fontSize:13,color:P.ink,fontWeight:'700'}}>{g}</Text><Text style={{fontSize:12,color:P.sub,fontWeight:'800',marginLeft:8}}>{c} Qs</Text></View>
      <View style={{height:5,borderRadius:3,backgroundColor:P.line,marginTop:4,overflow:'hidden'}}><View style={{height:5,width:Math.max(8,Math.round(100*c/top))+'%',borderRadius:3,backgroundColor:it.color}}/></View>
     </View>)}
     {o.more>0&&<Text style={{fontSize:12,color:P.sub,fontWeight:'700'}}>+ {plural(o.more,chapterKind?'more topic':'more chapter')}</Text>}
     <Text style={{fontSize:13,fontWeight:'900',color:P.ink,marginTop:12,marginBottom:6}}>Difficulty</Text>
     <View style={{flexDirection:'row',gap:8}}>{[['easy',0],['moderate',1],['hard',2]].map(([l,i])=>{const L=LV[l];return <View key={l} style={{flex:1,borderRadius:14,backgroundColor:L.soft,paddingVertical:9,alignItems:'center'}}><LevelMeter level={l} size={13}/><Text style={{fontSize:15,fontWeight:'900',color:L.c,marginTop:4}}>{o.levels[i]}</Text><Text style={{fontSize:10,fontWeight:'800',color:L.c}}>{L.label}</Text></View>;})}</View>
    </View>
    :state==='loading'?<View><Skeleton width="90%" style={{marginTop:4}}/><Skeleton width="70%" style={{marginTop:10}}/><Skeleton width="80%" style={{marginTop:10}}/></View>
    :<Text style={{fontSize:12,color:P.sub}}>{it.line}</Text>}
    <View style={{flexDirection:'row',alignItems:'center',marginTop:14}}><Icon name="information-circle" size={14} color={P.sub}/><Text style={{flex:1,fontSize:11,color:P.sub,marginLeft:5}}>Timer starts when you tap {live?'Resume':'Start'}. You can mark questions for review and submit any time.</Text></View>
   </ScrollView>
   <View style={{flexDirection:'row',gap:10,marginTop:14}}>
    {done&&<GButton light title="Retake" icon="refresh" onPress={()=>onStart(true)} style={{flex:1}}/>}
    <GButton title={done?'See result':live?'Resume test':'Start test'} icon={done?'stats-chart':'play'} colors={it.grad} onPress={()=>onStart(false)} style={{flex:done?1.4:1}}/>
   </View>
  </View>}
 </Modal>;
}

// All tests of a series as a list, 30 at a time around the next test; jump to any number.
export function TestPath({it,progress,onTest,reveal}){
 const p=progress[it.key]||{};const next=nextOf(progress,it.key,it.tests);const[pick,setPick]=useState(null);const[focus,setFocus]=useState(null);
 const[lo,setLo]=useState(pageOf(next));const[hi,setHi]=useState(Math.min(it.tests,pageOf(next)+PAGE-1));const[jump,setJump]=useState('');
 const pages=[];for(let f=lo;f<=hi;f+=PAGE)pages.push(f);
 const[rows,state]=useOutline(it,pages);
 const n=Number(jump);const jumpOk=Number.isInteger(n)&&n>=1&&n<=it.tests;
 // Jump: bring that part of the list on screen and mark the test; the student taps it to see details.
 const go=()=>{if(!jumpOk)return;Keyboard.dismiss();if(n<lo||n>hi){const f=pageOf(n);setLo(f);setHi(Math.min(it.tests,f+PAGE-1));}setFocus({n,t:Date.now()});setJump('');};
 const list=[];for(let i=lo;i<=hi;i++)list.push(i);
 const more=(label,icon,onPress)=><Pressable onPress={onPress} style={{flexDirection:'row',alignItems:'center',justifyContent:'center',paddingVertical:12,borderTopWidth:1,borderColor:P.line}}><Icon name={icon} size={16} color={P.brand}/><Text style={{color:P.brand,fontWeight:'900',marginLeft:6}}>{label}</Text></Pressable>;
 return <View>
  {it.tests>PAGE&&<Card style={{marginBottom:12,flexDirection:'row',alignItems:'center'}} pad={10}>
   <IconTile name="navigate" color={P.brand} size={38}/>
   <View style={{flex:1,marginLeft:10}}><Text style={{fontWeight:'800',color:P.ink,fontSize:13}}>Jump to a test</Text><Text style={{fontSize:11,color:P.sub}}>1 – {fmt(it.tests)}</Text></View>
   <TextInput value={jump} onChangeText={v=>setJump(v.replace(/\D/g,'').slice(0,6))} keyboardType="number-pad" placeholder="No." placeholderTextColor="#a3a9bf" returnKeyType="go" onSubmitEditing={go} style={{width:74,height:40,borderRadius:12,borderWidth:1.5,borderColor:P.line,textAlign:'center',fontSize:15,fontWeight:'800',color:P.ink,marginRight:8,paddingVertical:0}}/>
   <Tap label="Go" disabled={!jumpOk} onPress={go}><LinearGradient colors={P.brandG} style={{height:40,paddingHorizontal:16,borderRadius:12,alignItems:'center',justifyContent:'center',opacity:jumpOk?1:.5}}><Text style={{color:'#fff',fontWeight:'900'}}>Go</Text></LinearGradient></Tap>
  </Card>}
  <Card pad={0} style={{overflow:'hidden'}}>
   {lo>1&&<Pressable onPress={()=>setLo(l=>Math.max(1,l-PAGE))} style={{flexDirection:'row',alignItems:'center',justifyContent:'center',paddingVertical:12,borderBottomWidth:1,borderColor:P.line}}><Icon name="chevron-up" size={16} color={P.brand}/><Text style={{color:P.brand,fontWeight:'900',marginLeft:6}}>Show tests {Math.max(1,lo-PAGE)} – {lo-1}</Text></Pressable>}
   {list.map((i,k)=><TestRow key={i} it={it} n={i} x={p[String(i)]} o={rows[i]} state={state} isNext={i===next&&!(p[String(i)]||[])[1]} onPick={setPick} first={k===0} focus={focus&&focus.n===i?focus.t:0} reveal={reveal}/>)}
   {hi<it.tests&&more('Show tests '+(hi+1)+' – '+Math.min(it.tests,hi+PAGE),'chevron-down',()=>setHi(h=>Math.min(it.tests,h+PAGE)))}
  </Card>
  {state==='failed'&&<Text style={{fontSize:11,color:P.sub,textAlign:'center',marginTop:8}}>Could not load what each test covers. You can still start any test.</Text>}
  <TestSheet it={it} n={pick} x={pick?p[String(pick)]:null} o={pick?rows[pick]:null} state={state} onClose={()=>setPick(null)} onStart={(retake)=>{const k=pick;setPick(null);onTest(it,k,p[String(k)],retake);}}/>
 </View>;
}

export function Hero({colors,icon,iconNode,kicker,title,line,onBack,children,pad=46}){
 return <LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:18,paddingTop:8,paddingBottom:pad,borderBottomLeftRadius:30,borderBottomRightRadius:30,overflow:'hidden'}}>
  <Spin style={{position:'absolute',right:-50,top:-50}} duration={16000}><View style={{width:200,height:200,borderRadius:64,borderWidth:22,borderColor:'#ffffff14'}}/></Spin>
  <Float style={{position:'absolute',left:-30,bottom:-30}} range={10}><View style={{width:120,height:120,borderRadius:60,backgroundColor:'#ffffff12'}}/></Float>
  <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Back" hitSlop={8} style={{alignSelf:'flex-start',flexDirection:'row',alignItems:'center',paddingVertical:8,paddingRight:14}}><View style={{width:34,height:34,borderRadius:17,backgroundColor:'#ffffff26',alignItems:'center',justifyContent:'center'}}><Icon name="chevron-back" size={20} color="#fff"/></View></Pressable>
  <FadeUp><View style={{flexDirection:'row',alignItems:'center',marginTop:6}}>
   <Pop><View style={{width:58,height:58,borderRadius:20,backgroundColor:'#ffffff2b',alignItems:'center',justifyContent:'center'}}>{iconNode||<Icon name={icon} size={30} color="#fff"/>}</View></Pop>
   <View style={{flex:1,marginLeft:14}}>{!!kicker&&<Badge text={kicker}/>}<Text style={{color:'#fff',fontSize:22,fontWeight:'900',marginTop:5,letterSpacing:-.3}} numberOfLines={3}>{title}</Text>{!!line&&<Text style={{color:'#ffffffd9',fontSize:12,marginTop:3}} numberOfLines={2}>{line}</Text>}</View>
  </View></FadeUp>
  {children}
  <Shine/>
 </LinearGradient>;
}
function HeroStats({items}){return <FadeUp delay={100}><View style={{flexDirection:'row',marginTop:16,backgroundColor:'#ffffff1f',borderRadius:18,paddingVertical:10}}>{items.map(([v,l],i)=><View key={l} style={{flex:1,alignItems:'center',borderLeftWidth:i?1:0,borderColor:'#ffffff30'}}>{typeof v==='number'?<Text style={{color:'#fff',fontWeight:'900',fontSize:17}}>{fmt(v)}</Text>:<Text style={{color:'#fff',fontWeight:'900',fontSize:17}}>{v}</Text>}<Text style={{color:'#ffffffc8',fontSize:10,fontWeight:'700'}}>{l}</Text></View>)}</View></FadeUp>;}

// One series: hero, up-next card, all tests.
export function SeriesScreen({it,progress,onBack,onTest,reveal}){
 const S=subj(it.subject);
 return <View>
  <Hero colors={it.grad.length>2?it.grad:[it.grad[0],it.grad[1],it.grad[1]]} icon={it.icon} iconNode={it.lvl?<LevelMeter level={it.lvl} size={26} light/>:null} kicker={it.kind==='mock'?'REAL EXAM PATTERN':(it.subject?S.label.toUpperCase()+' · ':'')+'TEST SERIES'} title={it.title} line={it.line} onBack={onBack}/>
  <UpNext it={it} progress={progress} onTest={onTest}/>
  <View style={{padding:16}}>
   <Section style={{marginTop:6}} title="All tests" sub={'Every test has its own questions · see what each one covers'}/>
   <TestPath it={it} progress={progress} onTest={onTest} reveal={reveal}/>
  </View>
 </View>;
}

// A chapter: level tabs with its tests, then topic tests.
export function ChapterScreen({chapter,subject,items,progress,onBack,onTest,onOpen,initialLevel,reveal}){
 const types=items.filter(x=>x.kind==='chapter-type'&&x.chapter===chapter.id);
 const S=subj(subject);
 const levels=['mix','easy','moderate','hard'].filter(l=>chapter.tests[l]);const[lvl,setLvl]=useState(levels.includes(initialLevel)?initialLevel:levels[0]);
 const key='chapter:'+chapter.id+(lvl==='mix'?'':':'+lvl);const it=items.find(x=>x.key===key);
 const topics=items.filter(x=>x.kind==='topic'&&x.chapter===chapter.id);
 const total=levels.reduce((n,l)=>n+chapter.tests[l],0)+topics.reduce((n,t)=>n+t.tests,0);
 return <View>
  <Hero colors={S.g} icon={S.icon} kicker={S.label.toUpperCase()+' · CLASS '+chapter.level} title={chapter.name} line={fmt(total)+' tests · '+plural(topics.length,'topic')} onBack={onBack} pad={52}/>
  <FadeUp delay={80}><Card pad={6} style={{marginHorizontal:16,marginTop:-36,flexDirection:'row',gap:6}}>{levels.map(l=>{const on=lvl===l;const L=LV[l];return <Tap key={l} label={L.label} onPress={()=>setLvl(l)} scale={.94} style={{flex:1}}><View style={{borderRadius:16,paddingVertical:10,alignItems:'center',backgroundColor:on?L.c:'transparent'}}><LevelMeter level={l} size={14} light={on}/><Text style={{fontSize:12,fontWeight:'900',color:on?'#fff':P.ink,marginTop:5}}>{L.label}</Text><Text style={{fontSize:10,fontWeight:'700',color:on?'#ffffffd0':P.sub}}>{fmt(chapter.tests[l])} tests</Text></View></Tap>;})}</Card></FadeUp>
  {types.length>0&&<View style={{paddingTop:16}}><Text style={{fontSize:12,fontWeight:'900',color:P.ink,paddingHorizontal:16}}>Only one question type</Text>
   <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:8,paddingHorizontal:16,paddingTop:8}}>{types.map(t=>{const F=FMT[t.format];const d=doneOf(progress,t.key).done;return <Tap key={t.key} label={t.title} onPress={()=>onOpen(t)} scale={.95}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:F.soft,borderRadius:16,paddingHorizontal:12,paddingVertical:9,borderWidth:1,borderColor:F.c+'33'}}><Icon name={F.icon} size={16} color={F.c}/><View style={{marginLeft:7}}><Text style={{fontSize:12,fontWeight:'900',color:F.c}}>{F.label}</Text><Text style={{fontSize:10,color:P.sub,fontWeight:'700'}}>{plural(t.tests,'test')}{d?' · '+d+' done':''}</Text></View></View></Tap>;})}</ScrollView></View>}
  {it&&<View key={it.key} style={{marginTop:48}}><UpNext it={it} progress={progress} onTest={onTest}/><View style={{padding:16}}><Section style={{marginTop:6}} title={LV[lvl].label+' tests'} sub={it.size+' questions each · '+LV[lvl].line}/><TestPath it={it} progress={progress} onTest={onTest} reveal={reveal}/></View></View>}
  {topics.length>0&&<View style={{paddingHorizontal:16}}><Section title="Topic tests" icon="locate" sub="Short 10-question tests on one topic"/>
   <Card pad={0} style={{paddingHorizontal:12}}>{topics.map((t,i)=><View key={t.key} style={{borderTopWidth:i?1:0,borderColor:P.line}}><SeriesRow it={t} progress={progress} onOpen={onOpen} flat/></View>)}</Card></View>}
 </View>;
}

// A subject: full tests, ladders, formats, speed drills, chapter list.
export function SubjectScreen({subject,cat,items,progress,onBack,onOpen,onChapter,onFormat}){
 const{width}=useWindowDimensions();
 const s=cat.subjects.find(x=>x.key===subject);const S=subj(subject);const[cls,setCls]=useState(0);
 if(!s)return null;
 const mine=items.filter(x=>x.subject===subject);
 const group=g=>mine.filter(x=>x.kind===g);
 const chapters=s.chapters.filter(c=>!cls||c.level===cls);
 const chDone=c=>['','easy','moderate','hard'].reduce((n,l)=>n+doneOf(progress,'chapter:'+c.id+(l?':'+l:'')).done,0);
 const start=[...group('full'),...group('speed')];const half=(width-44)/2;
 return <View>
  <Hero colors={S.g} icon={S.icon} kicker={cat.label+' TEST SERIES'} title={S.label} line={fmt(s.tests)+' tests · '+plural(s.chapters.length,'chapter')+' · a new test every time you finish one'} onBack={onBack} pad={22}>
   <HeroStats items={[[s.tests,'tests'],[s.chapters.length,'chapters'],[s.chapters.reduce((n,c)=>n+c.topics.length,0),'topics']]}/>
  </Hero>
  <View style={{paddingHorizontal:16}}>
   {start.length>0&&<><Section title="Start here" icon="rocket" sub="Whole syllabus, class-wise and speed"/><Card pad={0} style={{paddingHorizontal:12}}>{start.map((it,i)=><View key={it.key} style={{borderTopWidth:i?1:0,borderColor:P.line}}><SeriesRow it={it} progress={progress} onOpen={onOpen} flat/></View>)}</Card></>}
   {group('level').length>0&&<><Section title="Difficulty ladders" icon="trending-up" sub="Climb from warm-up to topper level"/>
    <View style={{flexDirection:'row',gap:10}}>{group('level').map((it,i)=>{const L=LV[it.lvl];const d=doneOf(progress,it.key);return <FadeUp key={it.key} delay={i*70} style={{flex:1}}><Tap label={it.title} onPress={()=>onOpen(it)}><Card pad={12} style={{alignItems:'flex-start',minHeight:132}}><IconTile soft={L.soft} size={40}><LevelMeter level={it.lvl} size={16}/></IconTile><Text style={{fontWeight:'900',color:P.ink,marginTop:10}}>{L.label}</Text><Text style={{fontSize:11,color:P.sub}}>{L.line}</Text><View style={{flex:1}}/><Text style={{fontSize:12,fontWeight:'900',color:L.c,marginTop:6}}>{fmt(it.tests)} tests</Text>{d.done>0&&<Text style={{fontSize:10,color:P.sub}}>{d.done} done</Text>}</Card></Tap></FadeUp>;})}</View></>}
   {group('type').length>0&&<><Section title="Question formats" icon="extension-puzzle" sub="Master every type the exam asks"/>
    <View style={{flexDirection:'row',flexWrap:'wrap',gap:12}}>{group('type').map((it,i)=><FadeUp key={it.key} delay={i*60} style={{width:half}}><Tap label={it.title} onPress={()=>onFormat?onFormat(it.format,subject):onOpen(it)}><Card pad={12} style={{flexDirection:'row',alignItems:'center'}}><IconTile name={it.icon} color={S.c} soft={S.soft} size={38}/><View style={{flex:1,marginLeft:10}}><Text numberOfLines={2} style={{fontWeight:'800',color:P.ink,fontSize:13}}>{it.short}</Text><Text style={{fontSize:11,color:S.c,fontWeight:'800',marginTop:1}}>{fmt(it.tests)} tests</Text></View></Card></Tap></FadeUp>)}</View></>}
   <Section title="Chapter-wise tests" icon="book" sub="Open a chapter for Easy, Moderate, Hard and topic tests"/>
   <View style={{flexDirection:'row',backgroundColor:'#e9e8f3',borderRadius:16,padding:4,marginBottom:12}}>{[[0,'All'],[11,'Class 11'],[12,'Class 12']].map(([k,l])=><Pressable key={k} onPress={()=>setCls(k)} style={{flex:1,paddingVertical:9,borderRadius:13,backgroundColor:cls===k?'#fff':'transparent',alignItems:'center'}}><Text style={{fontWeight:'900',fontSize:12,color:cls===k?S.c:P.sub}}>{l}</Text></Pressable>)}</View>
   {chapters.map((c,i)=>{const total=Object.values(c.tests).reduce((a,b)=>a+b,0)+c.topics.reduce((n,t)=>n+t.tests,0);const done=chDone(c);
    return <FadeUp key={c.id} delay={Math.min(i,10)*35}><Tap label={c.name} onPress={()=>onChapter(c,subject)} scale={.98}><Card pad={12} style={{flexDirection:'row',alignItems:'center',marginBottom:10}}>
     <View style={{width:44,height:44,borderRadius:14,backgroundColor:S.soft,alignItems:'center',justifyContent:'center'}}><Text style={{color:S.c,fontWeight:'900',fontSize:14}}>{String(i+1).padStart(2,'0')}</Text></View>
     <View style={{flex:1,marginLeft:12}}><Text numberOfLines={2} style={{fontWeight:'800',color:P.ink,fontSize:14}}>{c.name}</Text>
      <View style={{flexDirection:'row',alignItems:'center',marginTop:5,gap:10}}><View style={{flexDirection:'row',alignItems:'center',gap:4}}>{['easy','moderate','hard'].filter(l=>c.tests[l]).map(l=><View key={l} style={{width:8,height:8,borderRadius:4,backgroundColor:LV[l].c}}/>)}</View><Text style={{fontSize:11,color:P.sub}}>Class {c.level} · {plural(c.topics.length,'topic')}</Text></View>
      {done>0&&<View style={{marginTop:7}}><Bar value={done/total} colors={[S.c+'99',S.c]} height={4}/></View>}
     </View>
     <View style={{alignItems:'flex-end',marginLeft:8}}><Text style={{fontWeight:'900',color:S.c,fontSize:15}}>{fmt(total)}</Text><Text style={{fontSize:9,color:P.sub,fontWeight:'800'}}>TESTS</Text></View>
    </Card></Tap></FadeUp>;})}
  </View>
 </View>;
}

// Mock card: the strongest call to action.
// ---- question types (assertion-reason, statements, matching, diagrams, numericals) ----
export function formatTotals(items){const t={};items.forEach(x=>{if(x.format)t[x.format]=(t[x.format]||0)+x.tests;});return t;}
// Home / Tests tab rail: one colourful card per question type.
export function FormatRail({items,onFormat,title='Practise by question type',sub='Only Assertion, only Statements, only Match ... in any chapter'}){
 const t=formatTotals(items);const keys=FMT_KEYS.filter(k=>t[k]);
 if(!keys.length)return null;
 return <Rail title={title} icon="extension-puzzle" sub={sub}>{keys.map((k,i)=>{const F=FMT[k];return <FadeUp key={k} delay={i*60}><Tap label={F.label} onPress={()=>onFormat(k)}>
  <View style={{width:172,height:166,borderRadius:24,overflow:'hidden',elevation:5,shadowColor:F.c,shadowOpacity:.35,shadowRadius:10,shadowOffset:{width:0,height:5}}}><LinearGradient colors={F.g} start={{x:0,y:0}} end={{x:1,y:1}} style={{flex:1,padding:14}}>
   <View style={{position:'absolute',right:-22,top:-22,width:96,height:96,borderRadius:48,backgroundColor:'#ffffff1c'}}/>
   <Float style={{position:'absolute',right:12,top:16}} range={4} duration={2200+i*200}><View style={{gap:4}}>{F.sample.map(([b])=><View key={b} style={{minWidth:30,paddingHorizontal:6,height:20,borderRadius:10,backgroundColor:'#ffffff30',alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontSize:10,fontWeight:'900'}}>{b}</Text></View>)}</View></Float>
   <View style={{width:42,height:42,borderRadius:14,backgroundColor:'#ffffff2e',alignItems:'center',justifyContent:'center'}}><Icon name={F.icon} size={22} color="#fff"/></View>
   <View style={{flex:1}}/>
   <Text numberOfLines={1} style={{color:'#fff',fontWeight:'900',fontSize:15}}>{F.label}</Text>
   <Text numberOfLines={2} style={{color:'#ffffffd6',fontSize:11,marginTop:2,lineHeight:15}}>{F.desc}</Text>
   <View style={{flexDirection:'row',alignItems:'center',marginTop:8}}><Text style={{color:'#fff',fontWeight:'900',fontSize:12}}>{fmt(t[k])} tests</Text><Icon name="arrow-forward" size={13} color="#fff" style={{marginLeft:4}}/></View>
  </LinearGradient><Shine width={172}/></View>
 </Tap></FadeUp>;})}</Rail>;
}

// One question type: pick subject -> chapter -> whole chapter or one topic; every test has only that type.
export function FormatScreen({format,cat,items,progress,onBack,onOpen,initialSubject}){
 const F=FMT[format];
 const mine=items.filter(x=>x.format===format);
 const subs=cat.subjects.filter(s=>mine.some(x=>x.subject===s.key));
 const[sub,setSub]=useState(subs.some(s=>s.key===initialSubject)?initialSubject:subs[0]?.key);const[open,setOpen]=useState(null);const[cls,setCls]=useState(0);
 if(!F)return null;
 const s=cat.subjects.find(x=>x.key===sub);const S=subj(sub);
 const whole=mine.find(x=>x.kind==='type'&&x.subject===sub);
 const chs=s?s.chapters.filter(c=>c.types&&c.types[format]&&(!cls||c.level===cls)):[];
 const total=mine.reduce((n,x)=>n+x.tests,0);
 const nCh=new Set(mine.filter(x=>x.kind==='chapter-type').map(x=>x.chapter)).size;const nTop=mine.filter(x=>x.kind==='topic-type').length;
 return <View>
  <Hero colors={F.g} icon={F.icon} kicker={'QUESTION TYPE · '+cat.label} title={F.label} line={F.desc} onBack={onBack} pad={46}>
   <HeroStats items={[[total,'tests'],[nCh,'chapters'],[nTop,'topics']]}/>
  </Hero>
  <FadeUp delay={80}><Card style={{marginHorizontal:16,marginTop:-30}}>
   <Text style={{fontSize:11,fontWeight:'900',letterSpacing:1,color:F.c}}>HOW IT LOOKS</Text>
   {F.sample.map(([b,t])=><View key={b} style={{flexDirection:'row',alignItems:'center',marginTop:10}}><View style={{minWidth:34,height:28,paddingHorizontal:6,borderRadius:10,backgroundColor:F.soft,alignItems:'center',justifyContent:'center'}}><Text style={{color:F.c,fontWeight:'900',fontSize:12}}>{b}</Text></View><Text style={{flex:1,marginLeft:10,color:P.ink,fontSize:13}}>{t}</Text></View>)}
   <View style={{flexDirection:'row',alignItems:'center',marginTop:12,paddingTop:10,borderTopWidth:1,borderColor:P.line}}><Icon name="bulb" size={15} color="#f59e0b"/><Text style={{flex:1,fontSize:11,color:P.sub,marginLeft:6}}>Every test here has only {F.label} questions. Pick a chapter, or one topic inside it.</Text></View>
  </Card></FadeUp>
  {!subs.length?<View style={{padding:16}}><Card style={{alignItems:'center',paddingVertical:26}}><IconTile name={F.icon} color={F.c} soft={F.soft} size={52}/><Text style={{fontWeight:'900',color:P.ink,marginTop:10}}>Coming soon</Text><Text style={{fontSize:12,color:P.sub,marginTop:3,textAlign:'center'}}>{F.label} questions are being added for {cat.label}.</Text></Card></View>:
  <View style={{paddingHorizontal:16}}>
   {subs.length>1&&<View style={{flexDirection:'row',backgroundColor:'#e9e8f3',borderRadius:18,padding:4,marginTop:18}}>{subs.map(x=>{const X=subj(x.key);const on=x.key===sub;return <Pressable key={x.key} onPress={()=>{setSub(x.key);setOpen(null);}} style={{flex:1,paddingVertical:9,borderRadius:14,backgroundColor:on?'#fff':'transparent',alignItems:'center',flexDirection:'row',justifyContent:'center'}}><Icon name={X.icon} size={14} color={on?X.c:P.sub}/><Text style={{fontWeight:'900',fontSize:12,color:on?X.c:P.sub,marginLeft:5}}>{X.label}</Text></Pressable>;})}</View>}
   {whole&&<><Section title={'All of '+S.label} icon="library" sub={'Mixed chapters, only '+F.label}/><SeriesRow it={whole} progress={progress} onOpen={onOpen}/></>}
   <Section title="Choose a chapter" icon="book" sub="Tap a chapter for the whole chapter or one topic"/>
   <View style={{flexDirection:'row',backgroundColor:'#e9e8f3',borderRadius:16,padding:4,marginBottom:12}}>{[[0,'All'],[11,'Class 11'],[12,'Class 12']].map(([k,l])=><Pressable key={k} onPress={()=>setCls(k)} style={{flex:1,paddingVertical:8,borderRadius:13,backgroundColor:cls===k?'#fff':'transparent',alignItems:'center'}}><Text style={{fontWeight:'900',fontSize:12,color:cls===k?F.c:P.sub}}>{l}</Text></Pressable>)}</View>
   {chs.length===0&&<Text style={{color:P.sub,fontSize:12,textAlign:'center',marginVertical:10}}>No {F.label} tests in this class yet.</Text>}
   {chs.map((c,i)=>{const on=open===c.id;const chIt=mine.find(x=>x.key==='ctype:'+c.id+':'+format);const tops=mine.filter(x=>x.kind==='topic-type'&&x.chapter===c.id);const d=chIt?doneOf(progress,chIt.key).done:0;
    return <FadeUp key={c.id} delay={Math.min(i,10)*35}><Card pad={0} style={{marginBottom:10,overflow:'hidden',borderWidth:on?1.5:0,borderColor:F.c+'66'}}>
     <Tap label={c.name} onPress={()=>setOpen(on?null:c.id)} scale={.99}><View style={{flexDirection:'row',alignItems:'center',padding:12}}>
      <View style={{width:42,height:42,borderRadius:14,backgroundColor:F.soft,alignItems:'center',justifyContent:'center'}}><Text style={{color:F.c,fontWeight:'900'}}>{String(i+1).padStart(2,'0')}</Text></View>
      <View style={{flex:1,marginLeft:12}}><Text numberOfLines={2} style={{fontWeight:'800',color:P.ink,fontSize:14}}>{c.name}</Text><Text style={{fontSize:11,color:P.sub,marginTop:2}}>Class {c.level}{tops.length?' · '+plural(tops.length,'topic'):''}{d?' · '+d+' done':''}</Text></View>
      <View style={{alignItems:'flex-end',marginRight:6}}><Text style={{fontWeight:'900',color:F.c,fontSize:15}}>{fmt(c.types[format]+tops.reduce((n,t)=>n+t.tests,0))}</Text><Text style={{fontSize:9,color:P.sub,fontWeight:'800'}}>TESTS</Text></View>
      <Icon name={on?'chevron-up':'chevron-down'} size={18} color={P.sub}/>
     </View></Tap>
     {on&&<View style={{paddingHorizontal:12,paddingBottom:6,backgroundColor:'#fafbff',borderTopWidth:1,borderColor:P.line}}>
      {chIt&&<SeriesRow it={{...chIt,title:'Whole chapter'}} progress={progress} onOpen={()=>onOpen(chIt)} flat/>}
      {tops.length>0&&<Text style={{fontSize:10,fontWeight:'900',color:P.sub,letterSpacing:.8,marginTop:6}}>ONE TOPIC</Text>}
      {tops.map(t=><View key={t.key} style={{borderTopWidth:1,borderColor:P.line}}><SeriesRow it={{...t,title:t.topicName}} progress={progress} onOpen={()=>onOpen(t)} flat/></View>)}
     </View>}
    </Card></FadeUp>;})}
  </View>}
 </View>;
}

export function MockCard({m,progress,onOpen,delay=0}){
 const d=doneOf(progress,m.key);const n=nextOf(progress,m.key,m.tests);
 return <FadeUp delay={delay}><Tap label={m.title} onPress={()=>onOpen(m)} scale={.98}><View style={{borderRadius:26,overflow:'hidden',elevation:7,shadowColor:'#2a1c72',shadowOpacity:.4,shadowRadius:16,shadowOffset:{width:0,height:8}}}><LinearGradient colors={['#4a2db8','#6d3be8','#c026d3']} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18}}>
  <Spin style={{position:'absolute',right:-36,top:-36}} duration={14000}><View style={{width:150,height:150,borderRadius:48,borderWidth:20,borderColor:'#ffffff18'}}/></Spin>
  <Float style={{position:'absolute',right:20,top:22}} range={8}><View style={{width:62,height:62,borderRadius:31,backgroundColor:'#ffffff26',alignItems:'center',justifyContent:'center'}}><Icon name="flag" size={30} color="#fff"/></View></Float>
  <Badge text="REAL EXAM PATTERN" bg="#ffffff" color="#6d3be8" glow/>
  <Text style={{color:'#fff',fontSize:21,fontWeight:'900',marginTop:10,marginRight:80}}>{m.title}</Text>
  <Text style={{color:'#ffffffde',fontSize:12,marginTop:3,marginRight:80}}>{m.size} questions · {m.minutes} min</Text>
  <View style={{flexDirection:'row',alignItems:'center',marginTop:14}}><View style={{backgroundColor:'#fff',borderRadius:14,paddingHorizontal:14,paddingVertical:9,flexDirection:'row',alignItems:'center'}}><Icon name="play" size={14} color="#6d3be8"/><Text style={{color:'#6d3be8',fontWeight:'900',marginLeft:5}}>{d.live===n?'Resume':'Start'} mock {n}</Text></View><Text style={{color:'#fff',fontWeight:'700',marginLeft:12,fontSize:12}}>{fmt(m.tests)} papers · {d.done} done</Text></View>
 </LinearGradient><Shine/></View></Tap></FadeUp>;
}

export function popularOf(items){return [...items.filter(x=>x.kind==='speed'),...items.filter(x=>x.kind==='level'&&x.lvl==='hard'),...items.filter(x=>x.key.endsWith(':assertion-reason')),...items.filter(x=>x.key.endsWith(':statement'))].slice(0,10);}

// Tests tab: everything at a glance.
export function Explore({cat,items,progress,query,setQuery,onOpen,onChapter,onSubject,onFormat,error,onRetry}){
 const{width}=useWindowDimensions();
 const header=<LinearGradient colors={P.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:16,paddingTop:16,paddingBottom:20,borderBottomLeftRadius:30,borderBottomRightRadius:30,overflow:'hidden'}}>
  <Spin style={{position:'absolute',right:-60,top:-60}} duration={18000}><View style={{width:220,height:220,borderRadius:70,borderWidth:26,borderColor:'#7c5cf033'}}/></Spin>
  <FadeUp><Text style={{color:'#cfc8ff',fontSize:12,fontWeight:'800',letterSpacing:1}}>{cat?cat.label+' · OJAS ORIGINALS':'TEST SERIES'}</Text><View style={{flexDirection:'row',alignItems:'flex-end',marginTop:4}}>{cat?<CountUp value={cat.total} duration={1200} style={{color:'#fff',fontSize:36,fontWeight:'900',letterSpacing:-1}}/>:<Text style={{color:'#fff',fontSize:36,fontWeight:'900'}}>…</Text>}<Text style={{color:'#cfc8ff',fontWeight:'800',fontSize:15,marginLeft:8,marginBottom:7}}>ready tests</Text></View>
  <Text style={{color:'#cfc8ff',fontSize:13,marginBottom:14}}>No setup. Pick a series and start in one tap.</Text></FadeUp>
  <SearchBar value={query} onChange={setQuery} dark/>
  {!query&&<QuickChips dark onPick={setQuery}/>}
 </LinearGradient>;
 if(error&&!cat)return <View>{header}<View style={{padding:40,alignItems:'center'}}><IconTile name="cloud-offline" size={64} color={P.red}/><Text style={{color:P.ink,fontWeight:'800',textAlign:'center',marginTop:12}}>{error}</Text><View style={{marginTop:14}}><GButton title="Retry" icon="refresh" onPress={onRetry}/></View></View></View>;
 if(!cat)return <View>{header}<View style={{padding:16}}><SkeletonCard/><SkeletonCard/><SkeletonCard lines={2}/></View></View>;
 const mocks=items.filter(x=>x.kind==='mock');const popular=popularOf(items);
 const live=items.filter(x=>doneOf(progress,x.key).live);
 return <View>
  {header}
  {query?<View style={{paddingTop:16}}><SearchResults items={items} query={query} progress={progress} onOpen={onOpen} onChapter={onChapter} onClear={()=>setQuery('')}/></View>:<>
   {live.length>0&&<View style={{paddingHorizontal:16}}><Section title="Continue" icon="play-circle" sub="Pick up where you stopped"/>{live.slice(0,3).map(it=><SeriesRow key={it.key} it={it} progress={progress} onOpen={onOpen}/>)}</View>}
   <View style={{paddingHorizontal:16}}><Section title="Full mock tests" icon="flag" sub="Exactly like the real exam"/><View style={{gap:12}}>{mocks.map((m,i)=><MockCard key={m.key} m={m} progress={progress} onOpen={onOpen} delay={i*80}/>)}</View></View>
   <View style={{paddingHorizontal:16}}><Section title="Subjects" icon="apps" sub="Chapters, topics, levels and formats"/>
    <View style={{flexDirection:'row',flexWrap:'wrap',gap:12}}>{cat.subjects.map((s,i)=><SubjectTile key={s.key} s={s} width={(width-44)/2} delay={i*80} onPress={()=>onSubject(s.key)}/>)}</View></View>
   {onFormat&&<FormatRail items={items} onFormat={onFormat}/>}
   {popular.length>0&&<Rail title="Popular with toppers" icon="flame" sub="Speed drills, hard ladders, tricky formats">{popular.map((it,i)=><MiniCard key={it.key} it={it} progress={progress} onOpen={onOpen} delay={i*50}/>)}</Rail>}
  </>}
 </View>;
}
