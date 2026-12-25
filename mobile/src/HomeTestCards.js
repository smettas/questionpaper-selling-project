// OJAS_HOME_V3: Home has two blocks. "Create a paper" from the chapters a
// teacher taught, and OJAS ORIGINALS: the four high level sections plus the
// full NEET and JEE exam papers.
import React from 'react';
import {View,Text,Pressable} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {colors} from './ui';
const {LEVEL_TRACKS}=require('./levels.cjs');
const SHORT={physics:'P',chemistry:'C',mathematics:'M',biology:'B'};

export function SectionTitle({kicker,title,line,badge}){
 return <View style={{marginTop:24,marginBottom:12}}>
  <View style={{flexDirection:'row',alignItems:'center',gap:8}}>
   <Text style={{fontSize:11,fontWeight:'800',letterSpacing:1.2,color:colors.muted}}>{kicker}</Text>
   {!!badge&&<LinearGradient colors={['#b4530a','#7c3aed']} start={{x:0,y:0}} end={{x:1,y:0}} style={{borderRadius:6,paddingHorizontal:7,paddingVertical:2}}><Text style={{fontSize:9,fontWeight:'900',letterSpacing:.8,color:'#fff'}}>{badge}</Text></LinearGradient>}
  </View>
  {!!title&&<Text style={{fontSize:20,fontWeight:'800',color:colors.ink,marginTop:4,letterSpacing:-.4}}>{title}</Text>}
  {!!line&&<Text style={{fontSize:12,color:colors.muted,marginTop:3,lineHeight:17}}>{line}</Text>}
 </View>;
}

// The main way in: most teachers want "a paper from what I taught", now.
export function HomeStart({onBuilder,onPatterns,patternCount=0,disabled}){
 const more=[['browse','Pick myself','Choose each question'],['legacy','Board & PCMB','Mixed subjects'],['patterns',patternCount?'Patterns · '+patternCount:'My patterns','Saved sequences']];
 return <LinearGradient colors={['#3f2fb4','#5b46d6','#2a6f9b']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:18}}>
  <Text style={{fontSize:10,fontWeight:'800',letterSpacing:1.2,color:'#cfc8ff'}}>CREATE A PAPER</Text>
  <Text style={{fontSize:22,fontWeight:'800',color:'#fff',marginTop:6,letterSpacing:-.4}}>From the chapters you taught</Text>
  <Text style={{fontSize:13,color:'#e2defd',lineHeight:19,marginTop:6}}>Type how many questions, pick formats and difficulty. Ready to print in about a minute.</Text>
  <Pressable accessibilityRole="button" accessibilityLabel="Start a new paper" disabled={disabled} onPress={()=>onBuilder('covered')} style={({pressed})=>({marginTop:14,height:50,borderRadius:14,backgroundColor:pressed?'#ece9ff':'#fff',alignItems:'center',justifyContent:'center',opacity:disabled?.5:1})}><Text style={{fontSize:15,fontWeight:'800',color:'#3f2fb4'}}>Start a new paper  →</Text></Pressable>
  <View style={{flexDirection:'row',gap:7,marginTop:8}}>
   {more.map(([id,label,hint])=><Pressable key={id} accessibilityRole="button" accessibilityLabel={label} accessibilityHint={hint} disabled={disabled} onPress={()=>id==='patterns'?onPatterns():onBuilder(id)} style={({pressed})=>({flex:1,minHeight:52,borderRadius:12,paddingHorizontal:6,backgroundColor:pressed?'#ffffff33':'#ffffff1f',alignItems:'center',justifyContent:'center'})}><Text numberOfLines={1} adjustsFontSizeToFit style={{fontSize:12,fontWeight:'800',color:'#fff'}}>{label}</Text><Text numberOfLines={1} style={{fontSize:9,color:'#ffffffb3',marginTop:2}}>{hint}</Text></Pressable>)}
  </View>
 </LinearGradient>;
}

function Bars({n,size=6}){return <View style={{flexDirection:'row',gap:3}}>{[1,2,3,4].map(i=><View key={i} style={{width:size,height:size+i*3,borderRadius:2,backgroundColor:i<=n?'#fff':'#ffffff44',alignSelf:'flex-end'}}/>)}</View>;}

const EXAMS=[
 {id:'neet',code:'NEET',title:'NEET full papers',line:'Grand test, cumulative and custom · PCB',color:'#047857',soft:'#e4f6ee'},
 {id:'jee',code:'JEE',title:'JEE Main papers',line:'PCM practice · 30 to 75 questions',color:'#5b21b6',soft:'#f1eafd'},
];

// OJAS ORIGINALS: questions written by OJAS for each exam level.
export function OjasOriginals({onOpen,disabled}){
 return <View>
  <SectionTitle kicker="OJAS ORIGINALS" badge="HIGH LEVEL" title="Exam-level question bank" line="Separate questions for each level, written to the latest NCERT. The level is the difficulty."/>
  <View style={{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:10}}>{LEVEL_TRACKS.map(t=><Pressable key={t.id} accessibilityRole="button" accessibilityLabel={t.title} accessibilityHint={t.line} disabled={disabled} onPress={()=>onOpen('level:'+t.id)} style={({pressed})=>({width:'48.5%',borderRadius:18,overflow:'hidden',opacity:disabled?.5:pressed?.9:1,transform:[{scale:pressed?.985:1}]})}>
   <LinearGradient colors={t.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:14,minHeight:150,justifyContent:'space-between'}}>
    <View>
     <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between'}}><Text style={{fontSize:10,fontWeight:'800',letterSpacing:1,color:'#ffffffcc'}}>{t.tag}</Text><Bars n={t.n}/></View>
     <Text style={{fontSize:17,fontWeight:'800',color:'#fff',marginTop:10,letterSpacing:-.3}}>{t.title}</Text>
     <Text numberOfLines={3} style={{fontSize:11,lineHeight:15,color:'#ffffffe0',marginTop:4}}>{t.line}</Text>
    </View>
    <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',marginTop:10}}>
     <View style={{flexDirection:'row',gap:4}}>{t.subjects.map(k=><View key={k} style={{width:20,height:20,borderRadius:6,backgroundColor:'#ffffff2e',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:10,fontWeight:'900',color:'#fff'}}>{SHORT[k]}</Text></View>)}</View>
     <Text style={{fontSize:16,fontWeight:'800',color:'#fff'}}>›</Text>
    </View>
   </LinearGradient>
  </Pressable>)}</View>
  <View style={{marginTop:12,backgroundColor:'#fff',borderRadius:18,borderWidth:1,borderColor:colors.line,overflow:'hidden'}}>
   <Text style={{fontSize:11,fontWeight:'800',letterSpacing:1,color:colors.muted,paddingHorizontal:14,paddingTop:12,paddingBottom:4}}>FULL EXAM PAPERS</Text>
   {EXAMS.map((e,i)=><Pressable key={e.id} accessibilityRole="button" accessibilityLabel={e.title} accessibilityHint={e.line} disabled={disabled} onPress={()=>onOpen(e.id)} style={({pressed})=>({flexDirection:'row',alignItems:'center',paddingHorizontal:14,paddingVertical:12,borderTopWidth:i?1:0,borderColor:colors.line,backgroundColor:pressed?e.soft:'#fff',opacity:disabled?.5:1})}>
    <View style={{width:46,height:34,borderRadius:10,backgroundColor:e.soft,alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:11,fontWeight:'900',color:e.color}}>{e.code}</Text></View>
    <View style={{flex:1}}><Text style={{fontSize:14,fontWeight:'700',color:colors.ink}}>{e.title}</Text><Text numberOfLines={1} style={{fontSize:11,color:colors.muted,marginTop:2}}>{e.line}</Text></View>
    <Text style={{fontSize:18,color:e.color,marginLeft:8}}>›</Text>
   </Pressable>)}
  </View>
 </View>;
}

export const LevelBank=OjasOriginals;
