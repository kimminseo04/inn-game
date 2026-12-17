// 추리: 단서 수첩, 모순 찌르기, 지목 판정, 단계 잠금 (UE판 InnCase/InnStory 그대로).
// 틀렸을 때 정답이나 힌트를 절대 알려 주지 않는다. 엉뚱한 단서 = 반응 없음, 틀린 지목 = 등불 하나 꺼짐.
export class Case {
  constructor(data) {
    this.d = data;
    this.found = new Set(); this.order = []; this.used = new Set();
    this.lanterns = data.lanterns; this.solved = false;
  }
  clue(id) { return this.d.clues.find(c => c.id === id); }
  has(id) { return this.found.has(id); }
  finished() { return this.lanterns <= 0; }   // 윤 지목(1부 해결) 뒤에도 이야기는 이어진다 (Gemini PR #35)
  add(id) {
    if (this.finished() || !id || this.found.has(id) || !this.clue(id)) return false;
    this.found.add(id); this.order.push(id); return true;
  }
  present(who, clueId) {
    if (this.finished() || !this.found.has(clueId)) return null;
    const c = this.d.contradictions.find(c => c.who === who && c.clue === clueId);
    if (!c) return null;
    if (!this.used.has(who)) { this.used.add(who); this.add(c.reveals); }
    return c.line;
  }
  accuse(who, evidence) {
    if (this.solved) return 'correct';
    if (this.finished()) return 'lost';
    const req = this.d.required;
    let ok = this.d.suspects.includes(who) && who === this.d.culprit && evidence.length === req.length;
    for (const e of evidence) ok = ok && this.found.has(e);
    for (const r of req) ok = ok && evidence.includes(r);
    if (ok) { this.solved = true; this.add('Confession'); return 'correct'; }
    this.lanterns = Math.max(0, this.lanterns - 1);
    return this.lanterns === 0 ? 'lost' : 'wrong';
  }
  // 지금 풀고 있는 단계 (0부터). 앞 단계를 다 풀어야 다음으로 센다.
  stage() {
    let n = 0;
    for (const s of this.d.stages) { if (!s.needs.every(id => this.found.has(id))) return n; n++; }
    return n;
  }
}
