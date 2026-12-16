const form = document.querySelector('form');
const byId = id => document.getElementById(id);
let snapshot;
function append(parent, tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  parent.append(node);
  return node;
}
function clearResults() {
  snapshot = null;
  byId('export').disabled = true;
  for (const id of ['summary','stats','records','title','msg']) byId(id).replaceChildren();
}
async function request(action) {
  clearResults();
  byId('msg').textContent = 'Working…';
  const data = Object.fromEntries(new FormData(form));
  data.action = action;
  for (const item of form.elements) item.disabled = true;
  try {
    const response = await fetch('/api', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Request failed');
    byId('title').textContent = result.title;
    byId('summary').textContent = result.summary;
    for (const [name,value] of Object.entries(result.stats)) {
      const card = append(byId('stats'),'article','');
      append(card,'small',name);
      append(card,'strong',value);
    }
    for (const [title,description,score] of result.rows) {
      const card = append(byId('records'),'article','');
      append(card,'h3',title);
      append(card,'p',description);
      if (typeof score === 'number') {
        const bar = append(card,'progress','');
        bar.setAttribute('aria-label',title);
        bar.max = 1;
        bar.value = score;
      }
    }
    snapshot = result;
    byId('export').disabled = false;
    byId('msg').textContent = 'Complete';
  } catch (e) {
    byId('msg').textContent = e.message;
    byId('title').textContent = 'Check your input';
  } finally {
    for (const item of form.elements) item.disabled = false;
  }
}
form.onsubmit = event => {
  event.preventDefault();
  request(event.submitter?.value || form.querySelector('button').value);
};
form.oninput = () => {
  clearResults();
  byId('title').textContent = 'Ready';
};
byId('export').onclick = () => {
  if (!snapshot) return;
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(snapshot,null,2)], {type:'application/json'}));
  link.download = document.title + '.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};
request(form.dataset.initial || form.querySelector('button').value);
