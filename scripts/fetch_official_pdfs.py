#!/usr/bin/env python3
"""Download and cache all official ESG Basic Exam PDFs + reference docs.

Covers 10 official exam sessions (800 questions) across SFI, TABF, and TII,
plus SFI's 115-edition textbook TOC and TII's 116-1 exam brochure.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import ssl
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "raw" / "pdfs"
MANIFEST_PATH = ROOT / "raw" / "manifest.json"

PAPERS = [
    {
        "pid": "esg-115-6",
        "title": "115年第6次永續發展基礎能力測驗（證基會）",
        "shortTitle": "115-6（證基會）",
        "org": "SFI",
        "orgName": "證基會",
        "examDate": "2026-12-06",
        "edition": "115-new",
        "revisedNote": None,
        "qUrl": "https://examweb.sfi.org.tw/Download/01/81.pdf",
        "aUrl": "https://examweb.sfi.org.tw/Download/01/81a.pdf",
        "optionStyle": "ABCD",
    },
    {
        "pid": "esg-115-5",
        "title": "115年第5次永續發展基礎能力測驗（金研院）",
        "shortTitle": "115-5（金研院）",
        "org": "TABF",
        "orgName": "金研院",
        "examDate": "2026-10-17",
        "edition": "115-new",
        "revisedNote": None,
        "qUrl": "https://service.tabf.org.tw/BEExam/Doc/ExamHistoryEdit/695012-1.pdf",
        "aUrl": "https://service.tabf.org.tw/BEExam/Doc/ExamHistoryEdit/695012-2.pdf",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-115-4",
        "title": "115年第4次永續發展基礎能力測驗（證基會）",
        "shortTitle": "115-4（證基會）",
        "org": "SFI",
        "orgName": "證基會",
        "examDate": "2026-08-02",
        "edition": "115-new",
        "revisedNote": None,
        "qUrl": "https://examweb.sfi.org.tw/Download/02/81.pdf",
        "aUrl": "https://examweb.sfi.org.tw/Download/02/81a.pdf",
        "optionStyle": "ABCD",
    },
    {
        "pid": "esg-115-3",
        "title": "115年第3次永續發展基礎能力測驗（保發中心 115/06/06）",
        "shortTitle": "115-3（保發）",
        "org": "TII",
        "orgName": "保發中心",
        "examDate": "2026-06-06",
        "edition": "115-new",
        "revisedNote": None,
        "qUrl": "https://edu.tii.org.tw/exam/users/message_download/672",
        "aUrl": "https://edu.tii.org.tw/exam/users/message_download/673",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-115-2",
        "title": "115年第2次永續發展基礎能力測驗（金研院）",
        "shortTitle": "115-2（金研院）",
        "org": "TABF",
        "orgName": "金研院",
        "examDate": "2026-03-15",
        "edition": "pre-115",
        "revisedNote": None,
        "qUrl": "https://service.tabf.org.tw/BEExam/Doc/ExamHistoryEdit/666084-1.pdf",
        "aUrl": "https://service.tabf.org.tw/BEExam/Doc/ExamHistoryEdit/666084-2.pdf",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-115-1",
        "title": "115年第1次永續發展基礎能力測驗（保發中心 115/01/24）",
        "shortTitle": "115-1（保發）",
        "org": "TII",
        "orgName": "保發中心",
        "examDate": "2026-01-24",
        "edition": "pre-115",
        "revisedNote": None,
        "qUrl": "https://edu.tii.org.tw/exam/users/message_download/666",
        "aUrl": "https://edu.tii.org.tw/exam/users/message_download/667",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-114-06",
        "title": "114年6月7日永續發展基礎能力測驗（保發中心）",
        "shortTitle": "114-0607（保發）",
        "org": "TII",
        "orgName": "保發中心",
        "examDate": "2025-06-07",
        "edition": "pre-115",
        "revisedNote": None,
        "qUrl": "https://edu.tii.org.tw/exam/users/message_download/653",
        "aUrl": "https://edu.tii.org.tw/exam/users/message_download/658",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-114-02",
        "title": "114年2月22日永續發展基礎能力測驗（保發中心）",
        "shortTitle": "114-0222（保發）",
        "org": "TII",
        "orgName": "保發中心",
        "examDate": "2025-02-22",
        "edition": "pre-115",
        "revisedNote": "114.3.13 官方修正解答",
        "qUrl": "https://edu.tii.org.tw/exam/users/message_download/659",
        "aUrl": "https://edu.tii.org.tw/exam/users/message_download/660",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-113-08",
        "title": "113年8月17日永續發展基礎能力測驗（保發中心）",
        "shortTitle": "113-0817（保發）",
        "org": "TII",
        "orgName": "保發中心",
        "examDate": "2024-08-17",
        "edition": "pre-115",
        "revisedNote": "113.9.2 官方修正解答",
        "qUrl": "https://edu.tii.org.tw/exam/users/message_download/649",
        "aUrl": "https://edu.tii.org.tw/exam/users/message_download/650",
        "optionStyle": "1234",
    },
    {
        "pid": "esg-113-06",
        "title": "113年6月22日永續發展基礎能力測驗（保發中心）",
        "shortTitle": "113-0622（保發）",
        "org": "TII",
        "orgName": "保發中心",
        "examDate": "2024-06-22",
        "edition": "pre-115",
        "revisedNote": "113.7.8 官方修正解答",
        "qUrl": "https://edu.tii.org.tw/exam/users/message_download/647",
        "aUrl": "https://edu.tii.org.tw/exam/users/message_download/648",
        "optionStyle": "1234",
    },
]

REFS = [
    {
        "file": "ref_sfi_115_toc.pdf",
        "title": "證基會 115 年版《永續發展相關規範與實務》改版序與目錄",
        "url": "https://eduweb.sfi.org.tw/download/resh_ftp/content/02-448-115.pdf",
    },
    {
        "file": "ref_tii_116_brochure.pdf",
        "title": "保發中心 116 年度第 1 次永續發展基礎能力測驗應試簡章（含全年日程）",
        "url": "https://edu.tii.org.tw/exam/users/message_download/657",
    },
]


def is_valid_pdf(path: pathlib.Path) -> bool:
    return path.exists() and path.stat().st_size > 1024 and path.read_bytes()[:5] == b"%PDF-"


def download(url: str, dest: pathlib.Path, force: bool = False) -> tuple[bool, str]:
    if not force and is_valid_pdf(dest):
        return False, f"cached ({dest.stat().st_size:,} B)"

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X)"})
    data = None
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = r.read()
    except ssl.SSLError:
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
            data = r.read()
    except urllib.error.URLError as exc:
        if "CERTIFICATE" in str(exc).upper() or "SSL" in str(exc).upper():
            ctx = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
                data = r.read()
        else:
            raise

    if not data or not data.startswith(b"%PDF-"):
        raise RuntimeError(f"Downloaded content is not a valid PDF: {url} (got {data[:24]!r})")
    dest.write_bytes(data)
    return True, f"downloaded ({len(data):,} B)"


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch official ESG Basic Exam PDFs")
    parser.add_argument("--force", action="store_true", help="Re-download even if cached")
    args = parser.parse_args()

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    failures = 0

    for p in PAPERS:
        q_dest = PDF_DIR / f"{p['pid']}_q.pdf"
        a_dest = PDF_DIR / f"{p['pid']}_a.pdf"
        p["qFile"] = q_dest.name
        p["aFile"] = a_dest.name
        for label, url, dest in (("Q", p["qUrl"], q_dest), ("A", p["aUrl"], a_dest)):
            try:
                _, status = download(url, dest, args.force)
                print(f"[OK] {p['pid']} {label}: {status}")
            except Exception as exc:
                failures += 1
                print(f"[ERR] {p['pid']} {label}: {exc}", file=sys.stderr)

    for ref in REFS:
        dest = PDF_DIR / ref["file"]
        try:
            _, status = download(ref["url"], dest, args.force)
            print(f"[OK] {ref['file']}: {status}")
        except Exception as exc:
            failures += 1
            print(f"[ERR] {ref['file']}: {exc}", file=sys.stderr)

    MANIFEST_PATH.write_text(
        json.dumps({"papers": PAPERS, "refs": REFS}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Manifest saved: {MANIFEST_PATH}")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
