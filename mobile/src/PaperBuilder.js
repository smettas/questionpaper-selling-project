// OJAS_PAPER_BUILDER: one screen that thinks like a teacher setting a paper.
// Subject → syllabus → size → formats (pick several, each with a count) →
// difficulty (pick several, each with a count) → create. Every number on this
// screen is worked out on the phone from the cached count table.
import React,{useState} from 'react';
import {View,Text,Pressable,TextInput,ActivityIndicator,ScrollView as HScroll} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {colors,styles,SwitchRow,Button} from './ui';
import {FORMAT,FORMATS as FMT_INFO,LEVELS as LEVEL_INFO,Bar} from './FormatViz';
const B=require('./bankStats.cjs');
const PX=require('./premium.cjs');
const fmt=n=>Number(n||0).toLocaleString();
const LEVEL=Object.fromEntries(LEVEL_INFO.map(l=>[l.key,l]));
const SOFT={easy:'#e6f5ee',moderate:'#fbf1dc',hard:'#fbe8eb'};

export function Step({n,title,summary,children,done}){
 return <View style={{backgroundColor:'#fff',borderRadius:20,borderWidth:1,borderColor:colors.line,padding:16,marginBottom:12}}>
  <View style={{flexDirection:'row',alignItems:'center',marginBottom:children?12:0}}>
   <View style={{width:26,height:26,borderRadius:13,backgroundColor:done?colors.teal:'#eef0f7',alignItems:'center',justifyContent:'center',marginRight:10}}><Text style={{fontSize:12,fontWeight:'800',color:done?'#fff':colors.purple}}>{done?'✓':n}</Text></View>
   <Text style={{flex:1,fontSize:15,fontWeight:'700',color:colors.ink}}>{title}</Text>
   {!!summary&&<Text numberOfLines={1} style={{fontSize:12,color:colors.muted,maxWidth:'50%'}}>{summary}</Text>}
  </View>
  {children}
 </View>;
}

function Stepper({value,onChange,max,color=colors.purple,label}){
 const n=Number(value)||0;const set=v=>onChange(Math.max(0,Math.min(max??300,v)));
 const btn=(t,d,off)=><Pressable accessibilityRole="button" accessibilityLabel={(d>0?'More ':'Fewer ')+label} disabled={off} onPress={()=>set(n+d)} style={({pressed})=>({width:36,height:36,borderRadius:10,backgroundColor:pressed?'#e4e8f1':'#f2f4f8',alignItems:'center',justifyContent:'center',opacity:off?.35:1})}><Text style={{fontSize:18,fontWeight:'700',color:colors.ink}}>{t}</Text></Pressable>;
 return <View style={{flexDirection:'row',alignItems:'center',gap:6}}>{btn('−',-1,n<=0)}<TextInput accessibilityLabel={label+' count'} keyboardType="number-pad" value={String(n)} onChangeText={t=>set(Number(t.replace(/\D/g,''))||0)} selectTextOnFocus style={{width:46,height:36,borderRadius:10,borderWidth:1,borderColor:colors.line,textAlign:'center',fontSize:15,fontWeight:'800',color:n?color:'#a8b2c1',padding:0}}/>{btn('+',1,max!=null&&n>=max)}</View>;
}

// Paper size: the teacher types the number. − / + for small changes.
export function CountInput({value,onChange,available,max=300}){
 const[text,setText]=useState(String(value??''));
 React.useEffect(()=>{if(String(Number(text)||'')!==String(Number(value)||''))setText(String(value??''));},[value]);
 const n=Number(text)||0;const over=available!=null&&n>available;
 function put(t){const clean=t.replace(/\D/g,'').slice(0,3);const v=clean===''?'':String(Math.min(max,Number(clean)));setText(v);onChange(v);}
 const step=d=>put(String(Math.max(1,Math.min(max,n+d))));
 const btn=(t,d,off)=><Pressable accessibilityRole="button" accessibilityLabel={d>0?'One more question':'One fewer question'} disabled={off} onPress={()=>step(d)} style={({pressed})=>({width:58,height:64,borderRadius:16,backgroundColor:pressed?'#e4e8f1':'#f2f4f8',alignItems:'center',justifyContent:'center',opacity:off?.35:1})}><Text style={{fontSize:26,fontWeight:'600',color:colors.ink}}>{t}</Text></Pressable>;
 return <View>
  <View style={{flexDirection:'row',alignItems:'center',gap:10}}>
   {btn('−',-1,n<=1)}
   <View style={{flex:1,height:64,borderRadius:16,borderWidth:1.5,borderColor:over?colors.danger:n?colors.purple:colors.line,backgroundColor:n?colors.soft:'#fff',flexDirection:'row',alignItems:'center',justifyContent:'center'}}>
    <TextInput accessibilityLabel="Number of questions" keyboardType="number-pad" value={text} onChangeText={put} placeholder="0" placeholderTextColor="#b6bfcd" selectTextOnFocus maxLength={3} returnKeyType="done" style={{minWidth:70,fontSize:32,fontWeight:'800',color:over?colors.danger:colors.purple,textAlign:'center',padding:0}}/>
    <Text style={{fontSize:13,fontWeight:'600',color:colors.muted,marginLeft:2}}>questions</Text>
   </View>
   {btn('+',1,n>=max)}
  </View>
  <Text style={{fontSize:12,marginTop:8,color:over?colors.danger:colors.muted,textAlign:'center'}}>{!n?'Type the number of questions you need.':over?'Your chapters have '+fmt(available)+' questions. Lower the number or add chapters.':n+' questions · '+n*4+' marks'+(available!=null?' · '+fmt(available)+' in your chapters':'')}</Text>
 </View>;
}

// Pickable tile. on: selected; n: available.
function Tile({title,n,on,color,soft,onPress,wide,disabled,note}){
 return <Pressable accessibilityRole="checkbox" accessibilityState={{checked:on,disabled}} accessibilityLabel={title+', '+fmt(n)+' available'} disabled={disabled} onPress={onPress} style={({pressed})=>({width:wide?'100%':'48.5%',minHeight:58,borderRadius:14,paddingHorizontal:12,paddingVertical:9,borderWidth:1.5,borderColor:on?color:colors.line,backgroundColor:on?soft:pressed?'#f6f8fb':'#fff',opacity:disabled?.4:1,flexDirection:'row',alignItems:'center'})}>
  <View style={{width:20,height:20,borderRadius:6,borderWidth:1.5,borderColor:on?color:'#c3ccd8',backgroundColor:on?color:'#fff',alignItems:'center',justifyContent:'center',marginRight:9}}>{on&&<Text style={{color:'#fff',fontSize:12,fontWeight:'900'}}>✓</Text>}</View>
  <View style={{flex:1}}><Text numberOfLines={/ /.test(title)?2:1} adjustsFontSizeToFit minimumFontScale={0.75} style={{fontSize:13,lineHeight:17,fontWeight:on?'700':'600',color:on?color:colors.ink}}>{title}</Text><Text style={{fontSize:11,color:colors.muted,marginTop:1}}>{note||fmt(n)+' available'}</Text></View>
 </Pressable>;
}

function Pill({label,on,onPress,hint}){return <Pressable accessibilityRole="button" accessibilityState={{selected:on}} onPress={onPress} style={({pressed})=>({paddingHorizontal:12,paddingVertical:8,borderRadius:20,borderWidth:1,borderColor:on?colors.purple:colors.line,backgroundColor:on?colors.soft:pressed?'#f6f8fb':'#fff'})}><Text style={{fontSize:12,fontWeight:'700',color:on?colors.purple:'#55627a'}}>{label}{hint?<Text style={{fontWeight:'500',color:colors.muted}}>  {hint}</Text>:null}</Text></Pressable>;}

// Split rows: one line per chosen key with a stepper, a running total and quick fills.
function SplitRows({keys,counts,caps,target,info,onChange,presets}){
 const total=B.sum(Object.fromEntries(keys.map(k=>[k,counts[k]])));const ok=total===target;
 return <View style={{marginTop:12,backgroundColor:'#f8f9fc',borderRadius:14,padding:12}}>
  <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
   <Text style={{fontSize:12,fontWeight:'800',color:ok?colors.teal:total>target?colors.danger:'#946b33'}}>{total} of {target} {ok?'✓':total>target?'· too many':'· '+(target-total)+' left'}</Text>
  </View>
  <Bar height={8} style={{marginBottom:10}} parts={[...keys.map(k=>({key:k,color:info[k].color,value:Number(counts[k])||0})),...(total<target?[{key:'left',color:'#e6eaf1',value:target-total}]:[])]}/>
  {keys.map(k=><View key={k} style={{flexDirection:'row',alignItems:'center',paddingVertical:6}}>
   <View style={{width:10,height:10,borderRadius:3,backgroundColor:info[k].color,marginRight:9}}/>
   <View style={{flex:1}}><Text style={{fontSize:13,fontWeight:'600',color:colors.ink}}>{info[k].label}</Text><Text style={{fontSize:10,color:colors.muted}}>{fmt(caps[k])} available</Text></View>
   <Stepper label={info[k].label} value={counts[k]} max={caps[k]} color={info[k].color} onChange={v=>onChange({...counts,[k]:v})}/>
  </View>)}
  <View style={{flexDirection:'row',flexWrap:'wrap',gap:7,marginTop:8}}>{presets.map(p=><Pill key={p.id} label={p.label} hint={p.hint} onPress={()=>onChange(p.apply())}/>)}</View>
 </View>;
}

export function PaperBuilder({catalog,subject,subjects,labels,onSubject,scope,onSyllabus,scopeText,stats,statsError,onRetryStats,target,onTarget,preset,onPreset,value,onChange,fresh,onFresh,recent,plan,track,pucClass,onPucClass}){
 const {formats,fc,levels,lc}=value;
 const n=Number(target)||0;
 const has=scope.topics.length>0;
 const topicIds=scope.topics;
 // Formats are counted within the chosen levels and levels within the chosen formats,
 // so every number shown is one the paper can actually use.
 const byLevel=stats?B.tally(stats,topicIds,null,levels.length?levels:null):null;
 const byFormat=stats?B.tally(stats,topicIds,formats.length?formats:null,null):null;
 const all=stats?B.tally(stats,topicIds):null;
 const subjectTotal=k=>(catalog?.chapters||[]).filter(c=>c.subject===k).reduce((a,c)=>a+(c.available||0),0);
 const fInfo=Object.fromEntries(FMT_INFO.map(f=>[f.key,f]));
 const lInfo=Object.fromEntries(LEVEL_INFO.map(l=>[l.key,{...l,soft:SOFT[l.key]}]));
 const shown=FMT_INFO.filter(f=>!byLevel||byLevel.formats[f.key]>0||formats.includes(f.key));
 const fCaps=byLevel?byLevel.formats:{};const lCaps=byFormat?byFormat.levels:{};
 function toggleFormat(k){const next=formats.includes(k)?formats.filter(x=>x!==k):[...formats,k];onChange({formats:next,fc:next.length>1?B.share(n,next,fCaps,fCaps):{}});}
 function toggleLevel(k){const next=levels.includes(k)?levels.filter(x=>x!==k):[...levels,k];const w=next.length>1?Object.fromEntries(next.map(l=>[l,{easy:30,moderate:50,hard:20}[l]])):{};onChange({levels:next,lc:next.length>1?B.share(n,next,w,lCaps):{}});}
  const doneSyllabus=has,doneSize=n>0&&n<=300;
 const ready=k=>subjectTotal(k)>0;
 const subjectReady=!track||ready(subject);
 return <View>
  {track&&<LinearGradient colors={track.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:20,padding:16,marginBottom:12}}>
   <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between'}}><Text style={{fontSize:10,fontWeight:'800',letterSpacing:1.2,color:'#ffffffcc'}}>{track.tag} · NEW QUESTIONS</Text><View style={{flexDirection:'row',gap:3}}>{[1,2,3,4].map(i=><View key={i} style={{width:7,height:7+i*3,borderRadius:2,backgroundColor:i<=track.n?'#fff':'#ffffff44',alignSelf:'flex-end'}}/>)}</View></View>
   <Text style={{fontSize:22,fontWeight:'800',color:'#fff',marginTop:6,letterSpacing:-.4}}>{track.title}</Text>
   <Text style={{fontSize:12,lineHeight:18,color:'#ffffffe6',marginTop:4}}>{track.line} Latest NCERT based. The level sets the standard, so there is no separate difficulty.</Text>
  </LinearGradient>}
  <Step n="1" title="Subject" done>
   <View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{subjects.map(k=>{const on=subject===k;return <Pressable key={k} accessibilityRole="radio" accessibilityState={{checked:on}} onPress={()=>onSubject(k)} style={({pressed})=>({flexGrow:1,minWidth:'30%',paddingVertical:10,paddingHorizontal:12,borderRadius:14,borderWidth:1.5,borderColor:on?colors.purple:colors.line,backgroundColor:on?colors.soft:pressed?'#f6f8fb':'#fff'})}><Text style={{fontSize:14,fontWeight:'700',color:on?colors.purple:colors.ink}}>{labels[k]}</Text><Text style={{fontSize:10,color:track&&!ready(k)?'#b07a2a':colors.muted,marginTop:2}}>{track&&!ready(k)?'Coming soon':fmt(subjectTotal(k))+' questions'}</Text></Pressable>;})}</View>
   {track?.classes&&<View style={{flexDirection:'row',gap:8,marginTop:10}}>{[[11,'I PUC · Class 11'],[12,'II PUC · Class 12']].map(([c,l])=>{const on=pucClass===c;return <Pressable key={c} accessibilityRole="radio" accessibilityState={{checked:on}} accessibilityLabel={l} onPress={()=>onPucClass(c)} style={({pressed})=>({flex:1,height:42,borderRadius:12,borderWidth:1.5,borderColor:on?track.color:colors.line,backgroundColor:on?track.soft:pressed?'#f6f8fb':'#fff',alignItems:'center',justifyContent:'center'})}><Text style={{fontSize:13,fontWeight:'700',color:on?track.color:colors.ink}}>{l}</Text></Pressable>;})}</View>}
  </Step>

  {!subjectReady?<Step n="2" title="Chapters & topics"><Text style={{fontSize:13,color:colors.ink,lineHeight:20}}>{labels[subject]} questions at {track.title} are being prepared.</Text><Text style={[styles.muted,{marginTop:4}]}>Chemistry is ready first. Other subjects follow chapter by chapter.</Text></Step>:<>
  <Step n="2" title="Chapters & topics" done={doneSyllabus}>
   <Pressable accessibilityRole="button" accessibilityLabel="Choose chapters and topics" onPress={onSyllabus} style={({pressed})=>({borderRadius:14,borderWidth:1.5,borderStyle:has?'solid':'dashed',borderColor:has?'#c9d3e3':'#a99be0',backgroundColor:pressed?'#f4f2fb':has?'#fff':'#faf9ff',padding:14,flexDirection:'row',alignItems:'center'})}>
    <View style={{flex:1}}><Text numberOfLines={2} style={{fontSize:14,fontWeight:'700',color:has?colors.ink:colors.purple}}>{has?scopeText:'+ Choose chapters'}</Text><Text style={{fontSize:12,color:colors.muted,marginTop:3}}>{has?scope.chapters.length+' chapters · '+topicIds.length+' topics · '+(all?fmt(all.total)+' questions':'counting…'):'Pick what you have taught. All topics are included; untick any you skip.'}</Text></View>
    <Text style={{fontSize:22,color:colors.purple,marginLeft:8}}>›</Text>
   </Pressable>
   {has&&all&&<Bar height={8} style={{marginTop:12}} parts={FMT_INFO.map(f=>({key:f.key,color:f.color,value:all.formats[f.key]}))}/>}
   {!!statsError&&<Pressable onPress={onRetryStats} style={{marginTop:10}}><Text style={{fontSize:12,color:colors.danger}}>Counts could not load. Tap to retry.</Text></Pressable>}
  </Step>

  <Step n="3" title="How many questions?" summary={n?n+' Q · '+n*4+' marks':''} done={doneSize}>
   <CountInput value={target} onChange={onTarget} available={has?all?.total:undefined}/>
  </Step>

  <Step n="4" title="Question formats" summary={formats.length?formats.length+' chosen':'Any format'} done={has&&(!formats.length||plan.formatsOK)}>
   <Text style={[styles.muted,{marginBottom:10}]}>Tap every format you want. Leave all off for a natural mix.</Text>
   <View style={{flexDirection:'row',flexWrap:'wrap',gap:8,rowGap:8,justifyContent:'space-between'}}>
    <Tile wide title="Any format · natural mix" n={byLevel?.total} on={!formats.length} color={colors.ink} soft="#eef1f6" onPress={()=>onChange({formats:[],fc:{}})}/>
    {shown.map(f=><Tile key={f.key} title={f.label} n={fCaps[f.key]} on={formats.includes(f.key)} color={f.color} soft={f.soft} disabled={!!byLevel&&!fCaps[f.key]&&!formats.includes(f.key)} onPress={()=>toggleFormat(f.key)}/>)}
   </View>
   {formats.length===1&&<Text style={{fontSize:12,color:fInfo[formats[0]].color,fontWeight:'700',marginTop:10}}>All {n} questions will be {fInfo[formats[0]].label.toLowerCase()}.</Text>}
   {formats.length>1&&<SplitRows keys={formats} counts={fc} caps={fCaps} target={n} info={fInfo} onChange={v=>onChange({fc:v})} presets={[{id:'avail',label:'Auto split',hint:'by bank',apply:()=>B.share(n,formats,fCaps,fCaps)},{id:'even',label:'Equal',apply:()=>B.share(n,formats,B.even(formats),fCaps)}]}/>}
  </Step>

  {!track&&<Step n="5" title="Difficulty" summary={levels.length?levels.map(l=>LEVEL[l].label).join(' · '):'Any level'} done={has&&(!levels.length||plan.levelsOK)}>
   <View style={{flexDirection:'row',flexWrap:'wrap',gap:8,rowGap:8,justifyContent:'space-between'}}>
    <Tile wide title="Any level" n={byFormat?.total} on={!levels.length} color={colors.ink} soft="#eef1f6" onPress={()=>onChange({levels:[],lc:{}})}/>
    {LEVEL_INFO.map(l=><View key={l.key} style={{width:'31.5%'}}><Tile wide title={l.label} n={lCaps[l.key]} note={fmt(lCaps[l.key])} on={levels.includes(l.key)} color={l.color} soft={SOFT[l.key]} disabled={!!byFormat&&!lCaps[l.key]&&!levels.includes(l.key)} onPress={()=>toggleLevel(l.key)}/></View>)}
   </View>
   {levels.length>1&&<SplitRows keys={levels} counts={lc} caps={lCaps} target={n} info={lInfo} onChange={v=>onChange({lc:v})} presets={B.LEVEL_PRESETS.map(p=>({id:p.id,label:p.label,hint:p.hint,apply:()=>B.share(n,levels,Object.fromEntries(levels.map(l=>[l,p.w[l]])),lCaps)}))}/>}
  </Step>

  }
  <Step n={track?'5':'6'} title="Options" done>
   <SwitchRow label="Fresh questions only" description={recent?'Skip the '+recent.toLocaleString()+' questions in your papers from the last 120 days.':'Skip questions you used in recent papers.'} value={fresh} onChange={onFresh}/>
  </Step></>}
 </View>;
}

// Fixed at the bottom: what the paper will be, and the two ways to make it.
export function BuilderBar({target,value,plan,busy,ready,onCreate,onReview,track}){
 const n=Number(target)||0;const{formats,fc,levels,lc}=value;
 const fText=!formats.length?'Any format':formats.length===1?FORMAT[formats[0]].short:formats.map(f=>FORMAT[f].short+' '+(Number(fc[f])||0)).join(' · ');
 const lText=track?track.title+' standard':!levels.length?'Any level':levels.length===1?LEVEL[levels[0]].label:levels.map(l=>LEVEL[l].label[0]+' '+(Number(lc[l])||0)).join(' · ');
 const problem=ready?plan.problems[0]:'Choose chapters to start.';
 const can=ready&&plan.ok&&!busy;
 return <View style={{backgroundColor:'#fff',borderTopWidth:1,borderColor:colors.line,paddingHorizontal:14,paddingVertical:8}}>
  {!!problem&&<Text numberOfLines={1} style={{fontSize:11,color:ready?colors.danger:colors.muted,marginBottom:6}}>{problem}</Text>}
  <View style={{flexDirection:'row',alignItems:'center',gap:8}}>
   <Text style={{fontSize:20,fontWeight:'800',color:colors.ink}}>{n}<Text style={{fontSize:11,fontWeight:'600',color:colors.muted}}> Q</Text></Text>
   <View style={{flex:1}}><Text numberOfLines={1} style={{fontSize:11,color:colors.ink,fontWeight:'600'}}>{fText}</Text><Text numberOfLines={1} style={{fontSize:10,color:colors.muted}}>{lText}</Text></View>
   <Pressable accessibilityRole="button" accessibilityLabel="Review first" accessibilityState={{disabled:!can}} disabled={!can} onPress={onReview} style={({pressed})=>({height:38,paddingHorizontal:12,borderRadius:11,backgroundColor:pressed?'#e4e8f1':'#f2f4f8',alignItems:'center',justifyContent:'center',opacity:can?1:.45})}><Text style={{fontSize:12,fontWeight:'700',color:'#4a5570'}}>Review</Text></Pressable>
   <Pressable accessibilityRole="button" accessibilityLabel={'Create '+n+'-question paper  →'} accessibilityState={{disabled:!can}} disabled={!can} onPress={onCreate} style={({pressed})=>({height:38,paddingHorizontal:14,borderRadius:11,backgroundColor:pressed?'#0f6b67':colors.teal,alignItems:'center',justifyContent:'center',flexDirection:'row',opacity:can||busy?1:.45})}>{busy?<ActivityIndicator color="#fff" size="small"/>:<Text style={{fontSize:13,fontWeight:'800',color:'#fff'}}>Create  →</Text>}</Pressable>
  </View>
 </View>;
}
