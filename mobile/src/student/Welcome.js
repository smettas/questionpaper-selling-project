// First screen: choose Teacher or Student, then sign in (small "Create account" below).
import React,{useEffect,useRef,useState} from 'react';
import {View,Text,TextInput,ScrollView,BackHandler,Image,Pressable} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {StatusBar} from 'expo-status-bar';
import {LinearGradient} from 'expo-linear-gradient';
import {login,registerStudent} from '../api';
import {FacultyRegister} from '../FacultyHub';
import {FadeUp,Float,Tap,Badge,Shine,KeyboardScroll,useFocusReveal,T,C} from './motion';
import {Icon} from './kit';

const ROLES={
 teacher:{title:'Teacher',emoji:'👩‍🏫',line:'Build question papers in minutes',points:['PUC · KCET · NEET · JEE papers','OJAS Originals bank','PDF & Word with answer keys'],colors:T.violet},
 student:{title:'Student',emoji:'🎓',line:'Practise, test and track your rank',points:['Thousands of ready-made test series','Live grand tests with ranks','Smart analysis of weak points'],colors:T.teal},
};

function Backdrop({colors=T.night}){return <><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{position:'absolute',top:0,left:0,right:0,bottom:0}}/><Float style={{position:'absolute',top:70,right:-40}} range={14}><View style={{width:180,height:180,borderRadius:90,backgroundColor:'#ffffff10'}}/></Float><Float style={{position:'absolute',top:260,left:-60}} range={10} duration={3200}><View style={{width:150,height:150,borderRadius:75,backgroundColor:'#7c5cf033'}}/></Float><Float style={{position:'absolute',bottom:60,right:30}} range={12} duration={2800} delay={600}><View style={{width:90,height:90,borderRadius:28,backgroundColor:'#22c3c326',transform:[{rotate:'24deg'}]}}/></Float></>;}

export function RoleWelcome({onPick,onOffline}){
 return <View style={{flex:1}}><StatusBar style="light"/><Backdrop/><SafeAreaView style={{flex:1}}><ScrollView contentContainerStyle={{flexGrow:1,padding:22,justifyContent:'center'}}>
  <FadeUp><View style={{alignItems:'center',marginBottom:26}}><View style={{width:76,height:76,borderRadius:24,backgroundColor:'#fff',alignItems:'center',justifyContent:'center',overflow:'hidden'}}><Image source={require('../../assets/icon.png')} style={{width:66,height:66}} resizeMode="contain"/></View><Text style={{color:'#fff',fontSize:28,fontWeight:'900',marginTop:14,letterSpacing:-.6}}>OJAS ONE</Text><Text style={{color:'#cfc8ff',fontSize:14,marginTop:4}}>Question Builder · Test Series</Text></View></FadeUp>
  <FadeUp delay={120}><Text style={{color:'#fff',fontSize:20,fontWeight:'800',marginBottom:4}}>Who are you?</Text><Text style={{color:'#bdb6e8',fontSize:13,marginBottom:16}}>Choose your dashboard to continue</Text></FadeUp>
  {Object.entries(ROLES).map(([id,r],i)=><FadeUp key={id} delay={240+i*140}><Tap label={'Continue as '+r.title} onPress={()=>onPick(id)} style={{marginBottom:16}}><View style={{borderRadius:26,overflow:'hidden',elevation:8,shadowColor:'#000',shadowOpacity:.3,shadowRadius:18,shadowOffset:{width:0,height:10}}}><LinearGradient colors={r.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:20}}>
   <View style={{flexDirection:'row',alignItems:'center'}}><View style={{width:58,height:58,borderRadius:18,backgroundColor:'#ffffff26',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:30}}>{r.emoji}</Text></View><View style={{flex:1,marginLeft:14}}><Text style={{color:'#fff',fontSize:22,fontWeight:'900'}}>{r.title}</Text><Text style={{color:'#ffffffd9',fontSize:13,marginTop:2}}>{r.line}</Text></View><View style={{width:38,height:38,borderRadius:19,backgroundColor:'#fff',alignItems:'center',justifyContent:'center'}}><Icon name="arrow-forward" size={20} color={r.colors[0]}/></View></View>
   <View style={{marginTop:14,gap:6}}>{r.points.map(p=><View key={p} style={{flexDirection:'row',alignItems:'center'}}><Icon name="checkmark-circle" size={16} color="#fff" style={{marginRight:8}}/><Text style={{color:'#ffffffe8',fontSize:13}}>{p}</Text></View>)}</View>
  </LinearGradient><Shine/></View></Tap></FadeUp>)}
  <FadeUp delay={560}><Pressable onPress={onOffline} style={{alignSelf:'center',padding:12}}><Text style={{color:'#bdb6e8',fontSize:12}}>Open saved papers offline</Text></Pressable></FadeUp>
 </ScrollView></SafeAreaView></View>;
}

export function Input({label,value,onChange,secure,icon,...rest}){const[focus,setFocus]=useState(false),[show,setShow]=useState(false);const box=useRef(null),reveal=useFocusReveal();return <View ref={box} collapsable={false} style={{marginBottom:12}}><Text style={{fontSize:12,fontWeight:'700',color:'#4a5372',marginBottom:6}}>{label}</Text><View style={{flexDirection:'row',alignItems:'center',borderWidth:1.5,borderColor:focus?C.purple:C.line,backgroundColor:focus?'#fff':'#f8f8fc',borderRadius:14,paddingHorizontal:12}}>{!!icon&&(/^[a-z-]+$/.test(icon)?<Icon name={icon} size={18} color={focus?C.purple:'#8b90a8'} style={{marginRight:8}}/>:<Text style={{fontSize:15,marginRight:8}}>{icon}</Text>)}<TextInput {...rest} value={value} onChangeText={onChange} secureTextEntry={secure&&!show} onFocus={()=>{setFocus(true);reveal?.(box.current);}} onBlur={()=>setFocus(false)} placeholderTextColor="#a3a9bf" style={{flex:1,minHeight:48,fontSize:15,color:C.ink}}/>{secure&&<Pressable onPress={()=>setShow(!show)} accessibilityLabel={show?'Hide password':'Show password'} style={{padding:8}}><Text style={{fontSize:12,fontWeight:'700',color:C.purple}}>{show?'Hide':'Show'}</Text></Pressable>}</View></View>;}

export function BigButton({title,onPress,busy,disabled,colors=T.violet}){return <Tap label={title} onPress={onPress} disabled={disabled||busy}><View style={{borderRadius:16,overflow:'hidden'}}><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:0}} style={{minHeight:54,alignItems:'center',justifyContent:'center'}}><Text style={{color:'#fff',fontSize:16,fontWeight:'900'}}>{busy?'Please wait…':title}</Text></LinearGradient><Shine/></View></Tap>;}

function Shell({role,children,onBack}){const r=ROLES[role];useEffect(()=>{const s=BackHandler.addEventListener('hardwareBackPress',()=>{onBack();return true;});return()=>s.remove();},[onBack]);return <View style={{flex:1,backgroundColor:C.bg}}><StatusBar style="light"/><LinearGradient colors={r.colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{position:'absolute',top:0,left:0,right:0,height:270,borderBottomLeftRadius:36,borderBottomRightRadius:36}}/><Float style={{position:'absolute',top:40,right:-30}}><View style={{width:140,height:140,borderRadius:70,backgroundColor:'#ffffff14'}}/></Float><SafeAreaView style={{flex:1}}><KeyboardScroll contentContainerStyle={{padding:20,paddingBottom:40}}>
 <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Back" style={{flexDirection:'row',alignItems:'center',alignSelf:'flex-start',paddingVertical:8,paddingRight:14}}><Text style={{color:'#fff',fontSize:15,fontWeight:'800'}}>‹  Change role</Text></Pressable>
 <FadeUp><View style={{flexDirection:'row',alignItems:'center',marginTop:8,marginBottom:20}}><View style={{width:54,height:54,borderRadius:18,backgroundColor:'#ffffff2b',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:28}}>{r.emoji}</Text></View><View style={{marginLeft:14}}><Badge text={r.title.toUpperCase()+' DASHBOARD'}/><Text style={{color:'#fff',fontSize:24,fontWeight:'900',marginTop:6}}>{r.line}</Text></View></View></FadeUp>
 {children}</KeyboardScroll></SafeAreaView></View>;}

const card={backgroundColor:'#fff',borderRadius:24,padding:20,elevation:5,shadowColor:'#1b1446',shadowOpacity:.12,shadowRadius:20,shadowOffset:{width:0,height:10}};

export function RoleSignIn({role,onLogin,onBack}){
 const[registering,setRegistering]=useState(false),[user,setUser]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 if(registering&&role==='teacher')return <FacultyRegister onDone={onLogin} onBack={()=>setRegistering(false)}/>;
 if(registering)return <StudentRegister onDone={onLogin} onBack={()=>setRegistering(false)}/>;
 const r=ROLES[role];
 async function go(){setBusy(true);setError('');try{const v=await login(user.trim(),password);setPassword('');onLogin(v);}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <Shell role={role} onBack={onBack}><FadeUp delay={120}><View style={card}><Text style={{fontSize:22,fontWeight:'900',color:C.ink}}>Welcome back 👋</Text><Text style={{fontSize:13,color:C.muted,marginTop:4,marginBottom:16}}>Sign in to your {r.title.toLowerCase()} account</Text>
  <Input label="Username" icon="person" value={user} onChange={setUser} placeholder="Your username" autoCapitalize="none" autoCorrect={false} autoComplete="username"/>
  <Input label="Password" icon="lock-closed" value={password} onChange={setPassword} secure placeholder="Your password" autoCapitalize="none" autoComplete="current-password" onSubmitEditing={go}/>
  {!!error&&<View style={{backgroundColor:'#fff1f3',borderRadius:12,padding:12,marginBottom:12}}><Text style={{color:C.red,fontSize:13}}>{error}</Text></View>}
  <BigButton title="Sign in" onPress={go} busy={busy} disabled={!user.trim()||!password} colors={r.colors}/>
 </View></FadeUp>
 <FadeUp delay={240}><View style={{flexDirection:'row',justifyContent:'center',alignItems:'center',marginTop:20}}><Text style={{color:C.muted,fontSize:13}}>New to OJAS? </Text><Pressable onPress={()=>setRegistering(true)} accessibilityRole="button" style={{paddingVertical:8}}><Text style={{color:r.colors[0],fontSize:13,fontWeight:'900'}}>Create account</Text></Pressable></View></FadeUp>
 </Shell>;
}

const EXAMS=[['neet','NEET','🩺'],['jee','JEE Main','⚙️'],['kcet','KCET','🏛️']];
export function ExamChips({value,onChange}){return <View style={{flexDirection:'row',gap:8}}>{EXAMS.map(([id,label,icon])=>{const on=value===id;return <Tap key={id} label={label} onPress={()=>onChange(id)} style={{flex:1}}><View style={{borderRadius:16,borderWidth:2,borderColor:on?C.teal:C.line,backgroundColor:on?'#e8faf8':'#fff',paddingVertical:12,alignItems:'center'}}><Text style={{fontSize:20}}>{icon}</Text><Text style={{fontSize:13,fontWeight:'900',color:on?C.teal:C.ink,marginTop:4}}>{label}</Text></View></Tap>;})}</View>;}

export function StudentRegister({onDone,onBack}){
 const[d,setD]=useState({name:'',username:'',email:'',password:'',phone:''}),[busy,setBusy]=useState(false),[error,setError]=useState('');const set=k=>v=>setD(x=>({...x,[k]:v}));
 async function go(){setBusy(true);setError('');try{if(d.password.length<8)throw Error('Use a password with at least 8 characters.');const v=await registerStudent({...d,name:d.name.trim(),username:d.username.trim(),email:d.email.trim()});onDone(v);}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <Shell role="student" onBack={onBack}><FadeUp delay={120}><View style={card}><Text style={{fontSize:22,fontWeight:'900',color:C.ink}}>Create your account ✨</Text><Text style={{fontSize:13,color:C.muted,marginTop:4,marginBottom:16}}>Free to start · takes 30 seconds</Text>
  <Input label="Full name" icon="happy" value={d.name} onChange={set('name')} placeholder="Your name" autoComplete="name"/>
  <Input label="Mobile number (optional)" icon="call" value={d.phone} onChange={set('phone')} placeholder="10-digit number" keyboardType="phone-pad"/>
  <Input label="Email" icon="mail" value={d.email} onChange={set('email')} placeholder="you@example.com" keyboardType="email-address" autoCapitalize="none"/>
  <Input label="Username" icon="person" value={d.username} onChange={set('username')} placeholder="Choose a username" autoCapitalize="none" autoCorrect={false}/>
  <Input label="Password" icon="lock-closed" value={d.password} onChange={set('password')} secure placeholder="At least 8 characters" autoCapitalize="none" onSubmitEditing={go}/>
  {!!error&&<View style={{backgroundColor:'#fff1f3',borderRadius:12,padding:12,marginBottom:12}}><Text style={{color:C.red,fontSize:13}}>{error}</Text></View>}
  <BigButton title="Create account" onPress={go} busy={busy} disabled={!d.name.trim()||!d.username.trim()||!d.email.trim()||!d.password} colors={T.teal}/>
 </View></FadeUp>
 <FadeUp delay={240}><View style={{flexDirection:'row',justifyContent:'center',alignItems:'center',marginTop:20}}><Text style={{color:C.muted,fontSize:13}}>Already have an account? </Text><Pressable onPress={onBack} style={{paddingVertical:8}}><Text style={{color:C.teal,fontSize:13,fontWeight:'900'}}>Sign in</Text></Pressable></View></FadeUp>
 </Shell>;
}

// Shown for a moment while the app opens: brand, a glow and three bouncing dots.
export function Splash(){
 return <View style={{flex:1}}><StatusBar style="light"/><Backdrop/><View style={{flex:1,alignItems:'center',justifyContent:'center'}}>
  <FadeUp><View style={{alignItems:'center'}}><Float range={8}><View style={{width:96,height:96,borderRadius:30,backgroundColor:'#fff',alignItems:'center',justifyContent:'center',overflow:'hidden',elevation:12,shadowColor:'#000',shadowOpacity:.35,shadowRadius:20,shadowOffset:{width:0,height:10}}}><Image source={require('../../assets/icon.png')} style={{width:84,height:84}} resizeMode="contain"/></View></Float>
   <Text style={{color:'#fff',fontSize:30,fontWeight:'900',marginTop:20,letterSpacing:-.6}}>OJAS ONE</Text><Text style={{color:'#cfc8ff',fontSize:14,marginTop:4}}>Practise · Test · Rank higher</Text>
   <View style={{flexDirection:'row',gap:8,marginTop:26}}>{[0,1,2].map(i=><Float key={i} range={8} duration={420} delay={i*140}><View style={{width:10,height:10,borderRadius:5,backgroundColor:['#a78bfa','#22d3ee','#fbbf24'][i]}}/></Float>)}</View></View></FadeUp>
 </View></View>;
}
