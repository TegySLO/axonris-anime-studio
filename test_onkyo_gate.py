# test_onkyo_gate.py -- AUDIO-ODDELEK-SPEC-2027-01-01.md: "kritik zvoka
# veto" + "glasba pod monologom" + "zvok do zadnjega kadra" + "glasove
# ne mesajo". Deterministic Onkyo (sound director) veto gate, same
# pattern as production_gates.py's Sakkan/Enshutsu gates -- no LLM call
# needed for a go/no-go check over data the pipeline already produces.
import unittest

import onkyo_gate


class TestCheckMusicDucksUnderDialogue(unittest.TestCase):
    def test_enough_headroom_has_no_errors(self):
        self.assertEqual(onkyo_gate.check_music_ducks_under_dialogue(music_lufs=-24.0, dialogue_lufs=-14.0), [])

    def test_not_enough_headroom_is_an_error(self):
        errors = onkyo_gate.check_music_ducks_under_dialogue(music_lufs=-16.0, dialogue_lufs=-14.0)
        self.assertEqual(len(errors), 1)
        self.assertIn("headroom", errors[0])

    def test_music_louder_than_dialogue_is_an_error(self):
        errors = onkyo_gate.check_music_ducks_under_dialogue(music_lufs=-10.0, dialogue_lufs=-14.0)
        self.assertEqual(len(errors), 1)


class TestCheckAudioCoversFullDuration(unittest.TestCase):
    def test_audio_reaching_the_last_frame_has_no_errors(self):
        self.assertEqual(onkyo_gate.check_audio_covers_full_duration(audio_end_sec=16.0, video_duration_sec=16.17), [])

    def test_audio_ending_early_is_an_error(self):
        errors = onkyo_gate.check_audio_covers_full_duration(audio_end_sec=14.5, video_duration_sec=16.17)
        self.assertEqual(len(errors), 1)
        self.assertIn("before the last video frame", errors[0])


class TestCheckVoicesDoNotMix(unittest.TestCase):
    def test_too_many_distinct_speakers_in_one_shot_is_flagged(self):
        shots = [{"shot_id": "sh01", "dialogue": [{"speaker": "A"}, {"speaker": "B"}, {"speaker": "C"}]}]
        warnings = onkyo_gate.check_voices_do_not_mix(shots)
        self.assertEqual(len(warnings), 1)

    def test_two_speakers_is_fine(self):
        shots = [{"shot_id": "sh01", "dialogue": [{"speaker": "A"}, {"speaker": "B"}]}]
        self.assertEqual(onkyo_gate.check_voices_do_not_mix(shots), [])


class TestRunOnkyoReview(unittest.TestCase):
    def test_a_clean_shot_list_is_approved(self):
        shots = [{"shot_id": "sh01", "dialogue": [{"speaker": "A"}]}]
        result = onkyo_gate.run_onkyo_review(
            shots=shots, music_lufs=-24.0, dialogue_lufs=-14.0,
            audio_end_sec=16.17, video_duration_sec=16.17,
        )
        self.assertTrue(result["approved"])
        self.assertEqual(result["blockers"], [])

    def test_every_kind_of_blocker_is_collected_together(self):
        shots = [{"shot_id": "sh01", "dialogue": [{"speaker": "A"}, {"speaker": "B"}, {"speaker": "C"}]}]
        result = onkyo_gate.run_onkyo_review(
            shots=shots, music_lufs=-12.0, dialogue_lufs=-14.0,
            audio_end_sec=10.0, video_duration_sec=16.0,
        )
        self.assertFalse(result["approved"])
        self.assertEqual(len(result["blockers"]), 3)

    def test_missing_optional_measurements_are_skipped_not_errors(self):
        shots = [{"shot_id": "sh01", "dialogue": [{"speaker": "A"}]}]
        result = onkyo_gate.run_onkyo_review(shots=shots)
        self.assertTrue(result["approved"])
