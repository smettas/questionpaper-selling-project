import unittest
from io import BytesIO
from PIL import Image
from .pdf import InternalHeaderLogo

class HeaderRefinementTests(unittest.TestCase):
    def test_logo_enlarged_without_layout_growth(self):
        for size in [(100,100),(200,100),(100,200)]:
            b=BytesIO(); Image.new('RGB',size).save(b,'PNG')
            logo=InternalHeaderLogo(b.getvalue())
            scale=min(32/size[1],42/size[0])
            self.assertEqual(logo.wrap(100,100),(size[0]*scale,size[1]*scale))
            self.assertAlmostEqual(logo.image.drawHeight,logo.height*1.25)
