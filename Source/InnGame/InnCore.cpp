#include "InnCore.h"
#include <algorithm>
#include <cmath>
#include <limits>
#include <set>

namespace inn
{
namespace
{
const double Pi = 3.14159265358979323846;
const double DayLength = 600;   // 여관의 낮 하루 = 실제 10분
const int PlaceCount = 6;
const char* const Places[PlaceCount] = {"천등여관", "마지막 나루", "목소리 장터", "수몰 마을", "종루", "귀환 수문"};
const char* const ModeNames[3] = {"쉬움", "보통", "어려움"};
const char* const Slots[3] = {"아침", "점심", "저녁"};

double Clamp(double V, double Lo, double Hi) { return V < Lo ? Lo : V > Hi ? Hi : V; }

// 낮 동안 오가는 두 지점
const double* Round(const Str& Key)
{
	static const double Mu[4] = {-6, -5, -4.45, -5}, Yeon[4] = {-2, 3, -1.45, 3}, Dan[4] = {5, 4, 6.36, 2}, Yun[4] = {0, -4, 0, 3.5};
	return Key == "Mu" ? Mu : Key == "Yeon" ? Yeon : Key == "Dan" ? Dan : Key == "Yun" ? Yun : nullptr;
}

// 아침·점심·저녁 자리
const Point* Plan(const Str& Key)
{
	static const Point Yeon[3] = {{-2, 3}, {-2, 3}, {-3, -2}}, Dan[3] = {{-4.38, -2.87}, {5, 4}, {5, 4}},
		Mu[3] = {{-6, -5}, {-3.8, -8}, {-6, -5}}, Yun[3] = {{0, -4}, {0, 0}, {0, 3.5}};
	return Key == "Mu" ? Mu : Key == "Yeon" ? Yeon : Key == "Dan" ? Dan : Key == "Yun" ? Yun : nullptr;
}

struct ActStyle { double Idle; bool Alert; double Talk; double Phase; };
ActStyle StyleOf(const Str& Key)
{
	if (Key == "Yeon") return {.9, true, 1, 0};
	if (Key == "Dan") return {1.2, true, 1.2, 1.3};
	if (Key == "Mu") return {.6, true, .7, 2.1};
	if (Key == "Yun") return {.8, false, .9, .7};
	if (Key == "Sori") return {1.1, false, 1.1, 2.9};
	return {1, false, 1, 1.8};
}
}

static int QuizRow(const Str& Id, const Str& Question) { return Id != "칠 호실" ? 2 : Question.rfind("해표", 0) == 0 ? 0 : 1; }

const char* Game::Place(int Index) { return Places[Index]; }

const Profile& Game::ProfileOf(Difficulty D)
{
	static const Profile Table[3] = {{5, 8, .75, 2.7, 1.8}, {3, 15, 1, 3.4, 2.6}, {2, 20, 1.2, 3.75, 3.3}};
	return Table[static_cast<int>(D)];
}

bool SaveData::Valid() const
{
	if (Diff < 0 || Diff > 2) return false;
	return Level >= 0 && Level < PlaceCount && Tea >= 0 && Tea <= 3 && Oil >= 0 && Oil <= Game::ProfileOf(static_cast<Difficulty>(Diff)).Oil
		&& Exposed >= 0;
}

Game::Game(Store& InStore) : Random([] { return .5; }), Disk(InStore)
{
	Boot();
}

void Game::Reset()
{
	Keys.clear();
	Level = 0;
	Night = Booted = Ending = Over = OverShown = Unlocked = bDrag = false;
	Hidden.clear();
	Alarm = Grace = Clock = ServeTime = Exposed = DayClock = Beat = Drop = Exchange = StepLen = Chase = 0;
	Dir = 1; Tea = 0; Oil = SeenOil = Rules().Oil;
	Notes.clear();
	CupVisible = CupHeld = CupOnCarry = false;
	GlowCandela = 7;
}

void Game::Boot()
{
	Mode = Difficulty::Normal;
	Tilt = HintTime = 0;
	HintsLeft = 3;
	std::fill(HintSeen, HintSeen + 3, 0);
	Disk.LoadEffects(Horror);
	Reset();
	Build();
	TitlePanel();
}

void Game::TitlePanel()
{
	SaveData D;
	const bool bSaved = Disk.Load(D) && D.Valid();
	const Str Msg = Str("눈을 뜨자 낯선 당번패가 손에 쥐어져 있었다.\n접수대에서 누군가 나를 부른다.\n\nWASD 이동　드래그 시점　E 조사　J 수첩")
		+ (bSaved ? Str("\n\n저장된 기록　") + Places[D.Level] + (D.Night ? " · 밤" : " · 낮") + " · " + ModeNames[D.Diff] : Str());
	if (bSaved)
		Panel("천등여관", Msg, {
			{"이어하기", [this, D] { Booted = true; Restore(D); Panel(Places[Level], "수첩을 펼치자 기억이 이어진다."); }},
			{"새로 시작", [this] { ChooseDifficulty(); }}});
	else
		Panel("천등여관", Msg, {{"눈을 뜬다", [this] { ChooseDifficulty(); }}});
}

void Game::ChooseDifficulty()
{
	Panel("난이도 선택", "쉬움: 여유로운 추리 · 등불 5개\n보통: 긴장감 있는 추리와 공포 · 등불 3개\n어려움: 강한 공포와 생존 · 등불 2개", {
		{"쉬움", [this] { StartNew(Difficulty::Easy); }},
		{"보통", [this] { StartNew(Difficulty::Normal); }},
		{"어려움", [this]
		{
			Panel("공포 연출 안내", "어려움에는 강한 심리적 공포, 기괴한 외형, 긴박한 추격과 유혈을 연상시키는 표현이 포함될 수 있습니다. 공포 효과음, 갑작스러운 연출, 화면 흔들림은 정지 메뉴에서 끌 수 있습니다.",
				{{"어려움으로 시작", [this] { StartNew(Difficulty::Hard); }}, {"뒤로", [this] { ChooseDifficulty(); }}});
		}},
		{"뒤로", [this] { TitlePanel(); }}});
}

void Game::PauseMenu()
{
	std::vector<Choice> List = {
		{"계속", [this] { Close(); }},
		{"처음부터", [this]
		{
			Panel("새로 시작", "현재 저장된 기록을 지우고 새 게임을 시작할까요?",
				{{"새로 시작", [this] { ClearSave(); Boot(); }}, {"취소", [this] { PauseMenu(); }}});
		}}};
	if (Mode != Difficulty::Easy) List.push_back({"난이도 낮추기", [this] { DowngradeMenu(); }});
	List.push_back({"공포 연출 설정", [this] { EffectMenu(); }});
	Panel("잠시 멈춤", Str("난이도 · ") + ModeNames[static_cast<int>(Mode)], std::move(List));
}

void Game::DowngradeMenu()
{
	std::vector<Choice> List;
	for (int I = 0; I < static_cast<int>(Mode); I++)
		List.push_back({ModeNames[I], [this, I] { SetDifficulty(static_cast<Difficulty>(I)); PauseMenu(); }});
	List.push_back({"뒤로", [this] { PauseMenu(); }});
	Panel("난이도 낮추기", "수첩과 현재 진행을 유지합니다. 이전에 소모한 등불은 복구되지 않으며 낮은 난이도의 추가 등불만 지급됩니다.", std::move(List));
}

void Game::EffectMenu()
{
	std::vector<Choice> List;
	const std::pair<const char*, bool Effects::*> Rows[3] = {{"공포 효과음", &Effects::Sfx}, {"갑작스러운 연출", &Effects::Sudden}, {"화면 흔들림", &Effects::Shake}};
	for (const auto& R : Rows)
	{
		bool Effects::* Field = R.second;
		List.push_back({Str(R.first) + (Horror.*Field ? " 켜짐" : " 꺼짐"), [this, Field] { Horror.*Field = !(Horror.*Field); Disk.SaveEffects(Horror); EffectMenu(); }});
	}
	List.push_back({"뒤로", [this] { PauseMenu(); }});
	Panel("공포 연출 설정", "선택한 난이도에서 허용되는 연출만 표시합니다. 필수 대사와 추리 단서는 그대로 유지됩니다.", std::move(List));
}

// ───────── 소리

void Game::Sound(double Freq, double Seconds) { Tones.push_back({Freq, .09, Seconds, 0, Freq}); }

void Game::SoundAt(double X, double Z, double Freq, double Volume, double Seconds)
{
	if (!Horror.Sfx) return;
	const double D = Dist(X, Z);
	const double Pan = Clamp(((X - PX) * std::cos(Yaw) - (Z - PZ) * std::sin(Yaw)) / (D > 0 ? D : 1), -1, 1);
	Tones.push_back({Freq, Volume / (1 + .15 * D * D), Seconds, Pan, Freq * .56});
}

// ───────── 창, 저장

void Game::Close() { bPanel = false; Save(); }

void Game::Panel(const Str& InTitle, const Str& Msg) { Panel(InTitle, Msg, {{"계속", [this] { Close(); }}}); }

void Game::Panel(const Str& InTitle, const Str& Msg, std::vector<Choice> InChoices)
{
	if (!Oil && !Ending) Over = true;
	SyncExpose();
	if (Ending || Over) ClearSave(); else Save();   // 창이 열릴 때도 저장해서 오답 뒤 껐다 켜도 등불이 돌아오지 않는다
	bDrag = false;
	Keys.clear();
	bPanel = true;
	++PanelId;
	PanelTitle = InTitle;
	PanelText = Msg;
	Buttons = std::move(InChoices);
}

void Game::Press(int Button)
{
	if (!bPanel || Button < 0 || Button >= static_cast<int>(Buttons.size())) return;
	const std::function<void()> Fn = Buttons[Button].Fn;   // Fn이 Buttons를 바꾸므로 복사해 둔다
	Sound(523, .18);
	Close();
	Fn();
}

SaveData Game::Snapshot() const
{
	SaveData D;
	D.Level = Level; D.Night = Night; D.Notes = Notes;
	D.Tea = Tea == 2 ? 1 : Tea;
	D.Oil = Oil; D.Unlocked = Unlocked; D.Diff = static_cast<int>(Mode); D.Hint = HintsLeft;
	std::copy(HintSeen, HintSeen + 3, D.HintSeen);
	D.Exposed = !Level && Exposed > 0 ? std::ceil(Exposed) : 0;
	return D;
}

void Game::Save()
{
	if (!Booted) return;
	if (Ending || Over) { Disk.Clear(); return; }
	Disk.Save(Snapshot());
}

void Game::ClearSave() { Disk.Clear(); }

void Game::StartNew(Difficulty D)
{
	Mode = D;
	HintsLeft = 3;
	std::fill(HintSeen, HintSeen + 3, 0);
	HintTime = 0;
	Oil = SeenOil = Rules().Oil;
	Booted = true;
	ClearSave();
	Save();
}

bool Game::SetDifficulty(Difficulty D)
{
	if (static_cast<int>(D) >= static_cast<int>(Mode)) return false;   // 올리기와 같은 값은 거절
	const int Gain = ProfileOf(D).Oil - Rules().Oil;                    // 새 최대치 - 옛 최대치
	Oil = SeenOil = std::max(1, std::min(ProfileOf(D).Oil, Oil + Gain)); // 이미 쓴 등불은 되살리지 않는다. 늘어난 등불이 오답 노출로 읽히지도 않는다
	Mode = D;
	Exposed = std::min(Exposed, Rules().Exposure);
	Save();
	return true;
}

void Game::Restore(const SaveData& D)
{
	Mode = static_cast<Difficulty>(D.Diff);
	HintsLeft = std::max(0, std::min(3, D.Hint));
	for (int I = 0; I < 3; I++) HintSeen[I] = D.HintSeen[I] > 0 && D.HintSeen[I] <= 2 ? D.HintSeen[I] : 0;
	HintTime = 0;
	Level = D.Level; Night = D.Night; Notes = D.Notes;
	Tea = D.Tea; Oil = SeenOil = D.Oil; Unlocked = D.Unlocked;
	ServeTime = 0;
	Hidden.clear();
	Build();
	Exposed = !Level ? Clamp(D.Exposed, 0, Rules().Exposure) : 0;
}

// ───────── 이야기

bool Game::HasNote(const char* Key) const
{
	for (const auto& N : Notes) if (N.first == Key) return true;
	return false;
}

void Game::SetNote(const Str& Key, const Str& Msg)
{
	for (auto& N : Notes) if (N.first == Key) { N.second = Msg; return; }
	Notes.push_back({Key, Msg});
}

Str Game::Take(const Str& Id, const Str& Msg) { SetNote(Id, Msg); return Msg; }

void Game::Quiz(const Str& Id, const Str& Question, const std::vector<Str>& Options, int Correct, std::function<void()> Success)
{
	ShowQuiz(Id, Question, Options, Correct, Success, Mode == Difficulty::Easy ? 0 : HintSeen[QuizRow(Id, Question)]);
}

void Game::ShowQuiz(const Str& Id, const Str& Question, const std::vector<Str>& Options, int Correct, const std::function<void()>& Success, int Hint)
{
	static const char* const Hints[3][2] = {
		{"수첩의 해표 두 조각을 확인하자.", "단에게 들은 증언과 봉인병에 남은 기록에서 공통되는 단서를 찾아보자."},
		{"두 찻잔, 봉인지, 증언을 차례로 비교해 보자.", "각 단서가 어떤 종이 울린 시점의 상태를 보여 주는지 생각해 보자."},
		{"장부에 적힌 운송 기록을 다시 읽어 보자.", "장부의 인도처와 골목패에 쓰인 글자를 비교해 보자."}};
	const int Row = QuizRow(Id, Question);
	std::vector<Choice> List;
	for (int I = 0; I < static_cast<int>(Options.size()); I++)
		List.push_back({Options[I], [this, I, Correct, Success]
		{
			if (I == Correct) { Success(); return; }
			Oil = std::max(0, Oil - 1);
			Panel("…", "대답이 없다. 등잔의 심지가 짧아졌다.");
		}});
	const bool bFree = Mode == Difficulty::Easy;
	if (Hint < 2 && (bFree || HintsLeft > 0))
		List.push_back({Str(Hint ? "힌트 한 단계 더" : "수첩 힌트") + (bFree ? Str() : " · 남은 " + std::to_string(HintsLeft)), [=, this_ = this] { if (!bFree) { this_->HintsLeft--; this_->HintSeen[Row] = Hint + 1; this_->Save(); } this_->ShowQuiz(Id, Question, Options, Correct, Success, Hint + 1); }});
	List.push_back({"물러서기", [this] { Close(); }});
	Panel(Id, Question + (Hint ? "\n\n힌트 " + std::to_string(Hint) + " · " + Hints[Row][Hint - 1] : Str()), std::move(List));
}

void Game::Act(const Str& Id)
{
	auto Has = [this](const char* K) { return HasNote(K); };
	Str Msg = "아무 일도 일어나지 않는다.";
	if (Id == "연")
	{
		if (Night) Msg = "“명부에 없는 이름은 새벽을 못 봐.”";
		else if (Has("두 찻잔") && Has("봉인지"))
		{
			SetNote("연과 단", "연은 봉인지가 두 겹이었다고 했다. 단이 지킨 곳은 복도 문뿐이다.");
			Msg = "연　“두 잔이 다 식은 걸 내가 봤는데…. 단 님, 뒷문도 보셨어요?”\n단　“난 여기 앉아 있었어. 복도 쪽 문만 봤지.”\n연　“어쩐지 봉인지 끝이 두 겹이더라.”";
		}
		else if (Has("단")) Msg = Take(Id, "“빈 잔도 다 거뒀니? 칠 호실 빗장을 풀어 두마.”");
		else Msg = Take(Id, "“그 당번패… 새로 온 일손이구나. 주방의 무가 내준 차를 꽃비 손님께 전해 드려.”");
		if (Has("단") && !Unlocked) { Unlocked = true; Build(); }
	}
	else if (Id == "찻상")
	{
		if (Tea == 1 || Tea == 2)
		{
			Tea = 3 - Tea;
			Sound(745, .32);
			Msg = Tea == 2 ? "찻잔을 두 손으로 받쳤다. 따뜻한 김이 오른다." : "찻잔을 다시 상 위에 내려놓았다.";
		}
		else Msg = Tea == 3 ? "잔 받침에 둥근 자국이 남아 있다." : "비어 있는 찻상이다.";
	}
	else if (Id == "무")
	{
		if (Has("연") && !Tea) Tea = 1;
		if (Tea == 3) Msg = Night ? "장작불이 꺼졌다." : "“꽃비 손님이 찻잔을 다 비우셨군.”";
		else if (Night) Msg = "찬물만 끓고 있다.";
		else if (Has("연")) Msg = Take(Id, "“화덕 옆 찻상에 차를 뒀어. 단에게 전해. 첫 종이 울릴 때 칠 호실에 한 주전자를 들였지. 한 번에 두 잔을 따랐어.”");
		else Msg = "“일손은 접수처에서 받아.”";
	}
	else if (Id == "단")
	{
		if (Night) Msg = "단의 손가락 사이에서 꽃잎이 검게 물든다.";
		else if (Has("연과 단")) Msg = "“문은 열리지 않았어. 하지만 물소리가 잠시 멎었지.”";
		else if (Tea == 3) Msg = "“국화 향이 아직 남아 있네요.”";
		else if (Tea == 2)
		{
			Tea = 3;
			ServeTime = 1.3;
			Msg = Take(Id, "“고마워요. 두 번째 종 이후론 아무도 들어가지 않았어요.”\n꽃잎 아래 찢긴 해표 반쪽. 04…  동행 두 명.");
		}
		else Msg = "“차가 늦네요.”";
	}
	else if (Id == "윤") Msg = Night ? "“거기 누구냐.”" : "“해가 지면 열쇠 없는 방은 아무도 지켜주지 않아.”";
	else if (Id == "칠 호실")
	{
		if (!Unlocked) Msg = "빗장이 걸려 있다.";
		else if (Night) Msg = "빈 방에 이슬이 맺혔다.";
		else if (!(Has("두 찻잔") && Has("봉인병") && Has("봉인지"))) Msg = "문 안쪽에 긁힌 자국이 있다.";
		else
		{
			Quiz(Id, "해표 042에 등록된 일행은?", {"한 명", "두 명", "세 명"}, 1, [this, Id]
			{
				Quiz(Id, "둘째 종 뒤의 방문을 부정한 증언과 어긋나는 것은?", {"해표의 인원", "찻잔의 온도와 봉인 시각", "주전자의 개수"}, 1, [this, Id]
				{
					Take(Id, "둘째 종 뒤 누군가 잔을 다시 채웠다. 042의 두 사람 중 한 사람의 기억이 봉인됐다.");
					Night = true;
					Grace = 6;
					Build();
					Panel("황혼", "숙소 명부에 내 이름이 없다.\n윤의 등불이 복도 끝에서 돌아선다.");
				});
			});
			return;
		}
	}
	else if (Id == "두 찻잔") Msg = Take(Id, "셋째 종. 불씨도 볕도 닿지 않는 방. 같은 크기의 잔. 왼쪽은 차갑다. 오른쪽 잔 안에는 말라붙은 차 자국 위로 새 찻잎이 떠 있다. 아직 따뜻하다.");
	else if (Id == "봉인병") Msg = Take(Id, "병 속 해표 …2. 왼쪽 찢긴 섬유가 단의 해표와 맞는다. 봉인된 기억 한 사람분.");
	else if (Id == "봉인지") Msg = Take(Id, "둘째 종 검문 시 인원 없음. 찻잔 두 점 모두 냉각 확인. 셋째 종에 기억 한 건 입고.");
	else if (Id == "물독") Msg = Night ? Take(Id, "달빛에 드러난 문구. 계약이 없는 자에게는 방이 없다.\n“언니, 나 수영 못 하잖아.”\n소리. 내 동생의 이름이다.") : Str("독 안에서 물 떨어지는 소리가 난다.");
	else if (Id == "병풍" || Id == "빨래 바구니")
	{
		Hidden = Hidden.empty() ? Id : Str();
		Msg = Hidden.empty() ? "그늘에서 나왔다." : "숨을 죽인다. E로 나오기.";
	}
	else if (Id == "깨진 병") Msg = Take(Id, "“언니, 여기야…” 파편마다 같은 숨소리가 난다. 바닥에는 세 줄의 바퀴 자국.");
	else if (Id == "매표소") Msg = Take(Id, "042 승객 한 명, 하선 미확인. 화물은 세 바퀴 수레로 인계.");
	else if (Id == "거래 장부") Msg = Take(Id, "삼륜차 화물 042. 받은 값은 목소리 하나, 내준 것은 두 사람이 탈 귀환표. 인도처는 버드나무 골목.");
	else if (Id == "소리병") { Msg = "“언니, 여기야…”\n나루의 유리 조각과 똑같은 숨소리다."; Sound(311); }
	else if (Id == "골목패")
	{
		Quiz(Id, "어디로 갈까?", {"버드나무", "매화", "비파"}, 0, [this]
		{
			if (HasNote("거래 장부")) Go();
			else Panel("골목", "통행 기록이 없다.");
		});
		return;
	}
	else if (Id == "기둥의 흠집") Msg = Take(Id, "키보다 높은 곳에 새겨진 자매의 초승달. 손끝이 기억한다. 톡, 톡, 토옥.");
	else if (Id == "조수종")
	{
		Night = !Night;
		Build();
		Sound(440);
		Msg = Night ? "물이 차오른다. 지붕 사이로 종루의 불빛이 보인다." : "돌계단에서 물이 빠져나간다.";
	}
	else if (Id == "소리")
	{
		if (Level != 5) { Rhythm(""); return; }
		Msg = Take(Id, "소리가 높은 쪽 손잡이를 당겨 붙잡았다.");
		Sound(660);
	}
	else if (Id == "서쪽 손잡이")
	{
		if (Has("소리")) { Msg = Take(Id, "두 쇠사슬이 함께 팽팽해졌다. 수문이 열린다."); Sound(196); }
		else Msg = "놓으면 다시 내려온다.";
	}
	else if (Id == "귀환선")
	{
		if (Has("서쪽 손잡이"))
		{
			Panel("042　·　두 사람", "찢긴 해표의 양쪽을 포개니 배에 오르는 발판이 펼쳐진다.", {
				{"소리의 손을 잡는다", [this]
				{
					Ending = true;
					Panel("소리야", "배가 안개를 벗어난다. 내 손을 잡은 동생이 두 번 짧게, 한 번 길게 손을 두드린다.\n두 사람의 이름이 여관 명부에서 지워졌다.",
						{{"다시 시작", [this] { Boot(); }}});
				}},
				{"잠시 기다린다", [this] { Close(); }}});
			return;
		}
		Msg = Has("소리") ? "소리가 반대편 쇠사슬을 붙잡고 있다. 서쪽 손잡이가 아직 내려와 있다." : "발판이 물에 잠겼다. 소리와 함께 수문을 열 방법을 찾아야 한다.";
	}
	else
	{
		const bool Open[5] = {Has("물독"), Has("깨진 병") && Has("매표소"), false, Night && Has("기둥의 흠집"), Has("손장단")};
		if (Level < 5 && Open[Level]) { Go(); return; }
		Msg = "길이 닫혀 있다.";
	}
	Panel(Id, Msg);
}

void Game::Go()
{
	Level++;
	Night = Level != 3;
	Hidden.clear();
	Build();
	Panel(Places[Level], "물길을 따라 등불이 하나씩 켜진다.");
}

void Game::Rhythm(const Str& Pattern)
{
	if (Pattern.size() == 3)
	{
		if (Pattern == "SSL")
		{
			SetNote("손장단", "소리가 내 손을 잡았다.");
			Panel("소리", "목소리 대신 익숙한 장단이 돌아온다. 소리가 수문 쪽을 가리킨다.");
		}
		else Panel("침묵", "소리가 고개를 젓는다.");
		return;
	}
	Str Beats;
	for (char C : Pattern) Beats += C == 'S' ? "톡  " : "토옥  ";
	Panel("말 없는 아이", (Beats.empty() ? Str("손바닥을 내민다.") : Beats) + (Mode == Difficulty::Easy ? "\n수첩에서 기둥의 흠집을 다시 확인해 보자." : ""), {
		{"짧게", [this, Pattern] { Sound(750, .13); Rhythm(Pattern + "S"); }},
		{"길게", [this, Pattern] { Sound(480); Rhythm(Pattern + "L"); }},
		{"그만", [this] { Close(); }}});
}

Str Game::Objective() const
{
	auto Has = [this](const char* K) { return HasNote(K); };
	if (!Level)
	{
		if (Night) return Has("물독") ? "윤을 피해 주방 물길로 나가자." : "달빛이 닿은 물독을 조사하자.";
		if (!Has("연")) return "접수대의 연에게 당번 일을 묻자.";
		if (!Tea) return "주방에서 무를 만나자.";
		if (Tea == 1) return "화덕 옆 찻상에서 국화차를 들자.";
		if (Tea == 2) return "꽃비 손님 단에게 차를 건네자.";
		if (!Unlocked) return "연에게 돌아가 칠 호실의 빗장을 열자.";
		Str Missing;
		for (const char* K : {"두 찻잔", "봉인병", "봉인지"}) if (!Has(K)) Missing += (Missing.empty() ? "" : " · ") + Str(K);
		return Missing.empty() ? Str("칠 호실 문에서 증언과 기록을 대조하자.") : "칠 호실에서 더 살펴볼 것　" + Missing;
	}
	if (Level == 1) return !Has("깨진 병") ? "나루의 깨진 병을 살펴보자." : !Has("매표소") ? "매표소에서 하선 기록을 찾자." : "수레길을 따라가자.";
	if (Level == 2) return Has("거래 장부") ? "장부의 인도처와 골목패를 대조하자." : "거래 장부에서 042를 찾자.";
	if (Level == 3) return !Has("기둥의 흠집") ? "기둥에 남은 흠집을 살펴보자." : Night ? "불빛을 따라 종루로 가자." : "조수종을 울려 보자.";
	if (Level == 4) return Has("손장단") ? "소리와 수문으로 가자." : "기둥에서 떠올린 장단을 소리에게 들려주자.";
	return !Has("소리") ? "소리와 함께 수문을 살펴보자." : !Has("서쪽 손잡이") ? "서쪽 손잡이를 당기자." : "귀환선에서 소리의 손을 잡자.";
}

// ───────── 쉬움의 단서 강조, 밤의 몸 기울기

Str Game::EasyTarget() const
{
	auto Has = [this](const char* K) { return HasNote(K); };
	if (!Level)
	{
		if (Night) return Has("물독") ? "주방 물길" : "물독";
		if (!Has("연")) return "연";
		if (!Tea) return "무";
		if (Tea == 1) return "찻상";
		if (Tea == 2) return "단";
		if (!Unlocked) return "연";
		for (const char* K : {"두 찻잔", "봉인병", "봉인지"}) if (!Has(K)) return K;
		return "칠 호실";
	}
	if (Level == 1) return !Has("깨진 병") ? "깨진 병" : !Has("매표소") ? "매표소" : "수레길";
	if (Level == 2) return Has("거래 장부") ? "골목패" : "거래 장부";
	if (Level == 3) return !Has("기둥의 흠집") ? "기둥의 흠집" : Night ? "종루" : "조수종";
	if (Level == 4) return Has("손장단") ? "수문" : "소리";
	return !Has("소리") ? "소리" : !Has("서쪽 손잡이") ? "서쪽 손잡이" : "귀환선";
}

void Game::UseHint()
{
	HintsLeft--;
	HintTime = 45;
	Save();
	Panel("힌트", "◇ 표시가 다음에 살펴볼 곳을 45초 동안 가리킨다.\n\n살펴볼 것　" + EasyTarget() + "\n\n남은 힌트 " + std::to_string(HintsLeft));
}

int Game::ClueIndex() const
{
	const bool bHinted = HintTime > 0;
	if ((Mode != Difficulty::Easy && !bHinted) || !Hidden.empty()) return -1;
	const Str Id = EasyTarget();
	for (int I = 0; I < static_cast<int>(Targets.size()); I++)
		if (Targets[I].Id == Id) return !bHinted && (Dist(Targets[I].X, Targets[I].Z) > 5.5 || !Visible(Targets[I].X, Targets[I].Z, Targets[I].Npc() ? .1 : .72)) ? -1 : I;
	return -1;
}

bool Game::ClueNear() const { return Near >= 0 && ClueIndex() == Near; }

Point Game::ClueAt() const
{
	const int I = ClueIndex();
	if (I < 0 || I == Near) return {-1, -1};
	const Target& T = Targets[I];
	const double Dx = T.X - PX, Dy = (T.Npc() ? 1.85 : 1.2) - PY, Dz = T.Z - PZ;
	const double Side = Dx * std::cos(Yaw) - Dz * std::sin(Yaw), Flat = -Dx * std::sin(Yaw) - Dz * std::cos(Yaw);
	const double Front = Flat * std::cos(Pitch) + Dy * std::sin(Pitch), Up = Dy * std::cos(Pitch) - Flat * std::sin(Pitch);
	const double X = Side * std::cos(Tilt) + Up * std::sin(Tilt), Y = Up * std::cos(Tilt) - Side * std::sin(Tilt);   // 화면이 흔들릴 때도 단서 위에 있게
	if (Front <= .035) return {-1, -1};
	const double Half = std::tan(34 * Pi / 180), U = X / (Front * Half * ClueAspect), V = Y / (Front * Half);
	if (std::fabs(U) > .93 || std::fabs(V) > .9) return {-1, -1};
	return {U * .5 + .5, .5 - V * .5};
}

Point Game::Lean(const Str& Key) const
{
	if (!Night || Key == "Sori" || Mode == Difficulty::Easy) return {};
	const bool bHard = Mode == Difficulty::Hard, bChase = Alarm > 0 && Guard >= 0 && Targets[Guard].Key == Key;
	return {bHard && bChase ? -.085 : 0, (bHard ? .045 : .014) * std::sin(StyleOf(Key).Phase + Clock * (bChase ? 2.2 : .8))};
}

// ───────── 길찾기

double Game::Dist(double X, double Z) const { return std::hypot(PX - X, PZ - Z); }

bool Game::Blocked(double X, double Z, double Pad, double Height) const
{
	if (std::fabs(X) > 7.9 || std::fabs(Z) > 8.5) return true;
	for (const Solid& S : Solids)
		if (S.H >= Height && std::fabs(X - S.X) < S.W + Pad && std::fabs(Z - S.Z) < S.D + Pad) return true;
	return false;
}

bool Game::Visible(double X, double Z, double Stop) const
{
	const double N = Dist(X, Z);
	for (double I = .1; I < N - Stop; I += .08)
		if (Blocked(PX + (X - PX) * I / N, PZ + (Z - PZ) * I / N, 0, std::min(PY, 1.23))) return false;
	return true;
}

bool Game::Corridor(double X, double Z, double A, double B, double Pad) const
{
	const int N = static_cast<int>(std::ceil(std::hypot(X - A, Z - B) / .09));
	for (int J = 1; J <= N; J++) if (Blocked(X + (A - X) * J / N, Z + (B - Z) * J / N, Pad)) return false;
	return true;
}

bool Game::Link(Net& E, int I, int J, double Pad)
{
	const int K = I * static_cast<int>(E.P.size()) + J;
	const auto It = E.C.find(K);
	if (It != E.C.end()) return It->second;
	return E.C[K] = Corridor(E.P[I].X, E.P[I].Z, E.P[J].X, E.P[J].Z, Pad);
}

// 가구 모서리를 잇는 최단 길. 곧장 갈 수 있으면 목적지를 그대로 돌려준다.
bool Game::Route(Point From, double X, double Z, double Pad, Point& Out)
{
	if (Corridor(From.X, From.Z, X, Z, Pad)) { Out = {X, Z}; return true; }
	auto It = Nets.find(Pad);
	if (It == Nets.end())
	{
		It = Nets.emplace(Pad, Net()).first;
		for (const Solid& S : Solids) for (int I : {-1, 1}) for (int J : {-1, 1})
		{
			const double U = S.X + I * (S.W + Pad + .11), V = S.Z + J * (S.D + Pad + .11);
			if (!Blocked(U, V, Pad + .02)) It->second.P.push_back({U, V});
		}
	}
	Net& E = It->second;
	std::vector<Point> Pts{From, {X, Z}};
	Pts.insert(Pts.end(), E.P.begin(), E.P.end());
	const double Inf = std::numeric_limits<double>::infinity();
	std::vector<double> Cost(Pts.size(), Inf);
	std::vector<int> Prev(Pts.size(), 0);
	std::vector<bool> Done(Pts.size(), false);
	Cost[0] = 0;
	for (;;)
	{
		int K = -1;
		double Min = Inf;
		for (int I = 0; I < static_cast<int>(Pts.size()); I++) if (!Done[I] && Cost[I] < Min) { Min = Cost[I]; K = I; }
		if (K < 0) return false;
		if (K == 1)
		{
			while (Prev[K] != 0) K = Prev[K];
			Out = Pts[K];
			return true;
		}
		Done[K] = true;
		const Point A = Pts[K];
		for (int J = 1; J < static_cast<int>(Pts.size()); J++)
		{
			if (Done[J]) continue;
			const Point B = Pts[J];
			const double C = Min + std::hypot(B.X - A.X, B.Z - A.Z);
			if (C < Cost[J] && (K > 1 && J > 1 ? Link(E, K - 2, J - 2, Pad) : Corridor(A.X, A.Z, B.X, B.Z, Pad))) { Cost[J] = C; Prev[J] = K; }
		}
	}
}

// ───────── 윤의 순찰과 추격

bool Game::Patrol(Target& G, double Dt, bool Moving, bool Crouch, bool Run)
{
	const double D = Dist(G.X, G.Z);
	const bool Los = Visible(G.X, G.Z);
	const double Facing = (PX - G.X) * std::sin(G.Heading) + (PZ - G.Z) * std::cos(G.Heading);
	const Profile& Rule = Rules();
	const double Reach = Rule.Sense;
	const bool Sense = Hidden.empty() && Grace <= 0 && Los
		&& ((D < (Crouch ? 3 : 6.4) * Reach && (Facing > D * .47 || D < 1.1)) || (Moving && D < (Run ? 6 : Crouch ? .5 : 2.25) * Reach));
	if (Sense) { G.HasLast = true; G.Last = {PX, PZ}; Chase = Rule.LastSight; }
	else Chase = !Hidden.empty() ? 0 : std::max(0., Chase - Dt);
	if (Chase <= 0)
	{
		G.HasLast = false;
		if (std::hypot(G.X, G.Z - Dir * 6.6) < .22) Dir *= -1;
	}
	const double Now = Chase > 0 ? 1 : 0;
	if (Alarm != Now)
	{
		Alarm = Now;
		if (Alarm > 0 && Horror.Sfx) Sound(147, .88);
		if (Alarm > 0 && Horror.Sfx && Horror.Sudden && Mode == Difficulty::Hard) Sound(82, .44);
		G.HasNext = false;
	}
	const Point Dest = G.HasLast ? G.Last : Point{0, Dir * 6.6};
	G.Cool -= Dt;
	if (!G.HasNext || G.Cool <= 0 || std::hypot(G.Next.X - G.X, G.Next.Z - G.Z) < .06)
	{
		G.HasNext = Route({G.X, G.Z}, Dest.X, Dest.Z, .18, G.Next);
		G.Cool = .2;
		if (!G.HasNext) { Chase = 0; Dir = G.Z > 0 ? -1 : 1; return false; }
	}
	const double Dx = G.Next.X - G.X, Dz = G.Next.Z - G.Z, Len = std::hypot(Dx, Dz);
	if (Len > .001)
	{
		G.Heading = std::atan2(Dx, Dz);
		const double K = std::min(1., Dt * (Chase > 0 ? Rule.Speed : 1.45) / Len);
		G.X += Dx * K;
		G.Z += Dz * K;
	}
	G.Rot = G.Heading;
	return Chase > 0 && D < .9 && Los && Hidden.empty() && Corridor(G.X, G.Z, PX, PZ);
}

// 오답으로 등불이 줄면 여관에서는 정체가 드러나 윤이 15초 동안 내 위치를 알고 쫓는다. 숨으면 풀린다.
void Game::SyncExpose()
{
	if (Oil < SeenOil && !Level && Guard >= 0) Exposed = Rules().Exposure;
	SeenOil = Oil;
}

void Game::EndExpose()
{
	Exposed = 0;
	if (!Night)
	{
		Chase = Alarm = 0;
		if (Guard >= 0)
		{
			Target& G = Targets[Guard];
			G.HasLast = G.HasNext = false;
			G.Cool = 0;
			G.Walk = false;
		}
	}
	Save();
}

void Game::Exposure(double Dt)
{
	SyncExpose();
	if (Exposed > 0)
	{
		Exposed = !Hidden.empty() || Level ? 0 : Exposed - Dt;
		if (Exposed > 0 && Guard >= 0)
		{
			Targets[Guard].HasLast = true;
			Targets[Guard].Last = {PX, PZ};
			Chase = std::max(Chase, .5);
		}
		else EndExpose();
	}
	if (Over && !OverShown)
	{
		OverShown = true;
		Panel("마지막 등불", "마지막 심지가 타들어 갔다. 여관 문이 닫히고, 나는 물안개 밖으로 밀려났다.",
			{{"처음부터", [this] { ClearSave(); Boot(); }}});
	}
}

// ───────── 하루 일과

int Game::Slot() const { return static_cast<int>(std::floor(DayClock / (DayLength / 3))) % 3; }

// 이야기에 필요한 동안에는 정해진 자리를 떠나지 않는다
bool Game::Held(const Target& T) const
{
	if (T.Key == "Mu") return !Tea;
	if (T.Key == "Yeon" || T.Key == "Dan") return !HasNote("연과 단");
	return false;
}

bool Game::StandAt(double X, double Z, double Pad, Point& Out) const
{
	if (!Blocked(X, Z, Pad)) { Out = {X, Z}; return true; }
	const double C = std::atan2(-X, -Z);
	for (double R = .4; R <= 1.6; R += .2) for (int I = 0; I < 16; I++)
	{
		const double A = C + (I % 2 ? 1 : -1) * ((I + 1) / 2) * Pi / 8, U = X + R * std::sin(A), V = Z + R * std::cos(A);
		if (!Blocked(U, V, Pad)) { Out = {U, V}; return true; }
	}
	return false;
}

// 옷과 소매까지 포함한 인물의 가로 반지름(m). Tests/unreal-core/measure-body.mjs로 모델에서 잰 값
double Game::BodyRadius(const Str& Key)
{
	if (Key == "Yeon") return .301;   // BODY Yeon .301
	if (Key == "Dan") return .307;    // BODY Dan .307
	if (Key == "Mu") return .431;     // BODY Mu .431
	if (Key == "Yun") return .349;    // BODY Yun .349
	return .3;                        // BODY Sori .3
}

bool Game::DaySpot(Target& T, Point& Out)
{
	if (Level || Night || Held(T)) return false;
	const Point* P = Plan(T.Key);
	if (!P) return false;
	const int S = Slot();
	T.Rad = BodyRadius(T.Key);
	const Str K = T.Key + std::to_string(S);
	auto It = T.Spots.find(K);
	if (It == T.Spots.end())
	{
		Point Q;
		const bool bFound = StandAt(P[S].X, P[S].Z, T.Rad + .04, Q) || StandAt(P[S].X, P[S].Z, .3, Q);
		It = T.Spots.emplace(K, std::make_pair(bFound, Q)).first;
	}
	Out = It->second.second;
	return It->second.first;
}

void Game::Routine(Target& T, double Dt)
{
	const double* Path = Round(T.Key);
	if (Guard >= 0 && &T == &Targets[Guard] && Exposed > 0 && !Level && !Night) { T.Walk = true; return; }   // 낮 추격 중에는 Patrol이 옮긴다
	if (!Path || Level || Night || !Hidden.empty()) return;
	T.Walk = false;
	if (Dist(T.X, T.Z) < 2.6 || Exchange > 0 || ServeTime > 0) return;
	Point Spot;
	if (DaySpot(T, Spot))
	{
		if (std::hypot(Spot.X - T.X, Spot.Z - T.Z) < .06) return;
		if (!T.HasNext || std::hypot(T.Next.X - T.X, T.Next.Z - T.Z) < .06 || (T.Cool -= Dt) <= 0)
		{
			T.HasNext = Route({T.X, T.Z}, Spot.X, Spot.Z, T.Rad + .02, T.Next) || Route({T.X, T.Z}, Spot.X, Spot.Z, .18, T.Next);
			T.Cool = .5;
		}
		if (!T.HasNext) return;
		const double Ex = T.Next.X - T.X, Ez = T.Next.Z - T.Z, F = std::min(1., .85 * Dt / std::hypot(Ex, Ez));
		const double X = T.X + Ex * F, Z = T.Z + Ez * F;
		if (Dist(X, Z) < .8) return;
		T.Walk = true;
		T.X = X; T.Z = Z;
		T.Rot = std::atan2(Ex, Ez);
		return;
	}
	const bool bBack = T.Back || (T.Key == "Dan" && Tea >= 1);
	const double Dx = (bBack ? Path[0] : Path[2]) - T.X, Dz = (bBack ? Path[1] : Path[3]) - T.Z, N = std::hypot(Dx, Dz);
	if (N < .04)
	{
		if ((T.Wait += Dt) > 3.5) { T.Wait = 0; T.Back = !T.Back; }
		return;
	}
	const double K = std::min(1., .85 * Dt / N), X = T.X + Dx * K, Z = T.Z + Dz * K;
	if (Blocked(X, Z, .23) || Dist(X, Z) < .8) { T.Back = !T.Back; return; }
	T.Walk = true;
	T.X = X; T.Z = Z;
	T.Rot = std::atan2(Dx, Dz);
}

void Game::Atmosphere(double Dt)
{
	if (!Night || Level) return;
	const bool bEasy = Mode == Difficulty::Easy, bHard = Mode == Difficulty::Hard;
	if ((Beat -= Dt) <= 0)
	{
		Beat = Alarm > 0 ? (bEasy ? .42 : bHard ? .23 : .29) : .58;
		SoundAt(Targets[Guard].X, Targets[Guard].Z, Alarm > 0 ? 105 : 82, .32 * (bEasy ? .55 : bHard ? 1.25 : 1), .22);
	}
	if ((Drop -= Dt) <= 0)
	{
		Drop = 1.08 + Random() * 1.9;
		SoundAt(-6, -7, 850, .18 * (bEasy ? .45 : 1), .45);
		if (bHard && Horror.Sudden) SoundAt(5, -6, 54, .15, .75);
	}
	GlowCandela = (Alarm > 0 ? 12 : 6.5) + std::sin(Clock * 8) * .5 + std::cos(Clock * 13) * .29;
}

// ───────── 찻잔

void Game::MoveTea(double Dt)
{
	const double F = 1 - ServeTime / 1.3;
	CupHeld = Tea == 2 || (ServeTime > 0 && F < .42);
	if (CupHeld) CupOnCarry = true;
	else if (CupOnCarry)
	{
		// 손에서 떠나는 순간의 월드 위치
		const double Cp = std::cos(Pitch), Sp = std::sin(Pitch), Cy = std::cos(Yaw), Sy = std::sin(Yaw);
		const double Y1 = Carry[1] * Cp - Carry[2] * Sp, Z1 = Carry[1] * Sp + Carry[2] * Cp;
		Handoff[0] = PX + Carry[0] * Cy + Z1 * Sy;
		Handoff[1] = PY + Y1;
		Handoff[2] = PZ - Carry[0] * Sy + Z1 * Cy;
		CupOnCarry = false;
	}
	CupVisible = Level == 0 && Tea > 0 && Hidden.empty();
	Carry[0] = .07 * (1 - F);
	Carry[1] = -.239 + .07 * std::sin(F * Pi) + .005 * std::sin(Clock * 3);
	Carry[2] = -.454 - .29 * F;
	if (Tea == 2) { Carry[0] = .07; Carry[1] = -.239 + .005 * std::sin(Clock * 3); Carry[2] = -.454; }
	CupPitch = CupHeld ? -Pitch : 0;
	auto Put = [this](double X, double Y, double Z) { Cup[0] = X; Cup[1] = Y; Cup[2] = Z; };
	if (CupHeld) Put(0, 0, 0);
	else if (ServeTime > 0)
	{
		const double T = (F - .42) / .58, K = T * T * (3 - 2 * T);
		Put(Handoff[0] + (5 - Handoff[0]) * K, Handoff[1] + (.8 - Handoff[1]) * K + .095 * std::sin(Pi * T), Handoff[2] + (4.9 - Handoff[2]) * K);
	}
	else if (Tea == 1) Put(-4.38, .8, -2.87);
	else Put(5, .8, 4.9);
	Steam.resize(8);
	for (int I = 0; I < 8; I++)
	{
		const double T = std::fmod(Clock * .63 + I / 8., 1);
		Steam[I] = {.025 * std::sin(I + T * 6), .13 + T * .175, .021 * std::cos(I + T), .13 * (1 - T), .55 + T};
	}
	ServeTime = std::max(0., ServeTime - Dt);
}

// ───────── 한 프레임

void Game::Update(double Dt)
{
	if (!Level && !Night) DayClock = std::fmod(DayClock + Dt, DayLength);
	Exchange = std::max(0., Exchange - Dt);
	Clock += Dt;
	Grace -= Dt;
	auto Key = [this](const char* K) { const auto It = Keys.find(K); return It != Keys.end() && It->second; };
	Yaw += Dt * 1.9 * (Key("ArrowLeft") - Key("ArrowRight"));
	Pitch = Clamp(Pitch + Dt * (Key("ArrowUp") - Key("ArrowDown")), -1.35, 1.35);
	const bool Crouch = Key("ControlLeft") || Key("ControlRight"), Run = !Crouch && (Key("ShiftLeft") || Key("ShiftRight"));
	const double Speed = Crouch ? 1.1 : Run ? 4 : 2.7;
	double Ix = Key("KeyD") - Key("KeyA"), Iz = Key("KeyS") - Key("KeyW");
	const double Il = std::hypot(Ix, Iz);
	if (Il > 0) { Ix /= Il; Iz /= Il; }
	const double Vx = (Ix * std::cos(Yaw) + Iz * std::sin(Yaw)) * Dt * Speed, Vz = (-Ix * std::sin(Yaw) + Iz * std::cos(Yaw)) * Dt * Speed;
	const bool Moving = Hidden.empty() && Vx * Vx + Vz * Vz > 0;
	if (Moving)
	{
		auto Bumps = [this](double X, double Z)
		{
			for (const Target& T : Targets) if (T.Npc() && std::hypot(X - T.X, Z - T.Z) < .54) return true;
			return false;
		};
		if (!Blocked(PX + Vx, PZ) && !Bumps(PX + Vx, PZ)) PX += Vx;
		if (!Blocked(PX, PZ + Vz) && !Bumps(PX, PZ + Vz)) PZ += Vz;
		StepLen += Dt * Speed;
		if (StepLen > 1.25) { StepLen = 0; Sound(Crouch ? 55 : 85, .08); }
	}
	const double T10 = Dt * 10;
	PY = (1 - T10) * PY + T10 * (!Hidden.empty() ? .65 : Crouch ? .94 : 1.55);
	Tilt = Night && Alarm > 0 && Horror.Shake && Mode != Difficulty::Easy ? std::sin(Clock * 9) * (Mode == Difficulty::Hard ? .012 : .003) : 0;
	if (WaterPart >= 0) Parts[WaterPart].Y += std::sin(Clock * 2) * .0004 * Dt * 60;
	if (GatePart >= 0 && HasNote("서쪽 손잡이")) Parts[GatePart].Y = std::min(4., Parts[GatePart].Y + Dt * 2);
	Exposure(Dt);
	HintTime = std::max(0., HintTime - Dt);
	if (!Level && (Night || Exposed > 0) && Patrol(Targets[Guard], Dt, Moving, Crouch, Run))
	{
		Target& G = Targets[Guard];
		G.HasNext = G.HasLast = false;
		PX = 0; PY = 1.55; PZ = 7;
		G.X = 0; G.Z = -5;
		Grace = 5;
		Dir = -1;
		Chase = Alarm = 0;
		Exposed = 0;
		Oil = SeenOil = std::max(0, Oil - 1);
		Panel("현관", Str(Night ? "“밤에 나다니지 말랬지.”" : "“수상한 일손이군. 여기서 기다려.”") + "\n수첩은 그대로다.");
	}
	Near = -1;
	double Best = 9;
	for (int I = 0; I < static_cast<int>(Targets.size()); I++)
	{
		Target& T = Targets[I];
		if (T.Npc())
		{
			Routine(T, Dt);
			T.LabelOn = !Night && Dist(T.X, T.Z) < 3.8 && Visible(T.X, T.Z);
		}
		if (T.Id == "다탁") continue;
		const double D = Dist(T.X, T.Z);
		if (T.Walk && !Night) {}
		else if (!Night && Exchange > 0 && (T.Id == "연" || T.Id == "단")) T.Rot = T.Id == "연" ? 1.43 : -1.71;
		else if (T.Npc() && !(Night && I == Guard)) T.Rot = std::atan2(PX - T.X, PZ - T.Z);
		const double Dot = ((PX - T.X) * std::sin(Yaw) + (PZ - T.Z) * std::cos(Yaw)) / (D > 0 ? D : 1);
		if (!Hidden.empty() ? Hidden == T.Id : D < 2.55 && (Dot > .68 || D < .75) && D < Best && Visible(T.X, T.Z, T.Npc() ? .1 : .72))
		{
			Near = I;
			Best = D;
		}
	}
	Atmosphere(Dt);
}

void Game::Frame(double Dt)
{
	Dt = std::min(.05, Dt);
	MoveTea(bPanel ? 0 : Dt);
	if (!bPanel && ServeTime <= 0) Update(Dt);
}

// 모델 동작 하나에 네 구간이 이어져 있다: 서기 0~1초, 인사 1~3초, 놀람 3~5초, 걷기 5.58~6.79초
double Game::Acting(const Str& Key, bool Talk) const
{
	const ActStyle S = StyleOf(Key);
	const double C = Clock + S.Phase;
	if (!Talk) return .45 + .43 * std::sin(C * 2 * S.Idle);
	return (S.Alert ? 3 : 1) + std::fmod(C * S.Talk, 1.9);
}

double Game::AnimTime(const Str& Key) const
{
	if (ServeTime > 0 && !bPanel && Key == "Dan") return 1.15 + (1.3 - ServeTime) * .84;
	bool bWalk = Key == "Yun" && Night && !Level;
	for (const Target& T : Targets) if (T.Key == Key && T.Walk) bWalk = true;
	if (bWalk) return 5.58 + std::fmod(Clock, 1.16);
	if (Exchange > 0 && Key == (Exchange > 2.5 ? "Yeon" : "Dan")) return 1 + std::fmod(5 - Exchange, 2.5);
	return Acting(Key, Near >= 0 && Targets[Near].Key == Key);
}

bool Game::Talking(const Str& Key) const
{
	if (bPanel) return Near >= 0 && Targets[Near].Key == Key;
	return Exchange > 0 && Key == (Exchange > 2.5 ? "Yeon" : "Dan");
}

Str Game::Status() const
{
	Str S = Str(Places[Level]) + "　/　" + (Night ? Str("밤") : !Level ? Str("낮 · ") + Slots[Slot()] : Str("낮")) + "　";
	for (int I = 0; I < Oil; I++) S += "◆";
	if (!Oil) S += "◇";
	if (Tea == 2) S += "　·　국화차";
	return S;
}

Str Game::Focus() const
{
	if (Near < 0) return "◇";
	const Str& Id = Targets[Near].Id;
	return Str("E　") + (!Hidden.empty() ? Str("나오기") : Id == "단" && Tea == 2 ? Str("차 건네기") : Id == "찻상" && Tea == 1 ? Str("차 들기") : Id == "찻상" && Tea == 2 ? Str("차 내려놓기") : Id);
}

// ───────── 입력

void Game::KeyDown(const Str& Code)
{
	if (ServeTime > 0 && !bPanel) return;
	if (bPanel)
	{
		if (!Ending && (Code == "Escape" || Code == "Enter" || Code == "KeyE") && (Buttons.size() == 1 || PanelTitle == "당번 수첩")) Press(0);
		return;
	}
	Keys[Code] = true;
	if (Code == "KeyE" && Near >= 0)
	{
		const Str Id = Targets[Near].Id;
		Act(Id);
		if (Id == "연" && !Night && HasNote("연과 단")) Exchange = 5;
	}
	if (Code == "KeyG" && Near >= 0 && Targets[Near].Npc())
	{
		const Str Id = Targets[Near].Id;
		Panel(Id, Night ? "가면이 천천히 돌아온다." : Id == "연" ? "오늘도 무사히." : Id == "단" ? "꽃잎이 어깨에 붙었어요."
			: Id == "윤" ? "등은 제가 밝힐게요." : Id == "무" ? "식기 전에 들어." : "살짝 고개를 끄덕인다.");
	}
	if (Code == "KeyJ")
	{
		Str All;
		for (const auto& N : Notes) All += (All.empty() ? "" : "\n\n") + N.first + "　" + N.second;
		std::vector<Choice> List = {{"계속", [this] { Close(); }}};
		if (Mode != Difficulty::Easy && !Ending)
			List.push_back(HintsLeft ? Choice{"힌트 쓰기 · 남은 " + std::to_string(HintsLeft), [this] { UseHint(); }} : Choice{"힌트 없음", [this] { Close(); }});
		Panel("당번 수첩", "다음 할 일　" + Objective() + "\n\n" + (All.empty() ? Str("아직 아무것도 적혀 있지 않다.") : All), std::move(List));
	}
	if (Code == "Escape") PauseMenu();
}

void Game::KeyUp(const Str& Code) { Keys[Code] = false; }

void Game::Blur() { if (!bPanel) PauseMenu(); }

void Game::PointerMove(double Dx, double Dy)
{
	if (!bDrag || bPanel || ServeTime > 0) return;
	Yaw -= Dx * .004;
	Pitch -= Dy * .004;
}
}
