// Local, pinned before/after regression workers. No unsafe YAML constructor is used.
const fs=require('fs'),readline=require('readline'),path=require('path');
const root=process.env.REVISION2_NODE;
const versions={old:require(path.join(root,'yaml-old')),fixed:require(path.join(root,'yaml-fixed')),nullOld:require(path.join(root,'yaml-null-old'))};
function outcome(y,text){try{let value=y===versions.fixed?y.load(text):y.safeLoad(text);return {status:'accept',value:JSON.stringify(value),type:Array.isArray(value)?'list':value===null?'null':typeof value,ownProto:value&&typeof value==='object'?Object.prototype.hasOwnProperty.call(value,'__proto__'):false,inheritedFoo:value&&value.foo=== 'bar'};}catch(e){return {status:'reject',error_class:e.constructor.name,message:e.reason||e.message,site:(e.stack||'').split('\n').filter(s=>s.includes('/loader.js')).slice(2,3).join('').trim()};}}
versions.intOld=require(path.join(root,'yaml-int-old'));versions.intFixed=require(path.join(root,'yaml-int-fixed'));
const rl=readline.createInterface({input:process.stdin});rl.on('line',line=>{try{let r=JSON.parse(line),text=Buffer.from(r.b64,'base64').toString('utf8');console.log(JSON.stringify([outcome(versions[r.underscore?'intOld':r.nullPair?'nullOld':'old'],text),outcome(versions[r.underscore?'intFixed':r.nullPair?'old':'fixed'],text)]));}catch(e){console.log(JSON.stringify({error:e.message}));}});
