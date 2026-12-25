// OJAS_LEVEL_TRACKS: the High level question bank. Each level has its own
// chapters and questions; the level itself is the difficulty.
const ALL=['physics','chemistry','mathematics','biology'];
const LEVEL_TRACKS=[
 {id:'puc',n:1,title:'PUC Level',tag:'LEVEL 1',line:'Every key point of the chapter. Builds interest and covers full revision.',subjects:ALL,colors:['#b4530a','#f59e0b'],color:'#b4530a',soft:'#fdf3e3',classes:true},
 {id:'kcet',n:2,title:'KCET Level',tag:'LEVEL 2',line:'State-level K-CET standard, in the K-CET question style.',subjects:ALL,colors:['#1d4ed8','#3b82f6'],color:'#1d4ed8',soft:'#e8effd'},
 {id:'neet',n:3,title:'NEET Level',tag:'LEVEL 3',line:'NEET standard: NCERT lines, statements and assertion–reason.',subjects:['physics','chemistry','biology'],colors:['#047857','#10b981'],color:'#047857',soft:'#e4f6ee'},
 {id:'jee',n:4,title:'JEE Main Level',tag:'LEVEL 4',line:'Full JEE Main depth: multi-step, concept-linking problems.',subjects:['physics','chemistry','mathematics'],colors:['#5b21b6','#a855f7'],color:'#5b21b6',soft:'#f1eafd'},
];
const TRACK=Object.fromEntries(LEVEL_TRACKS.map(t=>[t.id,t]));
// 'level:kcet' → the KCET track; anything else → null.
function trackOf(mode){return typeof mode==='string'&&mode.startsWith('level:')?TRACK[mode.slice(6)]||null:null;}
module.exports={LEVEL_TRACKS,TRACK,trackOf};
