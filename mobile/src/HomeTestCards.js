// OJAS_HOME_V2: start a paper in one tap; exam patterns as compact tiles.
import React from 'react';
import {View,Text,Pressable} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {colors} from './ui';

// The main way in: most teachers want "a paper from what I taught", now.
export function HomeStart({onBuilder,disabled}){
 return <LinearGradient colors={['#3f2fb4','#5b46d6','#2a6f9b']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:18,marginBottom:16}}>
  <Text style={{fontSize:10,fontWeight:'800',letterSpacing:1.2,color:'#cfc8ff'}}>CREATE A PAPER</Text>
  <Text style={{fontSize:22,fontWeight:'800',color:'#fff',marginTop:6,letterSpacing:-.4}}>From the chapters you taught</Text>
  <Text style={{fontSize:13,color:'#e2defd',lineHeight:19,marginTop:6}}>Choose formats and difficulty with exact counts. Ready to print in about a minute.</Text>
  <Pressable accessibilityRole="button" accessibilityLabel="Start a new paper" disabled={disabled} onPress={()=>onBuilder('covered')} style={({pressed})=>({marginTop:14,height:48,borderRadius:13,backgroundColor:pressed?'#ece9ff':'#fff',alignItems:'center',justifyContent:'center',opacity:disabled?.5:1})}><Text style={{fontSize:15,fontWeight:'800',color:'#3f2fb4'}}>Start a new paper  →</Text></Pressable>
  <View style={{flexDirection:'row',gap:8,marginTop:8}}>
   {[['browse','Pick questions myself'],['legacy','More test types']].map(([id,label])=><Pressable key={id} accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={()=>onBuilder(id)} style={({pressed})=>({flex:1,height:42,borderRadius:12,backgroundColor:pressed?'#ffffff33':'#ffffff1f',alignItems:'center',justifyContent:'center'})}><Text style={{fontSize:12,fontWeight:'700',color:'#fff'}}>{label}</Text></Pressable>)}
  </View>
 </LinearGradient>;
}

function Tile({item,disabled,onPress}){
 return <Pressable accessibilityRole="button" accessibilityLabel={item.title} accessibilityHint={item.description} disabled={disabled} onPress={onPress} style={({pressed})=>({width:'48.5%',minHeight:118,backgroundColor:pressed?item.soft:'#fff',borderRadius:18,borderWidth:1,borderColor:pressed?item.color:'#e3e9ef',padding:14,opacity:disabled?.5:1})}>
  <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between'}}><View style={{paddingHorizontal:9,height:30,minWidth:30,borderRadius:9,backgroundColor:item.soft,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:12,fontWeight:'800',color:item.color}}>{item.code}</Text></View><Text style={{fontSize:18,color:item.color}}>›</Text></View>
  <Text style={{fontSize:15,fontWeight:'800',color:colors.ink,marginTop:10}}>{item.title}</Text>
  <Text numberOfLines={2} style={{fontSize:11,lineHeight:16,color:colors.muted,marginTop:3}}>{item.description}</Text>
 </Pressable>;
}

const {LEVEL_TRACKS}=require('./levels.cjs');
// The High level question bank: four exam levels, each a separate section.
export function LevelBank({onOpen,disabled}){
 return <View style={{marginTop:22}}>
  <Text style={{fontSize:11,fontWeight:'800',letterSpacing:1,color:colors.muted}}>HIGH LEVEL QUESTION BANK</Text>
  <Text style={{fontSize:12,color:colors.muted,marginTop:4,marginBottom:10}}>Separate questions for each exam level · latest NCERT</Text>
  <View style={{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:10}}>{LEVEL_TRACKS.map(t=><Pressable key={t.id} accessibilityRole="button" accessibilityLabel={t.title} accessibilityHint={t.line} disabled={disabled} onPress={()=>onOpen('level:'+t.id)} style={({pressed})=>({width:'48.5%',borderRadius:18,overflow:'hidden',opacity:disabled?.5:pressed?.88:1,transform:[{scale:pressed?.985:1}]})}>
   <LinearGradient colors={t.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:14,minHeight:142}}>
    <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between'}}><Text style={{fontSize:10,fontWeight:'800',letterSpacing:1,color:'#ffffffcc'}}>{t.tag}</Text><View style={{flexDirection:'row',gap:3}}>{[1,2,3,4].map(i=><View key={i} style={{width:6,height:6+i*3,borderRadius:2,backgroundColor:i<=t.n?'#fff':'#ffffff44',alignSelf:'flex-end'}}/>)}</View></View>
    <Text style={{fontSize:17,fontWeight:'800',color:'#fff',marginTop:10,letterSpacing:-.3}}>{t.title}</Text>
    <Text numberOfLines={3} style={{fontSize:11,lineHeight:15,color:'#ffffffe0',marginTop:4}}>{t.line}</Text>
   </LinearGradient>
  </Pressable>)}</View>
 </View>;
}

export function HomeTestCards({onChoose,onPatterns,patternCount=0,disabled=false}){
 const cards=[
 {id:'neet',code:'NEET',title:'NEET papers',description:'Grand, cumulative and custom · PCB',color:'#087e67',soft:'#e0f5eb'},
 {id:'jee',code:'JEE',title:'JEE papers',description:'PCM practice · 30 to 75 questions',color:'#4338ca',soft:'#e9e8ff'},
 {id:'legacy',code:'PCMB',title:'Board & custom',description:'PCB / PCMB tests and mixed subjects',color:'#80569a',soft:'#f4eafa'},
 {id:'patterns',code:patternCount?String(patternCount):'+',title:'My patterns',description:patternCount?'Reuse your saved question order':'Save a sequence you use often',color:'#b06a1c',soft:'#fbefdf'}];
 return <View>
  <Text style={{fontSize:11,fontWeight:'800',letterSpacing:1,color:colors.muted,marginBottom:10}}>EXAM PATTERNS</Text>
  <View style={{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:10}}>{cards.map(item=><Tile key={item.id} item={item} disabled={disabled} onPress={()=>item.id==='patterns'?onPatterns():onChoose(item.id)}/>)}</View>
 </View>;
}
