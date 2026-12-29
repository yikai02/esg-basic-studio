#!/usr/bin/env python3
"""Parse, classify, deduplicate, audit, and build the ESG Basic Exam bank JSON.

Inputs:
  - raw/manifest.json + raw/pdfs/*.txt (extracted via scripts/extract_pdfs.swift)
  - raw/extra_papers/*.json (optional user-imported Yamol/archive papers)
  - raw/explanations/*.json (optional authored Traditional Chinese explanations)

Outputs:
  - public/data/bank.cleaned.json
  - public/data/audit_report.json
  - raw/canonical_for_explanations.json (helper list for authoring explanations)
"""

from __future__ import annotations

import argparse
import collections
import datetime
import difflib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw"
PDF_DIR = RAW_DIR / "pdfs"
MANIFEST_PATH = RAW_DIR / "manifest.json"
EXTRA_DIR = RAW_DIR / "extra_papers"
EXPL_DIR = RAW_DIR / "explanations"
OUT_BANK = ROOT / "public" / "data" / "bank.cleaned.json"
OUT_AUDIT = ROOT / "public" / "data" / "audit_report.json"
OUT_CANON = RAW_DIR / "canonical_for_explanations.json"

DIGIT_TO_LETTER = {"1": "A", "2": "B", "3": "C", "4": "D"}
LETTERS = ["A", "B", "C", "D"]

DOMAIN_NAMES = {
    "C1": "永續基本概念",
    "C2": "永續資訊揭露",
    "C3": "永續風險管理與治理",
    "C4": "永續金融",
}

SECTIONS = {
    "C101": ("C1", "永續介紹"),
    "C102": ("C1", "永續發展目標"),
    "C103": ("C1", "國內永續發展政策"),
    "C104": ("C1", "國際永續發展政策"),
    "C201": ("C2", "國際永續資訊公開規範"),
    "C202": ("C2", "國內永續資訊公開規範"),
    "C203": ("C2", "第三方確信"),
    "C301": ("C3", "整體ESG風險概述"),
    "C302": ("C3", "環境風險"),
    "C303": ("C3", "社會風險"),
    "C304": ("C3", "治理風險"),
    "C401": ("C4", "永續評比與永續指數"),
    "C402": ("C4", "永續投資"),
    "C403": ("C4", "永續籌資"),
    "C404": ("C4", "永續授信"),
    "C405": ("C4", "永續保險"),
    "C406": ("C4", "漂綠問題與案例"),
}


def to_halfwidth(s: str) -> str:
    """Convert full-width ASCII alphanumerics/spaces/parens used in numbering, while keeping CJK punctuation."""
    out = []
    for ch in s:
        code = ord(ch)
        if 0xFF10 <= code <= 0xFF19 or 0xFF21 <= code <= 0xFF3A or 0xFF41 <= code <= 0xFF5A:
            out.append(chr(code - 0xFEE0))
        elif ch in ("．", "（", "）"):
            out.append({ "．": ".", "（": "(", "）": ")" }[ch])
        elif code == 0x3000:
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def clean_whitespace(s: str) -> str:
    s = to_halfwidth(s)
    s = s.replace("\r", "").replace("\u00a0", " ").replace("\ufeff", "")
    # Remove spurious spaces between two CJK characters caused by PDF line wrapping
    s = re.sub(r"(?<=[\u4e00-\u9fff，、。；：？！（）「」『』])\s+(?=[\u4e00-\u9fff，、。；：？！（）「」『』])", "", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def normalize_for_dedup(s: str) -> str:
    s = to_halfwidth(s).lower()
    s = re.sub(r"[\s\.,;:!?、，。；：！？（）()「」『』《》\"'\-–—_/\\·•▪]+", "", s)
    return s


def ensure_txt_extracted() -> None:
    txts = list(PDF_DIR.glob("*_q.txt"))
    if len(txts) < 10:
        swift_script = ROOT / "scripts" / "extract_pdfs.swift"
        subprocess.run(["swift", str(swift_script), str(PDF_DIR)], check=True)


def parse_answer_token(raw: str) -> tuple[str, list[str], str | None]:
    """Return (primaryAnswer, validAnswersList, revisionNoteOrNone)."""
    t = to_halfwidth(raw).strip()
    t = re.sub(r"\s+", "", t)
    # Normalize digits to letters inside token
    if t in DIGIT_TO_LETTER:
        L = DIGIT_TO_LETTER[t]
        return L, [L], None
    if t in LETTERS:
        return t, [t], None
    # Bonus / all-accepted
    if any(k in t for k in ("一律給分", "均給分", "送分", "全部給分")) and not re.search(r"[1-4A-D]", t):
        return "A", LETTERS.copy(), f"官方公告：{raw.strip()}"
    # Multi-valid answers e.g. "2或3" / "答1或3均給分" / "A,B"
    found = []
    for m in re.findall(r"[1-4A-D]", t):
        L = DIGIT_TO_LETTER.get(m, m)
        if L not in found:
            found.append(L)
    if len(found) >= 2:
        found.sort()
        return found[0], found, f"官方公告多解/修正：{raw.strip()}"
    if len(found) == 1:
        return found[0], found, None
    raise ValueError(f"Unrecognized answer token: {raw!r}")


def parse_answers(org: str, text: str) -> tuple[dict[int, tuple[str, list[str], str | None]], str | None]:
    text = to_halfwidth(text)
    note_match = re.search(r"備註[：:]\s*(.+)", text)
    sheet_note = note_match.group(1).strip() if note_match else None
    answers: dict[int, tuple[str, list[str], str | None]] = {}

    if org == "TII":
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        i = 0
        while i < len(lines):
            if lines[i].startswith("題號"):
                nums = [int(x) for x in re.findall(r"\d+", lines[i])]
                if i + 1 < len(lines) and lines[i + 1].startswith("標準答案"):
                    ans_body = re.sub(r"^標準答案\s*", "", lines[i + 1]).strip()
                    if ans_body and nums and max(nums) <= 80:
                        tokens = re.findall(r"\d或\d|[1-4A-D](?:[,、/][1-4A-D])*|一律給分|送分", ans_body)
                        if len(tokens) == len(nums):
                            for n, tok in zip(nums, tokens):
                                answers[n] = parse_answer_token(tok)
                        else:
                            raise ValueError(f"TII answer row mismatch: nums={nums} vs tokens={tokens} (raw={ans_body!r})")
                i += 2
            else:
                i += 1
    elif org == "TABF":
        for ln in text.splitlines():
            s = ln.strip()
            m = re.match(r"^(\d{1,2})\s+(.+)$", s)
            if not m:
                continue
            n = int(m.group(1))
            if not (1 <= n <= 80):
                continue
            val = m.group(2).strip()
            if re.match(r"^([1-4A-D]|答?[1-4A-D]或[1-4A-D]均給分|[1-4A-D]或[1-4A-D]|一律給分|送分)", val):
                answers[n] = parse_answer_token(val)
    elif org == "SFI":
        for m in re.finditer(r"\b(\d{1,2})\s+([A-D1-4](?:[,、/或][A-D1-4])*)\b", text):
            n = int(m.group(1))
            if 1 <= n <= 80 and n not in answers:
                answers[n] = parse_answer_token(m.group(2))
    else:
        raise ValueError(f"Unknown org: {org}")

    missing = [n for n in range(1, 81) if n not in answers]
    if missing:
        raise ValueError(f"{org} missing answers for: {missing}")
    return answers, sheet_note


NOISE_LINE_PATTERNS = [
    r"^<<<PAGE .*>>>$",
    r"^【請接續.*】$",
    r"^第\s*\d+\s*頁.*共\s*\d+\s*頁.*$",
    r"^背面尚有試題.*$",
    r"^※\s*注意.*$",
    r"^注意[：:].*$",
    r"^[①②③④].*答案卡.*$",
    r"^本試卷.*共\s*80\s*題.*$",
    r"^測驗為單一選擇題.*$",
    r"^科目[：:].*$",
    r"^請填應試號碼.*$",
    r"^入場通知書編號.*$",
    r"^准考證號碼.*$",
    r"^(財團法人)?(保險事業發展中心|台灣金融研訓院|中華民國證券暨期貨市場發展基金會)辦理.*$",
    r"^\d+\s*年\s*第\s*\d+\s*次永續發展基礎能力測驗.*$",
    r"^永續發展基礎能力測驗試題$",
    r"^_{3,}$",
    r"^永續發展基礎能力測驗\s*准考證.*$",
    r"^[單選擇題]*\s*本試卷.*$",
    r"^本試卷.*$",
    r"^答案卡.*$",
    r"^題不予計分。?$",
    r"^請選出最適當答案.*$",
    r"^本試題為單選選擇題.*$",
]


def strip_noise(text: str) -> str:
    text = to_halfwidth(text).replace("\r", "")
    kept = []
    skip_header_until_q1 = True
    for raw_ln in text.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if skip_header_until_q1:
            if re.match(r"^1\.\s*\S", ln):
                skip_header_until_q1 = False
            else:
                continue
        if any(re.search(pat, ln) for pat in NOISE_LINE_PATTERNS):
            continue
        # Remove inline trailing noise like page markers glued to line
        ln = re.sub(r"【請接續[^】]*】", "", ln).strip()
        if ln:
            kept.append(ln)
    return "\n".join(kept)


def split_questions_sequential(cleaned: str) -> dict[int, str]:
    """Split text sequentially by exact expected question numbers 1..80."""
    # Find positions of `1.`, `2.`, ..., `80.` occurring at line start in strict order
    lines = cleaned.splitlines()
    blocks: dict[int, list[str]] = {}
    cur_n = 0
    for ln in lines:
        expected = cur_n + 1
        if expected <= 80:
            m = re.match(rf"^{expected}\.\s*(.*)$", ln)
            if m:
                cur_n = expected
                blocks[cur_n] = [m.group(1)] if m.group(1) else []
                continue
        # Also tolerate PDFKit putting `1.foo` after a newline with a leading space (already stripped)
        if cur_n >= 1:
            blocks[cur_n].append(ln)
    return {n: "\n".join(v).strip() for n, v in blocks.items()}


def parse_stem_and_options(block: str, style: str, pid: str, n: int) -> tuple[str, list[str]]:
    """Extract stem + exactly 4 options for either (1)(2)(3)(4) or (A)(B)(C)(D)."""
    markers = ["(1)", "(2)", "(3)", "(4)"] if style == "1234" else ["(A)", "(B)", "(C)", "(D)"]
    # Join lines preserving single space where ASCII borders ASCII
    joined = re.sub(r"\n+", "\n", block.strip())

    # Search from the end for the LAST valid ascending sequence (1)..(4) or (A)..(D)
    # so any `(1)` cited inside the question stem prose is never mistaken for option 1.
    def find_markers_backwards(s: str) -> list[int] | None:
        m4_positions = [m.start() for m in re.finditer(re.escape(markers[3]), s)]
        for p4 in reversed(m4_positions):
            p3_list = [m.start() for m in re.finditer(re.escape(markers[2]), s[:p4])]
            for p3 in reversed(p3_list):
                p2_list = [m.start() for m in re.finditer(re.escape(markers[1]), s[:p3])]
                for p2 in reversed(p2_list):
                    p1_list = [m.start() for m in re.finditer(re.escape(markers[0]), s[:p2])]
                    if p1_list:
                        # Prefer the last p1 before p2 (tightest valid option block)
                        p1 = p1_list[-1]
                        # Sanity check: stem before p1 must not be empty, and option texts non-empty
                        if p1 >= 6:
                            return [p1, p2, p3, p4]
        return None

    pos = find_markers_backwards(joined)
    if not pos:
        raise ValueError(f"{pid} Q{n}: could not find {markers} in: {joined[:200]!r}")

    p1, p2, p3, p4 = pos
    stem = clean_whitespace(joined[:p1].replace("\n", ""))
    # Keep clean spacing around English/digits inside wrapped lines
    stem = _reflow_lines(joined[:p1])
    opts = [
        _reflow_lines(joined[p1 + len(markers[0]) : p2]),
        _reflow_lines(joined[p2 + len(markers[1]) : p3]),
        _reflow_lines(joined[p3 + len(markers[2]) : p4]),
        _reflow_lines(joined[p4 + len(markers[3]) :]),
    ]
    if not stem or any(not o for o in opts):
        raise ValueError(f"{pid} Q{n}: empty stem or option -> stem={stem!r}, opts={opts!r}")
    return stem, opts


def _reflow_lines(chunk: str) -> str:
    lines = [to_halfwidth(x).strip() for x in chunk.splitlines() if x.strip()]
    if not lines:
        return ""
    out = lines[0]
    for nxt in lines[1:]:
        prev_ch = out[-1]
        next_ch = nxt[0]
        if prev_ch.isascii() and next_ch.isascii() and prev_ch not in "(-/" and next_ch not in ")-/,.:;":
            out += " " + nxt
        elif (prev_ch.isascii() and prev_ch.isalnum() and "\u4e00" <= next_ch <= "\u9fff"):
            out += " " + nxt
        else:
            out += nxt
    out = re.sub(r"[ \t]+", " ", out).strip()
    return out


# Deterministic 17-section rule classifier (priority ordered so specific rules win).
# Uses (?<![A-Za-z0-9])...(?![A-Za-z0-9]) instead of \b because Python treats CJK as \w.
CLASSIFY_RULES: list[tuple[str, str]] = [
    # C406 Greenwashing
    ("C406", r"漂綠|防漂綠|greenwash|漂藍|漂棕|永續標籤.{0,4}誇大|誇大不實"),
    # C405 Sustainable Insurance
    ("C405", r"永續保險|綠色保險|保險業氣候相關風險財務揭露指引|保險業.{0,8}氣候|節能保險|再生能源保險|(?<![A-Za-z0-9])PSI(?![A-Za-z0-9])|參數型保險|天氣指數|巨災保險|電動車保險|離岸風電保險|保險商品|承保|保單|理賠|再保險"),
    # C403 Sustainable Bonds & Capital Raising
    ("C403", r"綠色債券|社會責任債券|可持續發展債券|永續發展債券|可持續發展連結債券|轉型債券|氣候債券標準|氣候債券分類標準|(?<![A-Za-z0-9])(SLB|ICMA|CBI)(?![A-Za-z0-9])|永續債券|櫃買中心.{0,12}債券|債券原則|募集資金.{0,8}債|綠色籌資|永續籌資|本息支付條件"),
    # C404 Sustainable Lending / Credit / Taxonomy-aligned financing
    ("C404", r"赤道原則|責任銀行原則|(?<![A-Za-z0-9])(PRB|SLL|PCAF)(?![A-Za-z0-9])|永續授信|綠色授信|轉型授信|綠色貸款|社會責任貸款|永續連結貸款|永續績效連結貸款|SPTs?|核貸|授信審查|投融資組合|融資.{0,6}環境|專案融資|永續經濟活動認定參考指引|臺灣永續經濟活動之認定方法|永續經濟活動.{0,8}認定|轉型金融"),
    # C402 Sustainable Investment & Funds
    ("C402", r"責任投資原則|(?<![A-Za-z0-9])(PRI|SFDR|PAI)(?![A-Za-z0-9])|Article\s*[689]|主要不利影響|ESG\s*基金|永續基金|證券投資信託事業氣候變遷資訊揭露指引|ESG.{0,8}(主題|投資方法|證券投資信託基金)|金融市場參與者.{0,12}(ESG|永續)|主題式投資|影響力投資|負面篩選|排除法|正面篩選|ESG\s*整合|盡職治理守則|股東行動|議合|stewardship|永續投資|綠色投資|責任投資|投信投顧.{0,8}ESG"),
    # C401 ESG Ratings & Indices
    ("C401", r"MSCI|DJSI|道瓊永續|FTSE4Good|Sustainalytics|永續評比|ESG\s*評比|ESG\s*評級|永續指數|臺灣永續指數|永續金融評鑑|公司治理評鑑|評級分歧"),
    # C203 Third-party Assurance & ISO verification standards
    ("C203", r"確信|查證|AA\s*1000|ISAE\s*3000|TWSAE\s*3000|有限確信|合理確信|第三方驗證|獨立驗證|ISO\s*14064|ISO\s*14067|ISO\s*14068|PAS\s*2060|查核意見"),
    # C202 Domestic Sustainability Disclosure Regulations
    ("C202", r"永續報告書作業辦法|公開發行公司年報應行記載事項準則|附表二之二之二|股東會年報應揭露事項|本國銀行氣候風險財務揭露指引|上市[（(]?上?櫃[)）]?公司永續發展路徑圖|永續報告書.{0,12}(編製|申報|揭露|時程|對象|上市|資本額)|年報.{0,8}(永續專章|氣候|揭露)|公開發行公司建立內部控制制度處理準則|ESG\s*數位平台|轉型計畫建議涵蓋事項|上市上櫃公司永續發展實務守則|金管會.{0,14}(揭露|永續資訊|永續報告書|內控)"),
    # C201 International Sustainability Disclosure Standards
    ("C201", r"(?<![A-Za-z0-9])(GRI|SASB|ISSB|CSRD|ESRS|TCFD|CDSB|IIRC|CDP)(?![A-Za-z0-9])|IFRS\s*S[12]|GHG\s*Protocol|生命週期評估|溫室氣體盤查|範疇[一二三123]|Scope\s*[123]|碳足跡|永續揭露準則|重大主題|整合性報導|綜合性報導"),
    # C102 SDGs & UN Sustainable Goals (placed BEFORE C303 so SDG 5 性別平等 stays in C102)
    ("C102", r"(?<![A-Za-z0-9])(SDGs?|MDGs?)(?![A-Za-z0-9])|17\s*項|永續發展目標|千禧年發展目標|聯合國全球盟約|Global\s*Compact|不遺漏任何人"),
    # C302 Environmental Risk & TNFD
    ("C302", r"(?<![A-Za-z0-9])(TNFD|LEAP|NGFS)(?![A-Za-z0-9])|生物多樣性|自然相關財務揭露|實體風險|轉型風險|急性風險|慢性風險|淹水|乾旱|海平面上升|颱風|熱浪|極端氣候|情境分析|環境風險|氣候風險|水資源風險|擱淺資產|3D\s*災害潛勢|調適策略|減緩策略|代表濃度途徑|(?<![A-Za-z0-9])RCP(?![A-Za-z0-9])|氣溫升高|高碳排產業"),
    # C303 Social Risk
    ("C303", r"超高齡化|人口死亡率|勞動生產力|人權|DEI|多元.{0,3}平等|共融|勞工|職安|職業安全|強迫勞動|童工|性別平等|供應鏈社會|普惠金融|公平待客|社會風險|資訊安全|個資|隱私"),
    # C304 Governance Risk & Internal Carbon Pricing
    ("C304", r"董事會|獨董|獨立董事|永續委員會|審計委員會|誠信經營|反貪腐|吹哨者|揭弊|薪酬.{0,8}ESG|治理風險|公司治理|代理問題|股權結構|內部碳定價|影子碳價|道德風險|裁罰"),
    # C301 Overall ESG Risk Overview
    ("C301", r"綠天鵝|系統性金融風險|三道防線|雙重重大性|財務重大性|衝擊重大性|重大性原則|ESG\s*風險|永續風險|內部控制|風險管理"),
    # C103 Taiwan Domestic Sustainability Policy
    ("C103", r"臺灣\s*2050|2050\s*淨零|十二項關鍵戰略|12\s*項關鍵戰略|四大轉型|兩大基礎|氣候變遷因應法|溫室氣體減量及管理法|碳費|自主減量計畫|碳權交易所|臺灣碳權|國家發展委員會|國發會|環境部|經濟部能源署|綠色及轉型金融行動方案|綠色金融行動方案|綠色證券認證|永續金融先行者聯盟|淨零推動工作平台|國家自定貢獻.*臺灣|電力市場|我國.{0,10}(淨零|碳費|減碳|綠能|再生能源|永續發展)"),
    # C104 International Policy, Treaties, EU, Carbon Market
    ("C104", r"UNFCCC|氣候變遷綱要公約|氣候變化綱要公約|(?<![A-Za-z0-9])COP\s*\d+|京都議定書|巴黎協定|格拉斯哥|利馬氣候|斯德哥爾摩宣言|(?<![A-Za-z0-9])(IPCC|CBAM)(?![A-Za-z0-9])|碳邊境|EU\s*ETS|歐盟排放交易|排放交易|碳交易|總量管制|免費配額|碳稅|碳關稅|碳定價|碳權|歐盟永續分類標準|歐盟提及各經濟活動|EU\s*Taxonomy|歐洲綠色政綱|European\s*Green\s*Deal|(?<![A-Za-z0-9])(SBTi|RE\s*100)(?![A-Za-z0-9])|100%\s*再生能源|淨零碳排|淨零排放|碳中和|碳抵換|碳洩漏|負碳排|共同但有區別|(?<![A-Za-z0-9])(CBDR|NDC)(?![A-Za-z0-9])|國家自定貢獻|締約國|聯合國"),
    # C101 Intro to Sustainability & ESG basics
    ("C101", r"布倫特蘭|我們共同的未來|三重底線|Triple\s*Bottom|利害關係人理論|Stakeholder|股東理論|ESG|CSR|企業社會責任|循環經濟|再生能源|太陽能|風力發電|地熱|生質能|氫能|儲能|智慧電網|能源轉型|永續發展定義|世代正義"),
]

COMPILED_CLASSIFY = [(code, re.compile(pat, re.I)) for code, pat in CLASSIFY_RULES]


def classify_question(stem: str, opts: list[str]) -> tuple[str, str]:
    # Weight stem higher than options
    for code, rx in COMPILED_CLASSIFY:
        if rx.search(stem):
            dom, name = SECTIONS[code]
            return dom, f"{code} {name}"
    joined = stem + " " + " ".join(opts)
    for code, rx in COMPILED_CLASSIFY:
        if rx.search(joined):
            dom, name = SECTIONS[code]
            return dom, f"{code} {name}"
    return "C1", f"C101 {SECTIONS['C101'][1]}"


def compute_tags(q: dict) -> list[str]:
    tags = []
    if q["edition"] == "115-new":
        tags.append("edition_115_new")
    text = q["q"] + " " + " ".join(q["o"])
    if re.search(r"我國|臺灣|台灣|金管會|環境部|國發會|證交所|櫃買中心|上市[（(]?上?櫃|氣候變遷因應法|碳費|綠色及轉型金融|綠色金融行動方案|實務守則", text):
        tags.append("taiwan_law")
    if re.search(r"IFRS|ISSB|GRI|SASB|TCFD|TNFD|CSRD|ESRS|SFDR|EU\s*Taxonomy|CBAM|EU\s*ETS|ISO\s*140|AA\s*1000|ISAE|ICMA|UNFCCC|巴黎協定|京都議定書|IPCC|NGFS|SBTi|RE\s*100", text, re.I):
        tags.append("intl_standard")
    if re.search(r"債券|授信|貸款|基金|保險|評比|評級|指數|投資|放款|融資|籌資|核貸|SLB|SLL|PRI|PRB|PSI", text, re.I):
        tags.append("finance_product")
    return tags


def compute_alerts(q: dict, rev_note: str | None) -> list[dict]:
    alerts = []
    text = q["q"] + " " + " ".join(q["o"])
    if rev_note:
        alerts.append({
            "code": "official_revised_answer",
            "title": "官方試題解答修正/多解公告",
            "detail": rev_note,
        })
    if q["edition"] == "pre-115":
        if re.search(r"綠色金融行動方案\s*3\.0", text):
            alerts.append({
                "code": "law_superseded",
                "title": "政策已升級為「綠色及轉型金融行動方案」",
                "detail": "金管會已於 113 年 10 月發布「綠色及轉型金融行動方案」，取代並整合原綠色金融行動方案 3.0；作答新制試題請留意最新名稱與六大推動面向。",
            })
        if re.search(r"永續經濟活動認定參考指引", text) and re.search(r"第一版|16\s*項|13\s*項|三項|符合.*不符合.*不適用", text):
            alerts.append({
                "code": "law_superseded",
                "title": "參考指引已更新為「第二版」（新增支持型活動與 4 級判定）",
                "detail": "113 年 12 月發布之第二版擴大適用產業至 29 項一般及 14 項前瞻經濟活動，並新增「支持型經濟活動」與「轉型中」分類。",
            })
        if re.search(r"PAS\s*2060", text, re.I) and not (
            re.search(r"下列哪一個不是|何者不是", q["q"]) and re.search(r"溫室氣體盤查規範", q["q"])
        ):
            alerts.append({
                "code": "law_superseded",
                "title": "PAS 2060 已由 ISO 14068-1 取代",
                "detail": "國際碳中和標準已於 2023 年底發布 ISO 14068-1 正式取代 PAS 2060（2026 年改號 ISO 14068:2026）。",
            })
        if re.search(r"資本額\s*20\s*億|實收資本額.*20\s*億|20\s*億元以下", text):
            alerts.append({
                "code": "numeric_figure_update",
                "title": "永續報告書強制揭露門檻已擴大至全體上市櫃公司",
                "detail": "自 114 年度起，全體上市櫃公司（不限資本額 20 億元）皆須編製永續報告書，請留意題目詢問之年度背景。",
            })
        if re.search(r"(?<![A-Za-z0-9])COP\s*(?:26|27|28)", text, re.I):
            alerts.append({
                "code": "numeric_figure_update",
                "title": "涉及較早期 COP 會議決議",
                "detail": "115 年後試題亦可能測驗 COP29（巴庫）與最新減量目標，建議對照本工作台核心講義 Ch.1 / Ch.8 最新時程。",
            })
    return alerts


def load_explanations() -> dict[str, str]:
    merged: dict[str, str] = {}
    if not EXPL_DIR.exists():
        return merged
    for path in sorted(EXPL_DIR.glob("expl_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for k, v in data.items():
                if isinstance(v, str) and v.strip():
                    merged[k] = v.strip()
    return merged


def load_extra_papers() -> list[tuple[dict, list[dict]]]:
    extras = []
    if not EXTRA_DIR.exists():
        return extras
    for path in sorted(EXTRA_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        paper_meta = {
            "id": data["pid"],
            "title": data["title"],
            "shortTitle": data.get("shortTitle", data["title"][:16]),
            "org": data.get("org", "EXTRA"),
            "orgName": data.get("orgName", "外部匯入"),
            "examDate": data.get("examDate", "2024-01-01"),
            "edition": data.get("edition", "pre-115"),
            "revisedNote": None,
            "count": len(data["questions"]),
            "qUrl": data.get("sourceUrl"),
            "aUrl": None,
            "src": "extra",
        }
        extras.append((paper_meta, data["questions"]))
    return extras


def build(export_canon: bool = False) -> tuple[dict, dict]:
    ensure_txt_extracted()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    explanations = load_explanations()

    papers_out = []
    questions: list[dict] = []
    audit_revised = []

    for pm in manifest["papers"]:
        pid = pm["pid"]
        q_txt_path = PDF_DIR / pm["qFile"].replace(".pdf", ".txt")
        a_txt_path = PDF_DIR / pm["aFile"].replace(".pdf", ".txt")
        q_raw = q_txt_path.read_text(encoding="utf-8")
        a_raw = a_txt_path.read_text(encoding="utf-8")

        ans_map, sheet_note = parse_answers(pm["org"], a_raw)
        cleaned = strip_noise(q_raw)
        blocks = split_questions_sequential(cleaned)
        if len(blocks) != 80:
            missing = [i for i in range(1, 81) if i not in blocks]
            raise ValueError(f"{pid}: expected 80 questions, got {len(blocks)}; missing={missing[:10]}")

        papers_out.append({
            "id": pid,
            "title": pm["title"],
            "shortTitle": pm["shortTitle"],
            "org": pm["org"],
            "orgName": pm["orgName"],
            "examDate": pm["examDate"],
            "edition": pm["edition"],
            "revisedNote": pm["revisedNote"] or sheet_note,
            "count": 80,
            "qUrl": pm["qUrl"],
            "aUrl": pm["aUrl"],
            "src": "official",
        })

        for n in range(1, 81):
            stem, opts = parse_stem_and_options(blocks[n], pm["optionStyle"], pid, n)
            primary_ans, valid_ans, q_rev_note = ans_map[n]
            dom, tp = classify_question(stem, opts)
            k = f"{pid}:{n}"
            item = {
                "k": k,
                "pid": pid,
                "ptitle": pm["shortTitle"],
                "org": pm["org"],
                "examDate": pm["examDate"],
                "edition": pm["edition"],
                "src": "official",
                "sj": dom,
                "tp": tp,
                "n": n,
                "q": stem,
                "o": opts,
                "a": primary_ans,
                "va": valid_ans,
                "ex": "",
                "flags": [],
                "alerts": [],
                "tags": [],
                "dedupGroup": None,
                "canonical": True,
                "dupPeers": [],
                "dupCount": 0,
            }
            item["tags"] = compute_tags(item)
            item["alerts"] = compute_alerts(item, q_rev_note)
            if q_rev_note:
                item["flags"].append("revised_answer")
                audit_revised.append({
                    "k": k,
                    "ptitle": pm["shortTitle"],
                    "n": n,
                    "validAnswers": valid_ans,
                    "note": q_rev_note,
                    "q": stem[:60],
                })
            questions.append(item)

    # Optional extra imported papers (e.g. from Yamol)
    for paper_meta, raw_qs in load_extra_papers():
        papers_out.append(paper_meta)
        for idx, rq in enumerate(raw_qs, start=1):
            n = int(rq.get("n", idx))
            stem = _reflow_lines(rq["q"])
            opts = [_reflow_lines(o) for o in rq["o"]]
            dom, tp = classify_question(stem, opts)
            ans = to_halfwidth(rq["a"]).strip().upper()
            k = f"{paper_meta['id']}:{n}"
            item = {
                "k": k,
                "pid": paper_meta["id"],
                "ptitle": paper_meta["shortTitle"],
                "org": paper_meta["org"],
                "examDate": paper_meta["examDate"],
                "edition": paper_meta["edition"],
                "src": "extra",
                "sj": dom,
                "tp": tp,
                "n": n,
                "q": stem,
                "o": opts,
                "a": ans,
                "va": [ans],
                "ex": rq.get("ex", ""),
                "flags": [],
                "alerts": [],
                "tags": [],
                "dedupGroup": None,
                "canonical": True,
                "dupPeers": [],
                "dupCount": 0,
            }
            item["tags"] = compute_tags(item)
            item["alerts"] = compute_alerts(item, None)
            questions.append(item)

    # Cross-paper deduplication (exact normalized stem+options first, then >=0.91 stem+option similarity)
    # Sort so newest examDate (and 115-6 first) is always picked as canonical
    order_indices = sorted(
        range(len(questions)),
        key=lambda i: (questions[i]["examDate"], questions[i]["pid"], -questions[i]["n"]),
        reverse=True,
    )
    norm_stems = [normalize_for_dedup(q["q"]) for q in questions]
    norm_opts = [sorted(normalize_for_dedup(o) for o in q["o"]) for q in questions]

    assigned: dict[int, int] = {}
    groups: list[list[int]] = []
    exact_map: dict[str, int] = {}

    ALL_SYNONYMS = {"以上皆是", "選項abc皆是", "abc皆是", "皆是", "甲乙丙丁皆是", "甲乙丙丁"}
    NONE_SYNONYMS = {"以上皆非", "選項abc皆非", "abc皆非", "皆非"}

    def answers_equivalent(q1: dict, q2: dict) -> bool:
        a1 = normalize_for_dedup(q1["o"]["ABCD".index(q1["a"])])
        a2 = normalize_for_dedup(q2["o"]["ABCD".index(q2["a"])])
        if a1 == a2:
            return True
        if a1 in ALL_SYNONYMS and a2 in ALL_SYNONYMS:
            return True
        if a1 in NONE_SYNONYMS and a2 in NONE_SYNONYMS:
            return True
        return difflib.SequenceMatcher(None, a1, a2).ratio() >= 0.72

    for idx in order_indices:
        ns = norm_stems[idx]
        if ns in exact_map:
            # Verify options overlap >= 3 AND primary answer text is equivalent
            gid = exact_map[ns]
            rep = groups[gid][0]
            if (
                len(set(norm_opts[idx]) & set(norm_opts[rep])) >= 3
                and answers_equivalent(questions[idx], questions[rep])
            ):
                groups[gid].append(idx)
                assigned[idx] = gid
                continue
        # Near-duplicate check against existing group reps of similar length
        found_gid = None
        if len(ns) >= 16:
            for gid, members in enumerate(groups):
                rep = members[0]
                rs = norm_stems[rep]
                if abs(len(ns) - len(rs)) > max(8, int(0.14 * max(len(ns), len(rs)))):
                    continue
                if len(set(norm_opts[idx]) & set(norm_opts[rep])) < 3:
                    continue
                if not answers_equivalent(questions[idx], questions[rep]):
                    continue
                ratio = difflib.SequenceMatcher(None, ns, rs).ratio()
                if ratio >= 0.91:
                    found_gid = gid
                    break
        if found_gid is not None:
            groups[found_gid].append(idx)
            assigned[idx] = found_gid
        else:
            gid = len(groups)
            groups.append([idx])
            assigned[idx] = gid
            if ns not in exact_map:
                exact_map[ns] = gid

    dedup_summary = []
    dup_counter = 0
    collapsed_copies = 0
    for members in groups:
        if len(members) <= 1:
            continue
        dup_counter += 1
        dcode = f"D{dup_counter:03d}"
        rep_idx = members[0]
        peer_keys = [questions[i]["k"] for i in members]
        for i in members:
            q = questions[i]
            q["dedupGroup"] = dcode
            q["canonical"] = (i == rep_idx)
            q["dupPeers"] = [pk for pk in peer_keys if pk != q["k"]]
            q["dupCount"] = len(members) - 1
            if "high_freq" not in q["tags"]:
                q["tags"].append("high_freq")
        collapsed_copies += len(members) - 1
        dedup_summary.append({
            "group": dcode,
            "canonical": questions[rep_idx]["k"],
            "count": len(members),
            "peers": peer_keys,
            "q": questions[rep_idx]["q"][:55],
        })

    # Attach explanations (inherit from canonical peer if duplicate doesn't have its own)
    expl_hits = 0
    for q in questions:
        if q["k"] in explanations:
            q["ex"] = explanations[q["k"]]
        elif q["dupPeers"]:
            for pk in q["dupPeers"]:
                if pk in explanations:
                    q["ex"] = explanations[pk]
                    break
        if q["canonical"] and q["ex"]:
            expl_hits += 1

    # Aggregate statistics
    by_domain = collections.Counter(q["sj"] for q in questions)
    by_section = collections.Counter(q["tp"] for q in questions)
    by_edition = collections.Counter(q["edition"] for q in questions)
    by_org = collections.Counter(q["org"] for q in questions)
    by_tag = collections.Counter(t for q in questions for t in q["tags"])
    by_alert = collections.Counter(a["code"] for q in questions for a in q["alerts"])

    canonical_count = sum(1 for q in questions if q["canonical"])
    high_freq_canonical = sum(1 for q in questions if q["canonical"] and q["dupCount"] >= 1)

    bank = {
        "meta": {
            "generatedAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "title": "永續發展基礎能力測驗",
            "sourceOrgs": ["證基會（SFI）", "台灣金融研訓院（TABF）", "保發中心（TII）"],
            "syllabusEdition": "115 年版（適用 115/6/1 起之測驗）",
            "totalPapers": len(papers_out),
            "totalQuestions": len(questions),
            "canonicalQuestions": canonical_count,
            "highFreqQuestions": high_freq_canonical,
            "explanationsCovered": expl_hits,
            "byDomain": dict(sorted(by_domain.items())),
            "bySection": dict(sorted(by_section.items())),
            "byEdition": dict(sorted(by_edition.items())),
            "byOrg": dict(sorted(by_org.items())),
            "byTag": dict(sorted(by_tag.items())),
            "byAlert": dict(sorted(by_alert.items())),
        },
        "papers": papers_out,
        "questions": questions,
    }

    alerts_list = [
        {
            "k": q["k"],
            "ptitle": q["ptitle"],
            "code": al["code"],
            "title": al["title"],
            "detail": al["detail"],
            "q": q["q"][:65],
        }
        for q in questions
        for al in q["alerts"]
    ]

    audit = {
        "generatedAt": bank["meta"]["generatedAt"],
        "summary": {
            "totalPapers": len(papers_out),
            "totalQuestions": len(questions),
            "canonicalQuestions": canonical_count,
            "dedupGroups": dup_counter,
            "duplicateCopiesCollapsed": collapsed_copies,
            "revisedAnswers": len(audit_revised),
            "alertsTotal": len(alerts_list),
            "byAlert": dict(sorted(by_alert.items())),
            "explanationsCovered": expl_hits,
        },
        "papers": papers_out,
        "revisedAnswers": audit_revised,
        "alerts": alerts_list,
        "dedupGroups": sorted(dedup_summary, key=lambda d: -d["count"]),
    }

    OUT_BANK.parent.mkdir(parents=True, exist_ok=True)
    OUT_BANK.write_text(json.dumps(bank, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    OUT_AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    if export_canon:
        canon_list = [
            {
                "k": q["k"],
                "pid": q["pid"],
                "tp": q["tp"],
                "q": q["q"],
                "o": q["o"],
                "a": q["a"],
                "va": q["va"],
            }
            for q in questions
            if q["canonical"]
        ]
        OUT_CANON.write_text(json.dumps(canon_list, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Exported {len(canon_list)} canonical questions to {OUT_CANON}")

    print(
        f"Built bank: {len(papers_out)} papers, {len(questions)} questions, "
        f"{canonical_count} canonical ({dup_counter} dedup groups, {collapsed_copies} collapsed), "
        f"{expl_hits}/{canonical_count} explanations, {len(alerts_list)} alerts"
    )
    print("Domains:", dict(sorted(by_domain.items())))
    print("Alerts:", dict(sorted(by_alert.items())))
    return bank, audit


def main() -> None:
    parser = argparse.ArgumentParser(description="Build cleaned ESG Basic Exam question bank")
    parser.add_argument("--export-canon", action="store_true", help="Write raw/canonical_for_explanations.json")
    args = parser.parse_args()
    build(export_canon=args.export_canon)


if __name__ == "__main__":
    main()
