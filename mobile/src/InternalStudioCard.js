import React,{useEffect,useRef,useState} from 'react';
import {AppState,View,Text,Modal,Alert,Pressable} from 'react-native';
import {api} from './api';
import {colors} from './ui';
import {NativeInternalStudio} from './NativeInternalStudio';
export function InternalStudioCard(){
 const [role,setRole]=useState(null),[open,setOpen]=useState(false);const studioBack=useRef(null);
 useEffect(()=>{let active=true;let generation=0;
  const refresh=()=>{const current=++generation;api('internal-access').then(r=>{if(active&&current===generation){const next=r.enabled&&['admin','faculty'].includes(r.role)?r.role:null;setRole(next);if(!next)setOpen(false);}}).catch(()=>{if(active&&current===generation){setRole(null);setOpen(false);}});};
  refresh();const sub=AppState.addEventListener('change',state=>{if(state==='active')refresh();});
  return()=>{active=false;sub.remove();};
 },[]);
 if(!role)return null;
 // Shown on Home only to OJAS ONE faculty and admins.
 return <View style={{marginTop:14,backgroundColor:'#eef8f5',borderRadius:20,padding:16,borderWidth:1,borderColor:'#b5d9ce'}}>
  <View style={{flexDirection:'row',alignItems:'center'}}>
   <View style={{width:42,height:42,borderRadius:13,backgroundColor:'#d3ede5',alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:13,fontWeight:'900',color:'#147f7b'}}>O1</Text></View>
   <View style={{flex:1}}><Text style={{fontSize:10,fontWeight:'800',letterSpacing:1.1,color:'#147f7b'}}>OJAS ONE · {role==='admin'?'ADMIN':'FACULTY'} ACCESS</Text><Text style={{fontSize:16,fontWeight:'800',color:'#17243b',marginTop:2}}>Internal Paper Studio</Text></View>
  </View>
  <Text style={{fontSize:12,lineHeight:18,color:'#4a5b66',marginTop:8}}>{role==='admin'?'Manage requests, review and generate papers.':'Prepare and submit your assigned papers.'} Uses this app session.</Text>
  <Pressable accessibilityRole="button" accessibilityLabel={role==='admin'?'Open admin paper management':'Open assigned papers'} onPress={()=>setOpen(true)} style={({pressed})=>({marginTop:12,height:46,borderRadius:13,backgroundColor:pressed?'#0f6b67':'#147f7b',alignItems:'center',justifyContent:'center'})}><Text style={{fontSize:14,fontWeight:'800',color:'#fff'}}>{role==='admin'?'Open admin paper management':'Open assigned papers'}  →</Text></Pressable>
  <Modal visible={open} animationType="slide" onRequestClose={()=>studioBack.current?.()||Alert.alert('Close Internal Studio?','Unsaved changes will be lost.',[{text:'Stay',style:'cancel'},{text:'Close',style:'destructive',onPress:()=>setOpen(false)}])}>{open&&<NativeInternalStudio backRef={studioBack} onClose={()=>setOpen(false)}/>}</Modal>
 </View>;
}
