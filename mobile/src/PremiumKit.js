// OJAS_PREMIUM_BUILDER: the premium paper-builder controls.
import React from 'react';
import {View,Text,Pressable,Modal,ScrollView} from 'react-native';
import {colors,styles,Button,Field,Segments,SwitchRow} from './ui';
const P=require('./premium.cjs');

const tint={class:['#2f6db5','#e8f0fb'],weekly:['#147f7b','#e5f4f0'],unit:['#5c49bc','#efecfb'],revision:['#c0682e','#fcefe4'],mock:['#a04a86','#f8e9f3']};

// One tap sets the size, time, title and marking of a typical paper.
export function QuickPresets({value,onPick}){
 return <View style={{marginBottom:16}}>
  <Text style={{fontSize:11,color:colors.teal,fontWeight:'700',letterSpacing:.8,marginBottom:9}}>QUICK START</Text>
  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{gap:9,paddingRight:6}}>{P.PRESETS.map(p=>{const on=value===p.id,[c,soft]=tint[p.id];return <Pressable key={p.id} accessibilityRole="radio" accessibilityState={{checked:on}} accessibilityLabel={p.title+', '+p.count+' questions, '+p.minutes+' minutes'} onPress={()=>onPick(p)} style={({pressed})=>({width:132,borderRadius:15,padding:13,borderWidth:1.5,borderColor:on?c:colors.line,backgroundColor:on?soft:pressed?'#f6f8fb':'#fff'})}>
   <Text style={{fontSize:22,fontWeight:'800',color:c,letterSpacing:-.6}}>{p.count}<Text style={{fontSize:11,fontWeight:'600'}}> Q</Text></Text>
   <Text style={{fontSize:13,fontWeight:'700',color:colors.ink,marginTop:4}}>{p.title}</Text>
   <Text style={{fontSize:11,color:colors.muted,marginTop:2}}>{p.minutes} min · {p.who}</Text>
  </Pressable>;})}</ScrollView>
 </View>;
}

export function FreshSwitch({value,onChange,recent}){
 return <SwitchRow label="Fresh questions only" description={recent?'Skip the '+recent.toLocaleString()+' questions used in your papers from the last 120 days.':'Skip questions you used in recent papers. Your exported papers are remembered automatically.'} value={value} onChange={onChange}/>;
}

// Bottom sheet: how should this question be replaced?
export function ReplaceSheet({question,number,onPick,onClose,locked,preset}){
 const choices=P.replaceChoices(question,{locked,preset});
 return <Modal visible={!!question} transparent animationType="slide" onRequestClose={onClose}><View style={styles.backdrop}><Pressable style={{flex:1}} accessibilityLabel="Close replace options" onPress={onClose}/><View style={styles.sheet}>
  <View style={{height:4,width:38,borderRadius:2,backgroundColor:'#dce2eb',alignSelf:'center',marginBottom:18}}/>
  <Text style={styles.title}>Replace {number?'Q'+number:'question'}</Text>
  <Text style={[styles.muted,{marginBottom:12}]}>Replacements never repeat a question already in this paper, a numbers-only variant of it, or a reworded copy of it.</Text>
  {choices.map(c=><Pressable key={c.id} accessibilityRole="button" accessibilityLabel={c.title} accessibilityState={{disabled:c.disabled}} disabled={c.disabled} onPress={()=>onPick(c.id)} style={({pressed})=>({flexDirection:'row',alignItems:'center',padding:14,borderRadius:14,borderWidth:1,borderColor:colors.line,marginBottom:8,backgroundColor:pressed?'#f2effc':'#fff',opacity:c.disabled?.45:1})}>
   <View style={{width:38,height:38,borderRadius:11,backgroundColor:colors.soft,alignItems:'center',justifyContent:'center',marginRight:12}}><Text style={{fontSize:16,color:colors.purple,fontWeight:'800'}}>{c.id==='similar'?'≈':c.id==='topic'?'⇄':c.id==='harder'?'↑':'↓'}</Text></View>
   <View style={{flex:1}}><Text style={{fontSize:15,fontWeight:'700',color:colors.ink}}>{c.title}</Text><Text style={styles.muted}>{c.disabled?c.reason:c.description}</Text></View>
  </Pressable>)}
  <Button title="Cancel" quiet onPress={onClose}/>
 </View></View></Modal>;
}

// Marking scheme + printed instructions.
export function InstructionsCard({details,update,count,plan}){
 const marks=P.maxMarks(details.marking,count);
 return <View>
  <Segments label="Marking scheme" value={details.marking||''} options={P.MARKING} onChange={v=>{update('marking',v);const m=P.maxMarks(v,count);if(m&&!plan)update('marks',String(m));}}/>
  {!!details.marking&&<Text style={[styles.muted,{marginTop:8}]}>{P.markingLine(details.marking)}{marks&&!plan?' Maximum marks set to '+marks+'.':''}</Text>}
  <Field label="Instructions" placeholder="One instruction per line" value={details.instructions} onChange={v=>update('instructions',v)} multiline maxLength={1200}/>
  <View style={[styles.row,{marginTop:8}]}><Button compact title="Use standard instructions" onPress={()=>update('instructions',P.STANDARD_INSTRUCTIONS.join('\n'))}/>{!!details.instructions&&<Button compact quiet title="Clear" onPress={()=>update('instructions','')}/>}</View>
  <Text style={[styles.muted,{fontSize:11,marginTop:8}]}>Printed under the paper heading, numbered. Not printed on answer keys.</Text>
 </View>;
}

// Several shuffled versions of one paper for exam halls.
export function SetsCard({details,update}){
 const n=Number(details.sets||1);
 return <View>
  <Segments label="Exam sets" value={String(n)} options={[{value:'1',label:'One paper'},{value:'2',label:'A · B'},{value:'3',label:'A · B · C'},{value:'4',label:'A – D'}]} onChange={v=>update('sets',v)}/>
  {n>1&&<SwitchRow label="Shuffle options too" description="Option order changes where it is safe; each set gets its own answer key. Assertion–reason and statement options keep their fixed order." value={details.shuffle_options!==false} onChange={v=>update('shuffle_options',v)}/>}
  <Text style={[styles.muted,{fontSize:11,marginTop:6}]}>{n>1?'Set A is the paper you reviewed. '+(n>2?'Sets B–'+'ABCD'[n-1]+' shuffle':'Set B shuffles')+' the questions inside each section.':'Make 2–4 versions to discourage copying in the exam hall.'}</Text>
 </View>;
}

// What is left before export.
export function ReadyCheck({items}){
 return <View style={{flexDirection:'row',flexWrap:'wrap',gap:8,marginBottom:14}}>{items.map(i=><View key={i.label} style={{flexDirection:'row',alignItems:'center',backgroundColor:i.ok?'#e7f5ee':i.optional?'#f2f4f8':'#fff3e4',borderRadius:9,paddingHorizontal:10,paddingVertical:6}}><Text style={{fontSize:12,fontWeight:'800',color:i.ok?'#2e8a5e':i.optional?'#8b98a9':'#b57427',marginRight:6}}>{i.ok?'✓':i.optional?'○':'!'}</Text><Text style={{fontSize:12,color:i.ok?'#2e7253':colors.muted}}>{i.label}{!i.ok&&i.optional?' · optional':''}</Text></View>)}</View>;
}

// Papers this teacher exported, from the server (works across phones).
export function RecentPapers({papers,onReuse,busy}){
 if(!papers)return null;
 return <View style={styles.card}>
  <Text style={styles.title}>Recent papers</Text>
  <Text style={[styles.muted,{marginBottom:6}]}>Every paper you export is remembered. Reopen one to make a new version.</Text>
  {!papers.length&&<Text style={[styles.muted,{marginTop:8}]}>No exported papers yet.</Text>}
  {papers.slice(0,8).map(p=><View key={p.id} style={{flexDirection:'row',alignItems:'center',paddingVertical:11,borderTopWidth:1,borderColor:colors.line}}>
   <View style={{flex:1}}><Text numberOfLines={1} style={{fontSize:14,fontWeight:'600',color:colors.ink}}>{p.title||'Untitled paper'}</Text><Text style={[styles.muted,{fontSize:11}]}>{p.total} questions{p.sets>1?' · '+p.sets+' sets':''} · {new Date(p.created).toLocaleDateString()}{p.subjects?.length?' · '+p.subjects.map(s=>s[0].toUpperCase()+s.slice(1)).join(', '):''}</Text></View>
   <Button compact title="Reopen" disabled={busy} onPress={()=>onReuse(p)}/>
  </View>)}
 </View>;
}
