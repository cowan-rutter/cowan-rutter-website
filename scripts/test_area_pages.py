#!/usr/bin/env python3
"""Checks for the area landing pages. Run from the repo root:

    python3 scripts/test_area_pages.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import area_pages as A  # noqa: E402


def listing(**kw):
    base = {"id": "cr-lst-1", "category": "commercial", "status": "let",
            "listingStatus": "available", "type": "Office", "use": "office",
            "title": "Unit 1, Somewhere", "address": "", "postcode": "SW6 2EH"}
    base.update(kw)
    return base


def page(path):
    return next(p for p in A.PAGES if p["path"] == path)


class Places(unittest.TestCase):
    def test_district_comes_from_the_postcode(self):
        self.assertEqual(A.district(listing(postcode="SW10 0SZ")), "SW10")
        self.assertEqual(A.district(listing(postcode="sw6 2eh")), "SW6")
        self.assertEqual(A.district(listing(postcode="")), "")

    def test_kings_road_but_not_new_kings_road(self):
        self.assertTrue(A.on_kings_road(listing(title="The Plaza, 535 Kings Road")))
        self.assertTrue(A.on_kings_road(listing(title="584 King\u2019s Road, Fulham")))
        self.assertFalse(A.on_kings_road(listing(title="69 New Kings Road, London")))
        self.assertFalse(A.on_kings_road(listing(title="57B New King's Road")))


class Matching(unittest.TestCase):
    def test_office_in_sw6_is_on_the_fulham_offices_page(self):
        self.assertTrue(A.matches(page("offices-to-let/fulham"), listing()))
        self.assertFalse(A.matches(page("offices-to-let/chelsea"), listing()))

    def test_type_beats_use_class(self):
        # The CRM sometimes records an office with a retail use class.
        l = listing(type="Office", use="retail", postcode="SW10 0SZ")
        self.assertTrue(A.matches(page("offices-to-let/chelsea"), l))

    def test_residential_and_sales_are_left_out_of_to_let_pages(self):
        self.assertFalse(A.matches(page("offices-to-let/fulham"), listing(category="residential")))
        self.assertFalse(A.matches(page("offices-to-let/fulham"), listing(status="sale")))

    def test_industrial_page_takes_sales_too(self):
        l = listing(type="Industrial", use="industrial", status="sale")
        self.assertTrue(A.matches(page("industrial-units/fulham"), l))


class Pages(unittest.TestCase):
    def test_live_listings_are_cards_and_let_ones_are_the_record(self):
        live = listing(id="cr-lst-2", title="Live Office")
        let = listing(id="cr-lst-3", title="Let Office", listingStatus="let-agreed", sqft=500)
        html, entry = A.build(page("offices-to-let/fulham"), [live, let])
        self.assertIn("Available now (1)", html)
        self.assertIn("Live Office", html)
        self.assertIn("Recently let by Cowan &amp; Rutter", html)
        self.assertIn("Let Office", html)
        self.assertIn('"@type": "CollectionPage"', html)
        self.assertNotIn("noindex", html)
        self.assertEqual(entry["path"], "/offices-to-let/fulham/")

    def test_an_empty_page_is_kept_out_of_the_index(self):
        html, entry = A.build(page("offices-to-let/fulham"), [])
        self.assertIn("noindex, follow", html)
        self.assertIn("Nothing available at the moment", html)
        self.assertIsNone(entry)

    def test_every_page_links_to_the_others(self):
        html, _ = A.build(page("offices-to-let/fulham"), [])
        for p in A.PAGES:
            if p["path"] != "offices-to-let/fulham":
                self.assertIn(f'href="/{p["path"]}/"', html)

    def test_paths_are_unique(self):
        paths = [p["path"] for p in A.PAGES]
        self.assertEqual(len(paths), len(set(paths)))


if __name__ == "__main__":
    unittest.main(verbosity=1)
