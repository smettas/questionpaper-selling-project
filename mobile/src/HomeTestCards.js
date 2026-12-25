// OJAS_HOME_V6: drawn by the user. One box: a 2×2 grid of PUC Level,
// KCET – L2, NEET – L3, JEE – L4 (new questions, uploaded per level), and one
// wide card below, OJAS Originals · High Level, which holds all the existing
// questions (NEET papers, JEE Main papers, Board & custom, saved patterns).
import React,{useState} from 'react';
import {View,Text,Pressable,Modal} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {colors} from './ui';
const {LEVEL_TRACKS}=require('./levels.cjs');
const NAME={puc:'PUC Level',kcet:'KCET Level',neet:'NEET Level',jee:'JEE Level'};
const SHORT={physics:'P',chemistry:'C',mathematics:'M',biology:'B'};

const BANK=[
 {id:'neet',code:'NEET',title:'NEET papers',line:'Grand test, cumulative and custom · PCB',color:'#047857',soft:'#e4f6ee'},
 {id:'jee',code:'JEE',title:'JEE Main papers',line:'PCM practice · 30 to 75 questions',color:'#4338ca',soft:'#e9e8ff'},
 {id:'legacy',code:'PCMB',title:'Board & custom',line:'Chapter tests, unit tests, mixed subjects',color:'#9333ea',soft:'#f4eafa'},
 {id:'patterns',code:'≡',title:'My patterns',line:'Reuse a saved question sequence',color:'#b06a1c',soft:'#fbefdf'},
];

export function OjasOriginals({onOpen,onPatterns,patternCount=0,disabled}){
 const[open,setOpen]=useState(false);
 function pick(id){setOpen(false);if(id==='patterns')onPatterns();else onOpen(id);}
 return <View style={{backgroundColor:'#fff',borderRadius:24,borderWidth:1,borderColor:colors.line,padding:12}}>
  <View style={{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:10}}>
   {LEVEL_TRACKS.map(t=><Pressable key={t.id} accessibilityRole="button" accessibilityLabel={NAME[t.id]} accessibilityHint={t.line} disabled={disabled} onPress={()=>onOpen('level:'+t.id)} style={({pressed})=>({width:'48.3%',borderRadius:20,overflow:'hidden',opacity:disabled?.5:pressed?.88:1,transform:[{scale:pressed?.98:1}]})}>
    <View style={{height:96,padding:13,justifyContent:'space-between',backgroundColor:t.soft,borderRadius:20,borderWidth:1.5,borderColor:t.color+'38'}}>
     <View style={{flexDirection:'row',justifyContent:'space-between',alignItems:'center'}}>
      <View style={{backgroundColor:t.color,borderRadius:8,paddingHorizontal:7,paddingVertical:2}}><Text style={{fontSize:10,fontWeight:'900',color:'#fff'}}>L{t.n}</Text></View>
      <Text style={{fontSize:18,fontWeight:'800',color:t.color}}>›</Text>
     </View>
     <View>
      <Text numberOfLines={1} adjustsFontSizeToFit style={{fontSize:18,fontWeight:'900',color:t.color,letterSpacing:-.3}}>{NAME[t.id]}</Text>
      <Text numberOfLines={1} style={{fontSize:10,color:'#5b6577',marginTop:2}}>{t.subjects.map(k=>SHORT[k]).join(' · ')}{t.classes?'  ·  I & II PUC':''}</Text>
     </View>
    </View>
   </Pressable>)}
  </View>
  <Pressable accessibilityRole="button" accessibilityLabel="OJAS Originals High Level" accessibilityHint="All existing questions: NEET, JEE, Board and custom papers" disabled={disabled} onPress={()=>setOpen(true)} style={({pressed})=>({marginTop:10,borderRadius:20,overflow:'hidden',opacity:disabled?.5:pressed?.9:1,transform:[{scale:pressed?.99:1}]})}>
   <LinearGradient colors={['#fff6e3','#f6efff']} start={{x:0,y:0}} end={{x:1,y:1}} style={{paddingVertical:20,paddingHorizontal:16,alignItems:'center',borderRadius:20,borderWidth:1.5,borderColor:'#ead9b8'}}>
    <Text style={{fontSize:22,fontWeight:'900',color:'#3b2a86',letterSpacing:-.4}}>OJAS Originals</Text>
    <LinearGradient colors={['#f59e0b','#a855f7']} start={{x:0,y:0}} end={{x:1,y:0}} style={{borderRadius:9,paddingHorizontal:12,paddingVertical:4,marginTop:6}}><Text style={{fontSize:12,fontWeight:'900',letterSpacing:1,color:'#fff'}}>HIGH LEVEL</Text></LinearGradient>
    <Text style={{fontSize:11,color:'#6b5a3a',marginTop:8}}>All existing questions · NEET · JEE · Board & custom  ›</Text>
   </LinearGradient>
  </Pressable>
  <Modal visible={open} transparent animationType="slide" onRequestClose={()=>setOpen(false)}>
   <View style={{flex:1,backgroundColor:'#13243c66',justifyContent:'flex-end'}}>
    <Pressable style={{flex:1}} accessibilityLabel="Close" onPress={()=>setOpen(false)}/>
    <View style={{backgroundColor:'#fff',borderTopLeftRadius:26,borderTopRightRadius:26,padding:18,paddingBottom:28}}>
     <View style={{height:4,width:38,borderRadius:2,backgroundColor:'#dce2eb',alignSelf:'center',marginBottom:14}}/>
     <Text style={{fontSize:20,fontWeight:'900',color:colors.ink}}>OJAS Originals · High Level</Text>
     <Text style={{fontSize:12,color:colors.muted,marginTop:2,marginBottom:10}}>Choose the paper you want to make.</Text>
     {BANK.map(b=><Pressable key={b.id} accessibilityRole="button" accessibilityLabel={b.title} accessibilityHint={b.line} onPress={()=>pick(b.id)} style={({pressed})=>({flexDirection:'row',alignItems:'center',padding:12,borderRadius:16,marginTop:8,borderWidth:1,borderColor:colors.line,backgroundColor:pressed?b.soft:'#fff'})}>
      <View style={{width:48,height:40,borderRadius:12,backgroundColor:b.soft,alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:b.code.length>3?10:13,fontWeight:'900',color:b.color}}>{b.code}</Text></View>
      <View style={{flex:1}}><Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>{b.title}</Text><Text numberOfLines={1} style={{fontSize:11,color:colors.muted,marginTop:1}}>{b.id==='patterns'&&patternCount?patternCount+' saved':b.line}</Text></View>
      <Text style={{fontSize:18,color:b.color}}>›</Text>
     </Pressable>)}
    </View>
   </View>
  </Modal>
 </View>;
}

export const LevelBank=OjasOriginals;
