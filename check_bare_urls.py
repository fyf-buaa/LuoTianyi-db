"""Count exact bilibili homepage citations; this does not verify sources."""
from __future__ import annotations
import argparse
import importlib.util
import json
from pathlib import Path
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parent

def is_bare_bilibili(url: str) -> bool:
    parsed = urlsplit(url)
    return parsed.hostname in {"bilibili.com", "www.bilibili.com"} and parsed.path in {"", "/"}

def count_bare_urls(directory: Path) -> dict:
    spec = importlib.util.spec_from_file_location("inventory", ROOT / "bin" / "inventory.py")
    scanner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scanner)
    findings = []
    files = sorted(directory.glob("*.md"))
    for path in files:
        urls = [url for url in scanner.find_source_urls(path.read_text(encoding="utf-8-sig")) if is_bare_bilibili(url)]
        if urls:
            findings.append({"file": path.as_posix(), "urls": urls})
    return {"scope": directory.as_posix(), "files_scanned": len(files),
            "bare_homepage_citations": sum(len(row["urls"]) for row in findings),
            "files_with_bare_homepages": len(findings), "findings": findings,
            "meaning": "Exact homepage citations in source sections; no external factual verification."}

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=ROOT / "music")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error(f"Not a directory: {args.directory}")
    result = count_bare_urls(args.directory)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else
          f"{result['bare_homepage_citations']} exact bilibili homepage citations in "
          f"{result['files_with_bare_homepages']}/{result['files_scanned']} files")

if __name__ == "__main__":
    main()
