import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import episode_provenance as ep


class TestRecordAsset(unittest.TestCase):
    def test_record_asset_appends_one_jsonl_line_with_all_fields(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "provenance.jsonl"
            record = ep.record_asset(
                path,
                asset_id="sc01_sh01_take2",
                kind="video",
                tool="higgsfield",
                model="cinematic_studio_video_v2",
                prompt_hash="abc123",
                license_basis="commissioned_generative_output",
                credits_spent=12,
                created_at="2026-12-27T15:00:00+00:00",
            )
            self.assertEqual(record["asset_id"], "sc01_sh01_take2")
            self.assertEqual(record["license_basis"], "commissioned_generative_output")
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0]), record)

    def test_record_asset_defaults_created_at_to_now_when_omitted(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "provenance.jsonl"
            record = ep.record_asset(
                path, asset_id="x", kind="image", tool="higgsfield",
                model="auto", prompt_hash="h", license_basis="commissioned_generative_output",
                credits_spent=2,
            )
            self.assertIn("created_at", record)
            self.assertTrue(record["created_at"])

    def test_record_asset_appends_without_overwriting_prior_lines(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "provenance.jsonl"
            ep.record_asset(path, asset_id="a", kind="image", tool="higgsfield",
                             model="auto", prompt_hash="h1", license_basis="commissioned_generative_output",
                             credits_spent=1, created_at="2026-12-27T15:00:00+00:00")
            ep.record_asset(path, asset_id="b", kind="video", tool="higgsfield",
                             model="auto", prompt_hash="h2", license_basis="commissioned_generative_output",
                             credits_spent=5, created_at="2026-12-27T15:05:00+00:00")
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)


class TestLoadProvenance(unittest.TestCase):
    def test_load_provenance_returns_empty_list_for_missing_file(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "nope.jsonl"
            self.assertEqual(ep.load_provenance(path), [])

    def test_load_provenance_returns_all_recorded_assets_in_order(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "provenance.jsonl"
            ep.record_asset(path, asset_id="a", kind="image", tool="higgsfield",
                             model="auto", prompt_hash="h1", license_basis="commissioned_generative_output",
                             credits_spent=1, created_at="2026-12-27T15:00:00+00:00")
            ep.record_asset(path, asset_id="b", kind="video", tool="higgsfield",
                             model="auto", prompt_hash="h2", license_basis="third_party_cc0_sfx",
                             credits_spent=0, created_at="2026-12-27T15:05:00+00:00")
            records = ep.load_provenance(path)
            self.assertEqual([r["asset_id"] for r in records], ["a", "b"])


class TestSummarizeLicenseBasis(unittest.TestCase):
    def test_counts_assets_per_license_basis(self):
        records = [
            {"asset_id": "a", "license_basis": "commissioned_generative_output"},
            {"asset_id": "b", "license_basis": "commissioned_generative_output"},
            {"asset_id": "c", "license_basis": "third_party_cc0_sfx"},
        ]
        summary = ep.summarize_license_basis(records)
        self.assertEqual(summary["by_basis"], {
            "commissioned_generative_output": 2,
            "third_party_cc0_sfx": 1,
        })

    def test_flags_assets_with_missing_or_empty_license_basis_for_review(self):
        records = [
            {"asset_id": "a", "license_basis": "commissioned_generative_output"},
            {"asset_id": "b", "license_basis": ""},
            {"asset_id": "c"},
        ]
        summary = ep.summarize_license_basis(records)
        self.assertEqual(summary["needs_review"], ["b", "c"])

    def test_empty_records_list_is_not_an_error(self):
        summary = ep.summarize_license_basis([])
        self.assertEqual(summary["by_basis"], {})
        self.assertEqual(summary["needs_review"], [])


if __name__ == "__main__":
    unittest.main()
