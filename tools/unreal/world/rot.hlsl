// 어려움 밤의 옷과 살갗 (GPT의 reboot/play-web/horror/nightmare.mjs rotCostume과 같은 식). B 원래 색, Q 처음 자세의 자리(glTF, m), Sort 1 옷 2 장식 3 살갗, R0 그을음 색과 켜짐, R1 얼룩 색
#define HASH(p) frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453)
#define NOISE(o, p) { float3 i = floor(p), a = frac(p); a = a * a * (3.0 - 2.0 * a); o = lerp(lerp(lerp(HASH(i), HASH(i + float3(1.0, 0.0, 0.0)), a.x), lerp(HASH(i + float3(0.0, 1.0, 0.0)), HASH(i + float3(1.0, 1.0, 0.0)), a.x), a.y), lerp(lerp(HASH(i + float3(0.0, 0.0, 1.0)), HASH(i + float3(1.0, 0.0, 1.0)), a.x), lerp(HASH(i + float3(0.0, 1.0, 1.0)), HASH(i + float3(1.0, 1.0, 1.0)), a.x), a.y), a.z); }
float n, detail, grain;
NOISE(n, (Q * 12.0))
NOISE(detail, (Q * 96.0))
NOISE(grain, (Q * 360.0))
float3 rot = B;
if (Sort > 2.5) {
    float area = max(smoothstep(0.14, 0.31, abs(Q.x)), smoothstep(1.23, 1.48, Q.y));
    float branches = 1.0 - smoothstep(0.018, 0.095, abs(sin(Q.y * 108.0 + Q.x * 72.0 + n * 7.0 + detail * 2.2)));
    rot = lerp(B, R0.rgb, area * (0.32 + 0.44 * n));
    rot = lerp(rot, R1.rgb, area * branches * smoothstep(0.38, 0.76, detail) * 0.76);
    rot = lerp(rot, R1.rgb, area * smoothstep(0.57, 0.78, n) * 0.56) * (0.85 + 0.18 * grain);
} else if (Sort > 1.5) {
    rot = lerp(B, R0.rgb, 0.52 + 0.36 * n);
    rot = lerp(rot, R1.rgb, smoothstep(0.36, 0.77, detail) * 0.48) * (0.82 + 0.20 * grain);
} else if (Sort > 0.5) {
    float hem = 1.0 - smoothstep(0.15, 0.48, Q.y);
    float cuffs = smoothstep(0.22, 0.35, abs(Q.x)) * smoothstep(0.53, 0.68, Q.y) * (1.0 - smoothstep(0.96, 1.13, Q.y));
    float patches = smoothstep(0.47, 0.83, n) * (0.45 + 0.55 * detail);
    rot = lerp(B, R0.rgb, clamp(0.72 * hem + 0.58 * cuffs + 0.6 * patches, 0.0, 0.94) * 0.85);
    float flow = 1.0 - smoothstep(0.016, 0.09, abs(sin(Q.x * 44.0 + Q.z * 29.0 + n * 5.0)));
    rot = lerp(rot, R1.rgb, clamp((hem * 0.44 + cuffs * 0.34 + patches * 0.36) * flow, 0.0, 0.6)) * (0.81 + 0.22 * grain);
}
