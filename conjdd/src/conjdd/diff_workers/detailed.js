const readline=require('readline'),path=require('path');
const base=path.join(process.env.NODE_MODULES_DIR,'node_modules');
const yaml=require(path.join(base,'js-yaml')),toml=require(path.join(base,'smol-toml'));
function wire(v,d=0){
 if(d>512)throw new RangeError('canonical depth budget');
 if(v===null||v===undefined)return ['null'];
 if(typeof v==='boolean')return ['bool',v];
 if(typeof v==='bigint')return ['integer',v.toString()];
 if(typeof v==='number'){const b=Buffer.alloc(8);b.writeDoubleBE(v);return ['number',Number.isNaN(v)?'nan':!Number.isFinite(v)?(v>0?'inf':'-inf'):b.toString('hex')];}
 if(typeof v==='string')return ['str',v];
 if(v instanceof Date)return [v.isDate?.()?'date':v.isTime?.()?'time':'datetime',Number.isNaN(v.getTime())?'invalid':v.toISOString()];
 if(v instanceof Uint8Array)return ['bytes',Buffer.from(v).toString('hex')];
 if(Array.isArray(v))return ['list',v.map(x=>wire(x,d+1))];
 if(typeof v==='object')return ['map',Object.keys(v).map(k=>[['str',k],wire(v[k],d+1)])];
 return ['other',typeof v];
}
readline.createInterface({input:process.stdin}).on('line',line=>{
 let out;
 try{
  const req=JSON.parse(line),text=Buffer.from(req.b64,'base64').toString('utf8');
  const v=req.fmt==='yaml'?yaml.loadAll(text):req.fmt==='toml'?toml.parse(text):JSON.parse(text);
  try{out={status:'accept',value:wire(v)};}catch(e){out={status:'canonicalization-limit',error_class:e.name,error_message:e.message};}
 }catch(e){
  const known=['YAMLException','TomlError','SyntaxError'].includes(e.name) || (e.constructor && e.constructor.name==='TomlError');
  out={status:e instanceof RangeError?'resource-exhaustion':known?'reject':'crash',error_class:(e.constructor && e.constructor.name)||e.name,error_message:String(e.message).slice(0,400),site:String(e.stack||'').split('\n')[1]||''};
 }
 process.stdout.write(JSON.stringify(out)+'\n');
});
