import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  gradeQuestion,
  updateMastery,
  evaluateMockExam,
  buildMockPaper,
  filterQuestions,
  computeTopicDiagnostics,
  buildYamolSearchUrl,
  daysUntilDate,
} from '../public/js/quiz-engine.js';
import {
  createDefaultState,
  applyRecordWithDedup,
  mergeState,
  encodeSyncCode,
  decodeSyncCode,
  toggleStar,
  isStarred,
  setNote,
  getNoteText,
} from '../public/js/storage.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const bank = JSON.parse(fs.readFileSync(path.join(__dirname, '../public/data/bank.cleaned.json'), 'utf8'));

test('evaluateMockExam enforces 70-point (56/80) pass threshold', () => {
  const mk = (correct, total = 80) =>
    Array.from({ length: total }, (_, i) => ({
      k: `q:${i}`,
      sj: i < 26 ? 'C1' : i < 48 ? 'C2' : i < 60 ? 'C3' : 'C4',
      tp: i < 26 ? 'C101 永續介紹' : 'C406 漂綠問題與案例',
      selected: 'A',
      correct: i < correct,
    }));

  const fail = evaluateMockExam(mk(55));
  assert.equal(fail.score, 68.8);
  assert.equal(fail.passed, false);

  const pass = evaluateMockExam(mk(56));
  assert.equal(pass.score, 70);
  assert.equal(pass.passed, true);

  const perfect = evaluateMockExam(mk(80));
  assert.equal(perfect.score, 100);
  assert.equal(perfect.passed, true);
});

test('gradeQuestion supports official dual answers and peeked anti-inflation', () => {
  const multiQ = { k: 'esg-115-5:40', a: 'A', va: ['A', 'C'] };
  assert.equal(gradeQuestion(multiQ, 'A', false).outcome, 'correct');
  assert.equal(gradeQuestion(multiQ, 'C', false).outcome, 'correct');
  assert.equal(gradeQuestion(multiQ, 'B', false).outcome, 'wrong');
  assert.equal(gradeQuestion(multiQ, 'A', true).outcome, 'peeked');
});

test('updateMastery progresses Leitner tiers [0,1,3,7] and resets on wrong', () => {
  const t0 = 1_700_000_000_000;
  let rec = updateMastery(null, 'correct', t0);
  assert.equal(rec.mastery, 1);
  assert.equal(rec.rightCount, 1);
  rec = updateMastery(rec, 'correct', t0 + 1000);
  assert.equal(rec.mastery, 2);
  rec = updateMastery(rec, 'correct', t0 + 2000);
  assert.equal(rec.mastery, 3);
  rec = updateMastery(rec, 'peeked', t0 + 3000);
  assert.equal(rec.mastery, 3);
  assert.equal(rec.peekCount, 1);
  rec = updateMastery(rec, 'wrong', t0 + 4000);
  assert.equal(rec.mastery, 0);
  assert.equal(rec.wrongCount, 1);
  assert.equal(rec.nextReviewAt, t0 + 4000);
});

test('buildMockPaper returns 80 unique questions for every mode', () => {
  const newPaper = buildMockPaper(bank.questions, { mode: 'new_edition', count: 80 });
  assert.equal(newPaper.length, 80);
  assert.equal(new Set(newPaper.map((q) => q.k)).size, 80);

  const balanced = buildMockPaper(bank.questions, { mode: 'balanced_all', count: 80 });
  assert.equal(balanced.length, 80);
  assert.equal(new Set(balanced.map((q) => q.k)).size, 80);

  const official = buildMockPaper(bank.questions, { mode: 'official_paper', paperId: 'esg-115-6' });
  assert.equal(official.length, 80);
  assert.equal(official[0].n, 1);
  assert.equal(official[79].n, 80);
});

test('filterQuestions & computeTopicDiagnostics work on real bank data', () => {
  const newEd = filterQuestions(bank.questions, { edition: '115-new', dedup: false }, createDefaultState());
  assert.equal(newEd.length, 320);
  const diags = computeTopicDiagnostics(bank.questions.filter((q) => q.canonical), createDefaultState());
  assert.equal(diags.length, 17);
  assert.ok(buildYamolSearchUrl('歐盟於 2020 年 6 月發布').includes('yamol.tw/s.php?k='));
  assert.ok(Number.isFinite(daysUntilDate('2027-03-14')));
});

test('storage dedup mirroring, mergeState & ESG1 sync code round-trip', () => {
  const dupQ = bank.questions.find((q) => q.canonical && q.dupPeers.length > 0);
  assert.ok(dupQ, 'Should find at least one dedup question');
  const sA = createDefaultState();
  const rec = updateMastery(null, 'correct', 2000);
  applyRecordWithDedup(sA, dupQ, rec);
  assert.equal(sA.records[dupQ.dupPeers[0]].mastery, 1);
  toggleStar(sA, dupQ.k, 3000);
  setNote(sA, dupQ.k, '必背口訣', 3500);

  const code = encodeSyncCode(sA);
  assert.ok(code.startsWith('ESG1.'));
  const decoded = decodeSyncCode(code);
  assert.equal(isStarred(decoded, dupQ.k), true);
  assert.equal(getNoteText(decoded, dupQ.k), '必背口訣');

  const sB = createDefaultState();
  setNote(sB, dupQ.k, '舊筆記', 1000);
  const merged = mergeState(sB, decoded);
  assert.equal(getNoteText(merged, dupQ.k), '必背口訣');
});
