"""Isolated renderer tests; no database or deployment access required."""
from collections import Counter
from io import BytesIO
import re
import unittest
from unittest.mock import patch
from pathlib import Path
import pypdfium2 as pdfium
from paper_builder.test_continuous_layout import fixture
from paper_builder.pdf import build_pdf
from paper_builder.table_rows import content_rows
from paper_builder.typography import font_status


def pdf_text(raw):
    document = pdfium.PdfDocument(raw)
    try:
        result = []
        for page in document:
            textpage = page.get_textpage()
            result.append(textpage.get_text_range())
            textpage.close(); page.close()
        return result
    finally:
        document.close()


class InternalRenderingUpdateTests(unittest.TestCase):
    def test_internal_answer_does_not_repeat_marker_and_three_digit_number_has_gap(self):
        details, sections = fixture()
        details.update(internal_layout=True, continuous_layout=True,
                       section_starts=[112], start_number=112)
        question = sections[0][1][0]
        question.structured = {
            "stem": "Question stem.",
            "options": ["One", "Two", "Three", "Four"],
            "hint": "(1) Correct solution.",
            "diagrams": [],
        }
        question.correct_option = 1
        with patch('paper_builder.typography.require_export_fonts', return_value=font_status()):
            solution = build_pdf(details, [("Biology", [question])], mode="answer")
        text = "\n".join(pdf_text(solution))
        self.assertIn("Correct solution.", text)
        self.assertEqual(text.count("(1)"), 1)
        self.assertRegex(text, r"112\.\s+\(1\)")

    def test_unequal_matching_rows(self):
        rows = list(content_rows('List I | List II\nA. Alpha | I. First\nB. Beta | II. Second\nC. Gamma | III. Third\nD. Delta | IV. Fourth\n| V. Fifth\nChoose the answer.'))
        self.assertEqual(rows[0][-1], ['', 'V. Fifth'])
        self.assertEqual(len(rows[0]), 6)
        self.assertEqual(rows[1], 'Choose the answer.')
        self.assertEqual(list(content_rows('List I | List II\nA. A | I. One\nB. B |'))[0][-1], ['B. B', ''])

    def test_complete_question_and_solution_pdfs(self):
        details, sections = fixture()
        details.update(internal_layout=True, continuous_layout=True,
                       title='NMT (NEET MODEL TEST) – 20', exam_corner='NEET MODEL EXAM (NMT) – 20',
                       institution='OJAS ONE ACADEMY OF EXCELLENCE', answer_title='Detailed Solutions')
        details['logo'] = (Path(__file__).resolve().parents[1]/'mobile'/'assets'/'icon.png').read_bytes()
        for _, questions in sections:
            for q in questions:
                n = re.search(r'QMARK(\d+)', q.structured['stem'])[1]
                q.structured['hint'] = f'SOLUTION{n} explanation of the answer.'
        sections[0][1][0].structured['stem'] += '\n| V. Fifth'
        sections[0][1][1].structured['stem'] += r' Find \(\frac{1}{2}\) and H₂SO₄.'
        sections[0][1][2].structured['stem'] += '\nAssertion: ASSERTIONMARK is the first statement.\nReason: REASONMARK is the second statement.'
        sections[0][1][3].structured['stem'] += '\n' + 'An extended statement with explanatory details. ' * 65
        # In an isolated environment, substitute only the font guard, not rendering.
        # Production still requires the exact Bookman Old Style fonts.
        with patch('paper_builder.typography.require_export_fonts', return_value=font_status()):
            old = build_pdf({**details,'internal_layout':False},sections,mode='answer')
            question = build_pdf(details,sections,mode='question')
            solutions = build_pdf(details,sections,mode='answer')
        qpages, spages = pdf_text(question), pdf_text(solutions)
        qtext, stext = '\n'.join(qpages), '\n'.join(spages)
        self.assertEqual(Counter(re.findall(r'QMARK\d{3}',qtext)),Counter(f'QMARK{i:03d}' for i in range(1,181)))
        self.assertEqual(Counter(re.findall(r'SOLUTION\d{3}',stext)),Counter(f'SOLUTION{i:03d}' for i in range(1,181)))
        self.assertEqual(Counter(re.findall(r'Option [1-4] for question \d+',qtext)),Counter(f'Option {x} for question {i}' for i in range(1,181) for x in range(1,5)))
        self.assertNotIn('LONGTERM',qtext.upper()); self.assertNotIn('LONGTERM',stext.upper())
        self.assertNotIn('SOLUTION001',qtext)
        self.assertIn('NMT (NEET MODEL TEST)',qpages[0]); self.assertIn('06-12-2026',qpages[0]); self.assertIn('Max. Marks: 720',qpages[0])
        self.assertIn('V. Fifth',qtext)
        self.assertTrue(any('ASSERTIONMARK' in p and 'REASONMARK' in p for p in qpages))
        for pages in (qpages,spages):
            for number, text in enumerate(pages,1):
                self.assertIn('OJAS ONE ACADEMY OF EXCELLENCE',text)
                self.assertIn(f'Page {number}',text)
                self.assertGreaterEqual(text.count('OJAS ONE'),2)
        self.assertLessEqual(len(spages),len(pdf_text(old)))
        print(f'Internal fixture: {len(qpages)} question pages; {len(spages)} solution pages (previous solution layout {len(pdf_text(old))}).')


if __name__ == '__main__':
    unittest.main()
