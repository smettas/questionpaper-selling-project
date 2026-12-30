// Student design kit: icons, colours, difficulty meter, score dial, confetti, skeletons, cards.
// One look for every student screen: white cards, soft tinted icon tiles, gradients only for heroes and main buttons.
import React,{useEffect,useRef,useState} from 'react';
import {Animated,Easing,View,Text,Pressable,useWindowDimensions} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import Ionicons from '@expo/vector-icons/Ionicons';
import {Tap} from './motion';

export const P={bg:'#f4f5fa',card:'#ffffff',ink:'#0f1533',sub:'#5b6380',faint:'#9aa1b9',line:'#e9ebf3',brand:'#5b3fd6',brand2:'#7c5cf0',soft:'#f0ecff',green:'#16a34a',red:'#dc2626',amber:'#d97706',
 night:['#140f3a','#2a1c72','#4a2db8'],brandG:['#5b3fd6','#7c5cf0'],good:['#10b981','#059669'],warm:['#ff8a3d','#f43f5e']};

export const SUBJ={
 physics:{label:'Physics',icon:'planet',c:'#2563eb',soft:'#eaf1ff',g:['#4f8df7','#2563eb','#1d4ed8']},
 chemistry:{label:'Chemistry',icon:'flask',c:'#059669',soft:'#e6f7f1',g:['#2fc79a','#059669','#047857']},
 biology:{label:'Biology',icon:'leaf',c:'#db2777',soft:'#fdebf4',g:['#f472b6','#db2777','#be185d']},
 mathematics:{label:'Mathematics',icon:'calculator',c:'#d97706',soft:'#fff4e0',g:['#fbbf24','#f59e0b','#d97706']},
};
export const subj=k=>SUBJ[k]||{label:k||'All subjects',icon:'book',c:P.brand,soft:P.soft,g:['#7c5cf0','#5b3fd6','#4527b8']};

export const LV={
 mix:{label:'Mixed',c:'#6d4ae8',soft:'#f0ecff',n:0,line:'All levels together'},
 easy:{label:'Easy',c:'#16a34a',soft:'#e8f8ee',n:1,line:'Warm up'},
 moderate:{label:'Moderate',c:'#d97706',soft:'#fff4e0',n:2,line:'Exam level'},
 hard:{label:'Hard',c:'#dc2626',soft:'#fdecec',n:3,line:'Topper level'},
};
// Special question types: colours, a one-line idea and a tiny sample of how the question looks.
export const FMT={
 'assertion-reason':{label:'Assertion–Reason',icon:'git-compare',c:'#7c3aed',soft:'#f1ebff',g:['#a78bfa','#7c3aed','#5b21b6'],desc:'Is A true, is R true, and does R explain A?',sample:[['A','Assertion: a statement to judge'],['R','Reason: is it the right explanation?']]},
 statement:{label:'Statements',icon:'list',c:'#0d9488',soft:'#e2f6f3',g:['#2dd4bf','#0d9488','#115e59'],desc:'Check each statement and pick the correct set',sample:[['I','Statement I …'],['II','Statement II …']]},
 matching:{label:'Match the following',icon:'swap-horizontal',c:'#2563eb',soft:'#e7efff',g:['#60a5fa','#2563eb','#1e3a8a'],desc:'Link List-I with List-II',sample:[['P','List-I item  →  List-II item'],['Q','List-I item  →  List-II item']]},
 diagram:{label:'Diagram based',icon:'image',c:'#db2777',soft:'#fde8f2',g:['#f472b6','#db2777','#9d174d'],desc:'Read figures, graphs and set-ups',sample:[['Fig','Look at the figure'],['?','Answer from what you see']]},
 numerical:{label:'Numericals',icon:'calculator',c:'#ea580c',soft:'#fff0e6',g:['#fb923c','#ea580c','#9a3412'],desc:'Calculate the value step by step',sample:[['=','Use the formula'],['#','Pick the right value']]},
};
export const FMT_KEYS=['assertion-reason','statement','matching','diagram','numerical'];
export const FORMAT={'assertion-reason':['Assertion–Reason','git-compare'],statement:['Statements','list'],matching:['Match the following','swap-horizontal'],diagram:['Diagram based','image'],numerical:['Numericals','calculator']};

export function Icon({name,size=20,color=P.ink,style}){return <Ionicons name={name} size={size} color={color} style={style}/>;}

// Three rising bars: 1 = easy, 2 = moderate, 3 = hard, 0 = mixed (all three in their own colours).
export function LevelMeter({level='mix',size=18,light=false}){
 const l=LV[level]||LV.mix;const w=Math.max(3,Math.round(size/5));const cols=[LV.easy.c,LV.moderate.c,LV.hard.c];
 return <View style={{flexDirection:'row',alignItems:'flex-end',height:size,gap:Math.max(2,w/2)}}>{[0,1,2].map(i=>{const on=l.n===0||i<l.n;const c=light?(on?'#fff':'#ffffff55'):on?(l.n===0?cols[i]:l.c):'#d9dceb';return <View key={i} style={{width:w,height:size*(.45+.275*i),borderRadius:w/2,backgroundColor:c}}/>;})}</View>;
}

// Rounded square with a tinted background and an icon (or any child).
export function IconTile({name,color=P.brand,soft,size=44,children,gradient}){
 const inner=children||<Icon name={name} size={size*.5} color={gradient?'#fff':color}/>;
 if(gradient)return <LinearGradient colors={gradient} start={{x:0,y:0}} end={{x:1,y:1}} style={{width:size,height:size,borderRadius:size*.32,alignItems:'center',justifyContent:'center'}}>{inner}</LinearGradient>;
 return <View style={{width:size,height:size,borderRadius:size*.32,backgroundColor:soft||color+'18',alignItems:'center',justifyContent:'center'}}>{inner}</View>;
}

export function Card({children,style,pad=14}){return <View style={[{backgroundColor:P.card,borderRadius:22,padding:pad,borderWidth:1,borderColor:P.line,shadowColor:'#1b1446',shadowOpacity:.06,shadowRadius:12,shadowOffset:{width:0,height:4},elevation:2},style]}>{children}</View>;}

export function Section({title,sub,action,onAction,style,icon}){
 return <View style={[{flexDirection:'row',alignItems:'flex-end',marginTop:26,marginBottom:12},style]}>
  <View style={{flex:1}}><View style={{flexDirection:'row',alignItems:'center'}}>{!!icon&&<Icon name={icon} size={18} color={P.brand} style={{marginRight:6}}/>}<Text style={{fontSize:18,fontWeight:'900',color:P.ink,letterSpacing:-.3}}>{title}</Text></View>{!!sub&&<Text style={{fontSize:12,color:P.sub,marginTop:2}}>{sub}</Text>}</View>
  {!!action&&<Pressable onPress={onAction} hitSlop={10} style={{flexDirection:'row',alignItems:'center',paddingVertical:4}}><Text style={{color:P.brand,fontWeight:'800',fontSize:13}}>{action}</Text><Icon name="chevron-forward" size={14} color={P.brand}/></Pressable>}
 </View>;
}

export function Chip({label,icon,on,onPress,color=P.brand,dark}){
 return <Tap label={label} onPress={onPress} scale={.94}><View style={{flexDirection:'row',alignItems:'center',paddingHorizontal:12,height:34,borderRadius:17,backgroundColor:on?color:dark?'#ffffff1f':'#fff',borderWidth:1,borderColor:on?color:dark?'#ffffff30':P.line}}>{!!icon&&<Icon name={icon} size={14} color={on||dark?'#fff':color} style={{marginRight:5}}/>}<Text style={{fontSize:12,fontWeight:'800',color:on||dark?'#fff':P.ink}}>{label}</Text></View></Tap>;
}

// Gradient pill button with an icon.
export function GButton({title,icon='arrow-forward',onPress,colors=P.brandG,height=52,disabled,style,light}){
 return <Tap label={title} onPress={onPress} disabled={disabled} style={style}><View style={{borderRadius:height/2.6,overflow:'hidden',elevation:light?0:4,shadowColor:colors[0],shadowOpacity:.35,shadowRadius:10,shadowOffset:{width:0,height:5}}}>{light?<View style={{minHeight:height,alignItems:'center',justifyContent:'center',flexDirection:'row',backgroundColor:P.soft,paddingHorizontal:18}}><Text style={{color:P.brand,fontWeight:'900',fontSize:15}}>{title}</Text>{!!icon&&<Icon name={icon} size={17} color={P.brand} style={{marginLeft:7}}/>}</View>:<LinearGradient colors={colors} start={{x:0,y:0}} end={{x:1,y:0}} style={{minHeight:height,alignItems:'center',justifyContent:'center',flexDirection:'row',paddingHorizontal:18}}><Text style={{color:'#fff',fontWeight:'900',fontSize:15}}>{title}</Text>{!!icon&&<Icon name={icon} size={17} color="#fff" style={{marginLeft:7}}/>}</LinearGradient>}</View></Tap>;
}

// Score dial: a ring of dots that fills up to the value, with the number in the middle.
export function Dial({value=0,size=150,color='#fff',track='#ffffff38',dots=44,children}){
 const[shown,setShown]=useState(0);const a=useRef(new Animated.Value(0)).current;
 useEffect(()=>{a.setValue(0);const id=a.addListener(({value:v})=>setShown(Math.round(v*dots*Math.max(0,Math.min(1,value)))));Animated.timing(a,{toValue:1,duration:1100,delay:200,easing:Easing.out(Easing.cubic),useNativeDriver:false}).start();return()=>a.removeListener(id);},[value]);
 const r=size/2-7,d=Math.max(5,size/24);
 return <View style={{width:size,height:size,alignItems:'center',justifyContent:'center'}}>
  {Array.from({length:dots},(_,i)=>{const t=-Math.PI/2+i*2*Math.PI/dots;const on=i<shown;return <View key={i} style={{position:'absolute',left:size/2+r*Math.cos(t)-d/2,top:size/2+r*Math.sin(t)-d/2,width:d,height:d,borderRadius:d/2,backgroundColor:on?color:track,transform:[{scale:on?1.15:1}]}}/>;})}
  {children}
 </View>;
}

// One-time confetti burst for good results.
const CONF=['#fbbf24','#34d399','#60a5fa','#f472b6','#a78bfa','#fb7185','#fde047'];
export function Confetti({count=26}){
 const{width,height}=useWindowDimensions();
 const pieces=useRef(Array.from({length:count},(_,i)=>({x:Math.random()*width,d:Math.random()*500,s:6+Math.random()*7,c:CONF[i%CONF.length],r:Math.random()>.5?1:-1,drift:(Math.random()-.5)*120,a:new Animated.Value(0)}))).current;
 useEffect(()=>{Animated.stagger(30,pieces.map(p=>Animated.timing(p.a,{toValue:1,duration:2400+p.d,easing:Easing.in(Easing.quad),useNativeDriver:true}))).start();},[]);
 return <View pointerEvents="none" style={{position:'absolute',top:0,left:0,right:0,bottom:0,overflow:'hidden'}}>{pieces.map((p,i)=><Animated.View key={i} style={{position:'absolute',left:p.x,top:-20,width:p.s,height:p.s*1.6,borderRadius:2,backgroundColor:p.c,opacity:p.a.interpolate({inputRange:[0,.85,1],outputRange:[1,1,0]}),transform:[{translateY:p.a.interpolate({inputRange:[0,1],outputRange:[0,height*.75]})},{translateX:p.a.interpolate({inputRange:[0,1],outputRange:[0,p.drift]})},{rotate:p.a.interpolate({inputRange:[0,1],outputRange:['0deg',p.r*540+'deg']})}]}}/>)}</View>;
}

// Grey placeholder that breathes while content loads.
export function Skeleton({height=14,width='100%',radius=8,style}){
 const a=useRef(new Animated.Value(.5)).current;
 useEffect(()=>{const loop=Animated.loop(Animated.sequence([Animated.timing(a,{toValue:1,duration:650,useNativeDriver:true}),Animated.timing(a,{toValue:.5,duration:650,useNativeDriver:true})]));loop.start();return()=>loop.stop();},[]);
 return <Animated.View style={[{height,width,borderRadius:radius,backgroundColor:'#e6e8f2',opacity:a},style]}/>;
}
export function SkeletonCard({lines=3}){return <Card style={{marginBottom:10}}><Skeleton width="40%" height={12}/>{Array.from({length:lines},(_,i)=><Skeleton key={i} width={i===lines-1?'70%':'100%'} style={{marginTop:10}}/>)}</Card>;}

// Soft circle with a percentage (recent tests, done tiles).
export const tone=p=>p>=75?{c:'#059669',soft:'#e6f7f1',g:['#34d399','#059669']}:p>=45?{c:'#d97706',soft:'#fff4e0',g:['#fbbf24','#f59e0b']}:{c:'#e11d48',soft:'#fdecef',g:['#fb7185','#e11d48']};
export function ScoreBubble({percent,size=48,live}){
 if(live)return <IconTile name="play" color={P.brand} size={size}/>;
 const t=tone(percent||0);
 return <View style={{width:size,height:size,borderRadius:size/2,backgroundColor:t.soft,alignItems:'center',justifyContent:'center',borderWidth:2.5,borderColor:t.c+'55'}}><Text style={{fontWeight:'900',fontSize:size*.28,color:t.c}}>{percent}%</Text></View>;
}

export const plural=(n,word,many)=>n+' '+(n===1?word:(many||word+'s'));
