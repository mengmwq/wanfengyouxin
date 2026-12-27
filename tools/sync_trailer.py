"""将 13 号手册和两份字幕嵌入本地总控台。改稿后运行 python3 tools/sync_trailer.py。"""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
page = root / '晚风有信_导演总控台.html'
source, = root.glob('13_*制作手册.md')
manual = source.read_text(encoding='utf-8')
rows = [[s.strip() for s in r.strip('|').split('|')]
        for r in manual.splitlines() if r.startswith('| ')]


def seconds(t):
    m, s = t.split(':')
    return 60 * int(m) + float(s)


def bounds(t):
    return tuple(map(seconds, t.split('–')))


cuts = {r[0][-1]: r[3] for r in rows if '后加' in r[0]}
shots = []
for block in manual.split('\n#### ')[1:]:
    lines = block.splitlines()
    label, time, title = lines[0].split('｜')
    shot_id = label.split()[-1]
    src, mode = lines[2].split('**')[1].split('　·　')
    extra = shot_id in cuts
    times = {'15': cuts[shot_id], '90': time.split('（')[0]} if extra else {
        '75': time.split('（')[0], '90': lines[2].split('加长版 ')[1].split('　')[0]}
    start, motion, sound = [line.split('**　')[1] for line in lines[5:8]]
    shots.append(dict(id=shot_id, label=label, title=title, source=src, mode=mode,
                      times=times, refs=re.findall(r'\x60([^\x60]+)\x60', lines[4]),
                      start=start, motion=motion, sound=sound))
assert len(set(s['id'] for s in shots)) == 30
for duration, count in [('75', 26), ('90', 30), ('15', 4)]:
    intervals = sorted(bounds(s['times'][duration]) for s in shots if duration in s['times'])
    assert len(intervals) == count and intervals[0][0] == 0 and intervals[-1][1] == int(duration)
    assert all(a[1] == b[0] for a, b in zip(intervals, intervals[1:]))
voices = [r for r in rows if re.fullmatch('V[0-9]+', r[0])]
cast = [r for r in rows if len(r) == 3 and '.wav' in r[1]]
for r in cast:
    r[1] = r[1].strip('\x60')
    assert (root / r[1]).is_file()
for shot in shots:
    assert shot['refs'] and all((root / ref).is_file() for ref in shot['refs'])
subs = {}
for duration, col in [('75', 1), ('90', 2)]:
    path = root / '预告字幕' / f'晚风有信_{duration}秒_中英.srt'
    subs[duration] = path.read_text(encoding='utf-8-sig')
    blocks = subs[duration].strip().split('\n\n')
    assert len(blocks) == len(voices) > 0
    for cue, block in zip(voices, blocks):
        _, ts, cn, en = block.splitlines()
        assert [cn, en] == cue[4:6], cue[0]
        assert bounds(cue[col]) == tuple(seconds(x[3:].replace(',', '.')) for x in ts.split(' --> '))

data = dict(shots=shots, voices=voices, cast=cast, subs=subs, manual=manual, filename=source.name,
            acts=[r for r in rows if re.match(r'^\d:\d\d–', r[0])],
            checks=[r for r in rows if len(r) == 2 and r[0][0].isdigit()],
            guidance=dict(re.findall(r'^\*\*([^*]+)\*\*　(.*)$', manual, re.M)),
            delivery=re.findall(r'^\d\. \*\*(.*?)\*\*　(.*)$', manual, re.M))
text = page.read_text(encoding='utf-8')
prefix, rest = text.split('<script type="application/json" id="trailerData">')
_, suffix = rest.split('</script>', 1)
payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
page.write_text(prefix + '<script type="application/json" id="trailerData">\n' + payload +
                '\n</script>' + suffix, encoding='utf-8')
print(f'已同步 {len(shots)} 个镜头，{len(voices)} 条对白，两版中英字幕。')
