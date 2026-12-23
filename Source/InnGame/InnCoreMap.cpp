// 여섯 장소의 배치. reboot/play-web/index.html의 build(), dressInn(), prop()과 같은 숫자다.
#include "InnCore.h"
#include <cmath>
#include <cstdlib>

namespace inn
{
namespace
{
const char* const Wood = "#522922";
const char* const Dark = "#251b21";
const char* const Gold = "#bc8746";
const char* const Paper = "#e7c492";
const char* const Red = "#ac3924";
const char* const Lit = "!#ffb451";
const char* const Jade = "#215156";
const char* const Ink = "#182b34";
const char* const Lacquer = "#762b20";
}

Part& Game::Mesh(double X, double Y, double Z, double W, double H, double D, const char* Color, Geo Shape)
{
	Part P;
	P.Shape = Shape;
	P.X = X; P.Y = Y; P.Z = Z;
	P.W = W; P.H = H; P.D = D;
	P.Color = Color;
	Parts.push_back(P);
	return Parts.back();
}

Part& Game::Wall(double X, double Z, double W, double D, double H, const char* Color)
{
	Solids.push_back({X, Z, W / 2, D / 2, H});
	return Mesh(X, H / 2, Z, W, H, D, Color ? Color : Wood);
}

void Game::Lamp(double X, double Y, double Z)
{
	Mesh(X, Y, Z, .205, .54, .205, Lit, Geo::Round);
	for (int I = -4; I <= 4; I++) Mesh(X, Y + I * .068, Z, .21, std::abs(I) == 4 ? .055 : .008, .21, Dark, Geo::Round);
	Mesh(X, Y - .43, Z, .025, .3, .025, Red, Geo::Round);
	Mesh(X, Y + .74, Z, .012, 1, .012, Gold);
}

void Game::Prop(const Str& Id, double X, double Z, const Str& Type)
{
	Target T;
	T.Id = Id; T.X = X; T.Z = Z;
	Targets.push_back(T);
	if (Type == "tray")
	{
		Wall(X, Z, .86, .56, .75, Wood);
		Mesh(X, .77, Z, .96, .06, .63, Dark);
		return;
	}
	if (Type == "door")
	{
		Signs.push_back({Id, X, 2.28, Z});
		for (int S : {-1, 1}) Mesh(X + S, 1.23, Z, .15, 2.5, .17, Wood);
		return;
	}
	if (Type == "screen")
	{
		Wall(X, Z, 2, .18, 1.9, Paper);
		for (int I = -3; I <= 3; I++) Mesh(X + I * .32, 1, Z + .11, .04, 2, .05, Wood);
		for (int J = 0; J < 3; J++) for (int I = 0; I < 16; I++)
		{
			const double B = I * .085 + J * 1.74;
			const double U = X - .86 + I * .105, V = .32 + J * .41 + std::sin(B) * .29;
			Mesh(U, V, Z + .144, .124, .022, .014, Wood).RZ = .24 * std::cos(B);
			if ((I + J) % 4 == 1) for (int K = 0; K < 5; K++)
			{
				const double Q = K * 1.2566;
				Mesh(U + .055 * std::cos(Q), V + .055 * std::sin(Q), Z + .16, .067, .066, .012, J == 1 ? "#c4574e" : Red).RZ = Q;
			}
		}
		return;
	}
	Wall(X, Z, 1.12, .78, .74, Dark);
	Mesh(X, .76, Z, 1.22, .08, .88, Wood);
	if (Type == "cup")
	{
		for (int S : {-1, 1})
		{
			Mesh(X + .23 * S, .87, Z, .11, .15, .11, Paper, Geo::Round);
			Mesh(X + .23 * S, .948, Z, .095, .008, .095, Wood, Geo::Round);
		}
		return;
	}
	if (Type == "bottle")
	{
		const double Rings[3][3] = {{1, .19, .39}, {1.23, .085, .12}, {1.3, .106, .05}};
		for (const auto& R : Rings) Mesh(X, R[0], Z, R[1], R[2], R[1], R[0] > 1.25 ? Red : "#449990", Geo::Round);
		Mesh(X, 1, Z + .19, .09, .3, .02, Paper);
		return;
	}
	if (Id == "빨래 바구니")
	{
		for (int I = 0; I < 13; I++) Mesh(X, .81 + I * .035, Z, .32 + I * .008, .033, .32 + I * .008, I % 2 ? Gold : "#97623f", Geo::Round);
		for (int I = 0; I < 18; I++)
		{
			const double A = I * 3.14159265358979323846 / 9;
			Part& O = Mesh(X + .374 * std::sin(A), 1.035, Z + .374 * std::cos(A), .023, .48, .023, Wood);
			O.RZ = -.19 * std::sin(A);
			O.RX = .19 * std::cos(A);
		}
		for (int I = 0; I < 3; I++) Mesh(X - .18 + I * .16, 1.25, Z, .11, .52, .11, I == 1 ? "#486878" : Paper, Geo::Round).RX = 1.57;
		return;
	}
	if (Type == "pot")
	{
		Mesh(X, 1, Z, .39, .54, .39, Id == "물독" ? "#335464" : Gold, Geo::Round);
		Mesh(X, 1.28, Z, .34, .02, .34, Dark, Geo::Round);
		return;
	}
	if (Type == "bell")
	{
		Mesh(X, 1.15, Z, .22, .61, .22, Gold, Geo::Round);
		Mesh(X, .9, Z, .28, .08, .28, Gold, Geo::Round);
		return;
	}
	Mesh(X, .84, Z, .59, .07, .4, Paper);
	Mesh(X - .16, .88, Z, .07, .02, .42, Red);
	for (int I = 0; I < 5; I++) Mesh(X + I * .05, .88, Z, .013, .01, .27, Dark);
}

void Game::Npc(const Str& Id, const Str& Key, double X, double Z)
{
	Target T;
	T.Id = Id; T.Key = Key; T.X = X; T.Z = Z;
	Targets.push_back(T);
	if (Id == "윤") Guard = static_cast<int>(Targets.size()) - 1;
}

void Game::DressInn()
{
	for (int Side : {-1, 1})
	{
		for (int Z = -8; Z <= 8; Z += 4)
		{
			const double X = Side * 3.65;
			Wall(X, Z, .31, .31, 3.55, Lacquer);
			struct Ring { double Y, W, H; const char* C; };
			const Ring Rings[] = {{.13, .51, .26, Ink}, {.31, .39, .12, Gold}, {2.7, .34, .06, Gold}, {2.87, .49, .16, Jade},
				{3.04, .72, .17, Lacquer}, {3.18, .97, .11, Gold}, {3.32, 1.32, .19, Jade}};
			for (const Ring& R : Rings) Mesh(X, R.Y, Z, R.W, R.H, R.W * .86, R.C);
			for (int A : {-1, 1}) Mesh(X + A * .5, 3.06, Z, .12, .98, .13, Wood).RZ = -A * .88;
		}
		for (double X : {3.65, 6.25}) Mesh(X * Side, 3.51, 0, .29, .33, 18, Jade);
		for (int J = -16; J <= 16; J++)
		{
			Mesh(Side * 1.31, .032, J * .5, .075, .008, .075, Gold).RY = .785;
			Mesh(Side * 5.66, 3.69, J * .52, 4.1, .1, .07, Wood);
		}
		for (double Y : {.2, 1.05, 2.95, 3.34}) Mesh(Side * 7.84, Y, 0, .18, .09, 17.9, Lacquer);
		for (double Z : {-8.8, 8.8})
		{
			for (int I = 0; I < 16; I++) Mesh((.23 + I * .46) * Side, 1.78, Z, .065, 3.6, .085, Dark);
			for (double Y : {.23, .98, 2.85, 3.21}) Mesh(Side * 3.85, Y, Z, 7.7, .067, .12, Jade);
		}
	}
	for (int I = -8; I <= 8; I++) Mesh(I * .41, 3.7, 0, .069, .09, 18, Wood);
	for (int Z = -8; Z <= 8; Z += 4)
	{
		Mesh(0, 3.44, Z, 7.4, .22, .26, Lacquer);
		Mesh(0, 3.34, Z, 7.1, .032, .28, Gold);
		for (int J = -8; J <= 8; J++) Mesh(J * .35, 3.44, Z + .138, .09, .09, .018, Gold).RZ = .785;
	}
	// 접수대: 열쇠, 명부, 벼루, 종
	Mesh(-2, .88, 3.8, 2.22, .1, .78, Wood);
	for (int J = -4; J <= 4; J++)
	{
		const double X = -2 + J * .21;
		Mesh(X, .48, 4.07, .18, .64, .042, Jade);
		Mesh(X, .48, 4.1, .075, .075, .02, Gold).RZ = .785;
	}
	for (double Y : {.14, .81}) Mesh(-2, Y, 4.1, 2, .027, .028, Gold);
	for (int I : {-1, 1}) Mesh(-2 + .16 * I, .962, 3.85, .32, .05, .38, Paper).RZ = I * .12;
	Mesh(-2.68, .972, 3.84, .15, .076, .15, Dark, Geo::Round);
	Mesh(-2.68, 1.07, 3.84, .093, .14, .093, Gold, Geo::Round);
	Mesh(-2.68, 1.16, 3.84, .032, .06, .032, Red, Geo::Round);
	for (int J = 0; J < 5; J++)
	{
		const double X = -1.6 + .11 * J;
		Mesh(X, 1.05, 3.59, .09, .24, .036, Gold);
		Mesh(X, 1.07, 3.62, .03, .07, .01, Red);
	}
	// 칠 호실 미닫이와 문살
	for (int X : {3, 7})
	{
		Mesh(X, 1.42, -2.89, 1.82, 2.45, .044, Night ? Ink : Paper);
		for (int K = -4; K <= 4; K++) Mesh(X + K * .206, 1.42, -2.842, .034, 2.54, .04, Dark);
		for (int K = 0; K <= 6; K++) Mesh(X, .19 + K * .41, -2.84, 1.88, .034, .04, Dark);
	}
	Mesh(5, 2.67, -2.89, 6.2, .19, .28, Jade);
	if (!Unlocked)
	{
		Mesh(5, 1.18, -2.86, .04, 2.36, .04, Wood);
		for (double X : {4.84, 5.16}) Mesh(X, 1.08, -2.84, .05, .24, .067, Gold);
	}
	// 주방 화덕과 놋그릇
	Wall(-5.4, -4, 2.55, .65, .83, Ink);
	Mesh(-5.4, .86, -4, 2.7, .08, .71, Wood);
	for (int J = 0; J < 3; J++)
	{
		const double X = -6.36 + J * .87;
		Mesh(X, .92, -4, .28, .04, .28, Lit, Geo::Round);
		Mesh(X, 1.06, -4, .255, .27, .255, Dark, Geo::Round);
		Mesh(X, 1.21, -4, .27, .045, .27, Gold, Geo::Round);
		Mesh(X, 1.26, -4, .045, .075, .045, Dark, Geo::Round);
		Mesh(X, 2.94, -4, .014, 1.34, .014, Gold);
		Mesh(X, 2.28, -4, .22, .04, .22, Gold, Geo::Round).RX = 1.57;
	}
	// 온천과 대나무 물길
	Wall(-6.2, 1, 2.55, 3, .29, Ink);
	Mesh(-6.2, .31, 1, 2.36, .025, 2.84, "#387476");
	for (double X : {-7.43, -4.97}) Mesh(X, .36, 1, .14, .13, 3, Wood);
	for (double Z : {-.47, 2.47}) Mesh(-6.2, .36, Z, 2.58, .13, .15, Wood);
	Mesh(-7.22, .81, 1, .085, 1.03, .085, Jade, Geo::Round);
	Mesh(-6.92, 1.27, 1, .08, .83, .08, Jade, Geo::Round).RZ = 1.8;
	Mesh(-6.53, .756, 1, .026, .87, .026, "#96ccd1", Geo::Round);
}

void Game::Build()
{
	++BuildId;
	Parts.clear(); Lights.clear(); Signs.clear(); Targets.clear(); Solids.clear(); Nets.clear();
	Guard = Near = WaterPart = GatePart = -1;
	Alarm = Chase = 0;
	Dir = -1;
	PX = 0; PY = 1.55; PZ = 7; Yaw = 0; Pitch = -.07;
	const bool bInn = !Level;
	const char* const Boards[3] = {Wood, "#64382b", "#4b2a25"};
	for (int I = -17; I <= 17; I++) Mesh(I * .48, -.08, 0, .474, .16, 18, Boards[std::abs(I) % 3]);
	if (bInn)
	{
		Wall(0, -9, 17, .25);
		Wall(0, 9, 17, .25);
		Mesh(0, 3.86, 0, 17, .2, 18, Dark);
	}
	else
	{
		WaterPart = static_cast<int>(Parts.size());
		Mesh(0, Level == 3 && Night ? .17 : -.24, 0, 90, .06, 90, "#145369");
		Mesh(-7, 10, -34, 3, 3, 3, "!#ffe1b0", Geo::Ball);
		for (int I = -12; I <= 12; I++)
		{
			const double H = 3 + 4 * std::fabs(std::sin(I * 17.0));
			const double Z = -22 - std::cos(static_cast<double>(I)) * 5;
			Mesh(I * 3, H / 2, Z, 3, H, 6, "#132837");
			Mesh(I * 3, H, Z, 4, .42, 7, Dark);
		}
	}
	const double Lantern = Night ? 9 : 15;
	for (int S : {-1, 1})
	{
		if (bInn) Wall(S * 8.3, 0, .2, 18, 3.8, Dark);
		for (int I = -2; I <= 2; I++)
		{
			const double Z = 4 * I;
			Wall(S * 7.6, Z, .32, .32, 3.6);
			Mesh(S * 7.6, 3.45, Z, .65, .28, .65, Gold);
			if (bInn || Level == 2 || Level == 4) Mesh(0, 3.64, Z, 16, .28, .26, Wood);
			Lamp(S * 6.85, 2.78, Z);
			if (bInn)
			{
				Mesh(S * 8, 1.85, Z, .09, 2.54, 3.77, Night ? "#395067" : Paper);
				for (int J = -4; J <= 4; J++) Mesh(S * 7.92, 1.85, Z + J * .42, .06, 2.6, .045, Wood);
				for (int J = -2; J <= 2; J++) Mesh(S * 7.91, 1.85 + J * .49, Z, .06, .05, 3.8, Wood);
			}
		}
		Mesh(S * 7.65, 3.6, 0, .34, .3, 18, Wood);
		for (int Z : {-5, 2, 7}) Lights.push_back({S * 5.0, 2.4, static_cast<double>(Z), 0xff8d43, Lantern});
		for (int Z : {-7, -3, 1, 5}) Lamp(S * 2.5, 2.86, Z);
	}
	Lights.push_back({0, 2, 0, 0xffbc70, 8});
	Lights.push_back({0, 2.4, -6, 0x6abcdc, Night ? 14.0 : 8.0});
	Lights.push_back({-6, 1.45, 1, 0x51c5bd, Level ? 1.0 : 6.0});
	Signs.push_back({Place(Level), 3, 2.8, -8});
	if (bInn)
	{
		DressInn();
		Mesh(0, .012, 0, 3, .02, 17, "#6a1e20");
		for (int I = 0; I < 64; I++)
		{
			const double A = I * .09817477;
			Mesh(.972 * std::sin(A), 1.88 + .972 * std::cos(A), -8.67, .102, .048, .038, Gold).RZ = -A;
			Mesh(.86 * std::sin(A), 1.88 + .86 * std::cos(A), -8.68, .087, .014, .033, Gold).RZ = -A;
		}
		for (int I = -4; I <= 4; I++)
		{
			const double X = I * .167, Y = 1.88 + .07 * I, Len = 1.2 - .18 * std::abs(I);
			Mesh(X, Y, -8.62, .041, Len, .04, I % 2 ? Red : Gold);
			Mesh(X, Y + Len * .5, -8.61, .088, .088, .05, Lit).RZ = .785;
		}
		for (int S : {-1, 1}) Mesh(1.4 * S, .026, 0, .04, .01, 17, Gold);
		Prop("찻상", -4.38, -2.87, "tray");
		Prop("다탁", 5, 4.9, "tray");
		Npc("연", "Yeon", -2, 3);
		Wall(-2, 3.8, 2, .52, .85);
		Npc("무", "Mu", -6, -5);
		Npc("단", "Dan", 5, 4);
		Npc("윤", "Yun", 0, -4);
		Prop("물독", -6, -7, "pot");
		Prop("병풍", -3, -2, "screen");
		Prop("빨래 바구니", 3, 1, "pot");
		Wall(2, -6, .18, 6);
		Wall(3, -3, 2, .18);
		Wall(7, -3, 2, .18);
		Prop("칠 호실", 5, -2.83, "door");
		if (!Unlocked) Wall(5, -3, 2, .18, 2.4, Paper);
		Prop("두 찻잔", 3, -7, "cup");
		Prop("봉인병", 5, -7, "bottle");
		Prop("봉인지", 7, -7);
		Prop("주방 물길", -3.8, -8, "door");
		return;
	}
	if (Level == 1) { Prop("깨진 병", -3, 2, "bottle"); Prop("매표소", 4, -4); }
	if (Level == 2) { Prop("소리병", -4, 3, "bottle"); Prop("거래 장부", 4, -3); Prop("소리병", -4, -4, "bottle"); }
	if (Level == 3) { Prop("기둥의 흠집", 5, -4); Prop("조수종", -3, 2, "bell"); }
	if (Level == 4) Prop("소리병", -4, 2, "bottle");
	if (Level == 5) Prop("서쪽 손잡이", -5, -2, "bell");
	const char* const Exits[6] = {"", "수레길", "골목패", "종루", "수문", "귀환선"};
	Prop(Exits[Level], 0, -7, "door");
	if (Level >= 4) Npc("소리", "Sori", 4, -2);
	if (Level == 5)
	{
		GatePart = static_cast<int>(Parts.size());
		Wall(0, -7.6, 5, .25, 2.6);
	}
	if (Level == 2 || Level == 3) for (int S : {-1, 1}) for (int Z : {-4, 3})
	{
		Wall(6.6 * S, Z, 1.1, 4, 2.8);
		Mesh(5.6 * S, 2.65, Z, 3.7, .23, 4.4, Red).RZ = S * .18;
	}
	if (Level == 1 || Level == 5) for (int I = 0; I < 4; I++) Mesh(-4, .17 + I * .14, -11, 2 + I * .3, .14, 5 + I * .64, Wood);
	if (Level == 4)
	{
		Mesh(0, 2.5, -3, .88, 1.6, .88, Gold, Geo::Round);
		Mesh(0, 1.76, -3, 1, .18, 1, Gold, Geo::Round);
	}
}
}
