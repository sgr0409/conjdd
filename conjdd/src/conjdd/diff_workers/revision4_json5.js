const path=require('path'),readline=require('readline');
const mods=['json5-old','json5-fixed'].map(x=>require(path.join(process.argv[2],x)));
function outcome(m,text){try{const v=m.parse(text),obj=v!==null&&typeof v==='object';return {status:'accept',value:{parsed:v,ownProto:obj?Object.prototype.hasOwnProperty.call(v,'__proto__'):false,customPrototype:obj?Object.getPrototypeOf(v)!==Object.prototype:false},inheritedAdmin:obj&&v.isAdmin===true};}catch(e){return {status:'reject',error_class:e.constructor.name,message:e.message};}}
readline.createInterface({input:process.stdin}).on('line',line=>{try{const text=Buffer.from(JSON.parse(line).b64,'base64').toString('utf8');console.log(JSON.stringify(mods.map(m=>outcome(m,text))));}catch(e){console.log(JSON.stringify({error:e.message}));}});
