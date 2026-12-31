// 인물의 관절 움직임. 실제 사람 동작(CMU 모션캡처)을 섞어 뼈마다 회전을 낸다. 엔진과 무관한 C++
#pragma once
#include <cstdint>
#include <map>
#include <string>
#include <vector>

namespace inn
{
struct Quat { double X = 0, Y = 0, Z = 0, W = 1; };

// B의 회전을 한 뒤 A
Quat Mul(const Quat& A, const Quat& B);

struct Clip
{
	int Frames = 0, Kind = 0;      // 0 한 번, 1 이어 돌기, 2 걷기 한 주기
	double Fps = 30, Speed = 0;    // Speed: 걷기의 원래 빠르기 (m/s)
	std::vector<float> Hips;       // 장마다 xyz, 골반 높이가 1
	std::vector<int16_t> Turns;    // 장마다 몸 뼈 수 × xyzw
};

struct MotionData
{
	struct Bone { std::string Name; int Parent = -1; Quat Bind; };
	std::vector<Bone> Bones;       // 부모가 먼저 온다
	std::vector<int> Body;         // 동작이 들어 있는 뼈
	std::map<std::string, Clip> Clips;
	bool Load(const uint8_t* Data, size_t Size);
	int Find(const char* Name) const;
};

// 이번 순간 무엇을 하고 있는지. 규칙(inn::Game)에서 읽어 넘긴다
struct Doing
{
	double X = 0, Z = 0, Rot = 0;                    // 서 있는 곳과 바라볼 방향
	double EyeX = 0, EyeY = 1.55, EyeZ = 0;          // 주인공의 눈
	bool Look = false;                               // 주인공을 바라봄
	bool Talk = false;                               // 말하는 중
	double Serve = 0;                                // 찻잔을 내미는 정도 0~1
	bool Low = false;                                // 달릴 때 몸을 낮춘다 (어려움)
};

class Actor
{
public:
	Actor(const MotionData& InData, const std::string& InKey, double InHeight);
	void Step(const Doing& Now, double Dt);
	void Jump() { bFresh = true; }                   // 장소가 바뀌어 순간 이동

	std::vector<Quat> Pose;                          // Bones와 같은 순서, 부모 기준
	double Hip[3] = {0, 1, 0};                       // 골반 자리, 골반 높이가 1
	double Yaw = 0;                                  // 부드럽게 도는 몸 방향
	double Run = 0;                                  // 달리는 정도 0~1. 두 발이 다 뜨는 순간이 있다

private:
	const MotionData& Data;
	std::string Key;
	double Height;
	const Clip *Idle = nullptr, *Walk = nullptr, *Say = nullptr, *Greet = nullptr, *Fast = nullptr, *Hunt = nullptr;
	int Pelvis, Chest, Neck, Head;
	std::vector<char> Upper;
	bool bFresh = true, bWasLooking = false;
	double Time = 0, Phase = 0, WalkMix = 0, TalkMix = 0, TalkTime = 0, GreetTime = -1, GreetKeep = 1, GreetRest = 0, LookMix = 0, LookYaw = 0, LookPitch = 0;
	double LastX = 0, LastZ = 0, Pace = 0, Spin = 0, Facing = 0;

	void Sample(const Clip& C, double At, std::vector<Quat>& Out, double* OutHip) const;
	void Reach(double Amount);
};
}
