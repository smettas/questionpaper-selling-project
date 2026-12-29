// Student dashboard: Home · Tests · Grand · Me, plus the exam, result and review screens.
import React,{useCallback,useEffect,useRef,useState} from 'react';
import {View,Text,ScrollView,Pressable,Alert,ActivityIndicator,RefreshControl,BackHandler,Animated,Easing,ToastAndroid,Platform} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {StatusBar} from 'expo-status-bar';
import {LinearGradient} from 'expo-linear-gradient';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {api} from '../api';
import {FadeUp,Tap,Badge,Shine,Float,Pulse,LiveDot,CountUp,Bar,useCountdown,clock,longClock,T,C} from './motion';
import {Builder,MODES,SUBJECTS} from './Builder';
import {TestPlayer} from './TestPlayer';
import {Result} from './Result';
import {GrandTests} from './Grand';
import {PromoCarousel} from './Promos';
import {ExamChips} from './Welcome';

const toast=m=>Platform.OS==='android'?ToastAndroid.show(m,ToastAndroid.SHORT):Alert.alert(m);
const withSkew=a=>({...a,skew:a.now?Date.now()-new Date(a.now).getTime():0});
const ago=s=>{const m=Math.round((Date.now()-new Date(s))/60000);return m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':Math.round(m/1440)+' d ago';};

function Header({home,onExam}){
 const name=(home?.name||'').split(' ')[0];const st=home?.streak||{days:0,week:[]};
 return <LinearGradient colors={T.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:18,paddingTop:14,paddingBottom:56,borderBottomLeftRadius:34,borderBottomRightRadius:34,overflow:'hidden'}}>
  <Float style={{position:'absolute',top:-40,right:-30}} range={12}><View style={{width:170,height:170,borderRadius:85,backgroundColor:'#7c5cf040'}}/></Float>
  <Float style={{position:'absolute',bottom:-20,left:-30}} range={8} duration={3000}><View style={{width:120,height:120,borderRadius:60,backgroundColor:'#22c3c322'}}/></Float>
  <View style={{flexDirection:'row',alignItems:'center'}}><View style={{flex:1}}><Text style={{color:'#cfc8ff',fontSize:13}}>{greeting()} 👋</Text><Text numberOfLines={1} style={{color:'#fff',fontSize:24,fontWeight:'900'}}>{name||'Student'}</Text></View>
   <Tap label="Change exam" onPress={onExam}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#ffffff20',borderRadius:16,paddingHorizontal:12,paddingVertical:8,borderWidth:1,borderColor:'#ffffff30'}}><Text style={{color:'#fff',fontWeight:'900'}}>{home?home.exams[home.exam].label:'…'}</Text><Text style={{color:'#cfc8ff',marginLeft:6}}>▾</Text></View></Tap></View>
  <View style={{flexDirection:'row',alignItems:'center',marginTop:16,backgroundColor:'#ffffff14',borderRadius:18,padding:12}}>
   {st.days>0?<Pulse scale={1.12}><Text style={{fontSize:28}}>🔥</Text></Pulse>:<Text style={{fontSize:28,opacity:.6}}>🔥</Text>}
   <View style={{marginLeft:10,flex:1}}><Text style={{color:'#fff',fontWeight:'900',fontSize:16}}>{st.days} day streak</Text><Text style={{color:'#cfc8ff',fontSize:11}}>{st.today?'Done for today. Great going!':st.days?'Take a test today to keep it alive':'Take one test a day to build a streak'}</Text></View>
   <View style={{flexDirection:'row',gap:4}}>{(st.week.length?st.week:Array(7).fill(false)).map((on,i)=><View key={i} style={{width:9,height:22,borderRadius:5,backgroundColor:on?'#fbbf24':'#ffffff26'}}/>)}</View>
  </View>
 </LinearGradient>;
}
function greeting(){const h=new Date().getHours();return h<12?'Good morning':h<17?'Good afternoon':'Good evening';}

function Daily({home,onStart}){
 const d=home.daily;const midnight=new Date();midnight.setHours(24,0,0,0);const left=useCountdown(midnight.toISOString());
 return <FadeUp delay={80}><Tap label="Daily challenge" onPress={()=>onStart({mode:'daily'})} scale={.98}><View style={{borderRadius:26,overflow:'hidden',elevation:8,shadowColor:'#ff4d6d',shadowOpacity:.35,shadowRadius:16,shadowOffset:{width:0,height:8}}}><LinearGradient colors={d?.submitted?T.emerald:T.sunset} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18}}>
  <Float style={{position:'absolute',right:10,top:6}} range={10}><Text style={{fontSize:58,opacity:.9}}>{d?.submitted?'🏅':'⚡'}</Text></Float>
  <Badge text={d?.submitted?'COMPLETED TODAY':'DAILY CHALLENGE'} glow={!d?.submitted} bg="#fff" color={d?.submitted?C.green:'#ff4d6d'}/>
  <Text style={{color:'#fff',fontSize:22,fontWeight:'900',marginTop:10}}>{d?.submitted?'Score '+d.score+' / '+d.max_score:'10 questions · 10 minutes'}</Text>
  <Text style={{color:'#ffffffe0',fontSize:13,marginTop:2}}>{d?.submitted?'New challenge in '+clock(left):d?'Continue your challenge ▶':'Same paper for everyone today. Beat your friends!'}</Text>
 </LinearGradient><Shine/></View></Tap></FadeUp>;
}

function LiveAlert({home,onGo}){const g=home.grand;const live=g.live[0],next=g.upcoming[0];const left=useCountdown(next?.starts_at||new Date().toISOString());if(!live&&!next)return null;
 return <FadeUp delay={140}><Tap label="Grand tests" onPress={onGo} scale={.98}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:live?'#fff1f3':'#f3f0ff',borderRadius:20,padding:14,marginTop:12,borderWidth:1.5,borderColor:live?'#fecdd3':'#ddd6fe'}}>{live?<LiveDot/>:<Text style={{fontSize:22}}>⏳</Text>}<View style={{flex:1,marginLeft:8}}><Text style={{fontWeight:'900',color:live?C.red:C.purple,fontSize:11,letterSpacing:1}}>{live?'GRAND TEST LIVE NOW':'NEXT GRAND TEST'}</Text><Text numberOfLines={1} style={{fontWeight:'800',color:C.ink,marginTop:2}}>{(live||next).title}</Text></View><View style={{backgroundColor:live?C.red:C.purple,borderRadius:12,paddingHorizontal:12,paddingVertical:8}}><Text style={{color:'#fff',fontWeight:'900',fontSize:12}}>{live?'Join ▶':longClock(left)}</Text></View></View></Tap></FadeUp>;}

function Stats({home}){const t=home.totals;return <FadeUp delay={200}><View style={{flexDirection:'row',gap:8,marginTop:12}}>{[['📝',t.tests,'Tests',C.purple],['🎯',t.accuracy,'Accuracy',C.green,'%'],['✅',t.correct,'Correct',C.teal]].map(([i,v,l,c,s])=><View key={l} style={{flex:1,backgroundColor:'#fff',borderRadius:18,padding:12,borderWidth:1,borderColor:C.line}}><Text>{i}</Text><CountUp value={v} suffix={s||''} style={{fontSize:22,fontWeight:'900',color:c,marginTop:4}}/><Text style={{fontSize:11,color:C.muted,fontWeight:'700'}}>{l}</Text></View>)}</View></FadeUp>;}

function Title({children,action,onAction}){return <View style={{flexDirection:'row',alignItems:'center',marginTop:22,marginBottom:10}}><Text style={{flex:1,fontSize:17,fontWeight:'900',color:C.ink}}>{children}</Text>{!!action&&<Pressable onPress={onAction}><Text style={{color:C.purple,fontWeight:'800',fontSize:13}}>{action}</Text></Pressable>}</View>;}

function Grid({onMode,onGrand}){const items=[...MODES.map(m=>({...m,go:()=>onMode(m.id)})),{id:'grand',title:'Grand tests',icon:'🏆',line:'Live with ranks',colors:T.sunset,go:onGrand}];
 return <View style={{flexDirection:'row',flexWrap:'wrap',gap:10}}>{items.map((m,i)=><FadeUp key={m.id} delay={240+i*60} style={{width:'31.3%'}}><Tap label={m.title} onPress={m.go}><View style={{backgroundColor:'#fff',borderRadius:20,padding:12,alignItems:'center',borderWidth:1,borderColor:C.line,minHeight:112}}><LinearGradient colors={m.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{width:48,height:48,borderRadius:16,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:24}}>{m.icon}</Text></LinearGradient><Text style={{fontWeight:'900',color:C.ink,fontSize:12,marginTop:8,textAlign:'center'}}>{m.title}</Text><Text style={{fontSize:10,color:C.muted,textAlign:'center',marginTop:2}}>{m.line}</Text></View></Tap></FadeUp>)}</View>;}

function Smart({home,onStart}){const weak=home.weak[0];return <View style={{flexDirection:'row',gap:10}}>
 <FadeUp delay={300} style={{flex:1}}><Tap label="Weak points test" onPress={()=>onStart({mode:'weak'})}><LinearGradient colors={T.ocean} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:14,minHeight:140}}><Text style={{fontSize:26}}>🧠</Text><Text style={{color:'#fff',fontWeight:'900',fontSize:15,marginTop:6}}>Weak points test</Text><Text numberOfLines={2} style={{color:'#ffffffd9',fontSize:11,marginTop:3}}>{weak?weak.chapter+' · '+weak.accuracy+'%':'Unlocks after a few tests'}</Text></LinearGradient></Tap></FadeUp>
 <FadeUp delay={360} style={{flex:1}}><Tap label="Mistake replay" onPress={()=>onStart({mode:'replay'})}><LinearGradient colors={T.rose} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:14,minHeight:140}}><View style={{flexDirection:'row',justifyContent:'space-between'}}><Text style={{fontSize:26}}>🔁</Text>{home.mistakes>0&&<Pulse><View style={{backgroundColor:'#fff',borderRadius:12,paddingHorizontal:8,paddingVertical:3}}><Text style={{color:'#e0336f',fontWeight:'900',fontSize:12}}>{home.mistakes}</Text></View></Pulse>}</View><Text style={{color:'#fff',fontWeight:'900',fontSize:15,marginTop:6}}>Mistake replay</Text><Text style={{color:'#ffffffd9',fontSize:11,marginTop:3}}>{home.mistakes?'Questions you got wrong come back':'Your mistakes return here'}</Text></LinearGradient></Tap></FadeUp>
</View>;}

function Soon(){const items=[['📚','PYQ papers','Last 15 years · all sets',T.violet],['🔮','OJAS expected papers','Built from 15-year trends',T.emerald],['📥','Study material','PDF downloads',T.gold]];
 return <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:10}}>{items.map(([i,t,l,c])=><Tap key={t} label={t} onPress={()=>toast(t+' is coming soon')}><View style={{width:170,backgroundColor:'#fff',borderRadius:20,padding:14,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',justifyContent:'space-between',alignItems:'center'}}><LinearGradient colors={c} style={{width:42,height:42,borderRadius:14,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:20}}>{i}</Text></LinearGradient><Badge text="SOON" bg="#fef3c7" color="#b45309" glow/></View><Text style={{fontWeight:'900',color:C.ink,marginTop:10}}>{t}</Text><Text style={{fontSize:11,color:C.muted,marginTop:2}}>{l}</Text></View></Tap>)}</ScrollView>;}

function Recent({rows,onOpen}){if(!rows.length)return <View style={{backgroundColor:'#fff',borderRadius:20,padding:20,alignItems:'center',borderWidth:1,borderColor:C.line}}><Text style={{fontSize:34}}>🌱</Text><Text style={{fontWeight:'900',color:C.ink,marginTop:6}}>Your first test is waiting</Text><Text style={{color:C.muted,fontSize:12,marginTop:2,textAlign:'center'}}>Pick a chapter above and start. Results and analysis appear here.</Text></View>;
 return rows.map((a,i)=><FadeUp key={a.id} delay={i*60}><Tap label={a.title} onPress={()=>onOpen(a)} scale={.98}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:18,padding:12,marginBottom:8,borderWidth:1,borderColor:C.line}}><View style={{width:50,height:50,borderRadius:16,backgroundColor:a.submitted?(a.percent>=65?'#e9fbf1':a.percent>=40?'#fff7e6':'#fff1f3'):C.soft,alignItems:'center',justifyContent:'center'}}><Text style={{fontWeight:'900',color:a.submitted?(a.percent>=65?C.green:a.percent>=40?C.amber:C.red):C.purple}}>{a.submitted?a.percent+'%':'▶'}</Text></View><View style={{flex:1,marginLeft:12}}><Text numberOfLines={1} style={{fontWeight:'800',color:C.ink}}>{a.title}</Text><Text style={{fontSize:11,color:C.muted,marginTop:2}}>{a.submitted?a.score+'/'+a.max_score+' · '+a.correct+' correct · '+ago(a.submitted_at):'In progress · '+a.count+' questions'}</Text></View><Text style={{color:C.muted,fontSize:18}}>›</Text></View></Tap></FadeUp>);}

function Footer({tab,setTab}){const tabs=[['home','Home','🏠'],['tests','Tests','📝'],['grand','Grand','🏆'],['me','Me','👤']];return <View style={{flexDirection:'row',backgroundColor:'#fff',borderTopWidth:1,borderColor:C.line,paddingVertical:6}}>{tabs.map(([k,l,i])=>{const on=tab===k;return <Pressable key={k} accessibilityRole="tab" accessibilityState={{selected:on}} onPress={()=>setTab(k)} style={{flex:1,alignItems:'center',paddingVertical:4}}><View style={{paddingHorizontal:16,paddingVertical:4,borderRadius:14,backgroundColor:on?C.soft:'transparent'}}><Text style={{fontSize:18,opacity:on?1:.55}}>{i}</Text></View><Text style={{fontSize:11,fontWeight:on?'900':'600',color:on?C.purple:C.muted,marginTop:2}}>{l}</Text></Pressable>;})}</View>;}

export function StudentHub({name,onLogout,onSwitchRole}){
 const[home,setHome]=useState(null),[tab,setTab]=useState('home'),[mode,setMode]=useState('chapter'),[error,setError]=useState(''),[refreshing,setRefreshing]=useState(false),[busy,setBusy]=useState(false),[screen,setScreen]=useState(null),[examOpen,setExamOpen]=useState(false),[history,setHistory]=useState(null);
 const scroll=useRef(null);
 const load=useCallback(async()=>{setError('');try{setHome(await api('student-home'));}catch(e){setError(e.message);}},[]);
 useEffect(()=>{load();},[]);
 useEffect(()=>{if(screen)return;const s=BackHandler.addEventListener('hardwareBackPress',()=>{if(tab!=='home'){setTab('home');return true;}return false;});return()=>s.remove();},[tab,screen]);
 useEffect(()=>{if(tab==='me'||tab==='tests')api('student-attempts').then(r=>setHistory(r.attempts)).catch(()=>{});scroll.current?.scrollTo({y:0,animated:false});},[tab]);
 async function start(spec){if(busy)return;setBusy(true);try{const a=await api('student-start',{data:{exam:home?.exam,...spec}});if(a.submitted){openResult(a.id);return;}setScreen({type:'play',attempt:withSkew(a)});}catch(e){Alert.alert('Cannot start this test',e.message);}finally{setBusy(false);}}
 async function startGrand(t){setBusy(true);try{const a=await api('student-grand-start',{data:{id:t.id}});if(a.submitted)return openResult(a.id);setScreen({type:'play',attempt:withSkew(a)});}catch(e){Alert.alert('Grand test',e.message);}finally{setBusy(false);}}
 async function openResult(id){setBusy(true);try{const r=await api('student-result',{query:{id}});if(!r.submitted){setScreen({type:'play',attempt:withSkew(r)});return;}setScreen({type:'result',result:r});}catch(e){Alert.alert('Result',e.message);}finally{setBusy(false);}}
 function openMode(m){setMode(m);setTab('tests');}
 async function changeExam(e){setExamOpen(false);if(e===home.exam)return;setHome(h=>({...h,exam:e}));try{await api('student-profile',{data:{exam:e}});load();}catch(err){Alert.alert('Exam',err.message);}}
 if(screen?.type==='play')return <TestPlayer attempt={screen.attempt} onExit={()=>{setScreen(null);load();}} onDone={(r,auto)=>{if(auto)toast('Time up! Your test was submitted.');setScreen({type:'result',result:r});load();}}/>;
 if(screen?.type==='result')return <Result result={screen.result} onClose={()=>setScreen(null)} onRetry={()=>{setScreen(null);start({mode:'replay'});}} onAnother={()=>{setScreen(null);setTab('tests');}}/>;
 const body=!home?<View style={{padding:40,alignItems:'center'}}>{error?<><Text style={{color:C.red,textAlign:'center'}}>{error}</Text><Pressable onPress={load} style={{marginTop:12}}><Text style={{color:C.purple,fontWeight:'900'}}>Retry</Text></Pressable></>:<ActivityIndicator size="large" color={C.purple}/>}</View>:
 tab==='home'?<><Header home={home} onExam={()=>setExamOpen(true)}/><View style={{paddingHorizontal:16,marginTop:-40}}>
   <Daily home={home} onStart={start}/><LiveAlert home={home} onGo={()=>setTab('grand')}/><Stats home={home}/>
   <Title>Start practising</Title><Grid onMode={openMode} onGrand={()=>setTab('grand')}/>
   <Title>Smart practice ✨</Title><Smart home={home} onStart={start}/>
   <View style={{height:22}}/><PromoCarousel title="OJAS Academy" items={home.promos.filter(p=>p.kind!=='store')} phone={home.phone}/>
   <Title>Coming soon</Title><Soon/>
   <View style={{height:6}}/><PromoCarousel title="Books & materials 📦" items={home.promos.filter(p=>p.kind==='store')} phone={home.phone}/>
   <Title action={home.recent.length?'See all':''} onAction={()=>setTab('me')}>Recent tests</Title><Recent rows={home.recent} onOpen={a=>openResult(a.id)}/>
  </View></>:
 tab==='tests'?<View style={{padding:16}}><FadeUp><Text style={{fontSize:26,fontWeight:'900',color:C.ink}}>Create a test</Text><Text style={{color:C.muted,marginBottom:14}}>Unlimited tests from the OJAS Originals bank · new questions first</Text></FadeUp>
   {!!history&&history.filter(a=>!a.submitted).slice(0,3).map(a=><FadeUp key={a.id}><Tap label={'Continue '+a.title} onPress={()=>openResult(a.id)}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#f3f0ff',borderRadius:18,padding:12,marginBottom:8,borderWidth:1.5,borderColor:'#ddd6fe'}}><Pulse><Text style={{fontSize:20}}>▶️</Text></Pulse><View style={{flex:1,marginLeft:10}}><Text style={{fontWeight:'900',color:C.purple,fontSize:11,letterSpacing:.8}}>IN PROGRESS</Text><Text numberOfLines={1} style={{fontWeight:'800',color:C.ink}}>{a.title}</Text></View><Text style={{color:C.purple,fontWeight:'900'}}>Continue</Text></View></Tap></FadeUp>)}
   <Builder exam={home.exam} exams={home.exams} initialMode={mode} onStart={start} busy={busy}/></View>:
 tab==='grand'?<View style={{padding:16}}><GrandTests exam={home.exam} onStart={startGrand} onResult={openResult}/></View>:
 <View style={{padding:16}}>
  <FadeUp><LinearGradient colors={T.violet} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:26,padding:18,overflow:'hidden'}}><View style={{flexDirection:'row',alignItems:'center'}}><View style={{width:58,height:58,borderRadius:20,backgroundColor:'#ffffff30',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:26,color:'#fff',fontWeight:'900'}}>{(home.name||'S')[0].toUpperCase()}</Text></View><View style={{marginLeft:12,flex:1}}><Text style={{color:'#fff',fontSize:20,fontWeight:'900'}}>{home.name}</Text><Text style={{color:'#ffffffd0'}}>Preparing for {home.exams[home.exam].label}</Text></View></View>
   <View style={{flexDirection:'row',marginTop:16,backgroundColor:'#ffffff1c',borderRadius:16,paddingVertical:10}}>{[[home.totals.tests,'tests'],[home.totals.answered,'answered'],[home.totals.accuracy+'%','accuracy'],[home.streak.days,'day streak']].map(([v,l],i)=><View key={l} style={{flex:1,alignItems:'center',borderLeftWidth:i?1:0,borderColor:'#ffffff30'}}><Text style={{color:'#fff',fontWeight:'900',fontSize:17}}>{v}</Text><Text style={{color:'#ffffffc0',fontSize:10}}>{l}</Text></View>)}</View><Shine/></LinearGradient></FadeUp>
  <Title>Exam</Title><ExamChips value={home.exam} onChange={changeExam}/>
  <Title>Needs work 📉</Title>{home.weak.length?home.weak.map((w,i)=><View key={w.chapter} style={{backgroundColor:'#fff',borderRadius:16,padding:12,marginBottom:7,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',marginBottom:6}}><Text numberOfLines={1} style={{flex:1,fontWeight:'700',color:C.ink}}>{w.chapter}</Text><Text style={{fontWeight:'900',color:C.red}}>{w.accuracy}%</Text></View><Bar value={w.accuracy/100} colors={T.sunset} height={6} delay={i*80}/></View>):<Text style={{color:C.muted}}>Take a few tests to see which chapters need work.</Text>}
  {!!home.strong.length&&<><Title>Strong chapters 💪</Title>{home.strong.map((w,i)=><View key={w.chapter} style={{backgroundColor:'#fff',borderRadius:16,padding:12,marginBottom:7,borderWidth:1,borderColor:C.line}}><View style={{flexDirection:'row',marginBottom:6}}><Text numberOfLines={1} style={{flex:1,fontWeight:'700',color:C.ink}}>{w.chapter}</Text><Text style={{fontWeight:'900',color:C.green}}>{w.accuracy}%</Text></View><Bar value={w.accuracy/100} colors={T.emerald} height={6} delay={i*80}/></View>)}</>}
  <Title>All tests</Title>{history===null?<ActivityIndicator color={C.purple}/>:<Recent rows={history} onOpen={a=>openResult(a.id)}/>}
  <View style={{marginTop:20,gap:10}}><Tap label="Switch to teacher" onPress={onSwitchRole}><View style={{backgroundColor:'#fff',borderRadius:16,padding:14,alignItems:'center',borderWidth:1,borderColor:C.line}}><Text style={{fontWeight:'800',color:C.ink}}>👩‍🏫  Use a teacher account</Text></View></Tap><Tap label="Sign out" onPress={()=>Alert.alert('Sign out?','You can sign in again any time.',[{text:'Cancel',style:'cancel'},{text:'Sign out',style:'destructive',onPress:onLogout}])}><View style={{backgroundColor:'#fff1f3',borderRadius:16,padding:14,alignItems:'center'}}><Text style={{fontWeight:'900',color:C.red}}>Sign out</Text></View></Tap></View>
 </View>;
 return <SafeAreaView style={{flex:1,backgroundColor:C.bg}} edges={['top','left','right','bottom']}><StatusBar style={tab==='home'?'light':'dark'}/>
  <ScrollView ref={scroll} contentContainerStyle={{paddingBottom:30}} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async()=>{setRefreshing(true);await load();setRefreshing(false);}}/>}>{body}</ScrollView>
  <Footer tab={tab} setTab={setTab}/>
  {busy&&<View style={{position:'absolute',top:0,left:0,right:0,bottom:0,backgroundColor:'#ffffffb0',alignItems:'center',justifyContent:'center'}}><View style={{backgroundColor:'#fff',borderRadius:22,padding:24,alignItems:'center',elevation:8}}><ActivityIndicator size="large" color={C.purple}/><Text style={{marginTop:10,fontWeight:'900',color:C.ink}}>Preparing your test…</Text><Text style={{color:C.muted,fontSize:12,marginTop:2}}>Picking fresh questions for you</Text></View></View>}
  {examOpen&&home&&<Pressable onPress={()=>setExamOpen(false)} style={{position:'absolute',top:0,left:0,right:0,bottom:0,backgroundColor:'#0b0a2266',justifyContent:'flex-end'}}><Pressable style={{backgroundColor:'#fff',borderTopLeftRadius:28,borderTopRightRadius:28,padding:20}}><Text style={{fontSize:19,fontWeight:'900',color:C.ink,marginBottom:12}}>I am preparing for</Text><ExamChips value={home.exam} onChange={changeExam}/><View style={{height:16}}/></Pressable></Pressable>}
 </SafeAreaView>;
}
