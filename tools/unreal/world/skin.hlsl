// 인물과 손에 든 것. 배경을 구울 때 얻은 여섯 방향의 빛을 받는다. 색은 원래 모델의 값 그대로다
// B 색, M 금속, R 거칠기, F0 반사, P 눈에서 본 자리, N 법선, C0~C5 (+x -x +y -y +z -z)에서 오는 빛, K(둘레 배율, 평균 밝기), Lamp 등불빛
float3 n = normalize(N), v = -normalize(P);
float3 w = n * n;
float3 lit = (n.x > 0.0 ? C0.rgb : C1.rgb) * w.x + (n.y > 0.0 ? C2.rgb : C3.rgb) * w.y + (n.z > 0.0 ? C4.rgb : C5.rgb) * w.z;
float3 all6 = (C0.rgb + C1.rgb + C2.rgb + C3.rgb + C4.rgb + C5.rgb) / 6.0;
lit = max(lit + (lit - all6) * 0.55, all6 * 0.22);
float nv = saturate(dot(n, v)) + 1e-3, rough = clamp(R, 0.3, 1.0);
float3 f0 = lerp(float3(0.08, 0.08, 0.08) * F0, B, M);
float4 r4 = rough * float4(-1.0, -0.0275, -0.572, 0.022) + float4(1.0, 0.0425, 1.04, -0.04);
float a4 = min(r4.x * r4.x, exp2(-9.28 * nv)) * r4.x + r4.y;
float3 r = reflect(-v, n);
float2 e2 = float2(0.5 + atan2(r.x, -r.z) * 0.1591549, 0.5 - asin(clamp(r.y, -1.0, 1.0)) * 0.3183099);
float3 env = pow(max(AROUND(e2, 1.5 + rough * 5.0), 0.0), float3(2.2, 2.2, 2.2)) * K.x;
float seen = saturate(sqrt(dot(lit, float3(0.3, 0.6, 0.1)) / max(K.y, 1e-4)));
float3 result = B * (1.0 - M) * lit + env * (f0 * (-1.04 * a4 + r4.z) + saturate(50.0 * f0.g) * (1.04 * a4 + r4.w)) * seen + Shine.rgb * K.z;
