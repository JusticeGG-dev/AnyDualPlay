# SPDX-License-Identifier: Apache-2.0
"""Check required foundation files and relative Markdown link destinations."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["README.md", "ROADMAP.md", "CONTRIBUTING.md", "SECURITY.md",
            "GOVERNANCE.md", "CODE_OF_CONDUCT.md", "THIRD_PARTY_NOTICES.md",
            "AGENTS.md", "LICENSE", ".github/workflows/ci.yml",
            ".github/PULL_REQUEST_TEMPLATE.md", "core/README.md",
            "research/README.md", "experiments/README.md", "benchmarks/README.md"]
REQUIRED += [f"platforms/{p}/README.md" for p in
             ("linux", "windows", "macos", "steamos", "ps4", "ps5", "xbox")]
REQUIRED += [f"clients/{p}/README.md" for p in ("desktop", "mobile", "tv")]

def main():
    errors = []
    for name in REQUIRED:
        path = ROOT / name
        if not path.is_file() or not path.read_text().strip():
            errors.append("Missing or empty: " + name)
    for path in ROOT.rglob("*.md"):
        if ".git" in path.parts:
            continue
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text()):
            parsed = urlsplit(target)
            if parsed.scheme or target.startswith("#"):
                continue
            dest = (path.parent / unquote(parsed.path)).resolve()
            if not dest.is_relative_to(ROOT) or not dest.exists():
                errors.append(f"Broken relative link in {path.relative_to(ROOT)}: {target}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Repository checks passed: {len(REQUIRED)} required files and local Markdown links")

if __name__ == "__main__":
    main()
