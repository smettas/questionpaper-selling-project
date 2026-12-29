// Exam screen: timer (server-based, survives restarts), palette, mark for review, auto-submit, resume.
import React,{useEffect,useRef,useState,useCallback} from 'react';
import {View,Text,ScrollView,Pressable,Modal,Alert,Image,BackHandler,ActivityIndicator,Animated,Easing,AppState} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {StatusBar} from 'expo-status-bar';
import {LinearGradient} from 'expo-linear-gradient';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {api} from '../api';
import {Blocks,Tokens} from '../Question';
import {Pulse,Tap,clock,T,C} from './motion';

const PAGE=10,L=['A','B','C','D'];
const key=id=>'ojas.student.attempt.'+id;

function Option({i,tokens,on,onPress}){const a=useRef(new Animated.Value(on?1:0)).current;useEffect(()=>{Animated.spring(a,{toValue:on?1:0,useNativeDriver:false,speed:22,bounciness:8}).start();},[on]);return <Tap label={'Option '+L[i]} onPress={onPress} scale={.98} style={{marginVertical:5}}><Animated.View style={{flexDirection:'row',alignItems:'center',borderRadius:16,borderWidth:2,padding:12,borderColor:a.interpolate({inputRange:[0,1],outputRange:[C.line,C.purple]}),backgroundColor:a.interpolate({inputRange:[0,1],outputRange:['#ffffff','#f1edff']})}}><View style={{width:34,height:34,borderRadius:12,alignItems:'center',justifyContent:'center',backgroundColor:on?C.purple:'#f1f2f8',marginRight:12}}><Text style={{fontWeight:'900',color:on?'#fff':C.muted}}>{L[i]}</Text></View><View style={{flex:1}}><Tokens items={tokens}/></View>{on&&<Text style={{fontSize:16,color:C.purple,fontWeight:'900'}}>✓</Text>}</Animated.View></Tap>;}

export function TestPlayer({attempt,onDone,onExit}){
 const n=attempt.count,limit=attempt.time_limit,started=new Date(attempt.created_at).getTime()+(attempt.skew||0);
 const[qs,setQs]=useState({}),[pos,setPos]=useState(0),[answers,setAnswers]=useState({}),[marked,setMarked]=useState({}),[seen,setSeen]=useState({0:true}),[times,setTimes]=useState({}),[palette,setPalette]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[now,setNow]=useState(Date.now());
 const qsRef=useRef({}),loading=useRef({}),enter=useRef(Date.now()),state=useRef({}),scroll=useRef(null),slide=useRef(new Animated.Value(1)).current,submitted=useRef(false);
 state.current={answers,times,marked,pos,seen};qsRef.current=qs;
 const left=limit?Math.max(0,Math.round(limit-(now-started)/1000)):null;
 const load=useCallback(async start=>{if(start>=n||loading.current[start])return;loading.current[start]=true;try{const r=await api('student-questions',{query:{id:attempt.id,start}});setQs(o=>{const x={...o};r.questions.forEach(q=>{x[q.position]=q;});return x;});}catch(e){loading.current[start]=false;setError(e.message);}},[attempt.id,n]);
 useEffect(()=>{(async()=>{try{const s=JSON.parse(await AsyncStorage.getItem(key(attempt.id))||'null');if(s){setAnswers(s.answers||{});setMarked(s.marked||{});setTimes(s.times||{});setSeen(s.seen||{0:true});setPos(s.pos||0);}}catch{}})();load(0);},[]);
 useEffect(()=>{const id=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(id);},[]);
 useEffect(()=>{const p=Math.floor(pos/PAGE)*PAGE;load(p);if(pos%PAGE>=PAGE-3)load(p+PAGE);},[pos]);
 useEffect(()=>{const t=setTimeout(()=>AsyncStorage.setItem(key(attempt.id),JSON.stringify(state.current)).catch(()=>{}),400);return()=>clearTimeout(t);},[answers,marked,pos,times]);
 useEffect(()=>{const s=AppState.addEventListener('change',v=>{if(v!=='active'){track();AsyncStorage.setItem(key(attempt.id),JSON.stringify(state.current)).catch(()=>{});}});return()=>s.remove();},[]);
 useEffect(()=>{const s=BackHandler.addEventListener('hardwareBackPress',()=>{leave();return true;});return()=>s.remove();},[]);
 useEffect(()=>{if(left===0&&!submitted.current)submit(true);},[left]);
 function track(){const q=qsRef.current[state.current.pos];if(!q)return;const spent=Math.round((Date.now()-enter.current)/1000);enter.current=Date.now();setTimes(t=>({...t,[q.id]:(t[q.id]||0)+spent}));}
 function go(i){if(i<0||i>=n||i===pos)return;track();Animated.sequence([Animated.timing(slide,{toValue:0,duration:90,useNativeDriver:true}),Animated.timing(slide,{toValue:1,duration:200,easing:Easing.out(Easing.cubic),useNativeDriver:true})]).start();setTimeout(()=>{setPos(i);setSeen(s=>({...s,[i]:true}));scroll.current?.scrollTo({y:0,animated:false});},90);}
 function choose(q,i){setAnswers(a=>{const x={...a};if(x[q.id]===i+1)delete x[q.id];else x[q.id]=i+1;return x;});}
 function leave(){Alert.alert('Leave the test?','Your answers are saved on this phone. You can continue from Tests → In progress.'+(limit?' The timer keeps running.':''),[{text:'Stay',style:'cancel'},{text:'Leave',onPress:()=>{track();onExit();}}]);}
 async function submit(auto){if(submitted.current)return;submitted.current=true;track();setBusy(true);setError('');setPalette(false);try{const st=state.current;const r=await api('student-submit',{data:{id:attempt.id,answers:st.answers,times:st.times,seconds:Math.round((Date.now()-started)/1000)}});await AsyncStorage.removeItem(key(attempt.id));onDone(r,auto);}catch(e){submitted.current=false;setError(e.message+' Your answers are safe. Tap Submit again.');}finally{setBusy(false);}}
 function confirm(){const a=Object.keys(answers).length,m=Object.keys(marked).filter(k=>marked[k]).length;Alert.alert('Submit test?',a+' answered · '+(n-a)+' not answered'+(m?' · '+m+' marked for review':''),[{text:'Continue test',style:'cancel'},{text:'Submit',style:'destructive',onPress:()=>submit(false)}]);}
 const q=qs[pos],answered=Object.keys(answers).length,low=left!==null&&left<=300;
 const status=i=>{const id=qs[i]?.id;const a=id&&answers[id],m=id&&marked[id];return a&&m?'am':m?'m':a?'a':seen[i]?'v':'n';};
 const COLORS={a:[C.green,'#fff'],m:['#7c3aed','#fff'],am:['#7c3aed','#fff'],v:['#fde2e7',C.red],n:['#eef0f6',C.muted]};
 return <SafeAreaView style={{flex:1,backgroundColor:C.bg}}><StatusBar style="light"/>
  <LinearGradient colors={T.night} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingHorizontal:14,paddingTop:10,paddingBottom:12}}>
   <View style={{flexDirection:'row',alignItems:'center'}}><Pressable onPress={leave} accessibilityLabel="Leave test" style={{padding:6,marginRight:6}}><Text style={{color:'#fff',fontSize:20}}>✕</Text></Pressable><View style={{flex:1}}><Text numberOfLines={1} style={{color:'#fff',fontSize:15,fontWeight:'800'}}>{attempt.title}</Text><Text style={{color:'#c9c2f5',fontSize:11}}>Question {pos+1} of {n} · {answered} answered</Text></View>
   {left!==null&&(low?<Pulse><View style={{backgroundColor:C.red,borderRadius:14,paddingHorizontal:12,paddingVertical:7}}><Text style={{color:'#fff',fontWeight:'900',fontVariant:['tabular-nums']}}>⏱ {clock(left)}</Text></View></Pulse>:<View style={{backgroundColor:'#ffffff24',borderRadius:14,paddingHorizontal:12,paddingVertical:7}}><Text style={{color:'#fff',fontWeight:'900',fontVariant:['tabular-nums']}}>⏱ {clock(left)}</Text></View>)}
   <Pressable onPress={()=>setPalette(true)} accessibilityLabel="Question palette" style={{marginLeft:8,backgroundColor:'#fff',borderRadius:12,paddingHorizontal:10,paddingVertical:7}}><Text style={{fontWeight:'900',color:C.purple}}>▦</Text></Pressable></View>
   <View style={{height:5,borderRadius:3,backgroundColor:'#ffffff22',marginTop:10,overflow:'hidden'}}><View style={{height:5,width:(100*answered/n)+'%',backgroundColor:'#22c55e'}}/></View>
  </LinearGradient>
  {!!error&&<View style={{backgroundColor:'#fff1f3',padding:10}}><Text style={{color:C.red,fontSize:12}}>{error}</Text></View>}
  <ScrollView ref={scroll} contentContainerStyle={{padding:14,paddingBottom:30}}>
   <Animated.View style={{opacity:slide,transform:[{translateX:slide.interpolate({inputRange:[0,1],outputRange:[24,0]})}]}}>
   {!q?<View style={{padding:40,alignItems:'center'}}><ActivityIndicator color={C.purple}/><Text style={{color:C.muted,marginTop:10}}>Loading question…</Text></View>:q.missing?<View style={{backgroundColor:'#fff',borderRadius:20,padding:20}}><Text style={{color:C.muted}}>This question is no longer available. Skip it; it is not counted against you.</Text></View>:
   <View style={{backgroundColor:'#fff',borderRadius:22,padding:16,borderWidth:1,borderColor:C.line}}>
    <View style={{flexDirection:'row',alignItems:'center',marginBottom:10}}><View style={{backgroundColor:C.soft,borderRadius:10,paddingHorizontal:10,paddingVertical:5}}><Text style={{color:C.purple,fontWeight:'900',fontSize:12}}>Q{pos+1}</Text></View><Text numberOfLines={1} style={{flex:1,marginLeft:8,fontSize:11,color:C.muted}}>{q.subject} · {q.chapter}</Text>{marked[q.id]&&<Text style={{fontSize:11,fontWeight:'900',color:'#7c3aed'}}>★ Review</Text>}</View>
    <Blocks blocks={q.stem_blocks}/>
    {q.diagrams.filter(d=>d.placement==='question').map((d,i)=><Image key={i} source={{uri:d.uri}} style={{width:'100%',aspectRatio:d.ratio,marginVertical:10}} resizeMode="contain"/>)}
    <View style={{marginTop:8}}>{q.options.map((o,i)=><Option key={i} i={i} tokens={o} on={answers[q.id]===i+1} onPress={()=>choose(q,i)}/>)}</View>
   </View>}
   </Animated.View>
  </ScrollView>
  <View style={{flexDirection:'row',gap:8,padding:12,borderTopWidth:1,borderColor:C.line,backgroundColor:'#fff'}}>
   <Tap label="Mark for review" onPress={()=>q&&setMarked(m=>({...m,[q.id]:!m[q.id]}))} style={{flex:1}}><View style={{minHeight:48,borderRadius:14,borderWidth:1.5,borderColor:'#c4b5fd',alignItems:'center',justifyContent:'center',backgroundColor:q&&marked[q.id]?'#f3e8ff':'#fff'}}><Text style={{fontWeight:'800',color:'#7c3aed',fontSize:13}}>{q&&marked[q.id]?'★ Marked':'☆ Review'}</Text></View></Tap>
   <Tap label="Previous" disabled={pos===0} onPress={()=>go(pos-1)}><View style={{minHeight:48,width:54,borderRadius:14,backgroundColor:'#f1f2f8',alignItems:'center',justifyContent:'center'}}><Text style={{fontWeight:'900',fontSize:18,color:C.ink}}>‹</Text></View></Tap>
   {pos<n-1?<Tap label="Next" onPress={()=>go(pos+1)} style={{flex:1.3}}><LinearGradient colors={T.violet} start={{x:0,y:0}} end={{x:1,y:0}} style={{minHeight:48,borderRadius:14,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontWeight:'900'}}>{q&&answers[q.id]?'Save & next ›':'Next ›'}</Text></LinearGradient></Tap>:<Tap label="Submit" onPress={confirm} style={{flex:1.3}}><LinearGradient colors={T.emerald} start={{x:0,y:0}} end={{x:1,y:0}} style={{minHeight:48,borderRadius:14,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontWeight:'900'}}>Submit ✓</Text></LinearGradient></Tap>}
  </View>
  <Modal visible={palette} transparent animationType="slide" onRequestClose={()=>setPalette(false)}><View style={{flex:1,backgroundColor:'#0b0a2266',justifyContent:'flex-end'}}><Pressable style={{flex:1}} onPress={()=>setPalette(false)}/><View style={{backgroundColor:'#fff',borderTopLeftRadius:28,borderTopRightRadius:28,padding:18,maxHeight:'80%'}}>
   <View style={{width:40,height:4,borderRadius:2,backgroundColor:'#dcdff0',alignSelf:'center',marginBottom:12}}/><Text style={{fontSize:18,fontWeight:'900',color:C.ink}}>Question palette</Text>
   <View style={{flexDirection:'row',flexWrap:'wrap',gap:12,marginVertical:12}}>{[['a','Answered'],['m','Marked'],['v','Not answered'],['n','Not visited']].map(([k,l])=><View key={k} style={{flexDirection:'row',alignItems:'center'}}><View style={{width:14,height:14,borderRadius:4,backgroundColor:COLORS[k][0],marginRight:5}}/><Text style={{fontSize:11,color:C.muted}}>{l}</Text></View>)}</View>
   <ScrollView><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{Array.from({length:n},(_,i)=>{const s=status(i);return <Pressable key={i} onPress={()=>{setPalette(false);go(i);}} style={{width:44,height:44,borderRadius:12,alignItems:'center',justifyContent:'center',backgroundColor:COLORS[s][0],borderWidth:i===pos?2.5:0,borderColor:C.ink}}><Text style={{fontWeight:'800',color:COLORS[s][1]}}>{i+1}</Text>{s==='am'&&<View style={{position:'absolute',right:4,bottom:4,width:8,height:8,borderRadius:4,backgroundColor:'#22c55e'}}/>}</Pressable>;})}</View></ScrollView>
   <View style={{marginTop:14}}><Tap label="Submit test" onPress={confirm}><LinearGradient colors={T.emerald} start={{x:0,y:0}} end={{x:1,y:0}} style={{minHeight:52,borderRadius:16,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontWeight:'900',fontSize:15}}>Submit test · {answered}/{n} answered</Text></LinearGradient></Tap></View>
  </View></View></Modal>
  {busy&&<View style={{position:'absolute',top:0,left:0,right:0,bottom:0,backgroundColor:'#ffffffd0',alignItems:'center',justifyContent:'center'}}><ActivityIndicator size="large" color={C.purple}/><Text style={{marginTop:12,fontWeight:'800',color:C.ink}}>Checking your answers…</Text></View>}
 </SafeAreaView>;
}
