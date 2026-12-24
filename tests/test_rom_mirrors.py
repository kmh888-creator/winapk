import unittest
from urllib.parse import urlparse

from winapk.core.roms import MIRROR_PORTALS, mirror_portals


class MirrorPortalTests(unittest.TestCase):
    def test_portal_fields_and_urls(self):
        ids = set()
        for portal in MIRROR_PORTALS:
            self.assertTrue(portal.id)
            self.assertNotIn(portal.id, ids)
            ids.add(portal.id)
            self.assertTrue(portal.name)
            self.assertTrue(portal.desc)
            parsed = urlparse(portal.url)
            self.assertEqual(parsed.scheme, "https")
            self.assertTrue(parsed.netloc)
            self.assertIn(portal.category, {"android", "firmware", "general"})

    def test_required_domestic_categories(self):
        android = mirror_portals("android")
        general = mirror_portals("general")
        self.assertTrue(any("cernet.edu.cn" in p.url for p in android))
        self.assertTrue(any("bfsu.edu.cn" in p.url for p in android))
        self.assertTrue(any("ustc.edu.cn" in p.url for p in general))
        self.assertTrue(any("163.com" in p.url for p in general))

    def test_filter_returns_copy(self):
        filtered = mirror_portals("firmware")
        self.assertTrue(filtered)
        filtered.clear()
        self.assertTrue(mirror_portals("firmware"))
