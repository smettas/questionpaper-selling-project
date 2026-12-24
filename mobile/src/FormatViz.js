// OJAS_FORMAT_VIZ: question formats you can see at a glance.
import React from 'react';
import {View,Text,Pressable} from 'react-native';
import {colors,styles} from './ui';
const{autoSplit,chapterRows,countsFor}=require('./studio.cjs');

export const FORMATS=[
 {key:'mcq',label:'Standard MCQs',short:'MCQ',color:'#5c49bc',soft:'#efecfb'},
 {key:'numerical',label:'Numericals',short:'Numerical',color:'#147f7b',soft:'#e5f4f0'},
 {key:'assertion-reason',label:'Assertion–reason',short:'A–R',color:'#c0682e',soft:'#fcefe4'},
 {key:'statement',label:'Statement questions',short:'Statement',color:'#2f6db5',soft:'#e8f0fb'},
 {key:'matching',label:'Match the following',short:'Match',color:'#a04a86',soft:'#f8e9f3'},
 {key:'diagram',label:'Diagrams & graphs',short:'Diagram',color:'#b38a12',soft:'#fbf4dc'},
];
export const FORMAT=Object.fromEntries(FORMATS.map(f=>[f.key,f]));
export const LEVELS=[
 {key:'easy',label:'Easy',color:'#2e9a6b'},
 {key:'moderate',label:'Moderate',color:'#d49a22'},
 {key:'hard',label:'Hard',color:'#c4495b'},
];
const fmt=n=>Number(n||0).toLocaleString();

// A single stacked bar. parts: [{key,color,value}]
export function Bar({parts,height=8,style}){
 const total=parts.reduce((n,p)=>n+(p.value||0),0);
 return <View accessible={false} style={[{flexDirection:'row',height,borderRadius:height/2,overflow:'hidden',backgroundColor:'#edf1f6'},style]}>{total>0&&parts.filter(p=>p.value>0).map(p=><View key={p.key} style={{flex:p.value,backgroundColor:p.color}}/>)}</View>;
}
export function FormatBar({types={},height,style}){return <Bar height={height} style={style} parts={FORMATS.map(f=>({key:f.key,color:f.color,value:types[f.key]||0}))}/>;}
export function LevelBar({difficulty={},height,style}){return <Bar height={height} style={style} parts={LEVELS.map(l=>({key:l.key,color:l.color,value:difficulty[l.key]||0}))}/>;}

// Small coloured counts: "Numerical 12 · A–R 4 …". Formats with none are left out.
export function FormatChips({types={},style}){
 const shown=FORMATS.filter(f=>types[f.key]>0);
 if(!shown.length)return null;
 return <View style={[{flexDirection:'row',flexWrap:'wrap',gap:5},style]}>{shown.map(f=><View key={f.key} style={{flexDirection:'row',alignItems:'center',backgroundColor:f.soft,borderRadius:7,paddingHorizontal:7,paddingVertical:3}}><View style={{width:6,height:6,borderRadius:3,backgroundColor:f.color,marginRight:5}}/><Text style={{fontSize:10,color:f.color,fontWeight:'700'}}>{f.short} {fmt(types[f.key])}</Text></View>)}</View>;
}
export function LevelChips({difficulty={},style}){
 return <View style={[{flexDirection:'row',gap:10},style]}>{LEVELS.map(l=><Text key={l.key} style={{fontSize:10,color:colors.muted}}><Text style={{color:l.color,fontWeight:'800'}}>● </Text>{l.label} {fmt(difficulty[l.key])}</Text>)}</View>;
}

// What a selected syllabus holds, as one card.
export function ScopeSummary({counts,picked=0,format=''}){
 if(!counts)return <View style={[styles.card,{paddingVertical:16}]}><Text style={styles.muted}>Choose chapters to see how many questions of each format are available.</Text></View>;
 // Formats across the whole syllabus (before the format filter), so the bar always shows the full mix.
 const types=counts.type_counts||counts.buckets||{},total=counts.total||0;
 return <View style={styles.card}>
  <View style={{flexDirection:'row',alignItems:'flex-end',justifyContent:'space-between'}}><View><Text style={{fontSize:30,fontWeight:'800',color:colors.ink,letterSpacing:-1}}>{fmt(total)}</Text><Text style={styles.muted}>{format&&FORMAT[format]?FORMAT[format].label+' available':'questions available'}</Text></View>{picked>0&&<View style={{alignItems:'flex-end'}}><Text style={{fontSize:20,fontWeight:'800',color:colors.teal}}>{picked}</Text><Text style={styles.muted}>in your paper</Text></View>}</View>
  <FormatBar types={types} height={12} style={{marginTop:14}}/>
  <View style={{flexDirection:'row',flexWrap:'wrap',marginTop:12,rowGap:8}}>{FORMATS.map(f=><View key={f.key} style={{width:'50%',flexDirection:'row',alignItems:'center',paddingRight:8}}><View style={{width:9,height:9,borderRadius:3,backgroundColor:f.color,marginRight:7}}/><Text numberOfLines={1} style={{flex:1,fontSize:12,color:colors.ink}}>{f.label}</Text><Text style={{fontSize:12,fontWeight:'700',color:types[f.key]?colors.ink:'#b3bdca'}}>{fmt(types[f.key])}</Text></View>)}</View>
  <View style={{borderTopWidth:1,borderColor:colors.line,marginTop:14,paddingTop:12}}><LevelBar difficulty={counts.difficulty} height={6}/><LevelChips difficulty={counts.difficulty} style={{marginTop:8}}/></View>
 </View>;
}

// Tap a tile to show only that format. Counts are for the chosen syllabus.
export function FormatPicker({value,onChange,counts}){
 const types=counts?.type_counts||{},all=counts?.scope_total;
 const tiles=[{key:'',label:'All formats',short:'All',color:colors.ink,soft:'#eef1f6'},...FORMATS];
 return <View><Text style={styles.label}>Question format</Text><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{tiles.map(f=>{const on=value===f.key,n=f.key?types[f.key]:all,empty=counts&&f.key&&!n;return <Pressable key={f.key||'all'} accessibilityRole="radio" accessibilityState={{checked:on,disabled:!!empty}} accessibilityLabel={f.label+(counts?', '+fmt(n)+' available':'')} disabled={!!empty&&!on} onPress={()=>onChange(f.key)} style={({pressed})=>({width:'31%',flexGrow:1,minHeight:66,borderRadius:13,padding:10,borderWidth:1.5,borderColor:on?f.color:colors.line,backgroundColor:on?f.soft:pressed?'#f6f8fb':'#fff',opacity:empty?.45:1})}><Text style={{fontSize:18,fontWeight:'800',color:on?f.color:colors.ink,letterSpacing:-.4}}>{counts?fmt(n):'—'}</Text><Text numberOfLines={2} style={{fontSize:11,lineHeight:14,color:on?f.color:colors.muted,fontWeight:on?'700':'500',marginTop:3}}>{f.label}</Text></Pressable>;})}</View></View>;
}

// Choose how many questions of each format, with + / − and an automatic split.
export function FormatMix({quotas,onChange,available={},total}){
 const target=Number(total)||0;
 const set=(k,v)=>onChange({...quotas,[k]:String(Math.max(0,Math.min(Number(available[k])||0,v)))});
 const sum=FORMATS.reduce((n,f)=>n+(Number(quotas[f.key])||0),0);
 const ok=sum===target&&FORMATS.every(f=>(Number(quotas[f.key])||0)<=(available[f.key]||0));
 const split=()=>{const r=autoSplit(target,available,FORMATS.map(f=>f.key));if(r)onChange(Object.fromEntries(Object.entries(r).map(([k,v])=>[k,String(v)])));};
 const step=(label,onPress,disabled)=><Pressable accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress} style={({pressed})=>({width:38,height:38,borderRadius:10,backgroundColor:pressed?'#e3e8f0':'#f1f4f8',alignItems:'center',justifyContent:'center',opacity:disabled?.35:1})}><Text style={{fontSize:19,fontWeight:'600',color:colors.ink}}>{label.startsWith('Add')?'+':'−'}</Text></Pressable>;
 return <View style={{marginTop:6}}>
  <View style={{flexDirection:'row',justifyContent:'space-between',alignItems:'center',marginBottom:8}}><Text style={{fontSize:12,color:ok?colors.teal:sum>target?colors.danger:colors.muted,fontWeight:'700'}}>{sum} of {target} placed{ok?' · ready':''}</Text><Pressable accessibilityRole="button" onPress={split} style={{paddingHorizontal:12,paddingVertical:8,borderRadius:9,backgroundColor:colors.soft}}><Text style={{fontSize:12,fontWeight:'700',color:colors.purple}}>Auto split</Text></Pressable></View>
  <Bar parts={FORMATS.map(f=>({key:f.key,color:f.color,value:Number(quotas[f.key])||0})).concat(sum<target?[{key:'left',color:'#edf1f6',value:target-sum}]:[])} height={10} style={{marginBottom:6}}/>
  {FORMATS.map(f=>{const n=Number(quotas[f.key])||0,max=available[f.key]||0;return <View key={f.key} style={{flexDirection:'row',alignItems:'center',paddingVertical:8,borderBottomWidth:1,borderColor:colors.line,opacity:max?1:.45}}><View style={{width:10,height:10,borderRadius:3,backgroundColor:f.color,marginRight:10}}/><View style={{flex:1}}><Text style={{fontSize:13,fontWeight:'600',color:colors.ink}}>{f.label}</Text><Text style={{fontSize:11,color:colors.muted}}>{fmt(max)} available</Text></View>{step('Remove one '+f.label,()=>set(f.key,n-1),n<=0)}<Text style={{width:40,textAlign:'center',fontSize:16,fontWeight:'800',color:n?f.color:'#b3bdca'}}>{n}</Text>{step('Add one '+f.label,()=>set(f.key,n+1),n>=max||sum>=target)}</View>;})}
  {!ok&&<Text style={{fontSize:11,color:colors.muted,marginTop:8}}>The counts must add up to {target}. Tap Auto split to share them by availability.</Text>}
 </View>;
}

// The paper at a glance: formats, difficulty and chapter coverage.
export function PaperDashboard({rows}){
 if(!rows.length)return null;
 const types=countsFor(rows),difficulty={};for(const q of rows)difficulty[q.difficulty]=(difficulty[q.difficulty]||0)+1;
 const chapters=chapterRows(rows),top=chapters.slice(0,6),most=chapters[0]?.count||1;
 return <View style={styles.card}>
  <View style={{flexDirection:'row',gap:10}}>{[[rows.length,'Questions',colors.purple],[chapters.length,'Chapters',colors.teal],[new Set(rows.map(q=>q.topic_id||q.subtopic)).size,'Topics','#2f6db5']].map(([v,l,c])=><View key={l} style={{flex:1,backgroundColor:'#f7f9fc',borderRadius:12,padding:11}}><Text style={{fontSize:21,fontWeight:'800',color:c,letterSpacing:-.5}}>{v}</Text><Text style={{fontSize:11,color:colors.muted,marginTop:2}}>{l}</Text></View>)}</View>
  <Text style={[styles.label,{marginTop:16}]}>Formats</Text><FormatBar types={types} height={12}/><FormatChips types={types} style={{marginTop:8}}/>
  <Text style={[styles.label,{marginTop:16}]}>Difficulty</Text><LevelBar difficulty={difficulty} height={8}/><LevelChips difficulty={difficulty} style={{marginTop:8}}/>
  <Text style={[styles.label,{marginTop:16}]}>Chapter coverage</Text>{top.map(c=><View key={String(c.key)} style={{marginBottom:9}}><View style={{flexDirection:'row',justifyContent:'space-between',marginBottom:4}}><Text numberOfLines={1} style={{flex:1,fontSize:12,color:colors.ink}}>{c.name}</Text><Text style={{fontSize:12,fontWeight:'700',color:colors.ink,marginLeft:8}}>{c.count}</Text></View><View style={{height:6,borderRadius:3,backgroundColor:'#edf1f6'}}><View style={{width:(100*c.count/most)+'%',height:6,borderRadius:3,backgroundColor:colors.teal}}/></View></View>)}{chapters.length>top.length&&<Text style={styles.muted}>+ {chapters.length-top.length} more chapters</Text>}
 </View>;
}

export function FormatBadge({kind,visual,kept}){
 const f=FORMAT[visual==='diagram'||visual==='graph'?'diagram':kind]||FORMAT.mcq;
 if(kept)return <View style={{backgroundColor:'#e2f4ec',borderRadius:7,paddingHorizontal:9,paddingVertical:5}}><Text style={{fontSize:10,fontWeight:'700',color:colors.teal}}>✓ SELECTED</Text></View>;
 return <View style={{flexDirection:'row',alignItems:'center',backgroundColor:f.soft,borderRadius:7,paddingHorizontal:9,paddingVertical:5}}><View style={{width:6,height:6,borderRadius:3,backgroundColor:f.color,marginRight:6}}/><Text style={{fontSize:10,fontWeight:'700',color:f.color}}>{f.short.toUpperCase()}</Text></View>;
}
