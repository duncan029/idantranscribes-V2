"""Unit tests for idanTranscribes core helpers, serialization, and batch CLI."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import batch_transcriber
import transcriber


class TranscriberHelpersTests(unittest.TestCase):
    def test_format_timestamp_rounding_and_separators(self):
        self.assertEqual(transcriber.format_timestamp(0.0, srt=False), "00:00:00.000")
        self.assertEqual(transcriber.format_timestamp(65.432, srt=True), "00:01:05,432")
        self.assertEqual(transcriber.format_timestamp(59.9999, srt=True), "00:01:00,000")
        self.assertEqual(transcriber.format_timestamp(-2.5, srt=False), "00:00:00.000")

    def test_url_and_format_detection(self):
        self.assertTrue(transcriber.AudioTranscriber.is_web_url("https://example.com/audio.mp3"))
        self.assertFalse(transcriber.AudioTranscriber.is_web_url("C:/audio/test.mp3"))
        self.assertTrue(transcriber.AudioTranscriber.is_youtube_url("https://youtu.be/abc123"))
        self.assertFalse(transcriber.AudioTranscriber.is_youtube_url("https://notyoutube.com/watch"))

    def test_save_transcription_formats_without_model_load(self):
        sample = {
            "text": "Hello world. Second line.",
            "language": "en",
            "duration": 4.2,
            "segments": [
                {"start": 0.0, "end": 1.5, "text": " Hello world.", "speaker": "SPEAKER_00"},
                {"start": 1.6, "end": 4.2, "text": " Second line.", "speaker": "SPEAKER_01"},
            ],
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)

            txt_path = transcriber.save_transcription(
                sample, tmp_dir / "out.txt", format="txt", include_timestamps=True, include_speakers=True
            )
            txt_body = txt_path.read_text(encoding="utf-8")
            self.assertIn("[00:00:00.000 - 00:00:01.500] SPEAKER_00: Hello world.", txt_body)

            json_path = transcriber.save_transcription(sample, tmp_dir / "out.json", format="json")
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["language"], "en")

            vtt_path = transcriber.save_transcription(sample, tmp_dir / "out.vtt", format="vtt")
            vtt_body = vtt_path.read_text(encoding="utf-8")
            self.assertTrue(vtt_body.startswith("WEBVTT\n"))
            self.assertIn("00:00:00.000 --> 00:00:01.500", vtt_body)

            srt_path = transcriber.save_transcription(
                sample, tmp_dir / "out.srt", format="srt", include_speakers=True
            )
            srt_body = srt_path.read_text(encoding="utf-8")
            self.assertIn("1\n00:00:00,000 --> 00:00:01,500\nSPEAKER_00: Hello world.", srt_body)

            with self.assertRaises(ValueError):
                transcriber.save_transcription(sample, tmp_dir / "out.docx", format="docx")

    def test_assign_speaker_label_picks_max_overlap(self):
        turns = [
            (0.0, 2.0, "SPEAKER_A"),
            (2.0, 5.0, "SPEAKER_B"),
        ]
        self.assertEqual(transcriber.AudioTranscriber._assign_speaker_label(1.8, 4.0, turns), "SPEAKER_B")
        self.assertEqual(transcriber.AudioTranscriber._assign_speaker_label(6.0, 7.0, turns), "SPEAKER_UNKNOWN")

    def test_batch_transcribe_reports_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            in_dir = Path(tmp) / "in"
            out_dir = Path(tmp) / "out"
            in_dir.mkdir()
            (in_dir / "a.mp3").write_bytes(b"fake")
            (in_dir / "b.mp3").write_bytes(b"fake")

            fake_instance = MagicMock()
            fake_instance.transcribe.side_effect = [
                {"text": "ok", "segments": [], "language": "en", "duration": 1.0},
                RuntimeError("corrupt stream"),
            ]

            with patch.object(batch_transcriber, "AudioTranscriber", return_value=fake_instance):
                completed, failed = batch_transcriber.batch_transcribe(
                    directory=in_dir, pattern="*.mp3", output_dir=out_dir, output_format="txt"
                )

            self.assertEqual((completed, failed), (1, 1))
            self.assertEqual((out_dir / "a.txt").read_text(encoding="utf-8"), "ok")
            self.assertFalse((out_dir / "b.txt").exists())


if __name__ == "__main__":
    unittest.main()
