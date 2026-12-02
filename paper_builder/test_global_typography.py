from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from django.test import SimpleTestCase, override_settings
from docx import Document
from docx.oxml.ns import qn
from paper_builder import typography as t
from paper_builder.pdf import build_pdf
from paper_builder.word import build_word
from paper_builder.structured import equation_png

class GlobalTypographyTests(SimpleTestCase):
    def fixture(self):
        details=dict(title='Global format test',institution='OJAS ONE',logo=None,date=None,
                     duration=30,marks=4,start_number=1,page_columns='two',option_layout='two',
                     covered_chapters=['Physics: Example'],watermark='')
        q=SimpleNamespace(structured={'stem':r'Assertion: Find \(\frac{1}{2}\).',
                          'options':['One','Two','Three','Four'],'hint':'Detailed explanation.',
                          'diagrams':[]},correct_option=2,hint=None,artwork=None)
        return details,[('Physics',[q])]

    @override_settings(INTERNAL_ALLOW_FONT_FALLBACK=False)
    def test_missing_fonts_block_final_pdf_and_word(self):
        with patch.object(t,'font_status',return_value={'exact':False}):
            with self.assertRaisesRegex(ValueError,'Bookman Old Style'):
                build_pdf(*self.fixture(),mode='question')
            with self.assertRaisesRegex(ValueError,'Bookman Old Style'):
                build_word(*self.fixture(),'question')

    def test_real_four_faces_and_export(self):
        status=t.font_status()
        self.assertTrue(status['exact'],status['error'])
        self.assertEqual(len(status['paths']),4)
        for mode in ('question','answer','combined','paired'):
            pdf=build_pdf(*self.fixture(),mode=mode)
            self.assertTrue(pdf.startswith(b'%PDF'))
            self.assertIn(b'BookmanOldStyle',pdf)
            self.assertIn(b'/FontFile2',pdf)
            doc=Document(BytesIO(build_word(*self.fixture(),mode)))
            for run in doc.element.xpath('.//w:r'):
                rpr=run.find(qn('w:rPr'))
                self.assertEqual(rpr.find(qn('w:rFonts')).get(qn('w:ascii')),t.FONT_NAME)
                self.assertEqual(rpr.find(qn('w:sz')).get(qn('w:val')),'22')
            for run in doc.element.xpath('.//m:r'):
                self.assertEqual(run.find(qn('w:rPr')).find(qn('w:sz')).get(qn('w:val')),'22')
        self.assertTrue(equation_png(r'\sqrt{3}+\frac{1}{2}')[0].startswith(b'\x89PNG'))

    def test_legacy_coverage_uses_shared_implementation(self):
        from test_patterns import exporting
        self.assertIs(exporting.pdf_coverage,t.pdf_coverage)
        self.assertIs(exporting.word_coverage,t.word_coverage)

    def test_direct_word_override_is_normalized(self):
        from docx.shared import Pt
        doc=Document();t.word_fonts(doc)
        run=doc.add_paragraph().add_run('Example');run.font.name='Arial';run.font.size=Pt(8);run.bold=True
        t.finalize_word_fonts(doc)
        self.assertEqual(run.font.name,t.FONT_NAME);self.assertEqual(run.font.size.pt,11)
        self.assertTrue(run.bold)
