// Grand tests: Live (join now), Upcoming (countdown), Finished (result, leaderboard).
import React,{useEffect,useState} from 'react';
import {View,Text,Pressable,ActivityIndicator,Modal,ScrollView} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {api} from '../api';
import {FadeUp,Tap,Badge,LiveDot,Shine,Pulse,Spin,Float,useCountdown,longClock,T,C} from './motion';
import {P,Icon,IconTile,Card,SkeletonCard} from './kit';

const when=s=>new Date(s).toLocaleString(undefined,{weekday:'short',day:'numeric',month:'short',hour:'numeric',minute:'2-digit'});

function Countdown({to,onDone,style}){const left=useCountdown(to,onDone);return <Text style={style}>{longClock(left)}</Text>;}

export function GrandCard({t,state,onStart,onResult,onLeaders,onChanged,delay=0}){
 const colors=state==='live'?T.sunset:state==='upcoming'?T.violet:['#3b3f58','#4d5270','#5d6385'];
 return <FadeUp delay={delay}><View style={{borderRadius:24,overflow:'hidden',marginBottom:12,elevation:5,shadowColor:colors[0],shadowOpacity:.3,shadowRadius:12,shadowOffset:{width:0,height:6}}}><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18}}>
  <View style={{flexDirection:'row',alignItems:'center'}}>{state==='live'?<View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:14,paddingRight:10}}><LiveDot/><Text style={{color:C.red,fontWeight:'900',fontSize:11,letterSpacing:1}}>LIVE NOW</Text></View>:<Badge text={state==='upcoming'?'UPCOMING':'FINISHED'}/>}<View style={{flex:1}}/>{t.participants>0&&<View style={{flexDirection:'row',alignItems:'center'}}><Icon name="people" size={13} color="#ffffffd0"/><Text style={{color:'#ffffffd0',fontSize:11,fontWeight:'700',marginLeft:4}}>{t.participants} joined</Text></View>}</View>
  <Text style={{color:'#fff',fontSize:20,fontWeight:'900',marginTop:10}}>{t.title}</Text>
  <Text style={{color:'#ffffffd9',fontSize:12,marginTop:3}}>{t.count} questions · {t.minutes} min{t.subject?' · '+t.subject:''}</Text>
  {state==='upcoming'&&<View style={{flexDirection:'row',alignItems:'center',marginTop:12,backgroundColor:'#ffffff22',borderRadius:14,padding:10}}><Text style={{color:'#fff',fontSize:12,flex:1}}>Starts {when(t.starts_at)}</Text><Text style={{color:'#ffffffcc',fontSize:11,marginRight:6}}>in</Text><Countdown to={t.starts_at} onDone={onChanged} style={{color:'#fff',fontWeight:'900',fontSize:16,fontVariant:['tabular-nums']}}/></View>}
  {state==='live'&&<View style={{flexDirection:'row',alignItems:'center',marginTop:12}}><Text style={{color:'#ffffffd9',fontSize:12,flex:1}}>Closes in <Countdown to={t.ends_at} onDone={onChanged} style={{fontWeight:'900',color:'#fff'}}/></Text>
   {t.submitted?<Tap label="View result" onPress={()=>onResult(t.attempt)}><View style={{backgroundColor:'#fff',borderRadius:14,paddingHorizontal:16,paddingVertical:10}}><Text style={{fontWeight:'900',color:colors[0]}}>My result</Text></View></Tap>:<Pulse scale={1.05}><Tap label="Start test" onPress={()=>onStart(t)}><View style={{backgroundColor:'#fff',borderRadius:14,paddingHorizontal:18,paddingVertical:10}}><Text style={{fontWeight:'900',color:colors[0]}}>{t.attempt?'Continue ▶':'Start now ▶'}</Text></View></Tap></Pulse>}</View>}
  {state==='finished'&&<View style={{flexDirection:'row',gap:8,marginTop:12}}>{t.attempt&&<Tap label="My result" onPress={()=>onResult(t.attempt)} style={{flex:1}}><View style={{backgroundColor:'#fff',borderRadius:14,paddingVertical:10,alignItems:'center'}}><Text style={{fontWeight:'900',color:C.ink}}>My result</Text></View></Tap>}<Tap label="Toppers" onPress={()=>onLeaders(t)} style={{flex:1}}><View style={{backgroundColor:'#ffffff2a',borderRadius:14,paddingVertical:10,alignItems:'center'}}><View style={{flexDirection:'row',alignItems:'center'}}><Icon name="podium" size={15} color="#fff"/><Text style={{fontWeight:'900',color:'#fff',marginLeft:5}}>Toppers</Text></View></View></Tap></View>}
 </LinearGradient>{state==='live'&&<Shine/>}</View></FadeUp>;
}

export function GrandTests({exam,onStart,onResult}){
 const[data,setData]=useState(null),[tab,setTab]=useState('live'),[error,setError]=useState(''),[leaders,setLeaders]=useState(null),[tick,setTick]=useState(0);
 useEffect(()=>{setError('');api('student-grand',{query:{exam}}).then(d=>{setData(d);if(!d.live.length&&d.upcoming.length)setTab(t=>t==='live'?'upcoming':t);}).catch(e=>setError(e.message));},[exam,tick]);
 async function showLeaders(t){setLeaders({title:t.title,rows:null});try{const r=await api('student-leaders',{query:{id:t.id}});setLeaders({title:t.title,rows:r.leaders});}catch(e){setLeaders({title:t.title,rows:[],error:e.message});}}
 const rows=data?data[tab]:[];
 return <View>
  <FadeUp><LinearGradient colors={P.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:26,padding:18,marginBottom:14,overflow:'hidden'}}><Spin style={{position:'absolute',right:-40,top:-40}} duration={16000}><View style={{width:160,height:160,borderRadius:52,borderWidth:20,borderColor:'#ffffff18'}}/></Spin><View style={{flexDirection:'row',alignItems:'center'}}><Float range={6}><LinearGradient colors={['#fbbf24','#f59e0b']} style={{width:56,height:56,borderRadius:20,alignItems:'center',justifyContent:'center'}}><Icon name="trophy" size={28} color="#fff"/></LinearGradient></Float><View style={{flex:1,marginLeft:14}}><Text style={{color:'#fff',fontSize:22,fontWeight:'900'}}>Grand Tests</Text><Text style={{color:'#cfc8ff',fontSize:12.5,marginTop:2,lineHeight:17}}>Same paper, same time, for every student. See your real rank.</Text></View></View><Shine/></LinearGradient></FadeUp>
  <View style={{flexDirection:'row',backgroundColor:'#ecebf5',borderRadius:16,padding:4,marginBottom:14}}>{[['live','Live','radio'],['upcoming','Upcoming','calendar'],['finished','Finished','checkmark-done']].map(([k,l,i])=><Pressable key={k} onPress={()=>setTab(k)} style={{flex:1,paddingVertical:10,borderRadius:13,backgroundColor:tab===k?'#fff':'transparent',alignItems:'center',flexDirection:'row',justifyContent:'center'}}><Icon name={i} size={14} color={tab===k?(k==='live'?C.red:C.purple):C.muted}/><Text style={{fontWeight:'900',fontSize:12,color:tab===k?C.purple:C.muted,marginLeft:4}}>{l}{data&&data[k].length?' · '+data[k].length:''}</Text></Pressable>)}</View>
  {!!error&&<Text style={{color:C.red}}>{error}</Text>}
  {!data&&!error&&<><SkeletonCard/><SkeletonCard/></>}
  {data&&rows.map((t,i)=><GrandCard key={t.id} t={t} state={tab} delay={i*80} onStart={onStart} onResult={onResult} onLeaders={showLeaders} onChanged={()=>setTick(x=>x+1)}/>)}
  {data&&!rows.length&&<FadeUp><View style={{backgroundColor:'#fff',borderRadius:22,padding:24,alignItems:'center',borderWidth:1,borderColor:C.line}}><IconTile name={tab==='live'?'radio':tab==='upcoming'?'calendar':'ribbon'} color={tab==='live'?C.red:C.purple} size={64}/><Text style={{fontWeight:'900',color:C.ink,fontSize:16,marginTop:8}}>{tab==='live'?'No live test right now':tab==='upcoming'?'Next grand test coming soon':'No finished tests yet'}</Text><Text style={{color:C.muted,textAlign:'center',marginTop:4,fontSize:12}}>{tab==='finished'?'Tests you take appear here with your rank.':'We will show it here with a countdown. Keep practising meanwhile!'}</Text></View></FadeUp>}
  <Modal visible={!!leaders} transparent animationType="slide" onRequestClose={()=>setLeaders(null)}><View style={{flex:1,backgroundColor:'#0b0a2266',justifyContent:'flex-end'}}><Pressable style={{flex:1}} onPress={()=>setLeaders(null)}/><View style={{backgroundColor:'#fff',borderTopLeftRadius:28,borderTopRightRadius:28,padding:20,maxHeight:'75%'}}>
   <Text style={{fontSize:12,fontWeight:'900',color:C.purple,letterSpacing:1}}>TOPPERS</Text><Text style={{fontSize:19,fontWeight:'900',color:C.ink,marginBottom:12}}>{leaders?.title}</Text>
   {leaders?.rows===null&&<ActivityIndicator color={C.purple}/>}{!!leaders?.error&&<Text style={{color:C.muted}}>{leaders.error}</Text>}
   <ScrollView>{(leaders?.rows||[]).map(r=><View key={r.rank} style={{flexDirection:'row',alignItems:'center',padding:12,borderRadius:14,marginBottom:6,backgroundColor:r.me?C.soft:r.rank<=3?'#fffbeb':'#f8f8fc'}}><Text style={{width:36,fontSize:r.rank<=3?20:14,fontWeight:'900',color:C.ink}}>{['🥇','🥈','🥉'][r.rank-1]||'#'+r.rank}</Text><Text style={{flex:1,fontWeight:r.me?'900':'700',color:C.ink}}>{r.name}{r.me?' (you)':''}</Text><Text style={{fontWeight:'900',color:C.purple}}>{r.score}/{r.max_score}</Text></View>)}</ScrollView>
  </View></View></Modal>
 </View>;
}
