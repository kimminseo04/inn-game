// 화면 글자: 조사 안내, 자막, 알림, 단서 수첩, 결말 (UE판 InnHUD 문구 그대로)
const $ = id => document.getElementById(id);

export class UI {
  constructor(game) {
    this.g = game;
    this.book = false; this.current = null; this.pinned = null;
    this.reverse = false; this.pinnedReverse = false; this.row = 0;
    this.accusing = false; this.selected = [];
    this.toastT = 0; this.first = true;
  }
  prompt(text) { $('prompt').textContent = text ? `[E] ${text}` : ''; }
  subtitle(who, line) { $('sub').style.display = 'block'; $('sub-who').textContent = who; $('sub-line').textContent = line; }
  clearSub() { $('sub').style.display = 'none'; }
  toast(text, sec = 3) { const t = $('toast'); t.textContent = text; t.style.opacity = 1; this.toastT = sec; }
  tick(dt) {
    if (this.toastT > 0 && (this.toastT -= dt) <= 0) $('toast').style.opacity = 0;
    const c = this.g.case;
    $('top').textContent = c.finished() ? '' : this.first
      ? '누가 동생 소리의 배표를 바꿨을까?    WASD 이동    E 조사    M 수첩' : '';
    if (c.finished()) this.ending();
  }
  toggleBook() {
    this.book = !this.book; this.accusing = false; this.selected = [];
    $('book').hidden = !this.book; if (this.book) { this.first = false; this.draw(); }
  }
  item(id, reverse, left) {
    const c = this.g.case, L = this.g.story.ledger;
    if (!id) return `<p class="hint">${left ? 'P   여기에 고정' : '숫자키로 꺼내기'}</p>`;
    const clue = c.clue(id);
    let h = `<h3>${clue.title}</h3><p>${clue.note}</p>`;
    if (id === 'Tickets') {
      h += reverse ? `<p>발권 번호    ${String(L.number).padStart(3, '0')}</p><p style="color:#9f2e1a">야간편   ·   한 사람</p>`
                   : `<p>나루 승선권     /     해</p><p style="color:#9f2e1a">해는 산 사람, 달은 망자</p>`;
    }
    if (id === 'Seal') {
      h += '<table><tr><td>번호</td><td>이름</td><td>표식</td></tr>' + L.rows.map((r, i) =>
        `<tr class="${i === (left ? -1 : this.row) ? 'ruler' : ''}"><td>${String(r[0]).padStart(3, '0')}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join('') + '</table>';
    }
    const M = this.g.story.market;
    if (id === 'VoiceFragment' && M) h += `<p>목소리에 묶인 거래표    ${String(M.voice).padStart(3, '0')}</p>`;
    if (id === 'MarketLedger' && M) {
      h += '<table><tr><td>거래</td><td>물건</td><td>실은 곳</td></tr>' + M.rows.map((r, i) =>
        `<tr class="${i === (left ? -1 : (this.mrow || 0)) ? 'ruler' : ''}"><td>${String(r[0]).padStart(3, '0')}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join('') + '</table>';
    }
    h += `<p class="hint">${left ? 'P   오른쪽으로 옮기기' : id === 'Tickets' ? 'F   뒤집기' : (id === 'Seal' || id === 'MarketLedger') ? 'F   다음 줄에 자 놓기' : ''}</p>`;
    return h;
  }
  draw() {
    if (!this.book) return;
    const c = this.g.case, talk = this.g.talking;
    $('book-title').textContent = this.accusing
      ? `${talk ? talk.name : ''}에게 내밀 증거    ${this.selected.length}개 고름` : '천등여관    /    야간 접수부';
    $('book-lamps').textContent = `등불 ${c.lanterns}    M 덮기`;
    const pages = Math.max(1, Math.ceil(c.order.length / 9)), pg = Math.min(this.page || 0, pages - 1);
    $('book-list').innerHTML = (c.order.slice(pg * 9, pg * 9 + 9).map((id, i) => {
      const cls = this.accusing ? (this.selected.includes(id) ? 'sel' : '') : (id === this.current || id === this.pinned ? 'on' : '');
      return `<li class="${cls}">${i + 1}   ${c.clue(id).title}</li>`;
    }).join('') || '<li>E로 조사를 마치면 기록된다</li>') + (pages > 1 ? `<li class="hint">← → 쪽 넘기기   ${pg + 1} / ${pages}</li>` : '');
    $('book-left').innerHTML = this.item(this.pinned, this.pinnedReverse, true);
    $('book-right').innerHTML = this.item(this.current, this.reverse, false);
    $('book-keys').innerHTML = this.accusing ? '숫자   선택·해제      Enter   지목 확정      Q   취소'
      : '숫자   꺼내기      P   고정·교환      F   오른쪽 뒤집기·줄 이동      C   대조<br>대화 중    Space   오른쪽 물건 내밀기      Q   지목 준비';
  }
  ending() {
    const e = $('end'); if (!e.hidden) return;
    const c = this.g.case;
    let h = '<h2>마지막 등불이 꺼졌다</h2><p>물안개가 걷혔을 때, 소리의 배는 이미 강을 건넌 뒤였다.</p>';
    h += '<p style="color:#e8b85c">R   처음부터 다시</p>';
    e.innerHTML = h; e.hidden = false; this.clearSub(); this.prompt(''); document.exitPointerLock?.();
  }
  // 1부 사건 해결: 엔딩이 아니라 막간. 닫으면 계속 논다 (Gemini PR #35)
  interlude() {
    const e = $('end');
    e.innerHTML = '<h2>1부  사건 해결</h2>'
      + '<p>윤  “네가 동생을 건져 올리고 가라앉던 날, 난 네게 하루만 더 주고 싶었어.”</p>'
      + '<p>“그래서 소리를 대신 태웠어?”   윤은 대답 없이 배를 돌렸다.</p>'
      + '<p style="color:#e8b85c">Enter   계속</p>';
    e.hidden = false; this.inInterlude = true; this.clearSub(); this.prompt(''); document.exitPointerLock?.();
  }
  finale() {                                                // 8단계 끝: 진짜 엔딩 (Gemini PR #35)
    const e = $('end'), f = this.g.story.finale;
    e.innerHTML = `<h2>${f.title}</h2>` + f.lines.map(l => `<p>${l}</p>`).join('') + '<p style="color:#e8b85c">R   처음부터 다시</p>';
    e.hidden = false; this.done = true; this.clearSub(); this.prompt(''); document.exitPointerLock?.();
  }
  closeInterlude() { $('end').hidden = true; this.inInterlude = false; }
}
