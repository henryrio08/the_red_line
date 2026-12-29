"""Optionally check verified publishers while the local app is running."""

from datetime import date, datetime, timezone
from threading import Event

from download_properties import load_snapshot
from property_sources import read_resource


class UpdateWorker:
    """Check source metadata first; keep outputs frozen and failures visible."""

    def __init__(self, app, lock, hours=24):
        if type(hours) is not int or not 1 <= hours <= 168:
            raise ValueError('Automatic source checks must be 1–168 hours apart')
        self.app, self.lock, self.hours = app, lock, hours
        self.stop = Event()
        self.status = {'enabled':True,'interval_hours':hours,'state':'waiting','checked_at_utc':None,'results':[]}

    def check_dataset(self, name):
        """Download only when catalog modification time changed or the local source is missing."""
        try:
            _, cached = load_snapshot(name, self.app.snapshots)
        except FileNotFoundError:
            cached = None
        published = read_resource(name)
        cutoff_advanced = cached is not None and any(
            date.fromisoformat(row[field]) <= datetime.now(timezone.utc).date()
            for profile, field in (('sales_period_profile','sale_date'),('conveyance_profile','source_calendar_date'))
            for row in cached.get(profile, {}).get('future_dated_rows', []))
        if cached is not None and published['resource_last_modified'] == cached['resource_last_modified'] and not cutoff_advanced:
            return {'dataset':name,'state':'catalog_unchanged','source_modified':published['resource_last_modified'],
                    'note':'Catalog timestamp unchanged; source rows were not downloaded again.'}
        result = self.app.refresh({'dataset':name})
        return {'dataset':name,'state':'downloaded', **result}

    def run_once(self):
        """Check each supported active source independently and record partial failures."""
        self.status = {**self.status,'state':'checking'}
        results = []
        for name in ('mprop','conveyances','sales_2026','national_benchmark'):
            if self.stop.is_set():
                break
            try:
                with self.lock:
                    if name == 'national_benchmark':
                        value = self.app.refresh_rates({})
                        if value['state'] != 'ready':
                            raise ValueError(value.get('error','National benchmark unavailable'))
                        result = {'dataset':name,'state':'checked','as_of_date':value['benchmark']['as_of_date']}
                    else:
                        result = self.check_dataset(name)
                results.append(result)
            except (OSError, ValueError, KeyError) as error:
                results.append({'dataset':name,'state':'error','error':str(error)})
        self.status = {'enabled':True,'interval_hours':self.hours,
                       'state':'partial' if any(result['state'] == 'error' for result in results) else 'checked',
                       'checked_at_utc':datetime.now(timezone.utc).isoformat(),'results':results,
                       'note':'Publisher checks are not a live transaction feed. Existing reports and packets remain frozen.'}
        return self.status

    def run(self):
        """Check once at startup, then wait interruptibly between checks."""
        while not self.stop.is_set():
            self.run_once()
            if self.stop.wait(self.hours*3600):
                return
