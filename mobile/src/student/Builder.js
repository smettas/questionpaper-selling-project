// Test builder: test type → subject → chapters/topics → formats → difficulty → length.
import React,{useEffect,useMemo,useState} from 'react';
import {View,Text,ScrollView,Pressable,TextInput,ActivityIndicator,Switch} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {api} from '../api';
import {FadeUp,Tap,Badge,Shine,T,C} from './motion';

let CATALOG=null;
export async function catalog(){if(!CATALOG){const r=await api('catalog');CATALOG=r;}return CATALOG;}
export const SUBJECTS={physics:['Physics','⚛️',T.ocean],chemistry:['Chemistry','🧪',T.emerald],biology:['Biology','🧬',T.rose],mathematics:['Mathematics','📐',T.gold]};
export const MODES=[
 {id:'chapter',title:'Chapter test',icon:'📘',line:'Whole chapters',colors:T.violet},
 {id:'topic',title:'Topic test',icon:'🎯',line:'Pick exact topics',colors:T.ocean},
 {id:'type',title:'Question types',icon:'🧩',line:'Assertion, matching…',colors:T.rose},
 {id:'level',title:'Difficulty level',icon:'📈',line:'Easy to difficult',colors:T.gold},
 {id:'mock',title:'Full mock',icon:'🏁',line:'Real exam pattern',colors:T.emerald},
];
const KINDS=[['mcq','Standard MCQ','🔘'],['assertion-reason','Assertion–Reason','⚖️'],['statement','Statements','📝'],['matching','Matching','🔗'],['diagram','Diagram based','🖼️'],['numerical','Numericals','🔢']];
const LEVELS=[['easy','Easy','🟢'],['moderate','Moderate','🟡'],['hard','Difficult','🔴']];
const COUNTS=[10,20,30,45,60,90];

function Chip({on,label,icon,count,onPress,colors=T.violet}){return <Tap label={label} onPress={onPress} scale={.95}><View style={{flexDirection:'row',alignItems:'center',paddingHorizontal:13,paddingVertical:10,borderRadius:16,borderWidth:1.5,borderColor:on?colors[0]:C.line,backgroundColor:on?colors[0]+'18':'#fff'}}>{!!icon&&<Text style={{marginRight:6}}>{icon}</Text>}<Text style={{fontWeight:on?'900':'700',color:on?colors[0]:C.ink,fontSize:13}}>{label}</Text>{count!==undefined&&<Text style={{marginLeft:6,fontSize:11,color:on?colors[0]:C.muted,fontWeight:'800'}}>{count}</Text>}</View></Tap>;}
function Section({n,title,hint,children,delay}){return <FadeUp delay={delay}><View style={{backgroundColor:'#fff',borderRadius:22,padding:16,marginBottom:12,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',alignItems:'center',marginBottom:12}}><LinearGradient colors={T.violet} style={{width:26,height:26,borderRadius:9,alignItems:'center',justifyContent:'center',marginRight:10}}><Text style={{color:'#fff',fontWeight:'900',fontSize:12}}>{n}</Text></LinearGradient><View style={{flex:1}}><Text style={{fontSize:15,fontWeight:'900',color:C.ink}}>{title}</Text>{!!hint&&<Text style={{fontSize:11,color:C.muted}}>{hint}</Text>}</View></View>{children}</View></FadeUp>;}

export function Builder({exam,exams,initialMode='chapter',onStart,busy}){
 const subjects=exams[exam].subjects;
 const[mode,setMode]=useState(initialMode),[subject,setSubject]=useState(subjects[0]),[data,setData]=useState(CATALOG),[error,setError]=useState(''),[chapters,setChapters]=useState([]),[topics,setTopics]=useState([]),[open,setOpen]=useState(null),[kinds,setKinds]=useState([]),[levels,setLevels]=useState([]),[count,setCount]=useState(30),[timed,setTimed]=useState(true),[search,setSearch]=useState('');
 useEffect(()=>{if(!data)catalog().then(setData).catch(e=>setError(e.message));},[]);
 useEffect(()=>{setMode(initialMode);},[initialMode]);
 useEffect(()=>{if(!subjects.includes(subject))setSubject(subjects[0]);},[exam]);
 useEffect(()=>{setChapters([]);setTopics([]);setOpen(null);},[subject]);
 const list=useMemo(()=>data?data.chapters.filter(c=>c.subject===subject&&c.available>0):[],[data,subject]);
 const topicsOf=useMemo(()=>{const m={};(data?.topics||[]).forEach(t=>{(m[t.chapter_id]=m[t.chapter_id]||[]).push(t);});return m;},[data]);
 const shown=list.filter(c=>!search||c.name.toLowerCase().includes(search.toLowerCase()));
 // Rows that count toward the selection: chosen topics, else chosen chapters.
 const pool=mode==='topic'?(data?.topics||[]).filter(t=>topics.includes(t.id)):list.filter(c=>chapters.includes(c.id));
 const avail=(fn)=>pool.reduce((n,r)=>n+fn(r),0);
 const total=avail(r=>r.available);
 const kindCount=k=>avail(r=>r.types?.[k]||0),levelCount=k=>avail(r=>r.difficulty?.[k]||0);
 // Formats and levels are counted separately; the estimate takes the smaller share.
 const estimate=(()=>{if(!total)return 0;let n=total;if(kinds.length)n=Math.min(n,kinds.reduce((s,k)=>s+kindCount(k),0));if(levels.length)n=Math.round(n*levels.reduce((s,k)=>s+levelCount(k),0)/total);return n;})();
 const toggle=(arr,set,v)=>set(arr.includes(v)?arr.filter(x=>x!==v):[...arr,v]);
 const isMock=mode==='mock';
 const need=mode==='type'&&!kinds.length?'Choose at least one question type':mode==='level'&&!levels.length?'Choose a difficulty level':!isMock&&!pool.length?(mode==='topic'?'Choose topics':'Choose chapters'):'';
 const minutes=Math.round(count*({neet:67,jee:144,kcet:80}[exam])/60);
 function start(){if(isMock)return onStart({mode:'mock',subject});onStart({mode:'custom',subject,chapters:mode==='topic'?[...new Set(pool.map(t=>t.chapter_id))]:chapters,topics:mode==='topic'?topics:[],kinds,levels,count:Math.min(count,Math.max(5,estimate)),timed,title:MODES.find(m=>m.id===mode).title+' · '+SUBJECTS[subject][0]});}
 if(error)return <View style={{padding:20}}><Text style={{color:C.red}}>{error}</Text></View>;
 return <View>
  <FadeUp><ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:10,paddingBottom:14}}>{MODES.map(m=>{const on=mode===m.id;return <Tap key={m.id} label={m.title} onPress={()=>setMode(m.id)}><View style={{width:128,borderRadius:20,overflow:'hidden',borderWidth:on?0:1,borderColor:C.line}}>{on?<LinearGradient colors={m.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:14,height:112}}><Text style={{fontSize:24}}>{m.icon}</Text><Text style={{color:'#fff',fontWeight:'900',marginTop:8}}>{m.title}</Text><Text style={{color:'#ffffffd0',fontSize:11,marginTop:2}}>{m.line}</Text></LinearGradient>:<View style={{padding:14,height:112,backgroundColor:'#fff'}}><Text style={{fontSize:24}}>{m.icon}</Text><Text style={{color:C.ink,fontWeight:'800',marginTop:8}}>{m.title}</Text><Text style={{color:C.muted,fontSize:11,marginTop:2}}>{m.line}</Text></View>}{on&&<Shine width={128}/>}</View></Tap>;})}</ScrollView></FadeUp>
  {(!isMock||exam==='kcet')&&<Section n={1} title="Subject" delay={60}><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{subjects.map(s=><Chip key={s} on={subject===s} label={SUBJECTS[s][0]} icon={SUBJECTS[s][1]} colors={SUBJECTS[s][2]} onPress={()=>setSubject(s)}/>)}</View></Section>}
  {isMock?<FadeUp delay={100}><LinearGradient colors={T.emerald} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:18,marginBottom:12}}><Badge text="REAL EXAM PATTERN"/><Text style={{color:'#fff',fontSize:20,fontWeight:'900',marginTop:8}}>{exam==='neet'?'180 questions · 200 minutes':exam==='jee'?'75 questions · 180 minutes':'60 questions · 80 minutes'}</Text><Text style={{color:'#ffffffde',marginTop:4,fontSize:13}}>{exam==='neet'?'Physics 45 · Chemistry 45 · Biology 90 · +4 / −1':exam==='jee'?'Physics 25 · Chemistry 25 · Maths 25 · +4 / −1':SUBJECTS[subject][0]+' · +1 per correct · no negative'}</Text></LinearGradient></FadeUp>:<>
  <Section n={2} title={mode==='topic'?'Topics':'Chapters'} hint={mode==='topic'?'Open a chapter and pick its topics':'Pick one or more chapters'} delay={100}>
   {!data?<ActivityIndicator color={C.purple}/>:<>
   <View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#f6f6fb',borderRadius:14,paddingHorizontal:12,marginBottom:10}}><Text>🔍</Text><TextInput value={search} onChangeText={setSearch} placeholder="Search chapters" placeholderTextColor="#a3a9bf" style={{flex:1,minHeight:44,marginLeft:8,color:C.ink}}/></View>
   {[11,12].map(level=>{const rows=shown.filter(c=>c.level===level);if(!rows.length)return null;return <View key={level}><Text style={{fontSize:11,fontWeight:'900',color:C.muted,letterSpacing:1,marginVertical:6}}>CLASS {level}</Text>{rows.map(c=>{const on=chapters.includes(c.id),ts=topicsOf[c.id]||[],picked=ts.filter(t=>topics.includes(t.id)).length,expanded=open===c.id;return <View key={c.id}><Pressable onPress={()=>mode==='topic'?setOpen(expanded?null:c.id):toggle(chapters,setChapters,c.id)} style={{flexDirection:'row',alignItems:'center',paddingVertical:11,borderBottomWidth:1,borderColor:'#f0f1f6'}}>
    {mode==='topic'?<View style={{width:24,height:24,borderRadius:8,backgroundColor:picked?C.purple:'#f1f2f8',alignItems:'center',justifyContent:'center',marginRight:10}}><Text style={{color:picked?'#fff':C.muted,fontWeight:'900',fontSize:11}}>{picked||'+'}</Text></View>:<View style={{width:24,height:24,borderRadius:8,borderWidth:2,borderColor:on?C.purple:'#cfd3e2',backgroundColor:on?C.purple:'#fff',alignItems:'center',justifyContent:'center',marginRight:10}}>{on&&<Text style={{color:'#fff',fontWeight:'900',fontSize:12}}>✓</Text>}</View>}
    <Text style={{flex:1,fontSize:14,color:C.ink,fontWeight:on||picked?'800':'500'}}>{c.name}</Text><Text style={{fontSize:11,color:C.muted}}>{c.available} Qs</Text>{mode==='topic'&&<Text style={{marginLeft:8,color:C.muted}}>{expanded?'▴':'▾'}</Text>}</Pressable>
    {expanded&&<View style={{paddingLeft:34,paddingVertical:6}}><Pressable onPress={()=>{const ids=ts.map(t=>t.id);const all=ids.every(i=>topics.includes(i));setTopics(all?topics.filter(i=>!ids.includes(i)):[...new Set([...topics,...ids])]);}} style={{paddingVertical:6}}><Text style={{color:C.purple,fontWeight:'800',fontSize:12}}>Select all topics</Text></Pressable>{ts.map(t=>{const tOn=topics.includes(t.id);return <Pressable key={t.id} onPress={()=>toggle(topics,setTopics,t.id)} style={{flexDirection:'row',alignItems:'center',paddingVertical:8}}><View style={{width:20,height:20,borderRadius:6,borderWidth:2,borderColor:tOn?C.teal:'#cfd3e2',backgroundColor:tOn?C.teal:'#fff',alignItems:'center',justifyContent:'center',marginRight:9}}>{tOn&&<Text style={{color:'#fff',fontSize:10,fontWeight:'900'}}>✓</Text>}</View><Text style={{flex:1,fontSize:13,color:C.ink}}>{t.name}</Text><Text style={{fontSize:10,color:C.muted}}>{t.available}</Text></Pressable>;})}</View>}
   </View>;})}</View>;})}
   {mode!=='topic'&&list.length>0&&<Pressable onPress={()=>setChapters(chapters.length===list.length?[]:list.map(c=>c.id))} style={{paddingTop:10}}><Text style={{color:C.purple,fontWeight:'800',fontSize:12}}>{chapters.length===list.length?'Clear all':'Select all chapters'}</Text></Pressable>}
   </>}
  </Section>
  <Section n={3} title="Question types" hint={mode==='type'?'Required for this test':'Optional · leave empty for all'} delay={140}><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{KINDS.filter(([k])=>k!=='numerical'||subject!=='mathematics').map(([k,l,i])=><Chip key={k} on={kinds.includes(k)} label={l} icon={i} count={pool.length?kindCount(k):undefined} colors={T.rose} onPress={()=>toggle(kinds,setKinds,k)}/>)}</View></Section>
  <Section n={4} title="Difficulty" hint={mode==='level'?'Required for this test':'Optional · leave empty for a mix'} delay={180}><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{LEVELS.map(([k,l,i])=><Chip key={k} on={levels.includes(k)} label={l} icon={i} count={pool.length?levelCount(k):undefined} colors={T.gold} onPress={()=>toggle(levels,setLevels,k)}/>)}</View></Section>
  <Section n={5} title="Number of questions" delay={220}><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{COUNTS.map(n=><Chip key={n} on={count===n} label={String(n)} onPress={()=>setCount(n)}/>)}</View><View style={{flexDirection:'row',alignItems:'center',marginTop:14}}><View style={{flex:1}}><Text style={{fontWeight:'800',color:C.ink}}>⏱ Timed test</Text><Text style={{fontSize:11,color:C.muted}}>{timed?'About '+minutes+' minutes at exam speed':'No timer · practise at your pace'}</Text></View><Switch value={timed} onValueChange={setTimed} trackColor={{true:'#c4b5fd',false:'#dfe2ee'}} thumbColor={timed?C.purple:'#fff'}/></View></Section>
  </>}
  {!!pool.length&&!isMock&&<Text style={{textAlign:'center',color:estimate<count?C.amber:C.muted,fontSize:12,marginBottom:8,fontWeight:'700'}}>{estimate<count?'Only about '+estimate+' questions match: the test will have that many.':'About '+estimate+' questions match your choices'}</Text>}
  <Tap label="Start test" onPress={start} disabled={!!need||busy}><View style={{borderRadius:20,overflow:'hidden'}}><LinearGradient colors={need?['#b9bdd0','#a7abc0']:T.violet} start={{x:0,y:0}} end={{x:1,y:0}} style={{minHeight:58,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontSize:16,fontWeight:'900'}}>{busy?'Preparing your test…':need||'🚀  Start test'+(isMock?'':' · '+Math.min(count,Math.max(5,estimate||count))+' questions')}</Text></LinearGradient>{!need&&<Shine/>}</View></Tap>
 </View>;
}
