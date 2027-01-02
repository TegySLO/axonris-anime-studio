# test_audio_score.py -- AUDIO-AGENT-ANALIZA-ZA-CLAUDE-2027-01-02.md, P0
# rules 1, 3, 5 and the "ambience enakomeren cez vse" bug Muse caught in
# blocks 1-3 (rule 4: space changes with the cut). Mechanical checks over
# the audio_score record's own declared fields -- same pattern as
# onkyo_gate.py and pre_generation_gate.py, no audio decoding here.
import audio_score as aus


class TestCheckGeneratedVideoAudioDiscarded:
    def test_reusing_the_video_generator_audio_is_rejected(self):
        errors = aus.check_generated_video_audio_discarded("from_video_generation")
        assert errors and "never" in errors[0]

    def test_a_separately_built_ambience_track_passes(self):
        assert aus.check_generated_video_audio_discarded("separate_ambience_track") == []


class TestCheckLipSyncOffset:
    def test_mouth_still_lines_are_never_checked_for_lip_sync(self):
        # KNJIGA-GLASOV.md: adult Axonris's inner monologue keeps the
        # mouth still -- a lip-sync offset is meaningless for it.
        assert aus.check_lip_sync_offset(offset_ms=500, mouth_state="still") == []

    def test_moving_mouth_line_over_80ms_is_rejected(self):
        errors = aus.check_lip_sync_offset(offset_ms=95, mouth_state="moving")
        assert errors and "80" in errors[0]

    def test_moving_mouth_line_under_80ms_passes(self):
        assert aus.check_lip_sync_offset(offset_ms=60, mouth_state="moving") == []

    def test_moving_mouth_line_at_exactly_80ms_passes(self):
        assert aus.check_lip_sync_offset(offset_ms=80, mouth_state="moving") == []


class TestCheckFoleySyncTolerance:
    def test_foley_cue_within_two_frames_of_its_action_passes(self):
        # 2 frames @ 24fps = 0.0833s
        errors = aus.check_foley_sync_tolerance(cue_time_sec=3.20, action_time_sec=3.24, fps=24)
        assert errors == []

    def test_foley_cue_beyond_two_frames_of_its_action_is_rejected(self):
        errors = aus.check_foley_sync_tolerance(cue_time_sec=3.20, action_time_sec=3.50, fps=24)
        assert errors and "tolerance" in errors[0]


class TestCheckAmbienceDistinctPerSpace:
    def test_two_different_spaces_sharing_the_same_ambience_type_is_rejected(self):
        # The exact bug Muse found: office, street and kitchen all got
        # "uniform rain noise" regardless of space.
        blocks = [
            {"block": 1, "space": "office", "ambience": {"type": "rain_window"}},
            {"block": 3, "space": "kitchen_small", "ambience": {"type": "rain_window"}},
        ]
        errors = aus.check_ambience_distinct_per_space(blocks)
        assert errors and "office" in errors[0] and "kitchen_small" in errors[0]

    def test_different_spaces_with_different_ambience_passes(self):
        blocks = [
            {"block": 1, "space": "office", "ambience": {"type": "office_hum"}},
            {"block": 2, "space": "street_rain", "ambience": {"type": "rain_street"}},
            {"block": 3, "space": "kitchen_small", "ambience": {"type": "kitchen_room_tone"}},
        ]
        assert aus.check_ambience_distinct_per_space(blocks) == []

    def test_the_same_space_repeating_may_reuse_its_own_ambience(self):
        blocks = [
            {"block": 1, "space": "office", "ambience": {"type": "office_hum"}},
            {"block": 5, "space": "office", "ambience": {"type": "office_hum"}},
        ]
        assert aus.check_ambience_distinct_per_space(blocks) == []


class TestRunAudioScoreReview:
    def test_review_aggregates_all_blockers(self):
        blocks = [
            {
                "block": 1,
                "space": "office",
                "ambience": {"type": "rain_window"},
                "audio_source": "from_video_generation",
                "voice": [{"onset": 5.5, "mouth": "still", "lip_sync_offset_ms": 0}],
            },
            {
                "block": 3,
                "space": "kitchen_small",
                "ambience": {"type": "rain_window"},
                "audio_source": "separate_ambience_track",
                "voice": [{"onset": 1.2, "mouth": "still", "lip_sync_offset_ms": 0}],
            },
        ]
        result = aus.run_audio_score_review(blocks)
        assert result["approved"] is False
        assert any("never" in b for b in result["blockers"])
        assert any("office" in b for b in result["blockers"])

    def test_review_approves_a_fully_clean_set_of_blocks(self):
        blocks = [
            {
                "block": 1,
                "space": "office",
                "ambience": {"type": "office_hum"},
                "audio_source": "separate_ambience_track",
                "voice": [{"onset": 5.5, "mouth": "still", "lip_sync_offset_ms": 0}],
            },
            {
                "block": 3,
                "space": "kitchen_small",
                "ambience": {"type": "kitchen_room_tone"},
                "audio_source": "separate_ambience_track",
                "voice": [{"onset": 1.2, "mouth": "still", "lip_sync_offset_ms": 0}],
            },
        ]
        assert aus.run_audio_score_review(blocks) == {"approved": True, "blockers": []}
