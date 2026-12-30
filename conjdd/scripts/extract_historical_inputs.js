// Extract constant parser inputs from upstream regression tests without executing them.
const fs=require('fs'),path=require('path');
const acorn=require(path.resolve('.tools/revision-sources/acorn/node_modules/acorn'));
const root=path.resolve('.tools/revision-sources/js-yaml-4.1.0/test/issues');
function constant(n,env){
 if(!n)return undefined;
 if(n.type==='Literal'&&typeof n.value==='string')return n.value;
 if(n.type==='TemplateLiteral'&&n.expressions.length===0)return n.quasis[0].value.cooked;
 if(n.type==='Identifier')return env[n.name];
 if(n.type==='BinaryExpression'&&n.operator==='+'){let a=constant(n.left,env),b=constant(n.right,env);if(typeof a==='string'&&typeof b==='string')return a+b;}
 return undefined;
}
let rows=[];
for(const file of fs.readdirSync(root).filter(f=>/^\d{4}\.js$/.test(f)).sort()){
 const code=fs.readFileSync(path.join(root,file),'utf8');const env={};let inputs=[];let titles=[];
 function walk(n){
  if(!n||typeof n!=='object')return;
  if(n.type==='VariableDeclarator'&&n.id.type==='Identifier'){const v=constant(n.init,env);if(v!==undefined)env[n.id.name]=v;}
  if(n.type==='CallExpression'){
   if(n.callee.type==='Identifier'&&n.callee.name==='it'){let title=constant(n.arguments[0],env);if(title)titles.push(title);}
   if(n.callee.type==='MemberExpression'&&['load','safeLoad','loadAll','safeLoadAll'].includes(n.callee.property.name)){
    const value=constant(n.arguments[0],env);if(value!==undefined)inputs.push(value);
   }
  }
  for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(walk);else if(v&&typeof v==='object')walk(v);}
 }
 try{walk(acorn.parse(code,{ecmaVersion:'latest'}));}catch(e){continue;}
 if(inputs.length)rows.push({file,issue:Number(file.slice(0,4)),titles,inputs:[...new Set(inputs)]});
}
fs.writeFileSync('benchmarks/revision/historical-extraction.json',JSON.stringify(rows,null,2));
console.log(rows.length,'upstream issue files with static parser inputs');
