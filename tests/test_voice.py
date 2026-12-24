"""Checks that every clip the game can say is there, in the right form, and loud enough."""
import array
import os
import sys
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from words import GAMES, PHRASES

WORDS = [key for game in GAMES.values() for key, _ in game]


def read(folder, key):
    with wave.open(str(ROOT / "app" / "assets" / folder / (key + ".wav"))) as clip:
        assert clip.getparams()[:3] == (1, 2, 24000), key
        sound = array.array("h", clip.readframes(clip.getnframes()))
    return len(sound) / 24000, max(map(abs, sound)) / 32768


class VoiceTest(unittest.TestCase):
    def test_everything_is_there(self):
        for folder, keys in (("voice", WORDS + [key for key, _ in PHRASES]), ("slow", WORDS)):
            self.assertEqual({f[:-4] for f in os.listdir(str(ROOT / "app" / "assets" / folder))}, set(keys))
            for key in keys:
                seconds, peak = read(folder, key)
                self.assertTrue(.3 < seconds < 2, (folder, key, seconds))
                self.assertTrue(.5 < peak < .95, (folder, key, peak))

    def test_slow_is_slower(self):
        for key in WORDS:
            self.assertGreater(read("slow", key)[0], read("voice", key)[0], key)


if __name__ == "__main__":
    unittest.main()
