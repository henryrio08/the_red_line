/* Keep tract counts usable even when the external map libraries cannot load. */
'use strict';

function filterTracts() {
  const query = document.getElementById('redline-search').value.trim().toLowerCase();
  const rows = [...document.querySelectorAll('#redline-table tbody tr')];
  let count = 0;
  for (const row of rows) {
    row.hidden = !row.textContent.toLowerCase().includes(query);
    if (!row.hidden) count++;
  }
  document.getElementById('redline-match-count').textContent = `Showing ${count} of ${rows.length} tracts.`;
  document.getElementById('redline-no-matches').hidden = count !== 0;
}

function initializeLendingMap(mapId, bounds) {
  const search = document.getElementById('redline-search');
  search.disabled = false;
  search.addEventListener('input', filterTracts);
  filterTracts();
  const element = document.getElementById(mapId);
  if (element) document.getElementById('redline-map-slot').append(element);
  const map = window[mapId];
  const status = document.getElementById('redline-map-status');
  if (!map || !element) {
    status.textContent = 'The interactive map could not load. Browse the tract counts below; map libraries require internet access.';
    return;
  }
  map.invalidateSize();
  map.fitBounds(bounds);
  status.textContent = 'County view ready. Select a tract to read counts. Use the table to browse without the map.';
  const reset = document.getElementById('redline-reset-view');
  reset.disabled = false;
  reset.addEventListener('click', () => { map.fitBounds(bounds); status.textContent = 'Whole-county view restored.'; });
}

if (typeof module !== 'undefined' && module.exports) module.exports = {filterTracts, initializeLendingMap};
