"""Event stage of the deduplication: one dataset that holds the same sample more than once.

Used by Deduplicate/deduplicate.ipynb as the last stage, after dedup_fill.py, dedup_stations.py and dedup_records.py. Added 2026-12-29 (user decision): the other stages compare datasets with each other and cannot find it.
Found in the readiness check of 2026-12-28: a survey published twice in one dataset (SOURCE_ERRORS.md OG-90), station means
written for each grab of the station (CB-8), one sample under two station numbers (OG-94).

Last on purpose:
- the OBIS and the GBIF copy of a dataset have the same repeated events. Removed before the dataset stage, and in one copy only, the
  other copy would become the larger one, be kept, and bring them back;
- other datasets can repeat the same sample too, and records are matched one to one. Removed before the record stage, 164 records
  of other datasets had no counterpart left and stayed (test of 2026-12-29: reference stations of OG-90).

What counts as repeated: two events (eventID) of one dataset copy (sourceDatabase + datasetKey) with the same position
(5 decimals) and date, both with
- at least MIN_TAXA taxa that have a count, density or biomass, and at least MIN_SHARE of the rows equal (accepted taxon, count,
  density and biomass; share of the larger event); or
- at least SMALL_MIN_TAXA such taxa and all rows equal. Used only in datasets where the first rule finds something. Events with
  fewer taxa are never compared: two real samples with one or two single animals are often equal by chance.
Events whose only values are counts of 1 (often just "present") need at least LIST_MIN_TAXA taxa: short lists of common species are
the same in real samples too. Tested on the data of 2026-12-28 with the values left out: identical lists of real samples have up to
15 taxa, longer ones only in ada76241-de5c-47e1-9937-5774dc88e009, whose values differ. Without this rule two shore observations
of the same four species (Vannmiljø, 10 September 2025) would be one.
Real replicates are far below that: in OG-90 they share 0-20 % of the rows (44,000 pairs), and almost none share 20-90 %. Events
without any value (lists of names) are not compared: neighbouring video samples often have the same short list. Records without
an eventID are not compared.

The curator decides per dataset in Deduplicate/repeated_events_manual.xlsx, sheet `datasets` (copy = sourceDatabase|datasetKey):
  duplicate         of each set of repeated events one is kept and the others are removed
  not a duplicate   all events stay
New datasets are added to the file by the step, which stops while one has no decision. `comment` (optional) is written into the
flaggedComment of the records that are kept, e.g. when their values are station means.

Which event is kept: the one with the most records; then the one most similar to the others of its set; then the lowest
eventID (arbitrary: the events have the same position, date, taxa and values). Its EMPTY values are filled from the removed
events by the rules of the dataset stage (dedup_fill.fill_values), except verbatimDepth and verbatimDate. Every removed record is
listed with the kept record of its taxon (links, stage "same event"). A record of a removed event whose taxon the kept event does
not have goes too, without a kept record: left behind, it would look like a sample of one species.
"""
from pathlib import Path

import numpy as np
import pandas as pd

import dedup_fill
from dedup_stations import NOT_FILLED, _copy, _id

STAGE = 'same event'
CONFIDENCE = 'same event: taxa and values repeated in the dataset'
CONFIDENCE_UNMATCHED = 'same event: repeated in the dataset, no matching record'
MIN_TAXA, MIN_SHARE, SMALL_MIN_TAXA, LIST_MIN_TAXA = 5, 0.9, 3, 20
VALUES = ['individualCount', 'density', 'biomass']
DATE = ['year', 'startMonthOfYear', 'startDayOfYear', 'endMonthOfYear', 'endDayOfYear']
MAX_PAIR_ROWS = 50_000_000    # equal rows compared; more = something is wrong with the event IDs or the positions
MANUAL_COLUMNS = ['copy', 'datasetTitle', 'sets', 'events_surplus', 'records_surplus', 'years', 'lowest_share', 'example',
                  'decision', 'comment', 'note']
CURATOR_COLUMNS = ['decision', 'comment', 'note']
DECISIONS = {'duplicate', 'not a duplicate'}
LOG_COLUMNS = ['copy', 'datasetTitle', 'year', 'latitude', 'longitude', 'eventID_kept', 'records_kept', 'eventID_removed',
               'records_removed', 'share_equal', 'records_without_match', 'decision']


def read_manual(path):
    """sheet datasets of repeated_events_manual.xlsx (empty table if missing); stops on invalid rows"""
    if not Path(path).exists():
        return pd.DataFrame(columns=MANUAL_COLUMNS)
    t = pd.read_excel(path, sheet_name='datasets', dtype=object).reindex(columns=MANUAL_COLUMNS).dropna(how='all')
    for c in ['copy', *CURATOR_COLUMNS]:
        t[c] = t[c].astype('string').str.strip().replace('', pd.NA).astype(object)
    problems = [
        (t['copy'].isna() | t['copy'].duplicated(keep=False), 'every row needs its own copy (sourceDatabase|datasetKey)'),
        (t['decision'].notna() & ~t['decision'].isin(DECISIONS), f'decision must be one of {sorted(DECISIONS)} (or empty)'),
        (t['comment'].astype('string').str.contains('; ', regex=False).fillna(False),
         'comment must not contain "; " (it separates the comments of a record)')]
    for bad, text in problems:
        if bad.any():
            raise ValueError(f"{path} (sheet datasets): {text}:\n{t.loc[bad, ['copy', *CURATOR_COLUMNS]].to_string()}")
    return t.reset_index(drop=True)


def _number(x):
    return pd.to_numeric(x, errors='coerce').astype('float64')


def find_repeated(df):
    """Events of df that repeat another event of the same dataset copy. Returns a table with one row per event of a set: event
    (number), copy, set, kept (bool), share (equal rows with the kept event), ...; and the event number of every row of df (-1 = not
    compared)."""
    given = df['eventID'].astype('string').str.strip().replace('', pd.NA).notna().to_numpy(bool)
    d = df.loc[given, ['datasetTitle', 'eventID', 'acceptedAphiaID', *VALUES, *DATE]].copy()
    d['copy'] = _copy(df.loc[given])
    d['lat'], d['lon'] = (_number(df.loc[given, f'decimal{x}Start']).round(5) for x in ('Latitude', 'Longitude'))
    d['place'] = d.groupby(['copy', 'lat', 'lon', *DATE], dropna=False, observed=True).ngroup()   # dataset copy, position, date
    d['event'] = d.groupby(['place', 'eventID'], observed=True).ngroup()
    number = pd.Series(-1, index=df.index, dtype='int64')
    number.loc[d.index] = d['event']

    with_value = d[VALUES].notna().any(axis=1)
    taxa = d.loc[with_value].groupby('event')['acceptedAphiaID'].nunique()
    e = d.groupby('event').agg(place=('place', 'first'), copy=('copy', 'first'), datasetTitle=('datasetTitle', 'first'),
                               eventID=('eventID', 'first'), year=('year', 'first'), latitude=('lat', 'first'),
                               longitude=('lon', 'first'), records=('place', 'size'))
    e['taxa'] = taxa.reindex(e.index).fillna(0).astype('int64')
    telling = (_number(d['individualCount']).gt(1) | _number(d['density']).gt(0) | _number(d['biomass']).gt(0)).groupby(d['event']).any()
    e = e[e['taxa'].ge(np.where(telling.reindex(e.index), SMALL_MIN_TAXA, LIST_MIN_TAXA))]
    e = e[e['place'].duplicated(keep=False)]

    # rows of these events as one number per row; equal rows of two events at one place are counted one to one (k)
    r = d.loc[d['event'].isin(e.index), ['place', 'event', 'acceptedAphiaID', *VALUES]]
    row = np.zeros(len(r), dtype='uint64')
    for c in ['acceptedAphiaID', *VALUES]:
        row = row * np.uint64(1_000_003) + pd.util.hash_array(_number(r[c]).fillna(-1).to_numpy())
    r = r[['place', 'event']].assign(row=row)
    r['k'] = r.groupby(['event', 'row']).cumcount()
    n = r.groupby(['place', 'row', 'k']).size().astype('int64')
    if (n * (n - 1) // 2).sum() > MAX_PAIR_ROWS:
        raise ValueError(f'{(n * (n - 1) // 2).sum():,} equal rows to compare: check the event IDs and positions')
    p = r.merge(r, on=['place', 'row', 'k'])
    p = p[p['event_x'] < p['event_y']].groupby(['event_x', 'event_y']).size().rename('equal').reset_index()
    x, y = e.loc[p['event_x']].reset_index(drop=True), e.loc[p['event_y']].reset_index(drop=True)
    p['share'] = p['equal'] / np.maximum(x['records'], y['records'])
    p['copy'] = x['copy']
    large = np.minimum(x['taxa'], y['taxa']).ge(MIN_TAXA) & p['share'].ge(MIN_SHARE)
    p = p[(large | p['equal'].eq(np.maximum(x['records'], y['records']))) & p['copy'].isin(set(p.loc[large, 'copy']))]

    # sets of events that are joined by such pairs; the kept event of each
    out = e.loc[pd.unique(p[['event_x', 'event_y']].to_numpy().ravel())].copy()
    at = pd.Series(np.arange(len(out)), index=out.index)
    i, j = at.loc[p['event_x']].to_numpy(), at.loc[p['event_y']].to_numpy()
    label = np.arange(len(out))
    while len(p):
        low, new = np.minimum(label[i], label[j]), label.copy()
        np.minimum.at(new, i, low)
        np.minimum.at(new, j, low)
        if (new == label).all():
            break
        label = new
    out['set'] = label
    out['similar'] = np.bincount(np.r_[i, j], weights=np.r_[p['share'], p['share']], minlength=len(out)).round(6)
    out['_id'] = out['eventID'].astype(str).str.zfill(60)   # "999" before "1000"
    out = out.sort_values(['set', 'records', 'similar', '_id'], ascending=[True, False, False, True], kind='stable')
    out['kept'] = ~out['set'].duplicated()
    out['kept_event'] = out.groupby('set').cumcount().eq(0).pipe(lambda k: pd.Series(out.index, index=out.index).where(k)).ffill().astype('int64')
    share = pd.concat([p.set_index(['event_x', 'event_y'])['share'], p.set_index(['event_y', 'event_x'])['share']])
    # an event can be joined to the kept one only through a third event: then its own share is missing
    out['share'] = share.reindex(pd.MultiIndex.from_arrays([out.index, out['kept_event']])).to_numpy()
    return out.drop(columns=['_id', 'similar', 'place']), number


def _match_rows(gone, kept):
    """pairs the rows of the removed events one to one with rows of the kept event: same taxon, original name and values, then
    without the name, then taxon and name, then the taxon alone. Returns {row index of gone: row index of kept}"""
    levels = [['name', *VALUES], VALUES, ['name'], []]
    gone, kept = gone.copy(), kept.copy()
    # one copy of the kept event for each event removed for it
    kept = kept.merge(gone[['event', 'kept_event']].drop_duplicates(), on='kept_event')
    out = {}
    for level in levels:
        keys = ['event', 'acceptedAphiaID', *level]
        a = gone.assign(_i=gone.groupby(keys, dropna=False).cumcount())
        b = kept.assign(_i=kept.groupby(keys, dropna=False).cumcount())
        m = a[[*keys, '_i', 'at']].merge(b[[*keys, '_i', 'at']], on=[*keys, '_i'], suffixes=('', '_kept'))
        out.update(zip(m['at'], m['at_kept']))
        gone = gone[~gone['at'].isin(set(m['at']))]
        used = pd.MultiIndex.from_frame(m[['event', 'at_kept']])
        kept = kept[~pd.MultiIndex.from_frame(kept[['event', 'at']]).isin(used)]
    return out


def remove_repeated_events(df, links, source, manual):
    """df: records after the other stages (column record_row, index without duplicates); links: their table of removed records; source: identifiers of the
    input of Deduplicate (index = record_row); manual: read_manual().
    Returns (records kept, all links, numbers per dataset copy for update_manual, log with one row per removed event). Datasets
    without a decision are left as they are: the caller stops for them."""
    events, number = find_repeated(df)
    decision = events['copy'].map(manual.set_index('copy')['decision'])
    events['decision'] = decision.where(decision.notna(), 'UNDECIDED')
    surplus = events[~events['kept']]
    found = pd.DataFrame([{
        'copy': c, 'datasetTitle': t['datasetTitle'].iloc[0], 'sets': t['set'].nunique(), 'events_surplus': len(t),
        'records_surplus': int(t['records'].sum()),
        'years': ', '.join(f'{int(y)}: {n:,}' if pd.notna(y) else f'no year: {n:,}'
                           for y, n in t.groupby('year', dropna=False)['records'].sum().items()),
        'lowest_share': round(float(t['share'].min()), 3),
        'example': f"{events.at[t['kept_event'].iloc[0], 'eventID']} and {t['eventID'].iloc[0]} at {t['latitude'].iloc[0]:.5f} N "
                   f"{t['longitude'].iloc[0]:.5f} E ({t['records'].iloc[0]} records)"}
        for c, t in surplus.groupby('copy')], columns=MANUAL_COLUMNS[:8])

    take = surplus[surplus['decision'].eq('duplicate')]
    rows = pd.DataFrame({'at': df.index, 'event': number.to_numpy()})
    rows = rows[rows['event'].isin(set(take.index) | set(take['kept_event']))]
    rows['acceptedAphiaID'] = df.loc[rows['at'], 'acceptedAphiaID'].to_numpy()
    rows['name'] = df.loc[rows['at'], 'verbatimScientificName'].astype('string').to_numpy()
    for c in VALUES:
        rows[c] = _number(df.loc[rows['at'], c]).to_numpy()
    gone = rows[rows['event'].isin(take.index)].assign(kept_event=lambda t: t['event'].map(take['kept_event']))
    kept = rows[rows['event'].isin(set(take['kept_event']))].rename(columns={'event': 'kept_event'})
    match = _match_rows(gone, kept)

    log = take.assign(eventID_kept=events['eventID'].loc[take['kept_event']].to_numpy(),
                      records_kept=events['records'].loc[take['kept_event']].to_numpy(),
                      records_without_match=gone.loc[~gone['at'].isin(match), 'event'].value_counts().reindex(take.index).fillna(0).astype('int64'))
    log = log.rename(columns={'eventID': 'eventID_removed', 'records': 'records_removed', 'share': 'share_equal'})
    log['share_equal'] = log['share_equal'].round(3)
    log = log.sort_values(['copy', 'year', 'latitude', 'longitude', 'eventID_removed'])[LOG_COLUMNS].reset_index(drop=True)
    if gone.empty:
        return df, links, found, log

    record_row = df['record_row']
    kept_at = gone['at'].map(match)
    new = pd.DataFrame({
        'removed_row': record_row.loc[gone['at']].to_numpy(), 'kept_row': kept_at.map(record_row).to_numpy(),
        'kept_copy': _copy(df.loc[gone['at']]).to_numpy(), 'stage': STAGE,
        'matchedOn': np.where(kept_at.notna(), 'dataset, position, date and taxon', 'dataset, position and date'),
        'confidence': np.where(kept_at.notna(), CONFIDENCE, CONFIDENCE_UNMATCHED), 'via': pd.NA})
    links = pd.concat([dedup_fill.follow_removed(links, new, _id(source.loc[new['removed_row']])), new], ignore_index=True)

    # the kept records: filled from the removed ones, and the curator's comment. In a table of these records only, written back once
    df = df.copy()
    fields = {g: [c for c in cols if c not in NOT_FILLED] for g, cols in dedup_fill.fill_groups(df.columns).items()}
    fields = {g: cols for g, cols in fields.items() if cols}
    columns = [c for cols in fields.values() for c in cols]
    k = df.loc[kept['at']].copy()
    before = k[columns].notna()
    pairs = pd.DataFrame({'gone': gone['at'].to_numpy(), 'kept': kept_at.to_numpy()}).dropna().astype('int64')
    pairs['round'] = pairs.groupby('kept').cumcount()
    for _, q in pairs.groupby('round'):
        donor = df.loc[q['gone']].copy()
        donor.index = q['kept'].to_numpy()
        for c, t in donor.groupby(_copy(donor)):
            dedup_fill.fill_values(k, t, fields, f"{c.replace('|', ' dataset ', 1)} (same event)")
    filled = {c: int(v) for c, v in (k[columns].notna() & ~before).sum().items() if v}
    comment = _copy(k).map(manual.set_index('copy')['comment'])
    has = comment.notna()
    if has.any():
        old = k.loc[has, 'flaggedComment'].astype('string')
        text = comment[has].astype('string')
        k.loc[has, 'flaggedComment'] = text.where(old.isna() | old.str.strip().eq(''), old + '; ' + text)
        k.loc[has, 'flagged'] = True
    for c in [*filled, 'flagged', 'flaggedComment', 'filledFromDuplicate', dedup_fill.DOCUMENTATION, dedup_fill.LOT]:
        df.loc[k.index, c] = k[c]
    print(f'Event stage: {len(take):,} repeated events with {len(gone):,} records removed, {int(kept_at.isna().sum()):,} of them without a '
          f'record of the same taxon in the kept event; comment written to {int(has.sum()):,} kept records; values filled into kept records: '
          + (', '.join(f'{c} {n:,}' for c, n in filled.items()) if filled else 'none'))
    return df.drop(index=gone['at']), links, found, log


def update_manual(path, found, manual):
    """Write repeated_events_manual.xlsx when its content changes: new datasets are added, the numbers refreshed, decision, comment
    and note kept. A dataset with a decision, comment or note that has no repeated events (any more) stays in the file with 0.
    Returns True if the file was written."""
    path = Path(path)
    said = manual[manual[CURATOR_COLUMNS].notna().any(axis=1)]
    rest = said[~said['copy'].isin(set(found['copy']))].copy()
    rest[['sets', 'events_surplus', 'records_surplus']] = 0
    rest[['years', 'lowest_share', 'example']] = pd.NA
    now = found.merge(said[['copy', *CURATOR_COLUMNS]], on='copy', how='left').sort_values('records_surplus', ascending=False)
    new = pd.concat([t.astype(object) for t in (now, rest) if len(t)] or [manual.iloc[0:0]], ignore_index=True)[MANUAL_COLUMNS]

    def text(t):
        return t.astype(object).map(lambda v: '' if pd.isna(v) else f'{v:.6g}' if isinstance(v, (int, float, np.number)) else str(v)).to_numpy()
    readme = pd.DataFrame([
        ('file', '', 'Datasets that hold the same sample more than once. Written by Deduplicate/deduplicate.ipynb (Deduplicate/dedup_events.py, which '
                     'explains the rules). CURATOR columns: decision, comment, note; they are kept when the step runs again.'),
        ('datasets', 'copy', 'sourceDatabase|datasetKey.'),
        ('datasets', 'sets', f'Sets of repeated events: same position and date, at least {MIN_TAXA} taxa with a value, at least {MIN_SHARE:.0%} of the rows '
                             f'(taxon, count, density, biomass) equal; in these datasets also events with {SMALL_MIN_TAXA} or more taxa when all rows are '
                             f'equal. Events with no other value than counts of 1 need {LIST_MIN_TAXA} taxa. 0 = no longer found.'),
        ('datasets', 'events_surplus', 'Events that go when the decision is "duplicate" (one of each set stays: the one with the most records).'),
        ('datasets', 'records_surplus', 'Records of these events (after the other stages of the deduplication, also outside the LMEs).'),
        ('datasets', 'years', 'These records per year.'),
        ('datasets', 'lowest_share', 'Smallest share of equal rows between a surplus event and the kept one.'),
        ('datasets', 'example', 'Kept and surplus event of one set. All sets of the decided datasets: Deduplicate/repeated_events_log.csv.'),
        ('datasets', 'decision', 'CURATOR: "duplicate" = keep one event of each set; "not a duplicate" = keep all. The step stops while a dataset has '
                                 'no decision.'),
        ('datasets', 'comment', 'CURATOR, optional: written into flaggedComment of the records that are kept (without "; "). A new text needs a row in '
                                'Final/flag_categories_manual.xlsx.'),
        ('datasets', 'note', 'CURATOR: free note, e.g. the evidence.')], columns=['sheet', 'column', 'meaning'])
    if path.exists():
        old = pd.read_excel(path, sheet_name=None).get('readme', pd.DataFrame()).reindex(columns=readme.columns)
        if new.shape == manual.shape and (text(new) == text(manual)).all() and old.shape == readme.shape and (text(old) == text(readme)).all():
            return False
    elif new.empty:
        return False
    with pd.ExcelWriter(path) as xw:
        new.to_excel(xw, sheet_name='datasets', index=False)
        readme.to_excel(xw, sheet_name='readme', index=False)
    return True
