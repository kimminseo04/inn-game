#include "InnTalkable.h"
#include "InnCharacter.h"
#include "InnHUD.h"
#include "Components/SphereComponent.h"
#include "Kismet/KismetMathLibrary.h"
#include "InnCase.h"
#include "Engine/GameInstance.h"

AInnTalkable::AInnTalkable()
{
	Range = CreateDefaultSubobject<USphereComponent>(TEXT("Range"));
	Range->InitSphereRadius(160.f);
	Range->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	RootComponent = Range;
}

bool AInnTalkable::Interact(AInnCharacter* Player)
{
	if (!Player || Lines.Num() == 0)
	{
		return false;
	}

	if (LineIndex == INDEX_NONE && bFacePlayer)
	{
		FRotator Look = UKismetMathLibrary::FindLookAtRotation(GetActorLocation(), Player->GetActorLocation());
		SetActorRotation(FRotator(0.f, Look.Yaw, 0.f));
	}

	++LineIndex;
	AInnHUD* HUD = Player->GetInnHUD();
	if (LineIndex >= Lines.Num())
	{
		LineIndex = INDEX_NONE;
		if (HUD) HUD->ClearSubtitle();
		if (auto* CaseSys = Player->GetGameInstance()->GetSubsystem<UInnCaseSubsystem>())
		{
			if (CaseSys->AddClue(GrantsClue) && HUD) HUD->Toast(NSLOCTEXT("Inn", "NewClue", "수첩에 적었다"));
		}
		return false;
	}

	if (HUD) HUD->ShowSubtitle(SpeakerName, Lines[LineIndex]);
	return true;
}
