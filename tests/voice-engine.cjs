'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const entries = new Map(), replaced = new Map(), attached = new Map(), played = new Map(), updates = [], messages = [];
const signatures = new Map([
 ['logic:3072944',[0x40,0x53,0x48,0x83,0xec,0x40]],
 ['logic:3072704',[0x40,0x53,0x48,0x83,0xec,0x50]],
 ['game:431088',[0x48,0x89,0x5c,0x24,0x18,0x55]],
 [`logic:${0x5d052c}`,[0xf3,0x0f,0x10,0xb4,0x24,0xb8,0,0,0]],
 [`logic:${0x5d03ee}`,[0xf3,0x0f,0x10,0x0d,0x1a,0x9b,0x16,0]],
 [`game:${0x6c540}`,[0x40,0x53,0x48,0x83,0xec,0x30]],
]);
function address(module, offset) {
 const key = module + ':' + offset;
 return {key,equals:other=>other.key===key,readByteArray: () => Uint8Array.from(signatures.get(key)).buffer};
}
function pointer(data) {
 return {isNull:()=>data===null, readPointer:()=>pointer(data),readUtf8String:()=>data,equals:p=>p.readUtf8String()===data};
}
function append(base, volume, pan, pitch, delay) {
 const channel=played.size+2;
 played.set(channel,{base,volume,pan,pitch,delay});
 return channel;
}
const add = (kind,rva,callback)=>entries.set(address(kind,rva).key,callback);
add('game',0x6be20,(s,v,p,f)=>append(s,v,p,f,0));
add('game',0x6be40,(s,v,p,f,loop,d)=>{assert.equal(loop,0);return append(s,v,p,f,d);});
add('game',0x6b930,id=>played.get(id)?.base??pointer(null));
add('game',0x6c540,(id,value)=>updates.push([id,value]));
add('game',0x693f0,()=>pointer('stock'));
add('logic',0x2ee3b0,()=>81);
add('logic',0x2ee2c0,()=>82);
const context = {
 rpc:{exports:{}}, Process:{platform:'windows',arch:'x64', mainModule:{name:'DYSMANTLE.exe',base:{add:n=>address('game',n)}},
 getModuleByName:()=>({base:{add:n=>address('logic',n)}})}, send:x=>messages.push(x),
 NativeFunction:function(a,result,parameters){
   assert(entries.has(a.key),a.key);
   return (...args)=>{
     parameters.forEach((type,index)=>{ if(type==='bool'||type==='uint8') assert(Number.isInteger(args[index]),'expected an integer'); });
     return entries.get(a.key)(...args);
   };
 },
 NativeCallback:function(callback){return callback;},
 Interceptor:{replace:(a,fn)=>replaced.set(a.key,fn),revert:a=>replaced.delete(a.key),flush:()=>{},
   attach:(a,fn)=>{attached.set(a.key,fn); return {detach:()=>attached.delete(a.key)};}},
 Memory:{allocUtf8String:pointer,alloc:()=>{let value=''; return {writeUtf8String:v=>value=v,readUtf8String:()=>value};}},
};
vm.runInNewContext(fs.readFileSync('voice_controls/engine.js','utf8'),context);
const assets=fs.readFileSync('voice_corpus/catalog.tsv','utf8').trimEnd().split(/\r?\n/).slice(1).map(l=>l.split('\t'));
const [asset] = assets.find(row=>row[0].toLowerCase().endsWith('intro_0.ogg'));
const header=fs.readFileSync('voice_corpus/catalog.tsv','utf8').split(/\r?\n/)[0].replace(/^\uFEFF/,'').split('\t');
const content=assets.filter(r=>r[header.indexOf('audio_class')]==='speech').map(r=>r[header.indexOf('asset')]);
assert.equal(content.length,542);
assert.throws(()=>context.rpc.exports.start([],0.5),/Invalid voice catalog/);
context.rpc.exports.start(content,0.5);
const invoke=(m,rva,...args)=>replaced.get(address(m,rva).key)(...args);
const nil = pointer(null);
const voice = pointer('docs://folder/' + asset.toUpperCase().replace(/\//g,'\\'));
const effect = pointer('sfx/radio/static-noise.ogg');
let voiceId = invoke('logic',0x2ee3b0,nil,voice,0.8,0.1,1);
assert.deepEqual(played.get(voiceId),{base:voice,volume:0.4,pan:0.1,pitch:1,delay:0});
assert.equal(invoke('logic',0x2ee3b0,nil,effect,0.3,0,1),81);
assert.equal(invoke('logic',0x2ee2c0,nil,effect,0.25,0.4,0,1,0),82);
let delayId = invoke('logic',0x2ee2c0,nil,voice,0.25,0.4,0,1,0);
assert.equal(played.get(delayId).delay,0.25);
assert.equal(played.get(delayId).volume,0.2);
assert.equal(invoke('game',0x693f0,pointer('UnrelatedExtension'),nil).readUtf8String(),'stock');
assert.equal(invoke('game',0x693f0,pointer('DYSMANTLE_UA_GetVoiceGain'),nil).readUtf8String(),'gain:0.5');
invoke('game',0x693f0,pointer('DYSMANTLE_UA_SetVoiceGain'),pointer('0'));
assert.deepEqual(updates,[[voiceId,0],[delayId,0]]);
assert.equal(messages[0].value,0);
assert.equal(played.get(invoke('logic',0x2ee3b0,nil,voice,0.8,0.1,1)).volume,0);
assert.equal(played.get(invoke('logic',0x2ee2c0,nil,voice,0.25,0.4,0,1,0)).volume,0);
invoke('game',0x693f0,pointer('DYSMANTLE_UA_SetVoiceGain'),pointer('NaN'));
assert.equal(messages.length,1);
function positionalUpdate(id, base, mixed, flat = false) {
 const context = {
   rbx:{add:()=>({add:()=>({readU32:()=>id,readFloat:()=>base})})},
   rsp:{add:()=>({readFloat:()=>base})},
   r14:{add:()=>({readFloat:()=>0.5})},
 };
 attached.get(address('logic',flat?0x5d03ee:0x5d052c).key).onEnter.call({context,threadId:1});
 replaced.get(address('game',0x6c540).key).call({threadId:1,returnAddress:address('logic',0x5d05bb)},id,mixed);
}
positionalUpdate(voiceId,0.8,0.4);
assert.deepEqual(updates.at(-1),[voiceId,0]);
invoke('game',0x693f0,pointer('DYSMANTLE_UA_SetVoiceGain'),pointer('0.5'));
positionalUpdate(voiceId,0.8,0);
assert.deepEqual(updates.at(-1),[voiceId,0.4]);
positionalUpdate(voiceId,0.8,0,true);
assert.deepEqual(updates.at(-1),[voiceId,0.2]);
const effectId=append(effect,1,0,1,0);
positionalUpdate(effectId,0.8,0.35);
assert.deepEqual(updates.at(-1),[effectId,0.35]);
for (const gain of [0, 0.5, 1]) {
 invoke('game',0x693f0,pointer('DYSMANTLE_UA_SetVoiceGain'),pointer(String(gain)));
 for (const asset of content) {
   const sound = pointer(asset);
   const ordinary = invoke('logic',0x2ee3b0,nil,sound,0.8,0,1);
   const delayed = invoke('logic',0x2ee2c0,nil,sound,0.25,0.8,0,1,0);
   assert.equal(played.get(ordinary)?.volume,0.8 * gain,asset);
   assert.equal(played.get(delayed)?.volume,0.8 * gain,asset);
   positionalUpdate(ordinary,0.8,0,true);
   assert.deepEqual(updates.at(-1),[ordinary,0.4 * gain],asset);
   positionalUpdate(ordinary,0.8,0);
   assert.deepEqual(updates.at(-1),[ordinary,0.8 * gain],asset);
 }
}
context.rpc.exports.stop();
assert.equal(replaced.size,0);
assert.equal(attached.size,0);
console.log('OK independent voice gain, delayed playback, active channels, spatial voice at 0% effects, effect pass-through, and cleanup');
console.log(`OK ${content.length} catalog clips at 0%, 50%, and 100% across four playback paths`);
