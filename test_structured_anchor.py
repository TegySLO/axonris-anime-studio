# test_structured_anchor.py -- closes POST-SYNC-STORY-AUDIT.md's pre_reveal
# bug class (P1/P2/P3/P5) by construction: base identity and reveal traits
# are separate FIELDS, never one prose string that gets sentence-trimmed.
# There is no text to split, so there is nothing to split wrong.
import unittest

import structured_anchor


def _sample_anchor():
    return structured_anchor.build_anchor(
        base_identity=["tall broad-shouldered forge-smith silhouette", "close-cropped dark hair"],
        reveal_traits={"gauntlet": "left gauntlet fused to his forearm, glowing #ff8a3d"},
    )


class TestStructuredAnchor(unittest.TestCase):
    def test_revealed_includes_base_identity_and_every_reveal_trait(self):
        text = structured_anchor.render_anchor_text(_sample_anchor(), "revealed")
        self.assertIn("forge-smith silhouette", text)
        self.assertIn("gauntlet", text)

    def test_pre_reveal_keeps_full_base_identity_p1_fix(self):
        # POST-SYNC P1: the old sentence-trimmer could wipe age/build/coat
        # along with the reveal clause. Here base identity is a separate
        # field that pre_reveal never touches.
        text = structured_anchor.render_anchor_text(_sample_anchor(), "pre_reveal")
        self.assertIn("forge-smith silhouette", text)
        self.assertIn("close-cropped dark hair", text)

    def test_pre_reveal_never_mentions_the_reveal_trait_at_all_p2_fix(self):
        # POST-SYNC P2: a trait noun without its hex code used to leak
        # through a hex-only filter. Here the whole field is omitted, not
        # text-matched, so there is no partial-leak case.
        text = structured_anchor.render_anchor_text(_sample_anchor(), "pre_reveal")
        self.assertNotIn("gauntlet", text)
        self.assertNotIn("#ff8a3d", text)

    def test_pre_reveal_with_no_reveal_traits_configured_is_an_error_p3_fix(self):
        # POST-SYNC P3: an unconfigured exclude list used to silently pass
        # through (or silently drop everything). Here it's a clear error --
        # Settei must actually mark which trait is reveal-only.
        anchor = structured_anchor.build_anchor(base_identity=["a figure"], reveal_traits={})
        with self.assertRaises(ValueError):
            structured_anchor.render_anchor_text(anchor, "pre_reveal")

    def test_unknown_reveal_state_is_rejected(self):
        with self.assertRaises(ValueError):
            structured_anchor.render_anchor_text(_sample_anchor(), "half_revealed")


if __name__ == "__main__":
    unittest.main()
