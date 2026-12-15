"""Merge the mark agents' files, and apply review decisions, so marks.json is only ever changed here.

usage:
  marks_tool.py merge OUT_marks.json marks_a.json marks_b.json ...      (ids must be unique)
  marks_tool.py apply marks.json decisions.json [--log review_log.json]
  marks_tool.py check marks.json barmap.json                             (every mark names a real bar)

decisions.json: the judge's list, [{"decision": "fix"|"dismiss", "reason": "...", "change": {...}}, ...]
with change one of
  {"op": "edit",   "id": "n014b", "set": {"place": "below", "dx": 6}, "unset": ["note"]}
  {"op": "add",    "mark": {...a whole mark, with a new id and a why...}}
  {"op": "remove", "id": "n014b"}
Only "fix" decisions are applied. The log keeps every decision, applied or not.
"""
import json
import sys


def load(p):
    return json.load(open(p))


def merge(out, paths):
    ink, marks, seen = None, [], set()
    for p in paths:
        spec = load(p)
        ink = ink or spec.get('ink')
        for m in spec['marks']:
            if m.get('id') in seen:
                sys.exit(f'duplicate id {m.get("id")} in {p}')
            if not m.get('why'):
                sys.exit(f'{m.get("id")} in {p} has no "why"')
            seen.add(m.get('id'))
            marks.append(m)
    json.dump({'ink': ink or 'red', 'marks': marks}, open(out, 'w'), indent=1, ensure_ascii=False)
    print(f'{len(marks)} marks from {len(paths)} files -> {out}')


def apply(path, decisions, log=None):
    spec = load(path)
    by = {m['id']: m for m in spec['marks']}
    done = 0
    for d in load(decisions):
        if d.get('decision') != 'fix' or not d.get('change'):
            continue
        c = d['change']
        if c['op'] == 'edit' and c.get('id') in by:
            by[c['id']].update(c.get('set', {}))
            for k in c.get('unset', []):
                by[c['id']].pop(k, None)
        elif c['op'] == 'add' and c.get('mark', {}).get('id') and c['mark']['id'] not in by:
            if not c['mark'].get('why'):
                c['mark']['why'] = d.get('reason', 'review')
            spec['marks'].append(c['mark']); by[c['mark']['id']] = c['mark']
        elif c['op'] == 'remove' and c.get('id') in by:
            spec['marks'] = [m for m in spec['marks'] if m['id'] != c['id']]; by.pop(c['id'])
        else:
            print('  skipped (unknown id or op):', json.dumps(c)[:120]); continue
        done += 1
    json.dump(spec, open(path, 'w'), indent=1, ensure_ascii=False)
    if log:
        old = []
        try:
            old = load(log)
        except (OSError, ValueError):
            pass
        json.dump(old + load(decisions), open(log, 'w'), indent=1, ensure_ascii=False)
    print(f'{done} changes applied -> {path} ({len(spec["marks"])} marks)')


def check(path, barmap):
    bars = {(str(r['mvt']), str(r['bar'])) for r in load(barmap)['bars']}
    bad = [m for m in load(path)['marks'] if (str(m['mvt']), str(m['bar'])) not in bars
           or ('to' in m and (str(m['mvt']), str(m['to'].get('bar', m['bar']))) not in bars)]
    for m in bad:
        print(f'  {m["id"]}: {m["mvt"]} bar {m["bar"]} is not in the bar map')
    print('ok' if not bad else f'{len(bad)} marks name bars that do not exist')


if __name__ == '__main__':
    cmd, *a = sys.argv[1:]
    if cmd == 'merge':
        merge(a[0], a[1:])
    elif cmd == 'apply':
        log = a[a.index('--log') + 1] if '--log' in a else None
        apply(a[0], a[1], log)
    elif cmd == 'check':
        check(a[0], a[1])
