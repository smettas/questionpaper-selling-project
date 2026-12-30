// Student dashboard: Home · Tests · Grand · Me, plus series, subject, chapter and result screens.
// Opens instantly from the copy saved on the phone, then refreshes quietly (Railway may be waking up).
import React,{useCallback,useEffect,useRef,useState,useMemo} from 'react';
import {View,Text,ScrollView,Pressable,Alert,ActivityIndicator,RefreshControl,BackHandler,Animated,ToastAndroid,Platform,useWindowDimensions} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {StatusBar} from 'expo-status-bar';
import {LinearGradient} from 'expo-linear-gradient';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {api} from '../api';
import {FadeUp,Tap,Badge,Shine,Float,Pulse,Pop,Spin,LiveDot,CountUp,Bar,useCountdown,longClock,fmt} from './motion';
import {P,subj,FMT,Icon,IconTile,Card,Section,GButton,SkeletonCard,ScoreBubble,plural} from './kit';
import {TestPlayer} from './TestPlayer';
import {Result} from './Result';
import {GrandTests} from './Grand';
import {PromoCarousel} from './Promos';
import {loadSeries,peekSeries,cachedSeries,markProgress,flatten,doneOf,nextOf,SearchBar,QuickChips,SearchResults,SeriesRow,MiniCard,SubjectTile,Rail,SeriesScreen,ChapterScreen,SubjectScreen,Explore,popularOf,FormatRail,FormatScreen} from './Series';

const toast=m=>Platform.OS==='android'?ToastAndroid.show(m,ToastAndroid.SHORT):Alert.alert(m);
const withSkew=a=>({...a,skew:a.now?Date.now()-new Date(a.now).getTime():0});
const ago=s=>{const m=Math.round((Date.now()-new Date(s))/60000);return m<1?'just now':m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':Math.round(m/1440)+' d ago';};
function greeting(){const h=new Date().getHours();return h<12?'Good morning':h<17?'Good afternoon':'Good evening';}
const EXAMS=[['neet','NEET','medkit'],['jee','JEE','cog'],['kcet','KCET','business']];
const DAY='SMTWTFS';

// Sliding NEET | JEE | KCET switch: the only place the exam is chosen.
function ExamSwitch({value,onChange}){
 const[w,setW]=useState(0);const i=Math.max(0,EXAMS.findIndex(e=>e[0]===value));const a=useRef(new Animated.Value(i)).current;
 useEffect(()=>{Animated.spring(a,{toValue:i,useNativeDriver:true,friction:7,tension:90}).start();},[i]);
 const seg=w/EXAMS.length;
 return <View onLayout={e=>setW(e.nativeEvent.layout.width-8)} style={{flexDirection:'row',backgroundColor:'#ffffff17',borderRadius:18,padding:4,borderWidth:1,borderColor:'#ffffff22',marginTop:16}}>
  {w>0&&<Animated.View style={{position:'absolute',top:4,bottom:4,left:4,width:seg,borderRadius:14,backgroundColor:'#fff',transform:[{translateX:a.interpolate({inputRange:[0,1],outputRange:[0,seg]})}]}}/>}
  {EXAMS.map(([k,l,icon])=>{const on=k===value;return <Pressable key={k} accessibilityRole="tab" accessibilityState={{selected:on}} accessibilityLabel={l} onPress={()=>onChange(k)} style={{flex:1,paddingVertical:10,alignItems:'center',flexDirection:'row',justifyContent:'center'}}><Icon name={icon} size={15} color={on?P.brand:'#d9d3ff'}/><Text style={{marginLeft:6,fontWeight:'900',fontSize:14,color:on?P.brand:'#ece9ff'}}>{l}</Text></Pressable>;})}
 </View>;
}

function Header({home,exam,onExam,query,setQuery}){
 const name=(home?.name||'').split(' ')[0];const st=home?.streak||{days:0,week:[]};
 return <LinearGradient colors={P.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:16,paddingTop:12,paddingBottom:18,borderBottomLeftRadius:30,borderBottomRightRadius:30,overflow:'hidden'}}>
  <Spin style={{position:'absolute',top:-70,right:-60}} duration={20000}><View style={{width:230,height:230,borderRadius:80,borderWidth:30,borderColor:'#7c5cf02a'}}/></Spin>
  <Float style={{position:'absolute',bottom:-40,left:-30}} range={8} duration={3000}><View style={{width:130,height:130,borderRadius:65,backgroundColor:'#22c3c318'}}/></Float>
  <View style={{flexDirection:'row',alignItems:'center'}}>
   <View style={{width:44,height:44,borderRadius:22,backgroundColor:'#ffffff24',alignItems:'center',justifyContent:'center',borderWidth:1.5,borderColor:'#ffffff40'}}><Text style={{color:'#fff',fontWeight:'900',fontSize:18}}>{(name||'S')[0].toUpperCase()}</Text></View>
   <View style={{flex:1,marginLeft:12}}><Text style={{color:'#cfc8ff',fontSize:12.5}}>{greeting()}</Text><Text numberOfLines={1} style={{color:'#fff',fontSize:21,fontWeight:'900',letterSpacing:-.3}}>{name||'Student'}</Text></View>
   <View style={{flexDirection:'row',alignItems:'center',backgroundColor:st.days>0?'#ff8a3d2e':'#ffffff17',borderRadius:16,paddingHorizontal:11,paddingVertical:7,borderWidth:1,borderColor:st.days>0?'#ffb38a66':'#ffffff22'}}>{st.days>0?<Pulse scale={1.15}><Icon name="flame" size={17} color="#ffa24c"/></Pulse>:<Icon name="flame-outline" size={17} color="#cfc8ff"/>}<Text style={{color:'#fff',fontWeight:'900',marginLeft:4}}>{st.days}</Text><Text style={{color:'#cfc8ff',fontSize:11,marginLeft:3}}>{st.days===1?'day':'days'}</Text></View>
  </View>
  <ExamSwitch value={exam} onChange={onExam}/>
  <View style={{marginTop:14}}><SearchBar value={query} onChange={setQuery} dark/></View>
  {!query&&<QuickChips dark onPick={setQuery}/>}
 </LinearGradient>;
}

// Auto-playing feature slides at the top of Home. Same layout for every slide, so nothing is cut off.
function Slides({slides}){
 const{width}=useWindowDimensions();const w=width-32;const ref=useRef(null),[index,setIndex]=useState(0),touching=useRef(false);
 useEffect(()=>{if(slides.length<2)return;const id=setInterval(()=>{if(touching.current)return;setIndex(i=>{const n=(i+1)%slides.length;ref.current?.scrollTo({x:n*(w+12),animated:true});return n;});},5000);return()=>clearInterval(id);},[slides.length,w]);
 if(!slides.length)return null;
 return <View style={{marginTop:16}}>
  <ScrollView ref={ref} horizontal showsHorizontalScrollIndicator={false} snapToInterval={w+12} decelerationRate="fast" contentContainerStyle={{gap:12,paddingHorizontal:16}} onTouchStart={()=>{touching.current=true;}} onTouchEnd={()=>setTimeout(()=>{touching.current=false;},4000)} onMomentumScrollEnd={e=>setIndex(Math.round(e.nativeEvent.contentOffset.x/(w+12)))}>
   {slides.map(s=><Tap key={s.id} label={s.title} onPress={s.go} scale={.98}><View style={{width:w,borderRadius:26,overflow:'hidden',elevation:7,shadowColor:s.colors[1],shadowOpacity:.4,shadowRadius:14,shadowOffset:{width:0,height:8}}}><LinearGradient colors={s.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18,height:176,flexDirection:'row'}}>
    <Spin style={{position:'absolute',right:-46,top:-46}} duration={16000}><View style={{width:180,height:180,borderRadius:60,borderWidth:22,borderColor:'#ffffff1a'}}/></Spin>
    <View style={{position:'absolute',right:-20,bottom:-50,width:150,height:150,borderRadius:75,backgroundColor:'#ffffff12'}}/>
    <View style={{flex:1,justifyContent:'space-between',paddingRight:8}}>
     <View><Badge text={s.badge} bg="#ffffff" color={s.colors[1]} glow={s.glow}/>
      <Text style={{color:'#fff',fontSize:21,fontWeight:'900',marginTop:10,letterSpacing:-.3}} numberOfLines={2}>{s.title}</Text>
      <Text style={{color:'#ffffffe0',fontSize:12.5,marginTop:4,lineHeight:17}} numberOfLines={2}>{s.line}</Text></View>
     <View style={{alignSelf:'flex-start',backgroundColor:'#fff',borderRadius:14,paddingHorizontal:14,paddingVertical:8,flexDirection:'row',alignItems:'center'}}><Text style={{color:s.colors[1],fontWeight:'900',fontSize:13}}>{s.cta}</Text><Icon name="arrow-forward" size={14} color={s.colors[1]} style={{marginLeft:5}}/></View>
    </View>
    <View style={{width:92,alignItems:'center',justifyContent:'center'}}><Float range={10}><View style={{width:84,height:84,borderRadius:42,backgroundColor:'#ffffff2b',alignItems:'center',justifyContent:'center',borderWidth:2,borderColor:'#ffffff40'}}><Icon name={s.icon} size={40} color="#fff"/></View></Float></View>
   </LinearGradient><Shine width={w}/></View></Tap>)}
  </ScrollView>
  {slides.length>1&&<View style={{flexDirection:'row',justifyContent:'center',gap:6,marginTop:10}}>{slides.map((s,i)=><View key={s.id} style={{height:6,width:i===index?22:6,borderRadius:3,backgroundColor:i===index?P.brand:'#d6d3ea'}}/>)}</View>}
 </View>;
}

function LiveAlert({home,onGo}){const g=home.grand;const live=g.live[0],next=g.upcoming[0];const left=useCountdown(next?.starts_at||new Date().toISOString());if(!live&&!next)return null;
 return <FadeUp delay={100} style={{paddingHorizontal:16}}><Tap label="Grand tests" onPress={onGo} scale={.98}><Card pad={12} style={{flexDirection:'row',alignItems:'center',marginTop:14,borderColor:live?'#fecdd3':'#ddd6fe',backgroundColor:live?'#fff5f6':'#f8f6ff'}}>{live?<View style={{width:40,alignItems:'center'}}><LiveDot/></View>:<IconTile name="hourglass" color={P.brand} size={40}/>}<View style={{flex:1,marginLeft:10}}><Text style={{fontWeight:'900',color:live?P.red:P.brand,fontSize:10.5,letterSpacing:1}}>{live?'GRAND TEST LIVE NOW':'NEXT GRAND TEST'}</Text><Text numberOfLines={1} style={{fontWeight:'800',color:P.ink,marginTop:2}}>{(live||next).title}</Text></View><View style={{backgroundColor:live?P.red:P.brand,borderRadius:12,paddingHorizontal:12,paddingVertical:8}}><Text style={{color:'#fff',fontWeight:'900',fontSize:12}}>{live?'Join':longClock(left)}</Text></View></Card></Tap></FadeUp>;}

// Tests, accuracy and this week's streak in one card, with "continue" rows below.
function Progress({home,live,progress,onOpen}){
 const t=home.totals,st=home.streak||{week:[]};const week=st.week.length?st.week:Array(7).fill(false);const today=new Date().getDay();
 return <FadeUp delay={60} style={{paddingHorizontal:16,marginTop:14}}><Card pad={16}>
  <View style={{flexDirection:'row'}}>{[['document-text',t.tests,'Tests taken',P.brand,'#f0ecff',''],['analytics',t.accuracy,'Accuracy','#059669','#e6f7f1','%'],['checkmark-done',t.correct,'Correct','#0891b2','#e0f5fa','']].map(([i,v,l,c,s,suf],k)=><View key={l} style={{flex:1,alignItems:'flex-start',borderLeftWidth:k?1:0,borderColor:P.line,paddingLeft:k?12:0}}><IconTile name={i} color={c} soft={s} size={34}/><CountUp value={v} suffix={suf} style={{fontSize:21,fontWeight:'900',color:P.ink,marginTop:8}}/><Text style={{fontSize:11,color:P.sub,fontWeight:'700'}}>{l}</Text></View>)}</View>
  <View style={{flexDirection:'row',alignItems:'center',marginTop:14,paddingTop:12,borderTopWidth:1,borderColor:P.line}}><Text style={{fontSize:12,fontWeight:'800',color:P.ink,flex:1}}>This week</Text>{week.map((on,i)=>{const d=DAY[(today-6+i+7)%7];return <View key={i} style={{alignItems:'center',marginLeft:7}}><View style={{width:24,height:24,borderRadius:12,backgroundColor:on?'#ff8a3d':i===6?'#f0ecff':'#f1f2f8',alignItems:'center',justifyContent:'center',borderWidth:i===6?1.5:0,borderColor:'#c4b5fd'}}>{on?<Icon name="flame" size={13} color="#fff"/>:<Text style={{fontSize:10,fontWeight:'800',color:i===6?P.brand:P.faint}}>{d}</Text>}</View></View>;})}</View>
  {live.length>0&&<View style={{marginTop:12,paddingTop:4,borderTopWidth:1,borderColor:P.line}}><Text style={{fontSize:11,fontWeight:'900',color:P.brand,letterSpacing:1,marginTop:8}}>CONTINUE</Text>{live.map(it=><SeriesRow key={it.key} it={it} progress={progress} onOpen={onOpen} flat/>)}</View>}
 </Card></FadeUp>;
}

function Smart({home,onStart}){const weak=home.weak[0];const answered=home.totals.answered||0;
 const card=(label,icon,grad,title,line,locked,badge,onPress)=><FadeUp style={{flex:1}}><Tap label={label} onPress={onPress}><Card pad={14} style={{minHeight:150}}><View style={{flexDirection:'row',justifyContent:'space-between',alignItems:'flex-start'}}><IconTile name={icon} gradient={locked?['#c7cadb','#a9adc2']:grad} size={42}/>{locked?<Icon name="lock-closed" size={16} color={P.faint}/>:badge?<Pulse><View style={{backgroundColor:grad[1],borderRadius:11,paddingHorizontal:8,paddingVertical:3}}><Text style={{color:'#fff',fontWeight:'900',fontSize:11}}>{badge}</Text></View></Pulse>:null}</View><Text style={{color:P.ink,fontWeight:'900',fontSize:15,marginTop:10}}>{title}</Text><Text numberOfLines={2} style={{color:P.sub,fontSize:11.5,marginTop:3,lineHeight:16}}>{line}</Text></Card></Tap></FadeUp>;
 return <View style={{flexDirection:'row',gap:12}}>
  {card('Weak points test','fitness',['#38bdf8','#2563eb'],'Weak points',weak?weak.chapter+' · '+weak.accuracy+'%':'Unlocks after about 20 answers · '+Math.min(answered,20)+'/20',!weak,null,()=>weak?onStart({mode:'weak'}):toast('Answer about 20 questions to unlock your weak-points test'))}
  {card('Mistake replay','refresh',['#fb7185','#e11d48'],'Mistake replay',home.mistakes?'Questions you got wrong come back':'Your wrong answers come back here',!home.mistakes,home.mistakes||null,()=>home.mistakes?onStart({mode:'replay'}):toast('No mistakes to replay yet'))}
 </View>;}

function Soon(){const items=[['library','PYQ papers','Last 15 years','#6d4ae8'],['sparkles','OJAS expected','From 15-year trends','#059669'],['download','Study material','PDF downloads','#d97706']];
 return <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:10,paddingHorizontal:16,paddingBottom:4}}>{items.map(([i,t,l,c])=><Tap key={t} label={t} onPress={()=>toast(t+' is coming soon')}><Card pad={12} style={{width:168,flexDirection:'row',alignItems:'center'}}><IconTile name={i} color={c} size={38}/><View style={{flex:1,marginLeft:10}}><Text numberOfLines={1} style={{fontWeight:'800',color:P.ink,fontSize:13}}>{t}</Text><Text numberOfLines={1} style={{fontSize:10.5,color:P.sub}}>{l}</Text><View style={{alignSelf:'flex-start',backgroundColor:'#fef3c7',borderRadius:6,paddingHorizontal:5,paddingVertical:1,marginTop:3}}><Text style={{fontSize:8.5,fontWeight:'900',color:'#b45309',letterSpacing:.6}}>SOON</Text></View></View></Card></Tap>)}</ScrollView>;}

function Recent({rows,onOpen,empty}){if(!rows.length)return <Card style={{alignItems:'center',padding:22}}><IconTile name="leaf" color="#059669" size={56}/><Text style={{fontWeight:'900',color:P.ink,marginTop:10,fontSize:15}}>Your first test is waiting</Text><Text style={{color:P.sub,fontSize:12,marginTop:4,textAlign:'center',lineHeight:17}}>{empty||'Pick any series and tap Start. Your results and analysis appear here.'}</Text></Card>;
 return <Card pad={0} style={{paddingHorizontal:12}}>{rows.map((a,i)=><Tap key={a.id} label={a.title} onPress={()=>onOpen(a)} scale={.98}><View style={{flexDirection:'row',alignItems:'center',paddingVertical:11,borderTopWidth:i?1:0,borderColor:P.line}}><ScoreBubble percent={a.percent} live={!a.submitted} size={44}/><View style={{flex:1,marginLeft:12}}><Text numberOfLines={1} style={{fontWeight:'800',color:P.ink}}>{a.title}</Text><Text style={{fontSize:11.5,color:P.sub,marginTop:2}}>{a.submitted?a.score+'/'+a.max_score+' marks · '+plural(a.correct,'correct','correct')+' · '+ago(a.submitted_at):'In progress · '+a.count+' questions'}</Text></View><Icon name="chevron-forward" size={18} color="#b3b8cc"/></View></Tap>)}</Card>;}

function Footer({tab,setTab}){const tabs=[['home','Home','home'],['tests','Tests','layers'],['grand','Grand','trophy'],['me','Me','person']];
 return <View style={{flexDirection:'row',backgroundColor:'#fff',borderTopWidth:1,borderColor:P.line,paddingTop:6,paddingBottom:4}}>{tabs.map(([k,l,i])=>{const on=tab===k;return <Pressable key={k} accessibilityRole="tab" accessibilityLabel={l} accessibilityState={{selected:on}} onPress={()=>setTab(k)} style={{flex:1,alignItems:'center',paddingVertical:2}}>{on?<Pop key={'on'+k}><View style={{paddingHorizontal:20,paddingVertical:5,borderRadius:16,backgroundColor:P.soft}}><Icon name={i} size={22} color={P.brand}/></View></Pop>:<View style={{paddingHorizontal:20,paddingVertical:5}}><Icon name={i+'-outline'} size={22} color="#8b90a8"/></View>}<Text style={{fontSize:11,fontWeight:on?'900':'600',color:on?P.brand:'#8b90a8',marginTop:1}}>{l}</Text></Pressable>;})}</View>;}

function Busy({text}){return <View style={{position:'absolute',top:0,left:0,right:0,bottom:0,backgroundColor:'#0f153355',alignItems:'center',justifyContent:'center'}}><Pop><View style={{backgroundColor:'#fff',borderRadius:26,padding:26,alignItems:'center',width:250,elevation:10}}><Spin duration={2400}><LinearGradient colors={P.brandG} style={{width:64,height:64,borderRadius:22,alignItems:'center',justifyContent:'center'}}><Icon name="rocket" size={30} color="#fff"/></LinearGradient></Spin><Text style={{marginTop:14,fontWeight:'900',color:P.ink,fontSize:16}}>{text}</Text><Text style={{color:P.sub,fontSize:12,marginTop:3}}>Just a moment…</Text><ActivityIndicator style={{marginTop:12}} color={P.brand}/></View></Pop></View>;}

function Me({home,history,onOpen,onSwitchRole,onLogout}){
 const t=home.totals;
 const row=(icon,label,onPress,danger)=><Tap label={label} onPress={onPress} scale={.98}><View style={{flexDirection:'row',alignItems:'center',paddingVertical:13}}><IconTile name={icon} color={danger?P.red:P.brand} size={36}/><Text style={{flex:1,marginLeft:12,fontWeight:'800',color:danger?P.red:P.ink}}>{label}</Text><Icon name="chevron-forward" size={18} color="#b3b8cc"/></View></Tap>;
 const list=(rows,good)=>rows.map((w,i)=><View key={w.chapter} style={{paddingVertical:10,borderTopWidth:i?1:0,borderColor:P.line}}><View style={{flexDirection:'row',marginBottom:6}}><Text numberOfLines={1} style={{flex:1,fontWeight:'700',color:P.ink}}>{w.chapter}</Text><Text style={{fontWeight:'900',color:good?P.green:P.red}}>{w.accuracy}%</Text></View><Bar value={w.accuracy/100} colors={good?['#34d399','#059669']:['#fb923c','#e11d48']} height={6} delay={i*80}/></View>);
 return <View style={{padding:16}}>
  <FadeUp><LinearGradient colors={P.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:26,padding:18,overflow:'hidden'}}><Spin style={{position:'absolute',right:-40,top:-40}} duration={16000}><View style={{width:150,height:150,borderRadius:50,borderWidth:18,borderColor:'#ffffff1a'}}/></Spin>
   <View style={{flexDirection:'row',alignItems:'center'}}><Pop><LinearGradient colors={['#a78bfa','#7c5cf0']} style={{width:60,height:60,borderRadius:30,alignItems:'center',justifyContent:'center',borderWidth:2,borderColor:'#ffffff60'}}><Text style={{fontSize:26,color:'#fff',fontWeight:'900'}}>{(home.name||'S')[0].toUpperCase()}</Text></LinearGradient></Pop><View style={{marginLeft:14,flex:1}}><Text numberOfLines={1} style={{color:'#fff',fontSize:20,fontWeight:'900'}}>{home.name}</Text><Text style={{color:'#cfc8ff',marginTop:2}}>OJAS student</Text></View></View>
   <Shine/></LinearGradient></FadeUp>
  <View style={{flexDirection:'row',flexWrap:'wrap',gap:10,marginTop:12}}>{[['document-text',t.tests,t.tests===1?'Test taken':'Tests taken',P.brand],['create',t.answered,'Answered','#0891b2'],['analytics',t.accuracy+'%','Accuracy','#059669'],['flame',home.streak.days,home.streak.days===1?'Day streak':'Days streak','#ea580c']].map(([i,v,l,c],k)=><FadeUp key={l} delay={k*60} style={{width:'48%',flexGrow:1}}><Card pad={14} style={{flexDirection:'row',alignItems:'center'}}><IconTile name={i} color={c} size={40}/><View style={{marginLeft:10}}><Text style={{fontSize:19,fontWeight:'900',color:P.ink}}>{typeof v==='number'?fmt(v):v}</Text><Text style={{fontSize:11,color:P.sub,fontWeight:'700'}}>{l}</Text></View></Card></FadeUp>)}</View>
  <Section title="Needs work" icon="trending-down" sub="Revise these chapters first"/>
  <Card>{home.weak.length?list(home.weak,false):<View style={{flexDirection:'row',alignItems:'center'}}><IconTile name="bulb" color="#d97706" size={38}/><Text style={{flex:1,marginLeft:12,color:P.sub,lineHeight:18}}>Take a few tests and your weak chapters show up here automatically.</Text></View>}</Card>
  {!!home.strong.length&&<><Section title="Strong chapters" icon="trending-up"/><Card>{list(home.strong,true)}</Card></>}
  <Section title="All my tests" icon="time"/>
  {history===null?<SkeletonCard lines={4}/>:<Recent rows={history} onOpen={onOpen}/>}
  <Section title="Account" icon="settings"/>
  <Card pad={0} style={{paddingHorizontal:14}}>{row('school','Use a teacher account',onSwitchRole)}<View style={{height:1,backgroundColor:P.line}}/>{row('log-out','Sign out',()=>Alert.alert('Sign out?','You can sign in again any time.',[{text:'Cancel',style:'cancel'},{text:'Sign out',style:'destructive',onPress:onLogout}]),true)}</Card>
 </View>;
}

export function StudentHub({name,accountId,onLogout,onSwitchRole}){
 const HOME_KEY='ojas.student.home.'+(accountId||'me');
 const[home,setHome]=useState(null),[tab,setTabRaw]=useState('home'),[error,setError]=useState(''),[refreshing,setRefreshing]=useState(false),[busy,setBusy]=useState(''),[screen,setScreen]=useState(null),[history,setHistory]=useState(null);
 const[exam,setExam]=useState(null),[cat,setCat]=useState(null),[progress,setProgress]=useState({}),[seriesError,setSeriesError]=useState(''),[query,setQuery]=useState(''),[nav,setNav]=useState([]);
 const scroll=useRef(null),scrollY=useRef(0),examRef=useRef(null),busyRef=useRef(false);
 const{width}=useWindowDimensions();
 const items=useMemo(()=>flatten(cat),[cat]);
 const top=()=>scroll.current?.scrollTo({y:0,animated:false});
 const setTab=t=>{setNav([]);setQuery('');setTabRaw(t);top();};
 const push=s=>{setNav(n=>[...n,s]);top();};
 const pop=()=>{setNav(n=>n.slice(0,-1));top();};
 const loadSeriesFor=useCallback(async e=>{if(!e)return;setSeriesError('');const c=await peekSeries(e);if(c&&examRef.current===e){setCat(c.catalogue);setProgress(c.progress||{});}try{const r=await loadSeries(e);if(examRef.current!==e)return;setCat(r.catalogue);setProgress(r.progress);}catch(err){if(examRef.current===e)setSeriesError(err.message);}},[]);
 const load=useCallback(async()=>{setError('');try{const h=await api('student-home');setHome(h);AsyncStorage.setItem(HOME_KEY,JSON.stringify(h)).catch(()=>{});if(!examRef.current){examRef.current=h.exam;setExam(h.exam);}return h;}catch(e){setError(e.message);}},[]);
 useEffect(()=>{let alive=true;(async()=>{
  let saved=null;try{saved=JSON.parse(await AsyncStorage.getItem(HOME_KEY)||'null');}catch{}
  if(saved&&alive){setHome(saved);if(!examRef.current){examRef.current=saved.exam;setExam(saved.exam);loadSeriesFor(saved.exam);}}
  const h=await load();if(alive&&h&&!saved)loadSeriesFor(examRef.current);
 })();return()=>{alive=false;};},[]);
 useEffect(()=>{if(screen)return;const s=BackHandler.addEventListener('hardwareBackPress',()=>{if(nav.length){pop();return true;}if(query){setQuery('');return true;}if(tab!=='home'){setTab('home');return true;}return false;});return()=>s.remove();},[tab,screen,nav,query]);
 useEffect(()=>{if(tab==='me')api('student-attempts').then(r=>setHistory(r.attempts)).catch(()=>setHistory(h=>h||[]));},[tab]);
 async function work(text,fn){if(busyRef.current)return;busyRef.current=true;setBusy(text);try{await fn();}finally{busyRef.current=false;setBusy('');}}
 const noteStart=a=>{if(a.series)setProgress(p=>markProgress(examRef.current,p,a));};
 function start(spec){return work('Preparing your test',async()=>{try{const a=await api('student-start',{data:{exam,...spec}});noteStart(a);if(a.submitted){await showResult(a.id);return;}setScreen({type:'play',attempt:withSkew(a)});}catch(e){Alert.alert('Cannot start this test',e.message);}});}
 function startGrand(t){return work('Opening grand test',async()=>{try{const a=await api('student-grand-start',{data:{id:t.id}});if(a.submitted)return showResult(a.id);setScreen({type:'play',attempt:withSkew(a)});}catch(e){Alert.alert('Grand test',e.message);}});}
 async function showResult(id){try{const r=await api('student-result',{query:{id}});if(!r.submitted){setScreen({type:'play',attempt:withSkew(r)});return;}setScreen({type:'result',result:r});}catch(e){Alert.alert('Result',e.message);}}
 const openResult=id=>work('Opening your result',()=>showResult(id));
 function onTest(it,n,x,retake){if(x&&x[1]&&!retake)return openResult(x[0]);start({mode:'series',key:it.key,n,...(retake?{retake:true}:{})});}
 // Scroll the page so a row seen at window height y sits near the top third.
 const reveal=y=>scroll.current?.scrollTo({y:Math.max(0,scrollY.current+y-170),animated:true});
 const openSeries=it=>push({type:'series',it});
 const openSubject=s=>push({type:'subject',subject:s});
 const openChapter=(c,subject,level)=>push({type:'chapter',chapter:c,subject,level});
 const openFormat=(format,subject)=>push({type:'format',format,subject});
 function chapterById(id,subject){const s=cat?.subjects.find(x=>x.key===subject);return s?.chapters.find(x=>x.id===id);}
 function openItem(it){if(it.kind==='chapter'){const c=chapterById(it.chapter,it.subject);if(c)return openChapter(c,it.subject);}openSeries(it);}
 function openChapterHit(g){const c=chapterById(g.chapter,g.subject);if(c)openChapter(c,g.subject,Object.keys(g.hit)[0]);}
 async function changeExam(e){if(e===exam)return;examRef.current=e;setExam(e);setNav([]);setCat(cachedSeries(e));setProgress({});loadSeriesFor(e);try{await api('student-profile',{data:{exam:e}});load();}catch(err){Alert.alert('Exam',err.message);}}
 const afterTest=r=>{if(r)setProgress(p=>markProgress(examRef.current,p,r));load();};

 if(screen?.type==='play')return <TestPlayer attempt={screen.attempt} onExit={()=>{setScreen(null);afterTest();}} onDone={(r,auto)=>{if(auto)toast('Time up! Your test was submitted.');setScreen({type:'result',result:r});afterTest(r);}}/>;
 if(screen?.type==='result'){const r=screen.result,sr=r.series;const it=sr&&items.find(x=>x.key===sr.key);const hasNext=sr&&(!it||sr.n<it.tests);
  return <Result result={r} onClose={()=>setScreen(null)} onRetry={()=>{setScreen(null);start({mode:'replay'});}} onAnother={()=>{setScreen(null);setTab('tests');}}
   onRetake={sr?()=>{setScreen(null);start({mode:'series',key:sr.key,n:sr.n,retake:true});}:null} onNext={hasNext?()=>{setScreen(null);start({mode:'series',key:sr.key,n:sr.n+1});}:null}/>;}

 const slides=!home?[]:(()=>{
  const out=[];const d=home.daily;
  out.push({id:'daily',badge:d?.submitted?'DONE TODAY':'DAILY CHALLENGE',glow:!d?.submitted,icon:d?.submitted?'medal':'flash',colors:d?.submitted?['#10b981','#059669','#047857']:['#ff8a3d','#f43f5e','#be185d'],title:d?.submitted?'You scored '+d.score+' / '+d.max_score:'10 questions in 10 minutes',line:d?.submitted?'Come back tomorrow for a new challenge.':d?'Your challenge is waiting. Finish it!':'Same paper for everyone today. Beat your friends!',cta:d?.submitted?'See result':'Play now',go:()=>d?.submitted?openResult(d.id):start({mode:'daily'})});
  const mock=items.find(x=>x.kind==='mock');if(mock){const n=nextOf(progress,mock.key,mock.tests);out.push({id:'mock',badge:'FULL MOCK '+n,glow:true,icon:'flag',colors:['#6d3be8','#4a2db8','#1e1259'],title:mock.title,line:mock.size+' questions · '+mock.minutes+' min · '+fmt(mock.tests)+' papers',cta:'Start mock '+n,go:()=>openSeries(mock)});}
  const speed=items.find(x=>x.kind==='speed');if(speed)out.push({id:'speed',badge:'SPEED DRILL',icon:'stopwatch',colors:['#fbbf24','#f97316','#ea580c'],title:'Beat the clock',line:'10 quick questions · '+subj(speed.subject).label+' · less time than the exam',cta:'Race now',go:()=>openSeries(speed)});
  if(cat)out.push({id:'all',badge:fmt(cat.total)+' READY TESTS',icon:'rocket',colors:['#22d3ee','#0ea5e9','#2563eb'],title:'Every chapter. Every level.',line:'Chapter, topic, difficulty and format tests. No setup.',cta:'Explore tests',go:()=>setTab('tests')});
  const hard=items.find(x=>x.kind==='level'&&x.lvl==='hard');if(hard)out.push({id:'hard',badge:'TOPPER LEVEL',icon:'trophy',colors:['#fb7185','#e11d48','#9f1239'],title:hard.title,line:'Only hard questions · '+fmt(hard.tests)+' tests',cta:'Take the challenge',go:()=>openSeries(hard)});
  return out;})();
 const live=items.filter(x=>doneOf(progress,x.key).live).slice(0,2);
 const popular=popularOf(items);

 const page=nav[nav.length-1];
 const pageBody=!page?null:page.type==='series'?<SeriesScreen it={page.it} progress={progress} onBack={pop} onTest={onTest} reveal={reveal}/>
  :page.type==='subject'&&cat?<SubjectScreen subject={page.subject} cat={cat} items={items} progress={progress} onBack={pop} onOpen={openSeries} onChapter={openChapter} onFormat={openFormat}/>
  :page.type==='format'&&cat?<FormatScreen format={page.format} initialSubject={page.subject} cat={cat} items={items} progress={progress} onBack={pop} onOpen={openSeries}/>
  :page.type==='chapter'?<ChapterScreen chapter={page.chapter} subject={page.subject} initialLevel={page.level} items={items} progress={progress} onBack={pop} onTest={onTest} onOpen={openSeries} reveal={reveal}/>:null;

 const body=!home?<View>{error?<View style={{padding:40,alignItems:'center'}}><IconTile name="cloud-offline" size={64} color={P.red}/><Text style={{color:P.ink,fontWeight:'800',textAlign:'center',marginTop:12}}>{error}</Text><View style={{marginTop:14}}><GButton title="Retry" icon="refresh" onPress={load}/></View></View>:<View style={{padding:16}}><SkeletonCard lines={2}/><SkeletonCard/><SkeletonCard lines={4}/></View>}</View>:
 pageBody?pageBody:
 tab==='home'?<><Header home={home} exam={exam} onExam={changeExam} query={query} setQuery={setQuery}/>
  {query?<View style={{paddingTop:16}}>{cat?<SearchResults items={items} query={query} progress={progress} onOpen={openItem} onChapter={openChapterHit} onClear={()=>setQuery('')}/>:<View style={{padding:16}}><SkeletonCard/><SkeletonCard/></View>}</View>:<>
   <Slides slides={slides}/>
   <LiveAlert home={home} onGo={()=>setTab('grand')}/>
   <Progress home={home} live={live} progress={progress} onOpen={openSeries}/>
   {cat?<>
    <View style={{paddingHorizontal:16}}><Section title="Your subjects" icon="apps" sub={fmt(cat.total)+' ready-made tests for '+cat.label} action="All tests" onAction={()=>setTab('tests')}/>
     <View style={{flexDirection:'row',flexWrap:'wrap',gap:12}}>{cat.subjects.map((s,i)=><SubjectTile key={s.key} s={s} width={(width-44)/2} delay={i*70} onPress={()=>openSubject(s.key)}/>)}</View></View>
    <FormatRail items={items} onFormat={f=>openFormat(f)}/>
    {popular.length>0&&<Rail title="Popular with toppers" icon="flame" sub="Speed drills, hard ladders, tricky formats">{popular.map((it,i)=><MiniCard key={it.key} it={it} progress={progress} onOpen={openSeries} delay={i*50}/>)}</Rail>}
   </>:seriesError?<Pressable onPress={()=>loadSeriesFor(exam)} style={{padding:16}}><Card style={{flexDirection:'row',alignItems:'center'}}><IconTile name="cloud-offline" color={P.red} size={38}/><Text style={{flex:1,marginLeft:10,color:P.ink}}>{seriesError}</Text><Text style={{color:P.brand,fontWeight:'900'}}>Retry</Text></Card></Pressable>:<View style={{padding:16}}><SkeletonCard/></View>}
   <View style={{paddingHorizontal:16}}><Section title="Smart practice" icon="sparkles" sub="Built from your own answers"/><Smart home={home} onStart={start}/></View>
   <View style={{paddingHorizontal:16,marginTop:26}}><PromoCarousel title="OJAS Academy" icon="school" items={home.promos.filter(p=>p.kind!=='store')} phone={home.phone}/></View>
   <View style={{paddingHorizontal:16}}><Section style={{marginTop:8}} title="Coming soon" icon="gift" sub="We are building these for you"/></View><Soon/>
   <View style={{paddingHorizontal:16,marginTop:26}}><PromoCarousel title="Books & materials" icon="cart" items={home.promos.filter(p=>p.kind==='store')} phone={home.phone}/>
    <Section style={{marginTop:8}} title="Recent tests" icon="time" action={home.recent.length?'See all':''} onAction={()=>setTab('me')}/><Recent rows={home.recent} onOpen={a=>openResult(a.id)}/></View>
  </>}
 </>:
 tab==='tests'?<Explore cat={cat} items={items} progress={progress} query={query} setQuery={setQuery} onOpen={openItem} onChapter={openChapterHit} onSubject={openSubject} onFormat={f=>openFormat(f)} error={seriesError} onRetry={()=>loadSeriesFor(exam)}/>:
 tab==='grand'?<View style={{padding:16}}><GrandTests exam={exam} onStart={startGrand} onResult={openResult}/></View>:
 <Me home={home} history={history} onOpen={a=>openResult(a.id)} onSwitchRole={onSwitchRole} onLogout={onLogout}/>;
 const darkTop=!!home&&(!!pageBody||tab==='home'||tab==='tests');
 return <SafeAreaView style={{flex:1,backgroundColor:darkTop?(pageBody?(page.type==='series'?(page.it.grad[0]):page.type==='format'?(FMT[page.format]||FMT.statement).g[0]:subj(page.subject).g[0]):P.night[0]):P.bg}} edges={['top','left','right']}><StatusBar style={darkTop?'light':'dark'}/>
  <View style={{flex:1,backgroundColor:P.bg}}>
   <ScrollView ref={scroll} onScroll={e=>{scrollY.current=e.nativeEvent.contentOffset.y;}} scrollEventThrottle={32} keyboardShouldPersistTaps="handled" contentContainerStyle={{paddingBottom:30}} refreshControl={<RefreshControl refreshing={refreshing} colors={[P.brand]} onRefresh={async()=>{setRefreshing(true);await Promise.all([load(),loadSeriesFor(examRef.current)]);setRefreshing(false);}}/>}>{body}</ScrollView>
  </View>
  <SafeAreaView edges={['bottom']} style={{backgroundColor:'#fff'}}><Footer tab={tab} setTab={setTab}/></SafeAreaView>
  {!!busy&&<Busy text={busy}/>}
 </SafeAreaView>;
}
