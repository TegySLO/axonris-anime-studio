# manga_layout.py -- MANGA-REVIZIJA-pocasen-zacetek.md + GLOBOKA-ANALIZA
# section 2, acceptance test 2.
#
# Manga page != e-konte != clean reference -- panel size carries weight
# and time. v1's real failure was 8 identical 16:9 strips: no rhythm, no
# manga. A page with no size variation reads as e-konte cut into boxes,
# not manga.
from __future__ import annotations


def validate_manga_page(panels: list[dict]) -> list[str]:
    if not panels:
        return ["manga page has no panels"]
    if len(panels) == 1:
        return []  # a single large splash panel is a deliberate choice, not monotony
    sizes = {p.get("size") for p in panels}
    if len(sizes) == 1:
        return [f"all {len(panels)} panels are the same size ({sizes.pop()}) -- size must carry time/weight, vary it"]
    return []


def check_panel_size_variation(pages: list[list[dict]]) -> list[str]:
    errors = []
    for i, page in enumerate(pages):
        page_errors = validate_manga_page(page)
        errors.extend(f"page {i + 1}: {e}" for e in page_errors)
    return errors
