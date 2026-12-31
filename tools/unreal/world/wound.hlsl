// 밤의 상처 (GPT의 reboot/play-web/horror/wounds.mjs와 같은 식). B 원래 색, Q 처음 자세의 자리(glTF, m), Flag 상처가 놓일 재질, W0 중심과 종류, W1 크기와 세기, S0~S7 긁힌 줄
#define HASH(p) frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453)
#define NOISE(o, p) { float3 i = floor(p), a = frac(p); a = a * a * (3.0 - 2.0 * a); o = lerp(lerp(lerp(HASH(i), HASH(i + float3(1.0, 0.0, 0.0)), a.x), lerp(HASH(i + float3(0.0, 1.0, 0.0)), HASH(i + float3(1.0, 1.0, 0.0)), a.x), a.y), lerp(lerp(HASH(i + float3(0.0, 0.0, 1.0)), HASH(i + float3(1.0, 0.0, 1.0)), a.x), lerp(HASH(i + float3(0.0, 1.0, 1.0)), HASH(i + float3(1.0, 1.0, 1.0)), a.x), a.y), a.z); }
#define SEG(s) { float2 h = s.zw - s.xy, t = q - s.xy; d = min(d, length(t - h * saturate(dot(t, h) / max(dot(h, h), 1e-8)))); }
float3 rel = (Q - W0.xyz) / W1.xyz;
float coarse, fine, d = 10.0, amount = W1.w * Flag;
NOISE(coarse, (Q * 76.0))
NOISE(fine, (Q * 370.0))
float region = 1.0 - smoothstep(0.55, 1.12, length(rel) + 0.23 * (coarse - 0.5));
bool cloth = W0.w < 0.5, crack = !cloth && W0.w < 1.5;
float w = cloth ? 0.0026 : crack ? 0.00165 : 0.0019;
float2 q = Q.xy + float2(coarse - 0.5, fine - 0.5) * w * 0.8;
SEG(S0) SEG(S1) SEG(S2) SEG(S3) SEG(S4) SEG(S5) SEG(S6) SEG(S7)
float aa = clamp(fwidth(d), 0.0004, 0.0018);
float core = (1.0 - smoothstep(w * 0.5, w + aa, d)) * region;
float edge = (1.0 - smoothstep(w * 1.5, w * 4.4 + aa, d)) * region;
float stain = region * saturate((coarse - 0.29) * 1.4) * (0.55 + 0.45 * fine);
float3 blood = lerp(float3(0.045, 0.004, 0.004), float3(0.23, 0.025, 0.012), fine);
float3 bruise = cloth ? float3(0.055, 0.021, 0.015) : crack ? float3(0.12, 0.028, 0.015) : float3(0.24, 0.045, 0.052);
float3 hurt = lerp(B, bruise, stain * (0.6 + 0.25 * W1.w));
hurt = lerp(hurt, blood, edge * 0.74);
hurt = cloth ? lerp(hurt, float3(0.12, 0.048, 0.033), core * (0.42 + 0.42 * fine)) : crack ? lerp(hurt, float3(0.19, 0.034, 0.023), core * (0.6 + 0.36 * fine)) : lerp(hurt, blood, core * (0.72 + 0.28 * fine));
hurt = lerp(B, hurt, amount);
