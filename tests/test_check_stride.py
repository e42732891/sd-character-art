"""Exercise the stride CLI using tiny two-leg rigs without project art."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "skills/sd-character-art/scripts/check_stride.py"


class BootBinding(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "rig.json"
        Image.new("RGBA", (12, 12), "black").save(self.path.with_name("part.png"))

    def check(self, pose, *options, code=0, separate=False, marked=True, loop=False):
        layers, cuffs, flags = [], {}, []
        for side, x in (("left", 50), ("right", 150)):
            ids = [side + name for name in ("Hip", "Knee", "Foot", "Boot")]
            if not separate:
                ids.pop()
            for i, name in enumerate(ids):
                layers.append(dict(id=name, file="part.png", pivot=[6, 6], parent=ids[i-1] if i else None,
                                   at=([x, 70], [6, 26], [6, 26], [8, 6])[i]))
            cuffs[ids[-1]] = [4 if separate else 6, 1]
            flags.extend(["--" + side, *ids[:3], ids[-1]])
        frame = dict(duration_ms=40, pose=pose)
        spec = dict(canvas=[200, 200], pivot=[100, 116], layers=layers, boot_cuffs=cuffs if marked else {},
                    actions={"clip": dict(loop=loop, frames=[frame, frame] if loop else [frame])})
        self.path.write_text(json.dumps(spec), encoding="utf-8")
        process = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.path), "clip",
                                  "--mode", "run" if loop else "binding", *flags, *options],
                                 capture_output=True, text=True)
        self.assertEqual(process.returncode, code, process.stderr or process.stdout[:600])
        return json.loads(process.stdout) if code != 2 else process.stderr

    def test_whole_leg_turn_is_rigid(self):
        result = self.check({"leftHip": {"angle": 71}, "leftFoot": {"angle": 360}},
                            "--ankle-deg", "0", "--cuff-px", "0", separate=True)
        self.assertEqual(result["warnings"], [])
        self.assertIsNone(result["landings"])
        self.assertAlmostEqual(result["frames"][0]["left"]["boot_drift_px"], 0)

    def test_planted_boot_can_still_come_loose(self):
        result = self.check({"leftFoot": {"angle": 90}}, code=1, loop=True)
        leg = result["frames"][0]["left"]
        self.assertEqual((leg["gap_px"], leg["shin_drift_px"]), (0, 0))
        self.assertIsNone(leg["boot_drift_deg"])
        self.assertEqual((leg["ankle_deg"], leg["cuff_drift_px"]), (90, 5))
        self.assertTrue(any("ankle_deg" in e for e in result["errors"]))

    def test_rotation_at_cuff_pivot_is_not_hidden_by_zero_offset(self):
        result = self.check({"leftFoot": {"angle": 90}}, "--left-cuff", "6", "6",
                            "--ankle-deg", "0", loop=True, code=1)
        leg = result["frames"][0]["left"]
        self.assertEqual((leg["gap_px"], leg["shin_drift_px"]), (0, 0))
        self.assertEqual((leg["cuff_offset_px"], leg["cuff_drift_px"]), (0, 0))
        self.assertEqual(leg["ankle_deg"], 90)
        self.assertTrue(any("ankle_deg" in error for error in result["errors"]))

    def test_sliding_ankle_with_unchanged_length_and_tilt(self):
        result = self.check({"leftFoot": {"angle": -90, "offset": [20, -20]}}, code=1)
        leg = result["frames"][0]["left"]
        self.assertAlmostEqual(leg["shin_drift_px"], 0)
        self.assertAlmostEqual(leg["ankle_deg"], 0)
        self.assertGreater(leg["ankle_drift_px"], 28)
        self.assertTrue(any("ankle_drift_px" in e for e in result["errors"]))

    def test_separate_boot_is_measured_in_foot_space(self):
        pose = {"leftHip": {"angle": 35}, "leftBoot": {"angle": 2, "offset": [0, 1]}}
        result = self.check(pose, code=1, separate=True)
        self.assertTrue(any("boot_drift_px" in e for e in result["errors"]))
        self.assertTrue(any("boot_drift_deg" in e for e in result["errors"]))
        self.check(pose, "--length-px", "1", "--boot-deg", "2", separate=True)

    def test_cuff_override_detects_bad_rest_and_drift(self):
        result = self.check({}, "--left-cuff", "9", "1", code=1)
        self.assertTrue(any("rest left" in e for e in result["errors"]))
        result = self.check({"leftFoot": {"angle": 30}}, "--ankle-deg", "35",
                            "--left-cuff", "5", "1", code=1)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("cuff_drift_px", result["errors"][0])

    def test_unmarked_cuffs_are_not_reported_as_aligned(self):
        result = self.check({}, marked=False)
        self.assertEqual(len(result["warnings"]), 2)
        self.assertIsNone(result["frames"][0]["right"]["cuff_offset_px"])
        self.assertIn("inside the boot PNG", self.check({}, "--right-cuff", "20", "1", code=2))


if __name__ == "__main__":
    unittest.main()
