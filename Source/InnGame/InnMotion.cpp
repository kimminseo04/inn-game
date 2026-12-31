#include "InnMotion.h"
#include <algorithm>
#include <cmath>
#include <cstring>

namespace inn
{
Quat Mul(const Quat& A, const Quat& B)
{
	return {A.W * B.X + A.X * B.W + A.Y * B.Z - A.Z * B.Y, A.W * B.Y - A.X * B.Z + A.Y * B.W + A.Z * B.X,
		A.W * B.Z + A.X * B.Y - A.Y * B.X + A.Z * B.W, A.W * B.W - A.X * B.X - A.Y * B.Y - A.Z * B.Z};
}

namespace
{
const double Pi = 3.14159265358979323846;

Quat Inv(const Quat& Q) { return {-Q.X, -Q.Y, -Q.Z, Q.W}; }
Quat Mix(const Quat& A, const Quat& B, double T)
{
	const double S = A.X * B.X + A.Y * B.Y + A.Z * B.Z + A.W * B.W < 0 ? -T : T, R = 1 - T;
	Quat Q{A.X * R + B.X * S, A.Y * R + B.Y * S, A.Z * R + B.Z * S, A.W * R + B.W * S};
	const double N = std::sqrt(Q.X * Q.X + Q.Y * Q.Y + Q.Z * Q.Z + Q.W * Q.W);
	return {Q.X / N, Q.Y / N, Q.Z / N, Q.W / N};
}
Quat About(double X, double Y, double Z, double A)
{
	const double S = std::sin(A / 2);
	return {X * S, Y * S, Z * S, std::cos(A / 2)};
}
void Rotate(const Quat& Q, const double* V, double* Out)
{
	const Quat R = Mul(Mul(Q, {V[0], V[1], V[2], 0}), Inv(Q));
	Out[0] = R.X; Out[1] = R.Y; Out[2] = R.Z;
}
Quat Arc(const double* A, const double* B)
{
	const double Na = std::sqrt(A[0] * A[0] + A[1] * A[1] + A[2] * A[2]), Nb = std::sqrt(B[0] * B[0] + B[1] * B[1] + B[2] * B[2]);
	Quat Q{(A[1] * B[2] - A[2] * B[1]) / (Na * Nb), (A[2] * B[0] - A[0] * B[2]) / (Na * Nb), (A[0] * B[1] - A[1] * B[0]) / (Na * Nb), 1 + (A[0] * B[0] + A[1] * B[1] + A[2] * B[2]) / (Na * Nb)};
	return Mix(Q, Q, 0);
}
double Toward(double From, double To, double Dt, double Tau) { return From + (To - From) * (1 - std::exp(-Dt / Tau)); }
double Wrap(double A) { return std::atan2(std::sin(A), std::cos(A)); }
double Ease(double T) { T = std::clamp(T, 0., 1.); return T * T * (3 - 2 * T); }

struct Style { const char *Idle, *Walk, *Say, *Greet; double Rate, Hands; };   // Hands: 말할 때 손짓의 크기
Style StyleFor(const std::string& Key)
{
	if (Key == "Yeon") return {"YeonIdle", "YeonWalk", "TalkA", "Bow", 1, .62};
	if (Key == "Dan") return {"DanIdle", "DanWalk", "TalkB", "Bow", .95, .6};
	if (Key == "Mu") return {"MuIdle", "MuWalk", "TalkA", nullptr, .8, .9};
	if (Key == "Sori") return {"SoriIdle", "DanWalk", "TalkB", "Wave", 1, .5};
	return {"YunIdle", "YunWalk", "TalkA", nullptr, .6, .4};
}
}

bool MotionData::Load(const uint8_t* P, size_t Size)
{
	const uint8_t* const End = P + Size;
	auto Take = [&](void* To, size_t N) { if (static_cast<size_t>(End - P) < N) return false; std::memcpy(To, P, N); P += N; return true; };
	char Mark[4];
	uint32_t Head[4];
	if (!Take(Mark, 4) || std::memcmp(Mark, "INNM", 4) || !Take(Head, 16) || Head[0] != 2) return false;
	char Name[17] = {};
	for (uint32_t I = 0; I < Head[1]; I++)
	{
		Bone B;
		float Q[4];
		int32_t Parent;
		if (!Take(Name, 16) || !Take(&Parent, 4) || !Take(Q, 16)) return false;
		B.Name = Name; B.Parent = Parent; B.Bind = {Q[0], Q[1], Q[2], Q[3]};
		Bones.push_back(B);
	}
	for (uint32_t I = 0; I < Head[2]; I++) { uint32_t B; if (!Take(&B, 4) || B >= Bones.size()) return false; Body.push_back(static_cast<int>(B)); }
	for (uint32_t I = 0; I < Head[3]; I++)
	{
		uint32_t N[2];
		float F[2];
		if (!Take(Name, 16) || !Take(N, 8) || !Take(F, 8) || !N[0] || N[0] > 100000) return false;
		Clip C;
		C.Frames = static_cast<int>(N[0]); C.Kind = static_cast<int>(N[1]); C.Fps = F[0]; C.Speed = F[1];
		C.Hips.resize(N[0] * 3);
		C.Turns.resize(N[0] * Body.size() * 4);
		if (!Take(C.Hips.data(), C.Hips.size() * 4) || !Take(C.Turns.data(), C.Turns.size() * 2)) return false;
		Clips[Name] = std::move(C);
	}
	return true;
}

int MotionData::Find(const char* Name) const
{
	for (size_t I = 0; I < Bones.size(); I++) if (Bones[I].Name == Name) return static_cast<int>(I);
	return 0;
}

Actor::Actor(const MotionData& InData, const std::string& InKey, double InHeight) : Data(InData), Key(InKey), Height(InHeight)
{
	auto Get = [this](const char* Name) -> const Clip* { if (!Name) return nullptr; const auto It = Data.Clips.find(Name); return It == Data.Clips.end() ? nullptr : &It->second; };
	const Style S = StyleFor(Key);
	Idle = Get(S.Idle); Walk = Get(S.Walk); Say = Get(S.Say); Greet = Get(S.Greet);
	if (Key == "Yun") { Fast = Get("YunRun"); Hunt = Get("YunHunt"); }
	Pelvis = Data.Find("Pelvis"); Chest = Data.Find("Chest"); Neck = Data.Find("Neck"); Head = Data.Find("Head");
	const int Spine = Data.Find("Spine");
	Pose.resize(Data.Bones.size());
	Upper.assign(Data.Bones.size(), 0);
	for (size_t I = 0; I < Data.Bones.size(); I++)
	{
		const int Up = Data.Bones[I].Parent;
		Upper[I] = static_cast<int>(I) == Spine || (Up >= 0 && Upper[Up]);
	}
}

void Actor::Sample(const Clip& C, double At, std::vector<Quat>& Out, double* OutHip) const
{
	double F = At * C.Fps;
	if (C.Kind) F -= std::floor(F / C.Frames) * C.Frames; else F = std::clamp(F, 0., C.Frames - 1.);
	const int A = std::min(static_cast<int>(F), C.Frames - 1), B = C.Kind ? (A + 1) % C.Frames : std::min(A + 1, C.Frames - 1);
	const double T = F - A;
	const size_t N = Data.Body.size();
	for (size_t I = 0; I < N; I++)
	{
		const int16_t *P = &C.Turns[(A * N + I) * 4], *Q = &C.Turns[(B * N + I) * 4];
		Out[Data.Body[I]] = Mix({static_cast<double>(P[0]), static_cast<double>(P[1]), static_cast<double>(P[2]), static_cast<double>(P[3])},
			{static_cast<double>(Q[0]), static_cast<double>(Q[1]), static_cast<double>(Q[2]), static_cast<double>(Q[3])}, T);
	}
	for (int I = 0; I < 3; I++) OutHip[I] = C.Hips[A * 3 + I] * (1 - T) + C.Hips[B * 3 + I] * T;
}

void Actor::Step(const Doing& Now, double Dt)
{
	if (!Idle || !Walk) return;
	Dt = std::clamp(Dt, 0., .1);
	const double Rate = StyleFor(Key).Rate;
	if (bFresh)
	{
		bFresh = false;
		Yaw = Facing = Now.Rot; Spin = Pace = Run = WalkMix = TalkMix = LookMix = 0; LastX = Now.X; LastZ = Now.Z;
		GreetTime = -1; GreetRest = 0; bWasLooking = false;
		Time = 0; for (const char C : Key) Time += C * .37;   // 저마다 다른 순간에서 시작
	}
	Time += Dt * Rate;

	// 걷기: 실제로 움직인 거리만큼만 발을 옮겨 미끄러지지 않는다
	const double Moved = std::hypot(Now.X - LastX, Now.Z - LastZ);
	LastX = Now.X; LastZ = Now.Z;
	if (Dt > 0 && Moved < 1) Pace = Toward(Pace, Moved / Dt, Dt, .12);
	const Clip* const Dash = Now.Low && Hunt ? Hunt : Fast;
	Run = Toward(Run, Dash && Pace > 2.1 ? 1 : 0, Dt, .16);
	auto StrideOf = [this](const Clip& C) { return C.Speed * C.Frames / C.Fps * Height / .918; };
	const double Stride = StrideOf(*Walk) * (1 - Run) + (Dash ? StrideOf(*Dash) * Run : 0);   // 걷기와 달리기는 같은 발에서 시작하므로 한 박자로 섞인다
	const bool bGo = Pace > .12;
	if (Moved < 1) Phase += Moved / Stride;
	else { Yaw = Facing = Now.Rot; Spin = 0; }   // 순간 이동
	if (!bGo) Phase += std::fabs(Spin) * Dt * .3 / Stride;   // 제자리에서 돌 때는 잔걸음을 딛는다
	WalkMix = Toward(WalkMix, bGo ? 1 : std::min(.7, std::fabs(Spin) * .6), Dt, .24);

	// 몸은 단번에 돌지 않고 부드럽게 돈다
	// 서 있을 때는 고개로 먼저 보고, 많이 어긋나면 그때 몸을 돌린다
	if (bGo || std::fabs(Wrap(Now.Rot - Facing)) > (Now.Talk || Now.Serve > 0 ? .25 : .85)) Facing = Now.Rot;
	const double Turn = Wrap(Facing - Yaw);
	if (Dt > 0)
	{
		const double W = bGo ? 9 : 4;
		Spin += (W * W * Turn - 2 * W * Spin) * Dt;
		Yaw = Wrap(Yaw + Spin * Dt);
	}

	Pose.assign(Data.Bones.size(), Quat());
	for (size_t I = 0; I < Pose.size(); I++) Pose[I] = Data.Bones[I].Bind;
	std::vector<Quat> Other = Pose;
	double Side[3];
	Sample(*Idle, Time, Pose, Hip);
	if (WalkMix > .001)
	{
		Sample(*Walk, Phase * Walk->Frames / Walk->Fps, Other, Side);
		if (Dash && Run > .001)
		{
			std::vector<Quat> Quick = Other;
			double At[3];
			Sample(*Dash, Phase * Dash->Frames / Dash->Fps, Quick, At);
			for (const int I : Data.Body) Other[I] = Mix(Other[I], Quick[I], Ease(Run));
			for (int I = 0; I < 3; I++) Side[I] += (At[I] - Side[I]) * Ease(Run);
		}
		const double M = Ease(WalkMix);
		for (const int I : Data.Body) Pose[I] = Mix(Pose[I], Other[I], M);
		for (int I = 0; I < 3; I++) Hip[I] = Hip[I] * (1 - M) + Side[I] * M;
	}

	// 말할 때의 손짓은 허리 위에만 얹는다
	TalkMix = Toward(TalkMix, Now.Talk && Say ? 1 : 0, Dt, .35);
	if (Now.Talk) TalkTime += Dt * Rate;
	if (TalkMix > .001 && Say)
	{
		Sample(*Say, TalkTime + Time * .15, Other, Side);
		for (const int I : Data.Body) if (Upper[I]) Pose[I] = Mix(Pose[I], Other[I], Ease(TalkMix) * (1 - WalkMix) * StyleFor(Key).Hands);
	}

	// 다가오면 한 번 인사한다
	GreetRest -= Dt;
	if (Now.Look && !bWasLooking && Greet && GreetTime < 0 && GreetRest <= 0 && !Now.Talk && Pace < .1) { GreetTime = 0; GreetKeep = 1; GreetRest = 45; }
	bWasLooking = Now.Look;
	double Bowing = 0;
	if (GreetTime >= 0)
	{
		const double Long = Greet->Frames / Greet->Fps;
		GreetTime += Dt;
		if (Now.Talk) GreetKeep -= Dt / .5;   // 말을 걸면 인사를 이어 가며 서서히 푼다
		if (GreetTime >= Long || GreetKeep <= 0) GreetTime = -1;
		if (GreetTime >= 0)
		{
			Bowing = Ease(GreetTime / .35) * Ease((Long - GreetTime) / .45) * Ease(GreetKeep);
			Sample(*Greet, GreetTime, Other, Side);
			const double Deep = Key == "Sori" ? 1 : .45;   // 인사는 얕게
			for (const int I : Data.Body) if (Upper[I])
			{
				const bool bArm = I != Chest && I != Neck && I != Head && Data.Bones[I].Name.find("Spine") == std::string::npos;
				Pose[I] = Mix(Pose[I], Other[I], Bowing * (bArm ? 1 : Deep));
			}
		}
	}

	// 숨쉬기
	const double Breath = std::sin(Time / Rate * 2 * Pi / 3.9);
	Pose[Chest] = Mul(Pose[Chest], About(1, 0, 0, -.012 * Breath));
	Pose[Neck] = Mul(Pose[Neck], About(1, 0, 0, .008 * Breath));

	// 주인공 쪽으로 가슴, 목, 머리가 차례로 돌아본다
	std::vector<Quat> World(Pose.size());
	auto Solve = [&] { for (size_t I = 0; I < Pose.size(); I++) World[I] = Data.Bones[I].Parent < 0 ? Pose[I] : Mul(World[Data.Bones[I].Parent], Pose[I]); };
	const double Dx = Now.EyeX - Now.X, Dz = Now.EyeZ - Now.Z, Far = std::max(.3, std::hypot(Dx, Dz));
	const double WantYaw = Wrap(std::atan2(Dx, Dz) - Yaw), WantPitch = std::atan2(Height * 1.72 - Now.EyeY, Far);
	const bool bSee = Now.Look && std::fabs(WantYaw) < 1.9;
	LookMix = Toward(LookMix, bSee ? 1 - Bowing : 0, Dt, bSee ? .28 : .5);
	if (bSee)
	{
		LookYaw = Toward(LookYaw, std::clamp(WantYaw, -1.15, 1.15), Dt, .14);
		LookPitch = Toward(LookPitch, std::clamp(WantPitch, -.45, .45), Dt, .14);
	}
	if (LookMix > .001)
	{
		const double Part[3] = {.22, .5, 1};   // 몸통, 목, 머리가 맡는 몫
		const int Bone[3] = {Chest, Neck, Head};
		for (int K = 0; K < 3; K++)
		{
			Solve();
			// 지금 바라보는 방향에서 목표 방향까지 남은 각도의 일부씩 돈다
			const double Front[3] = {0, 0, 1};
			double V[3];
			Quat Bind = Data.Bones[Head].Bind;
			for (int I = Data.Bones[Head].Parent; I >= 0; I = Data.Bones[I].Parent) Bind = Mul(Data.Bones[I].Bind, Bind);
			Rotate(Mul(World[Head], Inv(Bind)), Front, V);
			const double To[3] = {std::sin(LookYaw) * std::cos(LookPitch), -std::sin(LookPitch), std::cos(LookYaw) * std::cos(LookPitch)};
			const Quat Full = Arc(V, To), Some = Mix(Quat(), Full, Part[K] * LookMix * (K == 2 ? .9 : 1));
			const int B = Bone[K];
			const Quat Up = Data.Bones[B].Parent < 0 ? Quat() : World[Data.Bones[B].Parent];
			Pose[B] = Mul(Mul(Inv(Up), Some), World[B]);
		}
		// 고개가 옆으로 기울지 않게 조금 바로 세운다
		Solve();
		const double Sky[3] = {0, 1, 0};
		double U[3];
		Quat Bind = Data.Bones[Head].Bind;
		for (int I = Data.Bones[Head].Parent; I >= 0; I = Data.Bones[I].Parent) Bind = Mul(Data.Bones[I].Bind, Bind);
		Rotate(Mul(World[Head], Inv(Bind)), Sky, U);
		const double F[3] = {std::sin(LookYaw), 0, std::cos(LookYaw)}, Lean = U[0] * F[2] - U[2] * F[0];
		Pose[Head] = Mul(Mul(Inv(World[Data.Bones[Head].Parent]), About(F[0], F[1], F[2], std::asin(std::clamp(Lean, -1., 1.)) * .8 * LookMix)), World[Head]);
	}

	// 손가락은 살짝 굽힌 채 천천히 움직인다
	const char* const Names[5] = {"Thumb", "Index", "Middle", "Ring", "Little"};
	const double Curl[5][3] = {{.12, .18, .2}, {.28, .38, .24}, {.34, .44, .28}, {.4, .48, .3}, {.44, .5, .32}};
	for (size_t I = 0; I < Pose.size(); I++) for (int K = 0; K < 5; K++)
	{
		const std::string& N = Data.Bones[I].Name;
		const size_t L = std::strlen(Names[K]);
		if (N.compare(0, L, Names[K])) continue;
		const bool bLeft = N.back() == 'L';
		const double A = Curl[K][N[L] - '1'] * (1 + .22 * std::sin(Time * .9 + K * .7 + (bLeft ? 1.7 : 0))) * (1 - .35 * TalkMix);
		Pose[I] = Mul(Data.Bones[I].Bind, About(0, 0, 1, bLeft ? A : -A));
	}
	if (Now.Serve > 0) Reach(Ease(Now.Serve));
}

// 찻잔을 두 손으로 앞으로 내민다
void Actor::Reach(double Amount)
{
	for (const char* S : {"L", "R"})
	{
		const std::string Tail = std::string(".") + S;
		const int Arm = Data.Find(("UpperArm" + Tail).c_str()), Fore = Data.Find(("Forearm" + Tail).c_str());
		auto WorldOf = [this](int I) { Quat Q = Pose[I]; for (int P = Data.Bones[I].Parent; P >= 0; P = Data.Bones[P].Parent) Q = Mul(Pose[P], Q); return Q; };
		const double In = *S == 'L' ? 1 : -1, Along[3] = {0, 1, 0};
		const double ArmTo[3] = {.1 * In, -.8, .55}, ForeTo[3] = {-.38 * In, .12, .92};
		const struct { int Bone; const double* To; } Set[2] = {{Arm, ArmTo}, {Fore, ForeTo}};
		for (const auto& E : Set)
		{
			const Quat W = WorldOf(E.Bone);
			double V[3];
			Rotate(W, Along, V);
			const Quat Full = Arc(V, E.To);
			Pose[E.Bone] = Mul(Mul(Inv(WorldOf(Data.Bones[E.Bone].Parent)), Mix(Quat(), Full, Amount)), W);
		}
	}
}
}
