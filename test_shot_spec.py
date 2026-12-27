# test_shot_spec.py -- TDD for the ShotSpec schema validator (anime studio
# pipeline, Phase 1 of G-1247). Grounded in real production rules from
# studio_knowledge/*.md (180-degree axis, 7-slot prompt, audio pre-lay) --
# see those files for the sourced reasoning behind each check.
import unittest
import shot_spec


def _valid_shot(**overrides) -> dict:
    shot = {
        "shot_id": "ep00_sc02_sh03",
        "duration_sec": 5.0,
        "render_tier": "HIGGSFIELD_SAKUGA_1080P",
        "continuity_mode": "NEW_SCENE",
        "screen_axis": {"subject_side": "left", "facing_direction": "right"},
        "prompt": (
            "[CAMERA & LENS] Low-angle medium shot, slow dolly-in, 35mm. "
            "[SUBJECT & SCREEN AXIS] Axonris left-of-center facing right. "
            "[SINGLE ACTION TRAJECTORY] Raises right arm, gauntlet ignites. "
            "[SECONDARY PHYSICS] Coat hem drifts left in rising heat haze. "
            "[LIGHTING & PALETTE] Warm #ff8a3d rim light from right against #15100c shadow. "
            "[ENVIRONMENT LOCK] Obsidian forge chamber, cracked stone floor. "
            "[STABILITY CONSTRAINTS] Consistent proportions, no text, no UI."
        ),
    }
    shot.update(overrides)
    return shot


class TestValidateShotSpec(unittest.TestCase):
    def test_a_fully_valid_shot_has_no_errors(self):
        self.assertEqual(shot_spec.validate_shot_spec(_valid_shot()), [])

    def test_missing_shot_id_is_an_error(self):
        shot = _valid_shot()
        del shot["shot_id"]
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("shot_id" in e for e in errors))

    def test_non_positive_duration_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(duration_sec=0))
        self.assertTrue(any("duration_sec" in e for e in errors))

    def test_unknown_render_tier_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(render_tier="GPU_MAGIC"))
        self.assertTrue(any("render_tier" in e for e in errors))

    def test_unknown_continuity_mode_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(continuity_mode="TELEPORT"))
        self.assertTrue(any("continuity_mode" in e for e in errors))

    def test_screen_axis_with_invalid_side_is_an_error(self):
        shot = _valid_shot()
        shot["screen_axis"] = {"subject_side": "center", "facing_direction": "right"}
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("screen_axis" in e for e in errors))

    def test_missing_screen_axis_is_an_error(self):
        shot = _valid_shot()
        del shot["screen_axis"]
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("screen_axis" in e for e in errors))


class TestValidate7SlotPrompt(unittest.TestCase):
    def test_a_prompt_with_all_7_slots_has_no_errors(self):
        prompt = _valid_shot()["prompt"]
        self.assertEqual(shot_spec.validate_7slot_prompt(prompt), [])

    def test_missing_one_slot_is_reported_by_name(self):
        prompt = _valid_shot()["prompt"].replace(
            "[SECONDARY PHYSICS] Coat hem drifts left in rising heat haze. ", ""
        )
        errors = shot_spec.validate_7slot_prompt(prompt)
        self.assertEqual(len(errors), 1)
        self.assertIn("SECONDARY PHYSICS", errors[0])

    def test_empty_prompt_reports_all_7_missing_slots(self):
        errors = shot_spec.validate_7slot_prompt("")
        self.assertEqual(len(errors), 7)


class TestShotRole(unittest.TestCase):
    # G-1248: a shot with no actor on screen (a macro insert, a pillow
    # shot of empty environment, a symbolic match-cut) has no left/right
    # facing subject at all -- forcing left/right on every shot rejected
    # real cinematography like a 1.0s direct-to-camera eye-open insert.
    def test_insert_macro_role_allows_center_and_camera_facing(self):
        shot = _valid_shot(shot_role="INSERT_MACRO",
                            screen_axis={"subject_side": "center", "facing_direction": "camera"})
        self.assertEqual(shot_spec.validate_shot_spec(shot), [])

    def test_pillow_env_role_allows_none_axis(self):
        shot = _valid_shot(shot_role="PILLOW_ENV",
                            screen_axis={"subject_side": "none", "facing_direction": "none"})
        self.assertEqual(shot_spec.validate_shot_spec(shot), [])

    def test_symbolic_match_cut_role_allows_away_facing(self):
        shot = _valid_shot(shot_role="SYMBOLIC_MATCH_CUT",
                            screen_axis={"subject_side": "left", "facing_direction": "away"})
        self.assertEqual(shot_spec.validate_shot_spec(shot), [])

    def test_primary_action_role_still_requires_strict_left_or_right(self):
        shot = _valid_shot(shot_role="PRIMARY_ACTION",
                            screen_axis={"subject_side": "center", "facing_direction": "camera"})
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("screen_axis" in e for e in errors))

    def test_missing_shot_role_defaults_to_primary_action_strictness(self):
        shot = _valid_shot()
        self.assertNotIn("shot_role", shot)
        shot["screen_axis"] = {"subject_side": "center", "facing_direction": "camera"}
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("screen_axis" in e for e in errors))

    def test_unknown_shot_role_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(shot_role="DIRECTORS_CUT"))
        self.assertTrue(any("shot_role" in e for e in errors))


class TestCheckAxisContinuity(unittest.TestCase):
    def test_matching_axis_on_a_frame_chained_cut_has_no_errors(self):
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "left", "facing_direction": "right"})
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])

    def test_flipped_axis_on_a_frame_chained_cut_is_an_error(self):
        # The exact bug studio_knowledge/04_sakuga_cinematography.md warns
        # about: facing_direction silently flips between two "continuous"
        # shots -- the screen-flip continuity break.
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "right", "facing_direction": "left"})
        errors = shot_spec.check_axis_continuity(prev, nxt)
        self.assertEqual(len(errors), 1)
        self.assertIn("axis", errors[0].lower())

    def test_flipped_axis_is_allowed_when_explicitly_marked_as_a_reset(self):
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "right", "facing_direction": "left"},
                           axis_reset_neutral_shot=True)
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])

    def test_a_new_scene_is_never_checked_against_the_previous_axis(self):
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="NEW_SCENE",
                           screen_axis={"subject_side": "right", "facing_direction": "left"})
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])

    def test_a_frame_chain_into_an_insert_macro_is_not_axis_checked(self):
        # G-1248: an insert cut is a natural bridge in real editing -- it
        # has no facing subject of its own, so it can never "flip" the axis.
        prev = _valid_shot(screen_axis={"subject_side": "left", "facing_direction": "right"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS", shot_role="INSERT_MACRO",
                           screen_axis={"subject_side": "center", "facing_direction": "camera"})
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])

    def test_a_frame_chain_out_of_a_pillow_env_is_not_axis_checked(self):
        prev = _valid_shot(shot_role="PILLOW_ENV",
                            screen_axis={"subject_side": "none", "facing_direction": "none"})
        nxt = _valid_shot(continuity_mode="FRAME_CHAIN_FROM_PREVIOUS",
                           screen_axis={"subject_side": "right", "facing_direction": "left"})
        self.assertEqual(shot_spec.check_axis_continuity(prev, nxt), [])


class TestCheckPacingRhythm(unittest.TestCase):
    # G-1248 Anti-Monotony Gate: 4+ long (>=4.0s) shots in a row with no
    # short sensory insert/reaction/match-cut is flagged as a directorial
    # warning (not a hard error -- pacing is advisory).
    def test_four_long_shots_in_a_row_triggers_a_pacing_warning(self):
        shots = [_valid_shot(shot_id=f"S{i}", duration_sec=4.5) for i in range(4)]
        warnings = shot_spec.check_pacing_rhythm(shots)
        self.assertEqual(len(warnings), 1)
        self.assertIn("monoton", warnings[0].lower())

    def test_an_insert_macro_among_long_shots_clears_the_warning(self):
        shots = [
            _valid_shot(shot_id="S0", duration_sec=4.5),
            _valid_shot(shot_id="S1", duration_sec=4.5),
            _valid_shot(shot_id="S2", duration_sec=1.2, shot_role="INSERT_MACRO",
                        screen_axis={"subject_side": "center", "facing_direction": "camera"}),
            _valid_shot(shot_id="S3", duration_sec=4.5),
            _valid_shot(shot_id="S4", duration_sec=4.5),
        ]
        self.assertEqual(shot_spec.check_pacing_rhythm(shots), [])

    def test_three_long_shots_do_not_trigger_the_warning(self):
        shots = [_valid_shot(shot_id=f"S{i}", duration_sec=4.5) for i in range(3)]
        self.assertEqual(shot_spec.check_pacing_rhythm(shots), [])


class TestCheckUniformShotDuration(unittest.TestCase):
    """2026-12-27 (Muse 'zadnji krog' review, P0-3): check_pacing_rhythm only
    fires at 4+ LONG shots in a row -- a short scene (2-3 shots, any
    duration) that is a perfect metronome (every shot the exact same
    length, the real 3x4.0s defect Muse found in generic_example_scene_REAL)
    passes with ready_to_generate: true and zero warnings. This is a
    separate signal from "too many long shots in a row" and needs its own
    check, scoped per scene (scene_id), not per whole shot list."""

    def test_two_shots_in_one_scene_with_identical_duration_is_flagged(self):
        shots = [
            _valid_shot(shot_id="sc01_sh01", scene_id="sc01", duration_sec=4.0),
            _valid_shot(shot_id="sc01_sh02", scene_id="sc01", duration_sec=4.0),
        ]
        warnings = shot_spec.check_uniform_shot_duration(shots)
        self.assertEqual(len(warnings), 1)
        self.assertIn("sc01", warnings[0])

    def test_three_shots_in_one_scene_with_varied_duration_is_not_flagged(self):
        shots = [
            _valid_shot(shot_id="sc01_sh01", scene_id="sc01", duration_sec=3.5),
            _valid_shot(shot_id="sc01_sh02", scene_id="sc01", duration_sec=5.0),
            _valid_shot(shot_id="sc01_sh03", scene_id="sc01", duration_sec=2.5),
        ]
        self.assertEqual(shot_spec.check_uniform_shot_duration(shots), [])

    def test_a_single_shot_scene_is_not_flagged(self):
        shots = [_valid_shot(shot_id="sc01_sh01", scene_id="sc01", duration_sec=4.0)]
        self.assertEqual(shot_spec.check_uniform_shot_duration(shots), [])

    def test_identical_duration_across_different_scenes_is_not_flagged(self):
        shots = [
            _valid_shot(shot_id="sc01_sh01", scene_id="sc01", duration_sec=4.0),
            _valid_shot(shot_id="sc02_sh01", scene_id="sc02", duration_sec=4.0),
        ]
        self.assertEqual(shot_spec.check_uniform_shot_duration(shots), [])


class TestDefaultRenderTier(unittest.TestCase):
    # G-1248: short sensory inserts/pillow shots cost real Higgsfield
    # credits for zero benefit -- route them to the free parallax tier
    # by default, same as real TV anime studios do for BG/Harmony plates.
    def test_short_insert_macro_defaults_to_parallax_free(self):
        self.assertEqual(shot_spec.default_render_tier("INSERT_MACRO", 1.2), "PARALLAX_FREE")

    def test_short_pillow_env_defaults_to_parallax_free(self):
        self.assertEqual(shot_spec.default_render_tier("PILLOW_ENV", 2.0), "PARALLAX_FREE")

    def test_long_insert_macro_falls_back_to_higgsfield(self):
        self.assertEqual(shot_spec.default_render_tier("INSERT_MACRO", 2.5), "HIGGSFIELD_SAKUGA_1080P")

    def test_primary_action_always_defaults_to_higgsfield(self):
        self.assertEqual(shot_spec.default_render_tier("PRIMARY_ACTION", 1.0), "HIGGSFIELD_SAKUGA_1080P")


if __name__ == "__main__":
    unittest.main()


class TestFrozenPhotoTest(unittest.TestCase):
    """G-1252: PARALLAX_FREE pans/zooms a single frozen photo -- nothing in
    frame may change shape or state. A deterministic verb check catches a
    model (Groq) wrongly calling a shape-changing action free, for $0,
    before any render credits are spent."""

    def test_parallax_free_with_a_pose_changing_verb_is_rejected(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="Axonris raises his muddy hand toward the pot.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("raises" in e and "PARALLAX_FREE" in e for e in errors))

    def test_parallax_free_with_a_fire_state_change_verb_is_rejected(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="The dying spark under the iron pot bursts into a steady orange flame.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("bursts" in e and "PARALLAX_FREE" in e for e in errors))

    def test_parallax_free_with_a_truly_motionless_action_has_no_frozen_photo_error(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="PILLOW_ENV",
            action="Motionless wide shot of wet wooden slum roofs at dusk; slow camera pan right.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertFalse(any("Frozen-Photo" in e for e in errors))

    def test_sakuga_tier_with_the_same_pose_changing_verb_has_no_frozen_photo_error(self):
        shot = _valid_shot(
            render_tier="HIGGSFIELD_SAKUGA_1080P",
            action="Axonris raises his muddy hand toward the pot.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertFalse(any("Frozen-Photo" in e for e in errors))


class TestCheckEraEnvironmentCoherence(unittest.TestCase):
    """G-1253: a live re-test (Groq, --scenes 2) showed the LLM can split a
    reincarnation premise into two scenes on paper but still paste a
    medieval [ENVIRONMENT LOCK] onto the pre-transition modern-Earth shot.
    Deterministic backstop, same shape as the Frozen-Photo Test."""

    def test_axonris_slum_shot_with_floating_runic_keyboard_screen_has_no_era_errors(self):
        # The exact trap G-1253 warned about: our own Visual Anchor gives the
        # boy a "floating runic keyboard screen" -- this must never be read
        # as a modern-Earth prop just because it contains the word "keyboard".
        shot = _valid_shot(
            environment_lock="narrow muddy medieval slum alley at dusk, mist pooling between huts",
            action="Axonris lifts his wrist and a floating runic keyboard screen flickers to life.",
            start_frame="Hand lowered, screen dark.",
            end_frame="Hand raised, floating runic keyboard screen glowing with runes.",
        )
        self.assertEqual(shot_spec.check_era_environment_coherence(shot), [])

    def test_modern_developer_prop_inside_medieval_environment_is_rejected(self):
        shot = _valid_shot(
            environment_lock="cold, muddy swamp at early dawn, mist hovering over stagnant water",
            action="Developer slumps over his mechanical keyboard and monitor at 03:14.",
            start_frame="Hand on mechanical keyboard.",
            end_frame="Hand fallen from the mechanical keyboard.",
        )
        errors = shot_spec.check_era_environment_coherence(shot)
        self.assertTrue(any("modern-Earth" in e for e in errors))

    def test_environment_lock_mixing_modern_and_medieval_tokens_is_rejected(self):
        shot = _valid_shot(
            environment_lock="a cramped apartment bedroom that somehow borders a muddy medieval swamp",
        )
        errors = shot_spec.check_era_environment_coherence(shot)
        self.assertTrue(any("mixes" in e for e in errors))

    def test_is_avant_shot_with_medieval_environment_lock_is_rejected(self):
        shot = _valid_shot(
            is_avant=True,
            environment_lock="narrow muddy medieval slum alley at dusk",
        )
        errors = shot_spec.check_era_environment_coherence(shot)
        self.assertTrue(any("is_avant" in e for e in errors))

    def test_is_avant_shot_with_modern_environment_lock_has_no_error(self):
        shot = _valid_shot(
            is_avant=True,
            environment_lock="a dim apartment bedroom lit only by a monitor's glow",
            action="Developer slumps over his mechanical keyboard at 03:14.",
        )
        self.assertEqual(shot_spec.check_era_environment_coherence(shot), [])

    def test_post_transition_shot_with_medieval_environment_and_no_modern_props_has_no_error(self):
        shot = _valid_shot(
            is_avant=False,
            environment_lock="narrow muddy medieval slum alley at dusk",
            action="Axonris opens his eyes in the mud.",
        )
        self.assertEqual(shot_spec.check_era_environment_coherence(shot), [])

    def test_environment_lock_is_read_from_compiled_prompt_when_no_explicit_field(self):
        shot = _valid_shot(
            action="Developer slumps over his mechanical keyboard and monitor at 03:14.",
            prompt=(
                "[CAMERA & LENS] close-up. "
                "[SUBJECT & SCREEN AXIS] left, facing right. "
                "[SINGLE ACTION TRAJECTORY] hand slips. "
                "[SECONDARY PHYSICS] mist swirls. "
                "[LIGHTING & PALETTE] amber key light. "
                "[ENVIRONMENT LOCK] cold, muddy swamp at early dawn.\n"
                "[STABILITY CONSTRAINTS] consistent proportions, no text, no UI."
            ),
        )
        errors = shot_spec.check_era_environment_coherence(shot)
        self.assertTrue(any("modern-Earth" in e for e in errors))


class TestColorCondition(unittest.TestCase):
    """G-1254 director review: Blaz asked whether the pipeline understands
    that some prompt details are FIXED (character/environment design,
    locked by Settei) while others deliberately SHIFT per story beat
    (color/mood). Grounded via real research in the anime industry's own
    色指定 (iroshitei) / Color Designation role: a finite, studio-defined
    set of named "conditions" layered on the locked base palette, each with
    an explicit (not vibes-based) delta and a story reason -- never a
    second, free-form art decision per shot."""

    def test_condition_defaults_to_normal_when_absent(self):
        self.assertEqual(shot_spec.validate_shot_spec(_valid_shot()), [])

    def test_unknown_condition_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(condition="spooky"))
        self.assertTrue(any("condition" in e for e in errors))

    def test_non_normal_condition_without_color_delta_is_an_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(condition="night", story_trigger="he reaches the alley"))
        self.assertTrue(any("color_delta" in e for e in errors))

    def test_non_normal_condition_without_story_trigger_is_an_error(self):
        errors = shot_spec.validate_shot_spec(
            _valid_shot(condition="night", color_delta="-15% saturation, cooler blue rim light"))
        self.assertTrue(any("story_trigger" in e for e in errors))

    def test_non_normal_condition_with_both_fields_filled_has_no_error(self):
        errors = shot_spec.validate_shot_spec(_valid_shot(
            condition="night", color_delta="-15% saturation, cooler blue rim light",
            story_trigger="he reaches the alley"))
        self.assertFalse(any("condition" in e or "color_delta" in e or "story_trigger" in e for e in errors))


class TestDetectYoinHold(unittest.TestCase):
    # G-1256: measured on 3 official Crunchyroll clips (Frieren, JJK, Solo
    # Leveling) + sourced via Gemini (pillow shot/Burch 1979, ma/Miyazaki,
    # tome-e, yoin, Kohara & Niimi 2013) -- a shot held ~3-4x longer than
    # the scene's other shots, at an emotional or tactical peak, is a real
    # anime editorial pattern, not every scene needs it, so this is
    # informational, never a warning/error.
    def test_a_shot_held_3x_longer_than_the_rest_is_reported(self):
        shots = [
            _valid_shot(shot_id="S0", duration_sec=3.0),
            _valid_shot(shot_id="S1", duration_sec=3.0),
            _valid_shot(shot_id="S2", duration_sec=3.0),
            _valid_shot(shot_id="S3", duration_sec=10.0),
        ]
        findings = shot_spec.detect_yoin_hold(shots)
        self.assertEqual(len(findings), 1)
        self.assertIn("S3", findings[0])

    def test_uniform_shot_lengths_report_nothing(self):
        shots = [_valid_shot(shot_id=f"S{i}", duration_sec=3.0) for i in range(4)]
        self.assertEqual(shot_spec.detect_yoin_hold(shots), [])

    def test_too_few_shots_to_compare_reports_nothing(self):
        shots = [_valid_shot(shot_id="S0", duration_sec=10.0)]
        self.assertEqual(shot_spec.detect_yoin_hold(shots), [])

    def test_hold_under_3x_is_not_reported(self):
        shots = [
            _valid_shot(shot_id="S0", duration_sec=3.0),
            _valid_shot(shot_id="S1", duration_sec=3.0),
            _valid_shot(shot_id="S2", duration_sec=5.0),
        ]
        self.assertEqual(shot_spec.detect_yoin_hold(shots), [])


class TestFrozenPhotoTestCatchesLightStateChangeVerbs(unittest.TestCase):
    """2026-12-26 (G-1257 real repro): a live generation marked a PARALLAX_FREE
    shot whose action was 'impact -- the screen flashes error and the power
    cuts' as valid. 'flashes' and 'cuts' are shape/state-changing just like
    'raises'/'bursts' (a screen turning off, a light flaring) but weren't in
    the verb list, so the Frozen-Photo Test missed them."""

    def test_parallax_free_with_a_screen_flash_and_power_cut_is_rejected(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="impact -- the screen flashes error and the power cuts",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("PARALLAX_FREE" in e for e in errors))

    def test_parallax_free_with_a_flicker_or_darken_verb_is_rejected(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="The lamp flickers once more, then the room darkens.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("PARALLAX_FREE" in e for e in errors))


class TestFrozenPhotoTestStemsGerundsAndFixesStandsFalsePositive(unittest.TestCase):
    """2026-12-26 (Muse review, confirmed by running the real regex): the
    verb list only matched specific inflections (3rd-person singular
    present), not the gerunds this pipeline's own house style actually
    writes ('forging', 'pulling the lever', 'breaking open'). Also 'stands?'
    banned a genuinely frozen pose ('stands motionless') while letting
    'standing, holding FORGE' (not a state change either, but inconsistent)
    through -- dropped in favor of the real change, standing UP."""

    def test_forging_is_rejected_for_parallax_free(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="Axonris forging the gauntlet from raw iron.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("PARALLAX_FREE" in e for e in errors))

    def test_pulling_the_lever_is_rejected_for_parallax_free(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="Axonris pulling the lever down.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("PARALLAX_FREE" in e for e in errors))

    def test_a_truly_frozen_standing_pose_has_no_frozen_photo_error(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="PILLOW_ENV",
            action="Axonris stands motionless, holding FORGE.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertFalse(any("Frozen-Photo" in e for e in errors))

    def test_standing_up_is_rejected_for_parallax_free(self):
        shot = _valid_shot(
            render_tier="PARALLAX_FREE",
            shot_role="INSERT_MACRO",
            action="Axonris standing up from the mud.",
        )
        errors = shot_spec.validate_shot_spec(shot)
        self.assertTrue(any("PARALLAX_FREE" in e for e in errors))


class TestFrozenPhotoVerbPublicHelper(unittest.TestCase):
    """find_frozen_photo_violation() is the public wrapper other modules
    (scene_pipeline.py's cost-awareness note) use instead of reaching into
    the private _FROZEN_PHOTO_VERB_RE directly."""

    def test_returns_the_matched_verb_for_motion_text(self):
        self.assertEqual(shot_spec.find_frozen_photo_violation("Axonris raises his hand."), "raises")

    def test_returns_none_for_motionless_text(self):
        self.assertIsNone(shot_spec.find_frozen_photo_violation("A calm, motionless detail."))


class TestCheckPromptAgainstWorldRules(unittest.TestCase):
    """G-1257/Muse follow-up: 00_world_physics.md was only ever injected as
    prose into the LLM prompt, with nothing checking the LLM's own output
    against it before credits were spent on a real image/video generation.
    This is the same deterministic-guard pattern as check_era_environment_coherence
    -- but the *rules themselves* are project-local data (a story's own canon
    facts), loaded from a JSON file, never hardcoded into this shared module."""

    def _rules_path(self, tmp_path, rules):
        import json
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump({"rules": rules}, fh)
        return tmp_path

    def test_missing_rules_file_is_a_silent_noop_not_a_crash(self):
        errors = shot_spec.check_prompt_against_world_rules(
            "a street at night", "C:/this/path/does/not/exist.json")
        self.assertEqual(errors, [])

    def test_forbidden_pattern_present_is_flagged(self):
        import tempfile, os
        path = os.path.join(tempfile.gettempdir(), "test_world_rules_forbidden.json")
        self._rules_path(path, [{
            "id": "no_second_console",
            "trigger": r"\bhut\b",
            "forbidden": [r"\bconsole\b", r"\bpanel\b"],
        }])
        try:
            errors = shot_spec.check_prompt_against_world_rules(
                "a hut with a glowing panel above its door", path)
            self.assertTrue(any("no_second_console" in e for e in errors))
        finally:
            os.remove(path)

    def test_required_pattern_missing_is_flagged(self):
        import tempfile, os
        path = os.path.join(tempfile.gettempdir(), "test_world_rules_required.json")
        self._rules_path(path, [{
            "id": "flame_must_be_visible",
            "trigger": r"\bpot\b",
            "required": [r"\bflame\b", r"\bfire\b"],
        }])
        try:
            errors = shot_spec.check_prompt_against_world_rules(
                "a small cooking pot resting on cold ashes", path)
            self.assertTrue(any("flame_must_be_visible" in e for e in errors))
        finally:
            os.remove(path)

    def test_required_pattern_satisfied_is_not_flagged(self):
        import tempfile, os
        path = os.path.join(tempfile.gettempdir(), "test_world_rules_required_ok.json")
        self._rules_path(path, [{
            "id": "flame_must_be_visible",
            "trigger": r"\bpot\b",
            "required": [r"\bflame\b", r"\bfire\b"],
        }])
        try:
            errors = shot_spec.check_prompt_against_world_rules(
                "a small cooking pot over a weak flickering flame", path)
            self.assertEqual(errors, [])
        finally:
            os.remove(path)

    def test_rule_whose_trigger_does_not_match_is_not_evaluated(self):
        import tempfile, os
        path = os.path.join(tempfile.gettempdir(), "test_world_rules_untriggered.json")
        self._rules_path(path, [{
            "id": "flame_must_be_visible",
            "trigger": r"\bpot\b",
            "required": [r"\bflame\b"],
        }])
        try:
            errors = shot_spec.check_prompt_against_world_rules(
                "a quiet street with no cooking anywhere", path)
            self.assertEqual(errors, [])
        finally:
            os.remove(path)


class TestValidateDirectorPrompt(unittest.TestCase):
    """2026-12-26 (hybrid architecture decision): dialogue scenes need
    Higgsfield's own official Kling 4.5 director format (SOUND/TALK blocks,
    lip-sync, sound:"off" for dubbing) -- a format validate_7slot_prompt
    knows nothing about. This is the deterministic guardrail for THAT
    format, mirroring what validate_7slot_prompt already does for the
    custom one, so the hybrid doesn't lose local checks it already has.
    Real bug this catches (found 2026-12-26 comparing both formats on the
    same scene): the LLM silently dropped a named character (the old
    woman) from a scene premise.txt requires -- expected_characters makes
    that a reportable error instead of a silent story-fidelity loss."""

    GOOD = (
        "SOUND. No music. Crackling embers, wind over mud.\n\n"
        "2-second hand-drawn anime film: a character kneels by an old woman's "
        "dying fire and speaks one command.\n\n"
        "CHARACTERS. AXONRIS: thin twelve-year-old, calm voice. "
        "OLD WOMAN: weathered, hunched, silent. No blood.\n\n"
        "EDITING. 1 shot, ONE SHOT no cuts. Night throughout.\n\n"
        "LOOK. Hand-drawn 2D anime.\n\n"
        "SHOTS.\n1 (0-2s) CLOSE on the dying ember.\n\n"
        "TALK. AXONRIS: \u300cStay lit, stay fed.\u300d"
    )

    def test_well_formed_director_prompt_has_no_errors(self):
        self.assertEqual(shot_spec.validate_director_prompt(self.GOOD), [])

    def test_missing_sound_block_is_reported(self):
        prompt = self.GOOD.replace("SOUND. No music. Crackling embers, wind over mud.\n\n", "")
        errors = shot_spec.validate_director_prompt(prompt)
        self.assertTrue(any("SOUND" in e for e in errors))

    def test_missing_talk_block_is_reported(self):
        prompt = self.GOOD.replace(
            "TALK. AXONRIS: \u300cStay lit, stay fed.\u300d", "")
        errors = shot_spec.validate_director_prompt(prompt)
        self.assertTrue(any("TALK" in e for e in errors))

    def test_talk_block_saying_nobody_speaks_is_accepted(self):
        prompt = self.GOOD.replace(
            "TALK. AXONRIS: \u300cStay lit, stay fed.\u300d",
            "TALK. Nobody speaks.")
        self.assertEqual(shot_spec.validate_director_prompt(prompt), [])

    def test_over_800_words_is_reported(self):
        prompt = self.GOOD + " extra" * 800
        errors = shot_spec.validate_director_prompt(prompt)
        self.assertTrue(any("800 words" in e for e in errors))

    def test_missing_expected_character_is_reported(self):
        errors = shot_spec.validate_director_prompt(
            self.GOOD, expected_characters=["AXONRIS", "OLD WOMAN"])
        self.assertEqual(errors, [])
        dropped = self.GOOD.replace(
            "OLD WOMAN: weathered, hunched, silent. No blood.", "")
        errors = shot_spec.validate_director_prompt(
            dropped, expected_characters=["AXONRIS", "OLD WOMAN"])
        self.assertTrue(any("OLD WOMAN" in e for e in errors))


class TestCheckMinimumCutsForClimax(unittest.TestCase):
    """2026-12-26: a real pipeline run gave the Ten (climax/twist, the core
    beat of kishotenketsu per 01_showrunner_dramaturgy.md) scene of the
    user's own story exactly 1 shot -- thinner than either the project's
    own sourced anime-pacing measurements (PySceneDetect on Frieren/JJK/
    Solo Leveling) or Higgsfield's own tempo table, both already in
    04_sakuga_cinematography.md. check_pacing_rhythm only ever catches too
    MANY long shots in a row (monotony); nothing caught too FEW shots for
    a scene's own dramatic weight. function=="Ten" is the deterministic,
    already-present hook -- no new field invented."""

    def test_a_ten_scene_with_only_one_shot_is_flagged(self):
        scenes = [{"scene_id": "sc02", "function": "Ten"}]
        shots = [_valid_shot(shot_id="sc02_sh01", scene_id="sc02")]
        warnings = shot_spec.check_minimum_cuts_for_climax(scenes, shots)
        self.assertEqual(len(warnings), 1)
        self.assertIn("sc02", warnings[0])

    def test_a_ten_scene_with_two_shots_is_not_flagged(self):
        scenes = [{"scene_id": "sc02", "function": "Ten"}]
        shots = [
            _valid_shot(shot_id="sc02_sh01", scene_id="sc02"),
            _valid_shot(shot_id="sc02_sh02", scene_id="sc02"),
        ]
        self.assertEqual(shot_spec.check_minimum_cuts_for_climax(scenes, shots), [])

    def test_a_ki_scene_with_only_one_shot_is_not_flagged(self):
        scenes = [{"scene_id": "sc01", "function": "Ki"}]
        shots = [_valid_shot(shot_id="sc01_sh01", scene_id="sc01")]
        self.assertEqual(shot_spec.check_minimum_cuts_for_climax(scenes, shots), [])

    def test_a_ten_scene_with_no_shots_at_all_is_not_flagged_here(self):
        # A scene that produced zero shots is a different, already-caught
        # failure (LLMOutputError / scene_errors) -- this check is only
        # about an under-cut scene that DID produce shots.
        scenes = [{"scene_id": "sc02", "function": "Ten"}]
        self.assertEqual(shot_spec.check_minimum_cuts_for_climax(scenes, []), [])
