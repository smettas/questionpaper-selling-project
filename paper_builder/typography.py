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

FONT_STYLES = (
    ('PaperSerif', 'BOOKOS.TTF', 'DejaVuSerif.ttf', False, False),
    ('PaperSerif-Bold', 'BOOKOSB.TTF', 'DejaVuSerif-Bold.ttf', True, False),
    ('PaperSerif-Italic', 'BOOKOSI.TTF', 'DejaVuSerif-Italic.ttf', False, True),
    ('PaperSerif-BoldItalic', 'BOOKOSBI.TTF', 'DejaVuSerif-BoldItalic.ttf', True, True),
)
FONT_ERROR = ('Paper export temporarily unavailable: Bookman Old Style fonts are not configured. '
              'Contact the administrator. No new paper or credit charge has been created.')


def font_directory():
    configured = os.getenv('OJAS_BOOKMAN_FONT_DIR')
    return Path(configured) if configured else (Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts' if os.name == 'nt' else Path('/app/private-fonts'))


def validate_font(alias, path, bold, italic):
    from fontTools.ttLib import TTFont as InspectFont
    font = TTFont(alias, str(path))
    name = font.face.name
    if isinstance(name, bytes):
        name = name.decode('latin1')
    normalized = ''.join(c.lower() for c in name if c.isalnum())
    if ('bookmanoldstyle' not in normalized or ('bold' in normalized) != bold
            or ('italic' in normalized) != italic):
        raise ValueError('Incorrect Bookman Old Style face: ' + path.name)
    with InspectFont(str(path), lazy=True) as inspected:
        flags = inspected['OS/2'].fsType
        # ReportLab embeds subsets. Restricted, no-subsetting and bitmap-only fonts cannot be used.
        if flags & (0x0002 | 0x0100 | 0x0200):
            raise ValueError('Font embedding/subsetting flags are incompatible: ' + path.name)
    return font


@lru_cache(maxsize=1)
def font_status():
    directory = font_directory()
    paths = {}
    try:
        fonts = []
        for alias, filename, _, bold, italic in FONT_STYLES:
            path = directory / filename
            if not path.is_file():
                path = directory / filename.lower()
            paths[alias] = str(path)
            fonts.append(validate_font(alias, path, bold, italic))
        exact = True
        error = ''
    except Exception as exc:
        # Keep previews/layout inspection available, but block all new final exports.
        exact = False
        error = type(exc).__name__ + ': ' + str(exc)
        logging.getLogger(__name__).warning('Bookman Old Style unavailable (%s); final paper exports are blocked. Configure OJAS_BOOKMAN_FONT_DIR.', type(exc).__name__)
        base = Path(get_data_path()) / 'fonts' / 'ttf'
        fonts = [TTFont(alias, str(base / fallback)) for alias, _, fallback, _, _ in FONT_STYLES]
        paths = {}
    for font in fonts:
        pdfmetrics.registerFont(font)
    pdfmetrics.registerFontFamily('PaperSerif', normal='PaperSerif', bold='PaperSerif-Bold',
                                 italic='PaperSerif-Italic', boldItalic='PaperSerif-BoldItalic')
    return {'exact': exact, 'directory': str(directory), 'pdf_font': FONT_NAME if exact else 'DejaVu Serif (preview only)',
            'paths': paths, 'error': error}


def require_export_fonts():
    from django.conf import settings
    status = font_status()
    # Existing isolated renderer tests explicitly opt in to a substitute. Never set this in production.
    if not status['exact'] and not getattr(settings, 'INTERNAL_ALLOW_FONT_FALLBACK', False):
        raise ValueError(FONT_ERROR)
    return status


def math_font_config():
    status = font_status()
    if not status['exact']:
        return {'mathtext.fontset': 'dejavuserif'}
    from matplotlib.font_manager import FontProperties
    paths = status['paths']
    def pattern(alias):
        return FontProperties(fname=paths[alias]).get_fontconfig_pattern()
    return {'mathtext.fontset': 'custom', 'mathtext.rm': pattern('PaperSerif'),
            'mathtext.it': pattern('PaperSerif-Italic'), 'mathtext.bf': pattern('PaperSerif-Bold'),
            'mathtext.bfit': pattern('PaperSerif-BoldItalic'), 'mathtext.sf': pattern('PaperSerif'),
            'mathtext.tt': pattern('PaperSerif'), 'mathtext.cal': pattern('PaperSerif-Italic'),
            'mathtext.fallback': 'stix'}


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


def finalize_word_fonts(doc):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    def apply(rpr, math=False):
        if not math:
            fonts = rpr.find(qn('w:rFonts'))
            if fonts is None:
                fonts = OxmlElement('w:rFonts'); rpr.insert(0, fonts)
            for name in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme','csTheme'):
                fonts.attrib.pop(qn('w:'+name),None)
            for name in ('ascii','hAnsi','eastAsia','cs'):
                fonts.set(qn('w:'+name), FONT_NAME)
        for tag in ('sz','szCs'):
            element = rpr.find(qn('w:'+tag))
            if element is None:
                # Use python-docx schema-order helpers where available.
                helper = getattr(rpr, 'get_or_add_'+tag, None)
                if helper:
                    element = helper()
                else:
                    element = OxmlElement('w:'+tag); rpr.append(element)
            element.set(qn('w:val'), str(FONT_SIZE * 2))
    # Normal text, tables, and headers/footers, including direct run overrides.
    for part in doc.part.package.parts:
        if not getattr(part, 'content_type', '').endswith(('document.main+xml','header+xml','footer+xml','styles+xml')):
            continue
        element = part.element
        for run in element.xpath('.//w:r'):
            apply(run.get_or_add_rPr())
        for rpr in element.xpath('.//w:docDefaults/w:rPrDefault/w:rPr'):
            apply(rpr)
        for run in element.xpath('.//m:r'):
            rpr = run.find(qn('w:rPr'))
            if rpr is None:
                rpr = OxmlElement('w:rPr')
                math_rpr = run.find(qn('m:rPr'))
                run.insert(1 if math_rpr is not None else 0, rpr)
            apply(rpr, math=True)


def pdf_coverage(details, width):
    from xml.sax.saxutils import escape
    from reportlab.platypus import Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    lines = details.get('instruction_lines') or []
    if not details.get('covered_chapters') and not lines: return []
    font_status()
    style = ParagraphStyle('CoveredChapters',fontName='PaperSerif',fontSize=11,leading=14,spaceAfter=3)
    result=[]
    if lines:
        result.append(Paragraph('<b>Instructions</b>',style))
        result.extend(Paragraph(escape(f"{i}. {line}"),style) for i,line in enumerate(lines,1))
        result.append(Spacer(1,4))
    if not details.get('covered_chapters'): return result+[Spacer(1,6)]
    if details.get('test_summary'): result.append(Paragraph(escape(str(details['test_summary'])),style))
    result.append(Paragraph('<b>Chapters covered in this test</b>',style))
    result.extend(Paragraph(escape(str(line)),style) for line in details['covered_chapters'])
    return result+[Spacer(1,8)]


def word_coverage(doc, details):
    from docx.shared import Pt
    lines = details.get('instruction_lines') or []
    if lines:
        p=doc.add_paragraph();p.add_run('Instructions').bold=True
        p.paragraph_format.space_after=Pt(3)
        for i,line in enumerate(lines,1):
            p=doc.add_paragraph(f"{i}. {line}");p.paragraph_format.space_after=Pt(3)
    if not details.get('covered_chapters'): return
    if details.get('test_summary'): doc.add_paragraph(details['test_summary'])
    p=doc.add_paragraph();p.add_run('Chapters covered in this test').bold=True
    p.paragraph_format.space_after=Pt(3)
    for line in details['covered_chapters']:
        p=doc.add_paragraph(line);p.paragraph_format.space_after=Pt(3)
