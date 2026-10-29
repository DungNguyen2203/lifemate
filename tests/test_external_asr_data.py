import json
import tempfile
import unittest
import wave
from pathlib import Path

from training.external_asr_data import fleurs_pairs, main


def write_wav(path: Path, seconds: float, rate: int = 16000):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(b"\x01\x00" * int(seconds * rate))


def tsv_row(file_name: str, raw: str) -> str:
    return "\t".join(["1", file_name, raw, raw.lower(), "x", "0", "FEMALE"]) + "\n"


class FleursTests(unittest.TestCase):  # A1 (#66), invented rows only
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        write_wav(self.root / "train" / "a.wav", 2.0)
        write_wav(self.root / "train" / "long.wav", 31.0)
        (self.root / "train.tsv").write_text(tsv_row("a.wav", "Xin chào, Hà Nội.") + tsv_row("long.wav", "Dài"),
                                              encoding="utf-8")

    def test_keeps_raw_transcription_and_drops_clips_over_30s(self):
        pairs, dropped = fleurs_pairs(self.root, "train")
        self.assertEqual(pairs, [{"audio": "train/a.wav", "text": "Xin chào, Hà Nội.", "seconds": 2.0,
                                  "source": "fleurs_vi/train"}])
        self.assertEqual(dropped, 1)

    def test_rejects_non_16k_audio_and_missing_files(self):
        write_wav(self.root / "train" / "a.wav", 2.0, rate=8000)
        with self.assertRaises(ValueError):
            fleurs_pairs(self.root, "train")
        (self.root / "train" / "a.wav").unlink()
        with self.assertRaises(FileNotFoundError):
            fleurs_pairs(self.root, "train")

    def test_cli_writes_pairs_next_to_audio_and_never_overwrites(self):
        argv = ["--fleurs-dir", str(self.root), "--splits", "train"]
        self.assertEqual(main(argv), 0)
        rows = [json.loads(x) for x in (self.root / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["audio"] for r in rows], ["train/a.wav"])
        with self.assertRaises(FileExistsError):
            main(argv)


if __name__ == "__main__":
    unittest.main()
