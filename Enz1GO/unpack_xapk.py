
from __future__ import annotations

import argparse
import json
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract an XAPK and its split APK archives.")
    parser.add_argument(
        "xapk",
        nargs="?",
        type=Path,
        default=ROOT / "com.sandboxol.blockymods_5821.xapk",
        help="Input XAPK (default: ./com.sandboxol.blockymods_5821.xapk)",
    )
    parser.add_argument("--out", type=Path, default=ROOT / "unpacked", help="Output directory")
    args = parser.parse_args()
    xapk = args.xapk.resolve()
    out = args.out.resolve()
    apk_dir = out / "apks"
    contents_dir = out / "apk_contents"

    if not xapk.is_file():
        parser.error(f"XAPK not found: {xapk}")

    apk_dir.mkdir(parents=True, exist_ok=True)
    contents_dir.mkdir(parents=True, exist_ok=True)

    with ZipFile(xapk) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit(f"Corrupt member in XAPK: {bad}")
        archive.extractall(apk_dir)

    reports = []
    for apk in sorted(apk_dir.glob("*.apk")):
        dest = contents_dir / apk.stem
        dest.mkdir(parents=True, exist_ok=True)
        with ZipFile(apk) as archive:
            bad = archive.testzip()
            if bad:
                reports.append({"apk": apk.name, "error": f"Corrupt member: {bad}"})
                continue
            archive.extractall(dest)
            members = archive.infolist()
            reports.append({
                "apk": apk.name,
                "unpacked_to": str(dest.relative_to(out)),
                "file_count": len(members),
                "total_uncompressed_bytes": sum(item.file_size for item in members),
                "top_level": sorted({item.filename.split("/")[0] for item in members if item.filename}),
            })

    report = {
        "source": xapk.name,
        "xapk_extracted_to": str(apk_dir.relative_to(out)),
        "apk_contents_root": str(contents_dir.relative_to(out)),
        "apk_packages": reports,
        "note": "APK files are ZIP archives. Each split/base APK was also expanded into its own folder.",
    }
    (out / "EXTRACTION_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())