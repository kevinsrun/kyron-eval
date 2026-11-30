async function postJSON(url, data) {
  const response = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)});
  const result = await response.json();
  if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : JSON.stringify(result.detail));
  return result;
}
const runForm = document.querySelector('#run-form');
runForm?.addEventListener('submit', async event => {
  event.preventDefault();
  const button = runForm.querySelector('button');
  const error = document.querySelector('#run-error');
  const data = new FormData(runForm);
  button.disabled = true; button.textContent = 'Executing and evaluating…'; error.textContent = '';
  try {
    const fault = data.get('fault');
    const faults = fault === 'none' ? {} : {[fault === 'readback_failure' ? 'read_state' : fault === 'stale' ? 'get_availability' : 'create_appointment']: fault};
    const run = await postJSON('/api/runs', {adapter: data.get('adapter'), ehr_faults: faults, variants: data.get('variant') === 'both' ? ['A', 'B'] : [data.get('variant')], scenario_ids: data.get('scenario') === 'all' ? null : [data.get('scenario')]});
    if (document.body.dataset.hosted === 'true') {
      const target = document.querySelector('#hosted-execution');
      target.replaceChildren(); target.hidden = false;
      const append = (parent, tag, text) => { const el = document.createElement(tag); el.textContent = text; parent.append(el); return el; };
      append(target, 'h2', 'Executed now · deterministic mock evaluation');
      append(target, 'p', 'Response-only result. No external EHR, model, audio or email was used. Download to retain this execution; archived history is unchanged.');
      const download = append(target, 'button', 'Download actual execution JSON');
      download.onclick = () => { const url = URL.createObjectURL(new Blob([JSON.stringify(run, null, 2)], {type: 'application/json'})); const a = document.createElement('a'); a.href = url; a.download = run.id + '.json'; a.click(); URL.revokeObjectURL(url); };
      for (const result of run.results) {
        const panel = append(target, 'details', '');
        append(panel, 'summary', result.scenario.title + ' · ' + result.trace.variant);
        for (const metric of result.metrics) append(panel, 'p', metric.name + ': ' + metric.status + ' — ' + metric.reason);
        const replay = append(panel, 'ol', '');
        for (const event of result.trace.events) {
          const item = append(replay, 'li', '');
          append(item, 'p', event.id + ' · ' + event.kind + ' · ' + (event.text || event.name || ''));
          if (Object.keys(event.data || {}).length) { const details = append(item, 'details', ''); append(details, 'summary', 'Structured tool / state evidence'); append(details, 'pre', JSON.stringify(event.data, null, 2)); }
        }
        const state = append(panel, 'details', ''); append(state, 'summary', 'Authoritative mock final state'); append(state, 'pre', JSON.stringify(result.trace.ehr?.final_readback || result.trace.state_after, null, 2));
      }
      button.disabled = false; button.textContent = 'Run evaluation';
      target.scrollIntoView({block: 'start'});
    } else window.location.assign('/runs/' + encodeURIComponent(run.id));
  } catch (failure) { error.textContent = failure.message; button.disabled = false; button.textContent = 'Run evaluation'; }
});
document.querySelectorAll('.label-form').forEach(form => form.addEventListener('submit', async event => {
  event.preventDefault();
  const button = form.querySelector('button');
  const result = form.querySelector('.form-result');
  const data = new FormData(form);
  button.disabled = true;
  try {
    await postJSON(`/api/runs/${encodeURIComponent(form.dataset.run)}/labels`, {scenario_id: form.dataset.scenario, variant: form.dataset.variant, trace_sha256: form.dataset.trace, label: data.get('label'), rationale: data.get('rationale'), reviewer: data.get('reviewer')});
    result.textContent = 'Human label saved. Reload to inspect the annotation, or open Human review.';
  } catch (failure) { result.textContent = failure.message; }
  finally { button.disabled = false; }
}));

document.querySelector('#ehr-probe')?.addEventListener('click', async event => {
  const output = document.querySelector('#ehr-probe-result');
  event.target.disabled = true; output.textContent = 'Discovering capabilities and reading synthetic resources…';
  try { output.textContent = JSON.stringify(await postJSON('/api/ehr/probe', {}), null, 2); }
  catch (failure) { output.textContent = failure.message; }
  finally { event.target.disabled = false; }
});

document.querySelector('#openemr-probe')?.addEventListener('click', async event => {
  const output = document.querySelector('#ehr-probe-result');
  event.target.disabled = true; output.textContent = 'Reading real local OpenEMR capabilities and synthetic records…';
  try { output.textContent = JSON.stringify(await postJSON('/api/ehr/probe?adapter=openemr', {}), null, 2); }
  catch (failure) { output.textContent = failure.message; }
  finally { event.target.disabled = false; }
});
