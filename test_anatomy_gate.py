# test_anatomy_gate.py -- ANATOMIJA-ROK-DODATEK-ZA-CLAUDE-2027-01-02.md, P0
# rules 3-4: mechanical parts only (declared hand metadata + frame-edge
# composition rule). Real pixel-level hand counting on a reference image
# is NOT implemented here -- that needs an actual vision-model call, not
# deterministic code, and is left out deliberately (see ODGOVOR-CLAUDE-6).
import anatomy_gate as ag


class TestCheckHandsDeclared:
    def test_shot_missing_left_hand_field_is_rejected(self):
        shot = {"shot_id": "s1", "right_hand": {"task": "holds door"}}
        errors = ag.check_hands_declared(shot)
        assert any("left_hand" in e for e in errors)

    def test_shot_missing_right_hand_field_is_rejected(self):
        shot = {"shot_id": "s1", "left_hand": {"task": "hangs at side"}}
        errors = ag.check_hands_declared(shot)
        assert any("right_hand" in e for e in errors)

    def test_hand_with_no_task_is_rejected(self):
        shot = {"shot_id": "s1", "left_hand": {"task": ""}, "right_hand": {"task": "holds door"}}
        errors = ag.check_hands_declared(shot)
        assert any("left_hand" in e and "task" in e for e in errors)

    def test_both_hands_declared_with_tasks_passes(self):
        shot = {
            "shot_id": "s1",
            "left_hand": {"task": "hangs at side"},
            "right_hand": {"task": "holds refrigerator door"},
        }
        assert ag.check_hands_declared(shot) == []

    def test_hand_explicitly_hidden_behind_body_does_not_need_a_task(self):
        shot = {
            "shot_id": "s1",
            "left_hand": {"hidden": True},
            "right_hand": {"task": "holds refrigerator door"},
        }
        assert ag.check_hands_declared(shot) == []


class TestCheckHandFrameComposition:
    def test_hand_at_frame_edge_without_visible_shoulder_is_rejected(self):
        shot = {
            "shot_id": "s1",
            "left_hand": {"task": "reaches for cup", "position": "frame_edge", "shoulder_visible": False},
            "right_hand": {"task": "hangs at side"},
        }
        errors = ag.check_hand_frame_composition(shot)
        assert any("frame_edge" in e and "left_hand" in e for e in errors)

    def test_hand_at_frame_edge_with_visible_shoulder_passes(self):
        shot = {
            "shot_id": "s1",
            "left_hand": {"task": "reaches for cup", "position": "frame_edge", "shoulder_visible": True},
            "right_hand": {"task": "hangs at side"},
        }
        assert ag.check_hand_frame_composition(shot) == []

    def test_hand_not_at_frame_edge_passes_regardless_of_shoulder_flag(self):
        shot = {
            "shot_id": "s1",
            "left_hand": {"task": "reaches for cup", "position": "center"},
            "right_hand": {"task": "hangs at side"},
        }
        assert ag.check_hand_frame_composition(shot) == []


class TestRunAnatomyReview:
    def test_review_reports_both_missing_hand_field_and_frame_edge_problems(self):
        shot = {
            "shot_id": "s2",
            "right_hand": {"task": "grips cupboard handle", "position": "frame_edge", "shoulder_visible": False},
        }
        result = ag.run_anatomy_review(shot)
        assert result["approved"] is False
        assert any("left_hand" in e for e in result["blockers"])
        assert any("frame_edge" in e for e in result["blockers"])

    def test_review_approves_a_fully_declared_clean_shot(self):
        shot = {
            "shot_id": "s3",
            "left_hand": {"task": "hangs at side"},
            "right_hand": {"task": "opens cupboard", "position": "center"},
        }
        result = ag.run_anatomy_review(shot)
        assert result == {"approved": True, "blockers": []}
