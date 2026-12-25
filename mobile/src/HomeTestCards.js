// OJAS_HOME_V5: Home is one section, OJAS ORIGINALS, with five levels.
// Levels 1–4 (PUC, KCET, NEET, JEE Main) have their own new questions.
// Level 5, OJAS Originals, is the existing question bank: NEET papers,
// JEE Main papers, Board & custom and saved patterns.
import React from 'react';
import {View,Text,Pressable} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {colors} from './ui';
const {LEVEL_TRACKS}=require('./levels.cjs');
const SHORT={physics:'P',chemistry:'C',mathematics:'M',biology:'B'};

function Bars({n}){return <View style={{flexDirection:'row',gap:2}}>{[1,2,3,4,5].map(i=><View key={i} style={{width:4,height:4+i*2,borderRadius:2,backgroundColor:i<=n?'#fff':'#ffffff40',alignSelf:'flex-end'}}/>)}</View>;}

function LevelBadge({n}){return <View style={{width:42,height:42,borderRadius:13,backgroundColor:'#ffffff26',alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:8,fontWeight:'800',color:'#ffffffcc',letterSpacing:.5}}>LEVEL</Text><Text style={{fontSize:17,fontWeight:'900',color:'#fff',lineHeight:19}}>{n}</Text></View>;}

const BANK=[
 {id:'neet',title:'NEET papers',line:'Grand · cumulative · custom'},
 {id:'jee',title:'JEE Main papers',line:'PCM practice'},
 {id:'legacy',title:'Board & custom',line:'Chapter & unit tests'},
 {id:'patterns',title:'My patterns',line:'Saved sequences'},
];

export function OjasOriginals({onOpen,onPatterns,patternCount=0,disabled}){
 return <LinearGradient colors={['#1b1440','#2a1f5e','#14324a']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:24,padding:14}}>
  <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',marginBottom:12,paddingHorizontal:2}}>
   <View>
    <Text style={{fontSize:11,fontWeight:'800',letterSpacing:1.3,color:'#f5c98b'}}>OJAS ORIGINALS</Text>
    <Text style={{fontSize:19,fontWeight:'800',color:'#fff',marginTop:2,letterSpacing:-.4}}>Choose a level</Text>
   </View>
   <LinearGradient colors={['#f59e0b','#a855f7']} start={{x:0,y:0}} end={{x:1,y:0}} style={{borderRadius:8,paddingHorizontal:9,paddingVertical:4}}><Text style={{fontSize:9,fontWeight:'900',letterSpacing:.9,color:'#fff'}}>5 LEVELS</Text></LinearGradient>
  </View>
  <View style={{gap:8}}>
   {LEVEL_TRACKS.map(t=><Pressable key={t.id} accessibilityRole="button" accessibilityLabel={t.title} accessibilityHint={t.line} disabled={disabled} onPress={()=>onOpen('level:'+t.id)} style={({pressed})=>({borderRadius:16,overflow:'hidden',opacity:disabled?.5:pressed?.9:1,transform:[{scale:pressed?.99:1}]})}>
    <LinearGradient colors={t.colors} start={{x:0,y:0}} end={{x:1,y:0}} style={{flexDirection:'row',alignItems:'center',paddingHorizontal:12,paddingVertical:10}}>
     <LevelBadge n={t.n}/>
     <View style={{flex:1}}>
      <View style={{flexDirection:'row',alignItems:'center',gap:7}}><Text style={{fontSize:15,fontWeight:'800',color:'#fff'}}>{t.title}</Text><Bars n={t.n}/></View>
      <View style={{flexDirection:'row',alignItems:'center',gap:4,marginTop:4}}>{t.subjects.map(k=><View key={k} style={{width:17,height:17,borderRadius:5,backgroundColor:'#ffffff2e',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:9,fontWeight:'900',color:'#fff'}}>{SHORT[k]}</Text></View>)}{t.classes&&<Text style={{fontSize:10,color:'#ffffffd9',marginLeft:3}}>I PUC · II PUC</Text>}</View>
     </View>
     <Text style={{fontSize:20,fontWeight:'800',color:'#fff',marginLeft:6}}>›</Text>
    </LinearGradient>
   </Pressable>)}
   <LinearGradient colors={['#7a4b05','#b8860b','#d4a017']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:16,padding:12}}>
    <View style={{flexDirection:'row',alignItems:'center'}}>
     <LevelBadge n={5}/>
     <View style={{flex:1}}>
      <View style={{flexDirection:'row',alignItems:'center',gap:7}}><Text style={{fontSize:15,fontWeight:'800',color:'#fff'}}>OJAS Originals</Text><Bars n={5}/></View>
      <View style={{flexDirection:'row',alignItems:'center',gap:4,marginTop:4}}>{['physics','chemistry','mathematics','biology'].map(k=><View key={k} style={{width:17,height:17,borderRadius:5,backgroundColor:'#ffffff2e',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:9,fontWeight:'900',color:'#fff'}}>{SHORT[k]}</Text></View>)}<Text style={{fontSize:10,color:'#fff3d6',marginLeft:3}}>Full question bank</Text></View>
     </View>
    </View>
    <View style={{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:7,marginTop:10}}>{BANK.map(b=><Pressable key={b.id} accessibilityRole="button" accessibilityLabel={b.title} accessibilityHint={b.line} disabled={disabled} onPress={()=>b.id==='patterns'?onPatterns():onOpen(b.id)} style={({pressed})=>({width:'49%',borderRadius:12,paddingHorizontal:11,paddingVertical:9,backgroundColor:pressed?'#ffffff40':'#ffffff26',opacity:disabled?.5:1,flexDirection:'row',alignItems:'center'})}>
     <View style={{flex:1}}><Text numberOfLines={1} style={{fontSize:13,fontWeight:'800',color:'#fff'}}>{b.title}</Text><Text numberOfLines={1} style={{fontSize:10,color:'#fff3d6',marginTop:1}}>{b.id==='patterns'&&patternCount?patternCount+' saved':b.line}</Text></View>
     <Text style={{fontSize:15,fontWeight:'800',color:'#fff'}}>›</Text>
    </Pressable>)}</View>
   </LinearGradient>
  </View>
 </LinearGradient>;
}

export const LevelBank=OjasOriginals;
