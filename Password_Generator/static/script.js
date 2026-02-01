// Simple client-side utilities: copy, AJAX generate, and a basic strength meter

function copyToClipboard(text){
  if(!text) return;
  navigator.clipboard.writeText(text).then(()=>{
    alert('Password copied to clipboard');
  }, ()=>{
    alert('Copy failed');
  });
}

function scorePassword(pwd){
  // Very simple heuristic: length + variety
  let score = 0;
  if(!pwd) return 0;
  score += Math.min(pwd.length, 30) * 2; // up to 60 pts
  if(/[a-z]/.test(pwd)) score += 10;
  if(/[A-Z]/.test(pwd)) score += 10;
  if(/[0-9]/.test(pwd)) score += 10;
  if(/[^A-Za-z0-9]/.test(pwd)) score += 10;
  return Math.min(score, 100);
}

function updateStrength(pwd){
  const score = scorePassword(pwd);
  const bar = document.getElementById('strength-bar');
  const label = document.getElementById('strength-label');
  bar.style.width = score + '%';
  if(score < 40){
    bar.style.background = '#d62828';
    label.textContent = 'Weak';
  } else if(score < 75){
    bar.style.background = '#f4a261';
    label.textContent = 'Okay';
  } else {
    bar.style.background = '#2a9d8f';
    label.textContent = 'Strong';
  }
}

document.getElementById('copy-btn').addEventListener('click', function(){
  copyToClipboard(document.getElementById('password').value);
});

// AJAX generation
document.getElementById('generate-ajax').addEventListener('click', function(){
  const length = Number(document.getElementById('length').value) || 12;
  const uppercase = document.getElementById('uppercase').checked;
  const numbers = document.getElementById('numbers').checked;
  const special = document.getElementById('special').checked;

  fetch('/api/generate', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({length, uppercase, numbers, special})
  })
  .then(r => r.json())
  .then(data => {
    if(data.password){
      document.getElementById('password').value = data.password;
      updateStrength(data.password);
    } else if(data.error) {
      alert('Error: ' + data.error);
    }
  }).catch(err => alert('Request failed'));
});

// Update strength when password field changes manually
const pwdInput = document.getElementById('password');
pwdInput && pwdInput.addEventListener('input', (e) => updateStrength(e.target.value));
