# test_scene_pipeline.py -- the mechanical half of scene_pipeline.py: parsing,
# the single self-correction retry, validator wiring, continuity threading and
# the markdown output. A scripted fake client stands in for the LLM; the real
# persona docs, validators and llm_client JSON cleaning are used. Creative
# quality is not testable here -- see sample_output/ for a real run.
import copy
import json
import os
import tempfile
import types
import unittest
from unittest import mock

import production_bible
import scene_pipeline as sp

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE = os.path.join(HERE, "studio_knowledge")
ANCHOR = "KAI: tall lean smith, black coat #15100c, orange gauntlet #ff8a3d. " + " ".join(["detail"] * 55)


class FakeClient:
    """Replies in order; records every request."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, model, messages):
        self.requests.append(copy.deepcopy(messages))
        if not self.replies:
            raise AssertionError("more LLM calls than the test scripted")
        reply = self.replies.pop(0)
        content = reply if isinstance(reply, str) or reply is None else json.dumps(reply)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=content))])


def scene(function="Ki", **over):
    return {"title": "Forge at dawn", "function": function, "purpose": "Kai decides to stay", "location": "forge, dawn",
            "scenario": "Kai lifts the hammer and waits. " + " ".join(["beat"] * 60), "dialogue": [], "open_questions": [], **over}


def board(**over):
    return {"action": "raises the hammer", "start_frame": "hammer at hip", "end_frame": "hammer overhead",
            "anchor_subject_visible": True, **over}


def camera(**over):
    return {"duration_sec": 4, "render_tier": "HIGGSFIELD_SAKUGA_1080P", "continuity_mode": "NEW_SCENE",
            "screen_axis": {"subject_side": "left", "facing_direction": "right"}, "axis_reset_neutral_shot": False,
            "shot_size": "MEDIUM", "lens": "35mm", "movement": "slow dolly-in", "lighting": "forge glow from the right",
            **over}


def slots(**over):
    base = {k: f"{k} described in eight concrete plain words here" for k in sp.SLOT_KEYS}
    return {**base, **over}


class PipelineTestCase(unittest.TestCase):
    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def breakdown(self, n=1):
        return sp.generate_scene_breakdown("A smith wakes.", ANCHOR, n, KNOWLEDGE, self.lessons)

    def shots(self, prev=None):
        written = {"scene_id": "sc01", **scene()}
        return sp.generate_shots_for_scene(written, ANCHOR, prev, KNOWLEDGE, self.lessons)

    def episode(self, n):
        return sp.generate_full_episode("A smith wakes.", ANCHOR, n, KNOWLEDGE, self.lessons)


class TestSceneBreakdown(PipelineTestCase):
    def test_returns_scenes_with_our_own_ids(self):
        client = self.use({"scenes": [scene(), scene("Ten")]})
        self.assertEqual([s["scene_id"] for s in self.breakdown(2)], ["sc01", "sc02"])
        system, user = client.requests[0]
        self.assertIn("Kishōtenketsu", system["content"])
        self.assertIn(ANCHOR, user["content"])

    def test_accepts_fenced_json_and_macron_spelling(self):
        self.use("Here it is:\n```json\n" + json.dumps({"scenes": [scene("Shō")]}) + "\n```")
        self.assertEqual(self.breakdown()[0]["function"], "Sho")

    def test_malformed_json_is_retried_once_with_the_reason(self):
        client = self.use("not json", {"scenes": [scene()]})
        self.assertEqual(len(self.breakdown()), 1)
        self.assertIn("not valid JSON", client.requests[1][-1]["content"])

    def test_fails_loudly_after_the_retry(self):
        for bad in ("not json", None, [1], 7, {"scenes": []}, {"scenes": [scene(scenario="TBD")]},
                    {"scenes": [scene(), scene()]}, {"scenes": [scene("Climax")]},
                    {"scenes": [scene(dialogue=["hi"])]}):
            with self.subTest(bad=bad):
                client = self.use(bad, bad)
                with self.assertRaises(sp.LLMOutputError):
                    self.breakdown()
                self.assertEqual(len(client.requests), 2)

    def test_multi_scene_episode_needs_a_ten(self):
        client = self.use({"scenes": [scene(), scene()]}, {"scenes": [scene(), scene("Ten")]})
        self.breakdown(2)
        self.assertIn("function Ten", client.requests[1][-1]["content"])

    def test_thin_scenario_is_retried_then_kept_as_a_warning(self):
        thin = {"scenes": [scene(scenario="Kai waits.")]}
        client = self.use(thin, thin)
        result, = self.breakdown()
        self.assertEqual(len(client.requests), 2)
        self.assertIn("only 2 words", result["warnings"][0])

    def test_past_lessons_reach_the_persona(self):
        sp.persona_prompt.lessons_learned.add_lesson(self.lessons, "showrunner", "flat ending", "End on an image.")
        client = self.use({"scenes": [scene()]})
        self.breakdown()
        self.assertIn("End on an image.", client.requests[0][0]["content"])


class TestShotsForScene(PipelineTestCase):
    def test_valid_shot_has_fixed_axis_and_verbatim_anchor(self):
        self.use({"shots": [board()]}, camera(), slots())
        shot, = self.shots()
        self.assertTrue(shot["valid"], shot["errors"])
        self.assertEqual(shot["shot_id"], "sc01_sh01")
        self.assertIn("[SUBJECT & SCREEN AXIS] Subject on screen left, facing right.", shot["prompt"])
        self.assertIn(ANCHOR, shot["prompt"])

    def test_list_without_its_wrapper_is_accepted(self):
        # Seen in the second real qwen2.5-coder:14b run: it cost a whole scene.
        client = self.use([board(), board()], [camera()], slots(), camera(), slots())
        self.assertEqual([s["valid"] for s in self.shots()], [True, True])
        self.assertEqual(len(client.requests), 5)

    def test_anchor_left_out_only_when_subject_is_not_visible(self):
        self.use({"shots": [board(anchor_subject_visible=False)]}, camera(), slots())
        self.assertNotIn(ANCHOR, self.shots()[0]["prompt"])

    def test_missing_slot_is_corrected(self):
        client = self.use({"shots": [board()]}, camera(), slots(lighting_palette=""), slots())
        self.assertTrue(self.shots()[0]["valid"])
        self.assertIn("missing required slot: [LIGHTING & PALETTE]", client.requests[3][-1]["content"])

    def test_slot_still_missing_marks_the_shot_invalid(self):
        bad = slots(stability="TBD")
        self.use({"shots": [board()]}, camera(), bad, bad)
        shot, = self.shots()
        self.assertFalse(shot["valid"])
        self.assertEqual(shot["errors"], ["missing required slot: [STABILITY CONSTRAINTS]"])

    def test_bad_camera_types_become_errors_not_crashes(self):
        bad = camera(duration_sec="long", render_tier=["x"], screen_axis="left")
        self.use({"shots": [board()]}, bad, bad)
        shot, = self.shots()
        self.assertFalse(shot["valid"])
        self.assertEqual(shot["prompt"], "")
        self.assertTrue(any("duration_sec" in e for e in shot["errors"]))

    def test_unusable_camera_answer_costs_one_shot_not_the_scene(self):
        self.use({"shots": [board(), board()]}, "garbage", "garbage", camera(), slots())
        first, second = self.shots()
        self.assertFalse(first["valid"])
        self.assertTrue(second["valid"], second["errors"])

    def test_non_finite_duration_is_rejected(self):
        for value in ("nan", float("inf"), True):
            self.assertIsNone(sp._number(value))

    def test_axis_flip_across_scenes_is_corrected(self):
        self.use({"shots": [board()]}, camera(), slots())
        prev = self.shots()[-1]
        flipped = {"subject_side": "right", "facing_direction": "left"}
        client = self.use({"shots": [board()]},
                          camera(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS", screen_axis=flipped),
                          camera(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS"), slots())
        self.assertTrue(self.shots(prev)[0]["valid"])
        self.assertIn("screen axis flips", client.requests[2][-1]["content"])

    def test_axis_flip_between_shots_of_one_scene_stays_invalid(self):
        flipped = {"subject_side": "right", "facing_direction": "left"}
        bad = camera(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS", screen_axis=flipped)
        self.use({"shots": [board(), board()]}, camera(), slots(), bad, bad)
        first, second = self.shots()
        self.assertTrue(first["valid"])
        self.assertFalse(second["valid"])

    def test_cannot_chain_from_nothing(self):
        bad = camera(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS")
        self.use({"shots": [board()]}, bad, bad)
        self.assertFalse(self.shots()[0]["valid"])

    def test_house_style_misses_retry_once_then_stay_as_warnings(self):
        wrong_color = slots(lighting_palette="cold blue light #0000ff from above the left shoulder")
        self.use({"shots": [board()]}, camera(), wrong_color, wrong_color)
        shot, = self.shots()
        self.assertTrue(shot["valid"])
        self.assertEqual(shot["warnings"], ["colors not in the Visual Anchor: #0000ff"])

    def test_header_repeated_by_the_model_is_not_doubled(self):
        # Seen in the first real qwen2.5-coder:14b run.
        echoed = {k: f"{sp.SLOT_KEYS[k]} {v}" for k, v in slots().items()}
        self.use({"shots": [board()]}, camera(), echoed)
        prompt = self.shots()[0]["prompt"]
        for header in sp.SLOT_KEYS.values():
            self.assertEqual(prompt.count(header), 1)

    def test_header_with_nothing_after_it_is_still_a_missing_slot(self):
        bare = slots(camera_lens="[CAMERA & LENS]")
        self.use({"shots": [board()]}, camera(), bare, bare)
        self.assertFalse(self.shots()[0]["valid"])

    def test_frame_chain_with_a_new_shot_size_is_flagged(self):
        wide = camera(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS", shot_size="WIDE")
        self.use({"shots": [board(), board()]}, camera(), slots(), wide, wide, slots())
        self.assertIn("MEDIUM -> WIDE", self.shots()[1]["warnings"][0])

    def test_retry_that_makes_things_worse_is_discarded(self):
        self.use({"shots": [board()]}, camera(), slots(camera_lens=""), "garbage")
        self.assertEqual(self.shots()[0]["errors"], ["missing required slot: [CAMERA & LENS]"])


class TestFullEpisode(PipelineTestCase):
    def test_two_scenes_end_to_end(self):
        client = self.use(
            {"scenes": [scene(dialogue=[{"speaker": "Kai", "line": "Again."}]),
                        scene("Ten", open_questions=["Who lit the forge?"])]},
            {"shots": [board(), board(action="strikes")]},
            camera(), slots(), camera(continuity_mode="MATCH_ON_ACTION", shot_size="close-up"), slots(),
            {"shots": [board()]},
            camera(render_tier="PARALLAX_FREE"), slots())
        episode = self.episode(2)
        self.assertEqual(client.replies, [])
        self.assertEqual([s["shot_id"] for s in episode["shots"]], ["sc01_sh01", "sc01_sh02", "sc02_sh01"])
        self.assertTrue(episode["preflight"]["ok"])
        self.assertTrue(episode["ready_to_generate"])
        self.assertIn("same scene", client.requests[4][1]["content"])  # sh02's camera call saw sh01
        self.assertIn("CLOSE_UP, screen axis", client.requests[7][1]["content"])  # scene 2's saw sh02

        path = production_bible.write_production_bible(episode, os.path.join(self.tmp.name, "new", "ep.md"))
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for shot in episode["shots"]:
            self.assertIn(shot["prompt"], text)
        for expected in ("all automatic checks passed", "Kai lifts the hammer", '**Kai:** "Again."',
                         "Who lit the forge?", "roughly 20 credits", "4 s as free parallax"):
            self.assertIn(expected, text)
        with open(path[:-3] + ".json", encoding="utf-8") as f:
            self.assertEqual(json.load(f), episode)

    def test_failed_scene_is_reported_and_the_rest_is_written(self):
        self.use({"scenes": [scene(), scene("Ten")]}, "garbage", "garbage",
                 {"shots": [board()]}, camera(), slots())
        episode = self.episode(2)
        self.assertEqual(list(episode["scene_errors"]), ["sc01"])
        self.assertTrue(episode["preflight"]["ok"])  # preflight cannot see a missing scene...
        self.assertFalse(episode["ready_to_generate"])  # ...so this flag has to
        self.assertIn("NOT READY", production_bible.render_production_bible(episode))

    def test_missing_prompt_slot_blocks_ready_although_preflight_passes(self):
        bad = slots(subject="")
        self.use({"scenes": [scene()]}, {"shots": [board()]}, camera(), bad, bad)
        episode = self.episode(1)
        self.assertTrue(episode["preflight"]["ok"])
        self.assertFalse(episode["ready_to_generate"])
        self.assertIn("NEEDS FIX", production_bible.render_production_bible(episode))

    def test_broken_spec_still_renders(self):
        bad = camera(duration_sec=None)
        self.use({"scenes": [scene()]}, {"shots": [board()]}, bad, bad)
        self.assertIn("duration missing", production_bible.render_production_bible(self.episode(1)))

    def test_malformed_anchor_costs_no_llm_call(self):
        client = self.use()
        with self.assertRaises(ValueError):
            sp.generate_full_episode("A smith wakes.", "too short", 1, KNOWLEDGE, self.lessons)
        self.assertEqual(client.requests, [])


if __name__ == "__main__":
    unittest.main()
