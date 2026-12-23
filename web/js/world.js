// 충돌: 블렌더가 내보낸 상자(inn.json solids)로 걷기, 계단, 시야 가림을 계산한다.
// 상자 = [minX, minY, minZ, maxX, maxY, maxZ] (three 좌표, m)
import * as THREE from 'three';

export const FLOOR_H = 4.6;
export const ue = (X, Y, floor = 0, up = 0) => new THREE.Vector3(Y / 100, floor * FLOOR_H + up, -X / 100);

export class World {
  constructor(solids) {
    this.cell = 2;
    this.grid = new Map();
    this.boxes = [];
    for (const b of solids) this.add(b);
  }
  key(i, k) { return i * 100003 + k; }
  add(b, tag) {
    const box = { b, tag, on: true };
    this.boxes.push(box);
    const c = this.cell;
    for (let i = Math.floor(b[0] / c); i <= Math.floor(b[3] / c); i++)
      for (let k = Math.floor(b[2] / c); k <= Math.floor(b[5] / c); k++) {
        const key = this.key(i, k);
        if (!this.grid.has(key)) this.grid.set(key, []);
        this.grid.get(key).push(box);
      }
    return box;
  }
  near(x0, z0, x1, z1, fn) {
    const c = this.cell, seen = new Set();
    for (let i = Math.floor(Math.min(x0, x1) / c); i <= Math.floor(Math.max(x0, x1) / c); i++)
      for (let k = Math.floor(Math.min(z0, z1) / c); k <= Math.floor(Math.max(z0, z1) / c); k++) {
        const list = this.grid.get(this.key(i, k));
        if (!list) continue;
        for (const box of list) if (box.on && !seen.has(box)) { seen.add(box); if (fn(box.b) === false) return; }
      }
  }
  // 발밑에서 올라설 수 있는 가장 높은 면 (없으면 -Infinity)
  groundAt(x, z, r, feet, step) {
    let g = -Infinity;
    this.near(x - r, z - r, x + r, z + r, b => {
      if (x + r <= b[0] || x - r >= b[3] || z + r <= b[2] || z - r >= b[5]) return;
      if (b[4] <= feet + step && b[4] > g) g = b[4];
    });
    return g;
  }
  blocked(x, z, r, feet, head, step) {
    let hit = false;
    this.near(x - r, z - r, x + r, z + r, b => {
      if (x + r <= b[0] || x - r >= b[3] || z + r <= b[2] || z - r >= b[5]) return;
      if (b[4] > feet + step && b[1] < head) { hit = true; return false; }
    });
    return hit;
  }
  // a→b 선분이 상자에 막히는지 (시야, 조사 대상 보이는지)
  segmentBlocked(a, b) {
    let hit = false;
    const d = [b.x - a.x, b.y - a.y, b.z - a.z], o = [a.x, a.y, a.z];
    this.near(a.x, a.z, b.x, b.z, bx => {
      let t0 = 0, t1 = 1;
      for (let i = 0; i < 3; i++) {
        const lo = bx[i], hi = bx[i + 3];
        if (Math.abs(d[i]) < 1e-9) { if (o[i] < lo || o[i] > hi) return; continue; }
        let ta = (lo - o[i]) / d[i], tb = (hi - o[i]) / d[i];
        if (ta > tb) [ta, tb] = [tb, ta];
        t0 = Math.max(t0, ta); t1 = Math.min(t1, tb);
        if (t0 > t1) return;
      }
      hit = true; return false;
    });
    return hit;
  }
}
