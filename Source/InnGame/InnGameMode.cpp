#include "InnGameMode.h"
#include "Engine/World.h"
#include "InnLayout.h"
#include "InnTalkable.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "InnCase.h"
#include "InnMotion.h"
#include "InnCharacter.h"
#include "InnHUD.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Components/SkyLightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "InnDayNight.h"
#include "InnStory.h"

AInnGameMode::AInnGameMode()
{
	DefaultPawnClass = AInnCharacter::StaticClass();
	HUDClass = AInnHUD::StaticClass();
}

void AInnGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	UWorld* World = GetWorld();
	if (!World || StartingCase || !MapName.EndsWith(TEXT("Entry"))) return;
	TActorIterator<AInnLayout> Existing(World);
	if (!Existing)
		World->SpawnActor<AInnLayout>(FVector::ZeroVector, FRotator::ZeroRotator);
	TActorIterator<APlayerStart> Starts(World);
	if (!Starts)
		World->SpawnActor<APlayerStart>(FVector(-1250,0,100), FRotator(0,0,0));
	else
	{
		if (USceneComponent* Root = Starts->GetRootComponent()) Root->SetMobility(EComponentMobility::Movable);
		Starts->SetActorLocationAndRotation(FVector(-1250,0,100), FRotator(0,0,0));   // 맵에 저장된 옛 시작점도 남쪽 현관으로
	}

	// 실사 화면 보정: 누런 색을 빼고(색온도), 노출을 고정해 어두운 곳·밝은 곳이 출렁이지 않게
	APostProcessVolume* Grade = nullptr; AExponentialHeightFog* Haze = nullptr;
	if (auto* PP = World->SpawnActor<APostProcessVolume>())
	{
		Grade = PP;
		PP->bUnbound = true;
		auto& S = PP->Settings;
		S.bOverride_WhiteTemp = true;            S.WhiteTemp = 7200.f;
		S.bOverride_ColorSaturation = true;      S.ColorSaturation = FVector4(0.92f, 0.92f, 0.92f, 1.f);
		S.bOverride_AutoExposureMinBrightness = true; S.AutoExposureMinBrightness = 0.6f;
		S.bOverride_AutoExposureMaxBrightness = true; S.AutoExposureMaxBrightness = 1.6f;
		S.bOverride_BloomIntensity = true;       S.BloomIntensity = 0.45f;
		S.bOverride_VignetteIntensity = true;    S.VignetteIntensity = 0.35f;
		S.bOverride_AmbientOcclusionIntensity = true; S.AmbientOcclusionIntensity = 0.8f;
	}
	// 실내 바닥 쪽에 얇은 안개(빛줄기가 보이게)
	if (auto* Fog = World->SpawnActor<AExponentialHeightFog>())
	{
		Haze = Fog;
		auto* F = Fog->GetComponent();
		F->SetFogDensity(0.02f);
		F->SetVolumetricFog(false);   // 내장 그래픽에선 볼류메트릭 안개가 너무 무겁다(16fps 원인 중 하나)
		F->SetFogInscatteringColor(FLinearColor(0.25f, 0.2f, 0.18f));
	}
	// 낮과 밤이 계속 번갈아 온다 (밤 = 공포, 요괴가 쫓아옴)
	if (auto* DN = World->SpawnActor<AInnDayNight>())
	{
		DN->Grade = Grade; DN->Fog = Haze;
	}
	// 추리 단계 잠금 (docs/design/stages.md). 위치는 layout.md 배치 기준.
	auto Gate = [World](FVector At, FVector Size, int32 Stage, const TCHAR* Why)
	{
		if (auto* G = World->SpawnActor<AInnGate>(At, FRotator::ZeroRotator))
		{
			G->Setup(Size); G->OpensAtStage = Stage; G->Reason = FText::FromString(Why);
		}
	};
	Gate(FVector(80, 0, 160), FVector(20, 420, 320), 1,
		TEXT("대계단에 붉은 결계 금줄이 쳐져 있다. 등지기 윤: \"1층 일도 못 끝낸 무자격자는 손님 방에 들일 수 없어.\""));
	Gate(FVector(490, 835, 160), FVector(220, 20, 320), 2,
		TEXT("지하로 내려가는 녹슨 철문에 빗장이 걸려 있다. 객실 소동이 풀리기 전엔 온천 물갈이도 없다."));
	Gate(FVector(0, 1800, 160), FVector(240, 20, 320), 3,
		TEXT("주방 뒷문이 안쪽 특수 빗장으로 잠겨 있다. 걸림쇠 구조를 알아야 열 수 있다."));
}

void AInnGameMode::BeginPlay()
{
	Super::BeginPlay();
	if (auto* CaseSys = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>())
	{
		if (StartingCase)
		{
			CaseSys->StartCase(StartingCase);
			return;
		}
		TActorIterator<AInnLayout> Layout(GetWorld());
		if (!Layout)
		{
			CaseSys->StartCase(nullptr);
			return;
		}
		const FTransform Origin = Layout->GetActorTransform();
		UInnCaseData* D = NewObject<UInnCaseData>(CaseSys);
		D->Suspects = { "Clerk", "Boat", "Keeper" };
		D->Culprit = "Keeper";
		D->RequiredClues = { "Counterfoil", "Sighting", "Bracelet" };
		auto Clue = [D](FName Id, const TCHAR* Title, const TCHAR* Note)
		{
			auto& C = D->Clues.AddDefaulted_GetRef();
			C.Id = Id;
			C.Title = FText::FromString(Title);
			C.Note = FText::FromString(Note);
		};
		Clue("Tickets", TEXT("내 손의 해표"), TEXT("해는 산 사람, 달은 망자. 소리는 달표를 들고 떠났다."));
		Clue("Paper", TEXT("두 겹의 봉인지"), TEXT("접수 도장 위에 새 봉인이 겹쳐 있다."));
		Clue("Glove", TEXT("젖은 장갑"), TEXT("욕탕 창턱에 걸린 장갑에 나루의 매듭이 있다."));
		Clue("Bracelet", TEXT("등불 당번패"), TEXT("오늘의 등지기는 윤. 유리팔찌의 불씨는 당번의 손목에서만 타오른다."));
		Clue("Tea", TEXT("두 찻잔"), TEXT("산 사람의 차만 김이 난다. 소리의 잔만 따뜻했다."));
		Clue("Seal", TEXT("접수 원본"), TEXT("나루 발권부 · 야간 운항"));
		Clue("Counterfoil", TEXT("배표 대조 기록"), TEXT("내가 쥔 해표 042번은 소리에게 발급됐다."));
		Clue("Witness", TEXT("연의 지시"), TEXT("새 일손이면 찻잔부터 치우고 1층 정돈을 끝내. 그 전엔 2층 금줄을 못 넘는다."));
		Clue("Sighting", TEXT("창 너머 목격담"), TEXT("두 봉투의 내용물을 바꾼 손목에 불씨가 갇힌 유리팔찌가 있었다."));

		auto Link = [D](FName Who, FName Proof, FName Reveal, const TCHAR* Line)
		{
			auto& C = D->Contradictions.AddDefaulted_GetRef();
			C.TestimonyId = Who;
			C.ClueId = Proof;
			C.RevealsClue = Reveal;
			C.Reaction = FText::FromString(Line);
		};
		Link("Clerk", "Paper", "Seal", TEXT("…봉인이 뜯긴 건 맞아. 이게 그날 발권부 원본이야."));
		Link("Boat", "Glove", "Sighting", TEXT("창으로 봤어. 두 봉투의 내용물을 바꾸던 손목에서 유리 속 불씨가 일렁였지."));

		auto Place = [&](double X, double Y, const TCHAR* Name, FName Grant, FName Who,
			const TCHAR* First, const TCHAR* Last, int32 Floor = 0)
		{
			const bool Person = !Who.IsNone();
			const FVector P = Origin.TransformPosition(Layout->PlanPoint(X, Y, 80 + Floor*(Layout->WallHeight + Layout->WallThickness)));
			auto* A = GetWorld()->SpawnActor<AInnTalkable>(P, Origin.Rotator());
			if (!A) return;
			A->Prompt = A->SpeakerName = FText::FromString(Name);
			A->Lines = { FText::FromString(First), FText::FromString(Last) };
			A->GrantsClue = Grant;
			A->TestimonyId = Who;
			A->bFacePlayer = Person;
			auto Part = [A](FVector Offset, FVector Size, FColor Dye, float Yaw = 0.f, bool Round = false)
			{
				auto* M = NewObject<UStaticMeshComponent>(A);
				M->SetupAttachment(A->GetRootComponent());
				M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Round ? TEXT("/Engine/BasicShapes/Cylinder.Cylinder") : TEXT("/Engine/BasicShapes/Cube.Cube")));
				M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				M->SetCollisionResponseToAllChannels(ECR_Ignore);
				M->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
				M->SetRelativeLocationAndRotation(Offset,FRotator(0,Yaw,0));
				M->SetRelativeScale3D(Size / 100.);
				if (auto* Mat = M->CreateDynamicMaterialInstance(0))
					Mat->SetVectorParameterValue(TEXT("Color"), FLinearColor::FromSRGBColor(Dye));
				M->RegisterComponent();
			};
			if (Person)
			{
				auto* Motion = NewObject<UInnMotion>(A);
				Motion->Role = Who;
				Motion->RegisterComponent();
			}
			else
			{
				const FColor Oak(102,55,34), Paper(239,209,153), Red(159,46,26), Ink(58,39,30);
				for (int32 I : {-1,1})
					for (int32 J : {-1,1})
						Part(FVector(21*I,27*J,-45),FVector(5,5,70),Oak);
				Part(FVector(0,0,-8),FVector(56,65,4),Oak);
				const FString N(Name);
				if (Grant=="Tea" || N==TEXT("오래된 찻상"))
				{
					for (int32 I : {-1,1})
					{
						Part(FVector(0,14*I,-5),FVector(18,18,2),Ink,0,true);
						Part(FVector(0,14*I,1),FVector(12,12,10),I<0 ? Paper : FColor(68,131,126),0,true);
						Part(FVector(0,14*I,6),FVector(10,10,1),Oak,0,true);
					}
				}
				else if (Grant=="Glove")
				{
					Part(FVector(0,0,-4),FVector(15,15,4),Oak);
					for (int32 I=0; I<4; ++I)
						Part(FVector(11,3.5*I-5,-4),FVector(10-FMath::Abs(2-I),3,3),Oak);
					Part(FVector(5,-9,-4),FVector(10,4,4),Oak,-32);
					for (int32 I : {-1,1})
						Part(FVector(-6,0,-1),FVector(3,20,3),Paper,17*I);
				}
				else if (Grant=="Tickets" || Grant=="Paper" || Grant=="Bracelet")
				{
					const bool Tag = Grant=="Bracelet";
					Part(FVector(0,0,-4),FVector(22,34,3),Tag ? FColor(193,130,57) : Paper);
					if (Grant=="Paper")
						Part(FVector(2,2,-2),FVector(9,9,1),Ink,0,true);
					Part(FVector(0,0,-1),FVector(9,9,1),Tag ? Ink : Red,0,true);
				}
				else if (N==TEXT("돌베개"))
				{
					for (int32 I=0; I<7; ++I)
						Part(FVector(0,0,-5+3*I),FVector(31,42,2.7),Paper);
					Part(FVector(0,0,20),FVector(23,32,11),FColor(87,78,64),0,true);
				}
				else if (N==TEXT("꽃잎 건조대") || N==TEXT("창호지 수선함"))
				{
					for (int32 I=-2; I<=2; ++I)
						Part(FVector(0,10*I,1),FVector(9,9,N==TEXT("꽃잎 건조대")?3:14),I%2 ? Red : Paper,0,true);
				}
				else
				{
					Part(FVector(0,-12,-2),FVector(32,22,8),FColor(99,44,62));
					Part(FVector(0,12,-2),FVector(32,22,8),FColor(202,88,40));
				}
			}
		};
		Place(-800, -300, TEXT("구겨진 배표"), "Tickets", NAME_None,
			TEXT("언니! 나 수영 못 하잖아… 그 목소리 다음은 기억이 없다."),
			TEXT("내 손엔 해표. 동생 소리는 달표를 들고 망자의 배로 끌려갔다. 누가 표를 바꿨지?"));
		Place(-250, 450, TEXT("접수원 · 연"), "Witness", "Clerk",
			TEXT("새 일손이면 찻잔부터 치우고 1층 정돈을 끝내. 젖은 손으론 장부 만지지 마. 내 손목에 묻은 인주도 사흘째 안 지워져."),
			TEXT("내가 봉한 뒤엔 누구도 그 봉투를 뜯지 않았어."));
		Place(-250, 620, TEXT("빈 봉투"), "Paper", NAME_None,
			TEXT("봉인지 귀퉁이가 살짝 들려 있다."), TEXT("그 아래에 찢어진 첫 번째 도장이 보인다."));
		Place(-600, -550, TEXT("등불 당번패"), "Bracelet", NAME_None,
			TEXT("놋쇠 패에 오늘 날짜와 ‘등지기 윤’이라는 글씨가 새겨져 있다."),
			TEXT("유리팔찌를 빌려줘도 소용없다. 당번의 손목을 떠나면 불씨가 꺼진다."));
		Place(0, -330, TEXT("등지기 · 윤"), NAME_None, "Keeper",
			TEXT("이 팔찌 말이니? 당번이 끝나면 다음 사람에게 넘겨줘야 해."),
			TEXT("배가 떠날 때까지는 이 등불을 지켜야 해. 무슨 일이니?"));
		Place(200, -1400, TEXT("뱃사공 · 무"), NAME_None, "Boat",
			TEXT("뜨거운 물은 질색이야. 내 장갑의 나루 매듭도 뜨거운 물에 풀리거든."),
			TEXT("오늘은 욕탕 근처에도 안 갔어. 장갑도 줄곧 끼고 있었지."));
		Place(1150, -550, TEXT("창턱"), "Glove", NAME_None,
			TEXT("욕탕 문틈으로 접수대가 훤히 보인다."), TEXT("물방울이 떨어지는 장갑. 손목에 나루 매듭이 묶여 있다."));
		Place(-700, 620, TEXT("자매의 찻상"), "Tea", NAME_None,
			TEXT("찻상에 새겨진 글. 산 사람의 차에서만 김이 오릅니다."),
			TEXT("소리의 잔 위로만 김이 피어오른다. 내 잔은 얼음처럼 차갑다."));
		// Bathers are witnesses to daily routines, never accusation targets.
		Place(1600,-360,TEXT("갈대숲 손님 · 서리"),NAME_None,"Reed",
			TEXT("저쪽 꽃탕엔 향이 너무 짙어. 난 강바람 드는 이 자리가 좋아."),
			TEXT("아까도 누가 저 창을 열더니 젖은 장갑을 짜더군. 물이 얼마나 차던지."));
		Place(2150,365,TEXT("꽃비 손님 · 단"),NAME_None,"Petal",
			TEXT("물이 식으면 내 꽃잎이 오므라들어. 그래서 늘 이 탕에만 들어와."),
			TEXT("나는 여기서 나루 종소리를 세어. 두 번째 종이 울리면 다들 말이 없어져."));
		Place(2150,-365,TEXT("돌샘 손님 · 묵"),NAME_None,"Stone",
			TEXT("찬물은 천천히 들어와야지. 돌도 갑자기 식으면 금이 가."),
			TEXT("늘 이 시간에 강 냄새 나는 양반이 창가에 앉는데, 오늘은 자리가 비었군."));
		Place(-200,1200,TEXT("부엌 손님 · 그을"),NAME_None,"Soot",
			TEXT("누룽지는 끝에 눌어붙은 것만 주시오. 그래야 불맛이 나지."),
			TEXT("윤은 오늘도 두 그릇을 싸 갔어. 한 그릇은 내일 아침에 먹을 거라더군."));
		Place(850,400,TEXT("회랑 손님 · 결"),NAME_None,"Fold",
			TEXT("저녁엔 이 난간에서 젖은 소매를 말려. 걸음을 조금 늦춰 주겠니?"),
			TEXT("나룻배가 돌아오면 젖은 나무 냄새가 먼저 계단을 타고 올라와."),1);
		Place(800,-1250,TEXT("오래된 찻상"),NAME_None,NAME_None,TEXT("다섯 번째 방. 찻주전자 곁에 마른 갈대가 꽂혀 있다."),TEXT("찻잔에는 아직 강바람 냄새가 남았다."),1);
		Place(400,-1250,TEXT("꽃잎 건조대"),NAME_None,NAME_None,TEXT("여섯 번째 방. 빛이 닿는 곳마다 꽃잎이 널렸다."),TEXT("습기를 머금은 꽃잎은 모두 오므라들었다."),1);
		Place(0,-1250,TEXT("두 벌의 잠옷"),NAME_None,NAME_None,TEXT("일곱 번째 방. 내 것과 소리 것."),TEXT("소매 안쪽에 내 서툰 바느질이 남아 있다."),1);
		Place(-400,-1250,TEXT("돌베개"),NAME_None,NAME_None,TEXT("여덟 번째 방. 베개 밑에 접은 수건이 일곱 장이다."),TEXT("나무가 무게를 못 견디고 조금 휘었다."),1);
		Place(-800,-1250,TEXT("창호지 수선함"),NAME_None,NAME_None,TEXT("아홉 번째 방. 창호지와 반짇고리가 한 상자에 있다."),TEXT("종이 소매도 이 실로 꿰매는 모양이다."),1);
		CaseSys->StartCase(D);
	}
}
