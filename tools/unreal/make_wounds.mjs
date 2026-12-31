// GPT의 상처 자리표(reboot/play-web/horror/wounds.mjs)를 언리얼이 읽을 자료로 옮긴다: node tools/unreal/make_wounds.mjs [wounds.mjs]
import fs from 'fs'
import path from 'path'
import { fileURLToPath, pathToFileURL } from 'url'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const { placements, woundStrength } = await import(pathToFileURL(path.resolve(process.argv[2] ?? path.join(root, 'reboot/play-web/horror/wounds.mjs'))))
const kinds = ['cloth', 'crack', 'skin'], cast = ['Yeon', 'Mu', 'Dan', 'Yun'], out = {}, f = v => `${v}f`
let cpp = '// tools/unreal/make_wounds.mjs가 만든다. 손으로 고치지 않는다. 그림은 GPT의 wounds.mjs\n#pragma once\n\n// 처음 자세의 glTF 좌표(m). Kind 0 옷자락, 1 가면 균열, 2 살갗. Seg는 긁힌 줄의 두 끝(x, y)\n// Normal, Hard는 난이도별 세기. Blood는 색과 굵기(m), Stain은 색과 세기이고 Blood의 굵기가 0이면 원래 색을 쓴다\nstruct FInnWound { const char* Key; int Kind; float Normal, Hard; float Center[3], Radius[3], Blood[4], Stain[4], Seg[8][4]; };\n'
cpp += `constexpr FInnWound InnWounds[] = {\n`
for (const k of cast) {
  const p = placements[k], seg = p.paths.flatMap(q => q.slice(1).map((b, i) => [...q[i], ...b]))
  // look가 있으면 그 색과 굵기를 쓰고, 크기는 중심에서 scale배로 넓힌다
  const look = p.look, wide = (v, c) => +(c + (v - c) * (look?.scale ?? 1)).toFixed(4), lin = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => +(v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).toFixed(4))
  seg.forEach(s => s.forEach((v, i) => s[i] = wide(v, p.center[i % 2])))
  const radius = p.radius.map(v => +(v * (look?.scale ?? 1)).toFixed(4)), blood = look ? [...lin(look.blood), look.width / 1000] : [0, 0, 0, 0], stain = look ? [...lin(look.stain), look.stainAmount] : [0, 0, 0, 0]
  if (seg.length > 8 || p.axis !== 'xy' || !kinds.includes(p.kind)) throw Error(k + ': 언리얼 재질이 모르는 모양')
  while (seg.length < 8) seg.push([9, 9, 9, 9])
  out[k] = { part: p.part, materials: p.materials, kind: kinds.indexOf(p.kind), center: p.center, radius, blood, stain, seg }
  const row = a => a.map(v => f(v.toFixed(4))).join(', ')
  cpp += `\t{"${k}", ${kinds.indexOf(p.kind)}, ${row(['normal', 'hard'].map(m => woundStrength(k, true, m)))}, {${row(p.center)}}, {${row(radius)}}, {${row(blood)}}, {${row(stain)}}, {${seg.map(s => `{${row(s)}}`).join(', ')}}},\n`
}
fs.writeFileSync(path.join(root, 'Source/InnGame/InnWounds.h'), cpp + '};\n')
fs.writeFileSync(path.join(root, 'tools/unreal/wounds.json'), JSON.stringify(out) + '\n')
