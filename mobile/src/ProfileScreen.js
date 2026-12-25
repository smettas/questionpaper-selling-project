// OJAS_PROFILE_V1: who is signed in, what they have made, paper defaults,
// shortcuts and sign out.
import React,{useEffect,useState} from 'react';
import {View,Text,Pressable,Alert} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {Button,Field,styles,colors} from './ui';
const card={backgroundColor:'#fff',borderRadius:18,borderWidth:1,borderColor:colors.line,padding:16,marginBottom:12};
let VERSION='';try{VERSION=require('../app.json').expo.version||'';}catch{}

function Row({icon,title,line,onPress,color=colors.purple,soft=colors.soft,last}){
 return <Pressable accessibilityRole="button" accessibilityLabel={title} accessibilityHint={line} onPress={onPress} style={({pressed})=>({flexDirection:'row',alignItems:'center',paddingVertical:12,borderBottomWidth:last?0:1,borderColor:colors.line,backgroundColor:pressed?'#f7f8fb':'transparent'})}>
  <View style={{width:38,height:38,borderRadius:12,backgroundColor:soft,alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:15,fontWeight:'900',color}}>{icon}</Text></View>
  <View style={{flex:1}}><Text style={{fontSize:14,fontWeight:'700',color:colors.ink}}>{title}</Text>{!!line&&<Text numberOfLines={1} style={{fontSize:11,color:colors.muted,marginTop:1}}>{line}</Text>}</View>
  <Text style={{fontSize:18,color:'#b4bdcb'}}>›</Text>
 </Pressable>;
}

export function ProfileScreen({name,dash,files=0,patterns=0,busy,onGo,onPatterns,onSaveAcademy,onLogout}){
 const a=dash?.account||{},t=dash?.totals;
 const[academy,setAcademy]=useState(a.academy||''),[saved,setSaved]=useState(false);
 useEffect(()=>{setAcademy(a.academy||'');},[a.academy]);
 const joined=a.joined?new Date(a.joined).toLocaleDateString(undefined,{month:'long',year:'numeric'}):'';
 const balance=dash?.wallets?.[0]?.balance;
 const initials=(name||'?').split(/\s+/).filter(Boolean).slice(0,2).map(w=>w[0].toUpperCase()).join('');
 async function save(){setSaved(false);await onSaveAcademy(academy.trim());setSaved(true);}
 return <>
  <LinearGradient colors={['#3f2fb4','#5b46d6','#2a6f9b']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:18,marginBottom:12}}>
   <View style={{flexDirection:'row',alignItems:'center'}}>
    <View style={{width:62,height:62,borderRadius:31,backgroundColor:'#ffffff26',borderWidth:2,borderColor:'#ffffff66',alignItems:'center',justifyContent:'center',marginRight:14}}><Text style={{fontSize:22,fontWeight:'800',color:'#fff'}}>{initials}</Text></View>
    <View style={{flex:1}}>
     <Text numberOfLines={1} style={{fontSize:20,fontWeight:'800',color:'#fff',letterSpacing:-.3}}>{name}</Text>
     {!!a.username&&<Text numberOfLines={1} style={{fontSize:12,color:'#e2defd',marginTop:2}}>@{a.username}{a.email?' · '+a.email:''}</Text>}
     {!!(a.academy||a.institution)&&<Text numberOfLines={1} style={{fontSize:12,color:'#e2defd',marginTop:1}}>{a.institution||a.academy}</Text>}
    </View>
   </View>
   <View style={{flexDirection:'row',marginTop:16,backgroundColor:'#ffffff1a',borderRadius:14,paddingVertical:10}}>
    {[[t?.papers,'papers made'],[t?.questions,'questions set'],[balance,'credits']].map(([v,l],i)=><View key={l} style={{flex:1,alignItems:'center',borderLeftWidth:i?1:0,borderColor:'#ffffff2e'}}><Text style={{fontSize:20,fontWeight:'800',color:'#fff'}}>{v==null?'—':Number(v).toLocaleString()}</Text><Text style={{fontSize:10,color:'#e2defd',marginTop:1}}>{l}</Text></View>)}
   </View>
   {!!joined&&<Text style={{fontSize:11,color:'#cfc8ff',marginTop:10,textAlign:'center'}}>Member since {joined}{t?' · '+t.this_month+' paper'+(t.this_month===1?'':'s')+' this month':''}</Text>}
  </LinearGradient>

  <View style={{flexDirection:'row',gap:10,marginBottom:12}}>
   {[['papers','▤','My Papers',(t?.papers??'—')+' papers · open, share, print',colors.purple,colors.soft],['wallet','₹','Wallet',(balance??'—')+' credits · add credits',colors.teal,'#e3f3ee']].map(([k,icon,title,line,color,soft])=><Pressable key={k} accessibilityRole="button" accessibilityLabel={title} accessibilityHint={line} onPress={()=>onGo(k)} style={({pressed})=>({flex:1,backgroundColor:pressed?soft:'#fff',borderRadius:18,borderWidth:1,borderColor:colors.line,padding:14})}>
    <View style={{width:40,height:40,borderRadius:12,backgroundColor:soft,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:17,fontWeight:'900',color}}>{icon}</Text></View>
    <Text style={{fontSize:16,fontWeight:'800',color:colors.ink,marginTop:10}}>{title}</Text>
    <Text numberOfLines={2} style={{fontSize:11,color:colors.muted,marginTop:2}}>{line}</Text>
   </Pressable>)}
  </View>

  <View style={card}>
   <Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>Paper defaults</Text>
   <Text style={[styles.muted,{marginTop:2}]}>Printed at the top of every new paper. You can still change it on each paper.</Text>
   <Field label="School or academy name" placeholder="e.g. OJAS Academy, Mysuru" value={academy} maxLength={150} onChange={v=>{setAcademy(v);setSaved(false);}}/>
   <View style={{flexDirection:'row',alignItems:'center',gap:10,marginTop:12}}><Button compact primary title="Save" loading={busy} disabled={academy.trim()===(a.academy||'')} onPress={save}/>{saved&&<Text style={{fontSize:12,color:colors.teal,fontWeight:'700'}}>Saved ✓</Text>}</View>
  </View>

  <View style={[card,{paddingVertical:4}]}>
   <Row icon="≡" title="Saved patterns" line={patterns?patterns+' saved':'Save a question sequence you reuse'} color="#b06a1c" soft="#fbefdf" onPress={onPatterns}/>
   <Row icon="★" title="Practice" line="Test yourself and earn credits" color="#be185d" soft="#fce7f3" onPress={()=>onGo('practice')}/>
   <Row icon="↓" title="Files on this phone" line={files+' saved file'+(files===1?'':'s')+' · work offline'} color="#1d4ed8" soft="#e8effd" last onPress={()=>onGo('papers')}/>
  </View>

  <View style={card}>
   <Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>Good to know</Text>
   {['Credits are charged only when your paper files are ready.','Downloading a paper again is always free.','Use Save copy in My Papers before you uninstall the app.'].map(x=><View key={x} style={{flexDirection:'row',marginTop:8}}><Text style={{color:colors.teal,marginRight:8}}>✓</Text><Text style={{flex:1,fontSize:12,lineHeight:18,color:'#4a5570'}}>{x}</Text></View>)}
  </View>

  <Pressable accessibilityRole="button" accessibilityLabel="Sign out" disabled={busy} onPress={()=>Alert.alert('Sign out?','Your papers stay saved in your account.',[{text:'Cancel',style:'cancel'},{text:'Sign out',style:'destructive',onPress:onLogout}])} style={({pressed})=>({height:50,borderRadius:14,borderWidth:1,borderColor:'#f1cdd4',backgroundColor:pressed?'#fde8ec':'#fff',alignItems:'center',justifyContent:'center'})}><Text style={{fontSize:14,fontWeight:'800',color:colors.danger}}>Sign out</Text></Pressable>
  <Text style={[styles.muted,{fontSize:11,textAlign:'center',marginTop:12}]}>OJAS ONE Question Builder{VERSION?' · version '+VERSION:''}</Text>
 </>;
}
