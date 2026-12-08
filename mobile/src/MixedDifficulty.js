import React,{useState,useEffect} from 'react';
import {View,Text} from 'react-native';
import {Field,Button,styles,colors} from './ui';
const m=require('./mixedDifficulty.cjs');
export function MixedDifficulty({value,onChange,total}){
 const [touched,setTouched]=useState([]),[error,setError]=useState('');
 useEffect(()=>{setTouched([]);setError('');},[total]);
 const v=value||m.empty(),left=m.remaining(v,total);
 function change(k,raw){const next=m.edit(v,k,raw,total);if(next===v){setError('Use whole numbers without exceeding the total. Reduce another count first.');return;}setError('');onChange(next);}
 function blur(k){const done=[...new Set([...touched,k])];setTouched(done);const unfilled=m.keys.filter(x=>!done.includes(x));if(unfilled.length===1&&Number(v[unfilled[0]])===0&&left>=0)onChange(m.balance(v,total,unfilled[0]));else if(v[k]==='')onChange({...v,[k]:'0'});}
 return <View style={{marginVertical:12}}><View style={[styles.row,{flexWrap:'nowrap'}]}>{m.keys.map(k=><Field key={k} label={k[0].toUpperCase()+k.slice(1)} numeric style={{flex:1}} value={v[k]} onChange={raw=>change(k,raw)} onBlur={()=>blur(k)}/>)}</View><Text accessibilityLiveRegion="polite" style={{color:left===0?colors.teal:colors.danger,marginVertical:8}}>Selected: {total-left} / {total} · Remaining: {left}</Text>{!!error&&<Text style={{color:colors.danger}}>{error}</Text>}<View style={styles.row}><Button compact title="Fill remaining in Hard" disabled={left<=0} onPress={()=>onChange(m.balance(v,total,'hard'))}/><Button compact quiet title="Reset" onPress={()=>{setTouched([]);setError('');onChange(m.empty());}}/></View></View>;
}
