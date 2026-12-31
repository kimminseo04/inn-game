// 인물 움직임을 엔진 없이 돌려 보고 자세를 JSON으로 낸다. motion-runner <motion.bin> <출력 폴더>
#include "../../Source/InnGame/InnMotion.h"
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>
using namespace inn;
using Str = std::string;

int main(int, char** V)
{
	std::ifstream In(V[1], std::ios::binary);
	std::vector<uint8_t> B((std::istreambuf_iterator<char>(In)), {});
	MotionData D;
	if (!D.Load(B.data(), B.size())) return puts("읽기 실패"), 1;
	const struct { const char* Key; double Hip; } Cast[] = {{"Yeon", .918}, {"Dan", .908}, {"Mu", .945}, {"Yun", 1.005}, {"Sori", .819}};
	int Bad = 0;
	for (const auto& C : Cast)
	{
		Actor A(D, C.Key, C.Hip);
		std::ofstream O(std::string(V[2]) + "/" + C.Key + ".json");
		O << "[";
		std::vector<Quat> Last;
		double Top = 0;
		// 0~3초 서 있기, 3~8초 주인공이 다가와 인사, 8~13초 말하기, 13~14.3 찻잔(단), 15~20초 걷기, 20~23초 멈춤
		Doing N;
		N.EyeX = 6; N.EyeZ = 6;
		for (int F = 0; F < 23 * 60; F++)
		{
			const double T = F / 60.;
			N.Look = T > 3 && T < 15; N.EyeX = 1.2; N.EyeZ = 1.7;
			N.Talk = T > 8 && T < 13;
			N.Serve = T > 13 && T < 14.3 && C.Key[0] == 'D' ? std::sin((T - 13) / 1.3 * 3.14159) : 0;
			if (T > 15 && T < 20) { N.Rot = 1.2; N.X += std::sin(1.2) * .85 / 60; N.Z += std::cos(1.2) * .85 / 60; }
			A.Step(N, 1 / 60.);
			for (size_t I = 0; I < A.Pose.size(); I++)
			{
				const Quat& Q = A.Pose[I];
				if (std::fabs(Q.X * Q.X + Q.Y * Q.Y + Q.Z * Q.Z + Q.W * Q.W - 1) > 1e-6) { Bad++; break; }
				if (Last.size()) { const Quat& P = Last[I]; const double A2 = 2 * std::acos(std::min(1., std::fabs(P.X * Q.X + P.Y * Q.Y + P.Z * Q.Z + P.W * Q.W))) * 60; if (A2 > Top) Top = A2; }
			}
			Last = A.Pose;
			if (F % 3) continue;
			O << (F ? ",\n" : "") << "{\"t\":" << T << ",\"x\":" << N.X << ",\"z\":" << N.Z << ",\"yaw\":" << A.Yaw << ",\"hip\":[" << A.Hip[0] << "," << A.Hip[1] << "," << A.Hip[2] << "],\"q\":{";
			for (size_t I = 0; I < A.Pose.size(); I++) O << (I ? "," : "") << "\"" << D.Bones[I].Name << "\":[" << A.Pose[I].X << "," << A.Pose[I].Y << "," << A.Pose[I].Z << "," << A.Pose[I].W << "]";
			O << "}}";
		}
		O << "]";
		// 사람 관절은 초당 15라디안을 거의 넘지 않는다. 넘으면 동작이 튄 것이다
		// 인사하는 도중에 말을 걸어도 튀지 않아야 한다
		for (double From = 3.1; From < 6; From += .1)
		{
			Actor B2(D, C.Key, C.Hip);
			Doing M;
			std::vector<Quat> Was;
			for (int F = 0; F < 7 * 60; F++)
			{
				const double T = F / 60.;
				M.EyeX = 1.2; M.EyeZ = 1.7; M.Look = T > 3; M.Talk = T > From;
				B2.Step(M, 1 / 60.);
				for (size_t I = 0; I < Was.size(); I++) { const Quat &P = Was[I], &Q = B2.Pose[I]; Top = std::max(Top, 2 * std::acos(std::min(1., std::fabs(P.X * Q.X + P.Y * Q.Y + P.Z * Q.Z + P.W * Q.W))) * 60); }
				Was = B2.Pose;
			}
		}
		// 윤의 추격: 순찰 걸음에서 달리기로, 다시 순찰로. 달리는 팔다리는 걷기보다 빠르다
		if (Str(C.Key) == "Yun") for (int Hard = 0; Hard < 2; Hard++)
		{
			Actor R(D, C.Key, C.Hip);
			Doing M;
			std::vector<Quat> Was;
			double Fastest = 0;
			std::ofstream P(std::string(V[2]) + (Hard ? "/YunHunt.json" : "/YunRun.json"));
			P << "[";
			for (int F = 0; F < 9 * 60; F++)
			{
				const double T = F / 60., Speed = T < 2 || T > 6 ? 1.45 : Hard ? 3.75 : 3.4;
				M.Z += Speed / 60; M.EyeX = 0; M.EyeZ = M.Z + 3; M.Look = T > 2 && T < 6; M.Low = Hard;
				R.Step(M, 1 / 60.);
				for (size_t I = 0; I < Was.size(); I++) { const Quat &A1 = Was[I], &Q = R.Pose[I]; Fastest = std::max(Fastest, 2 * std::acos(std::min(1., std::fabs(A1.X * Q.X + A1.Y * Q.Y + A1.Z * Q.Z + A1.W * Q.W))) * 60); }
				Was = R.Pose;
				if (F % 3) continue;
				P << (F ? ",\n" : "") << "{\"t\":" << T << ",\"hip\":[" << R.Hip[0] << "," << R.Hip[1] << "," << R.Hip[2] << "],\"q\":{";
				for (size_t I = 0; I < R.Pose.size(); I++) P << (I ? "," : "") << "\"" << D.Bones[I].Name << "\":[" << R.Pose[I].X << "," << R.Pose[I].Y << "," << R.Pose[I].Z << "," << R.Pose[I].W << "]";
				P << "}}";
			}
			P << "]";
			printf("윤 추격%s 가장 빠른 관절 %.1f rad/s\n", Hard ? "(어려움)" : "", Fastest);
			if (Fastest > 24 || R.Run > .1) Bad++;
		}
		printf("%s 가장 빠른 관절 %.1f rad/s\n", C.Key, Top);
		if (Top > 16) Bad++;
	}
	puts(Bad ? "FAIL" : "PASS");
	return Bad ? 1 : 0;
}
