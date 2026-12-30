// Result: score dial, celebration, speed, subject & chapter analysis, solutions (loaded ahead, no spinners).
import React,{useEffect,useState,useRef} from 'react';
import {View,Text,ScrollView,Pressable,Image,BackHandler} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {StatusBar} from 'expo-status-bar';
import {LinearGradient} from 'expo-linear-gradient';
import {api} from '../api';
import {Blocks,Tokens} from '../Question';
import {FadeUp,CountUp,Bar,Badge,Tap,Float,Shine,Pop,clock} from './motion';
import {P,Icon,IconTile,Card,Section,GButton,Dial,Confetti,Skeleton,tone,plural} from './kit';

const L=['A','B','C','D'];
function verdict(p,answered){
 if(!answered)return ['Fresh start','Try it again: even a guess teaches you the pattern.',['#6d4ae8','#4a2db8','#2a1c72'],'refresh'];
 return p>=85?['Outstanding!','You are exam-ready in this area.',['#10b981','#059669','#065f46'],'trophy']:p>=65?['Great work!','A little more practice and you are there.',['#7c5cf0','#5b3fd6','#3b1fa8'],'star']:p>=40?['Good effort','Revise the chapters below and try again.',['#38bdf8','#2563eb','#1e3a8a'],'trending-up']:['Keep going','Every mistake here is one less in the exam.',['#fb923c','#f43f5e','#9f1239'],'rocket'];}

function Tile({icon,value,label,color,soft,delay}){return <FadeUp delay={delay} style={{flex:1}}><Card pad={12} style={{alignItems:'center'}}><IconTile name={icon} color={color} soft={soft} size={34}/><CountUp value={value} style={{fontSize:20,fontWeight:'900',color:P.ink,marginTop:6}}/><Text style={{fontSize:10.5,color:P.sub,fontWeight:'800',letterSpacing:.5}}>{label}</Text></Card></FadeUp>;}

export function Result({result,onClose,onRetry,onAnother,onRetake,onNext}){
 const[tab,setTab]=useState('analysis'),[items,setItems]=useState({}),[filter,setFilter]=useState('all'),[error,setError]=useState('');
 const r=result,p=r.percent||0,answered=(r.correct||0)+(r.wrong||0);const[title,line,colors,icon]=verdict(p,answered);
 const locked=!!(r.grand&&!r.grand.closed);const asked=useRef({});
 useEffect(()=>{const s=BackHandler.addEventListener('hardwareBackPress',()=>{onClose();return true;});return()=>s.remove();},[]);
 const rows=(r.questions||[]).map((x,i)=>({...x,n:i+1})).filter(x=>filter==='all'||x.state===filter);
 async function load(start){if(locked||asked.current[start])return;asked.current[start]=true;try{const v=await api('student-questions',{query:{id:r.id,start,review:1}});setItems(o=>{const x={...o};v.questions.forEach(q=>{x['q'+q.position]=q;});return x;});}catch(e){asked.current[start]=false;setError(e.message);}}
 // Load the first solutions while the student reads the analysis.
 useEffect(()=>{if(!locked)load(0);},[]);
 useEffect(()=>{if(tab==='solutions')rows.slice(0,8).forEach(x=>load(Math.floor((x.n-1)/10)*10));},[tab,filter]);
 const speed=r.avg_seconds&&r.target_seconds?r.avg_seconds<=r.target_seconds:null;
 const nextN=(r.series?.n||0)+1;
 return <SafeAreaView style={{flex:1,backgroundColor:colors[0]}} edges={['top','left','right']}><StatusBar style="light"/><View style={{flex:1,backgroundColor:P.bg}}><ScrollView contentContainerStyle={{paddingBottom:40}} onScroll={e=>{if(tab!=='solutions'||locked)return;const y=e.nativeEvent.contentOffset.y;const i=Math.min(rows.length-1,Math.floor(y/380)+3);if(rows[i])load(Math.floor((rows[i].n-1)/10)*10);}} scrollEventThrottle={300}>
  <LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18,paddingTop:8,paddingBottom:24,borderBottomLeftRadius:32,borderBottomRightRadius:32,overflow:'hidden'}}>
   <Float style={{position:'absolute',top:-40,right:-40}}><View style={{width:180,height:180,borderRadius:90,backgroundColor:'#ffffff14'}}/></Float>
   <View style={{flexDirection:'row',alignItems:'center'}}><Pressable onPress={onClose} accessibilityLabel="Back" hitSlop={8} style={{paddingVertical:8}}><View style={{width:34,height:34,borderRadius:17,backgroundColor:'#ffffff26',alignItems:'center',justifyContent:'center'}}><Icon name="chevron-back" size={20} color="#fff"/></View></Pressable><Text numberOfLines={1} style={{flex:1,color:'#ffffffd9',fontSize:12.5,fontWeight:'700',marginLeft:10}}>{r.title}</Text></View>
   <View style={{flexDirection:'row',alignItems:'center',marginTop:6}}>
    <Dial value={p/100} size={146}><Text style={{color:'#fff',fontSize:34,fontWeight:'900',letterSpacing:-1}}><CountUp value={r.score} style={{color:'#fff',fontSize:34,fontWeight:'900'}}/></Text><Text style={{color:'#ffffffcc',fontSize:12,fontWeight:'800'}}>of {r.max_score} marks</Text></Dial>
    <View style={{flex:1,marginLeft:14}}>
     <Pop><View style={{width:40,height:40,borderRadius:20,backgroundColor:'#ffffff2b',alignItems:'center',justifyContent:'center'}}><Icon name={icon} size={22} color="#fff"/></View></Pop>
     <FadeUp><Text style={{color:'#fff',fontSize:24,fontWeight:'900',marginTop:8,letterSpacing:-.4}}>{title}</Text><Text style={{color:'#ffffffde',fontSize:12.5,marginTop:3,lineHeight:17}}>{line}</Text></FadeUp>
    </View>
   </View>
   <FadeUp delay={150}><View style={{flexDirection:'row',marginTop:14,backgroundColor:'#ffffff1f',borderRadius:16,paddingVertical:10}}>{[[p+'%','score'],[r.accuracy+'%','accuracy'],[clock(r.seconds),'time']].map(([v,l],i)=><View key={l} style={{flex:1,alignItems:'center',borderLeftWidth:i?1:0,borderColor:'#ffffff30'}}><Text style={{color:'#fff',fontWeight:'900',fontSize:16}}>{v}</Text><Text style={{color:'#ffffffc8',fontSize:10,fontWeight:'700'}}>{l}</Text></View>)}</View></FadeUp>
   {r.grand&&<FadeUp delay={200}><View style={{flexDirection:'row',alignItems:'center',marginTop:10,backgroundColor:'#ffffff26',borderRadius:16,padding:12}}><Icon name="podium" size={22} color="#fff"/><Text style={{color:'#fff',fontWeight:'800',marginLeft:8,flex:1}}>Your rank{r.grand.closed?'':' so far'}</Text><Text style={{color:'#fff',fontSize:22,fontWeight:'900'}}>#{r.grand.rank}</Text><Text style={{color:'#ffffffcc',fontSize:11,marginLeft:4}}>of {r.grand.participants}</Text></View></FadeUp>}
   <Shine/>
  </LinearGradient>
  <View style={{flexDirection:'row',gap:10,paddingHorizontal:14,paddingTop:14}}><Tile icon="checkmark-circle" value={r.correct} label="CORRECT" color="#059669" soft="#e6f7f1" delay={200}/><Tile icon="close-circle" value={r.wrong} label="WRONG" color="#e11d48" soft="#fdecef" delay={260}/><Tile icon="remove-circle" value={r.skipped} label="SKIPPED" color="#6b7280" soft="#f1f2f6" delay={320}/></View>
  <View style={{paddingHorizontal:14,marginTop:14,gap:10}}>
   {onNext?<GButton title={'Start '+(r.series?.key?.startsWith('mock')?'mock ':'test ')+nextN} icon="play" onPress={onNext}/>:<GButton title="Find more tests" icon="layers" onPress={onAnother}/>}
   <View style={{flexDirection:'row',gap:10}}>{r.wrong>0&&onRetry&&<GButton style={{flex:1}} light title="Mistake replay" icon="refresh" height={46} onPress={onRetry}/>}{!!onRetake&&<GButton style={{flex:1}} light title="Retake" icon="repeat" height={46} onPress={onRetake}/>}</View>
  </View>
  <View style={{flexDirection:'row',margin:14,marginTop:18,backgroundColor:'#e9e8f3',borderRadius:16,padding:4}}>{[['analysis','Analysis','bar-chart'],['solutions','Solutions','book']].map(([k,l,i])=><Pressable key={k} onPress={()=>setTab(k)} style={{flex:1,paddingVertical:11,borderRadius:13,backgroundColor:tab===k?'#fff':'transparent',alignItems:'center',flexDirection:'row',justifyContent:'center'}}><Icon name={i} size={16} color={tab===k?P.brand:P.sub}/><Text style={{fontWeight:'900',color:tab===k?P.brand:P.sub,marginLeft:6}}>{l}</Text></Pressable>)}</View>
  {tab==='analysis'?<View style={{paddingHorizontal:14}}>
   {speed!==null&&<FadeUp delay={100}><Card style={{marginBottom:12,flexDirection:'row',alignItems:'center',backgroundColor:speed?'#f0fdf6':'#fffaf0',borderColor:speed?'#bbf7d0':'#fde68a'}}><IconTile name={speed?'flash':'hourglass'} color={speed?'#059669':'#d97706'} size={42}/><View style={{flex:1,marginLeft:12}}><Text style={{fontWeight:'900',color:P.ink}}>{speed?'Exam speed: on target':'Speed: a little slow'}</Text><Text style={{fontSize:12,color:P.sub,marginTop:2}}>About {r.avg_seconds}s per question · exam pace is {r.target_seconds}s</Text></View></Card></FadeUp>}
   <Section style={{marginTop:4}} title="Subject-wise" icon="apps"/>
   {r.subjects.map((s,i)=><FadeUp key={s.subject} delay={120+i*70}><Card style={{marginBottom:10}}><View style={{flexDirection:'row',justifyContent:'space-between',marginBottom:8}}><Text style={{fontWeight:'800',color:P.ink}}>{s.subject}</Text><Text style={{fontWeight:'900',color:P.brand}}>{s.score} marks</Text></View><Bar value={s.total?s.correct/s.total:0} delay={200+i*70}/><Text style={{fontSize:11.5,color:P.sub,marginTop:6}}>{s.correct} correct · {s.wrong} wrong · {s.total-s.correct-s.wrong} skipped of {s.total}</Text></Card></FadeUp>)}
   <Section title="Chapter-wise" icon="book" sub="Weakest first: revise from the top"/>
   <Card pad={0} style={{paddingHorizontal:14}}>{r.chapters.slice(0,25).map((c,i)=>{const acc=c.total?c.correct/c.total:0;const t=tone(acc*100);return <View key={c.subject+c.chapter} style={{paddingVertical:11,borderTopWidth:i?1:0,borderColor:P.line}}><View style={{flexDirection:'row',alignItems:'center',marginBottom:6}}><Text numberOfLines={1} style={{flex:1,fontWeight:'700',color:P.ink,fontSize:13}}>{c.chapter}</Text><Text style={{fontWeight:'900',fontSize:12,color:t.c}}>{c.correct}/{c.total}</Text></View><Bar value={acc} colors={t.g} height={6}/><Text style={{fontSize:10.5,color:P.sub,marginTop:4}}>{c.subject}</Text></View>;})}</Card>
  </View>:<View style={{paddingHorizontal:14}}>
   <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:8,marginBottom:12}}>{[['all','All',r.count,'list'],['wrong','Wrong',r.wrong,'close-circle'],['skipped','Skipped',r.skipped,'remove-circle'],['correct','Correct',r.correct,'checkmark-circle']].map(([k,l,c,i])=>{const on=filter===k;return <Pressable key={k} onPress={()=>setFilter(k)} style={{flexDirection:'row',alignItems:'center',paddingHorizontal:14,paddingVertical:9,borderRadius:20,backgroundColor:on?P.brand:'#fff',borderWidth:1,borderColor:on?P.brand:P.line}}><Icon name={i} size={14} color={on?'#fff':P.sub}/><Text style={{fontWeight:'800',fontSize:12,color:on?'#fff':P.ink,marginLeft:5}}>{l} · {c}</Text></Pressable>;})}</ScrollView>
   {locked?<Card style={{alignItems:'center',padding:22}}><IconTile name="lock-closed" color={P.brand} size={56}/><Text style={{fontWeight:'900',color:P.ink,marginTop:10}}>Solutions open when the grand test closes</Text><Text style={{color:P.sub,fontSize:12,marginTop:4,textAlign:'center'}}>So every student gets a fair test. Your rank updates too.</Text></Card>:<>
   {!!error&&<Text style={{color:P.red,marginBottom:8}}>{error}</Text>}
   {!rows.length&&<Card style={{alignItems:'center',padding:22}}><IconTile name="checkmark-done" color="#059669" size={52}/><Text style={{fontWeight:'800',color:P.ink,marginTop:10}}>Nothing here</Text></Card>}
   {rows.map(x=>{const q=items['q'+(x.n-1)];const t=x.state==='correct'?['#e6f7f1','#059669','Correct','checkmark-circle']:x.state==='wrong'?['#fdecef','#e11d48','Wrong','close-circle']:['#f1f2f6','#6b7280','Skipped','remove-circle'];return <Card key={x.n} style={{marginBottom:12}}>
    <View style={{flexDirection:'row',alignItems:'center',marginBottom:10}}><View style={{flexDirection:'row',alignItems:'center',backgroundColor:t[0],borderRadius:10,paddingHorizontal:9,paddingVertical:5}}><Icon name={t[3]} size={13} color={t[1]}/><Text style={{fontWeight:'900',fontSize:12,color:t[1],marginLeft:4}}>Q{x.n} · {t[2]}</Text></View><Text numberOfLines={1} style={{flex:1,marginLeft:8,fontSize:11,color:P.sub}}>{x.chapter}</Text>{!!x.seconds&&<View style={{flexDirection:'row',alignItems:'center'}}><Icon name="time-outline" size={12} color={P.sub}/><Text style={{fontSize:11,color:P.sub,marginLeft:2}}>{x.seconds}s</Text></View>}</View>
    {!q?<View><Skeleton/><Skeleton style={{marginTop:8}} width="85%"/>{[0,1,2,3].map(k=><Skeleton key={k} height={38} radius={12} style={{marginTop:8}}/>)}</View>:q.missing?<Text style={{color:P.sub}}>This question is no longer available.</Text>:<>
     <Blocks blocks={q.stem_blocks}/>{q.diagrams.filter(d=>d.placement==='question').map((d,i)=><Image key={i} source={{uri:d.uri}} style={{width:'100%',aspectRatio:d.ratio,marginVertical:8}} resizeMode="contain"/>)}
     {q.options.map((o,i)=>{const right=q.answer===i+1,mine=x.chosen===i+1;return <View key={i} style={{flexDirection:'row',alignItems:'center',borderRadius:14,borderWidth:1.5,padding:10,marginVertical:4,borderColor:right?'#86efac':mine?'#fda4af':P.line,backgroundColor:right?'#f0fdf4':mine?'#fff1f3':'#fff'}}><View style={{width:28,height:28,borderRadius:9,alignItems:'center',justifyContent:'center',backgroundColor:right?'#16a34a':mine?'#e11d48':'#f1f2f8',marginRight:10}}><Text style={{fontWeight:'900',color:right||mine?'#fff':P.sub}}>{L[i]}</Text></View><View style={{flex:1}}><Tokens items={o}/></View>{right&&<Icon name="checkmark-circle" size={20} color="#16a34a"/>}{mine&&!right&&<Icon name="close-circle" size={20} color="#e11d48"/>}</View>;})}
     {x.state!=='correct'&&<Text style={{fontSize:11.5,color:P.sub,marginTop:4}}>{x.state==='skipped'?'Not answered · ':'Your answer: '+L[(x.chosen||1)-1]+' · '}Correct answer: {L[(q.answer||1)-1]}</Text>}
     {!!(q.hint_blocks&&q.hint_blocks.length)&&<View style={{backgroundColor:'#f5f3ff',borderRadius:14,padding:12,marginTop:10}}><View style={{flexDirection:'row',alignItems:'center',marginBottom:4}}><Icon name="bulb" size={14} color={P.brand}/><Text style={{fontWeight:'900',color:P.brand,fontSize:12,marginLeft:4,letterSpacing:.6}}>EXPLANATION</Text></View><Blocks blocks={q.hint_blocks}/>{q.diagrams.filter(d=>d.placement==='hint').map((d,i)=><Image key={i} source={{uri:d.uri}} style={{width:'100%',aspectRatio:d.ratio}} resizeMode="contain"/>)}</View>}
    </>}
   </Card>;})}</>}
  </View>}
 </ScrollView>{p>=60&&answered>0&&<Confetti/>}</View></SafeAreaView>;
}
