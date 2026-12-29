// Small animation kit for the student side. Built on React Native Animated only (no new native modules).
import React,{createContext,useCallback,useContext,useEffect,useRef,useState} from 'react';
import {Animated,Easing,Pressable,Text,View,AccessibilityInfo,Keyboard,ScrollView,Platform,TextInput} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';

let reduced=false;AccessibilityInfo.isReduceMotionEnabled?.().then(v=>{reduced=!!v;}).catch(()=>{});
export const T={violet:['#5b3fd6','#7c5cf0','#9b7bff'],sunset:['#ff7a45','#ff4d6d','#c2338f'],ocean:['#0f6fd6','#1aa0d8','#22c3c3'],emerald:['#0e9f6e','#14b8a6','#22c55e'],rose:['#e0336f','#f05d8c','#ff8fab'],gold:['#f59e0b','#f97316','#ef4444'],night:['#1b1446','#2d1f73','#4b2fb0'],teal:['#0f766e','#14918a','#1aa8a0']};
export const C={ink:'#141b34',muted:'#6b7590',line:'#e7e9f3',bg:'#f6f5fb',card:'#ffffff',purple:'#5b3fd6',teal:'#0f8f88',green:'#16a34a',red:'#e11d48',amber:'#f59e0b',soft:'#efeaff'};

// Fades and lifts children in; pass delay for a staggered list.
export function FadeUp({delay=0,children,style,distance=18}){const a=useRef(new Animated.Value(reduced?1:0)).current;useEffect(()=>{if(reduced)return;Animated.timing(a,{toValue:1,duration:420,delay,easing:Easing.out(Easing.cubic),useNativeDriver:true}).start();},[]);return <Animated.View style={[style,{opacity:a,transform:[{translateY:a.interpolate({inputRange:[0,1],outputRange:[distance,0]})}]}]}>{children}</Animated.View>;}

// Gentle endless pulse: used for LIVE badges and alerts.
export function Pulse({children,style,scale=1.08,duration=900}){const a=useRef(new Animated.Value(0)).current;useEffect(()=>{if(reduced)return;const loop=Animated.loop(Animated.sequence([Animated.timing(a,{toValue:1,duration,useNativeDriver:true,easing:Easing.inOut(Easing.quad)}),Animated.timing(a,{toValue:0,duration,useNativeDriver:true,easing:Easing.inOut(Easing.quad)})]));loop.start();return()=>loop.stop();},[]);return <Animated.View style={[style,{transform:[{scale:a.interpolate({inputRange:[0,1],outputRange:[1,scale]})}]}]}>{children}</Animated.View>;}

// A ring that expands and fades behind a dot: "live" signal.
export function LiveDot({color='#ff3b5c',size=8}){const a=useRef(new Animated.Value(0)).current;useEffect(()=>{if(reduced)return;const loop=Animated.loop(Animated.timing(a,{toValue:1,duration:1400,useNativeDriver:true,easing:Easing.out(Easing.quad)}));loop.start();return()=>loop.stop();},[]);return <View style={{width:size*2.4,height:size*2.4,alignItems:'center',justifyContent:'center'}}><Animated.View style={{position:'absolute',width:size*2.4,height:size*2.4,borderRadius:size*1.2,backgroundColor:color,opacity:a.interpolate({inputRange:[0,1],outputRange:[.55,0]}),transform:[{scale:a.interpolate({inputRange:[0,1],outputRange:[.4,1]})}]}}/><View style={{width:size,height:size,borderRadius:size/2,backgroundColor:color}}/></View>;}

// A light sweep that crosses a card every few seconds.
export function Shine({width=360,every=3200}){const a=useRef(new Animated.Value(0)).current;useEffect(()=>{if(reduced)return;const loop=Animated.loop(Animated.sequence([Animated.timing(a,{toValue:1,duration:1100,useNativeDriver:true,easing:Easing.inOut(Easing.quad)}),Animated.delay(every)]));loop.start();return()=>loop.stop();},[]);return <Animated.View pointerEvents="none" style={{position:'absolute',top:-40,bottom:-40,width:70,transform:[{translateX:a.interpolate({inputRange:[0,1],outputRange:[-120,width+60]})},{rotate:'18deg'}]}}><LinearGradient colors={['#ffffff00','#ffffff55','#ffffff00']} start={{x:0,y:.5}} end={{x:1,y:.5}} style={{flex:1}}/></Animated.View>;}

// Slow floating motion for decorative shapes.
export function Float({children,style,range=8,duration=2600,delay=0}){const a=useRef(new Animated.Value(0)).current;useEffect(()=>{if(reduced)return;const loop=Animated.loop(Animated.sequence([Animated.timing(a,{toValue:1,duration,delay,useNativeDriver:true,easing:Easing.inOut(Easing.sin)}),Animated.timing(a,{toValue:0,duration,useNativeDriver:true,easing:Easing.inOut(Easing.sin)})]));loop.start();return()=>loop.stop();},[]);return <Animated.View pointerEvents="none" style={[style,{transform:[{translateY:a.interpolate({inputRange:[0,1],outputRange:[0,-range]})}]}]}>{children}</Animated.View>;}

// Pressable that springs down on touch.
export function Tap({onPress,children,style,disabled,label,scale=.96}){const a=useRef(new Animated.Value(1)).current;const to=v=>Animated.spring(a,{toValue:v,useNativeDriver:true,speed:40,bounciness:6}).start();return <Pressable accessibilityRole="button" accessibilityLabel={label} accessibilityState={{disabled:!!disabled}} disabled={disabled} onPress={onPress} onPressIn={()=>to(scale)} onPressOut={()=>to(1)} style={style}><Animated.View style={{flexGrow:1,opacity:disabled?.5:1,transform:[{scale:a}]}}>{children}</Animated.View></Pressable>;}

// Number that counts up when it appears or changes.
export function CountUp({value=0,style,suffix='',duration=900}){const[shown,setShown]=useState(reduced?value:0);const a=useRef(new Animated.Value(0)).current;useEffect(()=>{if(reduced){setShown(value);return;}a.setValue(0);const id=a.addListener(({value:v})=>setShown(Math.round(v*value)));Animated.timing(a,{toValue:1,duration,easing:Easing.out(Easing.cubic),useNativeDriver:false}).start();return()=>a.removeListener(id);},[value]);return <Text style={style}>{shown}{suffix}</Text>;}

// Horizontal bar that grows to its value.
export function Bar({value=0,colors=T.violet,height=8,track='#ece9f7',delay=0}){const a=useRef(new Animated.Value(0)).current;useEffect(()=>{Animated.timing(a,{toValue:Math.max(0,Math.min(1,value)),duration:reduced?0:800,delay,easing:Easing.out(Easing.cubic),useNativeDriver:false}).start();},[value]);return <View style={{height,borderRadius:height/2,backgroundColor:track,overflow:'hidden'}}><Animated.View style={{height,width:a.interpolate({inputRange:[0,1],outputRange:['0%','100%']})}}><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:0}} style={{flex:1,borderRadius:height/2}}/></Animated.View></View>;}

// Small coloured label; glow=true pulses it.
export function Badge({text,bg='#ffffff2e',color='#fff',glow=false,style}){const inner=<View style={[{alignSelf:'flex-start',paddingHorizontal:9,paddingVertical:4,borderRadius:20,backgroundColor:bg},style]}><Text style={{fontSize:10,fontWeight:'900',letterSpacing:.9,color}}>{text}</Text></View>;return glow?<Pulse scale={1.06}>{inner}</Pulse>:inner;}

// Gradient card with optional shine.
export function GlowCard({colors=T.violet,children,style,shine=false,radius=24}){return <View style={[{borderRadius:radius,overflow:'hidden',shadowColor:colors[0],shadowOpacity:.35,shadowRadius:16,shadowOffset:{width:0,height:8},elevation:6},style]}><LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:1}} style={{padding:18}}>{children}</LinearGradient>{shine&&<Shine/>}</View>;}

// Countdown "02:14:09" to a target date; calls onDone once.
export function useCountdown(target,onDone){const[now,setNow]=useState(Date.now());const done=useRef(false);useEffect(()=>{const id=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(id);},[]);const left=Math.max(0,Math.floor((new Date(target).getTime()-now)/1000));useEffect(()=>{if(left===0&&!done.current&&target){done.current=true;onDone?.();}},[left]);return left;}
export function clock(s){s=Math.max(0,Math.floor(s));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;const p=n=>String(n).padStart(2,'0');return (h?h+':':'')+p(m)+':'+p(x);}
export function longClock(s){const d=Math.floor(s/86400);if(d>=1)return d+'d '+Math.floor(s%86400/3600)+'h';return clock(s);}

// ---- keyboard: keeps the field being typed in above the keyboard (Android edge-to-edge does not resize the window) ----
// Top of the keyboard in screen coordinates (0 = hidden).
export function useKeyboardTop(){const[top,setTop]=useState(0);useEffect(()=>{const show=Keyboard.addListener(Platform.OS==='ios'?'keyboardWillShow':'keyboardDidShow',e=>setTop(e.endCoordinates.screenY||1));const hide=Keyboard.addListener(Platform.OS==='ios'?'keyboardWillHide':'keyboardDidHide',()=>setTop(0));return()=>{show.remove();hide.remove();};},[]);return top;}
// How much of a view the keyboard covers.
export function useKeyboardOverlap(ref){const top=useKeyboardTop();const[over,setOver]=useState(0);useEffect(()=>{if(!top){setOver(0);return;}const t=setTimeout(()=>ref.current?.measureInWindow?.((x,y,w,h)=>setOver(Math.max(0,y+h-top))),30);return()=>clearTimeout(t);},[top]);return over;}
const FocusCtx=createContext(null);
export function useFocusReveal(){return useContext(FocusCtx);}
// ScrollView that adds room for the keyboard and scrolls the focused field into view.
export function KeyboardScroll({children,contentContainerStyle,style,...rest}){
 const box=useRef(null),scroll=useRef(null),y=useRef(0),field=useRef(null);const top=useKeyboardTop();const over=useKeyboardOverlap(box);
 const reveal=useCallback(()=>{const node=field.current||TextInput.State?.currentlyFocusedInput?.();if(!node||!top)return;setTimeout(()=>node.measureInWindow?.((x,fy,w,h)=>{const need=fy+h+20-top;if(need>0)scroll.current?.scrollTo({y:y.current+need,animated:true});}),80);},[top]);
 useEffect(()=>{reveal();},[top,over]);
 const ctx=useCallback(node=>{field.current=node;reveal();},[reveal]);
 useEffect(()=>{if(!top)field.current=null;},[top]);
 return <FocusCtx.Provider value={ctx}><View ref={box} style={[{flex:1},style]} collapsable={false}><ScrollView ref={scroll} keyboardShouldPersistTaps="handled" onScroll={e=>{y.current=e.nativeEvent.contentOffset.y;}} scrollEventThrottle={32} {...rest} contentContainerStyle={[contentContainerStyle,{paddingBottom:((contentContainerStyle&&contentContainerStyle.paddingBottom)||0)+over}]}>{children}</ScrollView></View></FocusCtx.Provider>;}

// Text that changes every few seconds with a slide (search hints, slogans).
export function Rotator({items,style,every=2600}){const[i,setI]=useState(0);const a=useRef(new Animated.Value(1)).current;useEffect(()=>{if(items.length<2)return;const id=setInterval(()=>{Animated.timing(a,{toValue:0,duration:220,useNativeDriver:true}).start(()=>{setI(x=>(x+1)%items.length);Animated.timing(a,{toValue:1,duration:260,useNativeDriver:true}).start();});},every);return()=>clearInterval(id);},[items.length]);return <Animated.Text numberOfLines={1} style={[style,{opacity:a,transform:[{translateY:a.interpolate({inputRange:[0,1],outputRange:[8,0]})}]}]}>{items[i%items.length]}</Animated.Text>;}

// Slow spin for decorative rings and stars.
export function Spin({children,style,duration=9000}){const a=useRef(new Animated.Value(0)).current;useEffect(()=>{if(reduced)return;const loop=Animated.loop(Animated.timing(a,{toValue:1,duration,easing:Easing.linear,useNativeDriver:true}));loop.start();return()=>loop.stop();},[]);return <Animated.View pointerEvents="none" style={[style,{transform:[{rotate:a.interpolate({inputRange:[0,1],outputRange:['0deg','360deg']})}]}]}>{children}</Animated.View>;}

// Pops in with a spring (badges, ticks, celebrations).
export function Pop({children,style,delay=0}){const a=useRef(new Animated.Value(reduced?1:0)).current;useEffect(()=>{if(reduced)return;Animated.spring(a,{toValue:1,delay,friction:5,tension:120,useNativeDriver:true}).start();},[]);return <Animated.View style={[style,{opacity:a,transform:[{scale:a.interpolate({inputRange:[0,1],outputRange:[.6,1]})}]}]}>{children}</Animated.View>;}

export const fmt=n=>Number(n||0).toLocaleString('en-IN');
