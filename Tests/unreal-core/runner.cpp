// 표준 입력의 명령을 InnCore에 넣고, 프레임마다 상태를 JSON 한 줄로 낸다. compare.mjs가 부른다.
#include "../../Source/InnGame/InnCore.h"
#include <cstdio>
#include <iostream>
#include <sstream>
using namespace inn;
struct Mem : Store
{
	bool Has = false; SaveData D;
	bool Load(SaveData& O) override { if (Has) O = D; return Has; }
	void Save(const SaveData& I) override { Has = true; D = I; }
	void Clear() override { Has = false; }
	Effects Fx;
	void LoadEffects(Effects& O) override { O = Fx; }
	void SaveEffects(const Effects& I) override { Fx = I; }
};
static Str Q(const Str& S) { Str O = "\""; for (char C : S) { if (C == '\n') O += "\\n"; else { if (C == '"' || C == '\\') O += '\\'; O += C; } } return O + "\""; }
static Str N(double V) { char B[40]; std::snprintf(B, sizeof B, "%.17g", V); return B; }
static Str A(std::initializer_list<double> L) { Str S = "["; for (double V : L) S += (S.size() > 1 ? "," : "") + N(V); return S + "]"; }
static Str Notes(const SaveData& D) { Str S = "["; for (auto& P : D.Notes) S += (S.size() > 1 ? ",[" : "[") + Q(P.first) + "," + Q(P.second) + "]"; return S + "]"; }
int main()
{
	// 첫 줄: 시작할 때 있던 저장 (V 뒤에 탭으로: 장소 밤 찻잔 등불 빗장 노출 수첩…, 없으면 V만)
	Mem Disk; Str Line; int Seen = -1;
	std::getline(std::cin, Line);
	{
		std::istringstream I(Line); std::vector<Str> F; Str K; while (std::getline(I, K, '\t')) F.push_back(K);
		if (F.size() > 8)
		{
			Disk.Has = true; SaveData& D = Disk.D;
			D.Level = std::stoi(F[1]); D.Night = F[2] == "1"; D.Tea = std::stoi(F[3]); D.Oil = std::stoi(F[4]); D.Unlocked = F[5] == "1"; D.Exposed = std::stod(F[6]); D.Diff = std::stoi(F[7]); D.Hint = std::stoi(F[8]);
			for (size_t J = 9; J < F.size(); J++) D.Notes.push_back({F[J], F[J]});
		}
	}
	Game G(Disk);
	auto World = [&]
	{
		if (Seen == G.BuildId) return;
		Seen = G.BuildId;
		Str S = "{\"parts\":[";
		for (auto& P : G.Parts) S += (S.back() == '[' ? "" : ",") + ("[" + std::to_string((int)P.Shape) + ",") + A({P.X, P.Y, P.Z, P.W, P.H, P.D, P.RX, P.RY, P.RZ}).substr(1) , S.pop_back(), S += "," + Q(P.Color) + "]";
		S += "],\"signs\":["; bool F = true;
		for (auto& P : G.Signs) { S += (F ? "[" : ",[") + Q(P.Text) + "," + N(P.X) + "," + N(P.Y) + "," + N(P.Z) + "]"; F = false; }
		S += "],\"lights\":["; F = true;
		for (auto& P : G.Lights) { S += (F ? "" : ",") + A({P.X, P.Y, P.Z, (double)P.Color, P.Candela}); F = false; }
		std::cout << "W" << S << "]}\n";
	};
	World();
	while (std::getline(std::cin, Line))
	{
		std::istringstream I(Line); Str C, K; double X = 0, Y = 0, Z = 0; I >> C;
		if (C == "D") { I >> K; G.KeyDown(K); }
		else if (C == "U") { I >> K; G.KeyUp(K); }
		else if (C == "B") G.Blur();
		else if (C == "P") { int B = 0; I >> B; G.Press(B); }
		else if (C == "d") G.PointerDown();
		else if (C == "u") G.PointerUp();
		else if (C == "M") { I >> X >> Y; G.PointerMove(X, Y); }
		else if (C == "T") { I >> X >> Y >> Z; G.Teleport(X, Y, Z); }
		else if (C == "Y") { I >> X; G.Teleport(G.PX, G.PZ, X); }
		else if (C == "S") { I >> X; G.SetDay(X); }
		else if (C == "F") { I >> X; G.Frame(X); }
		World();
		if (C != "F") continue;
		const SaveData D = G.Snapshot();
		Str S = Str("{\"panel\":") + (G.PanelOpen() ? "true" : "false") + ",\"title\":" + Q(G.Title()) + ",\"text\":" + Q(G.Text()) + ",\"btn\":[";
		bool F = true; for (auto& B : G.Choices()) { S += (F ? "" : ",") + Q(B.Label); F = false; }
		S += "],\"aside\":" + Q(G.Status()) + ",\"focus\":" + Q(G.Focus()) + ",\"P\":" + A({G.PX, G.PY, G.PZ, G.Yaw, G.Pitch});
		S += ",\"level\":" + N(D.Level) + ",\"night\":" + N(D.Night) + ",\"hidden\":" + N(G.IsHidden()) + ",\"alarm\":" + N(G.Alarmed()) + ",\"oil\":" + N(D.Oil) + ",\"tea\":" + N(D.Tea);
		S += ",\"unlocked\":" + N(D.Unlocked) + ",\"ending\":" + N(G.IsEnding()) + ",\"exposed\":" + N(G.ExposedLeft()) + ",\"chase\":" + N(G.ChaseLeft()) + ",\"day\":" + N(G.DaySeconds()) + ",\"near\":" + N(G.Near) + ",\"notes\":" + Notes(D) + ",\"t\":[";
		F = true; for (auto& T : G.Targets) { S += (F ? "" : ",") + A({T.X, T.Z, T.Npc() ? T.Rot : 0, (double)T.Walk, (double)T.LabelOn}); F = false; }
		S += "],\"anim\":{"; F = true; for (auto& T : G.Targets) if (T.Npc()) { S += (F ? "" : ",") + Q(T.Key) + ":" + N(G.AnimTime(T.Key)); F = false; }
		S += "},\"water\":" + (G.WaterPart < 0 ? Str("null") : N(G.Parts[G.WaterPart].Y)) + ",\"gate\":" + (G.GatePart < 0 ? Str("null") : N(G.Parts[G.GatePart].Y)) + ",\"glow\":" + N(G.GlowCandela);
		S += ",\"cup\":[" + N(G.CupVisible) + "," + N(G.CupHeld) + "," + A({G.Cup[0], G.Cup[1], G.Cup[2]}) + "," + N(G.CupPitch) + "," + A({G.Carry[0], G.Carry[1], G.Carry[2]}) + ",[";
		F = true; for (auto& P : G.Steam) { S += (F ? "" : ",") + A({P.X, P.Y, P.Z, P.Opacity, P.Scale}); F = false; }
		S += "]],\"roll\":" + N(G.Roll()) + ",\"clue\":" + A({G.ClueAt().X, G.ClueAt().Z}) + ",\"lean\":{"; F = true;
		for (auto& T : G.Targets) if (T.Npc()) { const Point L = G.Lean(T.Key); S += (F ? "" : ",") + Q(T.Key) + ":" + A({L.X, L.Z}); F = false; }
		S += "},\"tones\":["; F = true; for (auto& T : G.Tones) { S += (F ? "" : ",") + A({T.Freq, T.Volume, T.Seconds, T.Pan, T.EndFreq}); F = false; }
		G.Tones.clear();
		S += "],\"save\":" + (Disk.Has ? "{\"level\":" + N(Disk.D.Level) + ",\"night\":" + N(Disk.D.Night) + ",\"tea\":" + N(Disk.D.Tea) + ",\"oil\":" + N(Disk.D.Oil) + ",\"unlocked\":" + N(Disk.D.Unlocked) + ",\"hint\":" + N(Disk.D.Hint) + ",\"hintSeen\":" + A({(double)Disk.D.HintSeen[0], (double)Disk.D.HintSeen[1], (double)Disk.D.HintSeen[2]}) + ",\"difficulty\":" + N(Disk.D.Diff) + ",\"exp\":" + N(Disk.D.Exposed) + ",\"notes\":" + Notes(Disk.D) + "}" : Str("null")) + "}";
		std::cout << S << "\n";
	}
}
