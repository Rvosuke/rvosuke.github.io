"""Build the static paper list and fingerprint the local CSS and JavaScript.

Run after editing publications.json, styles.css, site.js or orbit.js. The HTML
outside the marked list is hand-authored. Older fingerprinted assets are kept
so visitors with cached HTML can still use their original bundle.
"""
import argparse
import hashlib
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('styles.css', 'site.js', 'orbit.js')
LINKS = {
    'paper': ('Paper', '论文'), 'project': ('Project', '项目'),
    'code': ('Code', '代码'), 'dataset': ('Dataset', '数据集'), 'pdf': ('PDF', 'PDF')
}


def bilingual(pair):
    en, zh = map(escape, pair)
    if en == zh:
        return en
    return f'<span class="en">{en}</span><span class="zh">{zh}</span>'


def bibtex(work):
    info = work['bib'].copy()
    kind, key = info.pop('type'), info.pop('key')
    fields = {
        'title': '{' + work['title'] + '}',
        'author': ' and '.join(work['authors']),
        'year': work['year'], **info, 'url': work['links']['paper']
    }
    body = ',\n'.join(f'  {name} = {{{value}}}' for name, value in fields.items())
    return f'@{kind}{{{key},\n{body}\n}}'


def paper(work):
    item_id = work['id']
    if not re.fullmatch('[a-z0-9-]+', item_id):
        raise ValueError(f'Invalid paper id: {item_id}')
    authors = []
    for index, author in enumerate(work['authors']):
        name = escape(author)
        if author == 'Zeyang Bai':
            name = f'<strong>{name}</strong>'
        if index < work.get('equal', 0):
            name += '<sup>*</sup>'
        authors.append(name.replace(' ', '&nbsp;'))
    poster, width, height = work['media']
    video = work.get('video')
    for filename in filter(None, (poster, video)):
        if Path(filename).name != filename or not (ROOT / 'assets/papers' / filename).is_file():
            raise ValueError(f'Missing media for {item_id}: {filename}')
    thumb = Path(poster).stem + '-thumb.webp'
    image = escape(thumb if (ROOT / 'assets/papers' / thumb).is_file() else poster)
    media = escape(video or poster)
    alt, alt_zh = map(escape, work['alt'])
    action = ('Play video', '播放视频') if video else ('Enlarge figure', '放大图片')
    icon = ('<path fill="currentColor" stroke="none" d="M7 4.4 20 12 7 19.6Z"/>' if video
            else '<path d="M4 10V4h6m4 0h6v6M4 14v6h6m4 0h6v-6"/>')
    venue = bilingual(label.format(year=work['year']) for label in work['venue'])
    distinction = ''
    if 'distinction' in work:
        label = bilingual(work['distinction'])
        if 'distinctionUrl' in work:
            distinction = f' <a class="distinction" href="{escape(work["distinctionUrl"])}">{label}</a>'
        else:
            distinction = f' <span class="distinction">{label}</span>'
    context = f'<span class="sr-only"> ({escape(work["name"])})</span>'
    links = '\n                '.join(
        f'<a href="{escape(url)}">{bilingual(LINKS[label])}{context}</a>'
        for label, url in work['links'].items()
    )
    return f'''        <article id="{item_id}" class="paper" data-topic="{escape(work['topic'])}" data-name="{escape(work['name'])}" aria-labelledby="{item_id}-title">
          <header class="paper-meta">
            <h3 id="{item_id}-title" lang="en"><a href="{escape(work['links']['paper'])}">{escape(work['title'])}</a></h3>
            <p class="authors" lang="en">{', '.join(authors)}</p>
            <p class="venue">{venue}{distinction}</p>
          </header>
          <a class="teaser {'video' if video else 'figure'}" href="assets/papers/{media}" aria-haspopup="dialog">
            <img src="assets/papers/{image}" width="{width}" height="{height}" alt="{alt}" data-alt-zh="{alt_zh}" loading="lazy" decoding="async">
            <span class="sr-only">{bilingual(action)}</span>
            <span class="media-icon js-only"><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg></span>
          </a>
          <div class="paper-body">
            <p class="summary">{bilingual(work['summary'])}</p>
            <div class="resources">
                {links}
                <button class="cite js-only" type="button" aria-haspopup="dialog">BibTeX{context}</button>
            </div>
            <template class="bib">{escape(bibtex(work))}</template>
          </div>
        </article>'''


def prepare(check=False):
    works = json.loads((ROOT / 'publications.json').read_text(encoding='utf-8'))
    if len({p['id'] for p in works}) != len(works):
        raise ValueError('Paper IDs must be unique.')
    if len({p['bib']['key'] for p in works}) != len(works):
        raise ValueError('Citation keys must be unique.')
    page = ROOT / 'index.html'
    original = page.read_text(encoding='utf-8')
    before, after = original.split('<!-- publications:start -->')
    _, after = after.split('<!-- publications:end -->')
    topics = set(re.findall(r'data-filter="([^"]+)"', before)) - {'all'}
    if {work['topic'] for work in works} != topics:
        raise ValueError('Publication topics and filter buttons must match.')
    updated = (before + '<!-- publications:start -->\n' + '\n'.join(map(paper, works))
               + '\n        <!-- publications:end -->' + after)
    for name in SOURCES:
        source = ROOT / name
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:12]
        target = Path('assets/site') / f'{source.stem}.{digest}{source.suffix}'
        destination = ROOT / target
        if check:
            if not destination.is_file() or destination.read_bytes() != data:
                raise SystemExit(f'Outdated generated asset: {target}. Run python3 scripts/prepare_assets.py')
        elif not destination.is_file() or destination.read_bytes() != data:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        pattern = (r'(?P<attr>(?:src|href)=")(?:assets/site/)?' + re.escape(source.stem)
                   + r'(?:\.[0-9a-f]{12})?' + re.escape(source.suffix) + '"')
        updated, count = re.subn(pattern, lambda m: m['attr'] + target.as_posix() + '"', updated)
        if count != 1:
            raise ValueError(f'Expected exactly one {name} reference in index.html')
    if check and original != updated:
        raise SystemExit('Outdated index.html. Run python3 scripts/prepare_assets.py')
    if not check and original != updated:
        page.write_text(updated, encoding='utf-8')
    print(f'{"Verified" if check else "Prepared"} {len(works)} papers and {len(SOURCES)} fingerprinted assets.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate without writing files')
    prepare(parser.parse_args().check)
