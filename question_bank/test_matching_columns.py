import unittest
from paper_builder.table_rows import content_rows

class MatchingColumnTests(unittest.TestCase):
    def test_screenshot_variants(self):
        for head, rows in [
            ('Column I | Column II', ['(a) Capsule | (i) Haploid, first stage of the moss gametophyte','(b) Protonema | (ii) Diploid, part of the sporophyte','(c) Gemma | (iii) Haploid, multicellular asexual bud','(d) Spore | (iv) Haploid, product of meiosis']),
            ('Column I | Column II', ['A. Branchiostoma | I. Dog fish','B. Carcharodon | II. Great white shark','C. Scoliodon | III. Amphioxus (lancelet)','D. Petromyzon | IV. Lamprey']),
            ('List I | List II', ['(A) Eucalyptus | (1) Liverwort','(B) Cycas | (2) Coralloid roots'])]:
            with self.subTest(head=head, rows=rows):
                result=list(content_rows('Match the following.\n'+head+'\n'+'\n'.join(rows)+'\nChoose the correct option.'))
                self.assertEqual(result[1], [head.split(' | ')]+[r.split(' | ') for r in rows])
                self.assertEqual(result[2], 'Choose the correct option.')
    def test_stacked(self):
        self.assertEqual(list(content_rows('Column I\n(a) Alpha\n(b) Beta\nColumn II\n(i) First\n(ii) Second')), [[['Column I','Column II'],['(a) Alpha','(i) First'],['(b) Beta','(ii) Second']]])
    def test_blank_lines(self):
        self.assertEqual(len(list(content_rows('Column I | Column II\n\nA. Alpha | I. First\n\nB. Beta | II. Second'))[0]),3)
    def test_math(self):
        for s in ['P(A | B) = 1/2','Find |x| if x = -4.','P(A | B)\nP(B | A)','Statement I: |A| = 0.\nStatement II: |B| = 1.']:
            self.assertEqual(list(content_rows(s)),s.splitlines())
    def test_math_in_matching(self):
        self.assertEqual(list(content_rows('Column I | Column II\n(A) |x| + 2 | (1) P(A | B)'))[0][1],['(A) |x| + 2','(1) P(A | B)'])
    def test_data_table(self):
        self.assertEqual(list(content_rows('The table:\nx | y\n1 | 2\n3 | 4'))[1],[['x','y'],['1','2'],['3','4']])
