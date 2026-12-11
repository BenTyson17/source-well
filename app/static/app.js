const $ = selector => document.querySelector(selector);
const fileInput = $('#file-input');
const dropzone = $('#dropzone');
let toastTimer;

function toast(message) {
  const node = $('#toast'); node.textContent = message; node.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => node.classList.remove('show'), 2800);
}
function setChatMode() { $('#hero').hidden = true; $('#chat').hidden = false; }

async function restoreChatHistory() {
  const response = await fetch('/api/chat/history');
  if (!response.ok) throw new Error('Could not load chat history.');
  const { turns = [] } = await response.json();
  if (!turns.length) return;
  setChatMode();
  for (const turn of turns) {
    addMessage('user', turn.question);
    addMessage('assistant', turn.answer, turn.sources || []);
  }
}

async function refreshDocuments() {
  const response = await fetch('/api/documents');
  const { documents = [] } = await response.json();
  $('#doc-count').textContent = documents.length;
  const list = $('#documents'); list.replaceChildren();
  if (!documents.length) {
    const empty = document.createElement('p'); empty.className = 'empty-docs';
    empty.innerHTML = 'Documents you add<br>will appear here.'; list.append(empty); return;
  }
  for (const docInfo of documents) {
    const row = document.createElement('div'); row.className = 'doc';
    const badge = document.createElement('span'); badge.className = 'doc-badge';
    badge.textContent = docInfo.name.split('.').pop().slice(0, 3).toUpperCase();
    const name = document.createElement('span'); name.className = 'doc-name'; name.title = docInfo.name; name.textContent = docInfo.name;
    const remove = document.createElement('button'); remove.className = 'delete-doc'; remove.type = 'button'; remove.textContent = '×';
    remove.setAttribute('aria-label', `Remove ${docInfo.name}`);
    remove.addEventListener('click', async () => {
      const response = await fetch(`/api/documents/${encodeURIComponent(docInfo.id)}`, { method: 'DELETE' });
      if (!response.ok) { toast('Could not remove this document.'); return; }
      await refreshDocuments(); toast('Document removed.');
    });
    row.append(badge, name, remove); list.append(row);
  }
}

async function uploadFiles(files) {
  const note = $('#mode-note'); const previousNote = note.textContent;
  for (const file of files) {
    note.textContent = `Reading and indexing ${file.name} locally…`;
    const body = new FormData(); body.append('file', file);
    try {
      const response = await fetch('/api/documents', { method: 'POST', body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Upload failed.');
      toast(`${data.document.name} added · ${data.document.chunks} passages`);
    } catch (error) { toast(`${file.name}: ${error.message}`); }
  }
  await refreshDocuments(); note.textContent = previousNote;
}

$('#browse').addEventListener('click', () => fileInput.click());
$('#attach').addEventListener('click', () => fileInput.click());
dropzone.addEventListener('click', event => { if (!event.target.closest('button')) fileInput.click(); });
fileInput.addEventListener('change', () => { uploadFiles([...fileInput.files]); fileInput.value = ''; });
for (const eventName of ['dragenter', 'dragover']) dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.add('drag'); });
for (const eventName of ['dragleave', 'drop']) dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.remove('drag'); });
dropzone.addEventListener('drop', event => uploadFiles([...event.dataTransfer.files]));

function addMessage(role, text, sources = []) {
  const row = document.createElement('div'); row.className = `message ${role}`;
  if (role === 'assistant') { const avatar = document.createElement('span'); avatar.className = 'avatar'; avatar.textContent = '✳'; row.append(avatar); }
  const bubble = document.createElement('div'); bubble.className = 'bubble';
  if (role === 'user') {
    bubble.textContent = text;
    const avatar = document.createElement('span'); avatar.className = 'avatar'; avatar.textContent = 'B'; row.append(bubble, avatar);
  } else {
    const answer = document.createElement('span'); answer.className = 'answer-text';
    const citationButtons = [];
    const parts = text.split(/(\[\d+\])/g);
    for (const part of parts) {
      const match = part.match(/^\[(\d+)\]$/);
      if (!match) { answer.append(document.createTextNode(part)); continue; }
      const citation = document.createElement('button'); citation.type = 'button'; citation.className = 'citation-chip';
      citation.textContent = part; citation.setAttribute('aria-label', `Show source ${match[1]}`);
      citationButtons.push([citation, Number(match[1])]); answer.append(citation);
    }
    bubble.append(answer);
    row.append(bubble);
    if (sources.length) {
      const sourceList = document.createElement('div'); sourceList.className = 'source-list';
      for (const source of sources) {
        const card = document.createElement('details'); card.className = 'source-card'; card.id = `source-${source.number}`;
        const title = document.createElement('summary'); title.textContent = `Source ${source.number}`;
        const excerpt = document.createElement('p'); excerpt.textContent = source.text;
        card.append(title, excerpt); sourceList.append(card);
      }
      bubble.append(sourceList);
      for (const [button, number] of citationButtons) button.addEventListener('click', () => {
        const target = bubble.querySelector(`#source-${number}`);
        if (target) { target.open = true; target.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
      });
    }
  }
  $('#messages').append(row); row.scrollIntoView({ behavior: 'smooth', block: 'nearest' }); return row;
}

$('#question-form').addEventListener('submit', async event => {
  event.preventDefault();
  const input = $('#question'); const question = input.value.trim(); if (!question) return;
  if (!Number($('#doc-count').textContent)) { toast('Add at least one document first.'); return; }
  setChatMode(); addMessage('user', question); input.value = ''; $('#send').disabled = true;
  const loading = addMessage('assistant', 'Searching your sources…'); loading.querySelector('.bubble').classList.add('typing');
  try {
    const response = await fetch('/api/chat', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ question }) });
    const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'The request failed.');
    loading.remove(); addMessage('assistant', data.answer, data.sources);
  } catch (error) { loading.remove(); addMessage('assistant', error.message); }
  finally { $('#send').disabled = false; }
});

$('#clear-history').addEventListener('click', async () => {
  try {
    const response = await fetch('/api/chat/history', { method: 'DELETE' });
    if (!response.ok) throw new Error('Could not clear the conversation.');
    $('#messages').replaceChildren(); $('#chat').hidden = true; $('#hero').hidden = false;
    toast('Conversation cleared.');
  } catch (error) { toast(error.message); }
});

document.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => { $('#question').value = button.dataset.question; $('#question').focus(); }));
refreshDocuments().then(restoreChatHistory).catch(() => toast('Could not connect to the server. Refresh after starting it.'));
fetch('/api/status').then(response => response.json()).then(status => {
  $('#mode-note').textContent = status.generation === 'openai' ? `Hybrid search · generated with ${status.model} · citations open source passages.` : 'Hybrid search · cited extractive answers · no API key or credits needed. First upload downloads a small local embedding model.';
}).catch(() => {});
