"""Keep the installable character skill independent of the repository gallery."""

import filecmp
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "sd-character-art"


class SkillPackage(unittest.TestCase):
    def test_local_links_resolve_inside_skill(self):
        for doc in SKILL.rglob("*.md"):
            for href in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                url = urlsplit(href)
                if url.scheme or url.netloc or not url.path:
                    continue
                with self.subTest(doc=doc.name, href=href):
                    target = (doc.parent / unquote(url.path)).resolve()
                    self.assertTrue(target.is_relative_to(SKILL))
                    self.assertTrue(target.is_file())

    def test_gallery_stays_outside_skill(self):
        # Derive names from the gallery instead of recording character names here.
        gallery = list((ROOT / "examples").glob("*/README.md"))
        self.assertTrue(gallery)
        files = [path for path in SKILL.rglob("*") if path.is_file()]
        for readme in gallery:
            title = readme.read_text(encoding="utf-8").splitlines()[0]
            name = title.removeprefix("# ").split(" · ")[0].strip()
            self.assertTrue(name)
            for path in files:
                with self.subTest(path=path.relative_to(SKILL)):
                    self.assertNotIn(readme.parent.name, path.relative_to(SKILL).parts)
                    if path.suffix in {".md", ".yaml", ".py", ".txt"}:
                        content = path.read_text(encoding="utf-8")
                        self.assertNotIn(name, content)
                        self.assertNotIn("/" + readme.parent.name + "/", content)
            for asset in readme.parent.rglob("*"):
                if not asset.is_file() or asset == readme:
                    continue
                for path in files:
                    if asset.suffix.lower() == path.suffix.lower():
                        self.assertFalse(filecmp.cmp(asset, path, shallow=False), path)
