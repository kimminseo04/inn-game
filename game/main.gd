# 천등여관 · 1장 「두 장의 배표」 — Godot 4
# 평면도 좌표: X=북쪽, Y=동쪽 (cm). Godot: x = Y/100, z = -X/100
extends Node3D

const H := 3.4       # 층 높이
const WALL := 3.2
const T := 0.2
const DOOR := 1.4
const LINTEL := 2.2

# [이름, 층, X, Y, 크기X, 크기Y, 북, 남, 동, 서, 바닥]
const ROOMS := [
	["현관", 0, 0, 0, 600, 800, 1, 0, 0, 0, "stone"],
	["접객 홀", 0, 900, 0, 1200, 1000, 1, 1, 1, 1, "wood"],
	["큰 욕탕", 0, 2200, 0, 1400, 1400, 0, 1, 0, 0, "stone"],
	["부엌", 0, 900, 800, 800, 600, 0, 0, 0, 1, "wood"],
	["1층 복도", 0, 900, -650, 1200, 300, 0, 0, 1, 1, "wood"],
	["계단 아래", 0, 900, -1000, 300, 400, 1, 0, 1, 0, "wood"],
	["계단 위", 1, 1700, -1000, 300, 400, 0, 1, 1, 0, "wood"],
	["찻집 회랑", 1, 1700, -475, 300, 650, 0, 0, 1, 1, "wood"],
	["서쪽 마루", 1, 500, 0, 600, 300, 1, 0, 1, 1, "wood"],
	["2층 복도", 1, 1100, 0, 600, 300, 1, 1, 1, 1, "wood"],
	["동쪽 마루", 1, 1700, 0, 600, 300, 0, 1, 1, 1, "wood"],
	["5호실", 1, 500, 450, 600, 600, 0, 0, 0, 1, "mat"],
	["6호실", 1, 1100, 450, 600, 600, 0, 0, 0, 1, "mat"],
	["7호실", 1, 1700, 450, 600, 600, 0, 0, 0, 1, "mat"],
	["8호실", 1, 500, -450, 600, 600, 0, 0, 1, 0, "mat"],
	["9호실", 1, 1100, -450, 600, 600, 0, 0, 1, 0, "mat"],
]
const WOOD := Color("71382b")
const DARK := Color("39202a")
const GOLD := Color("e1a752")
const WALL_COL := Color("d9b98c")
const FLOOR_COL := {"wood": Color("7a4a2c"), "stone": Color("5d5650"), "mat": Color("b59a62")}

# 1장 사건 (GPT 기획)
const SUSPECTS := ["Clerk", "Boat", "Keeper"]
const CULPRIT := "Keeper"
const REQUIRED := ["Counterfoil", "Witness", "Bracelet"]
const LANTERNS := 3
const CLUES := {
	"Tickets": ["내 손의 해표", "해는 산 사람, 달은 망자. 소리는 달표를 들고 떠났다. 뒷면에 작게 찍힌 발권 번호 042."],
	"Paper": ["두 겹의 봉인지", "접수 도장 위에 새 봉인이 겹쳐 있다."],
	"Glove": ["젖은 장갑", "욕탕 창턱에 걸린 장갑에 나루의 매듭이 있다."],
	"Bracelet": ["등불 당번패", "오늘의 등지기는 윤. 유리팔찌의 불씨는 당번의 손목에서만 타오른다."],
	"Tea": ["두 찻잔", "산 사람의 차만 김이 난다. 소리의 잔만 따뜻했다."],
	"Seal": ["접수 원본", "나루 발권부 · 야간 운항. 번호와 이름이 적힌 장부. (수첩에서 골라 대조)"],
	"Counterfoil": ["배표 대조 기록", "내가 쥔 해표 042번은 소리에게 발급됐다."],
	"Witness": ["창 너머 목격담", "두 봉투의 내용물을 바꾼 손목에 불씨가 갇힌 유리팔찌가 있었다."],
}
const CONTRA := [
	["Clerk", "Paper", "Seal", "…봉인이 뜯긴 건 맞아. 이게 그날 발권부 원본이야."],
	["Boat", "Glove", "Witness", "창으로 봤어. 두 봉투의 내용물을 바꾸던 손목에서 유리 속 불씨가 일렁였지."],
]
const LEDGER := [[41, "은호", "해"], [42, "소리", "해"], [43, "언니", "달"]]
const TICKET_NO := 42

# GPT 캐릭터 원화(docs/art)에서 뽑은 색과 체형: [옷, 포인트, 키, 폭, 머리]
const LOOK := {
	"Player": ["d9a23a", "5a2742", 1.0, 1.0, "2a1d18"],
	"Clerk": ["e6dcc6", "b74228", 1.05, 1.0, "e6dcc6"],
	"Keeper": ["1f6a6a", "d9a23a", 0.92, 1.05, "c9c4c0"],
	"Boat": ["3a4a78", "6a7a4a", 1.35, 1.5, "222020"],
	"Reed": ["8a9a5b", "e8e2d0", 1.3, 0.7, "6a7a3a"],
	"Petal": ["e08a9a", "f2c0c8", 1.0, 0.9, "d04a62"],
	"Stone": ["6d6660", "7a9a4a", 0.8, 2.0, "5a5550"],
	"Soot": ["4a3b35", "c8682e", 0.85, 1.25, "3a2a22"],
	"Fold": ["f0e6d0", "e9c46a", 1.1, 1.0, "f0e6d0"],
}

# [X, Y, 층, 이름, 단서, 증언ID, 첫 대사, 끝 대사, 옷색]
const THINGS := [
	[80, 40, 0, "구겨진 배표", "Tickets", "", "언니! 나 수영 못 하잖아… 그 목소리 다음은 기억이 없다.", "내 손엔 해표. 동생 소리는 달표를 들고 망자의 배로 끌려갔다. 누가 표를 바꿨지?", ""],
	[560, -270, 0, "접수원 · 연", "", "Clerk", "젖은 손으론 장부 만지지 마. 내 손목에 묻은 인주도 사흘째 안 지워져.", "내가 봉한 뒤엔 누구도 그 봉투를 뜯지 않았어.", "b0473a"],
	[1140, -270, 0, "빈 봉투", "Paper", "", "봉인지 귀퉁이가 살짝 들려 있다.", "그 아래에 찢어진 첫 번째 도장이 보인다.", ""],
	[510, 270, 0, "등불 당번패", "Bracelet", "", "놋쇠 패에 오늘 날짜와 ‘등지기 윤’이라는 글씨가 새겨져 있다.", "유리팔찌를 빌려줘도 소용없다. 당번의 손목을 떠나면 불씨가 꺼진다.", ""],
	[900, 300, 0, "등지기 · 윤", "", "Keeper", "이 팔찌 말이니? 당번이 끝나면 다음 사람에게 넘겨줘야 해.", "배가 떠날 때까지는 이 등불을 지켜야 해. 무슨 일이니?", "d98b2b"],
	[900, -650, 0, "뱃사공 · 무", "", "Boat", "뜨거운 물은 질색이야. 내 장갑의 나루 매듭도 뜨거운 물에 풀리거든.", "오늘은 욕탕 근처에도 안 갔어. 장갑도 줄곧 끼고 있었지.", "3f6b78"],
	[1560, -318, 0, "창턱", "Glove", "", "이 창에서는 접수대가 훤히 보인다.", "물방울이 떨어지는 장갑. 손목에 나루 매듭이 묶여 있다.", ""],
	[2170, 560, 0, "자매의 찻상", "Tea", "", "찻상에 새겨진 글. 산 사람의 차에서만 김이 오릅니다.", "소리의 잔 위로만 김이 피어오른다. 내 잔은 얼음처럼 차갑다.", ""],
	[1900, -181, 0, "갈대숲 손님 · 서리", "", "Reed", "저쪽 꽃탕엔 향이 너무 짙어. 난 강바람 드는 이 자리가 좋아.", "아까도 누가 저 창을 열더니 젖은 장갑을 짜더군. 물이 얼마나 차던지.", "8a9a5b"],
	[1900, 223, 0, "꽃비 손님 · 단", "", "Petal", "물이 식으면 내 꽃잎이 오므라들어. 그래서 늘 이 탕에만 들어와.", "나는 여기서 나루 종소리를 세어. 두 번째 종이 울리면 다들 말이 없어져.", "d77a9a"],
	[1770, -181, 0, "돌샘 손님 · 묵", "", "Stone", "찬물은 천천히 들어와야지. 돌도 갑자기 식으면 금이 가.", "늘 이 시간에 강 냄새 나는 양반이 창가에 앉는데, 오늘은 자리가 비었군.", "7d7a74"],
	[1120, 865, 0, "부엌 손님 · 그을", "", "Soot", "누룽지는 끝에 눌어붙은 것만 주시오. 그래야 불맛이 나지.", "윤은 오늘도 두 그릇을 싸 갔어. 한 그릇은 내일 아침에 먹을 거라더군.", "4a3b35"],
	[1780, -470, 1, "회랑 손님 · 결", "", "Fold", "저녁엔 이 난간에서 젖은 소매를 말려. 걸음을 조금 늦춰 주겠니?", "나룻배가 돌아오면 젖은 나무 냄새가 먼저 계단을 타고 올라와.", "e8dcc0"],
	[500, 520, 1, "오래된 찻상", "", "", "다섯 번째 방. 찻주전자 곁에 마른 갈대가 꽂혀 있다.", "찻잔에는 아직 강바람 냄새가 남았다.", ""],
	[1100, 520, 1, "꽃잎 건조대", "", "", "여섯 번째 방. 빛이 닿는 곳마다 꽃잎이 널렸다.", "습기를 머금은 꽃잎은 모두 오므라들었다.", ""],
	[1700, 520, 1, "두 벌의 잠옷", "", "", "일곱 번째 방. 내 것과 소리 것.", "소매 안쪽에 내 서툰 바느질이 남아 있다.", ""],
	[500, -520, 1, "돌베개", "", "", "여덟 번째 방. 베개 밑에 접은 수건이 일곱 장이다.", "나무가 무게를 못 견디고 조금 휘었다.", ""],
	[1100, -520, 1, "창호지 수선함", "", "", "아홉 번째 방. 창호지와 반짇고리가 한 상자에 있다.", "종이 소매도 이 실로 꿰매는 모양이다.", ""],
]
const TUBS := [[1835, -200, "5f8f8a"], [1835, 220, "c98aa0"], [2450, -300, "6f8fa8"], [2450, 300, "8fae7a"]]

var mats := {}
var walls_done := {}
var things := []   # {node, pos, floor, name, clue, who, lines}
var player: CharacterBody3D
var cam_pivot: Node3D
var cam: Camera3D
var spring: SpringArm3D

# 상태
var found: Array = []
var used := {}
var lanterns := LANTERNS
var done := ""
var talk = null
var line_i := 0
var note := false
var accusing := false
var sel: Array = []
var ledger := false
var focus = null
var started := false

# UI
var ui := {}

static func P(x: float, y: float) -> Vector2:
	return Vector2(y / 100.0, -x / 100.0)

func _ready() -> void:
	_env()
	for r in ROOMS:
		_room(r)
	_stairs()
	for t in TUBS:
		var p := P(t[0], t[1])
		_mesh(self, CylinderMesh.new(), Vector3(p.x, 0.15, p.y), Vector3(2.4, 0.3, 2.4), Color("4b3a30"), 0.0, true)
		_mesh(self, CylinderMesh.new(), Vector3(p.x, 0.31, p.y), Vector3(2.1, 0.04, 2.1), Color(t[2]), 0.35)
	for th in THINGS:
		_thing(th)
	_player()
	_ui()
	_reset()

# ── 만들기 ──────────────────────────────────────────
func _env() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.05, 0.04, 0.06)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.55, 0.42, 0.36)
	e.ambient_light_energy = 0.35
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.glow_enabled = true
	e.fog_enabled = true
	e.fog_light_color = Color(0.12, 0.09, 0.1)
	e.fog_density = 0.02
	we.environment = e
	add_child(we)

func _mat(c: Color, emit := 0.0) -> StandardMaterial3D:
	var k := c.to_html() + str(emit)
	if mats.has(k):
		return mats[k]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.8
	if emit > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emit
	mats[k] = m
	return m

func _mesh(parent: Node3D, mesh: PrimitiveMesh, pos: Vector3, size: Vector3, c: Color, emit := 0.0, solid := false) -> Node3D:
	if mesh is BoxMesh:
		mesh.size = Vector3.ONE
	elif mesh is CylinderMesh:
		mesh.top_radius = 0.5; mesh.bottom_radius = 0.5; mesh.height = 1.0
	elif mesh is SphereMesh:
		mesh.radius = 0.5; mesh.height = 1.0
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _mat(c, emit)
	mi.scale = size
	if solid:
		var body := StaticBody3D.new()
		body.position = pos
		var cs := CollisionShape3D.new()
		var sh: Shape3D
		if mesh is CylinderMesh:
			sh = CylinderShape3D.new(); sh.radius = size.x / 2; sh.height = size.y
		else:
			sh = BoxShape3D.new(); sh.size = size
		cs.shape = sh
		body.add_child(cs)
		body.add_child(mi)
		parent.add_child(body)
		return body
	mi.position = pos
	parent.add_child(mi)
	return mi

func _box(pos: Vector3, size: Vector3, c: Color, solid := true) -> void:
	_mesh(self, BoxMesh.new(), pos, size, c, 0.0, solid)

func _wall(a: Vector2, b: Vector2, y0: float, door: bool) -> void:
	var key := "%.2f,%.2f,%.2f,%.2f,%.1f" % [a.x, a.y, b.x, b.y, y0]
	if walls_done.has(key):
		return
	walls_done[key] = true
	var along_x := absf(b.x - a.x) > absf(b.y - a.y)
	var length := absf(b.x - a.x) if along_x else absf(b.y - a.y)
	var lo := Vector2(minf(a.x, b.x), minf(a.y, b.y))
	var seg := func(s: float, e: float, ya: float, yb: float) -> void:
		if e - s < 0.01 or yb - ya < 0.01:
			return
		var m := (s + e) / 2.0
		var c := Vector2(lo.x + m, a.y) if along_x else Vector2(a.x, lo.y + m)
		var sz := Vector3(e - s, yb - ya, T) if along_x else Vector3(T, yb - ya, e - s)
		_box(Vector3(c.x, y0 + (ya + yb) / 2.0, c.y), sz, WALL_COL)
		var ra := Vector3(e - s, 0.1, T + 0.06) if along_x else Vector3(T + 0.06, 0.1, e - s)
		for ry in [1.0, 2.15, 3.1]:
			if ry > ya and ry < yb:
				_box(Vector3(c.x, y0 + ry, c.y), ra, WOOD, false)
		var n := int((e - s) / 1.2)
		for j in range(1, n + 1):
			var off := s + (e - s) * j / (n + 1.0)
			var pc := Vector2(lo.x + off, a.y) if along_x else Vector2(a.x, lo.y + off)
			_box(Vector3(pc.x, y0 + (ya + yb) / 2.0, pc.y), Vector3(0.08, yb - ya, T + 0.05), WOOD, false)
		if ya == 0.0:
			var bs := Vector3(e - s, 0.16, T + 0.04) if along_x else Vector3(T + 0.04, 0.16, e - s)
			_box(Vector3(c.x, y0 + 0.08, c.y), bs, Color("4b2a1a"), false)
	if not door:
		seg.call(0.0, length, 0.0, WALL)
		return
	var d0 := (length - DOOR) / 2.0
	var d1 := d0 + DOOR
	seg.call(0.0, d0, 0.0, WALL)
	seg.call(d1, length, 0.0, WALL)
	seg.call(d0, d1, LINTEL, WALL)

func _room(r: Array) -> void:
	var y0: float = r[1] * H
	var c := P(r[2], r[3])
	var w: float = r[5] / 100.0   # Godot x 방향 폭
	var d: float = r[4] / 100.0   # Godot z 방향 깊이
	_box(Vector3(c.x, y0 - 0.1, c.y), Vector3(w, 0.2, d), FLOOR_COL[r[10]])
	for i in [-1, 1]:
		_box(Vector3(c.x + i * w / 4.0, y0 + WALL - 0.1, c.y), Vector3(0.18, 0.2, d), Color("3a1f14"), false)
	var zn := c.y - d / 2.0 + T / 2.0
	var zs := c.y + d / 2.0 - T / 2.0
	var xe := c.x + w / 2.0 - T / 2.0
	var xw := c.x - w / 2.0 + T / 2.0
	_wall(Vector2(c.x - w / 2.0, zn), Vector2(c.x + w / 2.0, zn), y0, r[6] == 1)
	_wall(Vector2(c.x - w / 2.0, zs), Vector2(c.x + w / 2.0, zs), y0, r[7] == 1)
	_wall(Vector2(xe, c.y - d / 2.0), Vector2(xe, c.y + d / 2.0), y0, r[8] == 1)
	_wall(Vector2(xw, c.y - d / 2.0), Vector2(xw, c.y + d / 2.0), y0, r[9] == 1)
	_box(Vector3(c.x, y0 + WALL + 0.05, c.y), Vector3(w, 0.1, d), DARK, false)
	var nl := 1 if maxf(w, d) < 7.0 else 2
	for k in nl:
		var lp := Vector3(c.x, y0 + 2.62, c.y)
		if nl == 2:
			if w > d: lp.x += (k - 0.5) * w / 2.0
			else: lp.z += (k - 0.5) * d / 2.0
		_lantern(lp, maxf(w, d) * (0.9 if nl == 1 else 0.6))
	_decor(r[0], Vector3(c.x, y0, c.y), w, d)

func _lantern(p: Vector3, rng: float) -> void:
	var lamp := OmniLight3D.new()
	lamp.light_color = Color(1, 0.66, 0.33)
	lamp.omni_range = rng
	lamp.light_energy = 1.1
	lamp.shadow_enabled = true
	lamp.position = p + Vector3(0, -0.2, 0)
	add_child(lamp)
	_mesh(self, BoxMesh.new(), p + Vector3(0, 0.5, 0), Vector3(0.03, 0.6, 0.03), DARK)
	_mesh(self, SphereMesh.new(), p, Vector3(0.42, 0.5, 0.42), Color("ffbc55"), 2.6)
	for j in [-1, 1]:
		_mesh(self, CylinderMesh.new(), p + Vector3(0, j * 0.24, 0), Vector3(0.3, 0.06, 0.36), WOOD)
	_mesh(self, BoxMesh.new(), p + Vector3(0, -0.48, 0), Vector3(0.03, 0.3, 0.03), Color("b74228"))

# 방마다 GPT 원화(docs/art)의 분위기를 도형으로 옮긴 소품
func _decor(name: String, c: Vector3, w: float, d: float) -> void:
	var f := c + Vector3(0, 0, -d / 2.0 + 0.45)   # 북쪽 벽 앞
	if name.ends_with("호실"):
		var mdl := _model("room" + name.substr(0, 1), false)
		if mdl:
			mdl.position = c
			add_child(mdl)
			for mi in mdl.find_children("*", "MeshInstance3D", true, false):
				if mi.get_aabb().size.y > 0.05 and mi.get_aabb().position.y < 1.5:
					mi.create_convex_collision()
			return
	match name:
		"현관":
			_box(c + Vector3(0, 0.02, 1.5), Vector3(2.0, 0.04, 1.2), Color("c98a3a"), false)
			for s in [-1, 1]:
				_mesh(self, CylinderMesh.new(), c + Vector3(s * 2.4, 0.4, -3.2), Vector3(0.5, 0.8, 0.5), Color("3f4a5a"))
				_mesh(self, SphereMesh.new(), c + Vector3(s * 2.4, 1.05, -3.2), Vector3(0.9, 0.7, 0.9), Color("e07a8f"))
		"접객 홀":
			_box(f + Vector3(0, 0.55, 0.2), Vector3(4.0, 1.1, 0.8), WOOD)
			_box(f + Vector3(0, 1.12, 0.2), Vector3(4.2, 0.06, 0.9), Color("8a4a30"), false)
			for s in [-1, 1]:
				_box(Vector3(c.x + s * (w / 2.0 - 0.45), c.y + 1.0, c.z), Vector3(0.6, 2.0, 2.4), Color("5a2e22"))
		"큰 욕탕":
			for s in [-1, 1]:
				_box(Vector3(c.x + s * (w / 2.0 - 0.3), c.y + 0.6, c.z), Vector3(0.4, 1.2, d - 1.0), Color("6d6660"))
		"부엌":
			_box(f + Vector3(0, 0.5, 0), Vector3(3.0, 1.0, 0.8), Color("6d6660"))
			for s in [-1, 1]:
				_mesh(self, CylinderMesh.new(), f + Vector3(s * 0.8, 1.15, 0), Vector3(0.7, 0.35, 0.7), Color("2a2523"))
			var fire := OmniLight3D.new(); fire.light_color = Color(1, 0.45, 0.15); fire.light_energy = 1.2
			fire.omni_range = 3.0; fire.position = f + Vector3(0, 0.8, 0.6); add_child(fire)
		"5호실":   # 갈대 찻상 · 둥근 바구니 탁자와 방석
			_mesh(self, CylinderMesh.new(), c + Vector3(-1.2, 0.2, -0.6), Vector3(1.0, 0.4, 1.0), Color("a8783a"), 0.0, true)
			for q in [[-2.2, -0.6], [-0.2, -0.6], [-1.2, 0.4]]:
				_box(c + Vector3(q[0], 0.06, q[1]), Vector3(0.7, 0.12, 0.7), Color("e8dcc4"), false)
			_mesh(self, CylinderMesh.new(), f + Vector3(1.8, 0.35, 0.1), Vector3(0.45, 0.7, 0.45), Color("8a6a4a"))
			_mesh(self, SphereMesh.new(), f + Vector3(1.8, 1.0, 0.1), Vector3(0.8, 0.8, 0.8), Color("d8c08a"))
		"6호실":   # 꽃잎 건조대 · 매단 바구니
			for q in [[-1.5, -1.0], [0.0, -1.4], [1.5, -0.8], [-0.8, 0.6], [1.0, 0.8]]:
				var hp := c + Vector3(q[0], 2.2, q[1])
				_mesh(self, BoxMesh.new(), hp + Vector3(0, 0.5, 0), Vector3(0.02, 1.0, 0.02), DARK)
				_mesh(self, CylinderMesh.new(), hp, Vector3(1.1, 0.12, 1.1), Color("a8783a"))
				_mesh(self, SphereMesh.new(), hp + Vector3(0, 0.08, 0), Vector3(1.0, 0.18, 1.0), Color("d04a62"), 0.15)
		"7호실":   # 두 벌의 잠옷 · 침상과 둥근 창
			_box(f + Vector3(0, 0.25, 1.2), Vector3(3.0, 0.5, 2.2), Color("4a2530"))
			_box(f + Vector3(-0.7, 0.53, 1.3), Vector3(1.1, 0.06, 1.0), Color("5a2e4a"), false)
			_box(f + Vector3(0.7, 0.53, 1.3), Vector3(1.1, 0.06, 1.0), Color("c8682e"), false)
			_mesh(self, CylinderMesh.new(), f + Vector3(0, 1.9, -0.32), Vector3(1.6, 0.04, 1.6), Color("6a8fb0"), 0.6).rotation.x = PI / 2
		"8호실":   # 돌베개 · 돌벽과 나무 침대
			_box(f + Vector3(0, 1.6, -0.2), Vector3(w - 0.4, 3.2, 0.2), Color("7a6e62"), false)
			_box(f + Vector3(0, 0.3, 1.2), Vector3(2.6, 0.6, 2.0), Color("6b3f25"))
			_box(f + Vector3(0, 1.0, 0.25), Vector3(2.6, 0.9, 0.12), Color("6b3f25"), false)
			_box(f + Vector3(0, 0.66, 1.4), Vector3(2.3, 0.12, 1.6), Color("2f6a6a"), false)
		"9호실":   # 창호지 수선함 · 조각보 벽
			var cols := ["c8682e", "e9c46a", "b74228", "efd8b0", "8a9a5b", "d77a9a"]
			for i in 12:
				_box(f + Vector3(-2.2 + (i % 6) * 0.88, 1.2 + int(i / 6) * 0.9, -0.3), Vector3(0.8, 0.8, 0.04), Color(cols[(i * 5) % 6]), false)
			_box(c + Vector3(0, 0.3, 0.6), Vector3(2.4, 0.6, 1.0), WOOD)

func _stairs() -> void:
	# 계단 아래 북쪽 문(X=1050) → 계단 위 남쪽 문(X=1550)
	var a := P(1050, -1000)
	var b := P(1550, -1000)
	var n := 14
	var run := absf(b.y - a.y)
	for i in n:
		var z := a.y + (b.y - a.y) * (i + 0.5) / n
		var top := H * (i + 1) / n
		_box(Vector3(a.x, top / 2.0, z), Vector3(1.4, top, run / n), Color("6b3f25"))
	# 매끄럽게 오르도록 보이지 않는 경사면
	var ramp := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	var slope_len := sqrt(run * run + H * H)
	sh.size = Vector3(1.4, 0.1, slope_len)
	cs.shape = sh
	ramp.add_child(cs)
	ramp.position = Vector3(a.x, H / 2.0, (a.y + b.y) / 2.0)
	ramp.rotation.x = atan2(H, run)   # z가 줄어드는 쪽(북)으로 올라감
	add_child(ramp)
	for s in [-1, 1]:
		_box(Vector3(a.x + s * 0.75, H / 2.0 + 0.5, (a.y + b.y) / 2.0), Vector3(0.08, 1.0 + H, run), Color("3a1f14"))

func _thing(th: Array) -> void:
	var p := P(th[0], th[1])
	var root := Node3D.new()
	root.position = Vector3(p.x, th[2] * H, p.y)
	add_child(root)
	var who: String = th[5]
	if who != "":
		_figure(root, who)
		if MODEL.has(who) and FileAccess.file_exists(ProjectSettings.globalize_path("res://assets/models/%s.glb" % MODEL[who])):
			pass
		elif who == "Keeper":
			var lw := Vector3(0.38, 0.95, 0.12)
			_mesh(root, SphereMesh.new(), lw, Vector3(0.14, 0.14, 0.14), Color("ffd27a"), 3.0)
			_mesh(root, BoxMesh.new(), Vector3(-0.42, 1.0, 0.15), Vector3(0.22, 0.3, 0.22), Color("ffbc55"), 2.0)
		elif who == "Boat":
			_mesh(root, BoxMesh.new(), Vector3(0.5, 1.0, 0.1), Vector3(0.08, 2.0, 0.08), Color("6b4a2a")).rotation.z = 0.15
		elif who == "Clerk":
			_mesh(root, BoxMesh.new(), Vector3(0.36, 1.05, 0.2), Vector3(0.14, 0.1, 0.1), Color("b74228"))
		var body := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var cap := CapsuleShape3D.new(); cap.radius = 0.3; cap.height = 1.6
		cs.shape = cap; cs.position.y = 0.8
		body.add_child(cs); root.add_child(body)
	else:
		_mesh(root, BoxMesh.new(), Vector3(0, 0.35, 0), Vector3(0.7, 0.06, 0.55), Color("6b3f25"), 0.0, false)
		for q in [[-1, -1], [1, -1], [-1, 1], [1, 1]]:
			_mesh(root, BoxMesh.new(), Vector3(q[0] * 0.3, 0.16, q[1] * 0.22), Vector3(0.05, 0.32, 0.05), Color("4b2a1a"))
		var has_clue: bool = th[4] != ""
		_mesh(root, BoxMesh.new(), Vector3(0, 0.41, 0), Vector3(0.26, 0.05, 0.2), Color("efd199") if has_clue else Color("c9b28a"), 0.25 if has_clue else 0.0)
	var label := Label3D.new()
	label.text = th[3]
	label.font_size = 28
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.position = Vector3(0, 2.0 if who != "" else 0.8, 0)
	label.modulate = Color(1, 0.93, 0.8, 0.0)
	label.outline_modulate = Color(0, 0, 0, 0)
	label.font = _font()
	root.add_child(label)
	things.append({"node": root, "label": label, "pos": root.position, "floor": th[2], "name": th[3], "clue": th[4], "who": who, "lines": [th[6], th[7]]})

const MODEL := {"Player": "player", "Clerk": "clerk", "Keeper": "keeper", "Boat": "boat", "Reed": "reed",
	"Petal": "petal", "Stone": "stone", "Soot": "soot", "Fold": "fold"}

# Blender로 만든 원화 기반 3D 모델(assets/models/*.glb)을 불러온다. 없으면 도형으로 대신한다.
func _model(file: String, turn := true) -> Node3D:
	var path := ProjectSettings.globalize_path("res://assets/models/%s.glb" % file)
	if not FileAccess.file_exists(path):
		return null
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(path, st) != OK:
		return null
	var scene := doc.generate_scene(st) as Node3D
	for mi in scene.find_children("*", "MeshInstance3D", true, false):
		for i in mi.get_surface_override_material_count():
			var m := mi.mesh.surface_get_material(i) as StandardMaterial3D
			if m:
				m = m.duplicate()
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				m.alpha_scissor_threshold = 0.5
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.roughness = 1.0
				mi.set_surface_override_material(i, m)
	if turn:
		scene.rotation.y = PI
	return scene

func _figure(root: Node3D, who: String) -> void:
	if MODEL.has(who):
		var mdl := _model(MODEL[who])
		if mdl:
			root.add_child(mdl)
			return
	var L: Array = LOOK.get(who, LOOK["Player"])
	var hgt: float = L[2]; var wid: float = L[3]
	var robe := Color(L[0]); var acc := Color(L[1])
	# 아래로 퍼지는 옷자락, 허리띠, 상체, 소매, 머리
	var skirt := CylinderMesh.new()
	_mesh(root, skirt, Vector3(0, 0.42 * hgt, 0), Vector3(0.7 * wid, 0.84 * hgt, 0.62 * wid), robe)
	skirt.top_radius = 0.35; skirt.bottom_radius = 0.5
	_mesh(root, CylinderMesh.new(), Vector3(0, 0.88 * hgt, 0), Vector3(0.5 * wid, 0.1, 0.46 * wid), acc)
	_mesh(root, CylinderMesh.new(), Vector3(0, 1.08 * hgt, 0), Vector3(0.46 * wid, 0.36 * hgt, 0.4 * wid), robe.lightened(0.08))
	for s in [-1, 1]:
		var arm := _mesh(root, CapsuleMesh.new(), Vector3(s * 0.27 * wid, 0.95 * hgt, 0.02), Vector3(0.15, 0.42 * hgt, 0.15), robe.darkened(0.1))
		arm.rotation.z = s * 0.12
	var skin := Color("f2c49a") if who in ["Player", "Petal", "Keeper"] else Color(L[1]).lerp(Color("f2c49a"), 0.4)
	if who == "Stone": skin = Color("7d766e")
	if who == "Boat": skin = Color("5f7a5a")
	_mesh(root, SphereMesh.new(), Vector3(0, 1.42 * hgt, 0), Vector3(0.36, 0.4, 0.36), skin)
	_mesh(root, SphereMesh.new(), Vector3(0, 1.52 * hgt, -0.04), Vector3(0.4, 0.3, 0.4), Color(L[4]))

func _player() -> void:
	player = CharacterBody3D.new()
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new(); cap.radius = 0.28; cap.height = 1.6
	cs.shape = cap; cs.position.y = 0.8
	player.add_child(cs)
	player.floor_max_angle = deg_to_rad(50)
	player.floor_snap_length = 0.5
	add_child(player)
	var body := Node3D.new(); body.name = "Body"; player.add_child(body)
	_figure(body, "Player")
	var glow := OmniLight3D.new()
	glow.light_color = Color(1, 0.8, 0.55); glow.omni_range = 4.0; glow.light_energy = 0.8
	glow.position.y = 1.6
	player.add_child(glow)
	cam_pivot = Node3D.new(); cam_pivot.position.y = 1.5
	player.add_child(cam_pivot)
	spring = SpringArm3D.new()
	spring.spring_length = 3.4
	spring.margin = 0.2
	spring.add_excluded_object(player.get_rid())
	var probe := SphereShape3D.new(); probe.radius = 0.2
	spring.shape = probe
	cam_pivot.add_child(spring)
	cam = Camera3D.new(); cam.fov = 60
	spring.add_child(cam)

var _font_cache: SystemFont
func _font() -> SystemFont:
	if _font_cache == null:
		_font_cache = SystemFont.new()
		_font_cache.font_names = PackedStringArray(["Malgun Gothic", "맑은 고딕", "Noto Sans CJK KR", "Noto Sans KR", "AppleSDGothicNeo", "sans-serif"])
	return _font_cache

func _label(parent: Control, size: int, col := Color(1, 0.95, 0.85)) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", _font())
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	parent.add_child(l)
	return l

func _panel(parent: Control, col: Color) -> PanelContainer:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = col
	sb.set_corner_radius_all(6)
	sb.set_content_margin_all(18)
	p.add_theme_stylebox_override("panel", sb)
	parent.add_child(p)
	return p

func _at(c: Control, al: float, at: float, ar: float, ab: float, ol: float, ot: float, orr: float, ob: float) -> void:
	c.anchor_left = al; c.anchor_top = at; c.anchor_right = ar; c.anchor_bottom = ab
	c.offset_left = ol; c.offset_top = ot; c.offset_right = orr; c.offset_bottom = ob

func _ui() -> void:
	var layer := CanvasLayer.new(); add_child(layer)
	var root := Control.new(); _at(root, 0, 0, 1, 1, 0, 0, 0, 0)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root)
	ui.goal = _label(root, 20, Color("f0c27a")); _at(ui.goal, 0, 0, 0.6, 0, 28, 22, 0, 52)
	ui.goal.text = "누가 동생 소리의 배표를 바꿨을까?"
	ui.room = _label(root, 16, Color(1, 1, 1, 0.7)); _at(ui.room, 0, 0, 0.6, 0, 28, 54, 0, 80)
	ui.lamps = _label(root, 20, Color("f0c27a")); _at(ui.lamps, 1, 0, 1, 0, -240, 22, -28, 52)
	ui.lamps.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	ui.prompt = _label(root, 24); _at(ui.prompt, 0.5, 0.5, 0.5, 0.5, -300, 80, 300, 120)
	ui.prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.toast = _label(root, 20, Color("f0c27a")); _at(ui.toast, 0.5, 0, 0.5, 0, -400, 90, 400, 130)
	ui.toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# 자막
	ui.sub = _panel(root, Color(0, 0, 0, 0.6)); _at(ui.sub, 0.5, 1, 0.5, 1, -520, -190, 520, -40)
	var v := VBoxContainer.new(); ui.sub.add_child(v)
	ui.who = _label(v, 20, Color("f0c27a"))
	ui.say = _label(v, 22)
	# 수첩
	ui.book = _panel(root, Color(0.08, 0.06, 0.04, 0.92)); _at(ui.book, 1, 0, 1, 1, -580, 70, -28, -210)
	var bv := VBoxContainer.new(); ui.book.add_child(bv)
	ui.head = _label(bv, 24, Color("f0c27a"))
	ui.list = _label(bv, 19)
	ui.help = _label(bv, 16, Color(1, 1, 1, 0.6))
	# 시작·결말
	ui.start = _panel(root, Color(0.05, 0.04, 0.06, 0.94)); _at(ui.start, 0, 0, 1, 1, 0, 0, 0, 0)
	var img := Image.load_from_file(ProjectSettings.globalize_path("res://assets/title.jpg"))
	if img:
		var bg := TextureRect.new(); bg.texture = ImageTexture.create_from_image(img)
		bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; bg.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		bg.modulate = Color(0.35, 0.3, 0.32); ui.start.add_child(bg)
	var sv := VBoxContainer.new(); sv.alignment = BoxContainer.ALIGNMENT_CENTER
	var holder := Control.new(); ui.start.add_child(holder); holder.add_child(sv); _at(sv, 0, 0, 1, 1, 0, 0, 0, 0)
	var t1 := _label(sv, 56, Color("f0c27a")); t1.text = "천등여관"; t1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var t2 := _label(sv, 24); t2.text = "1장 · 두 장의 배표"; t2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var t3 := _label(sv, 18, Color(1, 1, 1, 0.7)); t3.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t3.text = "\nWASD 걷기 · Shift 달리기 · 마우스 시점 · E 대화/살피기 · M 수첩\n대화 중 수첩에서 숫자로 단서 내밀기 · Q 지목 준비 · Enter 지목\n틀리게 지목하면 등불이 하나 꺼진다. 셋이 다 꺼지면 끝.\n\n클릭해서 시작"
	ui.end = _panel(root, Color(0.05, 0.04, 0.06, 0.94)); _at(ui.end, 0, 0, 1, 1, 0, 0, 0, 0)
	var ev := VBoxContainer.new(); ev.alignment = BoxContainer.ALIGNMENT_CENTER; ui.end.add_child(ev)
	ui.end_t = _label(ev, 44, Color("f0c27a")); ui.end_t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.end_b = _label(ev, 22); ui.end_b.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

# ── 진행 ────────────────────────────────────────────
func _reset() -> void:
	found = []; used = {}; lanterns = LANTERNS; done = ""; talk = null; line_i = 0
	note = false; accusing = false; sel = []; ledger = false; focus = null
	var p := P(-150, 0)
	player.position = Vector3(p.x, 0.05, p.y)
	player.velocity = Vector3.ZERO
	player.rotation.y = 0
	cam_pivot.rotation = Vector3(deg_to_rad(-12), 0, 0)
	ui.end.visible = false; ui.sub.visible = false; ui.toast.text = ""
	_render()

func _toast(msg: String) -> void:
	ui.toast.text = msg
	var stamp := Time.get_ticks_msec()
	ui.toast.set_meta("t", stamp)
	await get_tree().create_timer(2.2).timeout
	if ui.toast.get_meta("t") == stamp:
		ui.toast.text = ""

func _add_clue(id: String) -> bool:
	if id == "" or found.has(id) or done != "":
		return false
	found.append(id)
	_toast("수첩에 적었다 · " + CLUES[id][0])
	_render()
	return true

func _say(who: String, text: String) -> void:
	ui.who.text = who; ui.say.text = text; ui.sub.visible = true

func _render() -> void:
	ui.lamps.text = "등불 " + "●".repeat(lanterns) + "○".repeat(LANTERNS - lanterns)
	ui.book.visible = note
	if not note:
		return
	if ledger:
		ui.head.text = "접수 원본 · 나루 발권부"
		var rows := ""
		for i in LEDGER.size():
			rows += "%d   %03d · %s · %s\n" % [i + 1, LEDGER[i][0], LEDGER[i][1], LEDGER[i][2]]
		ui.list.text = rows
		ui.help.text = "숫자: 내 해표와 이 줄을 대조    Esc: 돌아가기"
		return
	ui.head.text = (talk.name + "에게 내밀 증거") if accusing else "수첩"
	var s := ""
	for i in found.size():
		var id: String = found[i]
		s += ("▶ " if sel.has(id) else "") + "%d   %s\n      %s\n" % [i + 1, CLUES[id][0], CLUES[id][1]]
	ui.list.text = s if s != "" else "아직 적은 것이 없다."
	if accusing:
		ui.help.text = "숫자: 증거 고르기·빼기    Enter: 지목    Q: 취소"
	elif talk != null and talk.who != "":
		ui.help.text = "숫자: 이 증언에 단서 내밀기    Q: 이 사람을 지목    M: 닫기"
	else:
		ui.help.text = "숫자: 단서 살펴보기    M: 닫기"

func _interact() -> void:
	if done != "":
		return
	if talk != null:
		if note:
			return
		line_i += 1
		if line_i >= talk.lines.size():
			var t = talk
			talk = null; ui.sub.visible = false
			_add_clue(t.clue)
			return
		_say(talk.name, talk.lines[line_i])
		return
	if focus == null:
		return
	talk = focus; line_i = 0
	_say(talk.name, talk.lines[0])

func _pick(i: int) -> void:
	if done != "" or not note:
		return
	if ledger:
		if i >= LEDGER.size():
			return
		if not found.has("Tickets"):
			_toast("대조할 표가 없다.")
		elif LEDGER[i][0] == TICKET_NO:
			if not _add_clue("Counterfoil"):
				_toast("이미 옮겨 적은 기록이다.")
		else:
			_toast("번호가 맞지 않는다.")
		return
	if i >= found.size():
		return
	var id: String = found[i]
	if accusing:
		if sel.has(id): sel.erase(id)
		else: sel.append(id)
		_render()
		return
	if talk != null and talk.who != "":
		for c in CONTRA:
			if c[0] == talk.who and c[1] == id:
				note = false; _render(); _say(talk.name, c[3])
				if not used.has(c[0]):
					used[c[0]] = true
					_add_clue(c[2])
				return
		_toast("상대는 아무 반응이 없다.")   # 정답 힌트 금지
		return
	if id == "Seal":
		ledger = true; _render(); return
	_toast(CLUES[id][1])

func _accuse() -> void:
	if sel.is_empty():
		_toast("내밀 증거를 고르세요.")
		return
	var ok: bool = talk.who == CULPRIT and sel.size() == REQUIRED.size()
	for r in REQUIRED:
		ok = ok and sel.has(r)
	accusing = false; sel = []; note = false
	if ok:
		_finish(true); return
	lanterns -= 1
	_render()
	if lanterns <= 0:
		_finish(false); return
	talk = null; ui.sub.visible = false
	_toast("등불 하나가 꺼졌다.")   # 무엇이 틀렸는지 알려주지 않는다

func _finish(win: bool) -> void:
	done = "win" if win else "lose"
	talk = null; ui.sub.visible = false; ui.book.visible = false; ui.end.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	ui.end_t.text = "사건 해결" if win else "마지막 등불이 꺼졌다"
	if win:
		ui.end_b.text = "윤 “네가 동생을 건져 올리고 가라앉던 날, 난 네게 하루만 더 주고 싶었어.”\n\n“그래서 소리를 대신 태웠어?” 윤은 대답 없이 배를 돌렸다.\n\n소리의 손에 해표를 쥐여 줬다. 그제야 강물 속에서 놓친 손의 온기가 돌아왔다.\n\n\nR  처음부터 다시"
	else:
		ui.end_b.text = "물안개가 걷혔을 때, 소리의 배는 이미 강을 건넌 뒤였다.\n\n\nR  처음부터 다시"

# ── 입력 ────────────────────────────────────────────
func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.pressed:
		if not started:
			started = true; ui.start.visible = false
		if done == "":
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		return
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.rotate_y(-ev.relative.x * 0.003)
		cam_pivot.rotation.x = clampf(cam_pivot.rotation.x - ev.relative.y * 0.003, deg_to_rad(-50), deg_to_rad(20))
		return
	if not (ev is InputEventKey and ev.pressed and not ev.echo) or not started:
		return
	var k: int = ev.physical_keycode
	if done != "":
		if k == KEY_R: _reset()
		return
	match k:
		KEY_E: _interact()
		KEY_M:
			note = not note; accusing = false; sel = []; ledger = false; _render()
		KEY_Q:
			if talk != null and talk.who != "":
				note = true; accusing = not accusing; sel = []; ledger = false; _render()
		KEY_ENTER, KEY_KP_ENTER:
			if accusing: _accuse()
		KEY_ESCAPE:
			if ledger:
				ledger = false; _render()
			else:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_:
			if k >= KEY_1 and k <= KEY_9:
				_pick(k - KEY_1)

# ── 매 프레임 ───────────────────────────────────────
func _physics_process(dt: float) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	var body: Node3D = player.get_node("Body")
	var level := 1 if player.position.y > H / 2.0 else 0
	var dir := Vector3.ZERO
	if started and talk == null and not note and done == "":
		var f := Input.get_axis("ui_down", "ui_up")
		var s := Input.get_axis("ui_left", "ui_right")
		if Input.is_physical_key_pressed(KEY_W): f += 1
		if Input.is_physical_key_pressed(KEY_S): f -= 1
		if Input.is_physical_key_pressed(KEY_D): s += 1
		if Input.is_physical_key_pressed(KEY_A): s -= 1
		var basis := player.global_transform.basis
		dir = (-basis.z * f + basis.x * s)
		dir.y = 0
		if dir.length() > 0.01:
			dir = dir.normalized()
			body.rotation.y = lerp_angle(body.rotation.y, atan2(dir.x, dir.z) - player.rotation.y, 0.2)
	var speed := 4.2 if Input.is_physical_key_pressed(KEY_SHIFT) else 2.4
	player.velocity.x = dir.x * speed
	player.velocity.z = dir.z * speed
	if not player.is_on_floor():
		player.velocity.y -= 18.0 * dt
	else:
		player.velocity.y = 0
	player.move_and_slide()
	if not started:
		player.rotate_y(dt * 0.15)

	# 인물은 살짝 숨쉬고, 대화 중에는 플레이어를 본다
	for th in things:
		if th.who != "":
			th.node.position.y = th.pos.y + sin(t * 2.0 + th.pos.x) * 0.02
	if talk != null and talk.who != "":
		var to: Vector3 = player.global_position - talk.node.global_position
		talk.node.rotation.y = atan2(to.x, to.z)

	# 가까운 대상 찾기
	var best = null
	var bd := 1.7
	if talk == null and done == "":
		for th in things:
			if th.floor != level:
				continue
			var d := Vector2(th.pos.x - player.position.x, th.pos.z - player.position.z).length()
			if d < bd:
				bd = d; best = th
	focus = best
	for th in things:
		th.label.modulate.a = lerpf(th.label.modulate.a, 1.0 if th == focus else 0.0, 0.2)
		th.label.outline_modulate.a = th.label.modulate.a * 0.8
	ui.prompt.visible = best != null and not note
	if best != null:
		ui.prompt.text = "[E] %s · %s" % ["대화하기" if best.who != "" else "살피기", best.name]
	var here := "계단"
	for r in ROOMS:
		if r[1] == level and absf(-player.position.z * 100 - r[2]) <= r[4] / 2.0 and absf(player.position.x * 100 - r[3]) <= r[5] / 2.0:
			here = r[0]
	ui.room.text = "%d층 · %s" % [level + 1, here]
