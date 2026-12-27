"""Create the one-page public CV. Optional dependencies: reportlab, fonttools, brotli."""
from io import BytesIO
import json
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as PDFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = A4
LEFT, TEXT, RIGHT = 36, 136, WIDTH - 36
INK, GREY, BLUE, AWARD = '#142032', '#405068', '#1554ad', '#a03d20'
SITE = 'https://baizey.rvosuke.com/'
JUN = 'https://people.ucas.ac.cn/~xiaojun?language=en'
ZHOU = 'https://kaichen-z.github.io/'
ZHAN = 'https://fnzhan.com/'


def register(name, source, weight=None):
    font = TTFont(ROOT / 'assets/fonts' / (source + '.woff2'))
    if weight is not None:
        instantiateVariableFont(font, {'wght': weight}, inplace=True)
        # Give each static instance its own PostScript name for PDF embedding.
        for record in font['name'].names:
            if record.nameID == 6:
                record.string = f'CV-{name}'.encode(record.getEncoding())
    font.flavor = None
    data = BytesIO()
    font.save(data)
    data.seek(0)
    pdfmetrics.registerFont(PDFont(name, data))


def create_cv():
    register('Regular', 'dm-sans', 400)
    register('Bold', 'dm-sans', 650)
    register('Serif', 'newsreader', 500)
    register('Name', 'ma-shan-zheng')
    path = ROOT / 'assets/Zeyang-Bai-CV.pdf'
    pdf = Canvas(str(path), pagesize=A4, pageCompression=1)
    pdf.setAuthor('Zeyang Bai')
    pdf.setCreator('Zeyang Bai')
    pdf.setTitle('Zeyang Bai | Academic CV')
    pdf.setSubject('3D vision and embodied AI')

    def line(x, y, value, style='Regular', size=10, color=GREY, url=None, align='left'):
        width = pdfmetrics.stringWidth(value, style, size)
        if align == 'right':
            x -= width
        if x + width > RIGHT + .1 or x < LEFT - .1 or y > HEIGHT - 23:
            raise ValueError(f'CV overflow at {x:.0f}, {y:.0f} ({width:.1f} pt): {value}')
        pdf.setFillColor(HexColor(color))
        pdf.setFont(style, size)
        pdf.drawString(x, HEIGHT-y, value)
        if url:
            pdf.linkURL(url, (x, HEIGHT-y-2.5, x+width, HEIGHT-y+size))
        return x + width

    def section(y, title, note=None):
        end = line(LEFT, y, title, 'Serif', 16.5, INK)
        edge = RIGHT
        if note:
            line(RIGHT, y-1, note, size=8.8, align='right')
            edge -= pdfmetrics.stringWidth(note, 'Regular', 8.8) + 10
        pdf.setStrokeColor(HexColor('#c7d3e4'))
        pdf.setLineWidth(.65)
        pdf.line(end+10, HEIGHT-y+4, edge, HEIGHT-y+4)

    def label(y, title, extra=None):
        end = line(LEFT, y, title, 'Bold', 9.0, BLUE)
        if end > TEXT - 5:
            raise ValueError(f'Label too wide: {title}')
        if extra:
            line(LEFT, y+13, extra, size=9.05)

    def role(y, dates, title, detail):
        label(y, dates)
        line(TEXT, y, title, 'Bold', 10.75, INK)
        if isinstance(detail, str):
            detail = [(detail, None)]
        x = TEXT
        for value, link in detail:
            x = line(x, y+14, value, size=9.75, color=BLUE if link else GREY, url=link)

    end = line(LEFT, 60, 'Zeyang Bai', 'Serif', 32, INK, SITE)
    line(end+11, 58, '白泽阳', 'Name', 18, GREY)
    line(RIGHT, 43, 'zeyangbai.rvo@gmail.com', size=10, color=BLUE,
         url='mailto:zeyangbai.rvo@gmail.com', align='right')
    links = [('Website', SITE), ('Google Scholar', 'https://scholar.google.com/citations?user=0zge9IYAAAAJ&hl=en'),
             ('GitHub', 'https://github.com/Rvosuke')]
    x = RIGHT - sum(pdfmetrics.stringWidth(label, 'Bold', 9.5) for label, _ in links) - 24
    for label_text, url in links:
        x = line(x, 59, label_text, 'Bold', 9.5, BLUE, url) + 12
    line(LEFT, 83, 'I study how machines infer structure from images. My work spans sparse-view 3D reconstruction,', size=11, color=INK)
    line(LEFT, 98, 'sequential 3D generation and world models for robot manipulation.', size=11, color=INK)

    section(128, 'Education')
    role(148, 'Sep 2025 – Present', 'University of Chinese Academy of Sciences',
         [('M.Eng. in Computer Applied Technology (expected Jun 2028), advised by ', None), ('Prof. Jun Xiao', JUN)])
    role(187, 'Sep 2021 – Jun 2025', 'Central South University', 'B.Eng. in Artificial Intelligence, School of Automation')

    section(231, 'Experience')
    role(251, 'Jul 2026 – Present', 'ByteDance · AIGC Algorithm Intern, Commercial AI',
         'I work on personalized video generation and generative recommendation.')
    role(290, 'Mar – Dec 2026', 'MIT and HKUST · Research Intern',
         [('I worked with ', None), ('Kaichen Zhou', ZHOU), (' and ', None), ('Prof. Fangneng Zhan', ZHAN),
          (' on 3D generation and robotics.', None)])
    role(329, 'Aug – Sep 2024', 'Newland · Algorithm Engineering Intern',
         'I helped integrate document retrieval into a question-answering system.')

    section(373, 'Publications and Preprints', '* Equal contribution')
    works = json.loads((ROOT / 'publications.json').read_text(encoding='utf-8'))
    stream = next(work for work in works if work['id'] == 'stream3d')
    award = stream['distinction'][0]
    labels = {
        'kiwi': ('arXiv', 'Preprint'),
        'stream3d': ('ECCV Workshop', 'OpenSUN3D'),
        'seeu': ('ECCV Workshop', '3DWM'),
        'lim': ('Pattern Recognition', '(Accepted)'),
        'graphsplat': ('ACM Multimedia', 'Oral'),
        'stroke-seg': ('IET Image Processing', 'Top Viewed')
    }
    y = 393
    for paper in works:
        venue, detail = labels[paper['id']]
        extra = str(paper['year']) + (' · ' + detail if detail else '')
        label(y, venue, detail if paper['id'] == 'lim' else extra)
        end = line(TEXT, y, paper['title'], 'Bold', 9.9, INK, paper['links']['paper'])
        if paper['id'] == 'stream3d':
            if end + 8 + pdfmetrics.stringWidth(award, 'Bold', 8.5) > RIGHT:
                raise ValueError('Insufficient space for the Stream3D award label')
            line(RIGHT, y, award, 'Bold', 8.5, AWARD, stream['distinctionUrl'], align='right')
        x = TEXT
        for i, name in enumerate(paper['authors']):
            if i:
                x = line(x, y+14, ', ', size=9.2)
            own = name == 'Zeyang Bai'
            x = line(x, y+14, name, 'Bold' if own else 'Regular', 9.2, INK if own else GREY)
            if i < paper.get('equal', 0):
                x = line(x, y+12, '*', 'Bold', 7.7, INK)
        y += 42

    section(y+8, 'Academic Service')
    label(y+29, 'Junior Organizer')
    line(TEXT, y+29, '1st Workshop on Physical World AI, NeurIPS 2026', color=BLUE,
         url='https://physworld-org.github.io/physworld.github.io/')
    label(y+48, 'Reviewer')
    line(TEXT, y+48, 'Pattern Recognition, Pacific Graphics 2026, MultiMedia Modeling 2027')

    section(y+79, 'Selected Honors')
    label(y+100, 'OpenSUN3D')
    venue = stream['venue'][0].format(year=stream['year'])
    line(TEXT, y+100, f'{stream["name"]} · {venue} · {award}', color=BLUE, url=stream['distinctionUrl'])
    label(y+119, 'UCAS')
    line(TEXT, y+119, 'Merit Student Award, 2026')
    label(y+138, 'National First Prize')
    line(TEXT, y+138, 'China Robot and Artificial Intelligence Competition')
    label(y+157, 'Central South Univ.')
    line(TEXT, y+157, 'Academic Scholarship, 2022–2025')
    pdf.showPage()
    pdf.save()
    print(f'Created {path}')


if __name__ == '__main__':
    create_cv()
