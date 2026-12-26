"""Build the review page for the Claude app: a phone-friendly artifact with the marked part, the
source beside it bar by bar, and a list of notes to approve or answer.

usage: build_artifact.py WORKDIR [--title T] [--part-name N] [--ref ref.pdf --ref-name N]
                         [--extra notes_extra.json ...] [--live live_notes.json] [--single] [--dpi 200]

Reads   annotated.pdf, marks.json, placed.json, app_bars.json (app_bars.py: with the reference if --ref)
Writes  WORKDIR/site/        index.html, config.json, bars.json, part-N.jpg, ref-N.jpg: publish these files
        WORKDIR/site_files.json      the "files" list for the publishing tool: [{"as", "path"}, ...]
        WORKDIR/notes_ops_1.json ... the notes, as database writes in batches of 50
--single writes WORKDIR/review.html instead: one file with everything inside, for an app with no
         database. Notes then stay in the player's browser, with a button to copy them into the chat.

--extra: notes that belong to a bar but to no mark (a transposed passage, something left out, a
         question): [{"id", "mvt", "bar", "text", "why"?, "ask"?: true}].
         A mark may carry "comment" (shown as the note's text) and "ask": true (it is a question).
--live:  the notes now in the database, as [{"id", "data", "version"}, ...]. Use it for every update:
         notes the player has answered or approved are left alone, and only what changed is written.
"""
import base64, glob, hashlib, json, os, re, sys
import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
W = args.pop(0)
opt = {'--title': 'Part review', '--part-name': 'New part', '--ref': None, '--ref-name': 'Source', '--live': None, '--dpi': None}
extra, single, i = [], False, 0
while i < len(args):
    a = args[i]
    if a == '--single':
        single = True; i += 1
    elif a == '--extra':
        i += 1
        while i < len(args) and not args[i].startswith('--'):
            extra.append(args[i]); i += 1
    elif a in opt and i + 1 < len(args):
        opt[a] = args[i + 1]; i += 2
    else:
        sys.exit(f'unknown or incomplete option {a}')
J = lambda n: json.load(open(os.path.join(W, n)))
bars = J('app_bars.json')
if not bars:
    sys.exit('app_bars.json has no bars: build the bar map, then run app_bars.py')
if opt['--ref'] and not bars[0][2]:
    sys.exit('app_bars.json was made without the reference: run app_bars.py again with its three files')
dpi = int(opt['--dpi'] or (120 if single else 200))
site = os.path.join(W, 'site')
os.makedirs(site, exist_ok=True)
for f in glob.glob(os.path.join(site, '*')):
    os.remove(f)


def pages(pdf, name):
    out = []
    d = fitz.open(pdf)
    for n, p in enumerate(d, 1):
        f = f'{name}-{n}.jpg'
        p.get_pixmap(dpi=dpi).pil_save(os.path.join(site, f), quality=80)
        out.append(dict(src=f, w=round(p.rect.width, 1), h=round(p.rect.height, 1)))
    return out


part = pages(os.path.join(W, 'annotated.pdf'), 'part')
missing = [n for n in range(1, len(part) + 1) if n not in {r[4] for r in bars}]
if missing:
    print(f'CHECK: part pages with no bars, so nothing there can be tapped: {missing}')
config = dict(title=opt['--title'], part=dict(name=opt['--part-name'], pages=part),
              ref=dict(name=opt['--ref-name'], pages=pages(opt['--ref'], 'ref')) if opt['--ref'] else None)

# ---- notes ---------------------------------------------------------------------------------------
marks = {m['id']: m for m in J('marks.json')['marks']}
WORDS = {'dynamic': 'dynamic', 'accidental': 'accidental', 'star': 'practice star', 'glasses': 'watch the conductor', 'shorten': 'shortened note', 'cut': 'slur cut'}


def describe(ms):
    seen = {}
    for m in ms:
        t = (f"“{m['text']}”" if m.get('text') else f"{m['sign']} sign" if m.get('sign') else
             f"ring round the printed {m.get('target', 'sign')}" if m['kind'] == 'circle' else
             f"crossed-out {m.get('target', 'sign')}" if m['kind'] == 'cross' else
             f"{m.get('dir', 'cresc')} hairpin" if m['kind'] == 'hairpin' else WORDS.get(m['kind'], m['kind']))
        seen[t] = seen.get(t, 0) + 1
    return 'Added: ' + ', '.join(f'{t} ×{n}' if n > 1 else t for t, n in seen.items())


where = {(str(r[0]), str(r[1])): n for n, r in reversed(list(enumerate(bars)))}
groups = {}
for p in J('placed.json'):
    m = marks.get(p['id'])
    if m:
        groups.setdefault((str(m['mvt']), str(m['bar']), p['page'], m['why'], m.get('comment', ''), bool(m.get('ask'))), []).append((p, m))
notes = {}


def add(nid, order, **d):
    if nid in notes:
        sys.exit(f'two notes have the id {nid}')
    notes[nid] = (order, dict(status='check', by='claude', **d))


for (mvt, bar, page, why, comment, ask), items in groups.items():
    r = fitz.Rect(items[0][0]['rect'])
    for p, _ in items[1:]:
        r |= fitz.Rect(p['rect'])
    w, h = part[page - 1]['w'], part[page - 1]['h']
    r = fitz.Rect(r.x0 - 3, r.y0 - 3, r.x1 + 3, r.y1 + 3) & fitz.Rect(0, 0, w, h)
    d = dict(mvt=mvt, bar=bar, page=page, box=[round(r.x0 / w, 4), round(r.y0 / h, 4), round(r.width / w, 4), round(r.height / h, 4)],
             text=comment or describe([m for _, m in items]), why=why)
    if ask:
        d['ask'] = True
    add('m' + hashlib.sha1(f'{mvt}|{bar}|{page}|{why}'.encode()).hexdigest()[:12] + ('q' if ask else ''), where.get((mvt, bar), 10 ** 6), **d)
for f in extra:
    for x in json.load(open(f)):
        k = (str(x['mvt']), str(x['bar']))
        if k not in where:
            sys.exit(f"{f}: {k[0]} bar {k[1]} is not in the bar map")
        r = bars[where[k]]
        d = dict(mvt=k[0], bar=k[1], page=r[4], box=r[5], text=x['text'])
        d.update({q: x[q] for q in ('why', 'ask') if x.get(q)})
        add('x' + re.sub(r'[^A-Za-z0-9_-]', '-', str(x['id'])), where[k], **d)
rows = {}
for n, (nid, (_, d)) in enumerate(sorted(notes.items(), key=lambda t: (t[1][0], t[0]))):
    rows[nid] = dict(d, order=n)

live = {r['id']: r for r in json.load(open(opt['--live']))} if opt['--live'] else {}
ops, kept = [], 0
for nid, d in rows.items():
    old = live.get(nid)
    if not old:
        ops.append(dict(op='set', path='notes/' + nid, data=d)); continue
    if old['data'].get('status') != 'check' or old['data'].get('reply'):
        kept += 1; continue                       # the player has answered this one: never overwrite it
    if any(old['data'].get(k) != v for k, v in d.items()):
        ops.append(dict(op='set', path='notes/' + nid, data=d, ifVersion=old['version']))
for nid, old in live.items():                      # a mark that no longer exists, never touched by the player
    if nid not in rows and old['data'].get('by') == 'claude' and old['data'].get('status') == 'check' and not old['data'].get('reply'):
        ops.append(dict(op='delete', path='notes/' + nid, ifVersion=old['version']))

html = open(os.path.join(HERE, '..', 'app', 'artifact.html'), encoding='utf-8').read()
esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;')
html = html.replace('__TITLE__', esc(config['title']))
for f in glob.glob(os.path.join(W, 'notes_ops_*.json')):
    os.remove(f)
if single:
    for side in ('part', 'ref'):
        for p in (config[side] or {}).get('pages', []):
            p['src'] = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(site, p['src']), 'rb').read()).decode()
    data = json.dumps(dict(config=config, bars=bars, notes=rows), ensure_ascii=False).replace('<', '\\u003c')
    out = os.path.join(W, 'review.html')
    open(out, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', data, 1))
    mb = os.path.getsize(out) / 1e6
    print(f'{out}: {mb:.1f} MB, {len(rows)} notes' + ('  CHECK: over 15 MB; use a lower --dpi or fewer pages' if mb > 15 else ''))
else:
    open(os.path.join(site, 'index.html'), 'w', encoding='utf-8').write(html)
    json.dump(config, open(os.path.join(site, 'config.json'), 'w'), ensure_ascii=False)
    json.dump(bars, open(os.path.join(site, 'bars.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    files = sorted(os.listdir(site))
    json.dump([{'as': f, 'path': os.path.abspath(os.path.join(site, f))} for f in files], open(os.path.join(W, 'site_files.json'), 'w'), indent=1)
    for k in range(0, len(ops), 50):
        json.dump(ops[k:k + 50], open(os.path.join(W, f'notes_ops_{k // 50 + 1}.json'), 'w'), ensure_ascii=False)
    print(f'{len(files)} files in {site}; {len(rows)} notes: {len(ops)} to write in {(len(ops) + 49) // 50} batches, {kept} already answered and left alone')
