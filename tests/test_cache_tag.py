import io
import os
import re
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CacheTagTest(unittest.TestCase):
    def test_index_cache_tag_matches_sw(self):
        html = io.open(ROOT + '/index.html', encoding='utf-8').read()
        sw = io.open(ROOT + '/sw.js', encoding='utf-8').read()
        m = re.search(r"const CACHE_TAG='([^']+)'", html)
        self.assertIsNotNone(m, 'CACHE_TAG مش موجود في index.html')
        s = re.search(r"CACHE=PREFIX\+'([^']+)'", sw)
        self.assertIsNotNone(s, 'CACHE مش موجود في sw.js')
        self.assertEqual(m.group(1), s.group(1), 'رقم الكاش في index.html مش مطابق لـ sw.js')

    def test_me_page_shows_cache_tag(self):
        html = io.open(ROOT + '/index.html', encoding='utf-8').read()
        self.assertIn('كاش <b>${CACHE_TAG}</b>', html)
        self.assertNotIn('كاش <b>v54</b>', html)


if __name__ == '__main__':
    unittest.main()
