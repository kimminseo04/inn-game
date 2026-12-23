// 인물: 뼈대 모델(블렌더 rig.py, 동작 Idle/Walk/Run/Greet/Talk), 서성이기, 인물끼리 대화, 밤 추격 (UE판 InnMotion 그대로)
import * as THREE from 'three';

const ROLE_FILE = r => r.toLowerCase();
// 밤에 쫓는 요괴: 사람 역할 중 소리·연·윤·무 빼고 (UE판 bSpirit)
const NOT_SPIRIT = new Set(['Sori', 'Clerk', 'Keeper', 'Boat']);

export class Npc {
  constructor(game, gltf, place, pos) {
    this.g = game; this.place = place; this.role = place.who;
    this.root = gltf.scene; this.root.position.copy(pos);
    this.home = pos.clone(); this.goal = pos.clone();
    this.bath = !!place.bath;
    this.wanders = !this.bath && !place.stay && this.role !== 'Stone';
    this.spirit = !NOT_SPIRIT.has(this.role);
    this.mixer = new THREE.AnimationMixer(this.root);
    this.acts = {};
    for (const clip of gltf.animations) this.acts[clip.name] = this.mixer.clipAction(clip);
    this.cur = null; this.once = 0; this.rest = 1 + Math.random() * 3;
    this.chat = 0; this.chatWith = null; this.chatCheck = 0;
    this.speed = 0; this.alert = 0; this.search = 0; this.lastSeen = null;
    this.root.traverse(o => { if (o.isMesh) { o.frustumCulled = false; } });
    // 키가 천장(4.4m)보다 큰 모델(사계절 정령 약 4.5m)은 2.2m로 맞춘다
    const h = new THREE.Box3().setFromObject(this.root).getSize(new THREE.Vector3()).y;
    if (h > 2.4) this.root.scale.setScalar(2.2 / h);
    // 발이 미끄러지지 않게: 동작 원래 속도 = 디딘 발이 뒤로 가는 속도 (tools/blender/gpt_adapt.py가 재서 GLB에 넣음)
    const ud = gltf.scene.userData || {}, k = this.root.scale.x;
    this.walkV = (ud.walkV || .7) * k; this.runV = (ud.runV || 1.4) * k;
    if (this.bath) this.root.position.y -= .5;
    this.play('Idle');
  }
  play(name, fade = .25) {
    const a = this.acts[name]; if (!a || this.cur === name) return;
    a.reset().play(); if (this.cur && this.acts[this.cur]) a.crossFadeFrom(this.acts[this.cur], fade, false);
    this.cur = name;
  }
  playOnce(name) {
    const a = this.acts[name]; if (!a) return;
    this.play(name, .15); this.once = a.getClip().duration * .95;
  }
  face(dir, rate, dt) {
    if (dir.lengthSq() < 1e-6) return;
    const want = Math.atan2(dir.x, dir.z);
    let d = want - this.root.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d));
    this.root.rotation.y += d * Math.min(1, rate * dt);
  }
  free() { return this.wanders && this.chat <= 0 && this.once <= 0 && this.g.talking?.npc !== this; }
  step(dir, v, dt) {
    const p = this.root.position, w = this.g.world;
    const nx = p.x + dir.x * v * dt, nz = p.z + dir.z * v * dt;
    const x0 = p.x, z0 = p.z;
    const pl = this.g.player.pos, near = (x, z) => Math.abs(pl.y - p.y) < 1.5 && Math.hypot(x - pl.x, z - pl.z) < .62 && Math.hypot(x - pl.x, z - pl.z) < Math.hypot(p.x - pl.x, p.z - pl.z);
    if (!w.blocked(nx, p.z, .25, p.y, p.y + 1.4, .4) && !near(nx, p.z)) p.x = nx;
    if (!w.blocked(p.x, nz, .25, p.y, p.y + 1.4, .4) && !near(p.x, nz)) p.z = nz;
    const gr = w.groundAt(p.x, p.z, .2, p.y, .4);
    if (gr > -1e9 && !this.bath) p.y = gr;
    return Math.hypot(p.x - x0, p.z - z0);                 // 실제로 간 거리 (막히면 0)
  }
  update(dt) {
    this.mixer.update(dt * (this.cur === 'Walk' ? Math.max(.35, this.speed / this.walkV) : this.cur === 'Run' ? Math.max(.6, this.speed / this.runV) : 1));
    if (this.g.talking?.npc === this) { this.face(this.g.player.pos.clone().sub(this.root.position), 4, dt); if (this.once <= 0) this.play('Talk'); this.once -= dt; return; }
    if (this.once > 0) { this.once -= dt; return; }
    const hunting = this.spirit && this.hunt(dt);
    if (!hunting && this.wanders) this.wander(dt);
    if (!hunting && this.chat > 0) return;
    const s = this.speed;
    this.play(s < .15 ? 'Idle' : s < 2 ? 'Walk' : 'Run');
  }
  wander(dt) {
    const p = this.root.position, pl = this.g.player.pos;
    this.speed += (0 - this.speed) * Math.min(1, 6 * dt);
    if (this.chat > 0) {
      this.chat -= dt;
      if (this.chatWith) this.face(this.chatWith.root.position.clone().sub(p), 4, dt);
      this.play('Talk');
      if (this.chat <= 0) { this.chatWith = null; this.rest = 1; this.goal.copy(p); }
      return;
    }
    if ((this.chatCheck -= dt) <= 0) {
      this.chatCheck = 1.5 + Math.random() * 1.5;
      for (const o of this.g.npcs) {
        if (o === this || !o.free() || !this.free()) continue;
        if (o.root.position.distanceTo(p) > 2 || Math.random() > .5) continue;
        this.chat = o.chat = 4 + Math.random() * 4; this.chatWith = o; o.chatWith = this; return;
      }
    }
    const toP = pl.clone().sub(p); toP.y = 0;
    if (toP.length() < 1.7 && Math.abs(pl.y - p.y) < 2) { this.face(toP, 4, dt); return; }   // 주인공이 오면 멈추고 바라본다
    if (this.rest > 0) { this.rest -= dt; return; }
    const to = this.goal.clone().sub(p); to.y = 0;
    if (to.length() < .12) {
      const a = Math.random() * Math.PI * 2, r = .4 + Math.random();
      this.goal.set(this.home.x + Math.cos(a) * r, p.y, this.home.z + Math.sin(a) * r);
      this.rest = 2 + Math.random() * 4; return;
    }
    const dir = to.normalize(), v = .7;
    const before = p.clone(); this.step(dir, v, dt);
    if (before.distanceTo(p) < v * dt * .5) { this.goal.copy(p); this.rest = 1; return; }   // 막히면 쉬었다 다른 곳으로
    this.speed = v; this.face(dir, 3, dt);
  }
  hunt(dt) {
    const g = this.g, pl = g.player;
    if (g.night < .5 && !g.exposed) { this.alert = 0; this.search = 0; return false; }
    const p = this.root.position, q = pl.pos;
    const flat = q.clone().sub(p); flat.y = 0;
    const dist = flat.length();
    const low = pl.crouch;
    const hidden = low && g.hiddenAt(q);                     // Gemini: 숨을 곳(O)에서 웅크리면 안 보인다
    const sight = low ? 2.8 : 9;
    const fwd = new THREE.Vector3(Math.sin(this.root.rotation.y), 0, Math.cos(this.root.rotation.y));
    const front = fwd.dot(flat.clone().normalize()) > .5;    // 앞쪽 120도
    const loud = !low && pl.speed > 3 && dist < 6;           // 뛰는 발소리는 뒤에서도 들린다
    let see = false;
    if (!hidden && dist < sight && Math.abs(q.y - p.y) < 2.5 && (front || loud))
      see = !g.world.segmentBlocked(p.clone().setY(p.y + 1.3), q.clone().setY(q.y + .5));
    this.alert = Math.min(1, Math.max(0, this.alert + (see ? dt * 1.5 : -dt * .25)));
    if (see) { this.lastSeen = q.clone(); this.search = 6; } else this.search -= dt;
    if (this.alert <= .05 && this.search <= 0) { this.speed += (0 - this.speed) * Math.min(1, 4 * dt); return false; }
    const target = see ? q : (this.lastSeen || p);
    const dir = target.clone().sub(p); dir.y = 0;
    const v = see && this.alert > .6 ? 2.5 : 1.2;            // 주인공 걷기 2.1, 뛰기 4.2
    // 벽에 막히면 실제 움직인 만큼만 걷기·뛰기 재생 (제자리 달리기·발 미끄러짐 방지)
    if (dir.length() > .3) { dir.normalize(); const d = this.step(dir, v, dt); this.face(dir, 6, dt); this.speed = dt > 0 ? Math.min(v, d / dt) : 0; }
    else if (!see) { this.root.rotation.y += 1.57 * dt; this.speed = 0; }   // 두리번거린다
    if (dist < .85 && see) { g.caught(); this.alert = 0; this.search = 0; }
    return true;
  }
}

export async function loadNpcs(game, loader, places, ue) {
  const out = [];
  await Promise.all(places.filter(p => p.who).map(async pl => {
    let gltf;
    try { gltf = await loader.loadAsync(`assets/chars/${ROLE_FILE(pl.who)}.glb`); }
    catch (e) { console.error('인물 모델을 못 불러옴', pl.who, e); return; }   // 한 명이 없어도 게임은 열린다
    const pos = ue(pl.at[0], pl.at[1], pl.floor || 0);
    const n = new Npc(game, gltf, pl, pos);
    game.scene.add(n.root); out.push(n);
  }));
  return out;
}

export const ROLE_MODEL = { Clerk: 'clerk', Keeper: 'keeper', Boat: 'boat', Reed: 'reed', Petal: 'petal', Stone: 'stone', Soot: 'soot', Fold: 'fold' };
