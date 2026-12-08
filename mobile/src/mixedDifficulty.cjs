const keys=['easy','moderate','hard'];
const empty=()=>Object.fromEntries(keys.map(k=>[k,'0']));
function validTotal(total){return Number.isSafeInteger(total)&&total>0&&total<=300;}
function parse(v){return (typeof v==='number'||typeof v==='string')&&/^\d+$/.test(String(v))&&Number.isSafeInteger(Number(v))?Number(v):null;}
function counts(values,total){if(!validTotal(total))throw Error('Choose a valid total question count.');const out=Object.fromEntries(keys.map(k=>[k,parse(values?.[k])]));if(keys.some(k=>out[k]===null||out[k]>total)||keys.reduce((n,k)=>n+out[k],0)!==total)throw Error('Difficulty counts must be whole numbers adding up to '+total+'.');return out;}
function ready(values,total){try{counts(values,total);return true;}catch{return false;}}
function remaining(values,total){return total-keys.reduce((n,k)=>n+(parse(values?.[k])||0),0);}
function edit(values,key,raw,total){if(!keys.includes(key)||!validTotal(total)||!(raw===''||parse(raw)!==null))return values;const other=keys.filter(k=>k!==key).reduce((n,k)=>n+(parse(values[k])||0),0);if(other+(parse(raw)||0)>total)return values;return {...values,[key]:raw};}
function balance(values,total,key){const left=remaining(values,total);if(!validTotal(total)||left<0||!keys.includes(key))return values;return {...values,[key]:String((parse(values[key])||0)+left)};}
function payload(mode,values,total){return mode==='mixed'?{difficulty:'mixed',difficulty_counts:counts(values,total)}:{difficulty:mode||''};}
function matches(rows,quota){return keys.every(k=>rows.filter(q=>q.difficulty===k).length===quota[k])&&rows.length===keys.reduce((n,k)=>n+quota[k],0);}
module.exports={keys,empty,counts,ready,remaining,edit,balance,payload,matches};
