/**
 * 永續發展基礎能力測驗・個人備考工作台
 * Editorial Financial Slate-Teal PWA workspace:
 * 9-chapter guide, focus/sheet drilling, 80-Q 90-min mock exam,
 * Leitner spaced repetition weakness tracker, GoodNotes A4 print & audit report.
 * Every layout class aligns 1:1 with Hallmark styles.css.
 */

import {
  EXAM_PRESETS,
  DOMAIN_NAMES,
  EDITION_LABELS,
  TAG_LABELS,
  ORG_LABELS,
  ALERT_LABELS,
  MOCK_DURATION_SEC,
  MOCK_TOTAL_QUESTIONS,
  MOCK_PASS_SCORE,
  gradeQuestion,
  updateMastery,
  evaluateMockExam,
  isDueForReview,
  filterQuestions,
  computeTopicDiagnostics,
  buildMockPaper,
  daysUntilDate,
  buildYamolSearchUrl,
} from './quiz-engine.js';
import {
  DEFAULT_ROOM_ID,
  createDefaultState,
  loadState,
  saveState,
  isValidRoomId,
  applyRecordWithDedup,
  toggleStar,
  isStarred,
  setNote,
  getNoteText,
  mergeState,
  encodeSyncCode,
  decodeSyncCode,
} from './storage.js';
import { createCloudSync } from './cloud-sync.js';

const $ = (sel) => document.querySelector(sel);
const esc = (str) =>
  String(str ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const LETTERS = ['A', 'B', 'C', 'D'];
const SHEET_PAGE_SIZE = 20;
const MOCK_SESSION_KEY = 'esg_basic_mock_session_v1';

const ICONS = {
  starOff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>',
  starOn: '<svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>',
  moon: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>',
  sun: '<circle cx="12" cy="12" r="5"></circle><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"></path>',
  print: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9V2h12v7"></path><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path><rect x="6" y="14" width="12" height="8"></rect></svg>',
  download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>',
  flag: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"></path><line x1="4" y1="22" x2="4" y2="15"></line></svg>',
  external: '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>',
};

const app = {
  bank: null,
  audit: null,
  guide: null,
  byKey: new Map(),
  state: loadState(),
  tab: 'guide',
  activeChapterId: 'ch0-roadmap',
  pendingScrollSectionId: '',
  resumeBannerText: '',
  guideObserver: null,
  guideScrollTimer: null,
  syncStatus: 'idle',
  syncDetail: '離線',
  cloudSync: null,
  filters: {
    domain: '',
    topic: '',
    topicCodes: [],
    tag: '',
    paperId: '',
    status: 'all',
    search: '',
    highFreqOnly: false,
    hasAlert: false,
  },
  filtered: [],
  focusIdx: 0,
  sheetPage: 0,
  drafts: {},
  submitted: {},
  revealed: {},
  queueTab: 'due',
  mockPaperSelect: 'esg-115-6',
  mock: null,
  mockTimer: null,
  mockPendingSubmit: false,
  exportOpts: {
    scope: 'wrongAndStar',
    separateKey: true,
    handwriteBox: true,
    includeNotes: true,
    onlyHighFreq: false,
  },
};

let toastTimer = null;
function showToast(msg, duration = 2600) {
  const el = $('#toast');
  if (!el) return;
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.hidden = true;
  }, duration);
}

function persist(pushToCloud = true) {
  app.state.updatedAt = Date.now();
  saveState(app.state);
  if (pushToCloud && app.cloudSync) {
    app.cloudSync.schedulePush();
  }
}

function recordTabAndPracticeResume() {
  const curQ = app.filtered[app.focusIdx];
  app.state.resume = {
    lastTab: app.tab,
    practiceKey: curQ ? curQ.k : (app.state.resume.practiceKey || ''),
    practiceFilters: { ...app.filters, topicCodes: [...(app.filters.topicCodes || [])] },
    sheetPage: app.sheetPage,
    updatedAt: Date.now(),
  };
  persist();
}

function saveReadingPos(chapterId, sectionId = '') {
  app.state.reading = {
    ...(app.state.reading || {}),
    lastChapterId: chapterId,
    lastSectionId: sectionId,
    completedChapters: (app.state.reading && app.state.reading.completedChapters) || {},
    updatedAt: Date.now(),
  };
  persist();
}

function updateSyncUi() {
  const btn = $('#btnSync');
  const txt = $('#syncStatusText');
  const modalStatus = $('#syncModalStatus');
  if (txt) txt.textContent = app.syncDetail || '同步';
  if (btn) btn.dataset.syncState = app.syncStatus || 'idle';
  if (modalStatus) {
    modalStatus.textContent = `${app.syncDetail || '本機'}（房號：${app.state.settings.roomId || DEFAULT_ROOM_ID}）`;
  }
}

function currentFilters() {
  return {
    domain: app.filters.domain,
    edition: app.state.settings.edition,
    topic: app.filters.topic,
    topicCodes: app.filters.topicCodes,
    tag: app.filters.tag,
    paperId: app.filters.paperId,
    status: app.filters.status,
    search: app.filters.search,
    highFreqOnly: app.filters.highFreqOnly,
    hasAlert: app.filters.hasAlert,
    dedup: app.state.settings.dedup,
    hideSuperseded: app.state.settings.hideSuperseded,
  };
}

function recomputeFiltered(resetIndex = false) {
  if (!app.bank) return;
  app.filtered = filterQuestions(app.bank.questions, currentFilters(), app.state);
  if (resetIndex) {
    app.focusIdx = 0;
    app.sheetPage = 0;
  } else {
    if (app.focusIdx >= app.filtered.length) app.focusIdx = Math.max(0, app.filtered.length - 1);
    const maxPage = Math.max(0, Math.ceil(app.filtered.length / SHEET_PAGE_SIZE) - 1);
    if (app.sheetPage > maxPage) app.sheetPage = maxPage;
  }
}

function syncUrl() {
  const params = new URLSearchParams();
  if (app.tab !== 'guide') params.set('tab', app.tab);
  if (app.tab === 'guide' && app.activeChapterId !== 'ch0-roadmap') params.set('ch', app.activeChapterId);
  if (app.filters.domain) params.set('dm', app.filters.domain);
  if (app.filters.topic) params.set('tp', app.filters.topic);
  if (app.filters.paperId) params.set('paper', app.filters.paperId);
  const qs = params.toString();
  const next = `${location.pathname}${qs ? `?${qs}` : ''}`;
  if (location.pathname + location.search !== next) {
    history.replaceState(null, '', next);
  }
}

function readUrlParams() {
  const params = new URLSearchParams(location.search);
  const hasExplicitTab = params.has('tab') || params.has('ch');
  if (params.has('tab') && ['guide', 'practice', 'mock', 'weakness', 'export'].includes(params.get('tab'))) {
    app.tab = params.get('tab');
  } else if (!hasExplicitTab && app.state.resume && ['guide', 'practice', 'mock', 'weakness', 'export'].includes(app.state.resume.lastTab)) {
    app.tab = app.state.resume.lastTab;
  }
  if (params.has('ch')) app.activeChapterId = params.get('ch');
  else if (app.state.reading && app.state.reading.lastChapterId) {
    app.activeChapterId = app.state.reading.lastChapterId;
    app.pendingScrollSectionId = app.state.reading.lastSectionId || '';
    if (app.activeChapterId !== 'ch0-roadmap' || app.pendingScrollSectionId) {
      app.resumeBannerText = '已自動為你接續上次的閱讀位置';
    }
  }
  if (params.has('dm')) app.filters.domain = params.get('dm');
  if (params.has('tp')) app.filters.topic = params.get('tp');
  if (params.has('paper')) app.filters.paperId = params.get('paper');

  if (!params.has('dm') && !params.has('tp') && !params.has('paper') && app.state.resume && app.state.resume.practiceFilters) {
    const pf = app.state.resume.practiceFilters;
    app.filters = {
      domain: pf.domain || '',
      topic: pf.topic || '',
      topicCodes: Array.isArray(pf.topicCodes) ? [...pf.topicCodes] : [],
      tag: pf.tag || '',
      paperId: pf.paperId || '',
      status: pf.status || 'all',
      search: '',
      highFreqOnly: Boolean(pf.highFreqOnly),
      hasAlert: Boolean(pf.hasAlert),
    };
  }
}

function effectiveTheme() {
  const mode = app.state.settings.theme;
  if (mode === 'light' || mode === 'dark') return mode;
  return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function applyTheme() {
  const mode = app.state.settings.theme;
  if (mode === 'light' || mode === 'dark') {
    document.documentElement.dataset.theme = mode;
  } else {
    delete document.documentElement.dataset.theme;
  }
  const icon = $('#themeIcon');
  if (icon) icon.innerHTML = effectiveTheme() === 'dark' ? ICONS.sun : ICONS.moon;
}

function updateTopbar() {
  document.querySelectorAll('.nav-tab').forEach((btn) => {
    btn.setAttribute('aria-selected', String(btn.dataset.tab === app.tab));
  });
  const shortEl = $('#examLabelShort');
  const daysEl = $('#examDays');
  if (shortEl && daysEl) {
    const label = app.state.settings.examLabel || '目標日';
    shortEl.textContent = label.replace(/年第(\d+)次/, '-$1').replace(/[（()）]/g, ' ').trim();
    const d = daysUntilDate(app.state.settings.examDate);
    if (d === null) daysEl.textContent = '設定日期';
    else if (d > 0) daysEl.textContent = `D-${d}`;
    else if (d === 0) daysEl.textContent = '今日應試';
    else daysEl.textContent = `已過 ${Math.abs(d)} 天`;
  }
}

function computeOverviewStats() {
  const base = app.bank.questions.filter((q) => !app.state.settings.dedup || q.canonical);
  let pureRight = 0;
  let pureWrong = 0;
  let dueCount = 0;
  let attempted = 0;
  const now = Date.now();

  for (const q of base) {
    const rec = app.state.records[q.k];
    if (!rec) continue;
    if ((rec.attempts || 0) > 0) attempted += 1;
    pureRight += rec.rightCount || 0;
    pureWrong += rec.wrongCount || 0;
    if (isDueForReview(rec, now)) dueCount += 1;
  }
  const pureTotal = pureRight + pureWrong;
  const accuracy = pureTotal > 0 ? `${Math.round((pureRight / pureTotal) * 100)}%` : '—';
  return { total: base.length, attempted, accuracy, dueCount };
}

function formatTimer(sec) {
  const s = Math.max(0, Math.floor(sec));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
}

/* ── Shared Question Card Renderer ───────────────────────── */
function renderQuestionCard(q, displayNum, opts = {}) {
  const mockMode = Boolean(opts.mockMode);
  const draft = mockMode ? (opts.mockAnswer || '') : (app.drafts[q.k] || '');
  const submitted = mockMode ? null : (app.submitted[q.k] || null);
  const revealed = mockMode ? false : Boolean(app.revealed[q.k]);
  const locked = Boolean(submitted);
  const starred = isStarred(app.state, q.k);
  const flagged = Boolean(opts.mockFlagged);
  const rec = app.state.records[q.k];
  const noteText = getNoteText(app.state, q.k);
  const validList = Array.isArray(q.va) && q.va.length > 0 ? q.va : [q.a];

  const chips = [
    `<span class="q-num-badge">Q${displayNum}</span>`,
    `<span class="tag-chip is-official">${esc(ORG_LABELS[q.org] || q.org)}</span>`,
    `<span class="tag-chip">${esc(q.ptitle)} #${q.n}</span>`,
    q.edition === '115-new'
      ? '<span class="tag-chip is-new-ed">115/6 新制</span>'
      : '<span class="tag-chip">115/6 前</span>',
    `<span class="tag-chip mono">${esc(q.tp.split(' ')[0])}</span>`,
    `<span class="tag-chip">${esc(q.tp.replace(/^C\d+\s+/, ''))}</span>`,
  ];
  if (q.dupCount >= 1) {
    chips.push(`<span class="tag-chip is-freq">歷屆重複 ${q.dupCount + 1} 次</span>`);
  }
  if (validList.length > 1) {
    chips.push(`<span class="tag-chip is-warn">官方多解：${esc(validList.join('/'))}</span>`);
  }
  if (!mockMode && rec && rec.mastery >= 3) {
    chips.push('<span class="tag-chip is-official">已熟練</span>');
  } else if (!mockMode && rec && rec.wrongCount > 0) {
    chips.push(`<span class="tag-chip is-danger">曾錯 ${rec.wrongCount} 次</span>`);
  }

  const alertsHtml = (!mockMode && q.alerts && q.alerts.length > 0)
    ? q.alerts.map((al) => `
      <div class="alert-band ${al.code === 'official_revised_answer' ? 'is-danger' : ''}" role="note">
        <strong>${esc(ALERT_LABELS[al.code] || al.code)}：${esc(al.title)}</strong>
        ${esc(al.detail)}
      </div>`).join('')
    : '';

  const optionsHtml = q.o.map((optText, i) => {
    const letter = LETTERS[i];
    const isPicked = draft === letter;
    const isValidAns = validList.includes(letter);
    const cls = ['opt-btn'];
    if (isPicked && !submitted && !revealed) cls.push('is-selected');
    if (submitted || revealed) {
      if (isValidAns) cls.push('is-correct');
      else if (isPicked && !isValidAns) cls.push('is-wrong');
    }
    const actionAttr = mockMode ? 'mockPick' : 'pick';
    return `
      <button type="button" class="${cls.join(' ')}" data-action="${actionAttr}" data-k="${esc(q.k)}" data-o="${letter}" ${locked ? 'disabled' : ''} aria-pressed="${isPicked}">
        <span class="opt-key">${letter}</span>
        <span>${esc(optText)}</span>
      </button>`;
  }).join('');

  const showExpl = !mockMode && (submitted || revealed);
  let verdictHtml = '';
  if (submitted) {
    if (submitted.outcome === 'correct') verdictHtml = `<span class="result-note is-right">作答正確 — 官方解答：${esc(submitted.expected)}</span>`;
    else if (submitted.outcome === 'peeked') verdictHtml = `<span class="result-note is-peeked">已先檢視解答（不計入純答對率）— 官方解答：${esc(submitted.expected)}</span>`;
    else verdictHtml = `<span class="result-note is-wrong">作答錯誤（你選 ${esc(submitted.selected)}，官方解答：${esc(submitted.expected)}）— 已排入今日複習</span>`;
  } else if (revealed) {
    verdictHtml = `<span class="result-note is-peeked">官方解答：${esc(validList.join(' / '))}（本題已標記為偷看，不會提升熟練度）</span>`;
  }

  const yamolUrl = buildYamolSearchUrl(q.q);
  const explHtml = showExpl
    ? `
      <div class="exp-panel">
        <div class="exp-title">${verdictHtml}</div>
        <div>${esc(q.ex || '尚無解析資料，可點擊下方按鈕至阿摩討論區查詢口訣。')}</div>
        <div class="expl-footer-row">
          <span style="font-size: var(--text-xs); color: var(--color-muted);">來源：${esc(ORG_LABELS[q.org] || q.org)} ${esc(q.ptitle)} 第 ${q.n} 題${q.dupPeers && q.dupPeers.length ? `｜同群組另見於 ${esc(q.dupPeers.join('、'))}` : ''}</span>
          <a class="yamol-link-btn" href="${esc(yamolUrl)}" target="_blank" rel="noopener">
            <span>在阿摩查詢口訣／討論</span>${ICONS.external}
          </a>
        </div>
      </div>`
    : '';

  const noteBoxHtml = !mockMode
    ? `
      <div class="note-box">
        <label for="note-${esc(q.k)}">個人筆記（自動保存並雲端同步）</label>
        <textarea id="note-${esc(q.k)}" class="field-textarea" data-note-for="${esc(q.k)}" placeholder="記錄法規對照、易混淆選項或自己的口訣…">${esc(noteText)}</textarea>
      </div>`
    : '';

  const actionsHtml = mockMode
    ? `
      <div class="q-actions">
        <div class="q-actions-left">
          <button type="button" class="btn btn-sm ${flagged ? 'btn-primary' : ''}" data-action="mockFlag" data-k="${esc(q.k)}">${ICONS.flag}<span>${flagged ? '已標記待覆查' : '標記待覆查'}</span></button>
        </div>
        <div class="q-actions-right">
          <button type="button" class="btn btn-sm" data-action="mockPrev" ${opts.isFirst ? 'disabled' : ''}>上一題</button>
          <button type="button" class="btn btn-primary btn-sm" data-action="mockNext" ${opts.isLast ? 'disabled' : ''}>下一題</button>
        </div>
      </div>`
    : `
      <div class="q-actions">
        <div class="q-actions-left">
          ${!submitted
            ? `<button type="button" class="btn btn-primary" data-action="submitQ" data-k="${esc(q.k)}" ${!draft ? 'disabled' : ''}>提交作答</button>
               <button type="button" class="btn" data-action="revealQ" data-k="${esc(q.k)}">直接看答案</button>`
            : `<button type="button" class="btn" data-action="retryQ" data-k="${esc(q.k)}">重新練習</button>`}
          <button type="button" class="btn btn-sm" data-action="starQ" data-k="${esc(q.k)}" aria-pressed="${starred}">
            ${starred ? ICONS.starOn : ICONS.starOff}<span>${starred ? '已加星' : '加星'}</span>
          </button>
        </div>
        <div class="q-actions-right">
          ${opts.showFocusNav ? `
            <button type="button" class="btn btn-sm" data-action="prevQ" ${opts.isFirst ? 'disabled' : ''}>上一題</button>
            <button type="button" class="btn btn-primary btn-sm" data-action="nextQ" ${opts.isLast ? 'disabled' : ''}>下一題</button>` : ''}
        </div>
      </div>`;

  return `
    <article class="q-card" id="qcard-${esc(q.k)}">
      <h2 class="q-stem">${esc(q.q)}</h2>
      <div class="q-meta-row">${chips.join('')}</div>
      ${alertsHtml}
      <div class="opt-list">${optionsHtml}</div>
      ${actionsHtml}
      ${explHtml}
      ${noteBoxHtml}
    </article>`;
}

/* ── View 0: 9-Chapter Core Study Guide ──────────────────── */
function renderGuideView() {
  if (!app.guide || !Array.isArray(app.guide.chapters)) {
    return '<div class="state-box"><h3>核心講義載入中</h3><p>正在讀取 115 年版 9 章完整講義與向量圖解。</p></div>';
  }
  const chapters = app.guide.chapters;
  const idx = Math.max(0, chapters.findIndex((c) => c.id === app.activeChapterId));
  const ch = chapters[idx];
  const prevCh = idx > 0 ? chapters[idx - 1] : null;
  const nextCh = idx < chapters.length - 1 ? chapters[idx + 1] : null;
  const completedMap = (app.state.reading && app.state.reading.completedChapters) || {};
  const isDone = Boolean(completedMap[ch.id] && completedMap[ch.id].done);
  const doneCount = chapters.filter((c) => completedMap[c.id] && completedMap[c.id].done).length;

  const tocHtml = chapters
    .map((c) => {
      const done = Boolean(completedMap[c.id] && completedMap[c.id].done);
      return `<button type="button" class="guide-toc-btn" data-guide-ch="${esc(c.id)}" aria-current="${c.id === ch.id}">
        <span class="guide-toc-code">${esc(c.code)}</span>
        <span>${esc(c.title)}</span>
        <span class="guide-toc-done">${done ? '已讀' : ''}</span>
      </button>`;
    })
    .join('');

  const sectionsHtml = ch.sections
    .map((s) => {
      const bodyHtml = s.body ? `<p>${esc(s.body)}</p>` : '';
      const bulletsHtml = s.bullets
        ? `<ul class="guide-bullets">${s.bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>`
        : '';
      const tableHtml = s.table
        ? `<div class="table-scroll"><table class="data-table"><thead><tr>${s.table.headers.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${s.table.rows.map((row) => `<tr>${row.map((cell) => `<td>${esc(cell)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
        : '';
      const calloutHtml = s.callout
        ? `<div class="guide-callout ${s.callout.type === 'warn' ? 'is-warn' : s.callout.type === 'danger' ? 'is-danger' : ''}"><strong>${esc(s.callout.title)}</strong><p style="margin: 0; font-size: var(--text-sm);">${esc(s.callout.body)}</p></div>`
        : '';
      return `<section class="guide-section" id="${esc(s.id)}" data-sec-id="${esc(s.id)}">
        <h3>${esc(s.heading)}</h3>
        ${bodyHtml}
        ${bulletsHtml}
        ${tableHtml}
        ${calloutHtml}
      </section>`;
    })
    .join('');

  const resumeBannerHtml = app.resumeBannerText
    ? `<div class="guide-resume-bar" role="status">
        <span>${esc(app.resumeBannerText)}</span>
        <button type="button" class="btn btn-sm" data-action="dismissResume">知道了</button>
      </div>`
    : '';

  const drillBtnHtml =
    ch.id === 'ch8-115-sprint'
      ? `<button type="button" class="btn btn-primary btn-sm" data-action="drillChapter" data-ch-id="${esc(ch.id)}" data-codes="">立刻刷 115/6 新制真題（320 題）</button>`
      : ch.topicCodes && ch.topicCodes.length > 0
      ? `<button type="button" class="btn btn-primary btn-sm" data-action="drillChapter" data-ch-id="${esc(ch.id)}" data-codes="${esc(ch.topicCodes.join(','))}">立刻刷本章真題</button>`
      : `<button type="button" class="btn btn-primary btn-sm" data-tab="practice">前往專注刷題</button>`;

  return `
    <div class="view-head">
      <h1>永續發展基礎能力・零基礎完整講義</h1>
      <div class="view-meta">
        <span class="meta-stat">閱讀進度 <strong>${doneCount} / ${chapters.length}</strong> 章</span>
        <a class="btn btn-sm" href="docs/永續發展基礎能力測驗_零基礎完整講義.pdf" download>
          ${ICONS.download}<span>下載完整講義 PDF</span>
        </a>
      </div>
    </div>

    ${resumeBannerHtml}

    <div class="guide-layout">
      <aside class="guide-toc" aria-label="講義目錄">
        <h2 class="guide-toc-head">章節目錄（9 章・對齊 115 新版）</h2>
        <div class="guide-toc-list">${tocHtml}</div>
        <div style="border-top: var(--rule-hair) solid var(--color-rule); padding-top: var(--space-xs); font-size: var(--text-xs); color: var(--color-muted); line-height: 1.5;">
          系統會自動記憶上次閱讀章節與段落，並透過獨立房號同步至手機與 iPad。
        </div>
      </aside>

      <article class="guide-article">
        <div class="guide-ch-head">
          <h2>${esc(ch.code)} ${esc(ch.title)}</h2>
          <div class="q-meta-row" style="border-bottom: 0; padding-bottom: 0; margin-bottom: var(--space-xs);">
            <span class="tag-chip is-official">${esc(ch.subject)}</span>
            ${(ch.topicCodes || []).map((tc) => `<span class="tag-chip mono">${esc(tc)}</span>`).join('')}
            <span class="tag-chip">建議閱讀 ${ch.readMinutes} 分鐘</span>
          </div>
          <p class="guide-summary">${esc(ch.summary)}</p>
        </div>

        <figure class="guide-diagram">
          ${ch.diagramSvg}
          <figcaption>${esc(ch.diagramTitle)}</figcaption>
        </figure>

        ${sectionsHtml}

        <div class="guide-takeaways">
          <h3>本章考前速記重點</h3>
          <ul>${(ch.takeaways || []).map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
        </div>

        <div class="guide-nav-footer">
          <div style="display: flex; gap: var(--space-xs); flex-wrap: wrap;">
            <button type="button" class="btn btn-sm ${isDone ? 'btn-primary' : ''}" data-action="toggleGuideDone" data-ch="${esc(ch.id)}" aria-pressed="${isDone}">${isDone ? '已完成本章閱讀' : '標記本章已讀完'}</button>
            ${drillBtnHtml}
          </div>
          <div style="display: flex; gap: var(--space-xs); flex-wrap: wrap;">
            ${prevCh ? `<button type="button" class="btn btn-sm" data-guide-ch="${esc(prevCh.id)}">上一章</button>` : ''}
            ${nextCh ? `<button type="button" class="btn btn-sm" data-guide-ch="${esc(nextCh.id)}">下一章：${esc(nextCh.code)}</button>` : ''}
          </div>
        </div>
      </article>
    </div>`;
}

function disconnectGuideObserver() {
  if (app.guideObserver) {
    app.guideObserver.disconnect();
    app.guideObserver = null;
  }
}

function attachGuideObserver() {
  disconnectGuideObserver();
  if (app.tab !== 'guide') return;
  const sections = document.querySelectorAll('.guide-section[data-sec-id]');
  if (!sections.length || typeof IntersectionObserver === 'undefined') return;

  if (app.pendingScrollSectionId) {
    const target = document.getElementById(app.pendingScrollSectionId);
    app.pendingScrollSectionId = '';
    if (target) {
      setTimeout(() => target.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80);
      if (app.resumeBannerText) showToast(app.resumeBannerText);
    }
  }

  app.guideObserver = new IntersectionObserver(
    (entries) => {
      const visible = entries.find((en) => en.isIntersecting);
      if (!visible) return;
      const secId = visible.target.dataset.secId;
      if (secId && secId !== app.state.reading.lastSectionId) {
        clearTimeout(app.guideScrollTimer);
        app.guideScrollTimer = setTimeout(() => {
          saveReadingPos(app.activeChapterId, secId);
        }, 450);
      }
    },
    { rootMargin: '-18% 0px -60% 0px', threshold: 0.05 }
  );
  sections.forEach((el) => app.guideObserver.observe(el));
}

/* ── View 1: Practice Workspace ──────────────────────────── */
function renderPracticeView() {
  const stats = computeOverviewStats();
  const baseQs = app.bank.questions.filter((q) => !app.filters.domain || q.sj === app.filters.domain);
  const topics = [...new Set(baseQs.map((q) => q.tp))].sort((a, b) => a.localeCompare(b));
  const papers = app.bank.papers;

  const domainPills = [
    { key: '', label: '全部領域' },
    ...Object.entries(DOMAIN_NAMES).map(([k, v]) => ({ key: k, label: `${k} ${v}` })),
  ]
    .map(
      (b) => `<button type="button" class="subject-pill" data-dm="${esc(b.key)}" aria-pressed="${app.filters.domain === b.key}">${esc(b.label)}</button>`
    )
    .join('');

  const railDots = app.filtered
    .map((q, idx) => {
      const rec = app.state.records[q.k];
      const sub = app.submitted[q.k];
      const cls = ['q-dot'];
      if (sub) cls.push(sub.outcome === 'correct' ? 'is-right' : sub.outcome === 'wrong' ? 'is-wrong' : 'is-peeked');
      else if (rec && rec.attempts > 0) {
        cls.push(rec.lastOutcome === 'correct' ? 'is-right' : rec.lastOutcome === 'wrong' ? 'is-wrong' : 'is-peeked');
      }
      if (app.state.settings.viewMode === 'focus' && idx === app.focusIdx) cls.push('is-current');
      return `<button type="button" class="${cls.join(' ')}" data-action="jumpQ" data-idx="${idx}" aria-label="第 ${idx + 1} 題">${idx + 1}</button>`;
    })
    .join('');

  const activeAdvCount = [
    Boolean(app.filters.paperId),
    Boolean(app.filters.topic),
    Boolean(app.filters.tag),
    app.filters.status !== 'all',
    Boolean(app.filters.highFreqOnly),
    Boolean(app.filters.hasAlert),
    !app.state.settings.dedup,
    !app.state.settings.hideSuperseded,
    app.filters.topicCodes.length > 0,
  ].filter(Boolean).length;

  let mainBodyHtml = '';
  if (app.filtered.length === 0) {
    mainBodyHtml = `
      <div class="state-box">
        <h3>目前篩選條件下沒有題目</h3>
        <p>可清除篩選條件或切換至「全部 10 份官方真題」繼續練習。</p>
        <div style="display: flex; gap: var(--space-xs); flex-wrap: wrap; justify-content: center;">
          <button type="button" class="btn btn-primary btn-sm" data-action="clearFilters">清除篩選條件</button>
          <button type="button" class="btn btn-sm" data-action="showAllEditions">顯示全部 10 份真題</button>
        </div>
      </div>`;
  } else if (app.state.settings.viewMode === 'focus') {
    const q = app.filtered[app.focusIdx];
    mainBodyHtml = renderQuestionCard(q, app.focusIdx + 1, {
      showFocusNav: true,
      isFirst: app.focusIdx === 0,
      isLast: app.focusIdx === app.filtered.length - 1,
    });
  } else {
    const totalPages = Math.ceil(app.filtered.length / SHEET_PAGE_SIZE);
    const start = app.sheetPage * SHEET_PAGE_SIZE;
    const slice = app.filtered.slice(start, start + SHEET_PAGE_SIZE);
    mainBodyHtml = `
      <div>
        ${slice.map((q, i) => renderQuestionCard(q, start + i + 1, { showFocusNav: false })).join('')}
      </div>
      <div class="pager">
        <button type="button" class="btn btn-sm" data-action="sheetPrev" ${app.sheetPage === 0 ? 'disabled' : ''}>上一頁</button>
        <span class="meta-stat">第 <strong>${app.sheetPage + 1} / ${totalPages}</strong> 頁（共 ${app.filtered.length} 題）</span>
        <button type="button" class="btn btn-sm" data-action="sheetNext" ${app.sheetPage >= totalPages - 1 ? 'disabled' : ''}>下一頁</button>
      </div>`;
  }

  return `
    <div class="view-head">
      <h1>專注刷題工作台</h1>
      <div class="view-meta">
        <span class="meta-stat">篩選結果 <strong>${app.filtered.length}</strong> 題</span>
        <span class="meta-stat">總進度 <strong>${stats.attempted} / ${stats.total}</strong></span>
        <span class="meta-stat">純答對率 <strong>${stats.accuracy}</strong></span>
        <span class="meta-stat">到期複習 <strong>${stats.dueCount}</strong></span>
      </div>
    </div>

    <div class="filter-bar" aria-label="主要篩選條件">
      <div class="subject-pills" role="group" aria-label="四大官方領域">${domainPills}</div>
      <select id="selEdition" class="field-select" style="width: auto; max-width: 245px;" aria-label="版本範圍">
        ${Object.entries(EDITION_LABELS).map(([k, v]) => `<option value="${k}" ${app.state.settings.edition === k ? 'selected' : ''}>${v}</option>`).join('')}
      </select>
      <input type="search" id="inpSearch" class="field-input search-input" value="${esc(app.filters.search)}" placeholder="搜尋關鍵字（如 CBAM、SFDR、漂綠）…" aria-label="搜尋題目">
      <button type="button" class="toggle-chip" data-toggle="viewMode" aria-pressed="${app.state.settings.viewMode === 'sheet'}">${app.state.settings.viewMode === 'focus' ? '整卷清單' : '單題專注'}</button>
    </div>

    <details class="adv-filters" ${activeAdvCount > 0 ? 'open' : ''}>
      <summary>
        <span>進階篩選：試卷 / 17 小節 / 高頻重複 / 法規警示</span>
        ${activeAdvCount > 0 ? `<span class="tag-chip is-official">已套用 ${activeAdvCount} 項條件</span>` : ''}
      </summary>
      <div class="adv-grid">
        <div class="field-group">
          <label for="selPaper">指定官方試卷</label>
          <select id="selPaper" class="field-select">
            <option value="">全部官方試卷</option>
            ${papers.map((p) => `<option value="${esc(p.id)}" ${app.filters.paperId === p.id ? 'selected' : ''}>${esc(p.shortTitle)}</option>`).join('')}
          </select>
        </div>
        <div class="field-group">
          <label for="selTopic">官方 17 小節</label>
          <select id="selTopic" class="field-select">
            <option value="">全部 17 小節</option>
            ${topics.map((t) => `<option value="${esc(t)}" ${app.filters.topic === t ? 'selected' : ''}>${esc(t)}</option>`).join('')}
          </select>
        </div>
        <div class="field-group">
          <label for="selTag">主題標籤</label>
          <select id="selTag" class="field-select">
            <option value="">全部標籤</option>
            ${Object.entries(TAG_LABELS).map(([k, v]) => `<option value="${k}" ${app.filters.tag === k ? 'selected' : ''}>${v}</option>`).join('')}
          </select>
        </div>
        <div class="field-group">
          <label for="selStatus">作答狀態</label>
          <select id="selStatus" class="field-select">
            <option value="all" ${app.filters.status === 'all' ? 'selected' : ''}>所有狀態</option>
            <option value="unseen" ${app.filters.status === 'unseen' ? 'selected' : ''}>尚未作答</option>
            <option value="due" ${app.filters.status === 'due' ? 'selected' : ''}>今日到期複習</option>
            <option value="wrong" ${app.filters.status === 'wrong' ? 'selected' : ''}>曾經答錯</option>
            <option value="starred" ${app.filters.status === 'starred' ? 'selected' : ''}>星號重點</option>
            <option value="hasNote" ${app.filters.status === 'hasNote' ? 'selected' : ''}>含個人筆記</option>
            <option value="mastered" ${app.filters.status === 'mastered' ? 'selected' : ''}>已熟練</option>
          </select>
        </div>
      </div>
      <div style="display: flex; flex-wrap: wrap; gap: var(--space-xs); padding-bottom: var(--space-sm); align-items: center;">
        <button type="button" class="toggle-chip" data-toggle="dedup" aria-pressed="${app.state.settings.dedup}">去重折疊</button>
        <button type="button" class="toggle-chip" data-toggle="hideSuperseded" aria-pressed="${app.state.settings.hideSuperseded}">隱藏過時法規</button>
        <button type="button" class="toggle-chip" data-toggle="highFreqOnly" aria-pressed="${app.filters.highFreqOnly}">僅高頻重複</button>
        <button type="button" class="toggle-chip" data-toggle="hasAlert" aria-pressed="${app.filters.hasAlert}">含勘誤警示</button>
        ${app.filters.topicCodes && app.filters.topicCodes.length > 0 ? `
          <span class="tag-chip is-freq mono">鎖定講義小節：${esc(app.filters.topicCodes.join('、'))}</span>
          <button type="button" class="btn btn-sm" data-action="clearTopicCodes">解除鎖定</button>` : ''}
        ${activeAdvCount > 0 ? '<button type="button" class="btn btn-sm" data-action="clearFilters">重設篩選</button>' : ''}
      </div>
    </details>

    <div class="practice-layout">
      <div class="practice-main">${mainBodyHtml}</div>
      <aside class="practice-rail" aria-label="練習概況與題號導覽">
        <h2 class="rail-section-head">練習概況與題號導覽</h2>
        <div class="kpi-pair">
          <div class="kpi-cell">
            <span class="kpi-value">${stats.accuracy}</span>
            <span class="kpi-label">純答對率</span>
          </div>
          <div class="kpi-cell">
            <span class="kpi-value">${stats.dueCount}</span>
            <span class="kpi-label">今日到期</span>
          </div>
        </div>
        <div class="q-grid">${railDots}</div>
        <div class="shortcut-hint">
          快捷鍵：<span class="kbd">1-4</span> 選答 · <span class="kbd">Enter</span> 提交/下題 · <span class="kbd">S</span> 加星 · <span class="kbd">R</span> 看答案 · <span class="kbd">?</span> 說明
        </div>
      </aside>
    </div>`;
}

/* ── View 2: 80-Q / 90-Min Full Mock Exam ────────────────── */
function saveMockSession() {
  try {
    if (app.mock) sessionStorage.setItem(MOCK_SESSION_KEY, JSON.stringify(app.mock));
    else sessionStorage.removeItem(MOCK_SESSION_KEY);
  } catch {}
}

function stopMockTimer() {
  if (app.mockTimer) {
    clearInterval(app.mockTimer);
    app.mockTimer = null;
  }
}

function startMockTimer() {
  stopMockTimer();
  app.mockTimer = setInterval(() => {
    if (!app.mock || app.mock.status !== 'running') return stopMockTimer();
    app.mock.remainingSec -= 1;
    const tEl = $('#mockTimerVal');
    if (tEl) {
      tEl.textContent = formatTimer(app.mock.remainingSec);
      tEl.classList.toggle('is-low', app.mock.remainingSec <= 300);
    }
    if (app.mock.remainingSec <= 0) {
      finishMockExam(true);
    } else if (app.mock.remainingSec % 10 === 0) {
      saveMockSession();
    }
  }, 1000);
}

function beginMockExam(mode) {
  const paperId = mode === 'official_paper' ? app.mockPaperSelect : '';
  const picked = buildMockPaper(app.bank.questions, { mode, paperId, count: MOCK_TOTAL_QUESTIONS });
  if (picked.length === 0) {
    showToast('無法建立模擬試卷，請確認題庫是否載入完成');
    return;
  }
  const titleMap = {
    new_edition: '115/6 新制全真模擬考',
    balanced_all: '歷屆精選均衡模擬考',
    official_paper: `官方原卷實戰：${(app.bank.papers.find((p) => p.id === paperId) || {}).shortTitle || paperId}`,
  };
  app.mock = {
    id: `mock-${Date.now()}`,
    mode,
    title: titleMap[mode] || '全真模擬考',
    keys: picked.map((q) => q.k),
    answers: {},
    flags: {},
    currentIdx: 0,
    remainingSec: MOCK_DURATION_SEC,
    status: 'running',
    startedAt: Date.now(),
  };
  app.mockPendingSubmit = false;
  saveMockSession();
  startMockTimer();
  render();
}

function finishMockExam(autoSubmit = false) {
  if (!app.mock) return;
  stopMockTimer();
  const now = Date.now();
  const results = app.mock.keys.map((k) => {
    const q = app.byKey.get(k);
    const sel = app.mock.answers[k] || '';
    const gr = gradeQuestion(q, sel, false);
    const updated = updateMastery(app.state.records[k], gr.outcome, now);
    updated.lastAnswer = sel;
    applyRecordWithDedup(app.state, q, updated);
    return { k, sj: q.sj, tp: q.tp, selected: sel, expected: gr.expected, correct: gr.correct };
  });

  const evalRes = evaluateMockExam(results);
  const record = {
    id: app.mock.id,
    title: app.mock.title,
    mode: app.mock.mode,
    finishedAt: now,
    durationUsedSec: Math.max(0, MOCK_DURATION_SEC - Math.max(0, app.mock.remainingSec)),
    ...evalRes,
  };
  app.state.mockHistory.unshift(record);
  app.state.mockHistory = app.state.mockHistory.slice(0, 60);
  persist();

  app.mock = { ...app.mock, status: 'done', evaluation: record, results };
  app.mockPendingSubmit = false;
  saveMockSession();
  render();
  showToast(autoSubmit ? '時間已到，系統已自動交卷並計分' : '模擬考已交卷，成績與弱點報表已更新');
}

function renderMockView() {
  if (app.mock && app.mock.status === 'running') {
    const keys = app.mock.keys;
    const k = keys[app.mock.currentIdx];
    const q = app.byKey.get(k);
    const answeredCount = keys.filter((x) => app.mock.answers[x]).length;
    const unanswered = keys.length - answeredCount;
    const gridBtns = keys
      .map((x, idx) => {
        const cls = ['q-dot'];
        if (app.mock.answers[x]) cls.push('is-right');
        if (app.mock.flags[x]) cls.push('is-flagged');
        if (idx === app.mock.currentIdx) cls.push('is-current');
        return `<button type="button" class="${cls.join(' ')}" data-action="mockJump" data-idx="${idx}">${idx + 1}</button>`;
      })
      .join('');

    return `
      <div class="mock-bar">
        <div>
          <strong style="font-family: var(--font-display); font-size: var(--text-title);">${esc(app.mock.title)}</strong>
          <span class="meta-stat" style="margin-inline-start: var(--space-sm);">已作答 <strong>${answeredCount} / ${keys.length}</strong> 題</span>
        </div>
        <div style="display: flex; align-items: center; gap: var(--space-sm); flex-wrap: wrap;">
          <span id="mockTimerVal" class="mock-timer num ${app.mock.remainingSec <= 300 ? 'is-low' : ''}">${formatTimer(app.mock.remainingSec)}</span>
          <button type="button" class="btn btn-primary btn-sm" data-action="mockSubmit">交卷計分</button>
          <button type="button" class="btn btn-sm" data-action="exitMock">放棄離開</button>
        </div>
      </div>

      ${app.mockPendingSubmit ? `
        <div class="alert-band is-danger" style="display: flex; align-items: center; justify-content: space-between; gap: var(--space-sm); flex-wrap: wrap;">
          <span>尚有 <strong>${unanswered}</strong> 題未作答（本測驗答錯不倒扣，建議全部作答）。確定現在交卷嗎？</span>
          <div style="display: flex; gap: var(--space-xs);">
            <button type="button" class="btn btn-danger btn-sm" data-action="mockConfirmSubmit">確定交卷</button>
            <button type="button" class="btn btn-sm" data-action="mockCancelSubmit">繼續作答</button>
          </div>
        </div>` : ''}

      <div class="practice-layout">
        <div class="practice-main">
          ${renderQuestionCard(q, app.mock.currentIdx + 1, {
            mockMode: true,
            mockAnswer: app.mock.answers[k] || '',
            mockFlagged: Boolean(app.mock.flags[k]),
            isFirst: app.mock.currentIdx === 0,
            isLast: app.mock.currentIdx === keys.length - 1,
          })}
        </div>
        <aside class="practice-rail" aria-label="模擬考題號卡">
          <h2 class="rail-section-head">答題卡（${keys.length} 題）</h2>
          <div class="kpi-pair">
            <div class="kpi-cell"><span class="kpi-value">${answeredCount}</span><span class="kpi-label">已作答</span></div>
            <div class="kpi-cell"><span class="kpi-value">${unanswered}</span><span class="kpi-label">未作答</span></div>
          </div>
          <div class="q-grid">${gridBtns}</div>
          <div class="shortcut-hint">支援 <span class="kbd">1-4</span> / <span class="kbd">A-D</span> 作答與 <span class="kbd">←</span> <span class="kbd">→</span> 切題；黃色底線代表已標記待覆查。</div>
        </aside>
      </div>`;
  }

  if (app.mock && app.mock.status === 'done' && app.mock.evaluation) {
    const ev = app.mock.evaluation;
    const domCards = ev.byDomain
      .map(
        (d) => `
        <div class="domain-bar-card">
          <div style="display: flex; justify-content: space-between; align-items: baseline;">
            <strong>${esc(d.code)} ${esc(d.name)}</strong>
            <span class="mono" style="font-weight: 700;">${d.accuracy}%</span>
          </div>
          <div style="font-size: var(--text-xs); color: var(--color-muted);">答對 ${d.correct} / ${d.total} 題</div>
          <div class="domain-bar-track"><div class="domain-bar-fill ${d.accuracy >= 70 ? 'is-pass' : 'is-fail'}" style="width: ${d.accuracy}%;"></div></div>
        </div>`
      )
      .join('');
    const secRows = ev.bySection
      .map(
        (s) => `<tr><td class="mono">${esc(s.code)}</td><td>${esc(s.tp.replace(/^C\d+\s+/, ''))}</td><td class="num">${s.correct} / ${s.total}</td><td class="num">${s.accuracy}%</td><td><button type="button" class="btn btn-sm" data-action="drillTopic" data-tp="${esc(s.tp)}">專項補強</button></td></tr>`
      )
      .join('');

    const wrongResults = (app.mock.results || []).filter((r) => !r.correct);
    const wrongReviewHtml = wrongResults.length > 0
      ? `<details class="adv-filters" open style="margin-top: var(--space-md);">
          <summary><span>本次模擬考錯題與未答逐題解析（共 ${wrongResults.length} 題）</span></summary>
          <div style="display: grid; gap: var(--space-sm); padding-bottom: var(--space-md);">
            ${wrongResults.map((r) => {
              const q = app.byKey.get(r.k);
              if (!q) return '';
              const yamolUrl = buildYamolSearchUrl(q.q);
              return `<div class="exp-panel" style="margin-top: 0;">
                <div class="exp-title">
                  <span class="mono">${esc(q.k)}</span>
                  <span class="result-note is-wrong">你選 ${esc(r.selected || '未作答')} ／ 官方解答 ${esc(r.expected)}</span>
                </div>
                <div style="font-weight: 700; margin-bottom: var(--space-2xs);">${esc(q.q)}</div>
                <div>${esc(q.ex || '')}</div>
                <div class="expl-footer-row">
                  <span style="font-size: var(--text-xs); color: var(--color-muted);">${esc(q.tp)}</span>
                  <a class="yamol-link-btn" href="${esc(yamolUrl)}" target="_blank" rel="noopener"><span>在阿摩查詢討論</span>${ICONS.external}</a>
                </div>
              </div>`;
            }).join('')}
          </div>
        </details>`
      : '';

    return `
      <div class="view-head">
        <h1>模擬考成績與失分診斷</h1>
        <div class="view-meta">
          <button type="button" class="btn btn-primary btn-sm" data-action="exitMock">返回模擬考大廳</button>
          <button type="button" class="btn btn-sm" data-action="gotoWrongQueue">前往錯題複習</button>
        </div>
      </div>
      <div class="verdict-banner ${ev.passed ? '' : 'is-fail'}">
        <h3>${ev.passed ? `合格通過！得分 ${ev.score} 分` : `未達合格標準（得分 ${ev.score} 分）`}</h3>
        <p style="font-size: var(--text-sm); color: var(--color-ink-2);">${esc(ev.ruleText)}</p>
      </div>
      <div class="kpi-strip">
        <div class="kpi-stat"><span class="kpi-stat-value">${ev.score}</span><span class="kpi-stat-label">總分（滿分 100）</span></div>
        <div class="kpi-stat"><span class="kpi-stat-value">${ev.correct} / ${ev.total}</span><span class="kpi-label">答對題數（門檻 56 題）</span></div>
        <div class="kpi-stat"><span class="kpi-stat-value">${formatTimer(ev.durationUsedSec)}</span><span class="kpi-label">作答耗時</span></div>
        <div class="kpi-stat"><span class="kpi-stat-value">${ev.unanswered}</span><span class="kpi-label">未作答題數</span></div>
      </div>
      <div class="domain-bars">${domCards}</div>
      <h2 class="section-heading">各小節表現診斷（依正確率由低到高）</h2>
      <div class="table-scroll">
        <table class="data-table">
          <thead><tr><th>代號</th><th>官方小節</th><th class="num">答對/題數</th><th class="num">正確率</th><th>操作</th></tr></thead>
          <tbody>${secRows}</tbody>
        </table>
      </div>
      ${wrongReviewHtml}`;
  }

  const histRows = (app.state.mockHistory || [])
    .slice(0, 12)
    .map(
      (h) => `<tr>
        <td>${esc(new Date(h.finishedAt).toLocaleDateString('zh-TW'))}</td>
        <td>${esc(h.title)}</td>
        <td class="num"><strong>${h.score}</strong></td>
        <td class="num">${h.correct} / ${h.total}</td>
        <td><span class="tag-chip ${h.passed ? 'is-new-ed' : 'is-danger'}">${h.passed ? '合格' : '未合格'}</span></td>
      </tr>`
    )
    .join('');

  return `
    <div class="view-head">
      <h1>全真模擬考（80 題／90 分鐘）</h1>
      <div class="view-meta">
        <span class="meta-stat">合格門檻 <strong>${MOCK_PASS_SCORE} 分（56 題）</strong></span>
        <span class="meta-stat">答錯不倒扣</span>
      </div>
    </div>

    <div class="mock-setup-grid">
      <div class="mock-option">
        <h3>115/6 新制全真模擬（推薦）</h3>
        <p>優先從 115-3～115-6 新制官方題庫（320 題）抽題，自動排除已更迭法規舊題，最貼近最新命題趨勢。</p>
        <button type="button" class="btn btn-primary" data-action="startMock" data-mode="new_edition">開始新制 80 題</button>
      </div>
      <div class="mock-option">
        <h3>歷屆均衡精選模擬</h3>
        <p>橫跨 10 份官方公告真題，依四大領域比例（C1:26 / C2:22 / C3:12 / C4:20）均衡隨機抽樣 80 題。</p>
        <button type="button" class="btn btn-primary" data-action="startMock" data-mode="balanced_all">開始均衡 80 題</button>
      </div>
      <div class="mock-option">
        <h3>指定官方原卷實戰</h3>
        <p>完整還原單一梯次官方考卷（第 1～80 題原序），適合考前計時演練臨場節奏。</p>
        <select id="selMockPaper" class="field-select mock-card-select" aria-label="選擇官方原卷">
          ${app.bank.papers.map((p) => `<option value="${esc(p.id)}" ${app.mockPaperSelect === p.id ? 'selected' : ''}>${esc(p.shortTitle)}${p.edition === '115-new' ? '［新制］' : ''}</option>`).join('')}
        </select>
        <button type="button" class="btn" data-action="startMock" data-mode="official_paper">開始原卷 80 題</button>
      </div>
    </div>

    <h2 class="section-heading">歷次模擬考紀錄</h2>
    ${histRows
      ? `<div class="table-scroll"><table class="data-table"><thead><tr><th>日期</th><th>模式</th><th class="num">得分</th><th class="num">答對</th><th>結果</th></tr></thead><tbody>${histRows}</tbody></table></div>`
      : '<div class="state-box"><h3>尚無模擬考紀錄</h3><p>完成第一次 80 題限時模擬後，系統會在此保留歷史分數與弱點診斷。</p></div>'}`;
}

/* ── View 3: Weakness & Leitner Spaced Repetition ────────── */
function renderWeaknessView() {
  const canonicalQs = app.bank.questions.filter((q) => q.canonical);
  const diags = computeTopicDiagnostics(canonicalQs, app.state);
  const now = Date.now();
  const dueList = canonicalQs.filter((q) => isDueForReview(app.state.records[q.k], now));
  const wrongList = canonicalQs.filter((q) => (app.state.records[q.k]?.wrongCount || 0) > 0);
  const starList = canonicalQs.filter((q) => isStarred(app.state, q.k));
  const activeList = app.queueTab === 'due' ? dueList : app.queueTab === 'wrong' ? wrongList : starList;

  const diagRows = diags
    .map((d) => {
      const pct = d.accuracy === null ? 0 : d.accuracy;
      const fillCls = d.accuracy === null ? '' : d.accuracy < 60 ? 'is-weak' : d.accuracy < 80 ? 'is-mid' : '';
      return `<tr>
        <td class="mono">${esc(d.code)}</td>
        <td>${esc(d.domainName)}</td>
        <td>${esc(d.name)}</td>
        <td class="num">${d.attempted} / ${d.total}</td>
        <td class="num">${d.accuracy === null ? '—' : `${d.accuracy}%`}</td>
        <td style="min-width: 110px;"><div class="meter"><div class="meter-fill ${fillCls}" style="width: ${pct}%;"></div></div></td>
        <td class="num">${d.dueCount}</td>
        <td><button type="button" class="btn btn-sm" data-action="drillTopic" data-tp="${esc(d.tp)}">專項刷題</button></td>
      </tr>`;
    })
    .join('');

  const qRows = activeList
    .slice(0, 60)
    .map((q) => {
      const rec = app.state.records[q.k];
      return `<tr>
        <td class="mono">${esc(q.k)}</td>
        <td>${esc(q.tp.split(' ')[0])}</td>
        <td>${esc(q.q.slice(0, 60))}${q.q.length > 60 ? '…' : ''}</td>
        <td class="num">${rec ? `錯 ${rec.wrongCount || 0} / Lv.${rec.mastery || 0}` : '未做'}</td>
        <td><button type="button" class="btn btn-sm" data-action="openQueueItem" data-k="${esc(q.k)}">開啟複習</button></td>
      </tr>`;
    })
    .join('');

  return `
    <div class="view-head">
      <h1>弱點分析與間隔重複複習佇列</h1>
      <div class="view-meta">
        <span class="meta-stat">今日到期 <strong>${dueList.length}</strong></span>
        <span class="meta-stat">曾錯題 <strong>${wrongList.length}</strong></span>
        <span class="meta-stat">星號重點 <strong>${starList.length}</strong></span>
      </div>
    </div>

    <div class="queue-tabs">
      <button type="button" class="toggle-chip" data-queue="due" aria-pressed="${app.queueTab === 'due'}">今日到期複習（${dueList.length}）</button>
      <button type="button" class="toggle-chip" data-queue="wrong" aria-pressed="${app.queueTab === 'wrong'}">歷史錯題本（${wrongList.length}）</button>
      <button type="button" class="toggle-chip" data-queue="star" aria-pressed="${app.queueTab === 'star'}">星號重點（${starList.length}）</button>
    </div>

    ${qRows
      ? `<div class="table-scroll"><table class="data-table"><thead><tr><th>題號</th><th>小節</th><th>題幹摘要</th><th class="num">紀錄</th><th>操作</th></tr></thead><tbody>${qRows}</tbody></table></div>`
      : '<div class="state-box" style="margin-bottom: var(--space-md);"><h3>目前此佇列是空的</h3><p>作答答錯的題目會依 Leitner 間隔重複（0 → 1 → 3 → 7 天）自動排入今日複習，先偷看答案的題目不會膨脹純答對率。</p></div>'}

    <h2 class="section-heading">17 小節真實正確率排行（排除偷看）</h2>
    <div class="table-scroll">
      <table class="data-table">
        <thead><tr><th>代號</th><th>領域</th><th>小節名稱</th><th class="num">已做/題數</th><th class="num">純答對率</th><th>掌握度</th><th class="num">到期數</th><th>操作</th></tr></thead>
        <tbody>${diagRows}</tbody>
      </table>
    </div>`;
}

/* ── View 4: GoodNotes PDF Export & Official Audit ───────── */
function getExportSelection() {
  const now = Date.now();
  const base = app.bank.questions.filter((q) => !app.state.settings.dedup || q.canonical);
  let list = [];
  if (app.exportOpts.scope === 'wrongAndStar') {
    list = base.filter((q) => (app.state.records[q.k]?.wrongCount || 0) > 0 || isStarred(app.state, q.k));
  } else if (app.exportOpts.scope === 'due') {
    list = base.filter((q) => isDueForReview(app.state.records[q.k], now));
  } else if (app.exportOpts.scope === 'hasNote') {
    list = base.filter((q) => getNoteText(app.state, q.k).trim());
  } else if (app.exportOpts.scope === 'filtered') {
    list = app.filtered.slice();
  } else if (app.exportOpts.scope === 'newEditionAll') {
    list = base.filter((q) => q.edition === '115-new');
  } else {
    list = base.slice();
  }
  if (app.exportOpts.onlyHighFreq) {
    list = list.filter((q) => (q.dupCount || 0) >= 1);
  }
  return list;
}

function buildPrintSheetHtml(items) {
  const grouped = new Map();
  for (const q of items) {
    if (!grouped.has(q.tp)) grouped.set(q.tp, []);
    grouped.get(q.tp).push(q);
  }
  const topicsSorted = [...grouped.keys()].sort((a, b) => a.localeCompare(b));
  const todayStr = new Date().toLocaleDateString('zh-TW');
  const scopeLabel = {
    wrongAndStar: '錯題與星號標記',
    due: '今日到期複習題',
    hasNote: '含個人筆記題',
    filtered: '目前篩選清單',
    newEditionAll: '115/6 新制真題全集',
    allOfficial: '全部 10 份官方真題',
  }[app.exportOpts.scope];

  let seq = 0;
  const bodyHtml = topicsSorted
    .map((tp) => {
      const qs = grouped.get(tp);
      return `
        <h2 class="print-topic-head">${esc(tp)}（${qs.length} 題）</h2>
        ${qs
          .map((q) => {
            seq += 1;
            const rec = app.state.records[q.k];
            const note = getNoteText(app.state, q.k).trim();
            const badges = [];
            if (rec && rec.wrongCount > 0) badges.push(`<span class="print-badge is-err">曾錯 ${rec.wrongCount} 次</span>`);
            if (isStarred(app.state, q.k)) badges.push('<span class="print-badge is-warn">星號重點</span>');
            if (q.dupCount >= 1) badges.push(`<span class="print-badge">重複 ${q.dupCount + 1} 次</span>`);
            if (q.edition === '115-new') badges.push('<span class="print-badge">115 新制</span>');
            if (q.alerts && q.alerts.length) badges.push('<span class="print-badge is-warn">含警示註記</span>');

            const validText = (q.va && q.va.length ? q.va : [q.a]).join('/');
            const ansInline = !app.exportOpts.separateKey
              ? `<div class="print-ans"><strong>答案：${esc(validText)}</strong>${q.ex ? ` — ${esc(q.ex)}` : ''}</div>`
              : '';
            const savedNote = app.exportOpts.includeNotes && note
              ? `<div class="print-note-saved">個人筆記：${esc(note)}</div>`
              : '';
            const handwrite = app.exportOpts.handwriteBox
              ? '<div class="print-handwrite">Apple Pencil 筆記區</div>'
              : '';

            return `
              <article class="print-q">
                <div class="print-q-stem">${seq}. ${esc(q.q)}</div>
                <div class="print-q-meta">
                  <span>${esc(ORG_LABELS[q.org] || q.org)}</span>
                  <span>${esc(q.ptitle)} #${q.n}</span>
                  ${badges.join('')}
                </div>
                <div class="print-opts">${q.o.map((o, i) => `<div>(${LETTERS[i]}) ${esc(o)}</div>`).join('')}</div>
                ${ansInline}
                ${savedNote}
                ${handwrite}
              </article>`;
          })
          .join('')}`;
    })
    .join('');

  const appendixHtml = app.exportOpts.separateKey
    ? `
      <section class="print-appendix">
        <h2 class="print-topic-head">解答與詳解附錄（考前自測分離版）</h2>
        ${items
          .map((q, idx) => {
            const validText = (q.va && q.va.length ? q.va : [q.a]).join('/');
            const alertLine = (q.alerts || []).map((a) => `【${a.title}】${a.detail}`).join(' ');
            return `<div class="print-appendix-row"><strong>${idx + 1}. 答案 ${esc(validText)}</strong>（${esc(q.tp.split(' ')[0])} / ${esc(q.k)}）\n${esc(q.ex || '')}${alertLine ? `\n${esc(alertLine)}` : ''}</div>`;
          })
          .join('')}
      </section>`
    : '';

  return `
    <div class="print-cover">
      <h1>永續發展基礎能力測驗 個人精裝講義</h1>
      <p>產出日期：${todayStr}　目標梯次：${esc(app.state.settings.examLabel)}（${esc(app.state.settings.examDate)}）</p>
      <table class="print-meta-table">
        <tr><th>匯出範圍</th><td>${esc(scopeLabel)}${app.exportOpts.onlyHighFreq ? '（僅高頻重複題）' : ''}</td><th>總題數</th><td>${items.length} 題</td></tr>
        <tr><th>排版模式</th><td>${app.exportOpts.separateKey ? '題目與解答分離（附錄）' : '題後附答案詳解'}</td><th>手寫留白</th><td>${app.exportOpts.handwriteBox ? '含 Apple Pencil 筆記格' : '緊湊省紙版'}</td></tr>
      </table>
    </div>
    ${bodyHtml}
    ${appendixHtml}`;
}

function triggerGoodNotesPrint() {
  const items = getExportSelection();
  if (items.length === 0) {
    showToast('目前匯出範圍沒有題目，請改選「115/6 新制真題全集」或「全部官方真題」');
    return;
  }
  const sheet = $('#printSheet');
  sheet.innerHTML = buildPrintSheetHtml(items);
  sheet.setAttribute('aria-hidden', 'false');
  window.print();
  sheet.setAttribute('aria-hidden', 'true');
}

function downloadMarkdownExport() {
  const items = getExportSelection();
  if (items.length === 0) {
    showToast('目前匯出範圍沒有題目');
    return;
  }
  const lines = [
    '# 永續發展基礎能力測驗 複習筆記',
    '',
    `> 匯出日期：${new Date().toLocaleDateString('zh-TW')}｜共 ${items.length} 題`,
    '',
  ];
  items.forEach((q, idx) => {
    const validText = (q.va && q.va.length ? q.va : [q.a]).join('/');
    lines.push(`## ${idx + 1}. ${q.q}`);
    lines.push(`- 來源：${ORG_LABELS[q.org] || q.org} ${q.ptitle} #${q.n}｜${q.tp}｜\`${q.k}\``);
    q.o.forEach((o, i) => lines.push(`- (${LETTERS[i]}) ${o}`));
    lines.push(`- **官方答案：${validText}**`);
    if (q.ex) lines.push(`- 詳解：${q.ex}`);
    const note = getNoteText(app.state, q.k).trim();
    if (app.exportOpts.includeNotes && note) lines.push(`- **個人筆記**：${note}`);
    lines.push('');
  });
  const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `永續發展基礎能力_筆記_${new Date().toISOString().slice(0, 10)}.md`;
  a.click();
  URL.revokeObjectURL(a.href);
  showToast('已下載 Markdown 筆記檔');
}

function renderExportView() {
  const selected = getExportSelection();
  const s = app.audit.summary;
  const paperRows = (app.audit.papers || [])
    .map(
      (p) => `<tr>
        <td class="mono">${esc(p.id)}</td>
        <td>${esc(p.title)}</td>
        <td><span class="tag-chip ${p.edition === '115-new' ? 'is-new-ed' : ''}">${p.edition === '115-new' ? '115/6 新制' : '改版前'}</span></td>
        <td class="num">${p.count}</td>
        <td>${esc(p.revisedNote || '—')}</td>
      </tr>`
    )
    .join('');

  const alertRows = (app.audit.alerts || [])
    .map(
      (a) => `<tr>
        <td class="mono">${esc(a.k)}</td>
        <td><span class="tag-chip ${a.code === 'official_revised_answer' ? 'is-danger' : 'is-warn'}">${esc(ALERT_LABELS[a.code] || a.code)}</span></td>
        <td>${esc(a.title)}</td>
        <td>${esc(a.q)}</td>
      </tr>`
    )
    .join('');

  const dupRows = (app.audit.dedupGroups || [])
    .slice(0, 30)
    .map(
      (g) => `<tr>
        <td class="mono">${esc(g.group)}</td>
        <td class="num"><strong>${g.count}</strong></td>
        <td class="mono">${esc(g.canonical)}</td>
        <td>${esc(g.q)}</td>
      </tr>`
    )
    .join('');

  return `
    <div class="view-head">
      <h1>iPad GoodNotes 精裝 PDF 匯出與官方題庫審計</h1>
      <div class="view-meta">
        <span class="meta-stat">官方總題數 <strong>${s.totalQuestions}</strong></span>
        <span class="meta-stat">去重唯一題 <strong>${s.canonicalQuestions}</strong></span>
      </div>
    </div>

    <section class="export-panel">
      <div>
        <h3>自訂 GoodNotes 列印講義</h3>
        <p style="font-size: var(--text-sm); color: var(--color-ink-2);">專為 iPad Apple Pencil 優化之 A4 直式向量排版：自動強制純白紙底、杜絕跨頁斷題，在列印視窗選擇「儲存為 PDF」即可直接匯入 GoodNotes。</p>
        <div class="field-group" style="margin-top: var(--space-sm); max-width: 360px;">
          <label for="selExportScope">匯出題目範圍</label>
          <select id="selExportScope" class="field-select">
            <option value="wrongAndStar" ${app.exportOpts.scope === 'wrongAndStar' ? 'selected' : ''}>錯題與星號標記</option>
            <option value="due" ${app.exportOpts.scope === 'due' ? 'selected' : ''}>今日到期複習題</option>
            <option value="hasNote" ${app.exportOpts.scope === 'hasNote' ? 'selected' : ''}>含個人筆記題</option>
            <option value="filtered" ${app.exportOpts.scope === 'filtered' ? 'selected' : ''}>專注刷題目前篩選清單</option>
            <option value="newEditionAll" ${app.exportOpts.scope === 'newEditionAll' ? 'selected' : ''}>115/6 新制真題全集（115-3～6）</option>
            <option value="allOfficial" ${app.exportOpts.scope === 'allOfficial' ? 'selected' : ''}>全部 10 份官方真題</option>
          </select>
        </div>
        <div class="check-grid">
          <label class="check-row"><input type="checkbox" data-expopt="separateKey" ${app.exportOpts.separateKey ? 'checked' : ''}><span>答案與詳解移至書末附錄（考前自測推薦）</span></label>
          <label class="check-row"><input type="checkbox" data-expopt="handwriteBox" ${app.exportOpts.handwriteBox ? 'checked' : ''}><span>每題下方預留 Apple Pencil 手寫欄</span></label>
          <label class="check-row"><input type="checkbox" data-expopt="includeNotes" ${app.exportOpts.includeNotes ? 'checked' : ''}><span>併入已撰寫之個人筆記內容</span></label>
          <label class="check-row"><input type="checkbox" data-expopt="onlyHighFreq" ${app.exportOpts.onlyHighFreq ? 'checked' : ''}><span>僅篩選歷屆重複出現之「高頻必考題」</span></label>
        </div>
      </div>
      <div class="export-summary">
        <div class="kpi-stat" style="border-inline-start-color: var(--color-accent);">
          <span class="kpi-stat-value">${selected.length}</span>
          <span class="kpi-stat-label">符合本次匯出條件之題數</span>
        </div>
        <button type="button" class="btn btn-primary" data-action="printPdf">${ICONS.print}<span>產生 GoodNotes 精裝 PDF</span></button>
        <button type="button" class="btn" data-action="exportMd">${ICONS.download}<span>匯出 Markdown 筆記檔</span></button>
      </div>
    </section>

    <h2 class="section-heading">官方 10 份公告 PDF 來源與法規時效透明度報告</h2>
    <div class="kpi-strip">
      <div class="kpi-stat"><span class="kpi-stat-value">${s.totalPapers}</span><span class="kpi-stat-label">官方公告試卷</span></div>
      <div class="kpi-stat"><span class="kpi-stat-value">${s.totalQuestions}</span><span class="kpi-stat-label">總收錄題數</span></div>
      <div class="kpi-stat"><span class="kpi-stat-value">${s.dedupGroups}</span><span class="kpi-stat-label">跨梯次重複群組</span></div>
      <div class="kpi-stat"><span class="kpi-stat-value">${s.duplicateCopiesCollapsed}</span><span class="kpi-stat-label">折疊重複題數</span></div>
      <div class="kpi-stat"><span class="kpi-stat-value">${s.revisedAnswers}</span><span class="kpi-stat-label">官方修正/多解題</span></div>
      <div class="kpi-stat"><span class="kpi-stat-value">${s.explanationsCovered}/${s.canonicalQuestions}</span><span class="kpi-stat-label">繁中詳解覆蓋</span></div>
    </div>

    <h3 class="section-heading" style="font-size: var(--text-title);">已收錄之官方試卷清單（證基會／金研院／保發中心）</h3>
    <div class="table-scroll">
      <table class="data-table"><thead><tr><th>卷別</th><th>試卷名稱</th><th>版本</th><th class="num">題數</th><th>官方備註</th></tr></thead><tbody>${paperRows}</tbody></table>
    </div>

    <h3 class="section-heading" style="font-size: var(--text-title);">法規更迭／年度數據異動／官方修正解答警示（${s.alertsTotal} 則）</h3>
    <div class="table-scroll">
      <table class="data-table"><thead><tr><th>題號</th><th>警示類型</th><th>說明</th><th>題幹摘要</th></tr></thead><tbody>${alertRows}</tbody></table>
    </div>

    <h3 class="section-heading" style="font-size: var(--text-title);">跨梯次高頻重複題前 30 組（共 ${s.dedupGroups} 組）</h3>
    <div class="table-scroll">
      <table class="data-table"><thead><tr><th>群組</th><th class="num">出現次數</th><th>代表題號</th><th>題幹摘要</th></tr></thead><tbody>${dupRows}</tbody></table>
    </div>`;
}

/* ── Main Render Dispatcher ──────────────────────────────── */
function render() {
  applyTheme();
  updateTopbar();
  updateSyncUi();
  disconnectGuideObserver();
  const root = $('#viewRoot');
  if (app.tab === 'guide' && app.guide) {
    root.innerHTML = renderGuideView();
    attachGuideObserver();
    syncUrl();
    return;
  }
  if (!app.bank) return;
  if (app.tab === 'practice') root.innerHTML = renderPracticeView();
  else if (app.tab === 'mock') root.innerHTML = renderMockView();
  else if (app.tab === 'weakness') root.innerHTML = renderWeaknessView();
  else root.innerHTML = renderExportView();
  syncUrl();
}

function renderExamPresetsDialog() {
  const list = $('#examPresetList');
  if (!list) return;
  list.innerHTML = EXAM_PRESETS.map((p) => {
    const active = app.state.settings.examDate === p.examDate && app.state.settings.examLabel === p.label;
    return `
      <button type="button" class="preset-btn" data-exam-preset="${esc(p.id)}" aria-pressed="${active}">
        <div>
          <strong style="display: block; font-size: var(--text-sm);">${esc(p.label)}</strong>
          <span style="font-size: var(--text-xs); color: var(--color-muted);">報名期間：${esc(p.regWindow)}</span>
        </div>
        <span class="mono" style="font-weight: 700; color: var(--color-accent-text);">${esc(p.examDate)}（${esc(p.weekday)}）</span>
      </button>`;
  }).join('');
  const customInput = $('#customExamDate');
  if (customInput) customInput.value = app.state.settings.examDate || '';
}

function handleQuestionSubmit(k) {
  const q = app.byKey.get(k);
  if (!q) return;
  const picked = app.drafts[k] || '';
  if (!picked) return;
  const res = gradeQuestion(q, picked, Boolean(app.revealed[k]));
  app.submitted[k] = res;
  const updated = updateMastery(app.state.records[k], res.outcome, Date.now());
  updated.lastAnswer = picked;
  applyRecordWithDedup(app.state, q, updated);
  persist();
  render();
}

function handlePickOption(k, letter) {
  const q = app.byKey.get(k);
  if (!q || app.submitted[k]) return;
  app.drafts[k] = app.drafts[k] === letter ? '' : letter;
  if (!app.drafts[k]) delete app.drafts[k];
  render();
}

/* ── Global Event Delegation ─────────────────────────────── */
function bindEvents() {
  document.addEventListener('click', (e) => {
    const closeBtn = e.target.closest('[data-close-dialog]');
    if (closeBtn) {
      const d = document.getElementById(closeBtn.dataset.closeDialog);
      if (d) d.close();
      return;
    }

    const presetBtn = e.target.closest('[data-exam-preset]');
    if (presetBtn) {
      const preset = EXAM_PRESETS.find((p) => p.id === presetBtn.dataset.examPreset);
      if (preset) {
        app.state.settings.examDate = preset.examDate;
        app.state.settings.examLabel = preset.label;
        persist();
        updateTopbar();
        renderExamPresetsDialog();
        $('#dlgExam').close();
        showToast(`已設定倒數目標：${preset.label}（${preset.examDate}）`);
      }
      return;
    }

    const guideChBtn = e.target.closest('[data-guide-ch]');
    if (guideChBtn) {
      app.activeChapterId = guideChBtn.dataset.guideCh;
      app.pendingScrollSectionId = '';
      app.resumeBannerText = '';
      saveReadingPos(app.activeChapterId, '');
      render();
      window.scrollTo({ top: 0 });
      return;
    }

    const tabBtn = e.target.closest('[data-tab]');
    if (tabBtn) {
      app.tab = tabBtn.dataset.tab;
      recomputeFiltered(false);
      recordTabAndPracticeResume();
      render();
      return;
    }

    const dmBtn = e.target.closest('[data-dm]');
    if (dmBtn) {
      app.filters.domain = dmBtn.dataset.dm;
      app.filters.topic = '';
      app.filters.topicCodes = [];
      recomputeFiltered(true);
      render();
      return;
    }

    const queueBtn = e.target.closest('[data-queue]');
    if (queueBtn) {
      app.queueTab = queueBtn.dataset.queue;
      render();
      return;
    }

    const toggleBtn = e.target.closest('[data-toggle]');
    if (toggleBtn) {
      const key = toggleBtn.dataset.toggle;
      if (key === 'dedup' || key === 'hideSuperseded') {
        app.state.settings[key] = !app.state.settings[key];
        persist();
      } else if (key === 'viewMode') {
        app.state.settings.viewMode = app.state.settings.viewMode === 'focus' ? 'sheet' : 'focus';
        persist();
      } else if (key === 'highFreqOnly' || key === 'hasAlert') {
        app.filters[key] = !app.filters[key];
      }
      recomputeFiltered(true);
      render();
      return;
    }

    const actBtn = e.target.closest('[data-action]');
    if (!actBtn) return;
    const act = actBtn.dataset.action;

    if (act === 'pick') return handlePickOption(actBtn.dataset.k, actBtn.dataset.o);
    if (act === 'submitQ') return handleQuestionSubmit(actBtn.dataset.k);
    if (act === 'revealQ') {
      const k = actBtn.dataset.k;
      app.revealed[k] = true;
      const q = app.byKey.get(k);
      if (q) {
        const updated = updateMastery(app.state.records[k], 'peeked', Date.now());
        applyRecordWithDedup(app.state, q, updated);
        persist();
      }
      render();
      return;
    }
    if (act === 'retryQ') {
      const k = actBtn.dataset.k;
      delete app.drafts[k];
      delete app.submitted[k];
      delete app.revealed[k];
      render();
      return;
    }
    if (act === 'starQ') {
      const on = toggleStar(app.state, actBtn.dataset.k);
      persist();
      render();
      showToast(on ? '已加入星號重點' : '已取消星號標記');
      return;
    }
    if (act === 'prevQ' && app.focusIdx > 0) {
      app.focusIdx -= 1;
      recordTabAndPracticeResume();
      render();
      return;
    }
    if (act === 'nextQ' && app.focusIdx < app.filtered.length - 1) {
      app.focusIdx += 1;
      recordTabAndPracticeResume();
      render();
      return;
    }
    if (act === 'jumpQ') {
      const idx = Number(actBtn.dataset.idx);
      app.focusIdx = idx;
      if (app.state.settings.viewMode === 'sheet') app.sheetPage = Math.floor(idx / SHEET_PAGE_SIZE);
      recordTabAndPracticeResume();
      render();
      return;
    }
    if (act === 'sheetPrev' && app.sheetPage > 0) {
      app.sheetPage -= 1;
      recordTabAndPracticeResume();
      render();
      window.scrollTo({ top: 0 });
      return;
    }
    if (act === 'sheetNext') {
      app.sheetPage += 1;
      recordTabAndPracticeResume();
      render();
      window.scrollTo({ top: 0 });
      return;
    }
    if (act === 'dismissResume') {
      app.resumeBannerText = '';
      render();
      return;
    }
    if (act === 'toggleGuideDone') {
      const chId = actBtn.dataset.ch;
      const prev = app.state.reading.completedChapters[chId];
      const nextDone = !(prev && prev.done);
      app.state.reading.completedChapters[chId] = { done: nextDone, updatedAt: Date.now() };
      app.state.reading.updatedAt = Date.now();
      persist();
      render();
      showToast(nextDone ? '已標記本章讀完並同步至雲端' : '已取消完成標記');
      return;
    }
    if (act === 'clearTopicCodes') {
      app.filters.topicCodes = [];
      recomputeFiltered(true);
      recordTabAndPracticeResume();
      render();
      return;
    }
    if (act === 'drillChapter') {
      const chId = actBtn.dataset.chId || '';
      const codes = (actBtn.dataset.codes || '').split(',').filter(Boolean);
      app.state.settings.edition = chId === 'ch8-115-sprint' ? '115-new' : 'all';
      app.filters = {
        domain: '',
        topic: '',
        topicCodes: codes,
        tag: '',
        paperId: '',
        status: 'all',
        search: '',
        highFreqOnly: false,
        hasAlert: false,
      };
      app.tab = 'practice';
      app.state.settings.viewMode = 'focus';
      recomputeFiltered(true);
      recordTabAndPracticeResume();
      render();
      window.scrollTo({ top: 0 });
      return;
    }
    if (act === 'clearFilters') {
      app.filters = { domain: '', topic: '', topicCodes: [], tag: '', paperId: '', status: 'all', search: '', highFreqOnly: false, hasAlert: false };
      app.state.settings.dedup = true;
      app.state.settings.hideSuperseded = true;
      persist();
      recomputeFiltered(true);
      render();
      return;
    }
    if (act === 'showAllEditions') {
      app.state.settings.edition = 'all';
      app.state.settings.hideSuperseded = false;
      persist();
      recomputeFiltered(true);
      render();
      return;
    }
    if (act === 'drillTopic') {
      app.filters = { domain: '', topic: actBtn.dataset.tp, topicCodes: [], tag: '', paperId: '', status: 'all', search: '', highFreqOnly: false, hasAlert: false };
      app.state.settings.edition = 'all';
      app.tab = 'practice';
      app.state.settings.viewMode = 'focus';
      recomputeFiltered(true);
      render();
      return;
    }
    if (act === 'openQueueItem') {
      const k = actBtn.dataset.k;
      app.state.settings.edition = 'all';
      app.state.settings.hideSuperseded = false;
      app.filters = { domain: '', topic: '', topicCodes: [], tag: '', paperId: '', status: 'all', search: '', highFreqOnly: false, hasAlert: false };
      app.tab = 'practice';
      app.state.settings.viewMode = 'focus';
      recomputeFiltered(true);
      const foundIdx = app.filtered.findIndex((x) => x.k === k);
      if (foundIdx >= 0) app.focusIdx = foundIdx;
      render();
      return;
    }
    if (act === 'gotoWrongQueue') {
      app.tab = 'weakness';
      app.queueTab = 'wrong';
      render();
      return;
    }
    if (act === 'startMock') return beginMockExam(actBtn.dataset.mode);
    if (act === 'mockJump') {
      app.mock.currentIdx = Number(actBtn.dataset.idx);
      render();
      return;
    }
    if (act === 'mockPrev' && app.mock.currentIdx > 0) {
      app.mock.currentIdx -= 1;
      render();
      return;
    }
    if (act === 'mockNext' && app.mock.currentIdx < app.mock.keys.length - 1) {
      app.mock.currentIdx += 1;
      render();
      return;
    }
    if (act === 'mockPick') {
      const k = actBtn.dataset.k;
      const letter = actBtn.dataset.o;
      app.mock.answers[k] = app.mock.answers[k] === letter ? '' : letter;
      if (!app.mock.answers[k]) delete app.mock.answers[k];
      saveMockSession();
      render();
      return;
    }
    if (act === 'mockFlag') {
      const k = actBtn.dataset.k;
      if (app.mock.flags[k]) delete app.mock.flags[k];
      else app.mock.flags[k] = true;
      saveMockSession();
      render();
      return;
    }
    if (act === 'mockSubmit') {
      const unanswered = app.mock.keys.filter((k) => !app.mock.answers[k]).length;
      if (unanswered > 0) {
        app.mockPendingSubmit = true;
        render();
      } else {
        finishMockExam(false);
      }
      return;
    }
    if (act === 'mockConfirmSubmit') return finishMockExam(false);
    if (act === 'mockCancelSubmit') {
      app.mockPendingSubmit = false;
      render();
      return;
    }
    if (act === 'exitMock') {
      stopMockTimer();
      app.mock = null;
      app.mockPendingSubmit = false;
      saveMockSession();
      render();
      return;
    }
    if (act === 'printPdf') return triggerGoodNotesPrint();
    if (act === 'exportMd') return downloadMarkdownExport();
    if (act === 'retryLoad') return loadData();
  });

  document.addEventListener('change', (e) => {
    const t = e.target;
    if (t.id === 'selEdition') {
      app.state.settings.edition = t.value;
      persist();
      recomputeFiltered(true);
      render();
    } else if (t.id === 'selTopic') {
      app.filters.topic = t.value;
      app.filters.topicCodes = [];
      recomputeFiltered(true);
      render();
    } else if (t.id === 'selTag') {
      app.filters.tag = t.value;
      recomputeFiltered(true);
      render();
    } else if (t.id === 'selStatus') {
      app.filters.status = t.value;
      recomputeFiltered(true);
      render();
    } else if (t.id === 'selPaper') {
      app.filters.paperId = t.value;
      // Guard against hidden 0-result state when selected paper is outside active edition filter
      if (t.value && app.state.settings.edition !== 'all') {
        const paper = app.bank.papers.find((p) => p.id === t.value);
        if (paper && paper.edition !== app.state.settings.edition) {
          app.state.settings.edition = 'all';
          persist();
          showToast('已自動切換為「全部 10 份官方真題」以顯示該試卷');
        }
      }
      recomputeFiltered(true);
      render();
    } else if (t.id === 'selMockPaper') {
      app.mockPaperSelect = t.value;
    } else if (t.id === 'selExportScope') {
      app.exportOpts.scope = t.value;
      render();
    } else if (t.dataset && t.dataset.expopt) {
      app.exportOpts[t.dataset.expopt] = t.checked;
      render();
    } else if (t.id === 'inputImportJson' && t.files && t.files[0]) {
      t.files[0].text().then((txt) => {
        try {
          const incoming = decodeSyncCode(txt);
          app.state = mergeState(app.state, incoming);
          persist();
          recomputeFiltered(false);
          render();
          $('#dlgSync').close();
          showToast('已成功合併匯入備份檔');
        } catch (err) {
          showToast(`匯入失敗：${err.message}`);
        }
      });
      t.value = '';
    }
  });

  let searchTimer = null;
  document.addEventListener('input', (e) => {
    const t = e.target;
    if (t.id === 'inpSearch') {
      app.filters.search = t.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        recomputeFiltered(true);
        const pos = t.selectionStart;
        render();
        const nextInp = $('#inpSearch');
        if (nextInp) {
          nextInp.focus();
          try {
            nextInp.setSelectionRange(pos, pos);
          } catch {}
        }
      }, 150);
    } else if (t.dataset && t.dataset.noteFor) {
      setNote(app.state, t.dataset.noteFor, t.value);
      persist();
    }
  });

  $('#btnTheme').addEventListener('click', () => {
    app.state.settings.theme = effectiveTheme() === 'dark' ? 'light' : 'dark';
    persist();
    applyTheme();
  });

  $('#btnExamDate').addEventListener('click', () => {
    renderExamPresetsDialog();
    $('#dlgExam').showModal();
  });

  $('#btnSaveCustomDate').addEventListener('click', () => {
    const val = $('#customExamDate').value;
    if (!val) return;
    app.state.settings.examDate = val;
    app.state.settings.examLabel = '自訂電腦應試日';
    persist();
    updateTopbar();
    $('#dlgExam').close();
    showToast(`已設定自訂倒數日：${val}`);
  });

  $('#btnShortcuts').addEventListener('click', () => $('#dlgShortcuts').showModal());

  $('#btnSync').addEventListener('click', () => {
    $('#resetConfirmRow').hidden = true;
    const roomInput = $('#syncRoomInput');
    if (roomInput) roomInput.value = app.state.settings.roomId || DEFAULT_ROOM_ID;
    updateSyncUi();
    $('#dlgSync').showModal();
  });

  $('#btnApplyRoom').addEventListener('click', () => {
    const val = ($('#syncRoomInput').value || '').trim();
    if (!isValidRoomId(val)) {
      showToast('房號格式不符：限 4 至 64 碼英數字、底線（_）或連字號（-）');
      return;
    }
    app.state.settings.roomId = val;
    persist(false);
    if (app.cloudSync) app.cloudSync.switchRoom(val);
    updateSyncUi();
    showToast(`已切換雲端同步房號：${val}`);
  });

  $('#btnForceSync').addEventListener('click', async () => {
    if (!app.cloudSync) return;
    showToast('正在雙向同步雲端資料…');
    await app.cloudSync.pullNow();
    const ok = await app.cloudSync.pushNow();
    updateSyncUi();
    showToast(ok ? '已完成雙向雲端同步' : '目前離線，進度已暫存於本機');
  });

  $('#btnCopySyncCode').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(encodeSyncCode(app.state));
      showToast('已複製 ESG1. 同步碼');
    } catch {
      $('#syncCodeInput').value = encodeSyncCode(app.state);
      showToast('已將同步碼填入下方文字框，請手動複製');
    }
  });

  $('#btnCopySyncUrl').addEventListener('click', async () => {
    const url = `${location.origin}${location.pathname}#sync=${encodeURIComponent(encodeSyncCode(app.state))}`;
    try {
      await navigator.clipboard.writeText(url);
      showToast('已複製同步分享連結');
    } catch {
      $('#syncCodeInput').value = url;
      showToast('已將同步連結填入下方文字框，請手動複製');
    }
  });

  $('#btnDownloadJson').addEventListener('click', () => {
    const blob = new Blob([JSON.stringify(app.state, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `esg_basic_backup_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
    showToast('已下載 JSON 備份檔');
  });

  $('#btnApplySyncCode').addEventListener('click', () => {
    try {
      const incoming = decodeSyncCode($('#syncCodeInput').value);
      app.state = mergeState(app.state, incoming);
      persist();
      recomputeFiltered(false);
      render();
      $('#dlgSync').close();
      showToast('已完成時間戳合併匯入');
    } catch (err) {
      showToast(`匯入失敗：${err.message}`);
    }
  });

  $('#btnResetAllTrigger').addEventListener('click', () => {
    $('#resetConfirmRow').hidden = false;
  });
  $('#btnResetAllCancel').addEventListener('click', () => {
    $('#resetConfirmRow').hidden = true;
  });
  $('#btnResetAllConfirm').addEventListener('click', () => {
    const prevTheme = app.state.settings.theme;
    const prevRoom = app.state.settings.roomId || DEFAULT_ROOM_ID;
    app.state = createDefaultState();
    app.state.settings.theme = prevTheme;
    app.state.settings.roomId = prevRoom;
    app.state.updatedAt = Date.now();
    app.activeChapterId = 'ch0-roadmap';
    app.resumeBannerText = '';
    app.drafts = {};
    app.submitted = {};
    app.revealed = {};
    saveState(app.state);
    recomputeFiltered(true);
    render();
    $('#dlgSync').close();
    showToast('已清除本機全部紀錄（若雲端已有紀錄，下次同步會自動合併回填）');
  });

  document.addEventListener('keydown', (e) => {
    const tag = (e.target && e.target.tagName) || '';
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (document.querySelector('dialog[open]')) return;

    if (e.key === '?') {
      e.preventDefault();
      $('#dlgShortcuts').showModal();
      return;
    }

    const lower = e.key.toLowerCase();

    // Active Mock Exam keyboard shortcuts
    if (app.tab === 'mock' && app.mock && app.mock.status === 'running') {
      const k = app.mock.keys[app.mock.currentIdx];
      if (!k) return;
      if (['1', '2', '3', '4'].includes(e.key) || ['a', 'b', 'c', 'd'].includes(lower)) {
        e.preventDefault();
        const letter = ['1', '2', '3', '4'].includes(e.key) ? LETTERS[Number(e.key) - 1] : lower.toUpperCase();
        app.mock.answers[k] = app.mock.answers[k] === letter ? '' : letter;
        if (!app.mock.answers[k]) delete app.mock.answers[k];
        saveMockSession();
        render();
      } else if (e.key === 'ArrowLeft' && app.mock.currentIdx > 0) {
        e.preventDefault();
        app.mock.currentIdx -= 1;
        render();
      } else if (e.key === 'ArrowRight' && app.mock.currentIdx < app.mock.keys.length - 1) {
        e.preventDefault();
        app.mock.currentIdx += 1;
        render();
      }
      return;
    }

    if (app.tab !== 'practice' || app.state.settings.viewMode !== 'focus' || app.filtered.length === 0) return;
    const q = app.filtered[app.focusIdx];

    if (['1', '2', '3', '4'].includes(e.key)) {
      e.preventDefault();
      handlePickOption(q.k, LETTERS[Number(e.key) - 1]);
    } else if (['a', 'b', 'c', 'd'].includes(lower)) {
      e.preventDefault();
      handlePickOption(q.k, lower.toUpperCase());
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (app.submitted[q.k]) {
        if (app.focusIdx < app.filtered.length - 1) {
          app.focusIdx += 1;
          recordTabAndPracticeResume();
          render();
        }
      } else if (app.drafts[q.k]) {
        handleQuestionSubmit(q.k);
      }
    } else if (e.key === 'ArrowLeft' && app.focusIdx > 0) {
      e.preventDefault();
      app.focusIdx -= 1;
      recordTabAndPracticeResume();
      render();
    } else if (e.key === 'ArrowRight' && app.focusIdx < app.filtered.length - 1) {
      e.preventDefault();
      app.focusIdx += 1;
      recordTabAndPracticeResume();
      render();
    } else if (lower === 's') {
      e.preventDefault();
      toggleStar(app.state, q.k);
      persist();
      render();
    } else if (lower === 'r' && !app.submitted[q.k]) {
      e.preventDefault();
      app.revealed[q.k] = true;
      const updated = updateMastery(app.state.records[q.k], 'peeked', Date.now());
      applyRecordWithDedup(app.state, q, updated);
      persist();
      render();
    } else if (lower === 'n') {
      e.preventDefault();
      const noteEl = document.getElementById(`note-${q.k}`);
      if (noteEl) noteEl.focus();
    }
  });
}

function checkHashSync() {
  if (location.hash && location.hash.startsWith('#sync=')) {
    try {
      const code = decodeURIComponent(location.hash.slice(6));
      const incoming = decodeSyncCode(code);
      app.state = mergeState(app.state, incoming);
      persist();
      history.replaceState(null, '', location.pathname + location.search);
      showToast('已從同步連結自動合併跨裝置進度');
    } catch {
      showToast('網址中的同步碼無效，已忽略');
    }
  }
}

function restoreMockSession() {
  try {
    const raw = sessionStorage.getItem(MOCK_SESSION_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved && saved.status === 'running' && saved.remainingSec > 0) {
      app.mock = saved;
      startMockTimer();
    }
  } catch {
    sessionStorage.removeItem(MOCK_SESSION_KEY);
  }
}

function applyResumePracticePosition() {
  const rs = app.state.resume || {};
  if (rs.practiceKey) {
    const idx = app.filtered.findIndex((q) => q.k === rs.practiceKey);
    if (idx >= 0) {
      app.focusIdx = idx;
      app.sheetPage = Math.floor(idx / SHEET_PAGE_SIZE);
      return;
    }
  }
  if (Number.isFinite(rs.sheetPage)) {
    const maxPage = Math.max(0, Math.ceil(app.filtered.length / SHEET_PAGE_SIZE) - 1);
    app.sheetPage = Math.min(maxPage, Math.max(0, rs.sheetPage));
  }
}

function initCloudSync() {
  app.cloudSync = createCloudSync({
    getState: () => app.state,
    onStatus: (status, detail) => {
      app.syncStatus = status;
      app.syncDetail = detail;
      updateSyncUi();
    },
    onRemoteState: (merged, sourceLabel) => {
      app.state = merged;
      saveState(app.state);
      if (merged.reading && merged.reading.lastChapterId && app.tab === 'guide') {
        app.activeChapterId = merged.reading.lastChapterId;
      }
      recomputeFiltered(false);
      render();
      showToast(`已從${sourceLabel}合併最新進度`);
    },
  });
  app.cloudSync.start(app.state.settings.roomId || DEFAULT_ROOM_ID);
}

async function loadData() {
  try {
    const [bankRes, auditRes, guideRes] = await Promise.all([
      fetch('data/bank.cleaned.json'),
      fetch('data/audit_report.json'),
      fetch('data/guide.json'),
    ]);
    if (!bankRes.ok || !auditRes.ok || !guideRes.ok) {
      throw new Error('資料檔案讀取失敗');
    }
    const [bank, audit, guide] = await Promise.all([
      bankRes.json(),
      auditRes.json(),
      guideRes.json(),
    ]);
    app.bank = bank;
    app.audit = audit;
    app.guide = guide;
    app.byKey = new Map(bank.questions.map((q) => [q.k, q]));

    recomputeFiltered(false);
    applyResumePracticePosition();
    render();
    initCloudSync();
  } catch (err) {
    $('#viewRoot').innerHTML = `
      <div class="state-box">
        <h3>無法載入題庫資料</h3>
        <p>${esc(err.message || '請確認網路連線或重新整理頁面。')}</p>
        <div style="display: flex; gap: var(--space-xs); justify-content: center;">
          <button type="button" class="btn btn-primary btn-sm" data-action="retryLoad">重新載入</button>
        </div>
      </div>`;
  }
}

function registerServiceWorker() {
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
}

checkHashSync();
readUrlParams();
bindEvents();
applyTheme();
updateTopbar();
restoreMockSession();
loadData();
registerServiceWorker();
