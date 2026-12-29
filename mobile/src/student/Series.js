// Ready-made test series: catalogue cache, search, explore page, subject / chapter / series screens.
// Students never build a test: every test has a fixed number (Test 1, Test 2, ...) and starts in one tap.
import React,{useMemo,useState} from 'react';
import {View,Text,TextInput,ScrollView,Pressable,ActivityIndicator,useWindowDimensions} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {api} from '../api';
import {FadeUp,Tap,Badge,Shine,Float,Pulse,Pop,Spin,Bar,CountUp,Rotator,fmt,T,C} from './motion';

export const SUBJECTS={physics:['Physics','⚛️',T.ocean],chemistry:['Chemistry','🧪',T.emerald],biology:['Biology','🧬',T.rose],mathematics:['Mathematics','📐',T.gold]};
const LEVEL={mix:['Mixed','🎲',T.violet],easy:['Easy','🟢',T.emerald],moderate:['Moderate','🟡',T.gold],hard:['Hard','🔴',T.sunset]};

// ---- data -------------------------------------------------------------------
const MEM={};
// Catalogue is cached on the phone; the server sends it again only when the question bank changed.
export async function loadSeries(exam){
 let cached=MEM[exam];
 if(!cached){try{cached=JSON.parse(await AsyncStorage.getItem('ojas.series.'+exam)||'null');}catch{cached=null;}}
 const r=await api('student-series',{query:{exam,v:cached?cached.version+':'+exam:''}});
 let catalogue=cached?.catalogue;
 if(r.catalogue){catalogue=r.catalogue;const keep={version:r.version,catalogue};MEM[exam]=keep;AsyncStorage.setItem('ojas.series.'+exam,JSON.stringify(keep)).catch(()=>{});}
 else MEM[exam]=cached;
 return {catalogue,progress:r.progress||{}};
}
export function cachedSeries(exam){return MEM[exam]?.catalogue||null;}

// Every series as one flat list, for search and rails.
export function flatten(cat){
 if(!cat)return[];
 const out=[];
 cat.mocks.forEach(m=>out.push({key:m.key,kind:'mock',title:m.title,line:m.size+' questions · '+m.minutes+' min · real pattern',tests:m.tests,size:m.size,icon:'🏁',colors:T.night,subject:'',words:'mock full test paper exam pattern grand '+m.title}));
 cat.subjects.forEach(s=>{
  const[label,icon,colors]=SUBJECTS[s.key]||[s.label,'📘',T.violet];
  s.series.forEach(x=>out.push({key:x.key,kind:x.group,title:x.group==='full'&&x.key.startsWith('subject')?x.title:label+' · '+x.title,line:x.line+' · '+x.size+' Qs each',tests:x.tests,size:x.size,icon:x.icon,colors:T[x.theme]||colors,subject:s.key,words:label+' '+x.title+' '+x.line+(x.group==='speed'?' speed fast drill quick':'')+(x.key.includes(':11')?' class 11 first year':'')+(x.key.includes(':12')?' class 12 second year':'')}));
  s.chapters.forEach(c=>{
   out.push({key:'chapter:'+c.id,kind:'chapter',chapter:c.id,title:c.name,line:label+' · Class '+c.level+' · mixed levels',tests:c.tests.mix,size:20,icon,colors,subject:s.key,level:c.level,words:label+' '+c.name+' chapter class '+c.level});
   ['easy','moderate','hard'].forEach(l=>{if(c.tests[l])out.push({key:'chapter:'+c.id+':'+l,kind:'chapter-level',chapter:c.id,lvl:l,title:c.name+' · '+LEVEL[l][0],line:label+' · Class '+c.level+' · '+LEVEL[l][0]+' questions',tests:c.tests[l],size:15,icon:LEVEL[l][1],colors:LEVEL[l][2],subject:s.key,level:c.level,words:label+' '+c.name+' chapter '+l+' class '+c.level});});
   c.topics.forEach(t=>out.push({key:'topic:'+t.id,kind:'topic',chapter:c.id,title:t.name,line:c.name+' · topic test',tests:t.tests,size:10,icon:'🎯',colors:T.ocean,subject:s.key,level:c.level,words:label+' '+c.name+' '+t.name+' topic'}));
  });
 });
 return out;
}

const SYN={easy:'easy',simple:'easy',basic:'easy',beginner:'easy',medium:'moderate',moderate:'moderate',average:'moderate',hard:'hard',difficult:'hard',tough:'hard',advanced:'hard',topper:'hard',
 assertion:'assertion-reason',reason:'assertion-reason',ar:'assertion-reason',statement:'statement',statements:'statement',match:'matching',matching:'matching',diagram:'diagram',diagrams:'diagram',graph:'diagram',graphs:'diagram',numerical:'numerical',numericals:'numerical',numeric:'numerical',problems:'numerical',
 physics:'physics',phy:'physics',chemistry:'chemistry',chem:'chemistry',biology:'biology',bio:'biology',botany:'biology',zoology:'biology',maths:'mathematics',math:'mathematics',mathematics:'mathematics'};
const norm=s=>s.toLowerCase().replace(/[^a-z0-9 ]+/g,' ').replace(/\s+/g,' ').trim();

// "thermo hard", "assertion chemistry", "class 12 bio", "mock" ...
export function search(items,query){
 const q=norm(query);if(!q)return[];
 const tokens=q.split(' ');let level=null,format=null,subject=null,cls=null;const rest=[];
 tokens.forEach(t=>{const m=SYN[t];if(['easy','moderate','hard'].includes(m))level=m;else if(['physics','chemistry','biology','mathematics'].includes(m))subject=m;else if(m)format=m;else if(t==='11'||t==='12')cls=+t;else if(!['test','tests','series','class','paper','papers','questions','question','of','the','and','for','on','in'].includes(t))rest.push(t);});
 const scored=[];
 items.forEach(it=>{
  if(subject&&it.subject!==subject)return;
  if(cls&&it.level!==cls&&!(it.key.endsWith(':'+cls)))return;
  if(level&&!(it.lvl===level||it.key.endsWith(':'+level)))return;
  if(format&&!it.key.endsWith(':'+format))return;
  const hay=norm(it.title+' '+it.words);const words=hay.split(' ');let score=0;
  for(const r of rest){if(words.some(w=>w===r))score+=6;else if(words.some(w=>w.startsWith(r)))score+=4;else if(r.length>=3&&hay.includes(r))score+=2;else return;}
  if(rest.length&&norm(it.title).startsWith(rest.join(' ')))score+=8;
  if(cls&&it.key.endsWith(':'+cls))score+=6;
  score+=({mock:5,chapter:4,'chapter-level':3,full:3,level:3,type:3,speed:2,topic:1})[it.kind]||0;
  scored.push([score,it]);
 });
 scored.sort((a,b)=>b[0]-a[0]||b[1].tests-a[1].tests);
 return scored.slice(0,60).map(x=>x[1]);
}

export function doneOf(progress,key){const p=progress[key]||{};let done=0,best=null,live=null;Object.entries(p).forEach(([n,[id,sub,pct]])=>{if(sub){done++;if(best===null||pct>best)best=pct;}else live=+n;});return {done,best,live};}
export function nextOf(progress,key,tests){const p=progress[key]||{};for(let n=1;n<=tests;n++){const x=p[String(n)];if(!x||!x[1])return n;}return 1;}

// ---- small pieces -----------------------------------------------------------
export function SearchBar({value,onChange,onFocus,autoFocus,dark,hints}){
 const[focus,setFocus]=useState(false);
 return <View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:20,paddingHorizontal:14,minHeight:56,borderWidth:2,borderColor:focus?'#9b7bff':dark?'#ffffff00':C.line,elevation:focus?10:6,shadowColor:'#1b1446',shadowOpacity:.18,shadowRadius:14,shadowOffset:{width:0,height:6}}}>
  <Pulse scale={1.12} duration={1300}><Text style={{fontSize:20}}>🔍</Text></Pulse>
  <View style={{flex:1,marginLeft:10,justifyContent:'center'}}>
   {!value&&<View pointerEvents="none" style={{position:'absolute',left:0,right:0}}><Rotator items={hints||['Search any chapter or topic','Try “thermodynamics hard”','Try “assertion reason biology”','Try “class 12 chemistry”','Try “full mock”','Try “speed drill physics”']} style={{color:'#9aa0b8',fontSize:15}}/></View>}
   <TextInput value={value} onChangeText={onChange} autoFocus={autoFocus} onFocus={()=>{setFocus(true);onFocus?.();}} onBlur={()=>setFocus(false)} returnKeyType="search" autoCorrect={false} accessibilityLabel="Search tests" style={{fontSize:15,color:C.ink,minHeight:50}}/>
  </View>
  {!!value&&<Pressable onPress={()=>onChange('')} accessibilityLabel="Clear search" style={{padding:6}}><View style={{width:24,height:24,borderRadius:12,backgroundColor:'#eceaf6',alignItems:'center',justifyContent:'center'}}><Text style={{color:C.muted,fontWeight:'900',fontSize:12}}>✕</Text></View></Pressable>}
 </View>;
}

function Icon({colors,icon,size=48}){return <LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{width:size,height:size,borderRadius:size/3,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:size*.48}}>{icon}</Text></LinearGradient>;}

export function SeriesRow({it,progress,onOpen,delay=0}){
 const d=doneOf(progress,it.key);const pct=it.tests?d.done/it.tests:0;
 return <FadeUp delay={delay}><Tap label={it.title} onPress={()=>onOpen(it)} scale={.98}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:20,padding:12,marginBottom:9,borderWidth:1,borderColor:C.line,elevation:1}}>
  <Icon colors={it.colors} icon={it.icon}/>
  <View style={{flex:1,marginLeft:12}}>
   <Text numberOfLines={2} style={{fontWeight:'900',color:C.ink,fontSize:14}}>{it.title}</Text>
   <Text numberOfLines={1} style={{fontSize:11,color:C.muted,marginTop:2}}>{it.line}</Text>
   <View style={{flexDirection:'row',alignItems:'center',marginTop:7}}><View style={{flex:1}}><Bar value={pct} colors={it.colors} height={5}/></View><Text style={{fontSize:10,fontWeight:'800',color:d.done?it.colors[0]:C.muted,marginLeft:8}}>{d.done}/{fmt(it.tests)} done</Text></View>
  </View>
  <View style={{marginLeft:10,alignItems:'center'}}>{d.live?<Pulse><View style={{backgroundColor:C.soft,borderRadius:12,paddingHorizontal:8,paddingVertical:5}}><Text style={{color:C.purple,fontWeight:'900',fontSize:11}}>▶ {d.live}</Text></View></Pulse>:<View style={{backgroundColor:it.colors[0]+'18',borderRadius:12,paddingHorizontal:9,paddingVertical:5}}><Text style={{color:it.colors[0],fontWeight:'900',fontSize:12}}>{fmt(it.tests)}</Text><Text style={{color:it.colors[0],fontSize:8,fontWeight:'800',textAlign:'center'}}>TESTS</Text></View>}</View>
 </View></Tap></FadeUp>;
}

// Big gradient card used in rails.
export function SeriesCard({it,progress,onOpen,width=200,delay=0}){
 const d=doneOf(progress,it.key);
 return <FadeUp delay={delay}><Tap label={it.title} onPress={()=>onOpen(it)}><View style={{width,borderRadius:24,overflow:'hidden',elevation:6,shadowColor:it.colors[0],shadowOpacity:.35,shadowRadius:12,shadowOffset:{width:0,height:6}}}><LinearGradient colors={it.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:16,minHeight:150}}>
  <Float style={{position:'absolute',right:-18,top:-18}} range={8}><View style={{width:90,height:90,borderRadius:45,backgroundColor:'#ffffff1f'}}/></Float>
  <Text style={{fontSize:30}}>{it.icon}</Text>
  <Text numberOfLines={2} style={{color:'#fff',fontWeight:'900',fontSize:15,marginTop:8}}>{it.title}</Text>
  <Text numberOfLines={1} style={{color:'#ffffffd0',fontSize:11,marginTop:2}}>{it.line}</Text>
  <View style={{flexDirection:'row',alignItems:'center',marginTop:12}}><View style={{backgroundColor:'#ffffff2e',borderRadius:10,paddingHorizontal:8,paddingVertical:4}}><Text style={{color:'#fff',fontWeight:'900',fontSize:11}}>{fmt(it.tests)} tests</Text></View>{d.done>0&&<Text style={{color:'#fff',fontSize:11,fontWeight:'800',marginLeft:8}}>✓ {d.done} done</Text>}</View>
 </LinearGradient><Shine width={width}/></View></Tap></FadeUp>;
}

export function Rail({title,sub,children,action,onAction}){
 return <View style={{marginTop:22}}>
  <View style={{flexDirection:'row',alignItems:'flex-end',marginBottom:10,paddingHorizontal:16}}><View style={{flex:1}}><Text style={{fontSize:18,fontWeight:'900',color:C.ink}}>{title}</Text>{!!sub&&<Text style={{fontSize:12,color:C.muted,marginTop:1}}>{sub}</Text>}</View>{!!action&&<Pressable onPress={onAction} style={{paddingVertical:4}}><Text style={{color:C.purple,fontWeight:'900',fontSize:13}}>{action} ›</Text></Pressable>}</View>
  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:12,paddingHorizontal:16,paddingBottom:6}}>{children}</ScrollView>
 </View>;
}

// ---- search results ---------------------------------------------------------
export function SearchResults({items,query,progress,onOpen,onClear}){
 const rows=useMemo(()=>search(items,query),[items,query]);
 if(!rows.length)return <FadeUp><View style={{alignItems:'center',padding:30}}><Text style={{fontSize:46}}>🔭</Text><Text style={{fontWeight:'900',color:C.ink,fontSize:17,marginTop:8}}>No tests for “{query}”</Text><Text style={{color:C.muted,textAlign:'center',marginTop:4}}>Try a chapter name like “optics”, a level like “hard”, or a format like “assertion”.</Text><Pressable onPress={onClear} style={{marginTop:14}}><Text style={{color:C.purple,fontWeight:'900'}}>Clear search</Text></Pressable></View></FadeUp>;
 const total=rows.reduce((n,r)=>n+r.tests,0);
 return <View style={{paddingHorizontal:16}}>
  <FadeUp><View style={{flexDirection:'row',alignItems:'center',marginBottom:12}}><Pop><LinearGradient colors={T.violet} style={{borderRadius:14,paddingHorizontal:12,paddingVertical:7}}><Text style={{color:'#fff',fontWeight:'900'}}>{fmt(total)} tests</Text></LinearGradient></Pop><Text style={{color:C.muted,marginLeft:10,flex:1}} numberOfLines={1}>in {rows.length} series match “{query}”</Text></View></FadeUp>
  {rows.map((it,i)=><SeriesRow key={it.key} it={it} progress={progress} onOpen={onOpen} delay={Math.min(i,10)*40}/>)}
 </View>;
}

// ---- test tiles -------------------------------------------------------------
const tone=p=>p>=75?T.emerald:p>=45?T.gold:T.sunset;
export function TestGrid({it,progress,onTest,minutes}){
 const{width}=useWindowDimensions();const cols=width>=600?6:4;const gap=10;const w=Math.floor((width-32-gap*(cols-1))/cols);
 const[shown,setShown]=useState(Math.min(it.tests,48));const p=progress[it.key]||{};const next=nextOf(progress,it.key,it.tests);
 const tiles=[];for(let n=1;n<=shown;n++)tiles.push(n);
 return <View>
  <View style={{flexDirection:'row',flexWrap:'wrap',gap}}>
   {tiles.map(n=>{const x=p[String(n)];const done=x&&x[1],live=x&&!x[1],isNext=n===next&&!done;
    const inner=done?<LinearGradient colors={tone(x[2]||0)} start={{x:0,y:0}} end={{x:1,y:1}} style={{flex:1,borderRadius:18,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#ffffffd8',fontSize:10,fontWeight:'800'}}>TEST {n}</Text><Text style={{color:'#fff',fontSize:19,fontWeight:'900'}}>{x[2]}%</Text><Text style={{color:'#ffffffd0',fontSize:9}}>✓ done</Text></LinearGradient>
     :isNext?<LinearGradient colors={it.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{flex:1,borderRadius:18,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#ffffffd8',fontSize:10,fontWeight:'800'}}>TEST</Text><Text style={{color:'#fff',fontSize:24,fontWeight:'900'}}>{n}</Text><Text style={{color:'#fff',fontSize:9,fontWeight:'900'}}>{live?'▶ RESUME':'▶ START'}</Text><Shine width={w}/></LinearGradient>
     :<View style={{flex:1,borderRadius:18,alignItems:'center',justifyContent:'center',backgroundColor:live?C.soft:'#fff',borderWidth:1.5,borderColor:live?'#c4b5fd':C.line}}><Text style={{color:C.muted,fontSize:10,fontWeight:'800'}}>TEST</Text><Text style={{color:live?C.purple:C.ink,fontSize:22,fontWeight:'900'}}>{n}</Text><Text style={{color:live?C.purple:C.muted,fontSize:9,fontWeight:'700'}}>{live?'▶ resume':it.size+' Qs'}</Text></View>;
    const tile=<Tap key={n} label={'Test '+n} onPress={()=>onTest(it,n,x)} scale={.92}><View style={{width:w,height:w*1.05,borderRadius:18,overflow:'hidden',elevation:done||isNext?4:0,shadowColor:it.colors[0],shadowOpacity:.25,shadowRadius:8,shadowOffset:{width:0,height:4}}}>{inner}</View></Tap>;
    return isNext?<Pulse key={n} scale={1.04} duration={1100}>{tile}</Pulse>:tile;})}
  </View>
  {shown<it.tests&&<Pressable onPress={()=>setShown(s=>Math.min(it.tests,s+48))} style={{alignSelf:'center',marginTop:16,backgroundColor:C.soft,borderRadius:16,paddingHorizontal:20,paddingVertical:11}}><Text style={{color:C.purple,fontWeight:'900'}}>Show more tests ({fmt(it.tests-shown)} more)</Text></Pressable>}
 </View>;
}

function Hero({colors,icon,kicker,title,line,onBack,children}){
 return <LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:18,paddingTop:12,paddingBottom:22,borderBottomLeftRadius:32,borderBottomRightRadius:32,overflow:'hidden'}}>
  <Spin style={{position:'absolute',right:-50,top:-50}} duration={14000}><View style={{width:200,height:200,borderRadius:60,borderWidth:22,borderColor:'#ffffff14'}}/></Spin>
  <Float style={{position:'absolute',left:-30,bottom:-30}} range={10}><View style={{width:120,height:120,borderRadius:60,backgroundColor:'#ffffff12'}}/></Float>
  <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Back" style={{alignSelf:'flex-start',paddingVertical:8,paddingRight:14}}><Text style={{color:'#fff',fontWeight:'900',fontSize:15}}>‹ Back</Text></Pressable>
  <FadeUp><View style={{flexDirection:'row',alignItems:'center',marginTop:4}}><Pop><View style={{width:60,height:60,borderRadius:20,backgroundColor:'#ffffff2b',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:32}}>{icon}</Text></View></Pop><View style={{flex:1,marginLeft:14}}>{!!kicker&&<Badge text={kicker}/>}<Text style={{color:'#fff',fontSize:23,fontWeight:'900',marginTop:5}} numberOfLines={3}>{title}</Text>{!!line&&<Text style={{color:'#ffffffd9',fontSize:12,marginTop:3}}>{line}</Text>}</View></View></FadeUp>
  {children}
  <Shine/>
 </LinearGradient>;
}
function HeroStats({items}){return <FadeUp delay={120}><View style={{flexDirection:'row',marginTop:16,backgroundColor:'#ffffff1f',borderRadius:18,paddingVertical:10}}>{items.map(([v,l],i)=><View key={l} style={{flex:1,alignItems:'center',borderLeftWidth:i?1:0,borderColor:'#ffffff30'}}>{typeof v==='number'?<CountUp value={v} style={{color:'#fff',fontWeight:'900',fontSize:18}}/>:<Text style={{color:'#fff',fontWeight:'900',fontSize:18}}>{v}</Text>}<Text style={{color:'#ffffffc8',fontSize:10,fontWeight:'700'}}>{l}</Text></View>)}</View></FadeUp>;}

// One series: header + numbered tests.
export function SeriesScreen({it,progress,onBack,onTest,exam}){
 const d=doneOf(progress,it.key);const next=nextOf(progress,it.key,it.tests);
 return <View>
  <Hero colors={it.colors} icon={it.icon} kicker={it.kind==='mock'?'REAL EXAM PATTERN':'TEST SERIES'} title={it.title} line={it.line} onBack={onBack}>
   <HeroStats items={[[it.tests,'tests'],[d.done,'completed'],[d.best===null?'–':d.best+'%','best score']]}/>
   <FadeUp delay={200}><Tap label={'Start test '+next} onPress={()=>onTest(it,next,(progress[it.key]||{})[String(next)])}><View style={{marginTop:14,backgroundColor:'#fff',borderRadius:16,minHeight:52,alignItems:'center',justifyContent:'center',flexDirection:'row'}}><Text style={{color:it.colors[0],fontWeight:'900',fontSize:16}}>{d.live===next?'▶  Resume test '+next:'🚀  Start test '+next}</Text></View></Tap></FadeUp>
  </Hero>
  <View style={{padding:16}}>
   <Text style={{fontSize:17,fontWeight:'900',color:C.ink,marginBottom:4}}>All tests</Text>
   <Text style={{fontSize:12,color:C.muted,marginBottom:14}}>Every test has new questions · tap a finished test to see its result</Text>
   <TestGrid it={it} progress={progress} onTest={onTest}/>
  </View>
 </View>;
}

// A chapter: level tabs with tests, then topic tests.
export function ChapterScreen({chapter,subject,items,progress,onBack,onTest,onOpen}){
 const[label,icon,colors]=SUBJECTS[subject]||['', '📘',T.violet];
 const levels=['mix','easy','moderate','hard'].filter(l=>chapter.tests[l]);const[lvl,setLvl]=useState(levels[0]);
 const key='chapter:'+chapter.id+(lvl==='mix'?'':':'+lvl);const it=items.find(x=>x.key===key);
 const topics=items.filter(x=>x.kind==='topic'&&x.chapter===chapter.id);
 const total=levels.reduce((n,l)=>n+chapter.tests[l],0)+topics.reduce((n,t)=>n+t.tests,0);
 return <View>
  <Hero colors={colors} icon={icon} kicker={label.toUpperCase()+' · CLASS '+chapter.level} title={chapter.name} line={fmt(chapter.questions)+' questions in this chapter'} onBack={onBack}>
   <HeroStats items={[[total,'tests'],[topics.length,'topics'],[levels.length-1>0?levels.length-1:1,'levels']]}/>
  </Hero>
  <View style={{padding:16}}>
   <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:8,paddingBottom:14}}>{levels.map(l=>{const on=lvl===l;const[n,i,c]=LEVEL[l];return <Tap key={l} label={n} onPress={()=>setLvl(l)} scale={.94}><View style={{borderRadius:16,overflow:'hidden'}}>{on?<LinearGradient colors={c} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:16,paddingVertical:11,flexDirection:'row',alignItems:'center'}}><Text>{i}</Text><Text style={{color:'#fff',fontWeight:'900',marginLeft:6}}>{n}</Text><Text style={{color:'#ffffffd0',fontWeight:'800',marginLeft:6,fontSize:11}}>{chapter.tests[l]}</Text></LinearGradient>:<View style={{paddingHorizontal:16,paddingVertical:11,flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderWidth:1.5,borderColor:C.line,borderRadius:16}}><Text>{i}</Text><Text style={{color:C.ink,fontWeight:'800',marginLeft:6}}>{n}</Text><Text style={{color:C.muted,fontWeight:'800',marginLeft:6,fontSize:11}}>{chapter.tests[l]}</Text></View>}</View></Tap>;})}</ScrollView>
   {it&&<TestGrid key={it.key} it={it} progress={progress} onTest={onTest}/>}
   {topics.length>0&&<><Text style={{fontSize:17,fontWeight:'900',color:C.ink,marginTop:24,marginBottom:4}}>Topic-wise tests 🎯</Text><Text style={{fontSize:12,color:C.muted,marginBottom:12}}>Short 10-question tests on one topic</Text>
    {topics.map((t,i)=><SeriesRow key={t.key} it={t} progress={progress} onOpen={onOpen} delay={Math.min(i,8)*40}/>)}</>}
  </View>
 </View>;
}

// A subject: full tests, ladders, formats, speed drills, chapter list.
export function SubjectScreen({subject,cat,items,progress,onBack,onOpen,onChapter}){
 const s=cat.subjects.find(x=>x.key===subject);const[label,icon,colors]=SUBJECTS[subject]||[subject,'📘',T.violet];const[cls,setCls]=useState(0);
 if(!s)return null;
 const mine=items.filter(x=>x.subject===subject);
 const group=g=>mine.filter(x=>x.kind===g);
 const chapters=s.chapters.filter(c=>!cls||c.level===cls);
 const chDone=c=>['','easy','moderate','hard'].reduce((n,l)=>n+doneOf(progress,'chapter:'+c.id+(l?':'+l:'')).done,0);
 return <View>
  <Hero colors={colors} icon={icon} kicker={cat.label+' TEST SERIES'} title={label} line={fmt(s.questions)+' questions · new tests every time you finish one'} onBack={onBack}>
   <HeroStats items={[[s.tests,'tests'],[s.chapters.length,'chapters'],[s.chapters.reduce((n,c)=>n+c.topics.length,0),'topics']]}/>
  </Hero>
  {group('full').length>0&&<Rail title="Full syllabus tests 📚" sub="Mixed chapters, exam style">{group('full').map((it,i)=><SeriesCard key={it.key} it={it} progress={progress} onOpen={onOpen} delay={i*80}/>)}{group('speed').map(it=><SeriesCard key={it.key} it={it} progress={progress} onOpen={onOpen}/>)}</Rail>}
  {group('level').length>0&&<Rail title="Difficulty ladders 🪜" sub="Climb from easy to topper level">{group('level').map((it,i)=><SeriesCard key={it.key} it={it} progress={progress} onOpen={onOpen} width={170} delay={i*80}/>)}</Rail>}
  {group('type').length>0&&<Rail title="Question formats 🧩" sub="Master every type the exam asks">{group('type').map((it,i)=><SeriesCard key={it.key} it={it} progress={progress} onOpen={onOpen} width={170} delay={i*80}/>)}</Rail>}
  <View style={{padding:16,paddingTop:22}}>
   <Text style={{fontSize:18,fontWeight:'900',color:C.ink}}>Chapter-wise tests</Text><Text style={{fontSize:12,color:C.muted,marginBottom:12}}>Open a chapter for Easy, Moderate, Hard and topic tests</Text>
   <View style={{flexDirection:'row',backgroundColor:'#ecebf5',borderRadius:16,padding:4,marginBottom:12}}>{[[0,'All'],[11,'Class 11'],[12,'Class 12']].map(([k,l])=><Pressable key={k} onPress={()=>setCls(k)} style={{flex:1,paddingVertical:9,borderRadius:13,backgroundColor:cls===k?'#fff':'transparent',alignItems:'center'}}><Text style={{fontWeight:'900',fontSize:12,color:cls===k?C.purple:C.muted}}>{l}</Text></Pressable>)}</View>
   {chapters.map((c,i)=>{const total=Object.values(c.tests).reduce((a,b)=>a+b,0)+c.topics.reduce((n,t)=>n+t.tests,0);const done=chDone(c);
    return <FadeUp key={c.id} delay={Math.min(i,10)*40}><Tap label={c.name} onPress={()=>onChapter(c,subject)} scale={.98}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:20,padding:12,marginBottom:9,borderWidth:1,borderColor:C.line}}>
     <LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{width:46,height:46,borderRadius:15,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontWeight:'900',fontSize:13}}>{String(i+1).padStart(2,'0')}</Text></LinearGradient>
     <View style={{flex:1,marginLeft:12}}><Text numberOfLines={2} style={{fontWeight:'900',color:C.ink}}>{c.name}</Text>
      <View style={{flexDirection:'row',gap:5,marginTop:5,flexWrap:'wrap'}}>{['easy','moderate','hard'].filter(l=>c.tests[l]).map(l=><View key={l} style={{backgroundColor:LEVEL[l][2][0]+'18',borderRadius:8,paddingHorizontal:6,paddingVertical:2}}><Text style={{fontSize:9,fontWeight:'900',color:LEVEL[l][2][0]}}>{LEVEL[l][0].toUpperCase()} {c.tests[l]}</Text></View>)}<View style={{backgroundColor:'#eef6ff',borderRadius:8,paddingHorizontal:6,paddingVertical:2}}><Text style={{fontSize:9,fontWeight:'900',color:'#0f6fd6'}}>{c.topics.length} TOPICS</Text></View></View>
      {done>0&&<View style={{marginTop:6}}><Bar value={done/total} colors={colors} height={4}/></View>}
     </View>
     <View style={{alignItems:'center',marginLeft:8}}><Text style={{fontWeight:'900',color:colors[0],fontSize:16}}>{total}</Text><Text style={{fontSize:8,color:C.muted,fontWeight:'800'}}>TESTS</Text></View>
    </View></Tap></FadeUp>;})}
  </View>
 </View>;
}

// Tests tab: everything at a glance.
export function Explore({cat,items,progress,query,setQuery,onOpen,onSubject,error,onRetry}){
 const{width}=useWindowDimensions();
 if(error&&!cat)return <View style={{padding:40,alignItems:'center'}}><Text style={{color:C.red,textAlign:'center'}}>{error}</Text><Pressable onPress={onRetry} style={{marginTop:12}}><Text style={{color:C.purple,fontWeight:'900'}}>Retry</Text></Pressable></View>;
 if(!cat)return <View style={{padding:40,alignItems:'center'}}><ActivityIndicator size="large" color={C.purple}/><Text style={{color:C.muted,marginTop:10}}>Loading test series…</Text></View>;
 const mocks=items.filter(x=>x.kind==='mock');
 const popular=[...items.filter(x=>x.kind==='level'&&x.key.endsWith(':hard')),...items.filter(x=>x.key.includes(':assertion-reason')||x.key.includes(':statement')),...items.filter(x=>x.kind==='speed')].slice(0,10);
 const live=items.filter(x=>doneOf(progress,x.key).live);
 return <View>
  <LinearGradient colors={T.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:18,paddingTop:16,paddingBottom:24,borderBottomLeftRadius:32,borderBottomRightRadius:32,overflow:'hidden'}}>
   <Spin style={{position:'absolute',right:-60,top:-60}} duration={16000}><View style={{width:220,height:220,borderRadius:70,borderWidth:26,borderColor:'#7c5cf033'}}/></Spin>
   <Float style={{position:'absolute',left:20,bottom:10}} range={10}><Text style={{fontSize:22,opacity:.5}}>✨</Text></Float>
   <FadeUp><Badge text={cat.label+' · OJAS ORIGINALS'} bg="#ffffff22"/><View style={{flexDirection:'row',alignItems:'flex-end',marginTop:8}}><CountUp value={cat.total} duration={1400} style={{color:'#fff',fontSize:40,fontWeight:'900'}}/><Text style={{color:'#cfc8ff',fontWeight:'800',fontSize:16,marginLeft:8,marginBottom:8}}>ready tests</Text></View>
   <Text style={{color:'#cfc8ff',fontSize:13,marginBottom:14}}>No setup. Pick a series and start in one tap.</Text></FadeUp>
   <SearchBar value={query} onChange={setQuery} dark/>
  </LinearGradient>
  {query?<View style={{paddingTop:16}}><SearchResults items={items} query={query} progress={progress} onOpen={onOpen} onClear={()=>setQuery('')}/></View>:<>
   {live.length>0&&<View style={{paddingHorizontal:16,paddingTop:16}}><Text style={{fontSize:18,fontWeight:'900',color:C.ink,marginBottom:10}}>Continue ▶</Text>{live.slice(0,3).map(it=><SeriesRow key={it.key} it={it} progress={progress} onOpen={onOpen}/>)}</View>}
   {mocks.map(m=>{const d=doneOf(progress,m.key);return <FadeUp key={m.key} delay={80} style={{paddingHorizontal:16,marginTop:16}}><Tap label={m.title} onPress={()=>onOpen(m)} scale={.98}><View style={{borderRadius:26,overflow:'hidden',elevation:8,shadowColor:'#2d1f73',shadowOpacity:.4,shadowRadius:16,shadowOffset:{width:0,height:8}}}><LinearGradient colors={['#ff7a45','#ff4d6d','#7c3aed']} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18}}>
    <Float style={{position:'absolute',right:12,top:8}} range={10}><Text style={{fontSize:54}}>🏁</Text></Float>
    <Badge text="FULL MOCK TESTS" bg="#fff" color="#ff4d6d" glow/>
    <Text style={{color:'#fff',fontSize:22,fontWeight:'900',marginTop:10,marginRight:60}}>{m.title}</Text>
    <Text style={{color:'#ffffffe0',fontSize:12,marginTop:3}}>{m.line}</Text>
    <View style={{flexDirection:'row',alignItems:'center',marginTop:14}}><View style={{backgroundColor:'#fff',borderRadius:14,paddingHorizontal:14,paddingVertical:9}}><Text style={{color:'#ff4d6d',fontWeight:'900'}}>▶ Mock {nextOf(progress,m.key,m.tests)}</Text></View><Text style={{color:'#fff',fontWeight:'800',marginLeft:12,fontSize:12}}>{fmt(m.tests)} papers · {d.done} done</Text></View>
   </LinearGradient><Shine/></View></Tap></FadeUp>;})}
   <View style={{paddingHorizontal:16,marginTop:22}}><Text style={{fontSize:18,fontWeight:'900',color:C.ink}}>Subject-wise series</Text><Text style={{fontSize:12,color:C.muted,marginBottom:12}}>Full tests, chapters, topics, levels and formats</Text>
    <View style={{flexDirection:'row',flexWrap:'wrap',gap:12}}>{cat.subjects.map((s,i)=>{const[label,icon,colors]=SUBJECTS[s.key]||[s.label,'📘',T.violet];return <FadeUp key={s.key} delay={100+i*90} style={{width:(width-44)/2}}><Tap label={label} onPress={()=>onSubject(s.key)}><View style={{borderRadius:24,overflow:'hidden',elevation:6,shadowColor:colors[0],shadowOpacity:.35,shadowRadius:12,shadowOffset:{width:0,height:6}}}><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:16,height:150}}>
     <Spin style={{position:'absolute',right:-26,bottom:-26}} duration={12000+i*2000}><View style={{width:100,height:100,borderRadius:30,borderWidth:14,borderColor:'#ffffff22'}}/></Spin>
     <Float range={6} duration={2200+i*300}><Text style={{fontSize:34}}>{icon}</Text></Float>
     <Text style={{color:'#fff',fontWeight:'900',fontSize:17,marginTop:8}}>{label}</Text>
     <Text style={{color:'#ffffffe0',fontWeight:'800',fontSize:12,marginTop:2}}>{fmt(s.tests)} tests</Text>
     <Text style={{color:'#ffffffc0',fontSize:10,marginTop:1}}>{s.chapters.length} chapters · {fmt(s.questions)} Qs</Text>
    </LinearGradient><Shine width={(width-44)/2}/></View></Tap></FadeUp>;})}</View>
   </View>
   {popular.length>0&&<Rail title="Popular with toppers 🔥" sub="Hard ladders, tricky formats, speed">{popular.map((it,i)=><SeriesCard key={it.key} it={it} progress={progress} onOpen={onOpen} delay={i*60}/>)}</Rail>}
  </>}
 </View>;
}
