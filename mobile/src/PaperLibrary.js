// OJAS_PAPERS_V2: every paper the teacher made, by month, searchable.
import React,{useEffect,useState} from 'react';
import {View,Text,TextInput,Pressable,ActivityIndicator} from 'react-native';
import {LinearGradient} from 'expo-linear-gradient';
import {api} from './api';
import {Button,styles,colors} from './ui';
const{monthKey,shiftMonth,monthLabel,localPapers}=require('./paperLibrary.cjs');
const card={backgroundColor:'#fff',borderRadius:18,borderWidth:1,borderColor:colors.line,padding:14,marginBottom:10};

function Toggle({value,options,onChange}){
 return <View accessibilityRole="radiogroup" style={{flexDirection:'row',backgroundColor:'#e9edf3',borderRadius:14,padding:4}}>{options.map(o=>{const on=value===o.value;return <Pressable key={o.value} accessibilityRole="radio" accessibilityState={{checked:on}} accessibilityLabel={o.label} onPress={()=>onChange(o.value)} style={{flex:1,height:38,borderRadius:11,backgroundColor:on?'#fff':'transparent',alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:13,fontWeight:on?'800':'600',color:on?colors.ink:colors.muted}}>{o.label}</Text></Pressable>;})}</View>;
}

function DateBlock({value,color=colors.purple,soft=colors.soft}){
 const d=value?new Date(value):null;
 return <View style={{width:50,height:56,borderRadius:13,backgroundColor:soft,alignItems:'center',justifyContent:'center',marginRight:12}}>
  {d?<><Text style={{fontSize:19,fontWeight:'800',color,lineHeight:22}}>{d.getDate()}</Text><Text style={{fontSize:10,fontWeight:'700',color,textTransform:'uppercase'}}>{d.toLocaleDateString(undefined,{month:'short'})}</Text></>:<Text style={{fontSize:16,color}}>▤</Text>}
 </View>;
}

function Empty({title,line}){return <View style={[card,{alignItems:'center',paddingVertical:32}]}><Text style={{fontSize:34,color:'#cfd7e4',marginBottom:10}}>▤</Text><Text style={{fontSize:16,fontWeight:'700',color:colors.ink}}>{title}</Text><Text style={[styles.muted,{textAlign:'center',marginTop:4,maxWidth:260}]}>{line}</Text></View>;}

export function PaperLibrary({files,busy,onDownload,onShare,onSaveCopy,onCreate}){
 const[month,setMonth]=useState(monthKey()),[search,setSearch]=useState(''),[page,setPage]=useState(1),[source,setSource]=useState('account'),[data,setData]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{if(source!=='account')return;let active=true;const controller=new AbortController();setLoading(true);setError('');setData(null);const timer=setTimeout(()=>api('studio-papers',{query:{month,search,page},signal:controller.signal}).then(r=>{if(active)setData(r);}).catch(e=>{if(active)setError(e.message);}).finally(()=>{if(active)setLoading(false);}),250);return()=>{active=false;clearTimeout(timer);controller.abort();};},[month,search,page,source,retry]);
 const local=localPapers(files,month,search),now=monthKey();
 function chooseMonth(value){setMonth(value);setPage(1);}
 const questions=data?data.papers.reduce((n,p)=>n+(p.count||0),0):0;
 return <>
  <Text style={{fontSize:26,fontWeight:'800',color:colors.ink,letterSpacing:-.6}}>My Papers</Text>
  <Text style={[styles.muted,{marginBottom:14}]}>Reopen, share or print any paper. Downloading again is free.</Text>
  <Toggle value={source} options={[{value:'account',label:'My account'},{value:'device',label:'On this phone'}]} onChange={v=>{setSource(v);setPage(1);}}/>
  <View style={{flexDirection:'row',alignItems:'center',marginTop:12,backgroundColor:'#fff',borderRadius:14,borderWidth:1,borderColor:colors.line,paddingHorizontal:12,height:46}}>
   <Text style={{fontSize:16,color:colors.muted,marginRight:8}}>⌕</Text>
   <TextInput accessibilityLabel="Search papers" placeholder="Search by paper name" placeholderTextColor="#a0acbc" value={search} onChangeText={v=>{setSearch(v);setPage(1);}} style={{flex:1,fontSize:14,color:colors.ink,padding:0}}/>
   {!!search&&<Pressable accessibilityRole="button" accessibilityLabel="Clear search" onPress={()=>{setSearch('');setPage(1);}}><Text style={{fontSize:16,color:colors.muted,paddingHorizontal:4}}>×</Text></Pressable>}
  </View>
  <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',marginTop:12,marginBottom:12}}>
   <View style={{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:14,borderWidth:1,borderColor:colors.line,opacity:month?1:.5}}>
    <Pressable accessibilityRole="button" accessibilityLabel="Previous month" disabled={loading||!month} onPress={()=>chooseMonth(shiftMonth(month,-1))} style={{width:38,height:40,alignItems:'center',justifyContent:'center'}}><Text style={{fontSize:18,color:colors.purple}}>‹</Text></Pressable>
    <Text style={{fontSize:13,fontWeight:'700',color:colors.ink,minWidth:110,textAlign:'center'}}>{month?monthLabel(month):'All dates'}</Text>
    <Pressable accessibilityRole="button" accessibilityLabel="Next month" disabled={loading||!month||month>=now} onPress={()=>chooseMonth(shiftMonth(month,1))} style={{width:38,height:40,alignItems:'center',justifyContent:'center',opacity:!month||month>=now?.3:1}}><Text style={{fontSize:18,color:colors.purple}}>›</Text></Pressable>
   </View>
   <Pressable accessibilityRole="button" accessibilityState={{selected:!month}} accessibilityLabel={month?'Show all dates':'Show this month'} onPress={()=>chooseMonth(month?'':now)} style={{paddingHorizontal:14,height:40,borderRadius:14,justifyContent:'center',backgroundColor:!month?colors.soft:'#fff',borderWidth:1,borderColor:!month?colors.purple:colors.line}}><Text style={{fontSize:12,fontWeight:'700',color:!month?colors.purple:'#55627a'}}>{month?'All dates':'This month'}</Text></Pressable>
  </View>
  {source==='account'?<>
   {loading&&<ActivityIndicator color={colors.teal} style={{marginVertical:16}}/>}
   {!!error&&<View style={[card,{backgroundColor:'#fff3f4',borderColor:'#f1cdd4'}]}><Text style={{color:colors.danger,lineHeight:20}}>{error}</Text><Button title="Retry" compact onPress={()=>setRetry(x=>x+1)}/></View>}
   {data&&!!data.count&&<LinearGradient colors={['#eeebfb','#e6f3f0']} start={{x:0,y:0}} end={{x:1,y:0}} style={{borderRadius:16,padding:14,marginBottom:12,flexDirection:'row'}}>
    <View style={{flex:1}}><Text style={{fontSize:22,fontWeight:'800',color:colors.purple}}>{data.count}</Text><Text style={{fontSize:11,color:colors.muted}}>paper{data.count===1?'':'s'}{month?' in '+monthLabel(month):''}</Text></View>
    <View style={{flex:1}}><Text style={{fontSize:22,fontWeight:'800',color:colors.teal}}>{questions.toLocaleString()}</Text><Text style={{fontSize:11,color:colors.muted}}>questions{data.pages>1?' on this page':''}</Text></View>
   </LinearGradient>}
   {data&&data.papers.map(p=><View key={p.id} style={card}><View style={{flexDirection:'row',alignItems:'center'}}>
    <DateBlock value={p.created_at}/>
    <View style={{flex:1}}><Text numberOfLines={2} style={{fontSize:15,fontWeight:'700',color:colors.ink}}>{p.title||'Untitled paper'}</Text><Text style={{fontSize:12,color:colors.muted,marginTop:3}}>{p.count} questions · {p.count*4} marks{p.charged!=null?' · '+p.charged+' credits':''}</Text></View>
   </View>
   <Pressable accessibilityRole="button" accessibilityLabel={'Open '+(p.title||'paper')} disabled={busy} onPress={()=>onDownload(p)} style={({pressed})=>({marginTop:12,height:42,borderRadius:12,backgroundColor:pressed?'#dcd5f7':colors.soft,alignItems:'center',justifyContent:'center',opacity:busy?.5:1})}><Text style={{fontSize:13,fontWeight:'800',color:colors.purple}}>Open · Share · Print</Text></Pressable></View>)}
   {data&&!data.count&&<Empty title={search?'No papers match “'+search+'”':'No papers '+(month?'in '+monthLabel(month):'yet')} line={month?'Try another month or tap All dates.':'Your papers appear here as soon as you create them.'}/>}
   {data&&!data.count&&!!onCreate&&<Button primary title="Create a paper  →" onPress={onCreate}/>}
   {data&&data.pages>1&&<View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',marginTop:4}}><Button title="‹ Newer" compact disabled={loading||page<=1} onPress={()=>setPage(page-1)}/><Text style={styles.muted}>Page {data.page} of {data.pages}</Text><Button title="Older ›" compact disabled={loading||page>=data.pages} onPress={()=>setPage(page+1)}/></View>}
  </>:<>
   {local.map(f=>{const pdf=/\.pdf$/i.test(f.name);return <View key={f.id} style={card}><View style={{flexDirection:'row',alignItems:'center'}}>
    <View style={{width:50,height:56,borderRadius:13,backgroundColor:pdf?'#fff0eb':'#eaf0fc',alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:11,fontWeight:'900',color:pdf?'#c2410c':'#1d4ed8'}}>{pdf?'PDF':'DOC'}</Text></View>
    <View style={{flex:1}}><Text numberOfLines={2} style={{fontSize:14,fontWeight:'700',color:colors.ink}}>{f.name}</Text><Text style={{fontSize:12,color:colors.muted,marginTop:3}}>{f.created?new Date(f.created).toLocaleDateString():'Saved on this phone'}</Text></View>
   </View>
   <View style={{flexDirection:'row',gap:8,marginTop:12}}>
    <Pressable accessibilityRole="button" accessibilityLabel={'Open or share '+f.name} disabled={busy} onPress={()=>onShare(f)} style={({pressed})=>({flex:1,height:42,borderRadius:12,backgroundColor:pressed?'#dcd5f7':colors.soft,alignItems:'center',justifyContent:'center'})}><Text style={{fontSize:13,fontWeight:'800',color:colors.purple}}>Open / Share</Text></Pressable>
    <Pressable accessibilityRole="button" accessibilityLabel={'Save a copy of '+f.name} disabled={busy} onPress={()=>onSaveCopy(f)} style={({pressed})=>({flex:1,height:42,borderRadius:12,backgroundColor:pressed?'#e4e8f1':'#f2f4f8',alignItems:'center',justifyContent:'center'})}><Text style={{fontSize:13,fontWeight:'700',color:'#4a5570'}}>Save copy ↓</Text></Pressable>
   </View></View>;})}
   {!local.length&&<Empty title="Nothing saved on this phone" line={month?'No files for '+monthLabel(month)+'. Tap All dates, or open a paper from My account.':'Open a paper from My account to keep it here.'}/>}
   <Text style={[styles.muted,{fontSize:11,textAlign:'center',marginTop:6}]}>Files on this phone work offline. Use Save copy before you uninstall the app.</Text>
  </>}
 </>;
}
