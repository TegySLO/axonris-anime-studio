# test_scene_pipeline.py -- the mechanical half of scene_pipeline.py: parsing,
# the single self-correction retry, validator wiring, continuity threading and
# the markdown output. A scripted fake client stands in for the LLM; the real
# persona docs, validators and llm_client JSON cleaning are used. Creative
# quality is not testable here -- see sample_output/ for a real run.
import copy
import json
import os
import shutil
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

    def breakdown_with_premise(self, premise, n=1):
        return sp.generate_scene_breakdown(premise, ANCHOR, n, KNOWLEDGE, self.lessons)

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

    def test_scenes_default_is_avant_to_false_when_not_given(self):
        self.use({"scenes": [scene()]})
        self.assertEqual(self.breakdown()[0]["is_avant"], False)

    def test_scene_marked_is_avant_true_is_kept(self):
        self.use({"scenes": [scene(is_avant=True)]})
        self.assertEqual(self.breakdown()[0]["is_avant"], True)


_DEATH_PREMISE = (
    "He dies at his desk at 03:14, slumped over his keyboard, then wakes up face-down in the "
    "mud of a medieval slum, reborn as a twelve-year-old orphan."
)


class TestSceneBreakdownAvantSplit(PipelineTestCase):
    """G-1253: a live re-test (Groq) showed the Showrunner can merge a
    reincarnation premise's pre- and post-transition worlds into one scene.
    The structural is_avant field + location check is the first line of
    defense (pipeline.check_avant_split is the deterministic backstop over
    the final shot list)."""

    def test_two_scenes_with_no_avant_scene_at_all_is_retried(self):
        both_mundane = {"scenes": [scene(), scene("Ten")]}
        split = {"scenes": [scene(is_avant=True, location="a dim apartment bedroom at night"),
                            scene("Ten", location="narrow muddy medieval slum alley")]}
        client = self.use(both_mundane, split)
        result = self.breakdown_with_premise(_DEATH_PREMISE, 2)
        self.assertEqual(len(client.requests), 2)
        self.assertIn("is_avant=True", client.requests[1][-1]["content"])
        self.assertEqual([s["is_avant"] for s in result], [True, False])

    def test_two_scenes_with_every_scene_is_avant_true_is_retried(self):
        all_avant = {"scenes": [scene(is_avant=True), scene("Ten", is_avant=True)]}
        split = {"scenes": [scene(is_avant=True, location="a dim apartment bedroom at night"),
                            scene("Ten", location="narrow muddy medieval slum alley")]}
        client = self.use(all_avant, split)
        self.breakdown_with_premise(_DEATH_PREMISE, 2)
        self.assertIn("is_avant=True", client.requests[1][-1]["content"])

    def test_avant_and_post_scenes_sharing_one_location_is_retried(self):
        same_place = {"scenes": [scene(is_avant=True, location="the slum alley"),
                                 scene("Ten", location="the slum alley")]}
        split = {"scenes": [scene(is_avant=True, location="a dim apartment bedroom at night"),
                            scene("Ten", location="narrow muddy medieval slum alley")]}
        client = self.use(same_place, split)
        self.breakdown_with_premise(_DEATH_PREMISE, 2)
        self.assertIn("share", client.requests[1][-1]["content"])

    def test_properly_split_scenes_pass_on_the_first_try(self):
        split = {"scenes": [scene(is_avant=True, location="a dim apartment bedroom at night"),
                            scene("Ten", location="narrow muddy medieval slum alley")]}
        client = self.use(split)
        result = self.breakdown_with_premise(_DEATH_PREMISE, 2)
        self.assertEqual(len(client.requests), 1)
        self.assertEqual([s["is_avant"] for s in result], [True, False])

    def test_non_transition_premise_does_not_require_an_avant_scene(self):
        self.use({"scenes": [scene(), scene("Ten")]})
        result = self.breakdown(2)
        self.assertEqual([s["is_avant"] for s in result], [False, False])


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

    def test_shot_carries_the_scenes_is_avant_flag(self):
        written = {"scene_id": "sc00_avant", "is_avant": True, **scene()}
        self.use({"shots": [board()]}, camera(), slots())
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertTrue(shots[0]["is_avant"])

    def test_shot_defaults_is_avant_to_false_when_scene_has_none(self):
        self.use({"shots": [board()]}, camera(), slots())
        shot, = self.shots()
        self.assertFalse(shot["is_avant"])

    def test_environment_lock_in_the_compiled_prompt_is_stamped_from_scene_location_not_the_llm(self):
        # G-1253: the live bug -- a per-shot video_prompt LLM call can drift
        # [ENVIRONMENT LOCK] away from the scene's real physical location.
        # Python now stamps it deterministically from scene["location"],
        # ignoring whatever the model answered for that slot.
        written = {"scene_id": "sc01", **scene(location="narrow muddy medieval slum alley at dusk")}
        self.use({"shots": [board()]}, camera(), slots(environment_lock="a completely different place"))
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertIn("[ENVIRONMENT LOCK] narrow muddy medieval slum alley at dusk", shots[0]["prompt"])
        self.assertNotIn("a completely different place", shots[0]["prompt"])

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

    def test_shot_role_is_stamped_from_the_camera_answer(self):
        # G-1248's shot_role enum existed in shot_spec.py's validators, but
        # nothing in the pipeline ever asked for it or stamped it onto a
        # shot -- every real shot silently defaulted to PRIMARY_ACTION
        # forever, which made check_pacing_rhythm's Anti-Monotony Gate
        # impossible to ever satisfy on a real episode (found via a director
        # review of a real generated sample: all 6 shots came
        # back PRIMARY_ACTION-equivalent and the gate tripped).
        self.use({"shots": [board()]}, camera(shot_role="INSERT_MACRO", duration_sec=2.0), slots())
        shot, = self.shots()
        self.assertEqual(shot["shot_role"], "INSERT_MACRO")

    def test_shot_role_defaults_to_primary_action_when_the_model_omits_it(self):
        self.use({"shots": [board()]}, camera(), slots())
        shot, = self.shots()
        self.assertEqual(shot["shot_role"], "PRIMARY_ACTION")

    def test_invalid_shot_role_is_rejected(self):
        bad = camera(shot_role="NONSENSE")
        self.use({"shots": [board()]}, bad, bad)
        shot, = self.shots()
        self.assertFalse(shot["valid"])
        self.assertTrue(any("shot_role" in e for e in shot["errors"]))

    def test_anchor_text_is_not_run_on_into_the_subject_action(self):
        # Director review finding: _assemble_prompt appended the Visual
        # Anchor with only a bare space after the action text, which reads
        # as run-on prose whenever the model's action text has no trailing
        # punctuation -- e.g. "...framing on hand and keyboard KAI: tall
        # lean smith...". There must be a sentence boundary between them.
        self.use({"shots": [board()]}, camera(),
                  slots(subject="hand raised toward the camera, no trailing punctuation here"))
        prompt = self.shots()[0]["prompt"]
        self.assertNotIn("here KAI:", prompt)
        self.assertIn("here. " + ANCHOR, prompt)

    def test_color_condition_is_stamped_from_the_camera_answer(self):
        # G-1254: Blaz asked whether the pipeline tracks what deliberately
        # shifts per story beat (color/mood), grounded in the real anime
        # 色指定 Color Designation role -- a finite condition layered on
        # the locked base palette, with an explicit delta and story reason.
        self.use({"shots": [board()]},
                  camera(condition="night", color_delta="-15% saturation, cooler blue rim light",
                         story_trigger="he reaches the alley"),
                  slots())
        shot, = self.shots()
        self.assertEqual(shot["condition"], "night")
        self.assertEqual(shot["color_delta"], "-15% saturation, cooler blue rim light")
        self.assertEqual(shot["story_trigger"], "he reaches the alley")

    def test_color_condition_defaults_to_normal_when_the_model_omits_it(self):
        self.use({"shots": [board()]}, camera(), slots())
        shot, = self.shots()
        self.assertEqual(shot["condition"], "normal")

    def test_night_condition_without_color_delta_is_rejected(self):
        bad = camera(condition="night", story_trigger="he reaches the alley")
        self.use({"shots": [board()]}, bad, bad)
        shot, = self.shots()
        self.assertFalse(shot["valid"])
        self.assertTrue(any("color_delta" in e for e in shot["errors"]))


class TestFullEpisode(PipelineTestCase):
    def test_two_scenes_end_to_end(self):
        client = self.use(
            {"scenes": [scene("Ten", dialogue=[{"speaker": "Kai", "line": "Again.", "emotion": "grim resolve"}]),
                        scene(open_questions=["Who lit the forge?"])]},
            {"shots": [board(), board(action="strikes",
                                       dialogue=[{"speaker": "Kai", "line": "Again.", "emotion": "grim resolve"}])]},
            camera(), slots(), camera(duration_sec=2.5, continuity_mode="MATCH_ON_ACTION", shot_size="close-up"), slots(),
            {"shots": [board(action="motionless, waiting by the cold anvil")]},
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
                         "Who lit the forge?", "roughly 16.25 credits", "4 s as free parallax"):
            self.assertIn(expected, text)
        with open(path[:-3] + ".json", encoding="utf-8") as f:
            self.assertEqual(json.load(f), episode)

    def test_scenes_reach_the_preflight_climax_pacing_check(self):
        # 2026-12-27 (Muse review, T1): generate_full_episode's own call to
        # pipeline.preflight_check_shot_list omitted scenes= entirely, so
        # check_minimum_cuts_for_climax (inside preflight) always saw
        # scenes=[] in production -- the climax-pacing check this project
        # built was dead on every real episode, the storyboard-level retry
        # being the only thing actually catching a 1-shot Ten scene.
        self.use({"scenes": [scene()]}, {"shots": [board()]}, camera(), slots())
        with mock.patch("pipeline.preflight_check_shot_list", wraps=sp.pipeline.preflight_check_shot_list) as spy:
            episode = self.episode(1)
        self.assertEqual(spy.call_args.kwargs["scenes"], episode["scenes"])

    def test_death_premise_flows_premise_into_preflight_avant_check(self):
        # G-1253: a properly split episode (is_avant scene in a modern room,
        # non-avant scene in the slum, with Python-stamped [ENVIRONMENT LOCK]
        # per shot) must clear the new avant_errors check end to end.
        self.use(
            {"scenes": [scene(is_avant=True, location="a dim apartment bedroom at night"),
                        scene("Ten", location="narrow muddy medieval slum alley")]},
            {"shots": [board()]}, camera(), slots(),
            {"shots": [board(action="motionless, waiting in the mud"),
                       board(action="kneels by the cold ashes")]}, camera(), slots(), camera(duration_sec=2.5), slots())
        episode = sp.generate_full_episode(_DEATH_PREMISE, ANCHOR, 2, KNOWLEDGE, self.lessons)
        self.assertEqual(episode["preflight"]["avant_errors"], [])
        self.assertTrue(episode["ready_to_generate"])
        self.assertTrue(episode["shots"][0]["is_avant"])
        self.assertFalse(episode["shots"][1]["is_avant"])
        self.assertIn("[ENVIRONMENT LOCK] a dim apartment bedroom at night", episode["shots"][0]["prompt"])
        self.assertIn("[ENVIRONMENT LOCK] narrow muddy medieval slum alley", episode["shots"][1]["prompt"])

    def test_failed_scene_is_reported_and_the_rest_is_written(self):
        self.use({"scenes": [scene(), scene("Ten")]}, "garbage", "garbage",
                 {"shots": [board(), board(action="strikes")]}, camera(), slots(), camera(), slots())
        episode = self.episode(2)
        self.assertEqual(list(episode["scene_errors"]), ["sc01"])
        self.assertTrue(episode["preflight"]["ok"])  # preflight cannot see a missing scene...
        self.assertFalse(episode["ready_to_generate"])  # ...so this flag has to
        self.assertIn("NOT READY", production_bible.render_production_bible(episode))

    def test_missing_prompt_slot_blocks_ready_and_is_now_also_caught_by_preflight(self):
        # G-1253 fix: preflight's own re-check of shot["prompt"] used to read
        # a key ("compiled_7slot_motion_prompt") no real shot ever has, so it
        # silently passed here while generate_shots_for_scene's own call
        # already caught the missing slot via shot["errors"]. Preflight now
        # reads the real "prompt" key, so it independently catches it too.
        bad = slots(subject="")
        self.use({"scenes": [scene()]}, {"shots": [board()]}, camera(), bad, bad)
        episode = self.episode(1)
        self.assertFalse(episode["preflight"]["ok"])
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


class TestPaletteRuleAvantExclusion(unittest.TestCase):
    """2026-12-26 (G-1257 real repro): a generated pre-reveal/avant shot used
    #ff8a3d -- the protagonist's post-reveal power signature color -- for an
    ordinary monitor-error flash, because _palette_rule() allowed every color
    in the Visual Anchor regardless of whether the shot takes place before
    the character the Anchor describes even exists in the story. An optional
    exclude set lets a caller who knows which colors are reveal-only keep
    them out of avant shots, while defaulting to today's behavior (no
    exclusion) for every other story."""

    def test_no_exclusion_allows_every_anchor_color_same_as_before(self):
        rule = sp._palette_rule("KAI: coat #15100c, gauntlet #ff8a3d.")
        self.assertIn("#15100c", rule)
        self.assertIn("#ff8a3d", rule)

    def test_excluded_colors_are_left_out_of_the_allowed_list(self):
        rule = sp._palette_rule("KAI: coat #15100c, gauntlet #ff8a3d.", exclude={"#ff8a3d"})
        self.assertIn("#15100c", rule)
        self.assertNotIn("#ff8a3d", rule)


class TestAssemblePromptNeverPastesAnchorIntoAvantShots(unittest.TestCase):
    """2026-12-26 (Muse review, confirmed against real code + doc 01:70-82):
    doc 01 explicitly says an avant (pre-reveal) shot 'NE sme vsebovati
    visual_anchor.txt' -- the Visual Anchor describes the character AFTER
    the story's transition, so it must never appear in a before shot. The
    code only gated this on anchor_subject_visible (an LLM-set, model-may-
    forget boolean that defaults to True), with no is_avant check at all --
    one omitted 'false' from the LLM put the post-reveal character (and
    his reserved power color) into a pre-reveal prompt. is_avant must be a
    deterministic, Python-enforced override, not just another LLM opinion."""

    def _shot(self, is_avant, anchor_subject_visible):
        return {
            "screen_axis": {"subject_side": "left", "facing_direction": "right"},
            "anchor_subject_visible": anchor_subject_visible,
            "is_avant": is_avant,
            "environment_lock": "",
        }

    def test_avant_shot_never_gets_the_anchor_even_if_marked_visible(self):
        shot = self._shot(is_avant=True, anchor_subject_visible=True)
        prompt = sp._assemble_prompt(shot, {"subject": "developer hunched over keyboard"}, "KAI: orange gauntlet #ff8a3d.")
        self.assertNotIn("#ff8a3d", prompt)
        self.assertNotIn("KAI:", prompt)

    def test_non_avant_shot_still_gets_the_anchor_when_visible(self):
        shot = self._shot(is_avant=False, anchor_subject_visible=True)
        prompt = sp._assemble_prompt(shot, {"subject": "kneeling in mud"}, "KAI: orange gauntlet #ff8a3d.")
        self.assertIn("#ff8a3d", prompt)


class TestAnchorWithoutRevealKeepsIdentityOnARealSingleSentenceAnchor(unittest.TestCase):
    """Muse post-sync review, P1, 2026-12-27: a real project anchor is often
    written as ONE long comma-separated run-on sentence with a reveal clause
    at the end. Splitting on sentence-enders alone treats the WHOLE anchor
    as "the sentence" naming the reveal color and wipes out identity (age,
    build, clothes) along with it -- reproduced directly against a realistic
    single-sentence anchor."""

    def test_a_real_single_sentence_anchor_keeps_identity_not_just_the_reveal_clause(self):
        anchor = ("Kai: thin, grim-faced twelve-year-old boy with narrow shoulders and pale skin, "
                   "unevenly cut dark hair, wears a patched tunic over worn trousers, no equipment "
                   "-- a faint #ff8a3d glow kindles in his eyes and a translucent #15100c "
                   "aura flickers around his raised hand, crisp dark anime linework.")
        result = sp._anchor_without_reveal(anchor, {"#ff8a3d", "#15100c"})
        self.assertIn("twelve-year-old boy", result)
        self.assertIn("patched tunic", result)
        self.assertNotIn("#ff8a3d", result)


class TestPreRevealAcceptsTruthyNonBoolValues(unittest.TestCase):
    """Muse post-sync review, P6, 2026-12-27: is_avant/pre_reveal used
    `s.get(key) is True` -- a model answering the JSON boolean true as the
    string "true" or as 1 fails that strict check silently and falls
    through to the UNSAFE default (full post-reveal anchor shown early).
    A false negative here is the dangerous direction."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_string_true_is_treated_as_pre_reveal(self):
        written = {"scene_id": "sc01", **scene()}
        self.use({"shots": [board(pre_reveal="true")]}, camera(), slots())
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertTrue(shots[0]["pre_reveal"])

    def test_numeric_one_is_treated_as_pre_reveal(self):
        written = {"scene_id": "sc01", **scene()}
        self.use({"shots": [board(pre_reveal=1)]}, camera(), slots())
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertTrue(shots[0]["pre_reveal"])

    def test_the_word_false_is_not_treated_as_pre_reveal(self):
        written = {"scene_id": "sc01", **scene()}
        self.use({"shots": [board(pre_reveal="false")]}, camera(), slots())
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertFalse(shots[0]["pre_reveal"])


class TestAssemblePromptCarriesDialogueAsSilentMouthSync(unittest.TestCase):
    """Muse comparative review, D1, 2026-12-27: dialogue never reached the
    VideoPrompt stage at all -- shot["dialogue"] (assigned in _storyboard)
    stopped there, so no generated shot ever knew a line was being spoken
    in it. A silent_mouth_postdub mode (mouth moves in sync, no voice
    generated, real voice recorded over it afterward) is stamped
    deterministically rather than left to the LLM."""

    def _shot(self, dialogue):
        return {
            "screen_axis": {"subject_side": "left", "facing_direction": "right"},
            "anchor_subject_visible": False, "is_avant": False, "environment_lock": "",
            "dialogue": dialogue,
        }

    def test_a_spoken_line_is_stamped_into_the_prompt_as_silent_mouth_sync(self):
        shot = self._shot([{"speaker": "Kai", "line": "It holds."}])
        prompt = sp._assemble_prompt(shot, {"subject": "kneeling by the fire"}, "")
        self.assertIn("Kai", prompt)
        self.assertIn('"It holds."', prompt)
        self.assertIn("no voice generated", prompt)

    def test_a_silent_shot_gets_no_dialogue_line_at_all(self):
        shot = self._shot([])
        prompt = sp._assemble_prompt(shot, {"subject": "kneeling by the fire"}, "")
        self.assertNotIn("no voice generated", prompt)

    def test_two_lines_from_two_speakers_both_reach_the_prompt(self):
        shot = self._shot([{"speaker": "Kai", "line": "Always at three?"},
                            {"speaker": "Elder", "line": "Always."}])
        prompt = sp._assemble_prompt(shot, {"subject": "by the pot"}, "")
        self.assertIn('Kai mouths', prompt)
        self.assertIn('"Always at three?"', prompt)
        self.assertIn('Elder mouths', prompt)
        self.assertIn('"Always."', prompt)


class TestAssemblePromptCarriesMonologueAsSilentMouthStill(unittest.TestCase):
    """PIPELINE-AUDIT-ZA-CLAUDE-2027-01-02.md, P0 #15: shot["monologue"]
    (adult Axonris's inner voice, KNJIGA-GLASOV.md "notranji monolog usta
    mirna") was never rendered into the prompt at all -- every dialogue
    entry got the same hardcoded "lips moving in sync" stamp regardless of
    channel, so an inner-monologue line would have wrongly moved the
    mouth. monologue.py (GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md)
    already models this as a separate channel; this wires it into the
    actual prompt assembly the same way dialogue was wired in (Muse D1)."""

    def _shot(self, monologue, dialogue=None):
        return {
            "screen_axis": {"subject_side": "left", "facing_direction": "right"},
            "anchor_subject_visible": False, "is_avant": False, "environment_lock": "",
            "dialogue": dialogue or [], "monologue": monologue,
        }

    def test_a_monologue_line_is_stamped_into_the_prompt_as_silent_mouth_still(self):
        shot = self._shot([{"speaker": "Axonris", "line": "Just one more commit."}])
        prompt = sp._assemble_prompt(shot, {"subject": "slumped at his desk"}, "")
        self.assertIn("Axonris", prompt)
        self.assertIn('"Just one more commit."', prompt)
        self.assertIn("mouth still", prompt)
        self.assertNotIn("lips moving", prompt)

    def test_a_shot_with_no_monologue_gets_no_monologue_line(self):
        shot = self._shot([])
        prompt = sp._assemble_prompt(shot, {"subject": "slumped at his desk"}, "")
        self.assertNotIn("mouth still", prompt)

    def test_dialogue_and_monologue_in_the_same_shot_both_render_with_their_own_channel(self):
        shot = self._shot(
            monologue=[{"speaker": "Axonris", "line": "He can't see this."}],
            dialogue=[{"speaker": "Kai", "line": "It holds."}],
        )
        prompt = sp._assemble_prompt(shot, {"subject": "kneeling by the fire"}, "")
        self.assertIn("lips moving", prompt)
        self.assertIn("mouth still", prompt)


class TestCheckCameraFreeTierCostAwareness(unittest.TestCase):
    """2026-12-26 (Muse review, confirmed by grep): shot_spec.default_render_tier()
    (doc 04:87-89's documented "INSERT_MACRO/PILLOW_ENV shots up to 2.0s go to
    PARALLAX_FREE by default") was never called anywhere in the pipeline --
    dead code, so a model's choice of the paid tier for a shot that could
    have been free went unnoticed. This surfaces it as a cost note rather
    than silently overriding the model (which might have a real reason:
    e.g. genuine motion inside that duration that the Frozen-Photo Test
    would then have to catch separately)."""

    def _shot(self, shot_role, duration_sec, render_tier, action="A calm, motionless detail."):
        return {
            "duration_sec": duration_sec, "camera": {"shot_size": "CLOSE_UP", "lens": "x", "movement": "x",
                                                      "lighting": "x"},
            "continuity_mode": "NEW_SCENE", "shot_role": shot_role, "render_tier": render_tier,
            "action": action, "axis_reset_neutral_shot": False,
            "screen_axis": {"subject_side": "left", "facing_direction": "right"},
            "condition": "normal", "color_delta": "", "story_trigger": "",
        }

    def test_notes_a_paid_tier_insert_that_could_have_been_free(self):
        shot = self._shot("INSERT_MACRO", 1.5, "HIGGSFIELD_SAKUGA_1080P")
        _errors, notes = sp._check_camera(shot, None)
        self.assertTrue(any("could use the free PARALLAX_FREE tier" in n for n in notes))

    def test_no_note_when_already_on_the_free_tier(self):
        shot = self._shot("INSERT_MACRO", 1.5, "PARALLAX_FREE")
        _errors, notes = sp._check_camera(shot, None)
        self.assertFalse(any("could use the free" in n for n in notes))

    def test_no_note_for_primary_action_shots(self):
        shot = self._shot("PRIMARY_ACTION", 1.5, "HIGGSFIELD_SAKUGA_1080P")
        _errors, notes = sp._check_camera(shot, None)
        self.assertFalse(any("could use the free" in n for n in notes))

    def test_no_note_when_the_action_has_real_motion(self):
        shot = self._shot("INSERT_MACRO", 1.5, "HIGGSFIELD_SAKUGA_1080P", action="Kai raises his hand.")
        _errors, notes = sp._check_camera(shot, None)
        self.assertFalse(any("could use the free" in n for n in notes))


class TestAssemblePromptAntiAuraLock(unittest.TestCase):
    """2026-12-26 (Muse review: "the clearest doc<->code break"): doc 05:27-34
    documents a mandatory anti-aura sentence in [LIGHTING & PALETTE] for
    projects using a glow-style Higgsfield model (a magic-looking power must
    not read as a body aura on a non-wizard character) -- but nothing in
    the code ever wrote it; it was left entirely to the LLM, which silently
    drops instructions like this under word-count pressure. anti_aura_lock
    is opt-in (default False) since not every story uses a glow style or
    even has this concern -- a story with it off is unaffected."""

    ANCHOR_WITH_GLOW = "KAI: orange floating keyboard glow #ff8a3d, otherwise plain clothes."

    def _shot(self, is_avant=False, anchor_subject_visible=True):
        return {
            "screen_axis": {"subject_side": "left", "facing_direction": "right"},
            "anchor_subject_visible": anchor_subject_visible,
            "is_avant": is_avant,
            "environment_lock": "",
        }

    def test_lock_off_by_default_leaves_lighting_untouched(self):
        shot = self._shot()
        prompt = sp._assemble_prompt(shot, {"lighting_palette": "warm orange key light"}, self.ANCHOR_WITH_GLOW)
        self.assertNotIn("strictly confined", prompt)

    def test_lock_on_appends_the_anti_aura_sentence(self):
        shot = self._shot()
        prompt = sp._assemble_prompt(shot, {"lighting_palette": "warm orange key light"}, self.ANCHOR_WITH_GLOW,
                                     anti_aura_lock=True)
        self.assertIn("strictly confined to the named light source", prompt)
        self.assertIn("no character body aura", prompt)

    def test_lock_on_does_not_fire_for_an_avant_shot_with_no_anchor(self):
        shot = self._shot(is_avant=True)
        prompt = sp._assemble_prompt(shot, {"lighting_palette": "dim desk lamp"}, self.ANCHOR_WITH_GLOW,
                                     anti_aura_lock=True)
        self.assertNotIn("strictly confined", prompt)


class TestVideoPromptBriefIncludesTheColorAndTierDecisions(unittest.TestCase):
    """2026-12-26 (Muse review): the brief handed to the VideoPrompt persona
    omitted condition/color_delta/shot_role/render_tier/is_avant -- so the
    most expensive decisions in the pipeline (is this shot free or paid? is
    the lighting supposed to shift for a story reason?) were invisible to
    the one persona actually writing the lighting/action text. Confirmed by
    reading _write_prompt's brief dict before this fix: it only had
    duration_sec/continuity_mode/screen_axis/camera/action/start_frame/
    end_frame/anchor_subject_visible."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_condition_color_delta_tier_role_and_is_avant_reach_the_video_prompt_task(self):
        written = {"scene_id": "sc01", "is_avant": True, **scene()}
        client = self.use(
            {"shots": [board()]},
            camera(condition="emotional_high", color_delta="warmer saturated highlights",
                  story_trigger="Kai sees the flame catch", render_tier="HIGGSFIELD_SAKUGA_1080P",
                  shot_role="INSERT_MACRO"),
            slots())
        sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        video_prompt_task = client.requests[2][-1]["content"]
        self.assertIn("emotional_high", video_prompt_task)
        self.assertIn("warmer saturated highlights", video_prompt_task)
        self.assertIn("HIGGSFIELD_SAKUGA_1080P", video_prompt_task)
        self.assertIn("INSERT_MACRO", video_prompt_task)
        self.assertIn("is_avant", video_prompt_task)


class TestShotLevelDialogue(unittest.TestCase):
    """scene["dialogue"] never reached a shot -- so nothing in the pipeline
    knew WHICH shot a line belongs to, blocking both TALK (video-prompt
    dialogue) and a silent-mouth/post-dub mode (knowing which kader to dub,
    and that every written line is actually shown somewhere, with nothing
    invented). Ekonte (the shot-breakdown persona, already sees the whole
    scene including its dialogue) now assigns each line to exactly one
    shot; this is a hard what's-said-must-match-what's-shown check."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_each_scene_line_reaches_exactly_the_shot_that_claims_it(self):
        line = {"speaker": "Kai", "line": "It holds.", "emotion": "quiet relief"}
        written = {"scene_id": "sc01", **scene(dialogue=[line])}
        self.use({"shots": [board(dialogue=[line])]}, camera(), slots())
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertEqual(shots[0]["dialogue"], [line])
        self.assertEqual(shots[0]["errors"], [])

    def test_a_shot_inventing_a_line_not_in_the_scene_is_an_error(self):
        written = {"scene_id": "sc01", **scene(dialogue=[])}
        bad = {"shots": [board(dialogue=[{"speaker": "Kai", "line": "Made up.", "emotion": "defiant"}])]}
        self.use(bad, bad)
        with self.assertRaises(sp.LLMOutputError) as ctx:
            sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertIn("not in the unassigned pool", str(ctx.exception))

    def test_a_scene_line_never_assigned_to_any_shot_is_an_error(self):
        written = {"scene_id": "sc01", **scene(dialogue=[{"speaker": "Kai", "line": "It holds."}])}
        bad = {"shots": [board(dialogue=[])]}
        self.use(bad, bad)
        with self.assertRaises(sp.LLMOutputError) as ctx:
            sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertIn("never assigned to a shot", str(ctx.exception))


class TestStoryboardAsksForMoreShotsUpFrontOnATenScene(unittest.TestCase):
    """_MIN_SHOTS_FOR_CLIMAX=2 is correctly enforced as a retry-triggering
    validator, but the FIRST attempt's own task text told every scene (Ten
    included) "1 to 3 shots" -- so a model that picked 1 shot for a Ten
    scene wasted a retry it could have avoided if the first ask already
    said "at least 2". Non-Ten scenes keep the original "1 to 3" wording."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_ten_scene_storyboard_task_asks_for_at_least_two_shots(self):
        written = {"scene_id": "sc01", **scene(function="Ten")}
        client = self.use({"shots": [board(), board()]}, camera(), slots(), camera(), slots())
        sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        storyboard_task = client.requests[0][-1]["content"]
        self.assertIn("2 to 3 shots", storyboard_task)

    def test_non_ten_scene_storyboard_task_is_unchanged(self):
        written = {"scene_id": "sc01", **scene(function="Ki")}
        client = self.use({"shots": [board()]}, camera(), slots())
        sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        storyboard_task = client.requests[0][-1]["content"]
        self.assertIn("1 to 3 shots", storyboard_task)


class TestStoryboardBatchesWhenDialogueNeedsMoreShotsThanOneCallCarries(unittest.TestCase):
    """Muse comparative review (PRIMERJAVA-MUSE-SCENARIJ.md): MAX_SHOTS_PER_SCENE=3
    rejected a real Ten scene outright (8-9 shots), the kind of setup/payoff-heavy
    climax a real screenplay needs -- a scene is not always a 1-3 shot sketch.
    _storyboard now asks ekonte in several MAX_SHOTS_PER_SCENE-capped batches, one
    scene line of dialogue at a time as the floor for how many shots are needed,
    instead of rejecting the scene."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_five_dialogue_lines_produce_two_batches_and_five_shots_no_duplicates(self):
        dialogue = [{"speaker": "Kai", "line": f"Line {i}", "emotion": "steady"} for i in range(1, 6)]
        written = {"scene_id": "sc01", **scene(function="Ten", dialogue=dialogue)}
        batch1 = {"shots": [board(dialogue=[dialogue[0]]), board(dialogue=[dialogue[1]]),
                             board(dialogue=[dialogue[2]])]}
        batch2 = {"shots": [board(dialogue=[dialogue[3]]), board(dialogue=[dialogue[4]])]}
        client = self.use(batch1, batch2, *([camera(), slots()] * 5))

        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)

        self.assertEqual(len(shots), 5)
        all_lines = [d["line"] for s in shots for d in s["dialogue"]]
        self.assertEqual(sorted(all_lines), [f"Line {i}" for i in range(1, 6)])
        self.assertEqual(len(client.requests), 12)  # 2 ekonte batches + 5x(camera+slots)

    def test_short_scene_still_makes_exactly_one_storyboard_call(self):
        written = {"scene_id": "sc01", **scene(function="Ki")}
        client = self.use({"shots": [board()]}, camera(), slots())
        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
        self.assertEqual(len(shots), 1)
        self.assertEqual(len(client.requests), 3)  # 1 ekonte + camera + slots


class TestCameraStagePaletteRuleAlsoExcludesRevealColors(unittest.TestCase):
    """avant_excluded_colors reaches _write_prompt's palette-rule hint, but
    _direct_camera (the camera-direction stage, called BEFORE _write_prompt)
    built its own "Lighting must be possible..." line from
    _palette_rule(visual_anchor) with no exclude at all -- so the
    camera-direction LLM call for an avant/pre-reveal shot was still told
    the reveal-only color was an allowed hex code, the same class of leak
    the video-prompt stage was fixed for."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_avant_shot_camera_task_does_not_offer_the_reveal_color_as_allowed(self):
        written = {"scene_id": "sc01", "is_avant": True, **scene()}
        client = self.use({"shots": [board()]}, camera(), slots())
        sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons,
                                     avant_excluded_colors={"#ff8a3d"})
        camera_task = client.requests[1][-1]["content"]
        palette_line = next(line for line in camera_task.splitlines() if "hex codes you may write" in line)
        self.assertNotIn("#ff8a3d", palette_line)
        self.assertIn("#15100c", palette_line)


class TestProductionBibleShowsShotLevelDialogue(unittest.TestCase):
    """dialogue now reaches shots[], but the human-readable production bible
    still only showed it at the whole-scene level -- so a reader could not
    see, next to a shot's own action/camera/prompt, exactly which line (if
    any) is spoken in it."""

    def _shot(self, dialogue):
        return {
            "shot_id": "sc01_sh01", "valid": True, "render_tier": "HIGGSFIELD_SAKUGA_1080P",
            "duration_sec": 4.0, "continuity_mode": "NEW_SCENE",
            "camera": {"shot_size": "MEDIUM", "lens": "35mm", "movement": "dolly-in"},
            "screen_axis": {"subject_side": "left", "facing_direction": "right"},
            "action": "raises the hammer", "start_frame": "hammer at hip", "end_frame": "hammer overhead",
            "errors": [], "warnings": [], "prompt": "", "dialogue": dialogue,
        }

    def test_a_shot_with_a_line_shows_the_speaker_and_line(self):
        section = "\n".join(production_bible._shot_section(self._shot([{"speaker": "Kai", "line": "Again."}])))
        self.assertIn('**Says (Kai):** "Again."', section)

    def test_a_shot_with_no_line_shows_nothing_extra(self):
        section = "\n".join(production_bible._shot_section(self._shot([])))
        self.assertNotIn("**Says", section)


class TestWorldPhysicsGuardIsReportedNotJustSilentlyOptional(unittest.TestCase):
    """2026-12-26 (audit MUST-1): 00_world_physics.md is prepended to every
    persona when present (persona_prompt.py), but nothing told you whether it
    was actually found -- a project could ship with the guard silently off
    and no one would know until a shot broke a rule no document stated."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def _knowledge_copy(self, with_world_physics: bool) -> str:
        knowledge_copy = os.path.join(self.tmp.name, "studio_knowledge")
        shutil.copytree(KNOWLEDGE, knowledge_copy)
        physics_path = os.path.join(knowledge_copy, "00_world_physics.md")
        if with_world_physics:
            with open(physics_path, "w", encoding="utf-8") as f:
                f.write("# World Physics -- test project\n- Nothing exists before the reveal.\n")
        elif os.path.isfile(physics_path):
            os.remove(physics_path)
        return knowledge_copy

    def test_episode_reports_world_physics_doc_used_true_when_present(self):
        knowledge_copy = self._knowledge_copy(with_world_physics=True)
        self.use({"scenes": [scene()]}, {"shots": [board()]}, camera(), slots())
        episode = sp.generate_full_episode("A smith wakes.", ANCHOR, 1, knowledge_copy, self.lessons)
        self.assertTrue(episode["world_physics_doc_used"])

    def test_episode_reports_world_physics_doc_used_false_when_absent(self):
        knowledge_copy = self._knowledge_copy(with_world_physics=False)
        self.use({"scenes": [scene()]}, {"shots": [board()]}, camera(), slots())
        episode = sp.generate_full_episode("A smith wakes.", ANCHOR, 1, knowledge_copy, self.lessons)
        self.assertFalse(episode["world_physics_doc_used"])


class TestProductionBibleWarnsWhenWorldPhysicsGuardIsOff(unittest.TestCase):
    def _episode(self, world_physics_doc_used):
        return {
            "premise": "p", "visual_anchor": ANCHOR, "scenes": [], "shots": [], "scene_errors": {},
            "preflight": {"ok": True, "anchor_errors": []}, "ready_to_generate": True,
            "providers_used": ["openai"], "world_physics_doc_used": world_physics_doc_used,
        }

    def test_warns_when_guard_is_off(self):
        text = production_bible.render_production_bible(self._episode(False))
        self.assertIn("WORLD PHYSICS GUARD OFF", text)

    def test_no_warning_when_guard_is_on(self):
        text = production_bible.render_production_bible(self._episode(True))
        self.assertNotIn("WORLD PHYSICS GUARD OFF", text)


class TestProvidersUsedReportsTheRealModelNotAHardcodedLiteral(unittest.TestCase):
    """2026-12-26 (prompt-library audit P-6/MUST-3): providers_used was a
    hardcoded ["openai"] literal, so it never actually reflected which model
    answered -- an OPENAI_MODEL override, or a future provider swap, would
    go unrecorded. generate_full_episode() should stamp the real model
    llm_client.get_model() returns."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_providers_used_reports_the_real_configured_model(self):
        self.use({"scenes": [scene()]}, {"shots": [board()]}, camera(), slots())
        with mock.patch("llm_client.get_model", return_value="gpt-4.1-custom"):
            episode = sp.generate_full_episode("A smith wakes.", ANCHOR, 1, KNOWLEDGE, self.lessons)
        self.assertEqual(episode["providers_used"], ["gpt-4.1-custom"])


class TestEkonteDialoguePreservesEmotion(unittest.TestCase):
    """Muse review (MUSE-REVIEW-REQUEST-2026-12-27.md / sc00_FINAL review, synced
    2026-12-27): Showrunner and Ekonte both only asked for {"speaker","line"} and
    Ekonte's shot_dialogues rebuild discarded any extra key even if the LLM
    supplied one -- so a real pipeline run could never produce a tts_generated
    scene that passes pipeline.py's own validate_emotion_present preflight check."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_emotion_supplied_by_the_llm_survives_into_the_shot(self):
        dialogue = [{"speaker": "Kai", "line": "It holds.", "emotion": "quiet relief, barely audible"}]
        written = {"scene_id": "sc01", **scene(function="Ki", dialogue=dialogue)}
        self.use({"shots": [board(dialogue=dialogue)]}, camera(), slots())

        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)

        self.assertEqual(shots[0]["dialogue"][0]["emotion"], "quiet relief, barely audible")

    def test_on_screen_text_channel_survives_into_the_shot(self):
        # Muse P0: character_voice_assignment.resolve_dialogue_voices already
        # understands channel == "on_screen_text" (a terminal/UI line that is
        # never spoken, so it needs no registered voice) -- but Ekonte's
        # rebuild discarded any key besides speaker/line/emotion, so that
        # branch was unreachable from a real pipeline run.
        dialogue = [{"speaker": "terminal", "line": "BUILD FAILED", "emotion": "flat system text",
                     "channel": "on_screen_text"}]
        written = {"scene_id": "sc01", **scene(function="Ki", dialogue=dialogue)}
        self.use({"shots": [board(dialogue=dialogue)]}, camera(), slots())

        shots = sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)

        self.assertEqual(shots[0]["dialogue"][0]["channel"], "on_screen_text")


class TestEmotionIsRequiredNotJustCarried(unittest.TestCase):
    """2026-12-27 (Muse 'zadnji krog' review, P0-1): the prior fix made emotion
    survive the Ekonte rebuild IF the LLM supplied one, but neither check()
    (Showrunner or Ekonte) actually required it -- so a model that omits
    emotion for every attempt still produces a usable scene/shot, and the gap
    reappears downstream exactly as before. Both check()s' prompt text already
    tells the model emotion is mandatory for every dialogue line; the
    validation must match that instruction."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lessons = os.path.join(self.tmp.name, "lessons.jsonl")

    def use(self, *replies):
        client = FakeClient(*replies)
        patcher = mock.patch("llm_client.get_client", return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_ready_to_generate_is_false_when_every_shot_in_a_scene_has_the_same_duration(self):
        # Muse P0-3: preflight["ok"] stays True (pacing is advisory, see
        # test_pacing_warnings_do_not_affect_ok_but_are_reported) but the
        # credit-gating flag must not green-light a perfect metronome.
        self.use({"scenes": [scene()]}, {"shots": [board(), board(action="turns away")]},
                  camera(duration_sec=4.0), slots(), camera(duration_sec=4.0), slots())
        episode = sp.generate_full_episode("A smith forges a blade.", ANCHOR, 1, KNOWLEDGE, self.lessons)
        self.assertTrue(episode["preflight"]["ok"])
        self.assertTrue(episode["preflight"]["pacing_warnings"])
        self.assertFalse(episode["ready_to_generate"])

    def test_showrunner_rejects_dialogue_with_no_emotion_after_retry(self):
        no_emotion = [{"speaker": "Kai", "line": "It holds."}]
        reply = {"scenes": [scene(function="Ki", dialogue=no_emotion)]}
        self.use(reply, reply)  # same bad answer both attempts -> no valid value

        with self.assertRaises(sp.LLMOutputError):
            sp.generate_scene_breakdown("Kai forges a blade.", ANCHOR, 1, KNOWLEDGE, self.lessons)

    def test_ekonte_rejects_shot_dialogue_with_no_emotion_after_retry(self):
        dialogue = [{"speaker": "Kai", "line": "It holds."}]
        written = {"scene_id": "sc01", **scene(function="Ki", dialogue=dialogue)}
        reply = {"shots": [board(dialogue=dialogue)]}
        self.use(reply, reply)

        with self.assertRaises(sp.LLMOutputError):
            sp.generate_shots_for_scene(written, ANCHOR, None, KNOWLEDGE, self.lessons)
