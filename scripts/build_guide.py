#!/usr/bin/env python3
"""Build structured 9-chapter ESG Basic Exam study guide JSON.

Strictly aligned with SFI's 115-edition official textbook
《永續發展相關規範與實務》(effective 115/6/1) across 4 domains & 17 sections.
Single source of truth for both the web app's 「核心講義」 tab and the standalone
GoodNotes A4 vector PDF generator (scripts/generate_guide_pdf.py).
"""

from __future__ import annotations

import datetime
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "public" / "data" / "guide.json"

DIAGRAM_ROADMAP = """<svg class="diagram-svg" viewBox="0 0 820 330" role="img" aria-label="永續發展基礎能力測驗四大範圍十七小節心智圖">
  <defs>
    <marker id="arr-t" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" class="svg-accent-fill"/>
    </marker>
  </defs>
  <rect x="245" y="16" width="330" height="54" rx="4" class="svg-box-accent"/>
  <text x="410" y="39" text-anchor="middle" class="svg-text-inv svg-bold" font-size="15">永續發展基礎能力測驗（115 年新版）</text>
  <text x="410" y="58" text-anchor="middle" class="svg-text-inv" font-size="11">全一節 80 題單選・90 分鐘・每題 1.25 分・70 分（56 題）合格</text>

  <line x1="410" y1="70" x2="410" y2="96" class="svg-line-accent" stroke-width="2"/>
  <line x1="108" y1="96" x2="712" y2="96" class="svg-line-accent" stroke-width="2"/>
  <line x1="108" y1="96" x2="108" y2="118" class="svg-line-accent" stroke-width="2" marker-end="url(#arr-t)"/>
  <line x1="309" y1="96" x2="309" y2="118" class="svg-line-accent" stroke-width="2" marker-end="url(#arr-t)"/>
  <line x1="511" y1="96" x2="511" y2="118" class="svg-line-accent" stroke-width="2" marker-end="url(#arr-t)"/>
  <line x1="712" y1="96" x2="712" y2="118" class="svg-line-accent" stroke-width="2" marker-end="url(#arr-t)"/>

  <!-- C1 -->
  <rect x="18" y="120" width="180" height="162" rx="4" class="svg-box-strong"/>
  <text x="108" y="144" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">C1 永續基本概念</text>
  <text x="108" y="162" text-anchor="middle" class="svg-muted" font-size="10">Ch.1–2｜約佔 30–35%</text>
  <line x1="34" y1="173" x2="182" y2="173" class="svg-line" stroke-width="0.8"/>
  <text x="32" y="196" class="svg-text" font-size="11">• C101 永續介紹與 ESG</text>
  <text x="32" y="218" class="svg-text" font-size="11">• C102 永續發展目標 SDGs</text>
  <text x="32" y="240" class="svg-text" font-size="11">• C103 國內政策/淨零/碳費</text>
  <text x="32" y="262" class="svg-text" font-size="11">• C104 國際公約/CBAM/ETS</text>

  <!-- C2 -->
  <rect x="219" y="120" width="180" height="162" rx="4" class="svg-box"/>
  <text x="309" y="144" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">C2 永續資訊揭露</text>
  <text x="309" y="162" text-anchor="middle" class="svg-muted" font-size="10">Ch.3–4｜約佔 25–28%</text>
  <line x1="235" y1="173" x2="383" y2="173" class="svg-line" stroke-width="0.8"/>
  <text x="233" y="196" class="svg-text" font-size="11">• C201 國際準則 GRI/SASB</text>
  <text x="242" y="213" class="svg-muted" font-size="10">TCFD / IFRS S1S2 / CSRD</text>
  <text x="233" y="238" class="svg-text" font-size="11">• C202 國內揭露與內控規範</text>
  <text x="233" y="262" class="svg-text" font-size="11">• C203 第三方確信/查證</text>

  <!-- C3 -->
  <rect x="421" y="120" width="180" height="162" rx="4" class="svg-box"/>
  <text x="511" y="144" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">C3 風險管理與治理</text>
  <text x="511" y="162" text-anchor="middle" class="svg-muted" font-size="10">Ch.5｜約佔 14–16%</text>
  <line x1="437" y1="173" x2="585" y2="173" class="svg-line" stroke-width="0.8"/>
  <text x="435" y="196" class="svg-text" font-size="11">• C301 整體 ESG 風險概述</text>
  <text x="435" y="218" class="svg-text" font-size="11">• C302 環境風險與 TNFD</text>
  <text x="435" y="240" class="svg-text" font-size="11">• C303 社會風險與人權</text>
  <text x="435" y="262" class="svg-text" font-size="11">• C304 治理風險/內部碳價</text>

  <!-- C4 -->
  <rect x="622" y="120" width="180" height="162" rx="4" class="svg-box-strong"/>
  <text x="712" y="144" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">C4 永續金融</text>
  <text x="712" y="162" text-anchor="middle" class="svg-muted" font-size="10">Ch.6–7｜約佔 25–28%</text>
  <line x1="638" y1="173" x2="786" y2="173" class="svg-line" stroke-width="0.8"/>
  <text x="636" y="194" class="svg-text" font-size="11">• C401 評比與永續指數</text>
  <text x="636" y="214" class="svg-text" font-size="11">• C402 永續投資與 SFDR</text>
  <text x="636" y="234" class="svg-text" font-size="11">• C403 永續與轉型債券</text>
  <text x="636" y="254" class="svg-text" font-size="11">• C404 授信｜C405 保險</text>
  <text x="636" y="274" class="svg-warn-text svg-bold" font-size="11">• C406 防漂綠原則與案例</text>

  <rect x="18" y="294" width="784" height="26" rx="3" class="svg-box-soft"/>
  <text x="410" y="311" text-anchor="middle" class="svg-text" font-size="11">備考黃金公式：先讀 Ch.1–7 建立架構 → 主刷 115/6 新制真題（320 題）＋ 高頻重複題（141 組） → 考前看 Ch.8 新舊法規差異</text>
</svg>"""

DIAGRAM_INTL_TIMELINE = """<svg class="diagram-svg" viewBox="0 0 820 225" role="img" aria-label="國際永續發展與氣候公約關鍵時間軸">
  <line x1="42" y1="90" x2="778" y2="90" class="svg-line-accent" stroke-width="3"/>
  <g>
    <circle cx="70" cy="90" r="8" class="svg-accent-fill"/>
    <text x="70" y="64" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">1987</text>
    <text x="70" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">布倫特蘭報告</text>
    <text x="70" y="133" text-anchor="middle" class="svg-muted" font-size="10">我們共同的未來</text>
    <text x="70" y="148" text-anchor="middle" class="svg-muted" font-size="10">永續發展定義</text>

    <circle cx="184" cy="90" r="8" class="svg-accent-fill"/>
    <text x="184" y="64" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">1992</text>
    <text x="184" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">UNFCCC</text>
    <text x="184" y="133" text-anchor="middle" class="svg-muted" font-size="10">里約地球高峰會</text>
    <text x="184" y="148" text-anchor="middle" class="svg-muted" font-size="10">CBDR 共同區別</text>

    <circle cx="298" cy="90" r="8" class="svg-accent-fill"/>
    <text x="298" y="64" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">1997 / 2005</text>
    <text x="298" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">京都議定書</text>
    <text x="298" y="133" text-anchor="middle" class="svg-muted" font-size="10">首個強制減排</text>
    <text x="298" y="148" text-anchor="middle" class="svg-muted" font-size="10">僅課附件一國家</text>

    <circle cx="412" cy="90" r="9" class="svg-warn-fill"/>
    <text x="412" y="64" text-anchor="middle" class="svg-warn-text svg-bold" font-size="12">2015</text>
    <text x="412" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">巴黎協定 &amp; SDGs</text>
    <text x="412" y="133" text-anchor="middle" class="svg-muted" font-size="10">2°C / 1.5°C 目標</text>
    <text x="412" y="148" text-anchor="middle" class="svg-muted" font-size="10">NDC 涵蓋全體國</text>

    <circle cx="526" cy="90" r="8" class="svg-accent-fill"/>
    <text x="526" y="64" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">2019–2020</text>
    <text x="526" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">EU 綠色政綱</text>
    <text x="526" y="133" text-anchor="middle" class="svg-muted" font-size="10">永續分類標準</text>
    <text x="526" y="148" text-anchor="middle" class="svg-muted" font-size="10">EU Taxonomy</text>

    <circle cx="640" cy="90" r="8" class="svg-accent-fill"/>
    <text x="640" y="64" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">2023</text>
    <text x="640" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">COP28 / CBAM</text>
    <text x="640" y="133" text-anchor="middle" class="svg-muted" font-size="10">再生 3 倍・能效 2 倍</text>
    <text x="640" y="148" text-anchor="middle" class="svg-muted" font-size="10">CBAM 10 月過渡期</text>

    <circle cx="750" cy="90" r="9" class="svg-warn-fill"/>
    <text x="750" y="64" text-anchor="middle" class="svg-warn-text svg-bold" font-size="12">2024–2026</text>
    <text x="750" y="116" text-anchor="middle" class="svg-text svg-bold" font-size="11">COP29 / CBAM</text>
    <text x="750" y="133" text-anchor="middle" class="svg-muted" font-size="10">6.4 條碳市場</text>
    <text x="750" y="148" text-anchor="middle" class="svg-muted" font-size="10">2026 正式買憑證</text>
  </g>
  <rect x="42" y="172" width="736" height="36" rx="4" class="svg-box-soft"/>
  <text x="410" y="194" text-anchor="middle" class="svg-text" font-size="11">高頻考點：CBAM 屬「碳關稅」性質（出口國已付外顯碳價可抵減憑證），EU ETS 採「總量管制交易（Cap-and-Trade）」</text>
</svg>"""

DIAGRAM_TAIWAN_NETZERO = """<svg class="diagram-svg" viewBox="0 0 820 250" role="img" aria-label="臺灣2050淨零排放四大轉型兩大基礎與碳費制度">
  <rect x="20" y="20" width="380" height="140" rx="4" class="svg-box-strong"/>
  <text x="210" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">臺灣 2050 淨零四大轉型策略 × 兩大治理基礎</text>
  <rect x="38" y="60" width="80" height="46" rx="3" class="svg-box"/>
  <text x="78" y="80" text-anchor="middle" class="svg-text svg-bold" font-size="11">能源轉型</text>
  <text x="78" y="96" text-anchor="middle" class="svg-muted" font-size="9">光電/風電/氫</text>
  <rect x="126" y="60" width="80" height="46" rx="3" class="svg-box"/>
  <text x="166" y="80" text-anchor="middle" class="svg-text svg-bold" font-size="11">產業轉型</text>
  <text x="166" y="96" text-anchor="middle" class="svg-muted" font-size="9">製程低碳化</text>
  <rect x="214" y="60" width="80" height="46" rx="3" class="svg-box"/>
  <text x="254" y="80" text-anchor="middle" class="svg-text svg-bold" font-size="11">生活轉型</text>
  <text x="254" y="96" text-anchor="middle" class="svg-muted" font-size="9">綠運輸/淨零屋</text>
  <rect x="302" y="60" width="80" height="46" rx="3" class="svg-box"/>
  <text x="342" y="80" text-anchor="middle" class="svg-text svg-bold" font-size="11">社會轉型</text>
  <text x="342" y="96" text-anchor="middle" class="svg-muted" font-size="9">公正轉型</text>

  <rect x="38" y="114" width="168" height="32" rx="3" class="svg-box-accent"/>
  <text x="122" y="134" text-anchor="middle" class="svg-text-inv svg-bold" font-size="11">基礎一：科技研發</text>
  <rect x="214" y="114" width="168" height="32" rx="3" class="svg-box-accent"/>
  <text x="298" y="134" text-anchor="middle" class="svg-text-inv svg-bold" font-size="11">基礎二：氣候法制</text>

  <!-- Right: Carbon Fee -->
  <rect x="422" y="20" width="378" height="140" rx="4" class="svg-box"/>
  <text x="611" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">《氣候變遷因應法》碳費徵收邏輯</text>
  <text x="440" y="72" class="svg-text svg-bold" font-size="11">• 主管機關：環境部（非財政部；屬「費」非「稅」）</text>
  <text x="440" y="93" class="svg-text" font-size="11">• 徵收對象：年排 ≥ 2.5 萬 tCO₂e 電力/燃氣/製造業</text>
  <text x="440" y="114" class="svg-text" font-size="11">• 一般費率：300 元/噸｜自主減量優惠：100 / 50 元</text>
  <text x="440" y="135" class="svg-text" font-size="11">• 專款專用：撥入溫室氣體管理基金，非統籌稅收</text>
  <text x="440" y="151" class="svg-muted" font-size="10">（起徵免稅額 K 值 2.5 萬噸；高碳洩漏風險採係數 0.2）</text>

  <rect x="20" y="178" width="780" height="54" rx="4" class="svg-box-soft"/>
  <text x="410" y="199" text-anchor="middle" class="svg-text svg-bold" font-size="12">我國 2050 淨零三大推動主軸部會分工</text>
  <text x="410" y="219" text-anchor="middle" class="svg-accent-text" font-size="11">國發會（總路徑與 12 項關鍵戰略）｜環境部（氣候法/碳費/盤查/自願減量）｜金管會（綠色及轉型金融/永續揭露）｜經濟部（能源/產業低碳）</text>
</svg>"""

DIAGRAM_INTL_DISCLOSURE = """<svg class="diagram-svg" viewBox="0 0 820 260" role="img" aria-label="國際永續資訊揭露準則 GRI SASB TCFD IFRS S1 S2 CSRD 整合架構">
  <line x1="70" y1="220" x2="770" y2="220" class="svg-line" stroke-width="1.5"/>
  <line x1="70" y1="220" x2="70" y2="28" class="svg-line" stroke-width="1.5"/>
  <text x="420" y="246" text-anchor="middle" class="svg-muted" font-size="11">主要受眾：多重利害關係人（衝擊重大性） ←――――――――――→ 投資人與債權人（財務重大性）</text>
  <text x="30" y="124" text-anchor="middle" class="svg-muted" font-size="11" transform="rotate(-90 30 124)">法規強制力與財報連動</text>

  <rect x="96" y="42" width="188" height="84" rx="4" class="svg-box"/>
  <text x="190" y="70" text-anchor="middle" class="svg-accent-text svg-bold" font-size="14">歐盟 CSRD / ESRS</text>
  <text x="190" y="92" text-anchor="middle" class="svg-warn-text svg-bold" font-size="11">雙重重大性</text>
  <text x="190" y="110" text-anchor="middle" class="svg-muted" font-size="10">取代 NFRD・需第三方確信</text>

  <rect x="96" y="138" width="188" height="68" rx="4" class="svg-box-soft"/>
  <text x="190" y="164" text-anchor="middle" class="svg-accent-text svg-bold" font-size="15">GRI 準則</text>
  <text x="190" y="185" text-anchor="middle" class="svg-muted" font-size="10">衝擊重大性（含新版 GRI 102 氣候）</text>

  <rect x="318" y="42" width="440" height="72" rx="4" class="svg-box-accent"/>
  <text x="538" y="71" text-anchor="middle" class="svg-text-inv svg-bold" font-size="15">ISSB：IFRS S1（一般永續）/ IFRS S2（氣候相關揭露）</text>
  <text x="538" y="93" text-anchor="middle" class="svg-text-inv" font-size="11">單一財務重大性・全球基準・吸收 TCFD 四大支柱＋參考 SASB 產業指標</text>

  <rect x="318" y="138" width="210" height="68" rx="4" class="svg-box"/>
  <text x="423" y="164" text-anchor="middle" class="svg-accent-text svg-bold" font-size="14">SASB 準則</text>
  <text x="423" y="185" text-anchor="middle" class="svg-muted" font-size="10">77 產業特定財務重大量化指標</text>

  <rect x="548" y="138" width="210" height="68" rx="4" class="svg-box-strong"/>
  <text x="653" y="162" text-anchor="middle" class="svg-accent-text svg-bold" font-size="14">TCFD 四大核心支柱</text>
  <text x="653" y="184" text-anchor="middle" class="svg-muted" font-size="10">治理・策略・風險管理・指標與目標</text>

  <line x1="423" y1="138" x2="423" y2="114" class="svg-line-accent" stroke-width="2" stroke-dasharray="3 2"/>
  <line x1="653" y1="138" x2="653" y2="114" class="svg-line-accent" stroke-width="2" stroke-dasharray="3 2"/>
</svg>"""

DIAGRAM_TW_DISCLOSURE = """<svg class="diagram-svg" viewBox="0 0 820 240" role="img" aria-label="臺灣上市櫃公司永續揭露時程與第三方確信準則對照">
  <rect x="20" y="20" width="465" height="198" rx="4" class="svg-box"/>
  <text x="252" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">臺灣上市櫃永續資訊揭露三大主軸（金管會）</text>

  <rect x="36" y="60" width="433" height="44" rx="3" class="svg-box-strong"/>
  <text x="50" y="79" class="svg-text svg-bold" font-size="11">1. 永續發展路徑圖（GHG 範疇一＋範疇二盤查）</text>
  <text x="50" y="96" class="svg-muted" font-size="10">分三階段：資本額≥100億/鋼鐵水泥 → 50~100億 → 50億以下（2027 全完成盤查）</text>

  <rect x="36" y="112" width="433" height="44" rx="3" class="svg-box-soft"/>
  <text x="50" y="131" class="svg-text svg-bold" font-size="11">2. 永續報告書＋年報永續專章＋ESG 數位平台</text>
  <text x="50" y="148" class="svg-muted" font-size="10">114 年起全體上市櫃皆須編製永續報告書｜2024 修正內控準則強化永續資訊管理</text>

  <rect x="36" y="164" width="433" height="42" rx="3" class="svg-box-accent"/>
  <text x="50" y="182" class="svg-text-inv svg-bold" font-size="11">3. 接軌 IFRS S1 / S2 藍圖（三階段直接採用）</text>
  <text x="50" y="198" class="svg-text-inv" font-size="10">2026 會計年度：≥100億 → 2027：50~100億 → 2028：全體上市櫃公司</text>

  <rect x="505" y="20" width="295" height="198" rx="4" class="svg-box-soft"/>
  <text x="652" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">第三方確信與查證準則對照</text>
  <rect x="521" y="60" width="263" height="44" rx="3" class="svg-box"/>
  <text x="535" y="79" class="svg-accent-text svg-bold" font-size="11">TWSAE 3000 / ISAE 3000</text>
  <text x="535" y="96" class="svg-muted" font-size="10">會計師確信準則｜分「有限」與「合理」確信</text>
  <rect x="521" y="112" width="263" height="44" rx="3" class="svg-box"/>
  <text x="535" y="131" class="svg-accent-text svg-bold" font-size="11">AA1000 AS v3</text>
  <text x="535" y="148" class="svg-muted" font-size="10">驗證機構常用｜含四大原則與 Type 1 / Type 2</text>
  <rect x="521" y="164" width="263" height="42" rx="3" class="svg-box"/>
  <text x="535" y="182" class="svg-accent-text svg-bold" font-size="11">ISO 14064-1 / 14064-3 / 14068</text>
  <text x="535" y="198" class="svg-muted" font-size="10">組織盤查 / 查證程序 / 碳中和（取代 PAS 2060）</text>
</svg>"""

DIAGRAM_RISK_GOVERNANCE = """<svg class="diagram-svg" viewBox="0 0 820 250" role="img" aria-label="氣候與自然風險傳導至金融風險及 TNFD LEAP 流程圖">
  <rect x="20" y="20" width="210" height="82" rx="4" class="svg-box-strong"/>
  <text x="125" y="44" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">實體風險 Physical</text>
  <text x="125" y="66" text-anchor="middle" class="svg-text" font-size="11">急性：颱風、暴雨、熱浪</text>
  <text x="125" y="84" text-anchor="middle" class="svg-text" font-size="11">慢性：海平面上升、長期乾旱</text>

  <rect x="20" y="114" width="210" height="82" rx="4" class="svg-box-strong"/>
  <text x="125" y="138" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">轉型風險 Transition</text>
  <text x="125" y="160" text-anchor="middle" class="svg-text" font-size="11">政策與法規・技術變革</text>
  <text x="125" y="178" text-anchor="middle" class="svg-text" font-size="11">市場需求轉移・聲譽風險</text>

  <line x1="230" y1="61" x2="294" y2="108" class="svg-line-accent" stroke-width="2"/>
  <line x1="230" y1="155" x2="294" y2="108" class="svg-line-accent" stroke-width="2"/>

  <rect x="294" y="42" width="210" height="132" rx="4" class="svg-box-accent"/>
  <text x="399" y="68" text-anchor="middle" class="svg-text-inv svg-bold" font-size="13">傳導至傳統金融風險</text>
  <text x="399" y="94" text-anchor="middle" class="svg-text-inv" font-size="11">• 信用風險（擔保品減損/違約）</text>
  <text x="399" y="116" text-anchor="middle" class="svg-text-inv" font-size="11">• 市場風險（擱淺資產重定價）</text>
  <text x="399" y="138" text-anchor="middle" class="svg-text-inv" font-size="11">• 流動性 / 作業 / 法律風險</text>
  <text x="399" y="160" text-anchor="middle" class="svg-text-inv" font-size="10">極端情境恐觸發「綠天鵝」系統危機</text>

  <!-- TNFD LEAP -->
  <rect x="528" y="20" width="272" height="176" rx="4" class="svg-box-soft"/>
  <text x="664" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">TNFD 自然相關財務揭露 LEAP</text>
  <rect x="546" y="60" width="236" height="27" rx="3" class="svg-box"/><text x="664" y="78" text-anchor="middle" class="svg-text svg-bold" font-size="11">L — Locate 定位自然介面</text>
  <rect x="546" y="93" width="236" height="27" rx="3" class="svg-box"/><text x="664" y="111" text-anchor="middle" class="svg-text svg-bold" font-size="11">E — Evaluate 評估依賴與衝擊</text>
  <rect x="546" y="126" width="236" height="27" rx="3" class="svg-box"/><text x="664" y="144" text-anchor="middle" class="svg-text svg-bold" font-size="11">A — Assess 評量風險與機會</text>
  <rect x="546" y="159" width="236" height="27" rx="3" class="svg-box"/><text x="664" y="177" text-anchor="middle" class="svg-text svg-bold" font-size="11">P — Prepare 準備因應與揭露</text>

  <rect x="20" y="208" width="780" height="28" rx="3" class="svg-box-soft"/>
  <text x="410" y="226" text-anchor="middle" class="svg-text" font-size="11">治理三道防線：第一道（業務單位）｜第二道（風控與法遵）｜第三道（內部稽核）｜頂層監督：董事會與永續委員會</text>
</svg>"""

DIAGRAM_SUSTAINABLE_FINANCE_1 = """<svg class="diagram-svg" viewBox="0 0 820 245" role="img" aria-label="綠色及轉型金融行動方案六大面向與永續投資分類">
  <rect x="20" y="18" width="780" height="90" rx="4" class="svg-box-strong"/>
  <text x="410" y="42" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">金管會《綠色及轉型金融行動方案》六大推動面向（取代原 3.0）</text>
  <g font-size="12">
    <rect x="34" y="55" width="118" height="40" rx="3" class="svg-box-accent"/><text x="93" y="79" text-anchor="middle" class="svg-text-inv svg-bold">1. 資金</text>
    <rect x="160" y="55" width="118" height="40" rx="3" class="svg-box-accent"/><text x="219" y="79" text-anchor="middle" class="svg-text-inv svg-bold">2. 揭露</text>
    <rect x="286" y="55" width="118" height="40" rx="3" class="svg-box-accent"/><text x="345" y="79" text-anchor="middle" class="svg-text-inv svg-bold">3. 資料</text>
    <rect x="412" y="55" width="118" height="40" rx="3" class="svg-box-accent"/><text x="471" y="79" text-anchor="middle" class="svg-text-inv svg-bold">4. 培力</text>
    <rect x="538" y="55" width="118" height="40" rx="3" class="svg-box-accent"/><text x="597" y="79" text-anchor="middle" class="svg-text-inv svg-bold">5. 生態</text>
    <rect x="664" y="55" width="122" height="40" rx="3" class="svg-box-accent"/><text x="725" y="79" text-anchor="middle" class="svg-text-inv svg-bold">6. 國際</text>
  </g>

  <rect x="20" y="124" width="380" height="106" rx="4" class="svg-box"/>
  <text x="210" y="148" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">歐盟 SFDR 基金三分類（必考！）</text>
  <text x="38" y="172" class="svg-text svg-bold" font-size="11">• Article 6：一般基金（僅揭露永續風險如何整合）</text>
  <text x="38" y="193" class="svg-text svg-bold" font-size="11">• Article 8：淺綠基金（促進環境或社會特徵）</text>
  <text x="38" y="214" class="svg-accent-text svg-bold" font-size="11">• Article 9：深綠基金（以永續投資為明確目標＋DNSH）</text>

  <rect x="420" y="124" width="380" height="106" rx="4" class="svg-box-soft"/>
  <text x="610" y="148" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">永續經濟活動認定指引第二版（4 級判定）</text>
  <text x="438" y="172" class="svg-text" font-size="11">1. 符合（六大環境目的實質貢獻＋DNSH＋社會保障）</text>
  <text x="438" y="193" class="svg-warn-text svg-bold" font-size="11">2. 轉型中（新增！具具體轉型計畫與減碳路徑）</text>
  <text x="438" y="214" class="svg-text" font-size="11">3. 不符合｜4. 不適用（並新增「支持型經濟活動」）</text>
</svg>"""

DIAGRAM_SUSTAINABLE_FINANCE_2 = """<svg class="diagram-svg" viewBox="0 0 820 245" role="img" aria-label="五大永續發展債券結構與金融機構防漂綠五大原則">
  <rect x="20" y="20" width="490" height="205" rx="4" class="svg-box"/>
  <text x="265" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">永續發展債券家族比較（資金用途限定 vs 績效連結）</text>

  <rect x="36" y="60" width="222" height="64" rx="3" class="svg-box-strong"/>
  <text x="147" y="81" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">綠色債券 Green Bond</text>
  <text x="147" y="99" text-anchor="middle" class="svg-muted" font-size="10">資金 100% 用於環境/綠色投資計畫</text>
  <text x="147" y="114" text-anchor="middle" class="svg-muted" font-size="9">再生能源・綠建築・污染防治</text>

  <rect x="272" y="60" width="222" height="64" rx="3" class="svg-box-strong"/>
  <text x="383" y="81" text-anchor="middle" class="svg-accent-text svg-bold" font-size="12">社會責任債券 Social Bond</text>
  <text x="383" y="99" text-anchor="middle" class="svg-muted" font-size="10">資金 100% 用於社會效益計畫</text>
  <text x="383" y="114" text-anchor="middle" class="svg-muted" font-size="9">醫療・社宅・普惠金融・就業</text>

  <rect x="36" y="134" width="144" height="76" rx="3" class="svg-box-soft"/>
  <text x="108" y="156" text-anchor="middle" class="svg-text svg-bold" font-size="11">可持續發展債券</text>
  <text x="108" y="174" text-anchor="middle" class="svg-muted" font-size="10">同時用於</text>
  <text x="108" y="191" text-anchor="middle" class="svg-muted" font-size="10">綠色＋社會計畫</text>

  <rect x="192" y="134" width="148" height="76" rx="3" class="svg-box-accent"/>
  <text x="266" y="156" text-anchor="middle" class="svg-text-inv svg-bold" font-size="11">SLB 連結債券</text>
  <text x="266" y="174" text-anchor="middle" class="svg-text-inv" font-size="10">不限資金用途</text>
  <text x="266" y="191" text-anchor="middle" class="svg-text-inv" font-size="9">本息連結 SPTs/KPI</text>

  <rect x="352" y="134" width="142" height="76" rx="3" class="svg-box"/>
  <text x="423" y="156" text-anchor="middle" class="svg-warn-text svg-bold" font-size="11">轉型債券 (115新)</text>
  <text x="423" y="174" text-anchor="middle" class="svg-muted" font-size="10">高碳排產業</text>
  <text x="423" y="191" text-anchor="middle" class="svg-muted" font-size="10">具可信轉型計畫</text>

  <!-- Right: Anti-greenwashing -->
  <rect x="530" y="20" width="270" height="205" rx="4" class="svg-box-soft"/>
  <text x="665" y="45" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">金融機構防漂綠五大原則</text>
  <text x="548" y="74" class="svg-text svg-bold" font-size="11">1. 真實正確且有證據支持</text>
  <text x="548" y="101" class="svg-text svg-bold" font-size="11">2. 直接且易於理解</text>
  <text x="548" y="128" class="svg-text svg-bold" font-size="11">3. 不遺漏或隱藏重要訊息</text>
  <text x="548" y="155" class="svg-text svg-bold" font-size="11">4. 比較方式公平且具意義</text>
  <text x="548" y="182" class="svg-text svg-bold" font-size="11">5. 定期審視與維持正確性</text>
  <text x="548" y="207" class="svg-warn-text" font-size="10">（常考陷阱：改為「不定期」即錯！）</text>
</svg>"""

DIAGRAM_115_SPRINT = """<svg class="diagram-svg" viewBox="0 0 820 220" role="img" aria-label="115年6月新版改版重點與高頻必考速查圖">
  <rect x="20" y="20" width="182" height="118" rx="4" class="svg-box-accent"/>
  <text x="111" y="48" text-anchor="middle" class="svg-text-inv svg-bold" font-size="13">115/6 改版關鍵數字</text>
  <text x="111" y="75" text-anchor="middle" class="svg-text-inv" font-size="12">修訂 247 題（新增 173）</text>
  <text x="111" y="97" text-anchor="middle" class="svg-text-inv" font-size="12">刪除 143 題</text>
  <text x="111" y="120" text-anchor="middle" class="svg-text-inv" font-size="11">異動幅度逼近 20%</text>

  <rect x="218" y="20" width="282" height="118" rx="4" class="svg-box-strong"/>
  <text x="359" y="46" text-anchor="middle" class="svg-accent-text svg-bold" font-size="13">五大 115 新版必考亮點</text>
  <text x="234" y="70" class="svg-text" font-size="11">• 綠色及轉型金融行動方案（6 大面向）</text>
  <text x="234" y="89" class="svg-text" font-size="11">• 永續經濟活動認定參考指引「第二版」</text>
  <text x="234" y="108" class="svg-text" font-size="11">• 轉型計畫建議涵蓋事項／轉型債券</text>
  <text x="234" y="127" class="svg-text" font-size="11">• 轉型授信審查參考指南／氣候風險指引</text>

  <rect x="516" y="20" width="284" height="118" rx="4" class="svg-box"/>
  <text x="658" y="46" text-anchor="middle" class="svg-warn-text svg-bold" font-size="13">歷屆重複最高頻 4 大題型</text>
  <text x="532" y="70" class="svg-text" font-size="11">1. EU Taxonomy 六大環境目標與 DNSH</text>
  <text x="532" y="89" class="svg-text" font-size="11">2. 防漂綠五大原則（「定期」審視）</text>
  <text x="532" y="108" class="svg-text" font-size="11">3. 碳交易平台目的（非取代實質減碳）</text>
  <text x="532" y="127" class="svg-text" font-size="11">4. TCFD 治理／年報氣候揭露規範</text>

  <rect x="20" y="156" width="780" height="46" rx="4" class="svg-box-soft"/>
  <text x="410" y="183" text-anchor="middle" class="svg-text svg-bold" font-size="12">考場時間配置：80 題／90 分鐘（平均每題 67 秒）｜先秒殺單選與口訣題 → 最後 15 分鐘專心檢查「甲乙丙丁」與「何者有誤」否定題</text>
</svg>"""


CHAPTERS = [
    {
        "id": "ch0-roadmap",
        "code": "Ch.0",
        "title": "測驗全景與 115 新版備考地圖",
        "subject": "全範圍",
        "topicCodes": [],
        "readMinutes": 6,
        "summary": "快速掌握證基會、金融研訓院與保發中心聯合主辦之測驗規則、116 年度 6 場筆試日程、115/6 新舊教材差異與最高投資報酬率的刷題順序。",
        "diagramTitle": "圖 0-1：永續發展基礎能力測驗四大範圍與十七小節架構心智圖",
        "diagramSvg": DIAGRAM_ROADMAP,
        "sections": [
            {
                "id": "ch0-rules",
                "heading": "一、測驗規則與及格門檻",
                "body": "「永續發展基礎能力測驗」由金管會指導，證基會（SFI）、台灣金融研訓院（TABF）與保發中心（TII）三機構聯合主辦，無學歷或年資限制，適合金融從業人員、公開發行公司永續相關業務人員與大專學生報考。",
                "table": {
                    "headers": ["項目", "官方規定", "備考意涵"],
                    "rows": [
                        ["題數與題型", "單節 80 題（四選一單選，不倒扣）", "完全不會也要猜答；特別小心「何者有誤」「不包含」否定題"],
                        ["測驗時間", "90 分鐘（筆試上午 10:00–11:30）", "每題平均 67 秒，節奏比一般證照緊湊"],
                        ["配分與及格", "每題 1.25 分，滿分 100 分，達 70 分合格", "至少答對 56 題，容錯空間為 24 題"],
                        ["報名費用", "新台幣 800 元（筆試／電腦應試）", "證基會與金研院另不定期開放電腦應試，即測即評"],
                        ["官方教材", "《永續發展相關規範與實務》（115 年版）", "115/6/1 起全面改採新版，新增轉型金融與揭露新制"],
                    ],
                },
            },
            {
                "id": "ch0-schedule",
                "heading": "二、116 年度（2027）官方筆試預定日程表",
                "body": "以下時程直接擷取自保發中心 116-1 官方應試簡章 PDF，確切細節仍以當次主辦單位簡章公告為準：",
                "table": {
                    "headers": ["次別", "測驗日期", "預定報名期間", "主辦機構"],
                    "rows": [
                        ["116 第 1 次", "2027-01-24（日）", "115/11/02 – 115/12/23（已截止）", "保發中心"],
                        ["116 第 2 次", "2027-03-14（日）", "116/01/19 – 116/02/22 17:00", "金研院"],
                        ["116 第 3 次", "2027-05-30（日）", "116/03/08 – 116/04/28 17:00", "保發中心"],
                        ["116 第 4 次", "2027-08-01（日）", "116/05/10 – 116/06/25 24:00", "證基會"],
                        ["116 第 5 次", "2027-10-16（六）", "116/08/24 – 116/09/20 17:00", "金研院"],
                        ["116 第 6 次", "2027-12-05（日）", "116/09/06 – 116/10/22 24:00", "證基會"],
                    ],
                },
            },
            {
                "id": "ch0-strategy",
                "heading": "三、三階段高效通關策略",
                "bullets": [
                    "第一階段（打底）：依序閱讀 Ch.1–Ch.7，重點理解各縮寫英文全名（IFRS、TCFD、TNFD、SFDR、CBAM、PRB、PSI）與中文權責機關，不必死背繁雜碳排計算公式。",
                    "第二階段（主刷真題）：切換到「專注刷題」，優先完成「115/6 新制真題（115-3～115-6，共 320 題）」與「高頻必考（重複出現 ≥ 2 次）」清單。",
                    "第三階段（全真模擬）：考前 3 天至少跑 2 回「80 題 90 分鐘全真模擬考」，穩穩達 80 分（64 題）以上，並把 Leitner 到期錯題清零。",
                ],
                "callout": {
                    "type": "tip",
                    "title": "善用本工作台的「法規時效警示」",
                    "body": "本題庫完整收錄 10 份官方公告真題（800 題），並自動將 115/6 改版前涉及舊名稱／舊版指引的題目標註警示，讀舊題時能同時掌握最新答案方向。",
                },
            },
        ],
        "takeaways": [
            "80 題單選、90 分鐘、每題 1.25 分，答對 56 題（70 分）即合格且不倒扣。",
            "115/6/1 起改採新版題庫（異動近 20%），務必優先熟讀 115-3～115-6 真題。",
            "全測驗偏重觀念、法規、機構名稱與揭露／金融工具辨識，幾乎不考複雜算術。",
        ],
    },
    {
        "id": "ch1-concepts-intl",
        "code": "Ch.1",
        "title": "永續基本概念與國際氣候公約",
        "subject": "C1",
        "topicCodes": ["C101", "C102", "C104"],
        "readMinutes": 10,
        "summary": "從永續發展的歷史起源與 ESG / SDGs 基礎出發，串聯 UNFCCC、京都議定書、巴黎協定、COP28–29 與歐盟 EU Taxonomy、EU ETS 及 CBAM 等國際必考制度。",
        "diagramTitle": "圖 1-1：國際永續發展與氣候公約關鍵演進時間軸",
        "diagramSvg": DIAGRAM_INTL_TIMELINE,
        "sections": [
            {
                "id": "ch1-esg",
                "heading": "一、永續定義、ESG 與利害關係人理論（C101）",
                "bullets": [
                    "1987 年《我們共同的未來》（布倫特蘭報告）：永續發展係「既能滿足當代需求，又不損及後代滿足其需求之能力」。",
                    "三重底線（Triple Bottom Line, 3P）：經濟繁榮（Profit）、環境保護（Planet）、社會公平（People）。",
                    "利害關係人理論（Stakeholder Theory）：企業除股東外，也應考量員工、顧客、供應商、社區、政府與環境的權益；相對概念為早期僅重視股東報酬的「股東理論」。",
                    "ESG 三構面：E（環境：氣候、碳排、水資源、循環經濟）、S（社會：人權、勞工、DEI、社區）、G（公司治理：董事會、商業倫理、反貪腐、股東權利）。",
                ],
            },
            {
                "id": "ch1-sdgs",
                "heading": "二、聯合國永續發展目標 SDGs（C102）",
                "body": "2015 年聯合國通過《2030 永續發展議程》，取代先前的千禧年發展目標（MDGs），提出 17 項目標（SDGs）、169 項細項目標，核心精神為「不遺漏任何人（Leave No One Behind）」。",
                "table": {
                    "headers": ["常考編號", "目標名稱", "金融/企業連結重點"],
                    "rows": [
                        ["SDG 5", "性別平等", "董事會女性席次、同工同酬、DEI 指標"],
                        ["SDG 7", "可負擔的潔淨能源", "綠能投資、再生能源專案融資、RE100"],
                        ["SDG 8", "合適的工作與經濟成長", "供應鏈人權、反強迫勞動、中小企業普惠融資"],
                        ["SDG 12", "責任消費與生產", "循環經濟、廢棄物減量、永續供應鏈"],
                        ["SDG 13", "氣候行動", "減緩與調適策略、淨零承諾、SBTi"],
                        ["SDG 14 / 15", "水下生命 / 陸域生命", "海洋保育（藍色債券）、TNFD 生物多樣性"],
                    ],
                },
            },
            {
                "id": "ch1-intl-treaties",
                "heading": "三、氣候公約、巴黎協定與 COP28–29（C104）",
                "table": {
                    "headers": ["公約/會議", "核心制度與關鍵字", "高頻考場陷阱"],
                    "rows": [
                        ["1992 UNFCCC", "確立「共同但有區別的責任（CBDR）」原則；締約方會議稱 COP", "公約本身屬架構性，透過後續議定書訂定具體減排規範"],
                        ["1997 京都議定書", "首次具法律約束力之強制減排；三大彈性機制（ET、JI、CDM）", "僅規範已開發國家（附件一），未要求開發中國家減排"],
                        ["2015 巴黎協定", "控溫遠低於 2°C、努力 1.5°C；全體締約國皆須提交 NDC", "由下而上自主貢獻，每 5 年檢視並提高雄心"],
                        ["2021 COP26", "格拉斯哥氣候協議：逐步「減少」燃煤發電", "寫法是 phase down（減少），不是 phase out（完全淘汰）"],
                        ["2023 COP28", "首度完成全球盤點：2030 再生能源 3 倍、能源效率 2 倍", "呼籲能源系統「轉型脫離」化石燃料"],
                        ["2024 COP29", "通過巴黎協定第 6.4 條碳市場機制（PACM）；氣候資金目標每年 3,000 億美元", "2024 年底前原為千億美元目標，巴庫會議拉升至三千億"],
                    ],
                },
            },
            {
                "id": "ch1-eu",
                "heading": "四、歐盟三大綠色法規：EU Taxonomy、EU ETS、CBAM",
                "bullets": [
                    "歐盟永續分類標準（EU Taxonomy，2020 年 6 月發布、7 月生效）：定義永續經濟活動須同時符合「對六大環境目標至少一項有重大貢獻」、「不造成重大損害（DNSH）」與「符合最低社會保障」。",
                    "歐盟排放交易系統（EU ETS）：採「總量管制交易（Cap-and-Trade）」，企業在排放總量上限內可取得部分免費配額，超額須買配額、剩餘可出售。",
                    "歐盟碳邊境調整機制（CBAM）：俗稱「碳關稅」，管制鋼鐵、鋁、水泥、肥料、電力、氫六大產品；2026 年正式實施購買 CBAM 憑證，若原生產國「已支付外顯碳價（如碳稅/碳費）」可抵減差額。",
                ],
                "callout": {
                    "type": "warn",
                    "title": "高頻必考陷阱：建置碳交易平台的目的",
                    "body": "碳交易平台用於提供減量額度供需交易、產生具體碳價信號並引導企業逐步減碳，但絕非「讓企業完全靠買碳權取代實質減碳」。",
                },
            },
        ],
        "takeaways": [
            "涵蓋全體國家（含已開發與開發中國家）的氣候協議是《巴黎協定》，僅約束已開發國的是《京都議定書》。",
            "EU Taxonomy 六大環境目標只要「至少一項重大貢獻」＋ DNSH ＋ 最低社會保障即可。",
            "CBAM 憑證僅能抵減出口國實際支付的「外顯碳價」，自願性碳權不可用於抵減 CBAM。",
        ],
    },
    {
        "id": "ch2-taiwan-policy",
        "code": "Ch.2",
        "title": "臺灣淨零政策與氣候法制",
        "subject": "C1",
        "topicCodes": ["C103"],
        "readMinutes": 8,
        "summary": "釐清我國 2050 淨零轉型路徑、12 項關鍵戰略、主要部會權責分工，以及《氣候變遷因應法》下的碳費徵收、自主減量優惠費率與臺灣碳權交易所角色。",
        "diagramTitle": "圖 2-1：臺灣 2050 淨零轉型架構與《氣候變遷因應法》碳費邏輯",
        "diagramSvg": DIAGRAM_TAIWAN_NETZERO,
        "sections": [
            {
                "id": "ch2-netzero",
                "heading": "一、臺灣 2050 淨零排放路徑與 12 項關鍵戰略",
                "body": "國發會於 2022 年發布「臺灣 2050 淨零排放路徑及策略總說明」，架構為「四大轉型策略」（能源、產業、生活、社會）＋「兩大治理基礎」（科技研發、氣候法制），並輔以 12 項關鍵戰略（如風電/光電、氫能、前瞻能源、電力系統與儲能、節能、碳捕捉利用及封存、運具電動化、資源循環零廢棄、自然碳匯、淨零綠生活、綠色金融、公正轉型）。",
            },
            {
                "id": "ch2-climate-act",
                "heading": "二、《氣候變遷因應法》與碳費制度重點",
                "bullets": [
                    "2023 年修正公布《氣候變遷因應法》（前身為《溫室氣體減量及管理法》），正式將「2050 淨零排放」入法，主管機關提升為「環境部」（氣候變遷署）。",
                    "我國採「碳費」而非「碳稅」：由環境部徵收、撥入溫室氣體管理基金「專款專用」（非財政部統籌稅款）。",
                    "徵收對象：年排放量達 2.5 萬公噸 CO₂e 以上之電力業、燃氣供應業及製造業（含直接與用電間接排放）。",
                    "費率結構：一般費率 300 元／噸；提出並執行「自主減量計畫」達成指定目標者，享優惠費率 A（50 元，對齊國際 SBTi 產業標準）或 B（100 元，技術標竿）。",
                    "減量額度扣抵：可用自願減量取得之國內減量額度扣抵部分收費排放量（一般事業最高 10%；國際減量額度非高碳洩漏風險上限 5%）。",
                ],
                "callout": {
                    "type": "danger",
                    "title": "部會權責常考陷阱",
                    "body": "碳費主管機關是「環境部」（非財政部）；2050 淨零總路徑是「國發會」；上市櫃公司永續資訊揭露與綠色及轉型金融方案是「金管會」；能源配比與工廠輔導是「經濟部」。",
                },
            },
            {
                "id": "ch2-tcx",
                "heading": "三、臺灣碳權交易所與自願減量",
                "body": "由行政院國發基金與臺灣證券交易所共同出資設立「臺灣碳權交易所」（總部設於高雄），提供國內減量額度交易、國際碳權交易平台及減碳教育訓練。注意：碳權不能用來規避法定減量義務或宣稱「無條件碳中和」。",
            },
        ],
        "takeaways": [
            "四大轉型＝能源、產業、生活、社會；兩大治理基礎＝科技研發、氣候法制。",
            "碳費是「費」非「稅」，由環境部徵收並專款專用。",
            "一般費率 300 元，提自主減量計畫享 100 / 50 元優惠費率；起徵門檻 2.5 萬 tCO₂e。",
        ],
    },
    {
        "id": "ch3-intl-disclosure",
        "code": "Ch.3",
        "title": "國際永續資訊揭露準則",
        "subject": "C2",
        "topicCodes": ["C201"],
        "readMinutes": 11,
        "summary": "一次搞懂 GRI、SASB、TCFD、ISSB（IFRS S1/S2）、歐盟 CSRD/ESRS 與 GHG Protocol 範疇一二三之定位差異、受眾對象與「雙重重大性」核心觀念。",
        "diagramTitle": "圖 3-1：國際永續資訊揭露準則整合與重大性定位矩陣",
        "diagramSvg": DIAGRAM_INTL_DISCLOSURE,
        "sections": [
            {
                "id": "ch3-compare",
                "heading": "一、五大國際永續揭露準則總比較",
                "table": {
                    "headers": ["準則/機構", "重大性視角", "核心對象", "特色與最新進展"],
                    "rows": [
                        ["GRI", "衝擊重大性（由內而外）", "廣泛利害關係人", "分通用/行業/主題準則；新版 GRI 102 強化氣候轉型、調適與社會影響揭露"],
                        ["SASB", "財務重大性（由外而內）", "投資人與債權人", "涵蓋 77 項特定產業之量化永續會計指標，現已併入 ISSB 維護"],
                        ["TCFD", "氣候財務風險與機會", "投資人/金融監理", "治理、策略、風險管理、指標與目標四大支柱；2023 已併入 ISSB"],
                        ["IFRS S1 / S2", "單一財務重大性", "資本市場投資人", "ISSB 發布之全球基準：S1 一般永續、S2 氣候相關揭露（須含範疇一二三）"],
                        ["CSRD / ESRS", "雙重重大性（兩者兼具）", "投資人＋利害關係人", "歐盟指令，取代 NFRD，擴大揭露範圍並要求董事會多樣性與第三方確信"],
                    ],
                },
            },
            {
                "id": "ch3-tcfd",
                "heading": "二、TCFD 四大核心支柱（歷屆高頻必考！）",
                "bullets": [
                    "治理（Governance）：揭露「董事會對氣候相關風險與機會的監督情況」及「管理階層在評估與管理上的角色」。",
                    "策略（Strategy）：揭露短、中、長期氣候風險與機會、對業務／策略／財務規劃之衝擊，以及 2°C 以下（或 1.5°C）氣候情境韌性。",
                    "風險管理（Risk Management）：揭露辨識、評估與管理氣候風險的流程，以及如何整合至組織整體風險管理制度。",
                    "指標與目標（Metrics and Targets）：揭露用來評估氣候風險的指標、範疇一二三溫室氣體排放量與減量目標。",
                ],
                "callout": {
                    "type": "tip",
                    "title": "TCFD / IFRS S2 選項秒殺口訣",
                    "body": "題幹看到「董事會監督 / 管理階層職責」＝治理；看到「情境分析 / 財務衝擊 / 短中長期」＝策略；看到「整合進整體風控流程」＝風險管理；看到「範疇一二三排放數據與目標」＝指標與目標。",
                },
            },
            {
                "id": "ch3-ghg",
                "heading": "三、GHG Protocol 溫室氣體三大範疇",
                "bullets": [
                    "範疇一（Scope 1，直接排放）：企業擁有或控制之固定燃燒（鍋爐）、移動燃燒（公務車）、製程與逸散排放（冷媒、化糞池）。",
                    "範疇二（Scope 2，能源間接排放）：外購電力、蒸汽、熱能或冷卻所產生之間接排放（IFRS S2/環境部均列為必報）。",
                    "範疇三（Scope 3，其他間接排放）：上下游價值鏈 15 類排放，包含購買商品服務、上下游運輸、員工通勤、商務差旅、售出產品使用及廢棄處理，以及金融業最具代表性的「第 15 類：投資與融資組合排放（Financed Emissions）」。",
                ],
            },
        ],
        "takeaways": [
            "GRI 看衝擊重大性；SASB/ISSB 看財務重大性；歐盟 CSRD/ESRS 看雙重重大性。",
            "CSRD 係取代舊的 NFRD（非財務報告指令），並非 NFRD 取代 CSRD（注意題幹反話陷阱）。",
            "金融業的投融資碳排放屬於範疇三第 15 類（Category 15: Investments），也是 PCAF 計算核心。",
        ],
    },
    {
        "id": "ch4-tw-disclosure-assurance",
        "code": "Ch.4",
        "title": "臺灣永續揭露規範與第三方確信",
        "subject": "C2",
        "topicCodes": ["C202", "C203"],
        "readMinutes": 9,
        "summary": "掌握金管會上市櫃永續發展路徑圖、永續報告書、年報永續專章、2024 年修正之公開發行公司內控準則、接軌 IFRS 時程，以及 AA1000 與 TWSAE 3000 確信差異。",
        "diagramTitle": "圖 4-1：臺灣永續資訊揭露三大主軸與第三方確信準則對照",
        "diagramSvg": DIAGRAM_TW_DISCLOSURE,
        "sections": [
            {
                "id": "ch4-roadmap",
                "heading": "一、國內永續揭露規範與時程（C202）",
                "bullets": [
                    "上市櫃公司永續發展路徑圖：強制揭露「範疇一＋範疇二」溫室氣體盤查與確信資訊；依實收資本額（≥100 億及鋼鐵水泥業 → 50~100 億 → 50 億以下）分三階段推動，2027 年全體上市櫃完成盤查。",
                    "永續報告書編製與申報：自 114 年度（2025）起全面擴大至「全體上市櫃公司」（取消舊制 20 億元資本額門檻），每年須於 8 月底前申報。",
                    "年報氣候資訊專章：上市櫃公司股東會年報須揭露氣候相關風險與機會、治理、策略、風險管理、溫室氣體盤查等資訊（接軌 TCFD 與 IFRS S2）。",
                    "2024 年修正《公開發行公司建立內部控制制度處理準則》：將「永續資訊之管理」納入內控制度與年度稽核計畫，提升永續資訊之可靠性、及時性與透明性。",
                    "115 年新增《轉型計畫建議涵蓋事項》：企業若願意公開揭露轉型計畫，可於「年報、永續報告書、公司官網、證交所／櫃買中心 ESG 數位平台」四種形式揭露。",
                ],
                "table": {
                    "headers": ["接軌 IFRS S1/S2 階段", "適用上市櫃公司範圍", "首次適用會計年度"],
                    "rows": [
                        ["第一階段", "實收資本額達 100 億元以上", "2026 年（2027 年報揭露）"],
                        ["第二階段", "實收資本額 50 億以上未達 100 億元", "2027 年（2028 年報揭露）"],
                        ["第三階段", "其餘全體上市櫃公司", "2028 年（2029 年報揭露）"],
                    ],
                },
            },
            {
                "id": "ch4-assurance",
                "heading": "二、第三方確信與查證準則（C203）",
                "table": {
                    "headers": ["準則名稱", "適用對象/執行者", "關鍵重點"],
                    "rows": [
                        ["TWSAE 3000（原確信準則 1 號）", "會計師", "我國會計師執行非歷史性財務資訊（含永續報告書）確信之依據，對應國際 ISAE 3000"],
                        ["AA1000 AS v3", "驗證機構/確信人員", "依包容性、重大性、回應性、衝擊性四大原則；分 Type 1（原則）與 Type 2（原則＋績效數據）"],
                        ["ISO 14064-1 / 14064-3", "組織盤查 / 查驗機構", "14064-1 為組織盤查規範；14064-3 為溫室氣體主張查證與確證程序"],
                        ["ISO 14068-1 / 2026", "碳中和宣告", "正式取代已廢止之 PAS 2060；嚴禁只靠購買碳權宣稱碳中和"],
                    ],
                },
                "callout": {
                    "type": "tip",
                    "title": "有限確信 vs 合理確信",
                    "body": "合理確信採「正向結論」（確信程度高、查核程序較深）；有限確信採「消極／負面結論」（如「未發現重大不實表達」，成本較低，目前多數永續資訊先採有限確信）。",
                },
            },
        ],
        "takeaways": [
            "永續發展路徑圖規範的是「範疇一＋範疇二」盤查時程，不含強制範疇三。",
            "2024 年修正內控準則是為了「強化」（非鬆綁）永續資訊管理與稽核。",
            "會計師確信永續報告書依據 TWSAE 3000（確信準則 3000 號，對應國際 ISAE 3000）；驗證機構常用 AA1000。",
        ],
    },
    {
        "id": "ch5-risk-governance",
        "code": "Ch.5",
        "title": "永續風險管理與公司治理",
        "subject": "C3",
        "topicCodes": ["C301", "C302", "C303", "C304"],
        "readMinutes": 9,
        "summary": "掌握「綠天鵝」系統性風險、實體／轉型風險如何傳導為信用與市場風險、TNFD LEAP 方法論、社會面人權／DEI 風險，以及董事會監督與內部碳定價機制。",
        "diagramTitle": "圖 5-1：氣候／自然風險傳導至金融風險架構與 TNFD LEAP 流程",
        "diagramSvg": DIAGRAM_RISK_GOVERNANCE,
        "sections": [
            {
                "id": "ch5-overall-env",
                "heading": "一、綠天鵝事件與氣候／自然風險（C301–C302）",
                "bullets": [
                    "綠天鵝事件（Green Swan）：由國際清算銀行（BIS）提出，指極端氣候變遷引發具有高度不確定性與不可逆性的「系統性金融危機」。",
                    "實體風險（Physical Risk）：急性風險（颱風、豪雨淹水、野火、熱浪）與慢性風險（海平面上升、長期乾旱、氣溫緩升）。",
                    "轉型風險（Transition Risk）：政策與法規（課徵碳費、禁售燃油車）、技術（低碳技術淘汰舊設備）、市場（消費者轉向綠品）、聲譽（遭控漂綠）。",
                    "擱淺資產（Stranded Assets）：因氣候政策或轉型趨勢提前失去經濟價值、須大幅減損的資產（如未除役的燃煤電廠與高碳礦產）。",
                    "NGFS（央行與監理機關綠色金融網絡）：發布全球金融業常用之氣候情境（淨零 2050、延遲轉型、當前政策等），供銀行與保險業做氣候壓力測試。",
                ],
            },
            {
                "id": "ch5-tnfd",
                "heading": "二、自然相關財務揭露 TNFD 與 LEAP",
                "body": "TNFD 沿用 TCFD 的四大支柱（治理、策略、風險與衝擊管理、指標與目標），核心風險評估方法為 LEAP 四步驟：Locate（定位與自然之介面）、Evaluate（評估依賴與衝擊）、Assess（評量風險與機會）、Prepare（準備因應與揭露）。",
                "callout": {
                    "type": "tip",
                    "title": "TNFD 重大性定義參考基準（115-5 官方考題重點）",
                    "body": "若組織所在國家沒有對重大性的強制監管要求，TNFD 建議參考 ISSB（IFRS S1/S2）或 GRI 之重大性定義，依其報導對象與目的選擇。",
                },
            },
            {
                "id": "ch5-social-gov",
                "heading": "三、社會風險（C303）與治理風險／內部碳定價（C304）",
                "bullets": [
                    "社會風險（S）：人權盡職調查（HRDD）、多元平等共融（DEI）、職業安全衛生、供應鏈勞工權益（防強迫勞動／童工）、普惠金融與公平待客原則、資安與個資保護。",
                    "治理風險（G）：強化董事會獨立性與永續監督職能、設置永續發展委員會、高階主管薪酬與 ESG KPI 連結、誠信經營／反貪腐與吹哨者保護制度。",
                    "企業內部碳定價（Internal Carbon Pricing, ICP）：常見三種工具——「影子碳價（Shadow Price）」（用於投資評估試算、不實際扣款）、「內部碳費（Internal Carbon Fee）」（實際向各部門收取並成立減碳基金）、「隱含碳價（Implicit Price）」（從已實施之減碳投資成本反推每噸價格）。",
                ],
            },
        ],
        "takeaways": [
            "「綠天鵝」＝極端氣候引發之系統性金融危機（非環境抗議或鳥類死亡）。",
            "轉型風險口訣：「政、技、市、聲」（政策法規、技術、市場、聲譽）；實體風險分急性與慢性。",
            "TNFD LEAP＝Locate 定位 → Evaluate 評估 → Assess 評量 → Prepare 準備。",
        ],
    },
    {
        "id": "ch6-sustainable-finance-1",
        "code": "Ch.6",
        "title": "永續金融（上）：政策、評比與投資",
        "subject": "C4",
        "topicCodes": ["C401", "C402"],
        "readMinutes": 10,
        "summary": "深入解析 115 新版核心《綠色及轉型金融行動方案》、永續經濟活動認定參考指引第二版、主流 ESG 評比與指數，以及責任投資原則 PRI 與歐盟 SFDR 基金分類。",
        "diagramTitle": "圖 6-1：綠色及轉型金融行動方案六大面向、SFDR 與永續經濟活動四級判定",
        "diagramSvg": DIAGRAM_SUSTAINABLE_FINANCE_1,
        "sections": [
            {
                "id": "ch6-action-plan",
                "heading": "一、金管會《綠色及轉型金融行動方案》",
                "body": "金管會於 113 年 10 月發布，整合並延續「綠色金融行動方案 3.0」基礎，進一步納入「轉型金融」概念，分為六大推動面向（資金、揭露、資料、培力、生態、國際）：",
                "table": {
                    "headers": ["推動面向", "代表性具體措施（常考配對！）"],
                    "rows": [
                        ["資金", "建置我國綠色證券認證制度、推動轉型金融與永續發展債券、鼓勵保險資金投入綠能"],
                        ["揭露", "推動接軌 IFRS 永續揭露準則、強化 ESG 基金資訊揭露與防漂綠指引"],
                        ["資料", "精進永續經濟活動認定參考指引、建置金融業氣候實體風險資訊整合平台"],
                        ["培力", "推動「永續金融證照」（含本測驗）、金融業永續人才培訓"],
                        ["生態", "永續金融先行者聯盟、金融業淨零推動工作平台、精進永續金融評鑑"],
                        ["國際", "參與國際永續組織與評比、宣揚我國綠色及轉型金融成果"],
                    ],
                },
                "callout": {
                    "type": "warn",
                    "title": "115-3 真題陷阱提醒",
                    "body": "「綠色金融行動方案 3.0」的既定措施並「非」全數中止廢除，而是整合升級為「綠色及轉型金融行動方案」持續深化。",
                },
            },
            {
                "id": "ch6-ratings",
                "heading": "二、ESG 評比與永續指數（C401）",
                "bullets": [
                    "常見國際評比機構：MSCI ESG（AAA~CCC，著重財務重大性風險）、DJSI 道瓊永續指數（S&P CSA 問卷）、Sustainalytics（風險分數愈低愈好）、FTSE4Good 富時社會責任指數。",
                    "國內指數與評鑑：臺灣永續指數（FTSE4Good TIP Taiwan ESG Index）、金管會「永續金融評鑑」（涵蓋銀行、保險、證券投信業）、證交所「公司治理評鑑」（逐步升級為 ESG 評鑑）。",
                    "評級分歧（Rating Divergence）：各機構因「衡量範圍、指標權重、量化方式」不同，同一家企業在不同平台常出現評級差異，投資人須檢視方法論而非盲信單一分數。",
                ],
            },
            {
                "id": "ch6-investment",
                "heading": "三、永續投資策略、PRI 與歐盟 SFDR（C402）",
                "bullets": [
                    "聯合國責任投資原則（PRI）：全球資產擁有者與經理人自願簽署之六大原則（將 ESG 納入分析決策、成為積極所有權人、要求被投資實體揭露等）。",
                    "七大永續投資策略：負面/排除篩選（排除菸酒軍火煤炭）、正面/同業最佳（Best-in-Class）、規範基礎篩選、ESG 整合、永續主題投資、影響力投資（Impact Investing，兼顧財務報酬與可衡量社環效益）、企業議合與股東行動（Engagement）。",
                    "歐盟 SFDR（永續金融揭露規範）：針對投資公司、基金公司、保險公司等金融市場參與者，強制揭露永續風險政策、主要不利影響（PAIs）與產品分類：Article 6（一般）、Article 8（促進 E/S 特徵）、Article 9（以永續投資為明確目標＋DNSH）。",
                    "國內 ESG 基金揭露規範：須於公開說明書與投資人須知揭露投資策略、評比方法、風險警語，並定期檢視與揭露投資組合實際符合 ESG 之情形。",
                ],
            },
        ],
        "takeaways": [
            "綠色及轉型金融行動方案 6 面向口訣：「資、揭、資(料)、培、生、國」。",
            "SFDR 規範對象是「金融市場參與者」（基金/投信/保險等），不是個別散戶投資人。",
            "Article 9 基金最嚴格（深綠），以實現永續投資目標且無主要不利影響（PAIs）為要件。",
        ],
    },
    {
        "id": "ch7-sustainable-finance-2",
        "code": "Ch.7",
        "title": "永續金融（下）：債券、授信、保險與防漂綠",
        "subject": "C4",
        "topicCodes": ["C403", "C404", "C405", "C406"],
        "readMinutes": 10,
        "summary": "釐清五大永續債券（含 115 新版轉型債券）、赤道原則與 PRB 責任銀行原則、轉型授信審查指引、PSI 永續保險原則，以及金融機構防漂綠五大原則與案例。",
        "diagramTitle": "圖 7-1：五大永續發展債券結構比較與防漂綠五大原則",
        "diagramSvg": DIAGRAM_SUSTAINABLE_FINANCE_2,
        "sections": [
            {
                "id": "ch7-bonds",
                "heading": "一、永續籌資：五大永續發展債券（C403）",
                "body": "我國由證券櫃檯買賣中心（TPEx）訂定「永續發展債券作業要點」，對應國際 ICMA 原則，涵蓋五大類：",
                "bullets": [
                    "綠色債券（Green Bond）：募集資金 100% 用於具環境效益之投資計畫（再生能源、節能、綠建築等）。",
                    "社會責任債券（Social Bond）：募集資金 100% 用於具社會效益之投資計畫（可負擔醫療、社會住宅、創造就業等）。",
                    "可持續發展債券（Sustainability Bond）：資金同時用於綠色與社會效益投資計畫。",
                    "可持續發展連結債券（SLB）：不限制資金用途！改將「債券本息支付條件（如票面利率）」與發行人預設之永續績效目標（SPTs / KPI）相連結，未達標通常須加碼付息。",
                    "轉型債券（Transition Bond，115 新版重點）：專供高碳排產業在具「可信、科學化且有時程表之轉型計畫」下籌資減碳轉型。",
                ],
            },
            {
                "id": "ch7-lending",
                "heading": "二、永續授信：赤道原則、PRB 與轉型授信（C404）",
                "table": {
                    "headers": ["原則/商品", "核心特徵與考試關鍵點"],
                    "rows": [
                        ["赤道原則（Equator Principles）", "金融機構管理「大型專案融資」環境與社會風險之框架（依潛在衝擊分 A/B/C 三級，A 級最重大）"],
                        ["責任銀行原則（PRB）", "UNEP FI 制定，六大原則：一致性、影響與目標設定、客戶與顧客、利害關係人（須「主動」非被動）、治理與銀行文化、透明度與當責"],
                        ["綠色 / 社會責任貸款", "具「特定資金用途」，分別限定投入環境保護或社會基本必要服務"],
                        ["永續績效連結貸款（SLL）", "不限資金用途，融資利率／條件與企業達成永續績效目標（SPTs）連動"],
                        ["轉型金融 / 轉型授信審查", "協助高碳排企業訂定明確減碳路徑與 KPI（如鋼鐵高爐改電爐）；須具具體時程與第三方查核，不可只靠買碳權充數"],
                        ["PCAF（碳核算金融聯盟）", "提供金融機構計算與揭露投融資組合（範疇三第 15 類）溫室氣體排放量之方法學"],
                    ],
                },
            },
            {
                "id": "ch7-insurance",
                "heading": "三、永續保險（C405）",
                "bullets": [
                    "聯合國永續保險原則（PSI）四大原則：將 ESG 納入決策、與客戶及業務夥伴共同提升 ESG 意識、與政府監理及其他利害關係人合作、展現當責與透明度（定期公開進展）。",
                    "綠色保險商品：再生能源保險（離岸風電、太陽光電）、電動車專屬保險、綠建築保險、氣候／天氣參數型保險（Parametric Insurance，當雨量或風速達預設指標即快速理賠，毋須逐一查勘）。",
                ],
            },
            {
                "id": "ch7-greenwashing",
                "heading": "四、漂綠問題與《金融機構防漂綠參考指引》（C406）",
                "body": "金管會發布《金融機構防漂綠參考指引》，明確定義「漂綠」係指金融機構對其永續金融商品或服務提供令人誤解、誇大、無法清楚理解或缺乏證據支持之陳述。金融機構提供永續商品與服務須遵守五大原則：",
                "bullets": [
                    "1. 真實正確且有證據支持（不得僅憑模糊口號或未說明採碳抵換方式）。",
                    "2. 直接且易於理解（避免過度艱澀或誤導性術語）。",
                    "3. 不遺漏或隱藏重要訊息（正負面影響均須完整揭露）。",
                    "4. 比較方式公平且具意義。",
                    "5. 「定期」審視並維持其正確性（考題常改成「不定期」作為錯誤選項！）。",
                ],
            },
        ],
        "takeaways": [
            "有資金用途限制＝綠色/社會/可持續發展債券與貸款；不限用途看 KPI＝SLB 與 SLL。",
            "高碳排產業若有明確轉型路徑、年度減碳 KPI 與第三方查核，銀行可承作「轉型貸款」。",
            "防漂綠五大原則必須記熟「定期審視」、「不遺漏負面影響」、「放款採碳抵換須公開說明」。",
        ],
    },
    {
        "id": "ch8-115-sprint",
        "code": "Ch.8",
        "title": "115 新版 20% 必考重點與考場陷阱速記",
        "subject": "全範圍",
        "topicCodes": [],
        "readMinutes": 7,
        "summary": "專為考前最後衝刺打造：濃縮 115/6/1 新舊法規更迭對照表、歷屆重複率最高考點清單與常考英文縮寫一頁通。",
        "diagramTitle": "圖 8-1：115/6 改版亮點與歷屆最高頻四大考題速查卡",
        "diagramSvg": DIAGRAM_115_SPRINT,
        "sections": [
            {
                "id": "ch8-diff",
                "heading": "一、115/6/1 新舊法規與名詞差異對照表",
                "table": {
                    "headers": ["舊版說法（113–115-2 舊題可見）", "115 年新版標準說法", "考試留意重點"],
                    "rows": [
                        ["綠色金融行動方案 3.0", "綠色及轉型金融行動方案", "六大面向：資金、揭露、資料、培力、生態、國際（原措施整合升級而非全數中止）"],
                        ["永續經濟活動認定參考指引（第一版）", "永續經濟活動認定參考指引（第二版）", "擴大至 29 項一般＋14 項前瞻，新增「支持型經濟活動」（氫能、智慧電網、自然碳匯、新興水源）與「轉型中」判定（共 4 類：符合、轉型中、不符合、不適用）"],
                        ["碳中和 PAS 2060", "ISO 14068-1 / ISO 14068:2026", "PAS 2060 已廢止；強調減量優先、最後才抵換"],
                        ["資本額 20 億以上才編永續報告書", "全體上市櫃公司皆須編製", "114 年度起全面實施，年報另設永續/氣候專章"],
                        ["綠色/社會/SLB 三類債券", "新增「轉型債券」與轉型授信指引", "高碳排產業具可信轉型計畫＋KPI 可發行轉型債券或申貸轉型貸款"],
                    ],
                },
            },
            {
                "id": "ch8-acronyms",
                "heading": "二、高頻英文縮寫一頁速查",
                "table": {
                    "headers": ["縮寫", "中文名稱", "所屬範圍 / 一句話定位"],
                    "rows": [
                        ["UNFCCC", "聯合國氣候變遷綱要公約", "C104｜母公約，確立 CBDR 原則"],
                        ["CBAM", "歐盟碳邊境調整機制", "C104｜碳關稅，已付當地外顯碳價可抵減憑證"],
                        ["EU Taxonomy", "歐盟永續分類標準", "C104｜六大環境目標至少一項重大貢獻＋DNSH"],
                        ["ISSB / IFRS S1S2", "國際永續準則理事會", "C201｜單一財務重大性全球基準，S2 為氣候揭露"],
                        ["CSRD / ESRS", "歐盟企業永續報告指令", "C201｜取代 NFRD，採「雙重重大性」"],
                        ["TCFD / TNFD", "氣候 / 自然相關財務揭露", "C201/C302｜四大支柱相同；TNFD 用 LEAP"],
                        ["TWSAE 3000", "臺灣確信準則 3000 號", "C203｜會計師永續確信依據（對應 ISAE 3000）"],
                        ["SFDR", "歐盟永續金融揭露規範", "C402｜規範金融市場參與者；分 Art.6 / 8 / 9"],
                        ["SLB / SLL", "永續連結債券 / 貸款", "C403/C404｜不限用途，本息/條件連結 SPTs"],
                        ["PRI / PRB / PSI", "責任投資 / 責任銀行 / 永續保險", "C402/C404/C405｜三大 UNEP FI 自願性金融原則"],
                    ],
                },
            },
            {
                "id": "ch8-traps",
                "heading": "三、考場最後 3 分鐘防粗心檢核",
                "bullets": [
                    "看到否定詞（「何者有誤」、「不包含」、「最不適當」、「錯誤」）先圈起來再讀選項！",
                    "「甲乙丙丁」組合題常用排除法：先找最確定錯誤的陳述（如「全部免責」「僅靠買碳權」「不定期審視」「被動溝通」）即可直接刪去 2–3 個選項。",
                    "注意題目說的是「綠色」（環境效益）、「社會」（基本必要服務）還是「轉型」（高碳排具減碳路徑），別被關鍵字互換騙到。",
                    "本工作台點擊下方「立刻刷 115/6 新制真題」可立即演練 115-3～115-6 共 320 題最新官方原題。",
                ],
            },
        ],
        "takeaways": [
            "參考指引第二版支持型活動：「氫能應用、智慧電網系統、自然碳匯、新興水源開發」四項皆是！",
            "轉型計畫四種建議揭露形式：「年報、永續報告書、公司官網、ESG 數位平台」四項皆可！",
            "穩拿 70 分關鍵＝把 C1 基本概念、C2 揭露準則與 C4 永續金融（合計佔近 85%）徹底熟透。",
        ],
    },
]


def main() -> None:
    total_read = sum(c["readMinutes"] for c in CHAPTERS)
    payload = {
        "meta": {
            "generatedAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "title": "永續發展基礎能力測驗・零基礎完整講義",
            "subtitle": "對齊證基會 115 年版《永續發展相關規範與實務》4 大範圍 17 小節",
            "totalChapters": len(CHAPTERS),
            "totalReadMinutes": total_read,
        },
        "chapters": CHAPTERS,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote guide JSON: {OUT_JSON} ({len(CHAPTERS)} chapters, {total_read} min, {OUT_JSON.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
