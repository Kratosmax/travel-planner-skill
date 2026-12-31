from pathlib import Path
import re
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "travel-planner"
REQUIRED = [
    ROOT / "README.md",
    SKILL / "SKILL.md",
    SKILL / "references" / "decisions.md",
    SKILL / "references" / "templates.md",
    ROOT / "tests" / "scenarios.md",
]
LINK = re.compile(r"!?\[[^\]\n]+\]\(([^)\n]+)\)")
PRIVATE = re.compile(
    r"(?i)(?:[a-z]:[\\/](?:users|[0-9][^\\/\n]*)[\\/]|/Users/[^/\s]+/|"
    r"127\.0\.0\.1:\d+|localhost:\d+|/plan/journey/\d{6,}|"
    r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"-----BEGIN .{0,30}PRIVATE KEY-----|\b[1-9]\d{16}[0-9Xx]\b)"
)

def check():
    for path in REQUIRED:
        assert path.is_file(), f"Missing required file: {path.relative_to(ROOT)}"
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\n"), "SKILL.md needs UTF-8 without BOM and a leading frontmatter fence"
    _, metadata, _ = text.split("---\n", 2)
    assert re.search(r"^name: travel-planner$", metadata, re.M), "Skill and directory names must match"
    description = re.search(r'^description: "(.+)"$', metadata, re.M)
    assert description and 0 < len(description.group(1)) <= 1024, "Missing or overlong description"
    for source in ROOT.rglob("*.md"):
        body = source.read_text(encoding="utf-8")
        assert not PRIVATE.search(body), f"Possible private data in {source.relative_to(ROOT)}"
        for href in LINK.findall(body):
            if href.startswith(("https://", "http://", "mailto:", "#")):
                continue
            target = (source.parent / unquote(href.split("#", 1)[0])).resolve()
            assert target.is_relative_to(ROOT), f"Link escapes repository: {href}"
            assert target.exists(), f"Broken link in {source.relative_to(ROOT)}: {href}"
    if len(sys.argv) == 2:
        installed = Path(sys.argv[1]).expanduser().resolve()
        expected = {p.relative_to(SKILL): p.read_bytes() for p in SKILL.rglob("*") if p.is_file()}
        actual = {p.relative_to(installed): p.read_bytes() for p in installed.rglob("*") if p.is_file()}
        assert actual == expected, "Installed skill differs from the repository copy"
        print("Installed copy matches source byte for byte.")
    print("Verified frontmatter, required files, relative links, and private-data guardrails.")

if __name__ == "__main__":
    check()
