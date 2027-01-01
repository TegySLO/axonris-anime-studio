import unittest

import manga_layout


class TestMangaPageLayout(unittest.TestCase):
    def test_four_equal_strips_is_rejected(self):
        # MANGA-REVIZIJA-pocasen-zacetek.md: v1's real mistake, 8 equal 16:9
        # strips across 2 pages -- "size has no rhythm" and is the failure
        # this function exists to catch.
        page = [{"size": "medium"}, {"size": "medium"}, {"size": "medium"}, {"size": "medium"}]
        errors = manga_layout.validate_manga_page(page)
        self.assertTrue(errors)
        self.assertIn("same size", errors[0])

    def test_varied_panel_sizes_is_accepted(self):
        page = [{"size": "large"}, {"size": "small"}, {"size": "medium"}, {"size": "small"}, {"size": "large"}]
        self.assertEqual(manga_layout.validate_manga_page(page), [])

    def test_empty_page_is_an_error(self):
        self.assertTrue(manga_layout.validate_manga_page([]))

    def test_single_full_page_splash_is_allowed(self):
        # One large panel alone is a deliberate splash page, not a monotony failure.
        self.assertEqual(manga_layout.validate_manga_page([{"size": "large"}]), [])

    def test_check_panel_size_variation_across_several_pages(self):
        pages = [
            [{"size": "medium"}, {"size": "medium"}, {"size": "medium"}, {"size": "medium"}],
            [{"size": "large"}, {"size": "small"}, {"size": "medium"}],
        ]
        errors = manga_layout.check_panel_size_variation(pages)
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
