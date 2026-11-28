/* SPDX-License-Identifier: Apache-2.0 */
'use strict';
const fresh = () => ({state:'unpaired', count:0, notice:''});
const sessions = {alpha:fresh(), beta:fresh()};
let selected = 'alpha';
let layout = 'desktop';
let revokeTarget = null;
const $ = id => document.getElementById(id);
const title = id => id[0].toUpperCase()+id.slice(1);
const labels = {unpaired:'Not paired', pending:'Waiting for host', ready:'Approved', running:'Connected', disconnected:'Disconnected', revoked:'Access ended', denied:'Pairing denied', expired:'Pairing expired'};
const copy = {
  unpaired:['YOUR NEXT SESSION','Make the connection.','Ask the host to approve this device for NAME. You choose which session receives your input.','Pair this device'],
  pending:['PAIR WITH CONFIDENCE','Check the code together.','The host must approve this device for NAME. No input is sent while you wait.','Cancel pairing'],
  ready:['READY WHEN YOU ARE','Your space is ready.','This device is approved for NAME. Connect when you are ready to take control.','Connect to session'],
  running:['YOUR SESSION','A space of your own.','You are controlling NAME. The other session keeps its own input and activity.','Connected'],
  disconnected:['CONNECTION PAUSED','Take a breath. Reconnect.','Input has stopped. Reconnecting asks the host to confirm this device still has access to NAME.','Reconnect'],
  revoked:['ACCESS ENDED','A fresh approval is needed.','This device can no longer control NAME. Ask the host to pair it again.','Request new pairing'],
  denied:['PAIRING DECLINED','The host did not approve.','Check with the host before asking for access to NAME again.','Try pairing again'],
  expired:['PAIRING EXPIRED','That moment has passed.','No permission was granted. Start a new pairing request for NAME.','Start a new request']
};
function render(){
  const current=sessions[selected], name=title(selected), text=copy[current.state];
  $('session-name').textContent=name;
  $('state-tag').textContent=labels[current.state];
  $('screen-kicker').textContent=text[0];
  $('screen-title').textContent=text[1];
  $('screen-detail').textContent=text[2].replaceAll('NAME',name);
  $('primary-action').textContent=text[3];
  $('primary-action').disabled=current.state==='running';
  $('primary-action').hidden=current.state==='running';
  $('pair-code').hidden=current.state!=='pending';
  $('running-scene').hidden=current.state!=='running';
  $('running-scene').querySelector('.scene-orbit span').textContent=name[0];
  $('input-count').textContent=String(current.count);
  $('input-action').hidden=current.state!=='running';
  $('disconnect-action').hidden=current.state!=='running';
  $('revoke-action').hidden=!['ready','running','disconnected'].includes(current.state);
  $('route-label').textContent=current.state==='running' ? 'Input → '+name : 'Input is off';
  $('input-owner').textContent=current.state==='running' ? 'Example input goes only to '+name+'. Input count: '+current.count+'.' : 'Nothing is sent until this device is approved and connected to '+name+'.';
  $('live-status').textContent=current.notice || name+' is '+labels[current.state].toLowerCase()+'. '+(current.state==='running'?'Input is on for '+name+'.':'Input is off.');
  document.querySelectorAll('[data-session]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.session===selected)));
  document.querySelectorAll('[data-status-for]').forEach(span=>span.textContent=labels[sessions[span.dataset.statusFor].state]);
  document.querySelectorAll('[data-scenario]').forEach(button=>{
    button.disabled=['approve','deny','expire'].includes(button.dataset.scenario) ? current.state!=='pending' : button.dataset.scenario==='network' ? current.state!=='running' : !['ready','running','disconnected'].includes(current.state);
  });
}
function transition(state,notice=''){sessions[selected].state=state;sessions[selected].notice=notice;render();}
document.querySelectorAll('[data-session]').forEach(button=>button.addEventListener('click',()=>{selected=button.dataset.session;render();}));
document.querySelectorAll('button[data-layout]').forEach(button=>button.addEventListener('click',()=>{
  layout=button.dataset.layout;document.querySelector('.shell').dataset.layout=layout;
  document.querySelectorAll('button[data-layout]').forEach(other=>{if(other.tagName==='BUTTON')other.setAttribute('aria-pressed',String(other.dataset.layout===layout));});
}));
$('primary-action').addEventListener('click',()=>{
  const state=sessions[selected].state;
  if(state==='pending')transition('unpaired',title(selected)+' pairing cancelled. No access was granted.');
  else if(state==='ready')transition('running');
  else if(state==='disconnected')transition('pending',title(selected)+' is waiting for the host to approve reconnection. Input remains off.');
  else transition('pending');
});
$('input-action').addEventListener('click',()=>{if(sessions[selected].state==='running'){sessions[selected].count++;sessions[selected].notice='Example input '+sessions[selected].count+' sent to '+title(selected)+' only.';render();}});
$('disconnect-action').addEventListener('click',()=>transition('disconnected'));
$('revoke-action').addEventListener('click',()=>{revokeTarget=selected;$('revoke-title').textContent='End this device\'s access to '+title(revokeTarget)+'?';$('revoke-dialog').showModal();});
$('cancel-revoke').addEventListener('click',()=>{$('revoke-dialog').close();revokeTarget=null;});
$('confirm-revoke').addEventListener('click',()=>{const target=revokeTarget;if(target){sessions[target].state='revoked';sessions[target].notice=title(target)+' access ended. A new host approval is required.';}$('revoke-dialog').close();revokeTarget=null;render();$('primary-action').focus();});
$('revoke-dialog').addEventListener('cancel',()=>{revokeTarget=null;});
document.querySelectorAll('[data-scenario]').forEach(button=>button.addEventListener('click',()=>{
  const state={approve:'ready',deny:'denied',expire:'expired',network:'disconnected','host-revoke':'revoked'}[button.dataset.scenario];
  transition(state);
}));
$('reset').addEventListener('click',()=>{sessions.alpha=fresh();sessions.beta=fresh();selected='alpha';render();});
$('settings').addEventListener('click',()=>{const show=$('preferences').hidden;$('preferences').hidden=!show;$('settings').setAttribute('aria-expanded',String(show));});
$('captions').addEventListener('change',()=>{$('live-status').textContent='Essential access and input labels stay visible. Caption preferences would apply to supported content.';});
// TV concept: arrows move spatially among visible controls; Enter uses native buttons.
// Escape closes a dialog first or returns focus to the selected session; never revokes silently.
document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&!$('revoke-dialog').open){document.querySelector('[data-session="'+selected+'"]').focus();return;}
  if(layout!=='tv'||!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.key)||$('revoke-dialog').open)return;
  const controls=[...document.querySelector('.shell').querySelectorAll('button:not(:disabled),input')].filter(el=>el.getClientRects().length);
  if(!controls.includes(document.activeElement))return;
  const rect=document.activeElement.getBoundingClientRect(), x=rect.x+rect.width/2, y=rect.y+rect.height/2;
  const ranked=controls.filter(el=>el!==document.activeElement).map(el=>{const r=el.getBoundingClientRect(),dx=r.x+r.width/2-x,dy=r.y+r.height/2-y;const forward=event.key==='ArrowRight'?dx>1:event.key==='ArrowLeft'?dx<-1:event.key==='ArrowDown'?dy>1:dy<-1;return {el,forward,score:(event.key==='ArrowRight'||event.key==='ArrowLeft')?Math.abs(dx)+Math.abs(dy)*3:Math.abs(dy)+Math.abs(dx)*3};}).filter(v=>v.forward).sort((a,b)=>a.score-b.score);
  if(ranked.length){event.preventDefault();ranked[0].el.focus();}
});
render();
