// Student dashboard: Home · Tests · Grand · Me, plus series, subject, chapter, exam and result screens.
import React,{useCallback,useEffect,useMemo,useRef,useState} from 'react';
import {View,Text,ScrollView,Pressable,Alert,ActivityIndicator,RefreshControl,BackHandler,Animated,ToastAndroid,Platform,useWindowDimensions} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {StatusBar} from 'expo-status-bar';
import {LinearGradient} from 'expo-linear-gradient';
import {api} from '../api';
import {FadeUp,Tap,Badge,Shine,Float,Pulse,Pop,Spin,LiveDot,CountUp,Bar,useCountdown,longClock,fmt,T,C} from './motion';
import {TestPlayer} from './TestPlayer';
import {Result} from './Result';
import {GrandTests} from './Grand';
import {PromoCarousel} from './Promos';
import {loadSeries,cachedSeries,flatten,doneOf,nextOf,SearchBar,SearchResults,SeriesRow,SeriesCard,Rail,SeriesScreen,ChapterScreen,SubjectScreen,Explore,SUBJECTS} from './Series';

const toast=m=>Platform.OS==='android'?ToastAndroid.show(m,ToastAndroid.SHORT):Alert.alert(m);
const withSkew=a=>({...a,skew:a.now?Date.now()-new Date(a.now).getTime():0});
const ago=s=>{const m=Math.round((Date.now()-new Date(s))/60000);return m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':Math.round(m/1440)+' d ago';};
function greeting(){const h=new Date().getHours();return h<12?'Good morning':h<17?'Good afternoon':'Good evening';}
const EXAMS=[['neet','NEET','🩺'],['jee','JEE','⚙️'],['kcet','KCET','🏛️']];

// Sliding NEET | JEE | KCET switch: the only place the exam is chosen.
function ExamSwitch({value,onChange}){
 const[w,setW]=useState(0);const i=Math.max(0,EXAMS.findIndex(e=>e[0]===value));const a=useRef(new Animated.Value(i)).current;
 useEffect(()=>{Animated.spring(a,{toValue:i,useNativeDriver:true,friction:7,tension:90}).start();},[i]);
 const seg=w/EXAMS.length;
 return <View onLayout={e=>setW(e.nativeEvent.layout.width-8)} style={{flexDirection:'row',backgroundColor:'#ffffff1a',borderRadius:18,padding:4,borderWidth:1,borderColor:'#ffffff26',marginTop:16}}>
  {w>0&&<Animated.View style={{position:'absolute',top:4,bottom:4,left:4,width:seg,borderRadius:14,overflow:'hidden',transform:[{translateX:a.interpolate({inputRange:[0,1],outputRange:[0,seg]})}]}}><LinearGradient colors={['#ffffff','#f1edff']} style={{flex:1}}/></Animated.View>}
  {EXAMS.map(([k,l,icon])=>{const on=k===value;return <Pressable key={k} accessibilityRole="tab" accessibilityState={{selected:on}} accessibilityLabel={l} onPress={()=>onChange(k)} style={{flex:1,paddingVertical:10,alignItems:'center',flexDirection:'row',justifyContent:'center'}}><Text style={{fontSize:15}}>{icon}</Text><Text style={{marginLeft:6,fontWeight:'900',fontSize:14,color:on?C.purple:'#e6e1ff'}}>{l}</Text></Pressable>;})}
 </View>;
}

function Header({home,exam,onExam,query,setQuery}){
 const name=(home?.name||'').split(' ')[0];const st=home?.streak||{days:0,week:[]};
 return <LinearGradient colors={T.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:16,paddingTop:12,paddingBottom:20,borderBottomLeftRadius:34,borderBottomRightRadius:34,overflow:'hidden'}}>
  <Spin style={{position:'absolute',top:-70,right:-60}} duration={18000}><View style={{width:230,height:230,borderRadius:80,borderWidth:30,borderColor:'#7c5cf030'}}/></Spin>
  <Float style={{position:'absolute',bottom:-30,left:-30}} range={8} duration={3000}><View style={{width:130,height:130,borderRadius:65,backgroundColor:'#22c3c31f'}}/></Float>
  <Float style={{position:'absolute',top:60,right:120}} range={12} duration={2400}><Text style={{fontSize:14,opacity:.6,color:'#fff'}}>✦</Text></Float>
  <View style={{flexDirection:'row',alignItems:'center'}}>
   <View style={{flex:1}}><Text style={{color:'#cfc8ff',fontSize:13}}>{greeting()} 👋</Text><Text numberOfLines={1} style={{color:'#fff',fontSize:25,fontWeight:'900'}}>{name||'Student'}</Text></View>
   <View style={{alignItems:'flex-end'}}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#ffffff1c',borderRadius:16,paddingHorizontal:10,paddingVertical:6}}>{st.days>0?<Pulse scale={1.15}><Text style={{fontSize:18}}>🔥</Text></Pulse>:<Text style={{fontSize:18,opacity:.6}}>🔥</Text>}<Text style={{color:'#fff',fontWeight:'900',marginLeft:4}}>{st.days}</Text><Text style={{color:'#cfc8ff',fontSize:11,marginLeft:3}}>day{st.days===1?'':'s'}</Text></View>
    <View style={{flexDirection:'row',gap:3,marginTop:6}}>{(st.week.length?st.week:Array(7).fill(false)).map((on,i)=><View key={i} style={{width:8,height:8,borderRadius:4,backgroundColor:on?'#fbbf24':'#ffffff2e'}}/>)}</View></View>
  </View>
  <ExamSwitch value={exam} onChange={onExam}/>
  <View style={{marginTop:14}}><SearchBar value={query} onChange={setQuery} dark/></View>
 </LinearGradient>;
}

// Auto-playing feature slides at the top of Home.
function Slides({slides}){
 const{width}=useWindowDimensions();const w=width-32;const ref=useRef(null),[index,setIndex]=useState(0),touching=useRef(false);
 useEffect(()=>{if(slides.length<2)return;const id=setInterval(()=>{if(touching.current)return;setIndex(i=>{const n=(i+1)%slides.length;ref.current?.scrollTo({x:n*(w+12),animated:true});return n;});},4500);return()=>clearInterval(id);},[slides.length,w]);
 if(!slides.length)return null;
 return <View style={{marginTop:16}}>
  <ScrollView ref={ref} horizontal showsHorizontalScrollIndicator={false} snapToInterval={w+12} decelerationRate="fast" contentContainerStyle={{gap:12,paddingHorizontal:16}} onTouchStart={()=>{touching.current=true;}} onTouchEnd={()=>setTimeout(()=>{touching.current=false;},3500)} onMomentumScrollEnd={e=>setIndex(Math.round(e.nativeEvent.contentOffset.x/(w+12)))}>
   {slides.map(s=><Tap key={s.id} label={s.title} onPress={s.go} scale={.98}><View style={{width:w,borderRadius:28,overflow:'hidden',elevation:8,shadowColor:s.colors[1],shadowOpacity:.4,shadowRadius:16,shadowOffset:{width:0,height:8}}}><LinearGradient colors={s.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:20,height:196}}>
    <Spin style={{position:'absolute',right:-40,top:-40}} duration={15000}><View style={{width:170,height:170,borderRadius:56,borderWidth:22,borderColor:'#ffffff1c'}}/></Spin>
    <Float style={{position:'absolute',right:18,bottom:22}} range={12}><Text style={{fontSize:64}}>{s.icon}</Text></Float>
    <Badge text={s.badge} bg="#fff" color={s.colors[1]} glow={s.glow}/>
    <Text style={{color:'#fff',fontSize:23,fontWeight:'900',marginTop:12,marginRight:80}} numberOfLines={2}>{s.title}</Text>
    <Text style={{color:'#ffffffe0',fontSize:13,marginTop:4,marginRight:80}} numberOfLines={2}>{s.line}</Text>
    <View style={{position:'absolute',left:20,bottom:18,backgroundColor:'#fff',borderRadius:14,paddingHorizontal:16,paddingVertical:9}}><Text style={{color:s.colors[1],fontWeight:'900'}}>{s.cta} →</Text></View>
   </LinearGradient><Shine width={w}/></View></Tap>)}
  </ScrollView>
  {slides.length>1&&<View style={{flexDirection:'row',justifyContent:'center',gap:6,marginTop:10}}>{slides.map((s,i)=><View key={s.id} style={{height:6,width:i===index?24:6,borderRadius:3,backgroundColor:i===index?C.purple:'#d6d3ea'}}/>)}</View>}
 </View>;
}

function LiveAlert({home,onGo}){const g=home.grand;const live=g.live[0],next=g.upcoming[0];const left=useCountdown(next?.starts_at||new Date().toISOString());if(!live&&!next)return null;
 return <FadeUp delay={140} style={{paddingHorizontal:16}}><Tap label="Grand tests" onPress={onGo} scale={.98}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:live?'#fff1f3':'#f3f0ff',borderRadius:20,padding:14,marginTop:14,borderWidth:1.5,borderColor:live?'#fecdd3':'#ddd6fe'}}>{live?<LiveDot/>:<Text style={{fontSize:22}}>⏳</Text>}<View style={{flex:1,marginLeft:8}}><Text style={{fontWeight:'900',color:live?C.red:C.purple,fontSize:11,letterSpacing:1}}>{live?'GRAND TEST LIVE NOW':'NEXT GRAND TEST'}</Text><Text numberOfLines={1} style={{fontWeight:'800',color:C.ink,marginTop:2}}>{(live||next).title}</Text></View><View style={{backgroundColor:live?C.red:C.purple,borderRadius:12,paddingHorizontal:12,paddingVertical:8}}><Text style={{color:'#fff',fontWeight:'900',fontSize:12}}>{live?'Join ▶':longClock(left)}</Text></View></View></Tap></FadeUp>;}

function Stats({home}){const t=home.totals;return <FadeUp delay={200} style={{paddingHorizontal:16}}><View style={{flexDirection:'row',gap:8,marginTop:14}}>{[['📝',t.tests,'Tests taken',C.purple],['🎯',t.accuracy,'Accuracy',C.green,'%'],['✅',t.correct,'Correct',C.teal]].map(([i,v,l,c,s])=><View key={l} style={{flex:1,backgroundColor:'#fff',borderRadius:18,padding:12,borderWidth:1,borderColor:C.line}}><Text>{i}</Text><CountUp value={v} suffix={s||''} style={{fontSize:22,fontWeight:'900',color:c,marginTop:4}}/><Text style={{fontSize:11,color:C.muted,fontWeight:'700'}}>{l}</Text></View>)}</View></FadeUp>;}

function Title({children,sub,action,onAction}){return <View style={{flexDirection:'row',alignItems:'flex-end',marginTop:24,marginBottom:10}}><View style={{flex:1}}><Text style={{fontSize:18,fontWeight:'900',color:C.ink}}>{children}</Text>{!!sub&&<Text style={{fontSize:12,color:C.muted,marginTop:1}}>{sub}</Text>}</View>{!!action&&<Pressable onPress={onAction}><Text style={{color:C.purple,fontWeight:'900',fontSize:13}}>{action} ›</Text></Pressable>}</View>;}

function Smart({home,onStart}){const weak=home.weak[0];return <View style={{flexDirection:'row',gap:10}}>
 <FadeUp delay={100} style={{flex:1}}><Tap label="Weak points test" onPress={()=>onStart({mode:'weak'})}><LinearGradient colors={T.ocean} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:14,minHeight:140}}><Text style={{fontSize:26}}>🧠</Text><Text style={{color:'#fff',fontWeight:'900',fontSize:15,marginTop:6}}>Weak points test</Text><Text numberOfLines={2} style={{color:'#ffffffd9',fontSize:11,marginTop:3}}>{weak?weak.chapter+' · '+weak.accuracy+'%':'Unlocks after a few tests'}</Text></LinearGradient></Tap></FadeUp>
 <FadeUp delay={160} style={{flex:1}}><Tap label="Mistake replay" onPress={()=>onStart({mode:'replay'})}><LinearGradient colors={T.rose} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:14,minHeight:140}}><View style={{flexDirection:'row',justifyContent:'space-between'}}><Text style={{fontSize:26}}>🔁</Text>{home.mistakes>0&&<Pulse><View style={{backgroundColor:'#fff',borderRadius:12,paddingHorizontal:8,paddingVertical:3}}><Text style={{color:'#e0336f',fontWeight:'900',fontSize:12}}>{home.mistakes}</Text></View></Pulse>}</View><Text style={{color:'#fff',fontWeight:'900',fontSize:15,marginTop:6}}>Mistake replay</Text><Text style={{color:'#ffffffd9',fontSize:11,marginTop:3}}>{home.mistakes?'Questions you got wrong come back':'Your mistakes return here'}</Text></LinearGradient></Tap></FadeUp>
</View>;}

function Soon(){const items=[['📚','PYQ papers','Last 15 years · all sets',T.violet],['🔮','OJAS expected papers','Built from 15-year trends',T.emerald],['📥','Study material','PDF downloads',T.gold]];
 return <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:10,paddingHorizontal:16}}>{items.map(([i,t,l,c])=><Tap key={t} label={t} onPress={()=>toast(t+' is coming soon')}><View style={{width:170,backgroundColor:'#fff',borderRadius:20,padding:14,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',justifyContent:'space-between',alignItems:'center'}}><LinearGradient colors={c} style={{width:42,height:42,borderRadius:14,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:20}}>{i}</Text></LinearGradient><Badge text="SOON" bg="#fef3c7" color="#b45309" glow/></View><Text style={{fontWeight:'900',color:C.ink,marginTop:10}}>{t}</Text><Text style={{fontSize:11,color:C.muted,marginTop:2}}>{l}</Text></View></Tap>)}</ScrollView>;}

function Recent({rows,onOpen}){if(!rows.length)return <View style={{backgroundColor:'#fff',borderRadius:20,padding:20,alignItems:'center',borderWidth:1,borderColor:C.line}}><Text style={{fontSize:34}}>🌱</Text><Text style={{fontWeight:'900',color:C.ink,marginTop:6}}>Your first test is waiting</Text><Text style={{color:C.muted,fontSize:12,marginTop:2,textAlign:'center'}}>Open any series above and tap Start. Results and analysis appear here.</Text></View>;
 return rows.map((a,i)=><FadeUp key={a.id} delay={Math.min(i,8)*50}><Tap label={a.title} onPress={()=>onOpen(a)} scale={.98}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:18,padding:12,marginBottom:8,borderWidth:1,borderColor:C.line}}><View style={{width:50,height:50,borderRadius:16,backgroundColor:a.submitted?(a.percent>=65?'#e9fbf1':a.percent>=40?'#fff7e6':'#fff1f3'):C.soft,alignItems:'center',justifyContent:'center'}}><Text style={{fontWeight:'900',color:a.submitted?(a.percent>=65?C.green:a.percent>=40?C.amber:C.red):C.purple}}>{a.submitted?a.percent+'%':'▶'}</Text></View><View style={{flex:1,marginLeft:12}}><Text numberOfLines={1} style={{fontWeight:'800',color:C.ink}}>{a.title}</Text><Text style={{fontSize:11,color:C.muted,marginTop:2}}>{a.submitted?a.score+'/'+a.max_score+' · '+a.correct+' correct · '+ago(a.submitted_at):'In progress · '+a.count+' questions'}</Text></View><Text style={{color:C.muted,fontSize:18}}>›</Text></View></Tap></FadeUp>);}

function Footer({tab,setTab}){const tabs=[['home','Home','🏠'],['tests','Tests','📝'],['grand','Grand','🏆'],['me','Me','👤']];return <View style={{flexDirection:'row',backgroundColor:'#fff',borderTopWidth:1,borderColor:C.line,paddingVertical:6}}>{tabs.map(([k,l,i])=>{const on=tab===k;return <Pressable key={k} accessibilityRole="tab" accessibilityLabel={l} accessibilityState={{selected:on}} onPress={()=>setTab(k)} style={{flex:1,alignItems:'center',paddingVertical:4}}>{on?<Pop key={'on'+k}><LinearGradient colors={T.violet} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:18,paddingVertical:5,borderRadius:16}}><Text style={{fontSize:18}}>{i}</Text></LinearGradient></Pop>:<View style={{paddingHorizontal:18,paddingVertical:5}}><Text style={{fontSize:18,opacity:.55}}>{i}</Text></View>}<Text style={{fontSize:11,fontWeight:on?'900':'600',color:on?C.purple:C.muted,marginTop:2}}>{l}</Text></Pressable>;})}</View>;}

export function StudentHub({name,onLogout,onSwitchRole}){
 const[home,setHome]=useState(null),[tab,setTabRaw]=useState('home'),[error,setError]=useState(''),[refreshing,setRefreshing]=useState(false),[busy,setBusy]=useState(false),[screen,setScreen]=useState(null),[history,setHistory]=useState(null);
 const[exam,setExam]=useState(null),[cat,setCat]=useState(null),[progress,setProgress]=useState({}),[seriesError,setSeriesError]=useState(''),[query,setQuery]=useState(''),[nav,setNav]=useState([]);
 const scroll=useRef(null),examRef=useRef(null);
 const items=useMemo(()=>flatten(cat),[cat]);
 const top=()=>scroll.current?.scrollTo({y:0,animated:false});
 const setTab=t=>{setNav([]);setQuery('');setTabRaw(t);top();};
 const push=s=>{setNav(n=>[...n,s]);top();};
 const pop=()=>{setNav(n=>n.slice(0,-1));top();};
 const loadSeriesFor=useCallback(async e=>{if(!e)return;setSeriesError('');const c=cachedSeries(e);if(c)setCat(c);try{const r=await loadSeries(e);if(examRef.current!==e)return;setCat(r.catalogue);setProgress(r.progress);}catch(err){if(examRef.current===e)setSeriesError(err.message);}},[]);
 const load=useCallback(async()=>{setError('');try{const h=await api('student-home');setHome(h);if(!examRef.current){examRef.current=h.exam;setExam(h.exam);}return h;}catch(e){setError(e.message);}},[]);
 useEffect(()=>{load().then(h=>h&&loadSeriesFor(examRef.current));},[]);
 useEffect(()=>{if(screen)return;const s=BackHandler.addEventListener('hardwareBackPress',()=>{if(nav.length){pop();return true;}if(query){setQuery('');return true;}if(tab!=='home'){setTab('home');return true;}return false;});return()=>s.remove();},[tab,screen,nav,query]);
 useEffect(()=>{if(tab==='me')api('student-attempts').then(r=>setHistory(r.attempts)).catch(()=>{});},[tab]);
 async function start(spec){if(busy)return;setBusy(true);try{const a=await api('student-start',{data:{exam,...spec}});if(a.submitted){await openResult(a.id);return;}setScreen({type:'play',attempt:withSkew(a)});}catch(e){Alert.alert('Cannot start this test',e.message);}finally{setBusy(false);}}
 async function startGrand(t){setBusy(true);try{const a=await api('student-grand-start',{data:{id:t.id}});if(a.submitted)return openResult(a.id);setScreen({type:'play',attempt:withSkew(a)});}catch(e){Alert.alert('Grand test',e.message);}finally{setBusy(false);}}
 async function openResult(id){setBusy(true);try{const r=await api('student-result',{query:{id}});if(!r.submitted){setScreen({type:'play',attempt:withSkew(r)});return;}setScreen({type:'result',result:r});}catch(e){Alert.alert('Result',e.message);}finally{setBusy(false);}}
 function onTest(it,n,x){if(x&&x[1])return openResult(x[0]);start({mode:'series',key:it.key,n});}
 const openSeries=it=>push({type:'series',it});
 const openSubject=s=>push({type:'subject',subject:s});
 const openChapter=(c,subject)=>push({type:'chapter',chapter:c,subject});
 function openItem(it){if(it.kind==='chapter'){const s=cat?.subjects.find(x=>x.key===it.subject);const c=s?.chapters.find(x=>x.id===it.chapter);if(c)return openChapter(c,it.subject);}openSeries(it);}
 async function changeExam(e){if(e===exam)return;examRef.current=e;setExam(e);setNav([]);setCat(cachedSeries(e));setProgress({});loadSeriesFor(e);try{await api('student-profile',{data:{exam:e}});load();}catch(err){Alert.alert('Exam',err.message);}}
 const afterTest=()=>{load();loadSeriesFor(examRef.current);};
 if(screen?.type==='play')return <TestPlayer attempt={screen.attempt} onExit={()=>{setScreen(null);afterTest();}} onDone={(r,auto)=>{if(auto)toast('Time up! Your test was submitted.');setScreen({type:'result',result:r});afterTest();}}/>;
 if(screen?.type==='result'){const r=screen.result,sr=r.series;
  return <Result result={r} onClose={()=>setScreen(null)} onRetry={()=>{setScreen(null);start({mode:'replay'});}} onAnother={()=>{setScreen(null);setTab('tests');}}
   onRetake={sr?()=>{setScreen(null);start({mode:'series',key:sr.key,n:sr.n,retake:true});}:null} onNext={sr?()=>{setScreen(null);start({mode:'series',key:sr.key,n:sr.n+1});}:null}/>;}

 const slides=!home?[]:(()=>{
  const out=[];const d=home.daily;
  out.push({id:'daily',badge:d?.submitted?'COMPLETED TODAY':'DAILY CHALLENGE',glow:!d?.submitted,icon:d?.submitted?'🏅':'⚡',colors:d?.submitted?T.emerald:T.sunset,title:d?.submitted?'Score '+d.score+' / '+d.max_score:'10 questions · 10 minutes',line:d?.submitted?'Come back tomorrow for a new challenge':d?'Continue your challenge':'Same paper for everyone today. Beat your friends!',cta:d?.submitted?'See result':'Play now',go:()=>d?.submitted?openResult(d.id):start({mode:'daily'})});
  const mock=items.find(x=>x.kind==='mock');if(mock){const n=nextOf(progress,mock.key,mock.tests);out.push({id:'mock',badge:'FULL MOCK '+n,glow:true,icon:'🏁',colors:['#7c3aed','#5b3fd6','#1b1446'],title:mock.title,line:mock.line+' · '+fmt(mock.tests)+' papers ready',cta:'Start mock '+n,go:()=>openSeries(mock)});}
  const speed=items.find(x=>x.kind==='speed');if(speed)out.push({id:'speed',badge:'SPEED DRILL',icon:'⏱️',colors:T.gold,title:'Beat the clock',line:'10 quick questions in less time · '+speed.title.split(' · ')[0],cta:'Race now',go:()=>openSeries(speed)});
  if(cat)out.push({id:'all',badge:fmt(cat.total)+' READY TESTS',icon:'🚀',colors:T.ocean,title:'Every chapter. Every topic. Every level.',line:'Chapter, topic, difficulty and format series. No setup needed.',cta:'Explore tests',go:()=>setTab('tests')});
  const hard=items.find(x=>x.kind==='level'&&x.key.endsWith(':hard'));if(hard)out.push({id:'hard',badge:'TOPPER LEVEL',icon:'🏆',colors:T.rose,title:hard.title,line:'Only hard questions · '+fmt(hard.tests)+' tests',cta:'Take the challenge',go:()=>openSeries(hard)});
  return out;})();
 const live=items.filter(x=>doneOf(progress,x.key).live).slice(0,3);
 const popular=[...items.filter(x=>x.kind==='level'&&x.key.endsWith(':hard')),...items.filter(x=>x.key.includes(':assertion-reason')),...items.filter(x=>x.kind==='speed'),...items.filter(x=>x.key.includes(':statement'))].slice(0,10);

 const page=nav[nav.length-1];
 const pageBody=!page?null:page.type==='series'?<SeriesScreen it={page.it} progress={progress} onBack={pop} onTest={onTest}/>
  :page.type==='subject'&&cat?<SubjectScreen subject={page.subject} cat={cat} items={items} progress={progress} onBack={pop} onOpen={openSeries} onChapter={openChapter}/>
  :page.type==='chapter'?<ChapterScreen chapter={page.chapter} subject={page.subject} items={items} progress={progress} onBack={pop} onTest={onTest} onOpen={openSeries}/>:null;

 const body=!home?<View style={{padding:40,alignItems:'center'}}>{error?<><Text style={{color:C.red,textAlign:'center'}}>{error}</Text><Pressable onPress={load} style={{marginTop:12}}><Text style={{color:C.purple,fontWeight:'900'}}>Retry</Text></Pressable></>:<><ActivityIndicator size="large" color={C.purple}/><Text style={{color:C.muted,marginTop:10}}>Getting your dashboard ready…</Text></>}</View>:
 pageBody?pageBody:
 tab==='home'?<><Header home={home} exam={exam} onExam={changeExam} query={query} setQuery={setQuery}/>
  {query?<View style={{paddingTop:16}}>{cat?<SearchResults items={items} query={query} progress={progress} onOpen={openItem} onClear={()=>setQuery('')}/>:<ActivityIndicator color={C.purple}/>}</View>:<>
   <Slides slides={slides}/>
   <LiveAlert home={home} onGo={()=>setTab('grand')}/>
   <Stats home={home}/>
   {live.length>0&&<View style={{paddingHorizontal:16}}><Title sub="Pick up where you stopped">Continue ▶</Title>{live.map(it=><SeriesRow key={it.key} it={it} progress={progress} onOpen={openSeries}/>)}</View>}
   {cat?<>
    <Rail title="Test series 📚" sub={fmt(cat.total)+' ready-made tests for '+cat.label} action="See all" onAction={()=>setTab('tests')}>{cat.subjects.map((s,i)=>{const[label,icon,colors]=SUBJECTS[s.key]||[s.label,'📘',T.violet];return <SeriesCard key={s.key} it={{key:'subject-card:'+s.key,title:label,line:s.chapters.length+' chapters · '+fmt(s.questions)+' Qs',tests:s.tests,icon,colors}} progress={{}} onOpen={()=>openSubject(s.key)} width={170} delay={i*80}/>;})}</Rail>
    {popular.length>0&&<Rail title="Popular with toppers 🔥" sub="Hard ladders, tricky formats and speed drills">{popular.map((it,i)=><SeriesCard key={it.key} it={it} progress={progress} onOpen={openSeries} delay={i*60}/>)}</Rail>}
   </>:seriesError?<Pressable onPress={()=>loadSeriesFor(exam)} style={{padding:16}}><Text style={{color:C.red}}>{seriesError} · Tap to retry</Text></Pressable>:<ActivityIndicator style={{marginTop:20}} color={C.purple}/>}
   <View style={{paddingHorizontal:16}}><Title sub="Built from your answers">Smart practice ✨</Title><Smart home={home} onStart={start}/></View>
   <View style={{paddingHorizontal:16,marginTop:22}}><PromoCarousel title="OJAS Academy 🎓" items={home.promos.filter(p=>p.kind!=='store')} phone={home.phone}/></View>
   <View style={{paddingHorizontal:16}}><Title sub="We are building these for you">Coming soon</Title></View><Soon/>
   <View style={{paddingHorizontal:16,marginTop:22}}><PromoCarousel title="Books & materials 📦" items={home.promos.filter(p=>p.kind==='store')} phone={home.phone}/>
    <Title action={home.recent.length?'See all':''} onAction={()=>setTab('me')}>Recent tests</Title><Recent rows={home.recent} onOpen={a=>openResult(a.id)}/></View>
  </>}
 </>:
 tab==='tests'?<Explore cat={cat} items={items} progress={progress} query={query} setQuery={setQuery} onOpen={openItem} onSubject={openSubject} error={seriesError} onRetry={()=>loadSeriesFor(exam)}/>:
 tab==='grand'?<View style={{padding:16}}><GrandTests exam={exam} onStart={startGrand} onResult={openResult}/></View>:
 <View style={{padding:16}}>
  <FadeUp><LinearGradient colors={T.violet} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:26,padding:18,overflow:'hidden'}}><Spin style={{position:'absolute',right:-40,top:-40}} duration={15000}><View style={{width:150,height:150,borderRadius:50,borderWidth:18,borderColor:'#ffffff1c'}}/></Spin><View style={{flexDirection:'row',alignItems:'center'}}><Pop><View style={{width:58,height:58,borderRadius:20,backgroundColor:'#ffffff30',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:26,color:'#fff',fontWeight:'900'}}>{(home.name||'S')[0].toUpperCase()}</Text></View></Pop><View style={{marginLeft:12,flex:1}}><Text style={{color:'#fff',fontSize:20,fontWeight:'900'}}>{home.name}</Text><Text style={{color:'#ffffffd0'}}>OJAS student</Text></View></View>
   <View style={{flexDirection:'row',marginTop:16,backgroundColor:'#ffffff1c',borderRadius:16,paddingVertical:10}}>{[[home.totals.tests,'tests'],[home.totals.answered,'answered'],[home.totals.accuracy+'%','accuracy'],[home.streak.days,'day streak']].map(([v,l],i)=><View key={l} style={{flex:1,alignItems:'center',borderLeftWidth:i?1:0,borderColor:'#ffffff30'}}><Text style={{color:'#fff',fontWeight:'900',fontSize:17}}>{v}</Text><Text style={{color:'#ffffffc0',fontSize:10}}>{l}</Text></View>)}</View><Shine/></LinearGradient></FadeUp>
  <Title>Needs work 📉</Title>{home.weak.length?home.weak.map((w,i)=><View key={w.chapter} style={{backgroundColor:'#fff',borderRadius:16,padding:12,marginBottom:7,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',marginBottom:6}}><Text numberOfLines={1} style={{flex:1,fontWeight:'700',color:C.ink}}>{w.chapter}</Text><Text style={{fontWeight:'900',color:C.red}}>{w.accuracy}%</Text></View><Bar value={w.accuracy/100} colors={T.sunset} height={6} delay={i*80}/></View>):<Text style={{color:C.muted}}>Take a few tests to see which chapters need work.</Text>}
  {!!home.strong.length&&<><Title>Strong chapters 💪</Title>{home.strong.map((w,i)=><View key={w.chapter} style={{backgroundColor:'#fff',borderRadius:16,padding:12,marginBottom:7,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',marginBottom:6}}><Text numberOfLines={1} style={{flex:1,fontWeight:'700',color:C.ink}}>{w.chapter}</Text><Text style={{fontWeight:'900',color:C.green}}>{w.accuracy}%</Text></View><Bar value={w.accuracy/100} colors={T.emerald} height={6} delay={i*80}/></View>)}</>}
  <Title>All my tests</Title>{history===null?<ActivityIndicator color={C.purple}/>:<Recent rows={history} onOpen={a=>openResult(a.id)}/>}
  <View style={{marginTop:20,gap:10}}><Tap label="Switch to teacher" onPress={onSwitchRole}><View style={{backgroundColor:'#fff',borderRadius:16,padding:14,alignItems:'center',borderWidth:1,borderColor:C.line}}><Text style={{fontWeight:'800',color:C.ink}}>👩‍🏫  Use a teacher account</Text></View></Tap><Tap label="Sign out" onPress={()=>Alert.alert('Sign out?','You can sign in again any time.',[{text:'Cancel',style:'cancel'},{text:'Sign out',style:'destructive',onPress:onLogout}])}><View style={{backgroundColor:'#fff1f3',borderRadius:16,padding:14,alignItems:'center'}}><Text style={{fontWeight:'900',color:C.red}}>Sign out</Text></View></Tap></View>
 </View>;
 const darkTop=!!home&&(!!pageBody||tab==='home'||tab==='tests');
 return <SafeAreaView style={{flex:1,backgroundColor:darkTop?'#1b1446':C.bg}} edges={['top','left','right']}><StatusBar style={darkTop?'light':'dark'}/>
  <View style={{flex:1,backgroundColor:C.bg}}>
   <ScrollView ref={scroll} keyboardShouldPersistTaps="handled" contentContainerStyle={{paddingBottom:30}} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async()=>{setRefreshing(true);await Promise.all([load(),loadSeriesFor(examRef.current)]);setRefreshing(false);}}/>}>{body}</ScrollView>
  </View>
  <SafeAreaView edges={['bottom']} style={{backgroundColor:'#fff'}}><Footer tab={tab} setTab={setTab}/></SafeAreaView>
  {busy&&<View style={{position:'absolute',top:0,left:0,right:0,bottom:0,backgroundColor:'#ffffffb0',alignItems:'center',justifyContent:'center'}}><Pop><View style={{backgroundColor:'#fff',borderRadius:22,padding:24,alignItems:'center',elevation:8}}><ActivityIndicator size="large" color={C.purple}/><Text style={{marginTop:10,fontWeight:'900',color:C.ink}}>Preparing your test…</Text><Text style={{color:C.muted,fontSize:12,marginTop:2}}>Loading fresh questions</Text></View></Pop></View>}
 </SafeAreaView>;
}
