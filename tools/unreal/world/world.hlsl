// 배경 재질의 식. 언리얼(import_assets.py)과 미리보기(preview.mjs)가 같은 글을 쓴다. 좌표는 웹판과 같다 (미터, y 위)
// 받는 값: A 색(선형), T 법선 xy + 거칠기, S 그림자 지도, G (밝기/2, 빛/4), Q 질감 좌표, P 눈에서 본 자리, N 법선, Eye 눈 자리
// Color, Glow, Yun(자리), YunLight(색), K(빛 배율, 둘레 배율, 거칠기 배율, 금속), Room(반사 상자 반 크기, w>0이면 공), Mean(장소의 평균 밝기, 요철 세기)
float3 n0 = normalize(N), v = -normalize(P), W = P + Eye.xyz;
float3 p1 = ddx(P), p2 = ddy(P);
float2 q1 = ddx(Q), q2 = ddy(Q);
float hand = dot(cross(p1, p2), n0) < 0.0 ? -1.0 : 1.0;
float3 c1 = cross(p2, n0), c2 = cross(n0, p1);
float3 tx = (c1 * q1.x + c2 * q2.x) * hand, ty = (c1 * q1.y + c2 * q2.y) * hand;
float2 bump = (T.xy * 2.0 - 1.0) * Mean.y;
float inv = 1.0 / sqrt(max(max(dot(tx, tx), dot(ty, ty)), 1e-12));
float3 n = normalize(n0 + (tx * bump.x - ty * bump.y) * inv);
float rough = clamp(T.z * K.z, 0.05, 1.0), metal = K.w;
float3 base = A * Color.rgb * (G.x * 2.0);
float3 light = pow(max(S, 0.0), float3(2.2, 2.2, 2.2)) * K.x;
// 빛이 오는 쪽을 어림해 요철에도 명암을 준다
float3 from = normalize(n0 + float3(0.0, 0.55, 0.0) + v * 0.35);
float3 lit = light * clamp(dot(n, from) / max(dot(n0, from), 0.2), 0.25, 1.6);
float3 y0 = Yun.xyz - W;
float yd = dot(y0, y0);
lit += YunLight.rgb * (max(dot(n, y0 / sqrt(yd)), 0.0) * 0.32 / (yd + 0.15) * saturate(1.0 - yd / 30.0));
float nv = saturate(dot(n, v)) + 1e-3;
float3 f0 = lerp(float3(0.04, 0.04, 0.04), base, metal);
float4 r4 = rough * float4(-1.0, -0.0275, -0.572, 0.022) + float4(1.0, 0.0425, 1.04, -0.04);
float a4 = min(r4.x * r4.x, exp2(-9.28 * nv)) * r4.x + r4.y;
float3 fr = f0 * (-1.04 * a4 + r4.z) + saturate(50.0 * f0.g) * (1.04 * a4 + r4.w);
float3 r = reflect(-v, n);
r.y = r.y < 0.0 && n0.y > 0.5 ? -r.y : r.y;
// 둘레 그림을 방 크기의 상자(바깥은 공)에 붙여 자리에 맞게 비춘다
float3 o = W - float3(0.0, 1.7, 0.0), h3;
if (Room.w > 0.0) { float b1 = dot(o, r); h3 = o + r * (sqrt(max(b1 * b1 - dot(o, o) + Room.w * Room.w, 0.0)) - b1); }
else { float3 ir = 1.0 / (abs(r) + 1e-4) * float3(r.x < 0.0 ? -1.0 : 1.0, r.y < 0.0 ? -1.0 : 1.0, r.z < 0.0 ? -1.0 : 1.0); float3 far3 = max((Room.xyz - o) * ir, (-Room.xyz - o) * ir); h3 = o + r * max(min(min(far3.x, far3.y), far3.z), 0.0); }
h3 = normalize(h3);
float2 e2 = float2(0.5 + atan2(h3.x, -h3.z) * 0.1591549, 0.5 - asin(clamp(h3.y, -1.0, 1.0)) * 0.3183099);
float3 env = pow(max(AROUND(e2, rough * (1.7 - 0.7 * rough) * 7.0), 0.0), float3(2.2, 2.2, 2.2)) * K.y;
float seen = saturate(sqrt(dot(light, float3(0.3, 0.6, 0.1)) / max(Mean.x, 1e-4)) * 0.9);
// 등롱은 속이 밝고 가장자리로 갈수록 붉다
float core = G.y * 4.0;
float3 self = K.x > 0.0 ? float3(core, core, core) : core * pow(float3(1.0, 1.0, 1.0) * clamp(core * (0.42 + 0.62 * nv), 0.02, 2.0), float3(0.5, 1.25, 2.2));
float3 result = base * (1.0 - metal) * lit + env * fr * seen + base * Glow.rgb * self;
