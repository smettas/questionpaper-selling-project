import sys, unittest, re, io
from types import SimpleNamespace
from collections import Counter
from datetime import date
try:
    import fitz
except ImportError:
    fitz = None
from PIL import Image, ImageDraw
from base64 import b64encode
from paper_builder.pdf import build_pdf
from paper_builder.structured import body_style
from paper_builder.typography import font_status

def fixture():
    b=io.BytesIO(); im=Image.new('RGB',(500,340),'white'); dr=ImageDraw.Draw(im); dr.rectangle((10,10,480,320),outline='black',width=3); dr.text((20,20),'Diagram',fill='black'); im.save(b,format='PNG')
    logo=b.getvalue()
    details=dict(title='NMT – 20 | Longterm',institution='OJAS ONE Academy of Excellence',logo=logo,date=date(2026,12,6),duration=180,marks=720,start_number=1,page_columns='two',option_layout='two',watermark='',section_starts=[1,46,91,136])
    sections=[]
    for section in ['Physics','Chemistry','Botany','Zoology']:
        qs=[]
        for i in range(45):
            n=len(sections)*45+i+1
            stem=f'Question token QMARK{n:03d} '+('The following statement describes the experimental conditions. Choose the correct response from the alternatives given below. '* (1+i%3))
            if i%9==0: stem+='\nList I | List II\nA. First | I. One\nB. Second | II. Two\nC. Third | III. Three\nD. Fourth | IV. Four'
            diagrams=[dict(placement='question',png=b64encode(logo).decode())] if i%5==0 else []
            qs.append(SimpleNamespace(structured=dict(stem=stem,options=[f'Option {x} for question {n}' for x in range(1,5)],hint='Explanation',diagrams=diagrams),artwork=None,hint=None,correct_option=1))
        sections.append((section,qs))
    return details,sections

class CompactTests(unittest.TestCase):
    @unittest.skipIf(fitz is None, "Install PyMuPDF for PDF text and diagram checks")
    def test_pdf_flow(self):
        details,sections=fixture()
        # Preview removes number gutter, so use real path with only the font guard substituted.
        from unittest.mock import patch
        with patch('paper_builder.typography.require_export_fonts',return_value=font_status()):
            old=build_pdf(details,sections,mode='question')
            new=build_pdf({**details,'continuous_layout':True},sections,mode='question')
        a=fitz.open(stream=old,filetype='pdf'); b=fitz.open(stream=new,filetype='pdf')
        print('Synthetic 180-question fixture: old pages',len(a),'new pages',len(b))
        self.assertLess(len(b),len(a))
        text='\n'.join(p.get_text() for p in b)
        self.assertEqual(Counter(re.findall(r'QMARK\d{3}',text)),Counter(f'QMARK{i:03d}' for i in range(1,181)))
        numbers=[]
        for p in b:
            for line in p.get_text().splitlines():
                if re.match(r'^\d{1,3}\.(?:\s|$)',line.strip()):numbers.append(int(line.strip().split('.')[0]))
        self.assertEqual(sorted(numbers),list(range(1,181)))
        self.assertEqual(body_style().fontSize,11)
        self.assertIn('OJAS ONE Academy of Excellence',text)
        # Every question option remains present once, including column continuations.
        self.assertEqual(Counter(re.findall(r'Option [1-4] for question \d+',text)), Counter(f'Option {x} for question {n}' for n in range(1,181) for x in range(1,5)))
        self.assertEqual(sum(len(p.get_image_info()) for p in a),sum(len(p.get_image_info()) for p in b))
    def test_font_size(self): self.assertEqual(body_style().fontSize,11)
    def test_scientific_scripts(self):
        from paper_builder.structured import normalize_math
        self.assertEqual(normalize_math('m s⁻¹; H₂SO₄; μ₀'), 'm s<sup>−1</sup>; H<sub>2</sub>SO<sub>4</sub>; μ<sub>0</sub>')
        self.assertEqual(normalize_math(r'\(\sqrt{2}\) <sup>2</sup>'), r'\(\sqrt{2}\) <sup>2</sup>')
    def test_symbol_fallback(self):
        from unittest.mock import patch
        from paper_builder.structured import safe_glyph_text, symbol_font, normalize_math
        from reportlab.pdfbase import pdfmetrics
        body_style()
        self.assertEqual(normalize_math('Xₗ + I₁'), 'X<sub>l</sub> + I<sub>1</sub>')
        cmap = pdfmetrics.getFont('PaperSerif').face.charWidths
        with patch.dict(cmap, {}, clear=True):
            self.assertIn('PaperSymbolFallback', safe_glyph_text('−'))
            self.assertIn('−', safe_glyph_text('−'))
            self.assertIn('PaperSymbolFallback', safe_glyph_text('≪'))
            self.assertIn('≪', safe_glyph_text('≪'))
        with self.assertRaises(ValueError):
            safe_glyph_text(chr(0x10ffff))
    def test_word_continuous_layout(self):
        try:
            from paper_builder.word import build_word
        except ModuleNotFoundError as exc:
            if exc.name == 'latex2mathml': self.skipTest('latex2mathml unavailable in this test environment')
            raise
        from unittest.mock import patch
        from docx import Document
        details,sections=fixture()
        with patch('paper_builder.typography.require_export_fonts',return_value=font_status()):
            doc=Document(io.BytesIO(build_word({**details,'continuous_layout':True},sections,'question')))
        text='\n'.join(p.text for p in doc.paragraphs)
        self.assertEqual(Counter(re.findall(r'QMARK\d{3}',text)),Counter(f'QMARK{i:03d}' for i in range(1,181)))
        for p in doc.paragraphs:
            if 'QMARK' in p.text: self.assertTrue(p.paragraph_format.keep_with_next)
        self.assertEqual(doc.styles['Normal'].font.size.pt,11)
if __name__=='__main__':
    unittest.main(verbosity=2)
