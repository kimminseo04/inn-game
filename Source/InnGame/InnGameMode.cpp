#include "InnGameMode.h"
#include "Engine/World.h"
#include "InnLayout.h"
#include "InnTalkable.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "InnCase.h"
#include "InnCharacter.h"
#include "InnHUD.h"

AInnGameMode::AInnGameMode()
{
	DefaultPawnClass = AInnCharacter::StaticClass();
	HUDClass = AInnHUD::StaticClass();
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
		D->RequiredClues = { "Counterfoil", "Witness", "Bracelet" };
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
		Clue("Witness", TEXT("창 너머 목격담"), TEXT("두 봉투의 내용물을 바꾼 손목에 불씨가 갇힌 유리팔찌가 있었다."));

		auto Link = [D](FName Who, FName Proof, FName Reveal, const TCHAR* Line)
		{
			auto& C = D->Contradictions.AddDefaulted_GetRef();
			C.TestimonyId = Who;
			C.ClueId = Proof;
			C.RevealsClue = Reveal;
			C.Reaction = FText::FromString(Line);
		};
		Link("Clerk", "Paper", "Seal", TEXT("…봉인이 뜯긴 건 맞아. 이게 그날 발권부 원본이야."));
		Link("Boat", "Glove", "Witness", TEXT("창으로 봤어. 두 봉투의 내용물을 바꾸던 손목에서 유리 속 불씨가 일렁였지."));

		auto Place = [&](double X, double Y, const TCHAR* Name, FName Grant, FName Who,
			const TCHAR* First, const TCHAR* Last)
		{
			const bool Person = !Who.IsNone();
			const FVector P = Origin.TransformPosition(FVector(X, Y, 80));
			auto* A = GetWorld()->SpawnActor<AInnTalkable>(P, Origin.Rotator());
			if (!A) return;
			A->Prompt = A->SpeakerName = FText::FromString(Name);
			A->Lines = { FText::FromString(First), FText::FromString(Last) };
			A->GrantsClue = Grant;
			A->TestimonyId = Who;
			A->bFacePlayer = Person;
			auto Part = [A](float Z, FVector Scale)
			{
				auto* M = NewObject<UStaticMeshComponent>(A);
				M->SetupAttachment(A->GetRootComponent());
				M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
				M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				M->SetRelativeLocation(FVector(0, 0, Z));
				M->SetRelativeScale3D(Scale);
				M->RegisterComponent();
			};
			if (Person)
			{
				Part(-17, FVector(.4,.46,1.02));
				Part(54, FVector(.32,.32,.32));
			}
			else
			{
				Part(-45, FVector(.35,.35,.7));
				Part(-8, FVector(.56,.65,.04));
				Part(-3, FVector(.2,.26,.06));
			}
		};
		Place(140, 90, TEXT("구겨진 배표"), "Tickets", NAME_None,
			TEXT("언니! 나 수영 못 하잖아… 그 목소리 다음은 기억이 없다."),
			TEXT("내 손엔 해표. 동생 소리는 달표를 들고 망자의 배로 끌려갔다. 누가 표를 바꿨지?"));
		Place(560, -270, TEXT("접수원 · 연"), NAME_None, "Clerk",
			TEXT("내 손목의 붉은 건 인주야. 도장을 찍다가 묻었어."),
			TEXT("내가 봉한 뒤엔 누구도 그 봉투를 뜯지 않았어."));
		Place(1140, -270, TEXT("빈 봉투"), "Paper", NAME_None,
			TEXT("봉인지 귀퉁이가 살짝 들려 있다."), TEXT("그 아래에 찢어진 첫 번째 도장이 보인다."));
		Place(510, 270, TEXT("등불 당번패"), "Bracelet", NAME_None,
			TEXT("놋쇠 패에 오늘 날짜와 ‘등지기 윤’이라는 글씨가 새겨져 있다."),
			TEXT("유리팔찌를 빌려줘도 소용없다. 당번의 손목을 떠나면 불씨가 꺼진다."));
		Place(900, 300, TEXT("등지기 · 윤"), NAME_None, "Keeper",
			TEXT("이 팔찌 말이니? 당번이 끝나면 다음 사람에게 넘겨줘야 해."),
			TEXT("배가 떠날 때까지는 이 등불을 지켜야 해. 무슨 일이니?"));
		Place(1820, -390, TEXT("뱃사공 · 무"), NAME_None, "Boat",
			TEXT("나루 매듭은 내 장갑에만 묶어. 물살이 세거든."),
			TEXT("오늘은 욕탕 근처에도 안 갔어. 장갑도 줄곧 끼고 있었지."));
		Place(2260, 330, TEXT("창턱"), "Glove", NAME_None,
			TEXT("이 창에서는 접수대가 훤히 보인다."), TEXT("물방울이 떨어지는 장갑. 손목에 나루 매듭이 묶여 있다."));
		Place(1860, 420, TEXT("자매의 찻상"), "Tea", NAME_None,
			TEXT("찻상에 새겨진 글. 산 사람의 차에서만 김이 오릅니다."),
			TEXT("소리의 잔 위로만 김이 피어오른다. 내 잔은 얼음처럼 차갑다."));
		CaseSys->StartCase(D);
	}
}
