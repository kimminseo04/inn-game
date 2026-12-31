// tools/unreal/make_night.mjs가 만든다. 손으로 고치지 않는다. 그림과 값은 GPT의 nightmare.mjs
#pragma once

// 어려움 밤의 모습. Ash 그을음 색, Blood 얼룩 색, Pose 고개 기울기·끄덕임·떨림, Seed 사람마다 다른 때
struct FInnNight { const char* Key; float Ash[3], Blood[3], Pose[3], Seed; };
constexpr FInnNight InnNights[] = {
	{"Yeon", {0.0168f, 0.0070f, 0.0097f}, {0.0423f, 0.0024f, 0.0033f}, {0.1500f, 0.1800f, 0.0750f}, 1.7000f},
	{"Mu", {0.0086f, 0.0080f, 0.0086f}, {0.0452f, 0.0044f, 0.0040f}, {0.1050f, 0.1100f, 0.0550f}, 5.2000f},
	{"Dan", {0.0176f, 0.0097f, 0.0137f}, {0.0452f, 0.0024f, 0.0052f}, {0.2200f, 0.1350f, 0.0750f}, 3.4000f},
	{"Yun", {0.0052f, 0.0110f, 0.0110f}, {0.0307f, 0.0021f, 0.0027f}, {0.1300f, 0.1200f, 0.1500f}, 7.1000f},
};
