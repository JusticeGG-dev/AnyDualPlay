# SPDX-License-Identifier: Apache-2.0
"""Check required foundation files and relative Markdown link destinations."""
import hashlib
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

REQUIRED += ["docs/phase-7a/acceptance-matrix.md", "docs/phase-7a/authorization.json",
             "docs/phase-7a/hardware-protocol.md", "docs/phase-7a/linux-lab.md",
             "docs/phase-7a/report.md", "docs/phase-7a/result-template.json"]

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
    for manifest in (ROOT / 'experiments/evidence').glob('*/SHA256SUMS'):
        for entry in manifest.read_text().splitlines():
            expected, relative = entry.split(maxsplit=1)
            evidence = (manifest.parent / relative).resolve()
            if (not evidence.is_relative_to(manifest.parent) or not evidence.is_file()
                    or hashlib.sha256(evidence.read_bytes()).hexdigest() != expected):
                errors.append(f'Invalid evidence checksum: {manifest.relative_to(ROOT)} ({relative})')
    matrix = ROOT / 'docs/phase-7a/acceptance-matrix.md'
    if matrix.is_file():
        missions = re.findall(r'^\| (M[0-9]{3}) — ', matrix.read_text(), re.MULTILINE)
        if missions != [f'M{number:03}' for number in range(1, 52)]:
            errors.append('The consolidated matrix must list M001–M051 once, in order.')
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Repository checks passed: {len(REQUIRED)} required files and local Markdown links")

if __name__ == "__main__":
    main()
