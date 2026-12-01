"""Shared 11-point export typography. Font binaries are supplied by the operator."""
import logging
import os
from functools import lru_cache
from pathlib import Path
from matplotlib import get_data_path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_NAME = 'Bookman Old Style'
FONT_SIZE = 11

@lru_cache(maxsize=1)
def font_status():
    configured = os.getenv('OJAS_BOOKMAN_FONT_DIR')
    directory = Path(configured) if configured else (Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts' if os.name == 'nt' else Path('/app/private-fonts'))
    files = [directory / 'BOOKOS.TTF', directory / 'BOOKOSB.TTF']
    # Windows installations sometimes use lowercase file names; Linux is case-sensitive.
    files = [p if p.is_file() else p.with_name(p.name.lower()) for p in files]
    try:
        regular, bold = [TTFont(alias, str(p)) for alias, p in zip(('PaperSerif', 'PaperSerif-Bold'), files)]
        for f, expect_bold in ((regular, False), (bold, True)):
            name = f.face.name
            if isinstance(name, bytes): name = name.decode('latin1')
            if 'bookmanoldstyle' not in ''.join(c.lower() for c in name if c.isalnum()) or ('bold' in name.lower()) != expect_bold:
                raise ValueError('Font is not Bookman Old Style.')
        exact = True
    except Exception as exc:
        # Existing commercial exports remain usable when the licensed font is absent.
        # Internal final generation checks this status and refuses a silent substitution.
        logging.getLogger(__name__).warning('Bookman Old Style unavailable (%s); existing PDF exports use DejaVu Serif. Configure OJAS_BOOKMAN_FONT_DIR.', type(exc).__name__)
        base = Path(get_data_path()) / 'fonts' / 'ttf'
        regular = TTFont('PaperSerif', str(base/'DejaVuSerif.ttf'))
        bold = TTFont('PaperSerif-Bold', str(base/'DejaVuSerif-Bold.ttf'))
        exact = False
    pdfmetrics.registerFont(regular); pdfmetrics.registerFont(bold)
    pdfmetrics.registerFontFamily('PaperSerif', normal='PaperSerif', bold='PaperSerif-Bold', italic='PaperSerif', boldItalic='PaperSerif-Bold')
    return {'exact': exact, 'directory': str(directory), 'pdf_font': FONT_NAME if exact else 'DejaVu Serif'}


def word_fonts(doc):
    from docx.shared import Pt
    from docx.oxml.ns import qn
    from docx.enum.style import WD_STYLE_TYPE
    for style in doc.styles:
        if style.type in (WD_STYLE_TYPE.PARAGRAPH, WD_STYLE_TYPE.CHARACTER, WD_STYLE_TYPE.TABLE):
            style.font.name = FONT_NAME
            style.font.size = Pt(FONT_SIZE)
            fonts = style.element.get_or_add_rPr().rFonts
            for name in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme','csTheme'):
                fonts.attrib.pop(qn('w:'+name),None)
            for name in ('ascii','hAnsi','eastAsia','cs'):
                fonts.set(qn('w:'+name), FONT_NAME)


def pdf_coverage(details, width):
    from xml.sax.saxutils import escape
    from reportlab.platypus import Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    if not details.get('covered_chapters'): return []
    font_status()
    style = ParagraphStyle('CoveredChapters',fontName='PaperSerif',fontSize=11,leading=14,spaceAfter=3)
    result=[]
    if details.get('test_summary'): result.append(Paragraph(escape(str(details['test_summary'])),style))
    result.append(Paragraph('<b>Chapters covered in this test</b>',style))
    result.extend(Paragraph(escape(str(line)),style) for line in details['covered_chapters'])
    return result+[Spacer(1,8)]


def word_coverage(doc, details):
    from docx.shared import Pt
    if not details.get('covered_chapters'): return
    if details.get('test_summary'): doc.add_paragraph(details['test_summary'])
    p=doc.add_paragraph();p.add_run('Chapters covered in this test').bold=True
    p.paragraph_format.space_after=Pt(3)
    for line in details['covered_chapters']:
        p=doc.add_paragraph(line);p.paragraph_format.space_after=Pt(3)
