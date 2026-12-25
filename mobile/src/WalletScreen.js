// OJAS_WALLET_V2: balance, what it buys, how to add or earn more, and history.
import React,{useState} from 'react';
import {View,Text,Pressable} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {Button,styles,colors} from './ui';
const card={backgroundColor:'#fff',borderRadius:18,borderWidth:1,borderColor:colors.line,padding:16,marginBottom:12};
const STATUS={pending:['Waiting for check','#946b33','#fbf1dc'],approved:['Added','#147f7b','#e3f3ee'],rejected:['Not approved','#b34054','#fbe8eb']};
const day=v=>{try{return new Date(v).toLocaleDateString(undefined,{day:'numeric',month:'short',year:'numeric'});}catch{return '';}};

export function creditRate(dash){return dash?100/dash.paise_per_credit:10;}

export function WalletScreen({dash,wallet,onWallet,busy,onAdd,onPractice,onUsage,usageFiles}){
 const[all,setAll]=useState(false);
 const current=dash?.wallets.find(w=>w.id===wallet)||dash?.wallets[0];
 const balance=current?.balance;const price=dash?.price||1;const free=!!dash?.staff_free;
 const low=dash&&balance!=null&&balance<dash.low_balance;
 const need=dash?.practice_correct_per_credit||5,progress=Math.min(need,dash?.practice_progress||0);
 const rows=(dash?.ledger||[]).slice(0,all?40:8);
 return <>
  <Text style={{fontSize:26,fontWeight:'800',color:colors.ink,letterSpacing:-.6}}>Wallet</Text>
  <Text style={[styles.muted,{marginBottom:14}]}>Credits are used only when your paper files are ready.</Text>
  <LinearGradient colors={['#0f5f5b','#147f7b','#2a6f9b']} start={{x:0,y:0}} end={{x:1,y:1}} style={{borderRadius:22,padding:18,marginBottom:12}}>
   <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between'}}><Text style={{fontSize:11,fontWeight:'800',letterSpacing:1.1,color:'#bfe9e1'}}>{(current?.label||'Personal wallet').toUpperCase()}</Text>{low&&!free&&<View style={{backgroundColor:'#fde68a',borderRadius:8,paddingHorizontal:8,paddingVertical:3}}><Text style={{fontSize:10,fontWeight:'800',color:'#7c4a03'}}>LOW BALANCE</Text></View>}</View>
   <Text accessibilityLabel={(balance??'—')+' credits'} style={{fontSize:44,fontWeight:'800',color:'#fff',marginTop:6,letterSpacing:-1}}>{balance??'—'}<Text style={{fontSize:16,fontWeight:'600',color:'#d6f1ec'}}>  credits</Text></Text>
   <Text style={{fontSize:13,color:'#d6f1ec',marginTop:2}}>{free?'Free paper generation is on for your staff account.':balance!=null?'Enough for about '+Math.floor(balance/price).toLocaleString()+' questions':'Loading…'}</Text>
   {dash?.wallets.length>1&&<View style={{flexDirection:'row',gap:6,marginTop:12}}>{dash.wallets.map(w=>{const on=w.id===current?.id;return <Pressable key={w.id} accessibilityRole="radio" accessibilityState={{checked:on}} accessibilityLabel={w.label} onPress={()=>onWallet(w.id)} style={{flex:1,borderRadius:12,paddingVertical:8,paddingHorizontal:10,backgroundColor:on?'#fff':'#ffffff1f'}}><Text numberOfLines={1} style={{fontSize:12,fontWeight:'800',color:on?'#0f5f5b':'#fff'}}>{w.label}</Text><Text style={{fontSize:11,color:on?colors.muted:'#d6f1ec'}}>{w.balance} credits</Text></Pressable>;})}</View>}
   <Pressable accessibilityRole="button" accessibilityLabel="Add credits" disabled={busy} onPress={onAdd} style={({pressed})=>({marginTop:14,height:48,borderRadius:14,backgroundColor:pressed?'#d9f5ee':'#fff',alignItems:'center',justifyContent:'center',opacity:busy?.5:1})}><Text style={{fontSize:15,fontWeight:'800',color:'#0f5f5b'}}>+  Add credits</Text></Pressable>
  </LinearGradient>

  <View style={{flexDirection:'row',gap:8,marginBottom:12}}>{[[free?'Free':price+' credit',free?'staff account':'per question'],['₹1 = '+creditRate(dash),'credits'],[(dash?.valid_days||365)+' days','credits stay valid']].map(([a,b])=><View key={b} style={{flex:1,backgroundColor:'#fff',borderRadius:14,borderWidth:1,borderColor:colors.line,padding:12}}><Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>{a}</Text><Text style={{fontSize:11,color:colors.muted,marginTop:2}}>{b}</Text></View>)}</View>

  <Pressable accessibilityRole="button" accessibilityLabel="Earn credits with practice" onPress={onPractice} style={({pressed})=>[card,{backgroundColor:pressed?'#f3f0fd':'#fff'}]}>
   <View style={{flexDirection:'row',alignItems:'center'}}>
    <View style={{width:40,height:40,borderRadius:12,backgroundColor:colors.soft,alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:18,color:colors.purple}}>★</Text></View>
    <View style={{flex:1}}><Text style={{fontSize:14,fontWeight:'800',color:colors.ink}}>Earn free credits</Text><Text style={{fontSize:12,color:colors.muted,marginTop:2}}>{need} new correct answers in Practice = 1 credit</Text></View>
    <Text style={{fontSize:18,color:colors.purple}}>›</Text>
   </View>
   <View style={{height:8,borderRadius:4,backgroundColor:'#eceff5',marginTop:12,overflow:'hidden'}}><View style={{height:8,width:(progress/need*100)+'%',backgroundColor:colors.purple,borderRadius:4}}/></View>
   <Text style={{fontSize:11,color:colors.muted,marginTop:6}}>{progress} of {need} towards your next credit · up to {dash?.practice_daily_cap||0} credits a day</Text>
  </Pressable>

  {!!dash?.recharges.length&&<View style={card}><Text style={{fontSize:15,fontWeight:'800',color:colors.ink,marginBottom:4}}>Recharge requests</Text>{dash.recharges.slice(0,5).map(r=>{const[label,color,soft]=STATUS[r.status]||[r.status,colors.muted,'#eef1f6'];return <View key={r.id} style={{flexDirection:'row',alignItems:'center',paddingVertical:10,borderTopWidth:1,borderColor:colors.line}}><View style={{flex:1}}><Text style={{fontSize:13,fontWeight:'700',color:colors.ink}}>₹{r.rupees} · {r.credits} credits</Text><Text style={{fontSize:11,color:colors.muted}}>{day(r.created_at)}</Text></View><View style={{backgroundColor:soft,borderRadius:8,paddingHorizontal:9,paddingVertical:4}}><Text style={{fontSize:11,fontWeight:'800',color}}>{label}</Text></View></View>;})}</View>}

  <View style={card}>
   <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',marginBottom:4}}><Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>Activity</Text>{(dash?.ledger.length||0)>8&&<Pressable accessibilityRole="button" onPress={()=>setAll(!all)}><Text style={{fontSize:12,fontWeight:'700',color:colors.purple}}>{all?'Show less':'Show all'}</Text></Pressable>}</View>
   {rows.length?rows.map((r,i)=>{const plus=r.amount>0;return <View key={i} style={{flexDirection:'row',alignItems:'center',paddingVertical:10,borderTopWidth:1,borderColor:colors.line}}>
    <View style={{width:34,height:34,borderRadius:11,backgroundColor:plus?'#e3f3ee':'#f2f4f8',alignItems:'center',justifyContent:'center',marginRight:10}}><Text style={{fontSize:16,fontWeight:'800',color:plus?colors.teal:'#55627a'}}>{plus?'+':'−'}</Text></View>
    <View style={{flex:1,paddingRight:10}}><Text numberOfLines={2} style={{fontSize:13,color:colors.ink}}>{r.reason}</Text><Text style={{fontSize:11,color:colors.muted}}>{day(r.created_at)}</Text></View>
    <Text style={{fontSize:14,fontWeight:'800',color:plus?colors.teal:colors.ink}}>{plus?'+':''}{r.amount}</Text>
   </View>;}):<Text style={[styles.muted,{paddingVertical:8}]}>Credit activity will appear here.</Text>}
  </View>

  <View style={card}><Text style={{fontSize:15,fontWeight:'800',color:colors.ink}}>Usage report</Text><Text style={[styles.muted,{marginTop:2,marginBottom:6}]}>Every credit added and used, as a spreadsheet file.</Text><Button compact title="Download usage report" disabled={busy} onPress={onUsage}/>{usageFiles}</View>
 </>;
}

// The add-credits sheet: pick an amount, see the credits, enter the reference.
export function RechargeForm({dash,rupees,onRupees,reference,onReference,error,busy,onSubmit,Field}){
 const rate=creditRate(dash),amount=Number(rupees)||0;
 return <>
  <Text style={{fontSize:26,fontWeight:'800',color:colors.ink,letterSpacing:-.6}}>Add credits</Text>
  <Text style={[styles.muted,{marginBottom:14}]}>₹1 = {rate} credits · valid for {dash?.valid_days||365} days</Text>
  <View style={{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:8,marginBottom:12}}>{['100','250','500','1000'].map(v=>{const on=rupees===v;return <Pressable key={v} accessibilityRole="radio" accessibilityState={{checked:on}} accessibilityLabel={'₹'+v} onPress={()=>onRupees(v)} style={{width:'48.5%',borderRadius:16,padding:14,borderWidth:1.5,borderColor:on?colors.teal:colors.line,backgroundColor:on?'#e3f3ee':'#fff'}}><Text style={{fontSize:20,fontWeight:'800',color:on?colors.teal:colors.ink}}>₹{v}</Text><Text style={{fontSize:12,color:colors.muted,marginTop:2}}>{(Number(v)*rate).toLocaleString()} credits</Text></Pressable>;})}</View>
  <View style={card}>
   <Field label="Or enter an amount (₹)" numeric value={rupees} onChange={onRupees}/>
   <View style={{backgroundColor:'#f4f7fb',borderRadius:12,padding:12,marginTop:12,flexDirection:'row',justifyContent:'space-between'}}><Text style={{fontSize:13,color:colors.muted}}>You get</Text><Text style={{fontSize:15,fontWeight:'800',color:colors.teal}}>{(amount*rate).toLocaleString()} credits</Text></View>
   <Text style={[styles.muted,{marginTop:14}]}>1. Pay your academy using the details they share.{'\n'}2. Enter the payment reference below.{'\n'}3. An administrator checks it and adds the credits.</Text>
   <Field label="Payment reference" placeholder="UPI or transaction ID" value={reference} onChange={onReference}/>
   {!!error&&<Text style={{color:colors.danger,marginTop:10}}>{error}</Text>}
   <View style={{marginTop:14}}><Button title="Submit recharge request" primary loading={busy} onPress={onSubmit}/></View>
  </View>
 </>;
}
