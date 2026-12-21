// 천등여관 · 자바스크립트 판. 블렌더가 만든 여관(assets/inn.glb)과 인물(assets/chars/*.glb)을 불러와 1인칭으로 돌아다닌다.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { World, ue, FLOOR_H } from './world.js';
import { Case } from './story.js';
import { UI } from './ui.js';
import { loadNpcs } from './npc.js';

const NPC_R = .32;                                      // 인물 몸 반지름 (주인공과 부딪힘)
// 가려는 자리가 인물 몸과 겹치면 막는다. 이미 겹쳐 있으면 멀어지는 쪽은 허용
const npcAt = (x, z, from, y) => game.npcs.some(n => { if (!n.root.visible) return false; const q = n.root.position;
  if (Math.abs(q.y - y) > 1.5) return false; const d = Math.hypot(x - q.x, z - q.z);
  return d < RADIUS + NPC_R && d < Math.hypot(from.x - q.x, from.z - q.z); });
const WALK = 2.1, RUN = 4.2, CROUCH = 1.1, EYE = 1.52, CROUCH_EYE = 1.1, RADIUS = .3, STEP = .4, RANGE = 2.6;
const DAY = 360, NIGHT = 240, FADE = 20;
const LIGHTS = 8;                                       // 동시에 켜는 등불 빛 (Iris Xe 성능)

// 불러오다 멈추면 화면에 이유를 띄운다 (민서: '불러오는 중'에서 안 넘어감)
const loadEl = document.getElementById('load');
const showErr = m => { if (loadEl && loadEl.textContent.startsWith('불러오는')) loadEl.textContent = '불러오다 멈췄어요: ' + m; };
addEventListener('error', e => showErr(e.message));
addEventListener('unhandledrejection', e => showErr(String(e.reason && e.reason.message || e.reason)));
const canvas = document.getElementById('view');
let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); }
catch (e) { document.getElementById('load').textContent = '이 브라우저에서 3D 화면(WebGL)을 켤 수 없어요. 크롬이나 엣지 최신판으로 열어 주세요.'; throw e; }
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.25));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(78, 1, .05, 120);
camera.rotation.order = 'YXZ';
scene.add(camera);
// 반사: 물과 젖은 나무에 주변 빛이 비친다 (Gemini 검토)
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture;
scene.environmentIntensity = .35;
// 구석·틈이 어두워지는 그림자(앰비언트 오클루전): 물건이 바닥에 붙어 보이고 입체감이 산다. 느리면 저절로 끈다.
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const ao = new GTAOPass(scene, camera, innerWidth, innerHeight);
ao.updateGtaoMaterial({ radius: .6, distanceExponent: 1.5, thickness: 1, scale: 1.2, samples: 12 });
ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 });
ao.blendIntensity = 1;
composer.addPass(ao); composer.addPass(new OutputPass());
let useAO = true, slow = 0;
const resize = () => { renderer.setSize(innerWidth, innerHeight, false); composer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); };
addEventListener('resize', resize); resize();

const game = { scene, npcs: [], talking: null, night: 0, exposed: false };
const hemi = new THREE.HemisphereLight(0xffd9b0, 0x4a2e1e, .8); scene.add(hemi);
const amb = new THREE.AmbientLight(0xffffff, .3); scene.add(amb);
scene.fog = new THREE.FogExp2(0x2a2018, .02);
scene.background = new THREE.Color(0x120c08);
const pool = [];
for (let i = 0; i < LIGHTS; i++) { const l = new THREE.PointLight(0xffc794, 0, 14, 1.3); scene.add(l); pool.push(l); }

// ------------------------------------------------------------------ 불러오기
const manager = new THREE.LoadingManager();
let got = 0;
manager.onProgress = (url, n, total) => { if (loadEl && loadEl.textContent.startsWith('불러오는')) loadEl.textContent = `불러오는 중… ${n + got}/${total + 2}`; };
manager.onError = url => showErr('파일을 못 받음 ' + url.split('/').pop());
const loader = new GLTFLoader(manager);
// 미리보기(아티팩트) 화면은 data: 주소 읽기를 막는다 → .gltf.json은 직접 풀어서 GLB로 바꿔 읽는다
const rawLoad = loader.loadAsync.bind(loader);
loader.loadAsync = async url => {
  if (!url.endsWith('.gltf.json')) return rawLoad(url);
  manager.itemStart(url);
  try {
    const j = await (await fetch(url)).json();
    const b64 = j.buffers[0].uri.split(',')[1], bin = atob(b64);
    const data = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) data[i] = bin.charCodeAt(i);
    j.buffers = [{ byteLength: data.length }];
    const enc = new TextEncoder().encode(JSON.stringify(j));
    const jl = (enc.length + 3) & ~3, bl = (data.length + 3) & ~3;
    const glb = new Uint8Array(12 + 8 + jl + 8 + bl), v = new DataView(glb.buffer);
    v.setUint32(0, 0x46546C67, true); v.setUint32(4, 2, true); v.setUint32(8, glb.length, true);
    v.setUint32(12, jl, true); v.setUint32(16, 0x4E4F534A, true); glb.fill(32, 20, 20 + jl); glb.set(enc, 20);
    v.setUint32(20 + jl, bl, true); v.setUint32(24 + jl, 0x004E4942, true); glb.set(data, 28 + jl);
    return await loader.parseAsync(glb.buffer, '');
  } finally { manager.itemEnd(url); }
};
const [story, inn, innGltf] = await Promise.all([
  fetch('data/story.json').then(r => { got++; return r.json(); }),
  fetch('assets/inn.json').then(r => { got++; return r.json(); }),
  loader.loadAsync('assets/inn.glb'),
]);
scene.add(innGltf.scene);
const glow = [];
innGltf.scene.traverse(o => {
  if (!o.isMesh) return;
  o.matrixAutoUpdate = false; o.updateMatrix();
  const m = o.material;
  if (m && m.emissiveIntensity !== undefined && m.emissive && m.emissive.getHex()) glow.push({ m, base: m.emissiveIntensity, color: m.emissive.clone() });
  if (m && m.map) { m.map.anisotropy = 4; m.map.colorSpace = THREE.SRGBColorSpace; }
  if (m && /lantern|ember|shoji|brass/.test(m.name)) m.side = THREE.DoubleSide;
  // 같은 자리에 겹친 면 깜빡임(벽 깨짐) 방지: 벽·바닥 위에 붙은 재질일수록 앞으로 당겨 그린다
  const RANK = { floor: 0, wallpaper: 0, ceiling: 0, panel: 1, plaster: 1, tatami: 1, stone: 1, cedar: 2, dark: 3 };
  const r = m ? (RANK[m.name.replace(/\.\d+$/, '')] ?? 4) : 0;
  if (r > 0) { m.polygonOffset = true; m.polygonOffsetFactor = -r * .5; m.polygonOffsetUnits = -r * 2; }
});
const world = new World(inn.solids);
game.world = world; game.story = story; game.case = new Case(story);
const lamps = inn.lamps.map(([x, y, z, b]) => ({ p: new THREE.Vector3(x, y, z), b, seed: Math.random() * 10 }));
const hides = inn.hides.map(h => new THREE.Box3(new THREE.Vector3(...h.min), new THREE.Vector3(...h.max)));
game.hiddenAt = q => hides.some(b => b.containsPoint(q.clone().setY(q.y + .5)));

// 잠금: 단계가 되기 전까지 길을 막는 금줄 (UE판 AInnGate)
const ropeMat = new THREE.MeshStandardMaterial({ color: 0x80140c, roughness: .6, emissive: 0x200000 });
const gates = story.gates.map(gd => {
  const c = ue(gd.at[0], gd.at[1], gd.floor || 0), sx = gd.size[1] / 100, sz = gd.size[0] / 100;
  const box = world.add([c.x - sx / 2, c.y, c.z - sz / 2, c.x + sx / 2, c.y + 3.2, c.z + sz / 2], 'gate');
  const rope = new THREE.Mesh(new THREE.BoxGeometry(Math.max(sx, .05), .05, Math.max(sz, .05)), ropeMat);
  rope.position.set(c.x, c.y + .95, c.z); scene.add(rope);
  const tags = [];
  for (let i = -1; i <= 1; i += 2) {
    const t = new THREE.Mesh(new THREE.PlaneGeometry(.12, .3), new THREE.MeshStandardMaterial({ color: 0xf2e6c8, side: THREE.DoubleSide }));
    t.position.set(c.x + (sx > sz ? i * sx / 4 : 0), c.y + .78, c.z + (sz > sx ? i * sz / 4 : 0)); scene.add(t); tags.push(t);
  }
  return { ...gd, c, box, rope, tags, said: -10, open: false };
});

// 6단계 수몰 마을: 밤이면 저지대 물이 차올라(+40cm) 들어갈 수 없다. 물에 남아 있으면 물귀신에게 끌려간다 (Gemini PR #35)
const flood = story.flood && (() => {
  const [x0, z0, x1, z1] = story.flood.rect;
  const water = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), new THREE.MeshStandardMaterial({ color: 0x1e4a48, roughness: .05, transparent: true, opacity: .82 }));
  water.rotation.x = -Math.PI / 2; water.position.set((x0 + x1) / 2, story.flood.floor + story.flood.day, (z0 + z1) / 2); scene.add(water);
  const box = world.add([x0, story.flood.floor, z0, x1, story.flood.floor + 2, z1], 'flood'); box.on = false;
  return { x0, z0, x1, z1, water, box, level: story.flood.day };
})();
function updateFlood(dt) {
  if (!flood) return;
  const f = story.flood, target = game.night > .5 ? f.night : f.day;
  flood.level += Math.sign(target - flood.level) * Math.min(Math.abs(target - flood.level), dt * .05);
  flood.water.position.y = f.floor + flood.level;
  const inside = player.pos.x > flood.x0 && player.pos.x < flood.x1 && player.pos.z > flood.z0 && player.pos.z < flood.z1;
  if (flood.level > .3 && inside) {                        // 차오른 물 속 = 물귀신. 마을 입구로 되돌린다
    player.pos.set(34.6, 0, -11); player.vy = 0;
    ui.toast('물귀신이 발목을 잡아끌었다… 겨우 마을 입구로 기어 나왔다.', 4);
  }
  flood.box.on = game.night > .5 && !inside;
}

// 대욕장 김: 탕 위로 천천히 피어오르는 흰 김
const steamTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
const pools = [[-3.6, -16], [-3.65, -21.5], [3.65, -21.5], [3.5, -16]];
const puffs = [];
for (let i = 0; i < 48; i++) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: steamTex, transparent: true, depthWrite: false, opacity: .0, fog: true }));
  const [px, pz] = pools[i % 4]; s.userData = { px, pz, t: Math.random() * 6, r: .2 + Math.random() * 1.5, a: Math.random() * 6.28 };
  scene.add(s); puffs.push(s);
}
// 김(스프라이트)이 그림자 효과(GTAO)의 깊이·법선 그리기에 들어가면 값이 깨져 검은 네모로 보인다 → 그 단계에서만 숨긴다
{ const aoRender = ao.render.bind(ao);
  ao.render = (...a) => { const v = puffs.map(s => s.visible); puffs.forEach(s => { s.visible = false; }); aoRender(...a); puffs.forEach((s, i) => { s.visible = v[i]; }); }; }
function steamPuffs(dt) {
  const near = player.pos.y < 2 && player.pos.z < -8;   // 욕탕 근처에서만 그린다 (성능)
  for (const s of puffs) {
    s.visible = near; if (!near) continue;
    const u = s.userData; u.t = (u.t + dt * .35) % 6; const k = u.t / 6;
    s.position.set(u.px + Math.cos(u.a + k) * u.r, .5 + k * 2.6, u.pz + Math.sin(u.a + k) * u.r);
    s.scale.setScalar(.8 + k * 2.2); s.material.opacity = Math.sin(k * Math.PI) * .35;
  }
}

// 조사 대상 (사람 + 물건)
const ui = new UI(game);
const talkables = story.places.map(pl => ({ ...pl, pos: ue(pl.at[0], pl.at[1], pl.floor || 0, pl.who ? 1.0 : .8), idx: -1 }));
game.npcs = await loadNpcs(game, loader, story.places, ue);
for (const t of talkables) if (t.who) t.npc = game.npcs.find(n => n.place.who === t.who);
document.getElementById('load').textContent = '클릭해서 시작';

// ------------------------------------------------------------------ 주인공 (1인칭)
const start = ue(story.start[0], story.start[1], 0);
const player = { pos: start.clone(), vy: 0, yaw: 0, pitch: 0, crouch: false, run: false, speed: 0, eye: EYE, bob: 0, ground: true, look: new THREE.Vector2() };
game.player = player;
const keys = new Set();
let safe = start.clone();
game.caught = () => {
  player.pos.copy(safe); player.vy = 0;
  ui.toast(game.exposed ? '……너, 여관의 것이 아니었구나.  (마지막으로 숨었던 곳에서 다시)' : '"숙소로 돌아가." 요괴가 너를 현관에 내던졌다. 아직 들키진 않았다.', 4);
};

function movePlayer(dt) {
  const busy = game.talking || ui.book;
  let fx = 0, fz = 0;
  if (!busy) {
    if (keys.has('KeyW')) fz += 1; if (keys.has('KeyS')) fz -= 1;
    if (keys.has('KeyD')) fx += 1; if (keys.has('KeyA')) fx -= 1;
  }
  const want = player.crouch ? CROUCH : player.run ? RUN : WALK;
  const sin = Math.sin(player.yaw), cos = Math.cos(player.yaw);
  let vx = (fx * cos - fz * sin), vz = (-fx * sin - fz * cos);
  const len = Math.hypot(vx, vz); if (len > 0) { vx /= len; vz /= len; }
  // 천천히 붙는 가속 (UE: 가속 900, 감속 1400)
  player.vel = player.vel || new THREE.Vector2();
  const tx = vx * want, tz = vz * want, a = Math.min(1, (len ? 9 : 14) * dt / want * 1.0);
  player.vel.x += (tx - player.vel.x) * a; player.vel.y += (tz - player.vel.y) * a;
  const p = player.pos, head = p.y + (player.crouch ? 1.2 : 1.75);
  const nx = p.x + player.vel.x * dt; if (!world.blocked(nx, p.z, RADIUS, p.y, head, STEP) && !npcAt(nx, p.z, p, p.y)) p.x = nx; else player.vel.x = 0;
  const nz = p.z + player.vel.y * dt; if (!world.blocked(p.x, nz, RADIUS, p.y, head, STEP) && !npcAt(p.x, nz, p, p.y)) p.z = nz; else player.vel.y = 0;
  // 인물과 겹쳐 있으면(잡혀서 옮겨졌거나 인물이 다가와서) 바깥으로 밀어낸다 (민서: 캐릭터 안에 갇힘)
  for (const n of game.npcs) {
    if (!n.root.visible) continue;
    const q = n.root.position, dx = p.x - q.x, dz = p.z - q.z, d = Math.hypot(dx, dz), min = RADIUS + NPC_R;
    if (d < min && Math.abs(q.y - p.y) < 1.5) {
      const ux = d > 1e-3 ? dx / d : 1, uz = d > 1e-3 ? dz / d : 0, push = Math.min(min - d, 3 * dt + .02);
      if (!world.blocked(p.x + ux * push, p.z + uz * push, RADIUS, p.y, head, STEP)) { p.x += ux * push; p.z += uz * push; }
      else if (!world.blocked(q.x - ux * push, q.z - uz * push, NPC_R, q.y, q.y + 1.4, STEP)) { q.x -= ux * push; q.z -= uz * push; }
    }
  }
  player.speed = Math.hypot(player.vel.x, player.vel.y);
  // 중력, 계단
  player.vy -= 9.8 * dt; let y = p.y + player.vy * dt;
  const g = world.groundAt(p.x, p.z, RADIUS * .7, Math.max(p.y, y), STEP);
  if (player.ground && g > p.y - .45 && g <= p.y + STEP) y = Math.max(y, g);   // 계단 내려갈 때 붙어 간다
  if (y <= g) { y = g; player.vy = 0; player.ground = true; } else player.ground = false;
  if (y < -20) { y = start.y; p.copy(start); }
  p.y = y;
}

function updateCamera(dt) {
  const k = 1 - Math.exp(-18 * dt);              // 마우스 시점 스무딩 (UE LookSmoothing)
  const step = player.look.clone().multiplyScalar(k); player.look.sub(step);
  player.yaw -= step.x * .0022; player.pitch = Math.max(-1.4, Math.min(1.4, player.pitch - step.y * .0022));
  const pace = Math.min(1, player.speed / RUN);
  player.bob = (player.bob + dt * (6 + 5 * pace) * Math.min(1, pace * 3)) % (Math.PI * 2);
  const eye = player.crouch ? CROUCH_EYE : EYE;
  player.eye += (eye + Math.sin(player.bob * 2) * .022 * pace - player.eye) * Math.min(1, 10 * dt);
  camera.position.set(player.pos.x, player.pos.y + player.eye, player.pos.z);
  if (game.talking) {
    const t = game.talking.npc ? game.talking.npc.root.position.clone().setY(game.talking.npc.root.position.y + 1.25) : game.talking.pos;
    const d = t.clone().sub(camera.position);
    const wantYaw = Math.atan2(-d.x, -d.z), wantPitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
    let dy = wantYaw - player.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
    player.yaw += dy * Math.min(1, 4 * dt); player.pitch += (wantPitch - player.pitch) * Math.min(1, 4 * dt);
  }
  camera.rotation.set(player.pitch, player.yaw, 0);
}

// ------------------------------------------------------------------ 조사·대화 (다가가서 E)
let focus = null, lastClosed = null, closedAt = 0, clock = 0;
function available(t) {
  return (!t.nightOnly || isNight()) && (!t.minStage || game.case.stage() >= t.minStage);
}

// 대화 거리는 NPC의 지금 위치로 잰다 (움직이는 소리 등, GPT 검토 #6)
function talkDist(t) { const p = t.npc ? t.npc.root.position : t.pos; return Math.hypot(player.pos.x - p.x, player.pos.z - p.z); }
function findFocus() {
  const fwd = new THREE.Vector3(); camera.getWorldDirection(fwd);
  let best = null, bestScore = -3;
  for (const t of talkables) {
    if (!available(t)) continue;   // 밤·단계 조건이 안 맞는 단서는 안 보임
    const at = t.npc ? t.npc.root.position.clone().setY(t.npc.root.position.y + 1.0) : t.pos;
    const flat = Math.hypot(at.x - player.pos.x, at.z - player.pos.z);
    if (flat > RANGE || Math.abs(at.y - (player.pos.y + 1)) > 2) continue;
    const dir = at.clone().sub(camera.position).normalize();
    const aim = fwd.dot(dir); if (aim < .6) continue;
    const end = camera.position.clone().lerp(at, .85);
    if (world.segmentBlocked(camera.position, end)) continue;
    const score = 2 * aim - flat / RANGE;
    if (score > bestScore) { bestScore = score; best = t; }
  }
  return best;
}
function interact() {
  if (ui.book) return;
  const t = game.talking || focus;
  if (!t || !available(t) || (!game.talking && t === lastClosed && clock - closedAt < .5)) return;
  ui.prompt('');
  const first = !game.talking;
  if (t.final && first) {                                   // 8단계 수문 레버: 열쇠와 약속이 있어야 움직인다 (없으면 이유를 알려 주지 않음)
    const ok = t.needs.every(id => game.case.has(id));
    t.lines = ok ? t.linesOpen : story.places.find(p => p.name === t.name).lines; t.open = ok;
  }
  t.idx++;
  if (t.npc) { t.npc.playOnce(first ? 'Greet' : 'Talk'); }
  if (t.lure && !first) {                                  // 5단계: 가짜 목소리에 대답하면 등불 하나 (정답은 알려 주지 않음)
    t.idx = -1; ui.clearSub(); game.talking = null; lastClosed = t; closedAt = clock;
    game.case.lanterns = Math.max(0, game.case.lanterns - 1);
    if (t.fall) { player.pos.set(...t.fall); player.vy = 0; }       // 7단계 종루: 1층으로 추락
    ui.toast(t.fall ? '대답하는 순간 발밑이 꺼졌다. 1층으로 떨어졌다. 등불 하나가 꺼졌다.' : '대답하는 순간 목소리가 낯선 웃음으로 바뀌었다. 등불 하나가 꺼졌다.', 4);
    return;
  }
  if (t.idx >= t.lines.length) {
    t.idx = -1; ui.clearSub(); game.talking = null; lastClosed = t; closedAt = clock;
    if ((!t.grantStage || game.case.stage() >= t.grantStage) && game.case.add(t.grant)) ui.toast('수첩에 적었다', 2.5);
    if (t.moveTo && t.npc) { t.npc.root.position.set(...t.moveTo); t.npc.home.copy(t.npc.root.position); t.npc.goal.copy(t.npc.root.position); t.moveTo = null; }
    if (t.final && t.open) ui.finale();
    return;
  }
  game.talking = t; ui.subtitle(t.name, t.lines[t.idx]);
}

// 수첩 조작 (UE판 InnCharacter 그대로)
function present(slot) {
  const c = game.case; if (!ui.book || slot >= c.order.length) return;
  const id = c.order[slot];
  if (ui.accusing) { const i = ui.selected.indexOf(id); i >= 0 ? ui.selected.splice(i, 1) : ui.selected.push(id); ui.draw(); return; }
  if (id === ui.pinned) return pin();
  ui.current = id; ui.reverse = false; ui.draw();
}
function pin() { if (!ui.book || ui.accusing) return; [ui.current, ui.pinned] = [ui.pinned, ui.current]; [ui.reverse, ui.pinnedReverse] = [ui.pinnedReverse, ui.reverse]; ui.draw(); }
function turn() {
  if (!ui.book || ui.accusing) return;
  if (ui.current === 'Tickets') ui.reverse = !ui.reverse;
  if (ui.current === 'Seal') ui.row = (ui.row + 1) % story.ledger.rows.length;
  if (ui.current === 'MarketLedger' && story.market) ui.mrow = ((ui.mrow || 0) + 1) % story.market.rows.length;
  ui.draw();
}
function compare() {
  const c = game.case; if (!ui.book || ui.accusing || c.finished()) return;
  const match = (ui.pinned === 'Tickets' && ui.pinnedReverse && ui.current === 'Seal') || (ui.current === 'Tickets' && ui.reverse && ui.pinned === 'Seal');
  if (match && story.ledger.rows[ui.row][0] === story.ledger.number && c.has('Tickets') && c.has('Seal')) {
    ui.toast(c.add('Counterfoil') ? '먹지에 대조 기록을 남겼다.' : '이미 옮겨 적은 기록이다.'); ui.draw(); return;
  }
  const M = story.market, m2 = (ui.pinned === 'VoiceFragment' && ui.current === 'MarketLedger') || (ui.current === 'VoiceFragment' && ui.pinned === 'MarketLedger');
  if (M && m2 && M.rows[ui.mrow || 0][0] === M.voice && c.has('VoiceFragment') && c.has('MarketLedger')) {
    ui.toast(c.add('VoiceCart') ? '거래 번호가 맞았다. 수레 칸을 옮겨 적었다.' : '이미 옮겨 적은 기록이다.'); ui.draw(); return;
  }
  ui.toast('새로 적을 내용이 없다.');
}
function offer() {
  if (game.talking && !ui.book) return interact();       // 대화 중 Space = 다음 대사
  const t = game.talking;
  if (!ui.book || ui.accusing) return;
  if (!t || !t.who || !ui.current) return ui.toast('대화 중 오른쪽에 펼친 물건을 내밀 수 있다.');
  const line = game.case.present(t.who, ui.current);
  if (line) { ui.toggleBook(); ui.subtitle(t.name, line); }
  else ui.toast('상대는 아무 반응이 없다.');
}
function accuse() {
  const c = game.case, t = game.talking;
  if (!ui.book || c.finished()) return;
  if (c.solved) return ui.toast('윤의 일은 이미 밝혀냈다.');
  if (!t || !c.d.suspects.includes(t.who)) return ui.toast('지목할 상대와 대화 중에 사용하세요.');
  ui.accusing = !ui.accusing; ui.selected = []; ui.draw();
}
function submit() {
  if (game.talking && !ui.book) return interact();
  const c = game.case, t = game.talking;
  if (!ui.accusing || !t || c.finished()) return;
  if (!ui.selected.length) return ui.toast('내밀 증거를 고르세요.');   // 필요한 개수는 알려 주지 않는다
  const v = c.accuse(t.who, [...ui.selected]);
  ui.toggleBook();
  if (v === 'wrong') ui.toast('등불 하나가 꺼졌다.');
  if (v === 'correct') ui.interlude();
}
function greet() {
  for (const n of game.npcs) if (n.root.position.distanceTo(player.pos) < 4) { n.chat = 0; n.face(player.pos.clone().sub(n.root.position), 100, 1); n.playOnce('Greet'); }
  ui.toast('고개 숙여 인사했다.', 1.5); player.look.y += 60;
}

// ------------------------------------------------------------------ 입력
const startEl = document.getElementById('start');
startEl.addEventListener('click', () => { startEl.style.display = 'none'; canvas.requestPointerLock(); });
canvas.addEventListener('click', () => canvas.requestPointerLock());
addEventListener('mousemove', e => { if (document.pointerLockElement === canvas && !ui.book) { player.look.x += e.movementX; player.look.y += e.movementY; } });
addEventListener('keydown', e => {
  if (e.repeat) return;
  keys.add(e.code);
  const k = e.code;
  if (k === 'ShiftLeft') player.run = true;
  if (k === 'ControlLeft') player.crouch = true;
  if (k === 'KeyE') interact();
  if (k === 'KeyM') ui.toggleBook();
  if (k === 'KeyP') pin();
  if (k === 'KeyF') turn();
  if (k === 'KeyC' && ui.book) compare();
  if (k === 'Space') offer();
  if (k === 'KeyQ') accuse();
  if (k === 'Enter') { if (ui.inInterlude) { ui.closeInterlude(); if (game.talking) { game.talking.idx = -1; game.talking = null; } /* 막간 닫으면 대화도 끝 (GPT 검토 #5) */ } else submit(); }
  if (k === 'KeyG') greet();
  if (k === 'KeyN') skipTime();
  if (k === 'KeyR' && (game.case.finished() || ui.done)) location.reload();
  if (k === 'F3') { const s = document.getElementById('stats'); s.style.display = s.style.display === 'block' ? 'none' : 'block'; }
  if (k.startsWith('Digit') && k !== 'Digit0') present((ui.page || 0) * 9 + +k.slice(5) - 1);
  if (ui.book && (k === 'ArrowLeft' || k === 'ArrowRight')) {           // 수첩 쪽 넘기기 (한 쪽 9개)
    const pages = Math.max(1, Math.ceil(game.case.order.length / 9));
    ui.page = ((ui.page || 0) + (k === 'ArrowRight' ? 1 : pages - 1)) % pages; ui.draw();
  }
  if (['Space', 'F3', 'ControlLeft', 'KeyW', 'KeyS'].includes(k) || e.ctrlKey) e.preventDefault();
});
addEventListener('keyup', e => {
  keys.delete(e.code);
  if (e.code === 'ShiftLeft') player.run = false;
  if (e.code === 'ControlLeft') {
    // 머리 위가 막혀 있으면 일어서지 않는다
    if (!world.blocked(player.pos.x, player.pos.z, RADIUS, player.pos.y + STEP, player.pos.y + 1.75, 0)) player.crouch = false;
    else player.wantStand = true;
  }
});

// ------------------------------------------------------------------ 낮과 밤 (UE판 InnDayNight)
let dayClock = 0, wasNight = false;
function skipTime() { const cyc = DAY + NIGHT; dayClock = isNight() ? cyc - FADE : DAY - FADE; }
const isNight = () => game.night > .5;
const smooth = t => t * t * (3 - 2 * t);
const lerp = (a, b, t) => a + (b - a) * t;
let steam = 0; const steamFog = new THREE.Color(0xb8b0a4);
const dayFog = new THREE.Color(0x2a2018), nightFog = new THREE.Color(0x0b1220);
const warm = new THREE.Color(0xffa860), red = new THREE.Color(0xff5940);
function dayNight(dt) {
  const cyc = DAY + NIGHT; dayClock = (dayClock + dt) % cyc;
  let n = 0;
  if (dayClock > DAY - FADE && dayClock <= DAY) n = (dayClock - (DAY - FADE)) / FADE;
  else if (dayClock > DAY && dayClock <= cyc - FADE) n = 1;
  else if (dayClock > cyc - FADE) n = (cyc - dayClock) / FADE;
  game.night = n = smooth(n);
  if (isNight() !== wasNight) {
    ui.toast(isNight() ? '밤이 되었다… 요괴들의 눈빛이 달라졌다. 들키지 마라. (Ctrl 웅크리기)' : '날이 밝았다. 여관이 다시 평온해졌다.', 4);
    wasNight = isNight();
  }
  renderer.toneMappingExposure = lerp(.75, .5, n);
  hemi.intensity = lerp(.8, .2, n); hemi.color.setRGB(lerp(1, .45, n), lerp(.89, .6, n), lerp(.75, 1, n)); hemi.groundColor.setRGB(lerp(.29, .05, n), lerp(.18, .07, n), lerp(.12, .14, n));
  amb.intensity = lerp(.3, .06, n);
  // 대욕장 안은 김이 자욱하다 (Gemini 검토: 수증기)
  const P = player.pos, inBath = P.y < 2 && P.x > -7 && P.x < 7 && P.z < -10 && P.z > -28;
  steam += ((inBath ? 1 : 0) - steam) * Math.min(1, dt * 1.5);
  scene.fog.density = lerp(.02, .06, n) + steam * .07; scene.fog.color.copy(dayFog).lerp(nightFog, n).lerp(steamFog, steam * .6);
  scene.background.copy(scene.fog.color);
  // 등불: 가까운 것부터 빛을 켠다. 밤엔 어둡고 붉게, 가끔 깜빡인다.
  const eye = camera.position;
  lamps.sort((a, b) => a.p.distanceToSquared(eye) - b.p.distanceToSquared(eye));
  const t = clock;
  for (let i = 0; i < LIGHTS; i++) {
    const L = pool[i], lp = lamps[i]; if (!lp) { L.intensity = 0; continue; }
    const wob = 1 - n * .5 * Math.max(0, Math.sin(t * 7 + lp.seed) * Math.sin(t * 2.3 + lp.seed * 3));
    L.position.copy(lp.p); L.intensity = 16 * lp.b * lerp(1, .8, n) * wob;   // Gemini: 밤 대비 높임
    L.color.copy(warm).lerp(red, n * .4);
  }
  for (const g of glow) { g.m.emissiveIntensity = g.base * lerp(1, .55, n); }
}

// ------------------------------------------------------------------ 루프
const stats = document.getElementById('stats');
let last = performance.now(), fpsT = 0, frames = 0;
function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now; clock += dt;
  if (player.wantStand && !world.blocked(player.pos.x, player.pos.z, RADIUS, player.pos.y + STEP, player.pos.y + 1.75, 0)) { player.crouch = false; player.wantStand = false; }
  if (!game.case.finished() && !ui.inInterlude && !ui.done) movePlayer(dt);
  updateCamera(dt);
  dayNight(dt);
  for (const n of game.npcs) { if (n.place.minStage) n.root.visible = game.case.stage() >= n.place.minStage; if (n.root.visible) n.update(dt); }
  steamPuffs(dt); updateFlood(dt);
  // 잠금
  const stage = game.case.stage();
  for (const gt of gates) {
    if (gt.open) continue;
    if (stage >= gt.stage) { gt.open = true; gt.box.on = false; gt.rope.visible = false; gt.tags.forEach(t => t.visible = false); ui.toast('길이 열렸다.', 2); continue; }
    if (Math.hypot(player.pos.x - gt.c.x, player.pos.z - gt.c.z) < 2.2 && Math.abs(player.pos.y - gt.c.y) < 2 && clock - gt.said > 6) { gt.said = clock; ui.toast(gt.why, 3); }
  }
  // 숨었던 곳 = 다시 시작할 곳
  if (player.crouch && game.hiddenAt(player.pos)) safe.copy(player.pos);
  if (!game.talking) { focus = findFocus(); ui.prompt(focus ? focus.name : ''); }
  else if (!available(game.talking) || talkDist(game.talking) > RANGE + 1.5) { game.talking.idx = -1; game.talking = null; ui.clearSub(); }
  ui.tick(dt);
  if (useAO) composer.render(); else renderer.render(scene, camera);
  slow = dt > .045 ? slow + dt : Math.max(0, slow - dt);
  if (useAO && slow > 3 && !window.__keepAO) { useAO = false; ui.toast('그림자 효과를 줄였어요 (속도)', 2); }
  frames++; fpsT += (now - (frame.prev || now)) / 1000; frame.prev = now;
  if (fpsT > .5) { stats.textContent = `${Math.round(frames / fpsT)} FPS  ${(fpsT / frames * 1000).toFixed(1)} ms  ${renderer.info.render.calls} draw`; frames = 0; fpsT = 0; }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
window.__inn = { setAO: v => { useAO = v; }, flood, talkables, gates, keys, game, player, camera, renderer, ui, skipTime, interact, setClock: t => { dayClock = t; } };
