// OJAS_HOME_V4: Home has two sections.
// 1. Question bank: the existing lakhs of questions (NEET, JEE, Board & custom,
//    saved patterns).
// 2. OJAS ORIGINALS · High Level: one section with its own questions for
//    PUC, KCET, NEET and JEE Main levels.
import React from 'react';
import {View,Text,Pressable} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {colors} from './ui';
const {LEVEL_TRACKS}=require('./levels.cjs');
const SHORT={physics:'P',chemistry:'C',mathematics:'M',biology:'B'};
const SUBJECTS={physics:'Physics',chemistry:'Chemistry',biology:'Biology',mathematics:'Maths'};

// 1,23,456 → "1.2 lakh"; 45,000 → "45,000".
export function bankSize(n){if(!n)return '';if(n>=100000)return (Math.floor(n/10000)/10).toLocaleString('en-IN')+' lakh';return n.toLocaleString('en-IN');}

function Header({kicker,title,line,right,dark}){
 return <View style={{flexDirection:'row',alignItems:'flex-end',marginBottom:12}}>
  <View style={{flex:1}}>
   <Text style={{fontSize:11,fontWeight:'800',letterSpacing:1.2,color:dark?'#f5c98b':colors.muted}}>{kicker}</Text>
   <Text style={{fontSize:20,fontWeight:'800',color:dark?'#fff':colors.ink,marginTop:3,letterSpacing:-.4}}>{title}</Text>
   {!!line&&<Text style={{fontSize:12,color:dark?'#ffffffb3':colors.muted,marginTop:3,lineHeight:17}}>{line}</Text>}
  </View>
  {right}
 </View>;
}

const BANK=[
 {id:'neet',code:'NEET',title:'NEET papers',line:'Grand test, cumulative and custom',subjects:['physics','chemistry','biology'],color:'#047857',soft:'#e4f6ee'},
 {id:'jee',code:'JEE',title:'JEE Main papers',line:'PCM practice · 30 to 75 questions',subjects:['physics','chemistry','mathematics'],color:'#4338ca',soft:'#e9e8ff'},
 {id:'legacy',code:'PCMB',title:'Board & custom',line:'Chapter tests, unit tests, mixed subjects',subjects:['physics','chemistry','mathematics','biology'],color:'#9333ea',soft:'#f4eafa'},
];

// Section 1: the existing question bank.
export function QuestionBank({catalog,onChoose,onPatterns,patternCount=0,disabled}){
 const per={};(catalog?.chapters||[]).forEach(c=>{per[c.subject]=(per[c.subject]||0)+(c.available||0);});
 const total=Object.values(per).reduce((a,b)=>a+b,0);
 const count=keys=>keys.reduce((n,k)=>n+(per[k]||0),0);
 return <View style={{marginTop:6}}>
  <Header kicker="QUESTION BANK" title="Make a paper" line="From our full bank. Pick the exam, choose your chapters, done." right={!!total&&<View style={{alignItems:'flex-end'}}><Text style={{fontSize:18,fontWeight:'800',color:colors.teal}}>{bankSize(total)}</Text><Text style={{fontSize:10,color:colors.muted}}>questions</Text></View>}/>
  {!!total&&<View style={{flexDirection:'row',gap:6,marginBottom:12}}>{Object.keys(SUBJECTS).filter(k=>per[k]).map(k=><View key={k} style={{flex:1,backgroundColor:'#fff',borderRadius:12,borderWidth:1,borderColor:colors.line,paddingVertical:8,alignItems:'center'}}><Text style={{fontSize:13,fontWeight:'800',color:colors.ink}}>{bankSize(per[k])}</Text><Text style={{fontSize:10,color:colors.muted}}>{SUBJECTS[k]}</Text></View>)}</View>}
  <View style={{backgroundColor:'#fff',borderRadius:20,borderWidth:1,borderColor:colors.line,overflow:'hidden'}}>
   {BANK.map((b,i)=><Pressable key={b.id} accessibilityRole="button" accessibilityLabel={b.title} accessibilityHint={b.line} disabled={disabled} onPress={()=>onChoose(b.id)} style={({pressed})=>({flexDirection:'row',alignItems:'center',padding:14,borderTopWidth:i?1:0,borderColor:colors.line,backgroundColor:pressed?b.soft:'#fff',opacity:disabled?.5:1})}>
    <View style={{width:52,height:52,borderRadius:15,backgroundColor:b.soft,alignItems:'center',justifyContent:'center',marginRight:13}}><Text style={{fontSize:b.code.length>3?11:13,fontWeight:'900',color:b.color}}>{b.code}</Text></View>
    <View style={{flex:1}}>
     <Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>{b.title}</Text>
     <Text numberOfLines={1} style={{fontSize:12,color:colors.muted,marginTop:2}}>{b.line}</Text>
     <View style={{flexDirection:'row',alignItems:'center',gap:4,marginTop:6}}>{b.subjects.map(k=><View key={k} style={{width:18,height:18,borderRadius:5,backgroundColor:b.soft,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:9,fontWeight:'900',color:b.color}}>{SHORT[k]}</Text></View>)}{!!count(b.subjects)&&<Text style={{fontSize:11,color:colors.muted,marginLeft:4}}>{bankSize(count(b.subjects))} questions</Text>}</View>
    </View>
    <View style={{width:30,height:30,borderRadius:15,backgroundColor:b.soft,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:16,fontWeight:'800',color:b.color}}>›</Text></View>
   </Pressable>)}
   <Pressable accessibilityRole="button" accessibilityLabel="My patterns" accessibilityHint="Reuse a saved question sequence" disabled={disabled} onPress={onPatterns} style={({pressed})=>({flexDirection:'row',alignItems:'center',paddingHorizontal:14,paddingVertical:12,borderTopWidth:1,borderColor:colors.line,backgroundColor:pressed?'#fbefdf':'#fbfaf7'})}>
    <Text style={{fontSize:16,color:'#b06a1c',marginRight:10}}>≡</Text>
    <Text style={{flex:1,fontSize:13,fontWeight:'700',color:colors.ink}}>My patterns<Text style={{fontWeight:'500',color:colors.muted}}>{patternCount?'  ·  '+patternCount+' saved':'  ·  save a sequence you reuse'}</Text></Text>
    <Text style={{fontSize:16,color:'#b06a1c'}}>›</Text>
   </Pressable>
  </View>
 </View>;
}

function Bars({n}){return <View style={{flexDirection:'row',gap:3}}>{[1,2,3,4].map(i=><View key={i} style={{width:5,height:5+i*3,borderRadius:2,backgroundColor:i<=n?'#fff':'#ffffff44',alignSelf:'flex-end'}}/>)}</View>;}

// Section 2: OJAS ORIGINALS · High Level, one section with its own questions.
export function OjasOriginals({onOpen,disabled}){
 return <LinearGradient colors={['#1b1440','#2a1f5e','#14324a']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:24,padding:16,marginTop:24}}>
  <View style={{flexDirection:'row',alignItems:'center',gap:8,marginBottom:2}}>
   <LinearGradient colors={['#f59e0b','#a855f7']} start={{x:0,y:0}} end={{x:1,y:0}} style={{borderRadius:7,paddingHorizontal:8,paddingVertical:3}}><Text style={{fontSize:9,fontWeight:'900',letterSpacing:.9,color:'#fff'}}>HIGH LEVEL</Text></LinearGradient>
   <Text style={{fontSize:10,fontWeight:'700',color:'#ffffff99',letterSpacing:.6}}>LATEST NCERT</Text>
  </View>
  <Header dark kicker="OJAS ORIGINALS" title="Exam-level question bank" line="Our own questions for each level, kept separate from the main bank. The level is the difficulty."/>
  <View style={{gap:9}}>{LEVEL_TRACKS.map(t=><Pressable key={t.id} accessibilityRole="button" accessibilityLabel={t.title} accessibilityHint={t.line} disabled={disabled} onPress={()=>onOpen('level:'+t.id)} style={({pressed})=>({borderRadius:16,overflow:'hidden',opacity:disabled?.5:pressed?.9:1,transform:[{scale:pressed?.99:1}]})}>
   <LinearGradient colors={t.colors} start={{x:0,y:0}} end={{x:1,y:0}} style={{flexDirection:'row',alignItems:'center',padding:13}}>
    <View style={{width:46,height:46,borderRadius:14,backgroundColor:'#ffffff26',alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:9,fontWeight:'800',color:'#ffffffcc',letterSpacing:.5}}>LEVEL</Text><Text style={{fontSize:18,fontWeight:'900',color:'#fff',lineHeight:20}}>{t.n}</Text></View>
    <View style={{flex:1}}>
     <View style={{flexDirection:'row',alignItems:'center',gap:8}}><Text style={{fontSize:16,fontWeight:'800',color:'#fff',letterSpacing:-.2}}>{t.title}</Text><Bars n={t.n}/></View>
     <Text numberOfLines={2} style={{fontSize:11,lineHeight:15,color:'#ffffffe0',marginTop:2}}>{t.line}</Text>
     <View style={{flexDirection:'row',gap:4,marginTop:6}}>{t.subjects.map(k=><View key={k} style={{width:18,height:18,borderRadius:5,backgroundColor:'#ffffff2e',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:9,fontWeight:'900',color:'#fff'}}>{SHORT[k]}</Text></View>)}{t.classes&&<Text style={{fontSize:10,color:'#ffffffd0',marginLeft:4,alignSelf:'center'}}>I PUC · II PUC</Text>}</View>
    </View>
    <Text style={{fontSize:20,fontWeight:'800',color:'#fff',marginLeft:6}}>›</Text>
   </LinearGradient>
  </Pressable>)}</View>
 </LinearGradient>;
}

export const LevelBank=OjasOriginals;
