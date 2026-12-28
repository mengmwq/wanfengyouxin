"""用 10、12、15 号 Markdown 和 E01 开场字幕更新总控台内置数据。不会写入浏览器草稿。"""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[1]
page = root / '晚风有信_导演总控台.html'


def sections(number, marker):
    path, = root.glob(f'{number}_*.md')
    text = path.read_text(encoding='utf-8')
    for part in re.split(rf'^{marker} ', text, flags=re.M)[1:]:
        title, body = part.split('\n', 1)
        body = re.split(r'^(?:---|## 第二季.*)$', body, flags=re.M)[0]
        yield title.strip(), body.strip()


def sync():
    html = page.read_text(encoding='utf-8')
    prefix, data = html.split('const INIT_DATA = ')
    db, end = json.JSONDecoder().raw_decode(data)
    outlines = list(sections(10, '###'))
    scripts = list(sections(15, '##'))
    chapters = list(sections(12, '##'))
    if not (len(outlines) == len(scripts) == len(db['episodes']) == 24
            and len(chapters) == len(db['novelChapters']) == 19):
        raise ValueError('集数或章节数不符，请核对标题格式')
    cards = [card for season in ('s1', 's2') for col in db['kanban'][season]
             for card in col['cards']]
    if len(cards) != 48:
        raise ValueError('看板应有 48 张分线卡')
    for i, ((title, script), (heading, summary)) in enumerate(zip(scripts, outlines)):
        code = f'E{i+1:02}'
        if title != heading or not title.startswith(code + '《'):
            raise ValueError(f'{code} 标题或顺序不符')
        main, sub = summary.split('\n\n')
        header, body = script.split('\n\n', 1)
        season, duration, outfits = map(str.strip, header.lstrip('> ').split('｜'))
        if not body.startswith('【') or not duration.startswith('目标 '):
            raise ValueError(f'{code} 场次或时长格式不符')
        db['episodes'][i].update(ep=code, title=title[3:], cp=main+' '+sub, source=season,
                                 outfits=outfits, duration=duration[3:], body=body)
        front, back = cards[2*i:2*i+2]
        front.update(tag=code+' '+title[4:-1], text=main)
        back.update(tag=code+(' 片尾' if code=='E12' else ' 周南絮 × 林见夏'), text=sub)
    for i, (title, body) in enumerate(chapters):
        if not body or '｜' not in title:
            raise ValueError(f'第 {i+1} 章为空或标题格式不符')
        db['novelChapters'][i].update(title=title, body=body)
    opening = root / '预告字幕' / '晚风有信_E01开场60秒_预排.srt'
    db['openingSrt'] = {'name': opening.name, 'text': opening.read_text(encoding='utf-8')}
    payload = json.dumps(db, ensure_ascii=False, indent=2).replace('</', '<\\/')
    new = prefix + 'const INIT_DATA = ' + payload + data[end:]
    if new != html:
        page.write_text(new, encoding='utf-8')
    print('已核对并同步 24 集、48 张看板卡、19 章小说。')


if __name__ == '__main__':
    sync()
