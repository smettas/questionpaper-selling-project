// Promotion carousel (academy programmes, StudentStore) + enquiry sheet. Content comes from the admin.
import React,{useEffect,useRef,useState} from 'react';
import {View,Text,ScrollView,Modal,Pressable,Linking,useWindowDimensions} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {api} from '../api';
import {Badge,Tap,Shine,Float,useKeyboardOverlap,T,C} from './motion';
import {Input,BigButton} from './Welcome';

export function PromoCarousel({items,phone,title,auto=true}){
 const{width}=useWindowDimensions();const w=width-44;const ref=useRef(null),[index,setIndex]=useState(0),[enquiry,setEnquiry]=useState(null),touching=useRef(false);
 useEffect(()=>{if(!auto||items.length<2)return;const id=setInterval(()=>{if(touching.current)return;setIndex(i=>{const n=(i+1)%items.length;ref.current?.scrollTo({x:n*(w+12),animated:true});return n;});},4200);return()=>clearInterval(id);},[items.length,w]);
 if(!items.length)return null;
 return <View style={{marginBottom:18}}>
  {!!title&&<Text style={{fontSize:17,fontWeight:'900',color:C.ink,marginBottom:10}}>{title}</Text>}
  <ScrollView ref={ref} horizontal showsHorizontalScrollIndicator={false} snapToInterval={w+12} decelerationRate="fast" onTouchStart={()=>{touching.current=true;}} onTouchEnd={()=>{setTimeout(()=>{touching.current=false;},3000);}} onMomentumScrollEnd={e=>setIndex(Math.round(e.nativeEvent.contentOffset.x/(w+12)))} contentContainerStyle={{gap:12}}>
   {items.map(p=>{const colors=T[p.theme]||T.violet;return <Tap key={p.id} label={p.title} onPress={()=>p.link?Linking.openURL(p.link).catch(()=>{}):setEnquiry(p)} scale={.98}><View style={{width:w,borderRadius:26,overflow:'hidden',elevation:6,shadowColor:colors[0],shadowOpacity:.35,shadowRadius:14,shadowOffset:{width:0,height:8}}}><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18,minHeight:178}}>
    <Float style={{position:'absolute',right:-26,top:-26}} range={10}><View style={{width:130,height:130,borderRadius:65,backgroundColor:'#ffffff1f'}}/></Float>
    <Float style={{position:'absolute',right:40,bottom:-30}} range={8} delay={500}><View style={{width:80,height:80,borderRadius:24,backgroundColor:'#ffffff14',transform:[{rotate:'20deg'}]}}/></Float>
    <View style={{flexDirection:'row',alignItems:'center',gap:8}}>{!!p.badge&&<Badge text={p.badge} glow bg="#ffffff" color={colors[0]}/>}<Text style={{color:'#ffffffd0',fontSize:10,fontWeight:'900',letterSpacing:1}}>{p.kind==='store'?'OJAS STUDENTSTORE':p.kind==='academy'?'OJAS ACADEMY':'NEWS'}</Text></View>
    <Text style={{color:'#fff',fontSize:22,fontWeight:'900',marginTop:10}}>{p.title}</Text>{!!p.subtitle&&<Text style={{color:'#ffffffe0',fontSize:13,marginTop:3}}>{p.subtitle}</Text>}
    <View style={{flexDirection:'row',flexWrap:'wrap',gap:6,marginTop:10}}>{p.points.map(x=><View key={x} style={{backgroundColor:'#ffffff26',borderRadius:10,paddingHorizontal:9,paddingVertical:4}}><Text style={{color:'#fff',fontSize:11,fontWeight:'700'}}>✓ {x}</Text></View>)}</View>
    <View style={{alignSelf:'flex-start',marginTop:14,backgroundColor:'#fff',borderRadius:14,paddingHorizontal:16,paddingVertical:9}}><Text style={{color:colors[0],fontWeight:'900'}}>{p.cta||'Enquire now'} →</Text></View>
   </LinearGradient><Shine width={w}/></View></Tap>;})}
  </ScrollView>
  {items.length>1&&<View style={{flexDirection:'row',justifyContent:'center',gap:6,marginTop:10}}>{items.map((p,i)=><View key={p.id} style={{height:6,width:i===index?22:6,borderRadius:3,backgroundColor:i===index?C.purple:'#d6d3ea'}}/>)}</View>}
  <Enquiry promo={enquiry} phone={phone} onClose={()=>setEnquiry(null)}/>
 </View>;
}

function Enquiry({promo,phone,onClose}){
 const[value,setValue]=useState(phone||''),[note,setNote]=useState(''),[busy,setBusy]=useState(false),[done,setDone]=useState(''),[error,setError]=useState('');
 useEffect(()=>{if(promo){setValue(phone||'');setNote('');setDone('');setError('');}},[promo]);
 async function send(){setBusy(true);setError('');try{const r=await api('student-enquire',{data:{promo:promo.id,phone:value,message:note}});setDone(r.message);}catch(e){setError(e.message);}finally{setBusy(false);}}
 const colors=T[promo?.theme]||T.violet;const root=useRef(null);const over=useKeyboardOverlap(root);
 return <Modal visible={!!promo} transparent animationType="slide" statusBarTranslucent onRequestClose={onClose}><View ref={root} collapsable={false} style={{flex:1,backgroundColor:'#0b0a2266',justifyContent:'flex-end'}}><Pressable style={{flex:1}} onPress={onClose}/><View style={{backgroundColor:'#fff',borderTopLeftRadius:28,borderTopRightRadius:28,padding:20,paddingBottom:20+over}}>
  <View style={{width:40,height:4,borderRadius:2,backgroundColor:'#dcdff0',alignSelf:'center',marginBottom:14}}/>
  {done?<View style={{alignItems:'center',paddingVertical:20}}><Text style={{fontSize:54}}>🎉</Text><Text style={{fontSize:20,fontWeight:'900',color:C.ink,marginTop:8}}>Request received</Text><Text style={{color:C.muted,textAlign:'center',marginTop:6}}>{done}</Text><View style={{height:18}}/><Tap label="Close" onPress={onClose}><View style={{paddingHorizontal:30,paddingVertical:12,borderRadius:14,backgroundColor:C.soft}}><Text style={{fontWeight:'900',color:C.purple}}>Close</Text></View></Tap></View>:<>
  <Text style={{fontSize:12,fontWeight:'900',color:colors[0],letterSpacing:1}}>ENQUIRE</Text><Text style={{fontSize:21,fontWeight:'900',color:C.ink,marginTop:2}}>{promo?.title}</Text><Text style={{color:C.muted,marginTop:4,marginBottom:14}}>Leave your number and our team will call you with details.</Text>
  <Input label="Mobile number" icon="📱" value={value} onChange={setValue} keyboardType="phone-pad" placeholder="10-digit number"/>
  <Input label="Message (optional)" icon="💬" value={note} onChange={setNote} placeholder="e.g. batch timings, fees"/>
  {!!error&&<Text style={{color:C.red,marginBottom:10}}>{error}</Text>}
  <BigButton title="Request a call back" onPress={send} busy={busy} disabled={value.replace(/\D/g,'').length<10} colors={colors}/>
  </>}
 </View></View></Modal>;
}
