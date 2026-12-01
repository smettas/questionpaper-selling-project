import React,{useEffect,useState} from 'react';
import {AppState,View,Text,Modal,Alert} from 'react-native';
import {api} from './api';
import {Button,styles,colors} from './ui';
import {NativeInternalStudio} from './NativeInternalStudio';
export function InternalStudioCard(){
 const [role,setRole]=useState(null),[open,setOpen]=useState(false);
 useEffect(()=>{let active=true;let generation=0;
  const refresh=()=>{const current=++generation;api('internal-access').then(r=>{if(active&&current===generation){const next=r.enabled&&['admin','faculty'].includes(r.role)?r.role:null;setRole(next);if(!next)setOpen(false);}}).catch(()=>{if(active&&current===generation){setRole(null);setOpen(false);}});};
  refresh();const sub=AppState.addEventListener('change',state=>{if(state==='active')refresh();});
  return()=>{active=false;sub.remove();};
 },[]);
 if(!role)return null;
 return <View style={[styles.card,{borderColor:'#b5d9ce',backgroundColor:'#eef8f5'}]}>
  <Text style={[styles.title,{color:colors.teal}]}>OJAS ONE Internal Paper Studio</Text>
  <Text style={styles.muted}>{role==='admin'?'Manage requests, review and generate papers.':'Prepare and submit your assigned papers.'} Your current app session is used.</Text>
  <Button primary title={role==='admin'?'Open admin paper management':'Open assigned papers'} onPress={()=>setOpen(true)}/>
  <Modal visible={open} animationType="slide" onRequestClose={()=>Alert.alert('Close Internal Studio?','Unsaved changes will be lost.',[{text:'Stay',style:'cancel'},{text:'Close',style:'destructive',onPress:()=>setOpen(false)}])}>{open&&<NativeInternalStudio onClose={()=>setOpen(false)}/>}</Modal>
 </View>;
}
