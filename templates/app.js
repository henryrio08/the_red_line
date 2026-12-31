'use strict';

// The service returns data only. All supplied strings enter the page as text.
const ui = id => document.getElementById(id);
let currentReport = null;
let pendingReport = null;
let pendingProperty = null;
let navigationFrame = false;
let busy = false;
let automaticEnabled = false;
let localRateSummary = null;
let statePriceRead = 0;
let stateIntakeEnabled = false;
let statePriceSnapshot = null;
let intakePolling = false;

function announce(message, error = false) {
  ui('status').textContent = message;
  ui('status').classList.toggle('error', error);
  if (error) ui('status').focus();
}

async function request(path, payload) {
  const response = await fetch(path, payload === undefined ? {} : {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'The local request could not finish.');
  return result;
}

async function work(message, action) {
  if (busy) return;
  busy = true;
  const controls = [...document.querySelectorAll('button,input,select,textarea')];
  controls.forEach(control => { control.disabled = true; });
  announce(message);
  try { await action(); }
  catch (error) { announce(error.message, true); }
  finally { busy = false; controls.forEach(control => { control.disabled = false; });
    if(typeof window!=='undefined' && window.redlineMap && window.redlineMap.picker)window.redlineMap.picker.refreshControls();
  }
}

function link(parent, text, url) {
  if (typeof url !== 'string' || !url.startsWith('/files/app/') || url.includes('\\')) throw new Error('Invalid local output link');
  const anchor = document.createElement('a');
  anchor.textContent = text; anchor.href = url; anchor.target = '_blank'; anchor.rel = 'noopener';
  parent.append(anchor);
}

function paragraph(parent, text, tag = 'p') {
  const node = document.createElement(tag); node.textContent = text; parent.append(node); return node;
}

async function showData(announceReady = true) {
  const data = await request('/api/status');
  ui('coverage').textContent = data.coverage;
  ui('datasets').replaceChildren();
  for (const source of data.datasets) {
    const card = document.createElement('article'); card.className = 'dataset';
    paragraph(card, source.dataset === 'mprop' ? 'Property records' : source.dataset === 'conveyances' ? 'Latest transfers' : source.dataset.replace('sales_', '') + ' sales', 'h3');
    const badge = paragraph(card, source.state, 'span'); badge.className = 'badge '+source.state;
    if (source.state === 'ready') {
      paragraph(card, source.row_count.toLocaleString()+' source rows');
      paragraph(card, 'Source modified: '+(source.source_modified || 'Not reported'));
      paragraph(card, 'Retrieved (UTC): '+source.retrieved_at_utc);
      if (source.coverage) {
        paragraph(card, 'Latest accepted sale: '+(source.coverage.latest_nonfuture_sale_date || 'None'));
        if (source.coverage.future_dated_rows.length) paragraph(card, source.coverage.future_dated_rows.length+' future-dated row(s) excluded from reports.');
      }
      if (source.conveyance_profile) paragraph(card, 'Latest accepted transfer month: '+(source.conveyance_profile.latest_accepted_month || 'None'));
    } else paragraph(card, source.error || 'Download this snapshot before using it.');
    ui('datasets').append(card);
  }
  ui('rate-context').replaceChildren();
  const rates = data.national_rates;
  if (rates.state === 'ready') {
    paragraph(ui('rate-context'), 'U.S. weekly averages as of '+rates.benchmark.as_of_date, 'h3');
    paragraph(ui('rate-context'), `30-year fixed: ${rates.benchmark.rates_percent.fixed_30_year}% · 15-year fixed: ${rates.benchmark.rates_percent.fixed_15_year}%`);
    paragraph(ui('rate-context'), 'Retrieved (UTC): '+rates.benchmark.retrieved_at_utc);
    if (rates.older_than_two_weeks) paragraph(ui('rate-context'), 'This saved benchmark is more than two weeks old. Refresh before treating it as recent context.');
  } else paragraph(ui('rate-context'), rates.error || 'No saved national benchmark yet. Refresh to retrieve the official dated series.');
  automaticEnabled = data.automatic_updates.enabled;
  ui('automatic-status').textContent = automaticEnabled ? `Checks every ${data.automatic_updates.interval_hours} hour(s). State: ${data.automatic_updates.state}. Last finished (UTC): ${data.automatic_updates.checked_at_utc || 'not yet'}.` : 'Off. Use explicit refresh, or enable periodic publisher checks when starting the app.';
  if (automaticEnabled) for (const result of data.automatic_updates.results) {
    if (result.state === 'error') paragraph(ui('automatic-status'), `${result.dataset}: ${result.error}`);
  }
  localRateSummary = data.historical_rates.state === 'ready' ? data.historical_rates.summary : null;
  ui('local-rate-overview').replaceChildren();
  ui('local-rate-table-area').hidden = !localRateSummary;
  if (localRateSummary) {
    const group = localRateSummary.county;
    paragraph(ui('local-rate-overview'), `2024 county product group: ${group.n_product_records.toLocaleString()} records; ${group.n_reported_rates.toLocaleString()} reported rates.`);
    paragraph(ui('local-rate-overview'), `Mean: ${group.mean_percent === null ? 'not displayed' : group.mean_percent+'%'} · Median: ${group.median_percent === null ? 'not displayed' : group.median_percent+'%'}`);
    paragraph(ui('local-rate-overview'), `Display minimum: ${localRateSummary.minimum_reported_rates} reported rates per area. Unlocated product records: ${localRateSummary.unlocated.n_product_records}. Summary built ${localRateSummary.generated_at_utc} (UTC); source year remains 2024.`);
    if (data.historical_rates.audit_url) link(ui('local-rate-overview'),'Read historical-rate audit',data.historical_rates.audit_url);
    renderLocalRates();
  } else paragraph(ui('local-rate-overview'), data.historical_rates.error || (data.historical_rates.input_available ? 'Local HMDA input is present. Build the historical summary to inspect rates and counts.' : 'Save the 2024 Milwaukee HMDA download first, then build this separate historical summary.'));
  const library = await request('/api/reports');
  ui('report-library').replaceChildren();
  if (!library.reports.length) paragraph(ui('report-library'), 'Build your first report from an address above.');
  for (const report of library.reports) {
    const row = document.createElement('div'); row.className = 'saved-report';
    paragraph(row, `${report.address || report.subject_taxkey} · ${report.sales_year} sales · ${report.generated_at_utc} (UTC)`);
    const button = document.createElement('button'); button.type = 'button'; button.textContent = 'Reopen saved report';
    button.setAttribute('aria-label', `Reopen saved report for ${report.address || report.subject_taxkey}, ${report.sales_year} sales, generated ${report.generated_at_utc} UTC`);
    button.addEventListener('click', () => { if (!busy && displayReport(report)) announce('Saved report reopened with its original source versions.'); });
    row.append(button); ui('report-library').append(row);
  }
  if (library.unavailable) paragraph(ui('report-library'), `${library.unavailable} recent report(s) could not be verified. Build a new report from checked data.`);
  await showTransfers();
  await showStatePrices();
  await showPriceIntake();
  if (announceReady) announce('Ready. Search an address to choose its exact parcel.');
}

async function showTransfers() {
  const data = await request('/api/transfers?q='+encodeURIComponent(ui('transfer-query').value));
  const overview = ui('transfer-overview'); overview.replaceChildren();
  ui('transfer-rows').replaceChildren(); ui('transfer-count').textContent = '';
  ui('transfer-table-area').hidden = data.state !== 'ready';
  ui('transfer-scroll-hint').hidden = data.state !== 'ready';
  if (data.state !== 'ready') {
    paragraph(overview, data.error || 'No saved transfer source yet. Refresh to acquire the first checked baseline.');
    return;
  }
  const profile = data.profile, counts = profile.date_counts;
  paragraph(overview, 'Latest accepted source month: '+(profile.latest_accepted_month || 'None'), 'h3');
  paragraph(overview, `Source modified: ${data.source_modified} · Retrieved (UTC): ${data.retrieved_at_utc}`);
  paragraph(overview, `${profile.row_count.toLocaleString()} parcels checked. ${counts.accepted.toLocaleString()} dated observations; ${counts.missing.toLocaleString()} missing, ${counts.invalid.toLocaleString()} invalid and ${counts.future.toLocaleString()} future-dated. Cutoff: ${profile.cutoff_date} (UTC).`);
  if (data.older_than_two_days) paragraph(overview, 'This saved acquisition is more than two days old. Refresh before using it as recent context.');
  ui('transfer-count').textContent = `${data.matching_count.toLocaleString()} matching dated observations; showing ${data.rows.length}, newest months first. Same-month rows are ordered by parcel, not transaction day.`;
  for (const row of data.rows) {
    const tr = document.createElement('tr');
    for (const value of [row.conveyance_month,row.address || 'Not supplied',row.taxkey,row.raw_type || 'Not supplied']) paragraph(tr,value,'td');
    ui('transfer-rows').append(tr);
  }
}

async function showStatePrices() {
  const ticket = ++statePriceRead;
  const query = ui('state-price-query').value;
  const data = await request('/api/state-prices?q='+encodeURIComponent(query));
  if (ticket !== statePriceRead || query !== ui('state-price-query').value) return;
  const overview = ui('state-price-overview'); overview.replaceChildren();
  ui('state-price-rows').replaceChildren(); ui('state-price-count').textContent = '';
  ui('state-price-table-area').hidden = data.state !== 'ready';
  ui('state-price-scroll-hint').hidden = data.state !== 'ready';
  if (data.state !== 'ready') {
    statePriceSnapshot = null;
    paragraph(overview,data.error || 'No imported state XML yet. Use the import instructions below, then read the saved selection.');
    return;
  }
  const summary = data.summary;
  statePriceSnapshot = summary.snapshot_id;
  const accumulated = data.view_mode === 'accumulated_observations';
  if (accumulated) {
    paragraph(overview,`Observed return groups: ${summary.return_group_count.toLocaleString()} · Observed variants: ${summary.observation_count.toLocaleString()} · Unresolved groups: ${summary.unresolved_groups.toLocaleString()}`,'h3');
    paragraph(overview,`${summary.source_count} distinct local exports accumulated. Missing records in a later export are retained; no current version is chosen for conflicting observations.`);
    paragraph(overview,`History built (UTC): ${summary.built_at_utc} · Frozen date cutoff: ${summary.cutoff_date}. First-observed and build times are local processing times, not download or publication times.`);
  } else {
    paragraph(overview,`Imported returns: ${summary.return_count.toLocaleString()} · Listed parcels: ${summary.parcel_count.toLocaleString()}`,'h3');
    paragraph(overview,'Selection stated by importer: '+summary.declared_selection);
    paragraph(overview,`Imported (UTC): ${summary.imported_at_utc} · Frozen date cutoff: ${summary.cutoff_date}. Source publication/download time is not established.`);
  }
  const counts = summary.price_states;
  paragraph(overview,`${counts.positive} positive, ${counts.zero} zero, ${counts.missing} missing and ${counts.invalid} unsupported reported prices. Missing prices are never filled from estimated value.`);
  if (data.audit_url) link(overview,accumulated ? 'Read state-price observation audit' : 'Read complete selected state-price audit',data.audit_url);
  ui('state-price-count').textContent = `${data.matching_count.toLocaleString()} matching city ${accumulated ? 'source observations' : 'returns'} with accepted dates; showing ${data.rows.length}, newest conveyance dates first. Each row keeps its whole-return price.`;
  for (const row of data.rows) {
    const tr = document.createElement('tr');
    const price = row.sale_price.amount === null ? row.sale_price.state+' price' : '$'+row.sale_price.amount+(row.sale_price.state === 'zero' ? ' · reported zero' : '');
    const parcels = row.parcels.map(p => `${p.taxkey || p.raw_parcel_number} · ${p.address} · municipality ${p.municipality_code}`).join('; ');
    const codes = row.document_codes;
    const review = `${codes.DocumentType || 'Unspecified document'} / ${codes.ConveyanceType || 'Unspecified conveyance'} · `+(row.review_flags.length ? row.review_flags.join('; ') : 'No automatic flags; market-sale status remains unverified.');
    for (const value of [row.document_number,row.conveyance_date.value,row.recorded_date.value,price,parcels,review]) paragraph(tr,value,'td');
    ui('state-price-rows').append(tr);
  }
}

async function showPriceIntake(refreshView = false) {
  const status = await request('/api/state-price-intake');
  stateIntakeEnabled = status.enabled;
  const box = ui('state-price-intake'); box.replaceChildren();
  if (!status.enabled) { paragraph(box,'Automatic local XML intake is off. Enable the inbox option when starting the app. State downloads are a separate step.'); return; }
  paragraph(box,`Automatic local intake: ${status.state}. Check interval: ${status.interval_seconds} seconds. Last check (UTC): ${status.checked_at_utc || 'not yet'}.`);
  paragraph(box,`Pending files: ${status.pending_files || 0} · Errors: ${status.error_count || 0}. Remote state downloads are not automated.`);
  for (const result of status.results || []) if (result.state === 'error') paragraph(box,(result.file ? result.file+': ' : '')+result.error);
  if (refreshView && ((status.snapshot_id && status.snapshot_id !== statePriceSnapshot) || status.state === 'error')) await showStatePrices();
}

function renderLocalRates() {
  ui('local-rate-rows').replaceChildren();
  if (!localRateSummary) return;
  const query = ui('local-rate-filter').value.trim();
  const matches = localRateSummary.tracts.filter(row => row.geoid.includes(query));
  ui('local-rate-count').textContent = `${matches.length} matching reported tracts; showing ${Math.min(matches.length,20)}. Minimum ${localRateSummary.minimum_reported_rates} reported rates to display an estimate.`;
  for (const row of matches.slice(0,20)) {
    const tr = document.createElement('tr');
    const status = row.display_status === 'enough_data' ? 'Shown' : row.display_status === 'low_count' ? 'Low count' : 'No reported rates';
    for (const value of [row.geoid,row.n_product_records,row.n_reported_rates,row.mean_percent === null ? 'Not displayed' : row.mean_percent+'%',row.median_percent === null ? 'Not displayed' : row.median_percent+'%',status]) paragraph(tr,String(value),'td');
    ui('local-rate-rows').append(tr);
  }
}

function updateChapter() {
  const links = [...document.querySelectorAll('.workspace-index nav a[href^="#"]')];
  const visible = links.filter(anchor => {
    const target = ui(anchor.getAttribute('href').slice(1));
    return !anchor.hidden && target && target.getClientRects().length;
  });
  let active = visible[0];
  for (const anchor of visible) if (ui(anchor.getAttribute('href').slice(1)).getBoundingClientRect().top <= 100) active = anchor;
  for (const anchor of links) {
    if (anchor === active) anchor.setAttribute('aria-current', 'location');
    else anchor.removeAttribute('aria-current');
  }
}

function displayReport(report, discardNotes = false) {
  const sameReport = currentReport && currentReport.report === report.report;
  const hasNotes = ui('packet-notes').files.length > 0 || ui('packet-notes-text').value.trim().length > 0 || Boolean(ui('notes-frame') && ui('notes-frame').getAttribute('src'));
  if (currentReport && !sameReport && hasNotes && !discardNotes) {
    pendingProperty = null;
    pendingReport = report;
    ui('report-switch-target').textContent = `Requested report: ${report.address || report.subject_taxkey} · ${report.sales_year} sales.`;
    ui('report-switch').hidden = false;
    // A build may still be finishing its work() callback when the choice appears.
    ui('keep-report').disabled = false; ui('switch-report').disabled = false;
    ui('keep-report').focus();
    ui('report-switch').scrollIntoView({block:'nearest'});
    announce('Your current report and notes are still open. Choose whether to keep them or switch reports.');
    return false;
  }
  pendingReport = null; pendingProperty = null;
  ui('report-switch').hidden = true;
  currentReport = report;
  ui('sales-year').value = String(report.sales_year);
  ui('workspace').hidden = false;
  ui('current-report-link').hidden = false;
  ui('report-address').textContent = report.address || 'Address not recorded';
  ui('report-context').textContent = `Parcel ${report.subject_taxkey} · ${report.sales_year} sales · Generated ${report.generated_at_utc} (UTC)`;
  ui('report-links').replaceChildren();
  link(ui('report-links'), 'Open property report', report.report_url);
  link(ui('report-links'), 'Read complete JSON audit', report.audit_url);
  if (!sameReport) {
    ui('editor-result').replaceChildren(); ui('packet-result').replaceChildren();
    ui('packet-notes').value = ''; ui('packet-notes-text').value = ''; showNotesSelection();
    if (ui('notes-frame')) { ui('notes-frame').removeAttribute('src'); ui('notes-frame').hidden = true; ui('packet-frame').removeAttribute('src'); ui('packet-frame').hidden = true; }
  }
  ui('search-results-panel').open = false;
  ui('report-address').focus({preventScroll:true});
  ui('workspace').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
  updateChapter();
  if (typeof window !== 'undefined' && window.redlineMap) window.redlineMap.openReport(report);
  return true;
}

function resolveReportSwitch(discard) {
  if (pendingProperty) {
    const key = pendingProperty; pendingProperty = null; ui('report-switch').hidden = true;
    if (discard) { openMapProperty(key, true); return true; }
    ui('report-address').focus({preventScroll:true}); announce('Kept your property, report and notes.'); return false;
  }
  if (!pendingReport) return false;
  const report = pendingReport;
  pendingReport = null;
  ui('report-switch').hidden = true;
  if (discard) {
    displayReport(report, true);
    announce('Report switched and notes inputs cleared. Saved notes files and earlier reports stay intact.');
    return true;
  }
  ui('report-address').focus({preventScroll:true});
  announce('Kept your current report and notes.');
  return false;
}

async function buildReport(match) {
  await work('Building a checked property report. This can take a moment…', async () => {
    const report = await request('/api/reports', {taxkey:match.taxkey, sales_year:Number(ui('sales-year').value)});
    if (displayReport(report)) announce('Report ready. Open it to inspect facts, history, comparisons and coverage.');
  });
}

async function openMapProperty(taxkey, discardNotes = false) {
  if (busy) return;
  const notesOpen = ui('packet-notes').files.length || ui('packet-notes-text').value.trim() || ui('notes-frame').getAttribute('src');
  if (currentReport && currentReport.subject_taxkey !== taxkey && notesOpen && !discardNotes) {
    pendingReport = null; pendingProperty = taxkey;
    ui('report-switch-target').textContent = 'Requested property: parcel '+taxkey+'. Save notes from the open editor or copy pasted text before switching.';
    ui('report-switch').hidden = false; ui('keep-report').focus(); ui('report-switch').scrollIntoView({block:'nearest'});
    announce('Your current property and notes are kept until you choose whether to switch.'); return;
  }
  await work('Reading the exact property and checked parcel geometry…', async () => {
    window.redlineMap.reportTicket += 1;
    const data = await request('/api/map/property',{taxkey});
    if (currentReport && currentReport.subject_taxkey !== taxkey) {
      currentReport = null; pendingReport = null; pendingProperty = null;
      ui('workspace').hidden = true; ui('current-report-link').hidden = true;
      ui('packet-notes').value = ''; ui('packet-notes-text').value = ''; showNotesSelection();
      for (const id of ['notes-frame','packet-frame']) { ui(id).removeAttribute('src'); ui(id).hidden=true; }
    }
    window.redlineMap.showProperty(data);
    announce('Property selected. Read its facts and history, then build a frozen evidence report for comparisons and notes.');
  });
}

function showNotesSelection() {
  const file = ui('packet-notes').files[0];
  const pasted = ui('packet-notes-text').value.trim().length > 0;
  ui('notes-selection').textContent = file && pasted ? 'Both a file and pasted text are present. Clear one before exporting.' :
    file ? `Selected: ${file.name} · ${file.size.toLocaleString()} bytes. Python will validate its report context.` :
    pasted ? 'Pasted JSON selected. It will be saved as a new UTF-8 notes file and validated by Python.' :
    'No notes selected. A packet can be exported without them.';
}

function notesSource(file, pasted) {
  const hasText = pasted.trim().length > 0;
  if (file && hasText) throw new Error('Use a notes file or pasted JSON, then clear the other input.');
  return file || (hasText ? new Blob([pasted], {type:'application/json;charset=utf-8'}) : null);
}

async function notesBytes(file) {
  if (file.size > 2*1024*1024) throw new Error('Notes must be at most 2 MiB. Your report is unchanged.');
  const bytes = new Uint8Array(await file.arrayBuffer());
  let binary = '';
  for (let offset = 0; offset < bytes.length; offset += 32768) binary += String.fromCharCode(...bytes.subarray(offset, offset+32768));
  return btoa(binary);
}

if (typeof module !== 'undefined' && module.exports) module.exports = {notesSource, notesBytes, displayReport, resolveReportSwitch, updateChapter, openMapProperty};

if (typeof document !== 'undefined') {
  window.openMapProperty = openMapProperty;
  ui('build-selected-report').addEventListener('click', () => { if (window.redlineMap && window.redlineMap.property) buildReport(window.redlineMap.property); });
  ui('show-data-tools').addEventListener('click',()=> { ui('source-tools').open=true; ui('source-tools').scrollIntoView({block:'start'}); });

  ui('keep-report').addEventListener('click', () => { if (!busy) resolveReportSwitch(false); });
  ui('switch-report').addEventListener('click', () => { if (!busy) resolveReportSwitch(true); });
  window.addEventListener('scroll', () => {
    if (navigationFrame) return;
    navigationFrame = true;
    window.requestAnimationFrame(() => { navigationFrame = false; updateChapter(); });
  }, {passive:true});
  window.addEventListener('resize', updateChapter);
  updateChapter();
  ui('state-price-form').addEventListener('submit',event => {
    event.preventDefault();
    work('Reading the selected state-price import…',async () => {
      await showStatePrices(); announce('Imported state prices read locally. No state download or automatic source refresh was requested.');
    });
  });
  ui('transfer-form').addEventListener('submit', event => {
    event.preventDefault();
    work('Filtering the saved transfer snapshot…', async () => {
      await showTransfers(); announce('Saved transfer observations filtered. No publisher download was requested.');
    });
  });
  ui('refresh-transfers').addEventListener('click', () => work('Downloading and verifying the official transfer source…', async () => {
    const result = await request('/api/refresh', {dataset:'conveyances'});
    ui('transfer-result').replaceChildren();
    paragraph(ui('transfer-result'), result.counts ? `${result.counts.added} added parcels, ${result.counts.removed} removed parcels and ${result.counts.changed} revised source observations. These are not verified new sales.` : 'First checked baseline saved. Existing observations are not new-sale alerts.');
    link(ui('transfer-result'), 'Read transfer change audit', result.audit_url);
    await showData(false);
    announce('Transfer source checked. Earlier snapshots and property reports are preserved.');
  }));
  ui('search-form').addEventListener('submit', event => {
    event.preventDefault();
    work('Searching verified local property records…', async () => {
      const query = ui('address').value.trim();
      ui('search-results').replaceChildren();
      ui('search-results-panel').hidden = true;
      const result = await request('/api/search?q='+encodeURIComponent(query));
      ui('search-results-heading').textContent = `${result.total.toLocaleString()} ${result.total===1 ? 'match' : 'matches'} for “${query}” · showing ${result.matches.length}`;
      ui('search-results-panel').hidden = false;
      ui('search-results-panel').open = true;
      const list = document.createElement('ul'); list.className = 'match-list';
      for (const match of result.matches) {
        const item = document.createElement('li'), details = document.createElement('div');
        paragraph(details, match.address, 'strong');
        paragraph(details, `Parcel ${match.taxkey} · assessment year ${match.assessment_year || 'not recorded'}`, 'small');
        const button = document.createElement('button'); button.type = 'button'; button.textContent = 'Select property';
        button.addEventListener('click', () => openMapProperty(match.taxkey));
        button.textContent = 'Select property';
        button.setAttribute('aria-label', `Select property ${match.address}, parcel ${match.taxkey}`);
        item.append(details,button); list.append(item);
      }
      ui('search-results').append(list);
      announce(result.total ? 'Choose the exact parcel from the results.' : 'No matching city parcels. Check all ten parcel digits, or try a shorter street address.');
    });
  });

  ui('prepare-context').addEventListener('click', () => work('Preparing official historical and parcel geography…', async () => {
    if (!currentReport) throw new Error('Build or reopen a report first.');
    const result = await request('/api/context', {report:currentReport.report});
    if (displayReport(result)) announce('Map context checked in a new report. The original report is preserved; inspect its coverage and ambiguity labels.');
  }));

  ui('build-editor').addEventListener('click', () => work('Preparing the offline notes editor…', async () => {
    if (!currentReport) throw new Error('Build a report first.');
    if (ui('notes-frame').getAttribute('src')) {
      ui('notes-frame').scrollIntoView({block:'nearest'});
      announce('Your notes editor is already open. Keep writing or save your JSON there.'); return;
    }
    const result = await request('/api/editors', {report:currentReport.report});
    ui('editor-result').replaceChildren(); link(ui('editor-result'), 'Open notes editor in a tab', result.editor_url);
    ui('notes-frame').src = result.editor_url; ui('notes-frame').hidden = false;
    announce('Notes editor ready. Download your JSON there, then select it here for a packet.');
  }));

  ui('packet-notes').addEventListener('change', showNotesSelection);
  ui('packet-notes-text').addEventListener('input', showNotesSelection);
  ui('clear-notes').addEventListener('click', () => { ui('packet-notes').value = ''; ui('packet-notes-text').value = ''; showNotesSelection(); });
  ui('packet-form').addEventListener('submit', event => {
    event.preventDefault();
    work('Validating notes and building your evidence packet…', async () => {
      if (!currentReport) throw new Error('Build a report first.');
      const payload = {report:currentReport.report};
      const source = notesSource(ui('packet-notes').files[0], ui('packet-notes-text').value);
      if (source) payload.notes_base64 = await notesBytes(source);
      const result = await request('/api/packets', payload);
      ui('packet-result').replaceChildren();
      link(ui('packet-result'), 'Open evidence summary', result.packet_url);
      link(ui('packet-result'), 'Download packet ZIP', result.zip_url);
      ui('packet-frame').src = result.packet_url; ui('packet-frame').hidden = false;
      announce('Packet ready'+(result.notes_included ? ' with unverified supplied notes.' : ' without supplied notes.')+' Extract the ZIP before opening its links.');
    });
  });

  ui('refresh-form').addEventListener('submit', event => {
    event.preventDefault();
    work('Downloading and verifying the selected official source…', async () => {
      const result = await request('/api/refresh', {dataset:ui('refresh-dataset').value});
      ui('refresh-result').replaceChildren();
      paragraph(ui('refresh-result'), result.counts ? `${result.counts.added} added, ${result.counts.removed} removed, ${result.counts.changed} revised and ${result.counts.unchanged} unchanged source rows.` : 'First local snapshot acquired; no previous version to compare.');
      paragraph(ui('refresh-result'), result.timing_note);
      link(ui('refresh-result'), 'Read full change audit', result.audit_url);
      await showData(false);
      announce('New snapshot checked. Build a new report to use it; your existing report remains frozen.');
    });
  });

  ui('refresh-rates').addEventListener('click', () => work('Checking the official national benchmark…', async () => {
    await request('/api/rates/refresh', {});
    await showData(false);
    announce('Dated national benchmark checked. It remains separate from neighborhood or borrower quotes.');
  }));

  ui('local-rate-filter').addEventListener('input', renderLocalRates);
  ui('build-local-rates').addEventListener('click', () => work('Summarizing the fixed 2024 local mortgage product…', async () => {
    await request('/api/rates/historical', {});
    await showData(false);
    announce('Historical 2024 local rates checked. Counts and product definitions remain separate from current national or borrower quotes.');
  }));

  work('Checking local source snapshots…', showData);

  // Poll local state only; the optional Python worker owns publisher requests.
  window.setInterval(() => { if (automaticEnabled && !busy) showData(false).catch(error => announce(error.message, true)); }, 60000);
  // Read local intake status, refreshing the price table only when its checked history changes.
  window.setInterval(async () => {
    if (!stateIntakeEnabled || busy || intakePolling) return;
    intakePolling = true;
    try { await showPriceIntake(true); }
    catch (error) { announce(error.message,true); }
    finally { intakePolling = false; }
  },5000);
}
