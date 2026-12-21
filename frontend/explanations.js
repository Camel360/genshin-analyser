import {api,escape} from './ui.js';
const $=s=>document.querySelector(s);
export function initExplanations(getSetup) {
  let response=null,candidate=null,generation=0,returnFocus=null;
  const dialog=$('#explanation-dialog');
  const payload=()=>({...getSetup(),candidate,other_candidate:$('#explanation-other').value||null,question:$('#explanation-question').value.trim()||'Why this candidate?',
    provider:$('#explanation-provider').value,cloud_consent:$('#cloud-consent').checked});
  function providerChanged() { $('#cloud-consent-panel').hidden=$('#explanation-provider').value!=='openai'; $('#cloud-consent').checked=false; }
  $('#explanation-provider').addEventListener('change',providerChanged);
  $('#close-explanation').addEventListener('click',()=>dialog.close());
  dialog.addEventListener('close',()=>{++generation;$('#cloud-consent').checked=false;if(returnFocus?.isConnected)returnFocus.focus();});
  $('#results').addEventListener('click',async event=>{
    const button=event.target.closest('[data-explain]');if(!button || !response) return;
    candidate=button.dataset.explain;returnFocus=button;++generation;
    $('#explanation-title').textContent='Ask about '+button.dataset.name;
    $('#explanation-other').innerHTML='<option value="">No comparison</option>'+response.results.filter(r=>r.character.key!==candidate).map(r=>`<option value="${escape(r.character.key)}">${escape(r.character.name)}</option>`).join('');
    $('#explanation-question').value='Why does this candidate rank here?';$('#explanation-history').replaceChildren();$('#explanation-preview').textContent='Review the result summary here before using an optional provider.';
    $('#explanation-provider').value='deterministic';providerChanged();dialog.showModal();$('#explanation-question').focus();
  });
  document.querySelectorAll('[data-question]').forEach(button=>button.addEventListener('click',()=>{ $('#explanation-question').value=button.dataset.question;$('#explanation-question').focus(); }));
  $('#preview-explanation').addEventListener('click',async()=>{
    const request=generation;
    try {const evidence=await api('/api/explanations/context',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});
      if(request===generation)$('#explanation-preview').textContent=JSON.stringify(evidence,null,2);
    }catch(error){if(request===generation)$('#explanation-preview').textContent=error.message;}
  });
  $('#explanation-form').addEventListener('submit',async event=>{
    event.preventDefault();const body=payload();if(!body.question) return;
    if(body.provider==='openai' && !body.cloud_consent){$('#explanation-status').textContent='Choose whether to send this summary and question to OpenAI for this reply.';return;}
    const request=++generation;$('#send-explanation').disabled=true;$('#explanation-status').textContent='Preparing a grounded reply…';
    // Consent is per reply and is never saved or reused automatically.
    $('#cloud-consent').checked=false;
    try {const data=await api('/api/explanations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
      if(request!==generation)return;
      const item=document.createElement('article');item.className='conversation-turn';
      const question=document.createElement('h3');question.textContent=body.question;
      const badge=document.createElement('p');badge.className='helper';badge.textContent=data.label;
      const text=document.createElement('p');text.className='explanation-text';text.textContent=data.text;
      item.append(question,badge,text);$('#explanation-history').append(item);
      while($('#explanation-history').children.length>6)$('#explanation-history').firstElementChild.remove();
      $('#explanation-preview').textContent=JSON.stringify(data.evidence,null,2);
      $('#explanation-status').textContent=data.notice||'Reply grounded in the current setup. Rankings were not changed.';
      $('#explanation-sources').innerHTML=data.sources.map(s=>`<a href="${escape(s.url)}" target="_blank" rel="noreferrer">${escape(s.name)} ↗</a>`).join('');
    }catch(error){if(request===generation)$('#explanation-status').textContent=error.message;}
    finally{if(request===generation)$('#send-explanation').disabled=false;}
  });
  api('/api/explanations/providers').then(status=>{
    $('#explanation-provider option[value="ollama"]').disabled=!status.ollama_configured;
    $('#explanation-provider option[value="openai"]').disabled=!status.openai_configured;
    $('#provider-status').textContent=`Local model: ${status.ollama_configured?'configured':'not configured'}. Cloud: ${status.openai_configured?'configured, opt-in per reply':'disabled'}. No connection test or model download performed.`;
  }).catch(()=>$('#provider-status').textContent='Provider status unavailable. Deterministic explanations still work.');
  return {setResults(data){response=data;},invalidate(){response=null;++generation;if(dialog.open){dialog.close();$('#explanation-status').textContent='Setup changed. Open a candidate again for current evidence.';}$('#send-explanation').disabled=false;}};
}
