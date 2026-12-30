// 움직이는 물. P 눈에서 본 자리, Eye 눈 자리, Time 초, Deep 물빛, K(둘레 배율, 잔물결 세기, 반사 공 반지름)
float3 v = -normalize(P), W = P + Eye.xyz;
float2 g = float2(0.0, 0.0), w = W.xz;
float amp = 1.0, fre = 0.9, ang = 0.3;
for (int i = 0; i < 9; i++)
{
	float2 d = float2(cos(ang), sin(ang));
	float s = dot(w, d) * fre + Time * (0.7 + 0.35 * sqrt(fre)) + float(i) * 1.7;
	s += 0.6 * sin(dot(w, float2(-d.y, d.x)) * fre * 0.55 + Time * 0.3 + float(i));
	g += d * cos(s) * amp;
	amp *= 0.8; fre *= 1.62; ang += 2.17;
}
float far1 = length(P);
float3 n = normalize(float3(-g.x * K.y, 1.0, -g.y * K.y));
n = normalize(lerp(n, float3(0.0, 1.0, 0.0), saturate(far1 / 90.0)));
float3 r = reflect(-v, n); r.y = abs(r.y) + 0.02;
float3 o = W - float3(0.0, 1.7, 0.0), h3;
float b1 = dot(o, r); h3 = normalize(o + r * (sqrt(max(b1 * b1 - dot(o, o) + K.z * K.z, 0.0)) - b1));
float2 e2 = float2(0.5 + atan2(h3.x, -h3.z) * 0.1591549, 0.5 - asin(clamp(h3.y, -1.0, 1.0)) * 0.3183099);
float3 env = pow(max(AROUND(e2, 1.2 + saturate(far1 / 40.0)), 0.0), float3(2.2, 2.2, 2.2)) * K.x;
float f = 0.02 + 0.98 * pow(1.0 - saturate(dot(n, v)), 5.0);
float3 result = Deep.rgb + env * f;
