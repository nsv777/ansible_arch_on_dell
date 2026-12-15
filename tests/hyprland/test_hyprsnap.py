import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
FILES = ROOT / "playbooks/roles/hyprland/files"
LAUNCH = FILES / "local/bin/hyprsnap-launch"
SHIM = FILES / "ubuntu/hyprsnap/magick"


class HyprsnapTests(unittest.TestCase):
    def test_native_magick_is_not_shadowed(self):
        self.assertTrue(LAUNCH.exists(), "Hyprsnap launcher is missing")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, body in {
                "magick": "exit 0",
                "hyprsnap": 'printf "%s\\n" "$PATH" "$1"',
            }.items():
                path = root / name
                path.write_text("#!/bin/sh\n" + body + "\n")
                path.chmod(0o755)
            result = subprocess.run([str(LAUNCH), "argument"], env={"PATH": tmp, "HOME": tmp}, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), [tmp, "argument"])

    def test_missing_magick_uses_ubuntu_shim(self):
        self.assertTrue(LAUNCH.exists(), "Hyprsnap launcher is missing")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            executable = root / "hyprsnap"
            executable.write_text('#!/bin/sh\nprintf "%s\\n" "$PATH"\n')
            executable.chmod(0o755)
            result = subprocess.run([str(LAUNCH)], env={"PATH": tmp, "HOME": tmp}, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.strip(), f"{tmp}/.local/libexec/hyprsnap:{tmp}")

    @unittest.skipUnless(Path("/usr/bin/convert").exists(), "ImageMagick 6 is not installed")
    def test_ubuntu_shim_converts_ppm_to_png(self):
        self.assertTrue(SHIM.exists(), "Ubuntu ImageMagick shim is missing")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "test.ppm"
            target = root / "test.png"
            source.write_bytes(b"P6\n1 1\n255\n\xff\x00\x00")
            subprocess.run([str(SHIM), str(source), "-strip", "-define", "png:compression-level=9", f"PNG:{target}"], check=True)
            self.assertEqual(target.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
