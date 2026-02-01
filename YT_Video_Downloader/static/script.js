document.getElementById('fetch').addEventListener('click', function(){
  const url = document.getElementById('url').value.trim();
  if(!url){ alert('Enter a URL'); return }
  const btn = this; btn.disabled = true; btn.textContent = 'Fetching...'
  fetch('/api/formats', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({url})})
    .then(r=>r.json())
    .then(js=>{
      btn.disabled = false; btn.textContent = 'Fetch formats'
      const sel = document.getElementById('format-select'); sel.innerHTML = '';
      if(js.error){ alert('Error: '+js.error); return }
      const fmts = js.formats || [];
      const addOpt = (id, txt)=>{
        const o = document.createElement('option'); o.value = id; o.textContent = txt; sel.appendChild(o)
      }
      addOpt('', 'Auto (best)')
      fmts.forEach(f=>{
        let label = `${f.format_id} — ${f.ext} ${f.resolution || ''}`
        if(f.note) label += ` (${f.note})`
        addOpt(f.format_id, label)
      })
    })
    .catch(e=>{btn.disabled=false;btn.textContent='Fetch formats'; alert('Request failed')})
})



// browse-local button (open OS folder dialog on server)
document.getElementById('browse').addEventListener('click', function(){
  fetch('/api/browse')
    .then(r=>r.json())
    .then(j=>{
      if(j.error){ alert('Error: ' + j.error); return }
      if(j.ok && j.path){
        document.getElementById('outdir').value = j.path;
        document.getElementById('absolute-input').value = '1';
        // Inform the user
        alert('Selected folder: ' + j.path + '\n(absolute path will be used for download)');
      }
    })
    .catch(()=>alert('Browse failed'));
});

// download button feedback
document.getElementById('main-form').addEventListener('submit', function(e){
  document.getElementById('download-btn').disabled = true;
  document.getElementById('spinner').classList.remove('d-none');
})
