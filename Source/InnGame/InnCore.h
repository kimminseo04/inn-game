// 천등여관 규칙 (엔진과 무관한 순수 C++).
// 기준: reboot/play-web/index.html. 이야기·추리·추격·일과·저장·맵 배치를 그대로 옮겼다.
// 좌표는 웹판과 같다: 미터, x 오른쪽, y 위, z 플레이어 뒤쪽. 언리얼 좌표로 바꾸는 일은 InnStage가 한다.
// 검사: node Tests/unreal-core/compare.mjs (같은 입력을 웹판과 이 코드에 넣고 매 프레임 비교)
#pragma once
#include <deque>
#include <functional>
#include <map>
#include <string>
#include <utility>
#include <vector>

static_assert(sizeof("가") == 4, "소스는 UTF-8로 컴파일해야 한다");

namespace inn
{
using Str = std::string;

enum class Geo { Cube, Round, Ball };

struct Part
{
	Geo Shape = Geo::Cube;
	double X = 0, Y = 0, Z = 0;      // 중심
	double W = 1, H = 1, D = 1;      // 크기
	double RX = 0, RY = 0, RZ = 0;   // three.js Euler XYZ (라디안)
	const char* Color = "";          // "#rrggbb", 앞에 !가 붙으면 스스로 빛나는 재질
};

struct Light { double X, Y, Z; unsigned Color; double Candela; };
struct Sign { Str Text; double X, Y, Z; };
struct Solid { double X, Z, W, D, H; };
struct Point { double X = 0, Z = 0; };

struct Target
{
	Str Id;
	double X = 0, Z = 0;
	Str Key;                 // 인물이면 모델 이름, 아니면 빈 문자열
	double Rot = 0;          // 바라보는 방향 (y축 회전)
	double Heading = 0;
	bool Walk = false, Back = false;
	double Wait = 0, Cool = 0;
	bool HasNext = false, HasLast = false;
	Point Next, Last;
	bool LabelOn = false;    // 낮에 가까이 가면 뜨는 이름표
	double Rad = 0;
	std::map<Str, std::pair<bool, Point>> Spots;
	bool Npc() const { return !Key.empty(); }
};

struct Choice { Str Label; std::function<void()> Fn; };

struct Tone { double Freq, Volume, Seconds, Pan, EndFreq; };

struct SaveData
{
	int Level = 0;
	bool Night = false;
	std::vector<std::pair<Str, Str>> Notes;
	int Tea = 0, Oil = 3;
	bool Unlocked = false;
	double Exposed = 0;
	int Diff = 1;   // 0 쉬움, 1 보통, 2 어려움. 없던 옛 기록은 보통
	int Hint = 3;   // 남은 힌트. 없던 옛 기록은 3
	int HintSeen[3] = {0, 0, 0};   // 문답 셋(해표, 증언, 골목패)에서 이미 연 힌트 줄 수. 다시 열면 공짜로 보인다
	bool Valid() const;
};

enum class Difficulty { Easy, Normal, Hard };

// 난이도별 규칙. 순서: 등불, 오답 노출(초), 감지 거리 배율, 추격 속도, 위치 기억(초). 순찰 속도 1.45는 공통.
struct Profile { int Oil; double Exposure, Sense, Speed, LastSight; };

// 공포 연출 켜고 끄기. 게임 기록과 따로 저장해서 새로 시작해도 남는다
struct Effects { bool Sfx = true, Sudden = true, Shake = true; };

struct Puff { double X, Y, Z, Opacity, Scale; };

// 엔진 쪽이 채워 주는 저장소
struct Store
{
	virtual ~Store() = default;
	virtual bool Load(SaveData& Out) = 0;
	virtual void Save(const SaveData& Data) = 0;
	virtual void Clear() = 0;
	virtual void LoadEffects(Effects&) {}
	virtual void SaveEffects(const Effects&) {}
};

class Game
{
public:
	explicit Game(Store& InStore);

	// 입력. 키 이름은 브라우저 code와 같다 (KeyW, ControlLeft, Escape …)
	void KeyDown(const Str& Code);
	void KeyUp(const Str& Code);
	void Blur();
	void PointerDown() { bDrag = !bPanel; }
	void PointerUp() { bDrag = false; }
	void PointerMove(double Dx, double Dy);
	void Press(int Button);
	void Frame(double Dt);           // Dt는 초, 0.05를 넘지 않게 자른다

	// 화면
	bool PanelOpen() const { return bPanel; }
	const Str& Title() const { return PanelTitle; }
	const Str& Text() const { return PanelText; }
	const std::vector<Choice>& Choices() const { return Buttons; }
	Str Status() const;
	Str Focus() const;
	bool Alarmed() const { return Alarm != 0; }
	bool IsHidden() const { return !Hidden.empty(); }
	bool IsNight() const { return Night; }
	bool IsUnlocked() const { return Unlocked; }
	bool IsEnding() const { return Ending; }
	int LevelIndex() const { return Level; }

	// 무대. BuildId가 바뀌면 무대를 다시 그린다
	int BuildId = 0;
	int PanelId = 0;
	std::deque<Part> Parts;
	std::vector<Light> Lights;
	std::vector<Sign> Signs;
	std::vector<Target> Targets;
	std::vector<Solid> Solids;
	int Guard = -1, Near = -1;
	int WaterPart = -1, GatePart = -1;   // 움직이는 조각. Parts의 Y가 매 프레임 바뀐다
	double GlowCandela = 7;

	double PX = 0, PY = 1.55, PZ = 7, Yaw = 0, Pitch = -.07;
	double AnimTime(const Str& Key) const;
	bool Talking(const Str& Key) const;              // 말하는 중 (화면의 손짓용)
	double Serving() const { return ServeTime > 0 && !bPanel ? 1 - ServeTime / 1.3 : 0; }   // 단이 찻잔을 주고받는 0~1

	// 손에 든 찻잔
	bool CupVisible = false, CupHeld = false;
	double Carry[3] = {0, 0, 0}, Cup[3] = {0, 0, 0}, CupPitch = 0;
	std::vector<Puff> Steam;

	std::vector<Tone> Tones;             // 이번 프레임에 울릴 소리. 엔진이 가져가고 비운다
	std::function<double()> Random;

	// 시험용
	SaveData Snapshot() const;
	double ExposedLeft() const { return Exposed; }
	double ChaseLeft() const { return Chase; }
	double DaySeconds() const { return DayClock; }
	bool HasNote(const char* Key) const;
	bool Blocked(double X, double Z, double Pad = .24, double Height = 0) const;
	bool Route(Point From, double X, double Z, double Pad, Point& Out);
	void Teleport(double X, double Z, double InYaw) { PX = X; PZ = Z; Yaw = InYaw; Pitch = -.12; }
	void SetDay(double Seconds) { DayClock = Seconds; }

	static const Profile& ProfileOf(Difficulty D);
	const Profile& Rules() const { return ProfileOf(Mode); }
	Difficulty Mode = Difficulty::Normal;   // 기본 보통
	void StartNew(Difficulty D);             // 첫 화면에서 고른 난이도로 시작하고 기록을 지운다
	bool SetDifficulty(Difficulty D);        // 낮추기만 허용. 성공하면 true

	const Effects& Fx() const { return Horror; }
	double Roll() const { return Tilt; }     // 화면 기울기 (추격 중 흔들림)
	Point Lean(const Str& Key) const;        // 밤에 인물 몸 전체가 기우는 각도 (X 앞뒤, Z 옆)
	Point ClueAt() const;                    // 쉬움의 가까운 단서나 힌트로 찾는 단서를 밝힐 자리. X·Z가 화면 비율(0~1), 없으면 X가 -1
	double ClueAspect = 16. / 9;             // 화면 가로/세로. 엔진이 알려 준다
	bool ClueNear() const;                   // 밝힐 단서를 지금 조준하고 있다

	static double BodyRadius(const Str& Key);
	static const char* Place(int Index);

private:
	Store& Disk;
	std::map<Str, bool> Keys;
	int Level = 0;
	bool Night = false, Booted = false, Ending = false, Over = false, OverShown = false, Unlocked = false, bDrag = false;
	Str Hidden;
	double Alarm = 0, Grace = 0, Clock = 0, ServeTime = 0, Exposed = 0, DayClock = 0;
	double Beat = 0, Drop = 0, Exchange = 0, StepLen = 0, Chase = 0;
	int Dir = 1, Tea = 0, Oil = 3, SeenOil = 3;
	double Handoff[3] = {0, 0, 0};
	bool CupOnCarry = false;
	std::vector<std::pair<Str, Str>> Notes;

	bool bPanel = false;
	Str PanelTitle, PanelText;
	std::vector<Choice> Buttons;

	struct Net { std::vector<Point> P; std::map<int, bool> C; };
	std::map<double, Net> Nets;

	Effects Horror;
	double Tilt = 0;

	int HintsLeft = 3;       // 보통·어려움에서 한 판에 쓰는 힌트. 쉬움은 문답 힌트가 무제한
	int HintSeen[3] = {0, 0, 0};
	double HintTime = 0;     // 이 시간 동안 멀거나 벽 너머여도 다음 단서를 가리킨다
	void UseHint();
	Str EasyTarget() const;
	int ClueIndex() const;
	void TitlePanel();
	void ChooseDifficulty();
	void PauseMenu();
	void DowngradeMenu();
	void EffectMenu();
	void ShowQuiz(const Str& Id, const Str& Question, const std::vector<Str>& Options, int Correct, const std::function<void()>& Success, int Hint);
	void Reset();
	void Boot();
	void Sound(double Freq, double Seconds = .6);
	void SoundAt(double X, double Z, double Freq, double Volume, double Seconds);
	void Close();
	void Panel(const Str& InTitle, const Str& Msg);
	void Panel(const Str& InTitle, const Str& Msg, std::vector<Choice> InChoices);
	void Save();
	void ClearSave();
	void Restore(const SaveData& D);
	void Act(const Str& Id);
	Str Take(const Str& Id, const Str& Msg);
	void SetNote(const Str& Key, const Str& Msg);
	void Quiz(const Str& Id, const Str& Question, const std::vector<Str>& Options, int Correct, std::function<void()> Success);
	void Go();
	void Rhythm(const Str& Pattern);
	Str Objective() const;

	double Dist(double X, double Z) const;
	bool Visible(double X, double Z, double Stop = .05) const;
	bool Corridor(double X, double Z, double A, double B, double Pad = .18) const;
	bool Link(Net& E, int I, int J, double Pad);
	bool Patrol(Target& G, double Dt, bool Moving, bool Crouch, bool Run);
	void SyncExpose();
	void EndExpose();
	void Exposure(double Dt);
	int Slot() const;
	bool Held(const Target& T) const;
	bool StandAt(double X, double Z, double Pad, Point& Out) const;
	bool DaySpot(Target& T, Point& Out);
	void Routine(Target& T, double Dt);
	void Atmosphere(double Dt);
	void MoveTea(double Dt);
	void Update(double Dt);
	double Acting(const Str& Key, bool Talk) const;

	// 맵 (InnCoreMap.cpp)
	void Build();
	Part& Mesh(double X, double Y, double Z, double W, double H, double D, const char* Color, Geo Shape = Geo::Cube);
	Part& Wall(double X, double Z, double W, double D, double H = 3.7, const char* Color = nullptr);
	void Lamp(double X, double Y, double Z);
	void Prop(const Str& Id, double X, double Z, const Str& Type = "book");
	void Npc(const Str& Id, const Str& Key, double X, double Z);
	void DressInn();
};
}
