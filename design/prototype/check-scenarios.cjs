/* SPDX-License-Identifier: Apache-2.0
 * Executes actual UI event handlers against a minimal DOM adapter. This checks
 * local state behavior, not browser rendering, layout, accessibility or transport.
 */
'use strict';
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const source=fs.readFileSync(__dirname+'/app.js','utf8');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(match=>match[1]);
assert.equal(new Set(ids).size,ids.length,'duplicate document IDs');
const nodes=new Map(), listeners={};
let document;
class Element {
  constructor(id='',dataset={},tagName='BUTTON'){this.id=id;this.dataset=dataset;this.tagName=tagName;this.hidden=false;this.disabled=false;this.textContent='';this.attributes={};this.listeners={};this.open=false;this.checked=true;}
  setAttribute(key,value){this.attributes[key]=value;}
  addEventListener(type,listener){(this.listeners[type]??=[]).push(listener);}
  emit(type,event={}){for(const listener of this.listeners[type]??[])listener(event);}
  click(){assert(!this.disabled,'clicking a disabled preview control');this.emit('click');}
  showModal(){this.open=true;}
  close(){this.open=false;}
  focus(){document.activeElement=this;}
  querySelector(){return this.inner??=new Element('inner',{},'SPAN');}
  getClientRects(){return this.hidden?[]:[this.getBoundingClientRect()];}
  getBoundingClientRect(){return {x:0,y:0,width:100,height:48};}
}
for(const id of ids)nodes.set(id,new Element(id));
const sessions=['alpha','beta'].map(session=>new Element('',{session}));
const status=['alpha','beta'].map(statusFor=>new Element('',{statusFor},'SPAN'));
const layouts=['desktop','mobile','tv'].map(layout=>new Element('',{layout}));
const scenarios=['approve','deny','expire','network','host-revoke'].map(scenario=>new Element('',{scenario}));
const shell=new Element('shell',{},'DIV');
shell.querySelectorAll=()=>[...sessions,...nodes.values()];
document={activeElement:null,getElementById:id=>{assert(nodes.has(id),'missing ID '+id);return nodes.get(id);},
 querySelectorAll:selector=>({'[data-session]':sessions,'[data-status-for]':status,'button[data-layout]':layouts,'[data-scenario]':scenarios}[selector]??[]),
 querySelector:selector=>selector==='.shell'?shell:sessions.find(el=>selector.includes('"'+el.dataset.session+'"')),
 addEventListener:(type,handler)=>{(listeners[type]??=[]).push(handler);}};
const context=vm.createContext({document,console:{log(){throw Error('unexpected logging');}}});
vm.runInContext(source,context,{filename:'app.js'});
const $=id=>nodes.get(id), choose=id=>sessions.find(el=>el.dataset.session===id).click(), scenario=id=>scenarios.find(el=>el.dataset.scenario===id).click();
const state=value=>assert.equal($('state-tag').textContent,value);
const approveAndConnect=()=>{scenario('approve');state('Approved');$('primary-action').click();state('Connected');};
let assertions=0;function test(name,fn){fn();assertions++;console.log('PASS '+name);}
test('pairing begins with input off and explicit example code',()=>{$('primary-action').click();state('Waiting for host');assert.equal($('pair-code').hidden,false);assert.equal($('input-action').hidden,true);});
test('approval and connect allow only selected-session example input',()=>{approveAndConnect();$('input-action').click();assert.equal($('input-count').textContent,'1');assert.equal($('route-label').textContent,'Input → Alpha');});
test('unpaired peer does not inherit approval or input',()=>{choose('beta');state('Not paired');assert.equal($('input-action').hidden,true);assert.equal($('input-count').textContent,'0');});
test('both sessions retain separate counters',()=>{$('primary-action').click();approveAndConnect();$('input-action').click();$('input-action').click();assert.equal($('input-count').textContent,'2');choose('alpha');state('Connected');assert.equal($('input-count').textContent,'1');});
test('disconnect stops input and reconnect requires approval',()=>{$('disconnect-action').click();state('Disconnected');assert.equal($('input-action').hidden,true);$('primary-action').click();state('Waiting for host');assert.equal($('input-action').hidden,true);approveAndConnect();});
test('cancelled end-access confirmation preserves permission',()=>{$('revoke-action').click();assert.equal($('revoke-dialog').open,true);$('cancel-revoke').click();assert.equal($('revoke-dialog').open,false);state('Connected');});
test('confirmed end-access requires fresh pairing and leaves peer connected',()=>{$('revoke-action').click();$('confirm-revoke').click();state('Access ended');assert.equal($('input-action').hidden,true);assert.equal($('primary-action').textContent,'Request new pairing');choose('beta');state('Connected');assert.equal($('input-count').textContent,'2');});
test('host revocation cannot reconnect from cached running state',()=>{scenario('host-revoke');state('Access ended');$('primary-action').click();state('Waiting for host');assert.equal($('input-action').hidden,true);});
test('pairing denial and expiry have fresh-request exits',()=>{scenario('deny');state('Pairing denied');$('primary-action').click();scenario('expire');state('Pairing expired');$('primary-action').click();state('Waiting for host');$('primary-action').click();state('Not paired');});
test('network-loss scenario disables input',()=>{$('primary-action').click();approveAndConnect();scenario('network');state('Disconnected');assert.equal($('input-action').hidden,true);});
test('mobile and TV mode controls expose their selected state',()=>{layouts[1].click();assert.equal(shell.dataset.layout,'mobile');assert.equal(layouts[1].attributes['aria-pressed'],'true');layouts[2].click();assert.equal(shell.dataset.layout,'tv');});
test('Escape returns focus without revoking',()=>{document.activeElement=$('primary-action');for(const handler of listeners.keydown)handler({key:'Escape'});assert.equal(document.activeElement,sessions[1]);state('Disconnected');});
test('reset clears both sessions',()=>{$('reset').click();state('Not paired');assert.equal($('input-count').textContent,'0');choose('beta');state('Not paired');assert.equal($('input-count').textContent,'0');});
assert(!/\b(fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage|indexedDB)\b/.test(source),'network or persistence API introduced');
assert(html.includes("connect-src 'none'"));
console.log(JSON.stringify({passed:assertions,failed:0,scope:'actual event handlers using minimal DOM adapter; no browser/layout/transport claim'}));
