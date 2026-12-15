#include "InnGameMode.h"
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
		CaseSys->StartCase(StartingCase);
	}
}
