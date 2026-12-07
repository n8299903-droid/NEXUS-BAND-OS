#!/usr/bin/env python3
"""Read-only inspector for candidate Redmi Smart Band 2 watch-face packages.

This tool does not connect to a band, modify files, decrypt content, or flash firmware.
It only reports basic container signatures, hashes, printable strings and ZIP entries.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import zipfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def printable_strings(data: bytes, minimum: int = 5, limit: int = 80) -> list[str]:
    pattern = rb"[\x20-\x7e]{" + str(minimum).encode("ascii") + rb",}"
    found = re.findall(pattern, data)
    return [item.decode("ascii", errors="replace") for item in found[:limit]]


def signature(data: bytes) -> str:
    if data.startswith(b"PK\x03\x04"):
        return "ZIP archive"
    if data.startswith(b"\x1f\x8b"):
        return "GZIP stream"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG image"
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG image"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return "GIF image"
    if data.startswith(b"BM"):
        return "BMP image"
    if data.startswith(b"\x7fELF"):
        return "ELF executable"
    if len(data) >= 262 and data[257:262] == b"ustar":
        return "TAR archive"
    return "Unknown / proprietary container"


def inspect(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(path)
    data = path.read_bytes()
    result = {
        "file": path.name,
        "size_bytes": len(data),
        "sha256": sha256_file(path),
        "signature": signature(data[:512]),
        "first_32_bytes_hex": data[:32].hex(" "),
        "printable_strings": printable_strings(data),
    }
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            result["zip_entries"] = [
                {
                    "name": item.filename,
                    "size_bytes": item.file_size,
                    "compressed_bytes": item.compress_size,
                    "crc32": f"{item.CRC:08x}",
                }
                for item in archive.infolist()[:300]
            ]
            result["zip_entry_count"] = len(archive.infolist())
    if len(data) >= 8:
        result["little_endian_u32_at_offsets"] = {
            str(offset): struct.unpack_from("<I", data, offset)[0]
            for offset in (0, 4)
            if len(data) >= offset + 4
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect a candidate watch-face package without modifying it."
    )
    parser.add_argument("file", type=Path, help="Path to a candidate .bin/.face/.zip file")
    args = parser.parse_args()
    try:
        report = inspect(args.file)
    except (OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
