// 화면 마무리: 노출, AgX 필름 색감, 안개, 가장자리. C 장면(선형), z 거리(m), U 화면 자리
float3 c = max(C, 0.0) * Exposure;
float haze = 1.0 - exp(-z * z * FogDensity * FogDensity);
c = lerp(c, Fog.rgb, z > 230.0 ? 0.0 : haze * Fog.a);
c = float3(dot(c, float3(0.8424791, 0.0784336, 0.0792237)), dot(c, float3(0.0423282, 0.8784686, 0.0791661)), dot(c, float3(0.0423757, 0.0784336, 0.8791430)));
c = saturate((log2(max(c, 1e-10)) + 12.47393) / 16.5);
float3 c2 = c * c, c4 = c2 * c2;
c = 15.5 * c4 * c2 - 40.14 * c4 * c + 31.96 * c4 - 6.868 * c2 * c + 0.4298 * c2 + 0.1191 * c - 0.00232;
c = pow(max(c, 0.0), float3(1.12, 1.12, 1.12)) * 1.05;
float grey = dot(c, float3(0.2126, 0.7152, 0.0722));
float vivid = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b));
c = lerp(float3(grey, grey, grey), c, 0.88 - 0.26 * smoothstep(0.22, 0.7, vivid));   // 튀는 색일수록 더 눌러 한 화면에 어울리게 한다
c = float3(dot(c, float3(1.1968790, -0.0980209, -0.0990297)), dot(c, float3(-0.0528969, 1.1519031, -0.0989612)), dot(c, float3(-0.0529716, -0.0980435, 1.1510737)));
c = saturate(c);
float2 p = U * 2.0 - 1.0;
c *= 1.0 - 0.3 * smoothstep(0.35, 1.45, length(p));
float2 e = min(U, 1.0 - U) * Px.xy;
float2 a = 1.0 / (1.0 + exp(-1.7 * e / 60.0)), b = 1.0 / (1.0 + exp(-1.7 * (e - 120.0) / 130.0));
c = lerp(c, float3(0.55, 0.11, 0.08), Alarm * (1.0 - a.x * a.y));
c = lerp(c, float3(0.0, 0.0, 0.0), Hide * (1.0 - b.x * b.y));
float3 result = c;
