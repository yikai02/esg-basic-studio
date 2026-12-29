/**
 * Pure, DOM-free quiz & spaced-repetition engine for ESG Basic Exam Studio.
 * Aligns with official SFI / TABF / TII rules (80 MCQs, 90 min, 70 pts pass).
 * Works identically in browser ES modules and Node.js test runner.
 */

export const LEITNER_INTERVAL_DAYS = Object.freeze([0, 1, 3, 7]);
export const DAY_MS = 86_400_000;
export const MOCK_DURATION_SEC = 90 * 60;
export const MOCK_TOTAL_QUESTIONS = 80;
export const MOCK_PASS_SCORE = 70;

export const EXAM_PRESETS = Object.freeze([
  {
    id: '116-1',
    label: '116年第1次（保發中心）',
    org: 'TII',
    examDate: '2027-01-24',
    regWindow: '115/11/02 – 115/12/23（已截止）',
    weekday: '日',
  },
  {
    id: '116-2',
    label: '116年第2次（金研院）',
    org: 'TABF',
    examDate: '2027-03-14',
    regWindow: '116/01/19 – 116/02/22 17:00',
    weekday: '日',
  },
  {
    id: '116-3',
    label: '116年第3次（保發中心）',
    org: 'TII',
    examDate: '2027-05-30',
    regWindow: '116/03/08 – 116/04/28 17:00',
    weekday: '日',
  },
  {
    id: '116-4',
    label: '116年第4次（證基會）',
    org: 'SFI',
    examDate: '2027-08-01',
    regWindow: '116/05/10 – 116/06/25 24:00',
    weekday: '日',
  },
  {
    id: '116-5',
    label: '116年第5次（金研院）',
    org: 'TABF',
    examDate: '2027-10-16',
    regWindow: '116/08/24 – 116/09/20 17:00',
    weekday: '六',
  },
  {
    id: '116-6',
    label: '116年第6次（證基會）',
    org: 'SFI',
    examDate: '2027-12-05',
    regWindow: '116/09/06 – 116/10/22 24:00',
    weekday: '日',
  },
]);

export const DOMAIN_NAMES = Object.freeze({
  C1: '永續基本概念',
  C2: '永續資訊揭露',
  C3: '永續風險管理與治理',
  C4: '永續金融',
});

export const EDITION_LABELS = Object.freeze({
  all: '全部 10 份官方真題',
  '115-new': '115/6 新制真題（115-3～6）',
  'pre-115': '115/6 改版前歷屆（113～115-2）',
});

export const TAG_LABELS = Object.freeze({
  edition_115_new: '115/6 新制',
  high_freq: '高頻必考',
  taiwan_law: '國內法規',
  intl_standard: '國際準則',
  finance_product: '金融商品與實務',
});

export const ORG_LABELS = Object.freeze({
  SFI: '證基會',
  TABF: '金研院',
  TII: '保發中心',
  EXTRA: '外部匯入',
});

export const ALERT_LABELS = Object.freeze({
  law_superseded: '法規/名稱已更新',
  official_revised_answer: '官方修正解答/多解',
  numeric_figure_update: '年度數據/時程異動',
});

export function normalizeAnswer(value) {
  if (!value) return '';
  const letters = Array.isArray(value) ? value.join('') : String(value);
  return [...new Set(letters.toUpperCase().replace(/[^ABCD]/g, ''))].sort().join('');
}

export function getValidAnswers(question) {
  if (Array.isArray(question.va) && question.va.length > 0) {
    return [...new Set(question.va.map((x) => normalizeAnswer(x)).filter(Boolean))].sort();
  }
  const single = normalizeAnswer(question.a);
  return single ? [single] : [];
}

/**
 * Grade a single-select ESG exam question. Supports official revised dual/multi-valid
 * answers via `question.va` (e.g. `['A', 'C']` when official answer accepts either).
 * Crucial integrity rule: if `wasRevealed` is true, outcome is 'peeked' so users
 * cannot inflate pure accuracy or Leitner mastery by revealing answers first.
 */
export function gradeQuestion(question, selected, wasRevealed = false) {
  const validList = getValidAnswers(question);
  const picked = normalizeAnswer(selected);
  const exactMatch = picked.length === 1 && validList.includes(picked);
  const outcome = wasRevealed ? 'peeked' : exactMatch ? 'correct' : 'wrong';
  return {
    correct: exactMatch,
    outcome,
    expected: validList.join(' / '),
    validAnswers: validList,
    selected: picked,
  };
}

/**
 * Leitner 4-tier spaced repetition updater (0 -> 1 -> 2 -> 3).
 * Preserves wrongCount/rightCount/peekCount history across retries.
 */
export function updateMastery(prev, outcome, nowMs = Date.now()) {
  const base = prev || {
    mastery: 0,
    rightCount: 0,
    wrongCount: 0,
    peekCount: 0,
    attempts: 0,
    lastAnswer: '',
    lastOutcome: '',
    nextReviewAt: 0,
    updatedAt: 0,
  };

  let mastery = Number.isFinite(base.mastery) ? base.mastery : 0;
  let rightCount = base.rightCount || 0;
  let wrongCount = base.wrongCount || 0;
  let peekCount = base.peekCount || 0;
  let nextReviewAt = base.nextReviewAt || 0;

  if (outcome === 'correct') {
    rightCount += 1;
    mastery = Math.min(LEITNER_INTERVAL_DAYS.length - 1, mastery + 1);
    nextReviewAt = nowMs + LEITNER_INTERVAL_DAYS[mastery] * DAY_MS;
  } else if (outcome === 'wrong') {
    wrongCount += 1;
    mastery = 0;
    nextReviewAt = nowMs;
  } else if (outcome === 'peeked') {
    peekCount += 1;
    if (nextReviewAt === 0) nextReviewAt = nowMs;
  }

  return {
    ...base,
    mastery,
    rightCount,
    wrongCount,
    peekCount,
    attempts: rightCount + wrongCount + peekCount,
    lastOutcome: outcome,
    nextReviewAt,
    updatedAt: nowMs,
  };
}

/**
 * Official passing rule for 永續發展基礎能力測驗:
 * 80 MCQs, 1.25 pts each (100 pts total), >= 70 pts (>= 56 correct) to pass, no penalty.
 */
export function evaluateMockExam(results) {
  const list = Array.isArray(results) ? results : [];
  const total = list.length;
  if (total === 0) {
    return {
      passed: false,
      score: 0,
      correct: 0,
      total: 0,
      unanswered: 0,
      byDomain: [],
      bySection: [],
      ruleText: '單節 80 題單選・90 分鐘・每題 1.25 分・達 70 分（56 題）合格，答錯不倒扣',
    };
  }

  let correct = 0;
  let unanswered = 0;
  const domMap = new Map();
  const secMap = new Map();

  for (const r of list) {
    if (!r.selected) unanswered += 1;
    if (r.correct) correct += 1;

    const sj = r.sj || 'C1';
    if (!domMap.has(sj)) domMap.set(sj, { code: sj, name: DOMAIN_NAMES[sj] || sj, total: 0, correct: 0 });
    const d = domMap.get(sj);
    d.total += 1;
    if (r.correct) d.correct += 1;

    const tp = r.tp || 'C101 永續介紹';
    if (!secMap.has(tp)) secMap.set(tp, { tp, code: tp.split(' ')[0], sj, total: 0, correct: 0 });
    const s = secMap.get(tp);
    s.total += 1;
    if (r.correct) s.correct += 1;
  }

  const score = Math.round((correct / total) * 1000) / 10;
  const byDomain = [...domMap.values()]
    .map((d) => ({ ...d, accuracy: d.total > 0 ? Math.round((d.correct / d.total) * 100) : 0 }))
    .sort((a, b) => a.code.localeCompare(b.code));
  const bySection = [...secMap.values()]
    .map((s) => ({ ...s, accuracy: s.total > 0 ? Math.round((s.correct / s.total) * 100) : 0 }))
    .sort((a, b) => a.accuracy - b.accuracy || b.total - a.total);

  return {
    passed: score >= MOCK_PASS_SCORE,
    score,
    correct,
    total,
    unanswered,
    byDomain,
    bySection,
    ruleText: '單節 80 題單選・90 分鐘・每題 1.25 分・達 70 分（答對 56 題）合格，答錯不倒扣',
  };
}

export function isSuperseded(question) {
  return (question.alerts || []).some((al) => al.code === 'law_superseded');
}

export function isDueForReview(record, nowMs = Date.now()) {
  if (!record) return false;
  if ((record.wrongCount || 0) === 0 && (record.mastery || 0) >= 3) return false;
  if (record.lastOutcome === 'wrong') return true;
  if ((record.nextReviewAt || 0) > 0 && record.nextReviewAt <= nowMs) return true;
  return false;
}

export function filterQuestions(questions, filters = {}, state = {}, nowMs = Date.now()) {
  const records = state.records || {};
  const stars = state.stars || {};
  const notes = state.notes || {};
  const qLower = (filters.search || '').trim().toLowerCase();

  return questions.filter((item) => {
    if (filters.domain && item.sj !== filters.domain) return false;
    if (filters.edition && filters.edition !== 'all' && item.edition !== filters.edition) return false;
    if (filters.topic && item.tp !== filters.topic) return false;
    if (Array.isArray(filters.topicCodes) && filters.topicCodes.length > 0) {
      const code = (item.tp || '').split(' ')[0];
      if (!filters.topicCodes.includes(code)) return false;
    }
    if (filters.paperId && item.pid !== filters.paperId) return false;
    if (filters.tag && !(item.tags || []).includes(filters.tag)) return false;
    if (filters.dedup && item.canonical === false) return false;
    if (filters.hideSuperseded && isSuperseded(item)) return false;
    if (filters.highFreqOnly && (item.dupCount || 0) < 1) return false;
    if (filters.hasAlert && (!item.alerts || item.alerts.length === 0)) return false;

    const rec = records[item.k];
    if (filters.status && filters.status !== 'all') {
      if (filters.status === 'due' && !isDueForReview(rec, nowMs)) return false;
      if (filters.status === 'wrong' && !(rec && (rec.wrongCount || 0) > 0)) return false;
      if (filters.status === 'unseen' && rec && (rec.attempts || 0) > 0) return false;
      if (filters.status === 'starred' && !(stars[item.k] && (stars[item.k] === true || stars[item.k].on))) return false;
      if (filters.status === 'mastered' && !(rec && rec.mastery >= 3)) return false;
      if (filters.status === 'hasNote' && !(notes[item.k] && notes[item.k].text && notes[item.k].text.trim())) {
        return false;
      }
    }

    if (qLower) {
      const hay = `${item.k} ${item.ptitle} ${item.tp} ${item.q} ${item.o.join(' ')} ${item.ex || ''}`.toLowerCase();
      if (!hay.includes(qLower)) return false;
    }

    return true;
  });
}

export function computeTopicDiagnostics(questions, state = {}, nowMs = Date.now()) {
  const records = state.records || {};
  const map = new Map();

  for (const q of questions) {
    if (!map.has(q.tp)) {
      map.set(q.tp, {
        tp: q.tp,
        code: q.tp.split(' ')[0],
        name: q.tp.replace(/^C\d+\s+/, ''),
        sj: q.sj,
        domainName: DOMAIN_NAMES[q.sj] || q.sj,
        total: 0,
        attempted: 0,
        pureAttempts: 0,
        pureCorrect: 0,
        wrongCount: 0,
        dueCount: 0,
        masteredCount: 0,
        questionsWithWrong: 0,
      });
    }
    const row = map.get(q.tp);
    row.total += 1;
    const rec = records[q.k];
    if (rec && (rec.attempts || 0) > 0) {
      row.attempted += 1;
      const rc = rec.rightCount || 0;
      const wc = rec.wrongCount || 0;
      row.pureAttempts += rc + wc;
      row.pureCorrect += rc;
      row.wrongCount += wc;
      if (wc > 0) row.questionsWithWrong += 1;
      if ((rec.mastery || 0) >= 3) row.masteredCount += 1;
      if (isDueForReview(rec, nowMs)) row.dueCount += 1;
    }
  }

  return [...map.values()]
    .map((row) => {
      const accuracy = row.pureAttempts > 0 ? Math.round((row.pureCorrect / row.pureAttempts) * 100) : null;
      const coverage = row.total > 0 ? Math.round((row.attempted / row.total) * 100) : 0;
      const weaknessScore =
        accuracy === null
          ? row.total * 0.25
          : (100 - accuracy) * 1.4 + row.dueCount * 12 + row.questionsWithWrong * 8;
      return { ...row, accuracy, coverage, weaknessScore };
    })
    .sort((a, b) => b.weaknessScore - a.weaknessScore || a.code.localeCompare(b.code));
}

export function shuffleWithRng(list, rng = Math.random) {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rng() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

/**
 * Build an 80-question mock exam paper.
 * - 'official_paper': exact original 80 questions (1..80) of `paperId`
 * - 'new_edition': prioritizes 115/6 new-edition questions balanced across C1–C4
 * - 'balanced_all': draws across all canonical non-superseded questions balanced across C1–C4
 */
export function buildMockPaper(questions, { mode = 'new_edition', paperId = '', count = MOCK_TOTAL_QUESTIONS, rng = Math.random } = {}) {
  if (mode === 'official_paper' && paperId) {
    return questions
      .filter((q) => q.pid === paperId)
      .sort((a, b) => a.n - b.n);
  }

  const cleanCanonical = questions.filter((q) => q.canonical !== false && !isSuperseded(q));
  if (mode === 'new_edition') {
    const newer = shuffleWithRng(cleanCanonical.filter((q) => q.edition === '115-new'), rng);
    const older = shuffleWithRng(cleanCanonical.filter((q) => q.edition !== '115-new'), rng);
    return [...newer, ...older].slice(0, count);
  }

  // Balanced across C1/C2/C3/C4 roughly mirroring official exam share (28/22/10/20)
  const targets = { C1: 26, C2: 22, C3: 12, C4: 20 };
  const chosen = [];
  const used = new Set();

  for (const [dom, quota] of Object.entries(targets)) {
    const pool = shuffleWithRng(cleanCanonical.filter((q) => q.sj === dom), rng);
    for (const q of pool.slice(0, quota)) {
      chosen.push(q);
      used.add(q.k);
    }
  }
  if (chosen.length < count) {
    const rest = shuffleWithRng(cleanCanonical.filter((q) => !used.has(q.k)), rng);
    chosen.push(...rest.slice(0, count - chosen.length));
  }
  return shuffleWithRng(chosen.slice(0, count), rng);
}

export function daysUntilDate(isoDate, nowMs = Date.now()) {
  if (!isoDate) return null;
  const target = new Date(`${isoDate}T00:00:00+08:00`).getTime();
  if (!Number.isFinite(target)) return null;
  const today = new Date(nowMs);
  const twMidnight = new Date(
    Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate()) - 8 * 3600 * 1000
  );
  return Math.ceil((target - twMidnight.getTime()) / DAY_MS);
}

export function buildYamolSearchUrl(questionText) {
  const clean = String(questionText || '')
    .replace(/^[0-9.\s]+/, '')
    .replace(/[()（）「」『』《》？?。，、：；]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 26);
  return `https://www.yamol.tw/s.php?k=${encodeURIComponent(`永續發展基礎能力 ${clean}`)}`;
}
