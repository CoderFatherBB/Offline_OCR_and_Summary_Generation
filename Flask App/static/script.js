const file = document.querySelector('#file-input');
const extracted = document.querySelector('#extracted');
const context = document.querySelector('#context');
const generate = document.querySelector('#generate');
const summary = document.querySelector('#summary');
const status = document.querySelector('#status');
let busy = false;

function setBusy(value) {
  busy = value;
  file.disabled = busy;
  generate.disabled = busy || !extracted.value.trim();
}

function setStatus(message, isError = false) {
  status.textContent = message;
  status.classList.toggle('error', isError);
}

async function post(url, form) {
  const response = await fetch(url, form);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
}

file.addEventListener('change', async () => {
  if (!file.files.length) return;

  setBusy(true);
  extracted.value = '';
  summary.textContent = 'The generated summary will appear here.';
  setStatus('Extracting text…');
  const form = new FormData();
  form.append('file', file.files[0]);
  try {
    const data = await post('/process', { method: 'POST', body: form });
    extracted.value = data.extracted_text;
    setStatus(data.extracted_text.trim() ? 'Text extracted. Review it before summarizing.' : 'No text found. Try a clear image or a document with selectable text.');
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    setBusy(false);
  }
});

extracted.addEventListener('input', () => { generate.disabled = busy || !extracted.value.trim(); });

generate.addEventListener('click', async () => {
  const text = extracted.value;
  setBusy(true);
  summary.textContent = 'Summarizing…';
  setStatus('Generating a summary on this machine…');
  try {
    const data = await post('/summarize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ocr_text: text, context: context.value })
    });
    summary.textContent = data.summary;
    setStatus('Summary generated. Check it against the extracted text.');
  } catch (error) {
    summary.textContent = 'No summary generated.';
    setStatus(error.message, true);
  } finally {
    setBusy(false);
  }
});
