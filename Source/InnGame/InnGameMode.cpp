#include "InnGameMode.h"
#include "InnStage.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

AInnGameMode::AInnGameMode()
{
	DefaultPawnClass = nullptr;
	HUDClass = nullptr;
}

void AInnGameMode::StartPlay()
{
	Super::StartPlay();
	AInnStage* Stage = GetWorld()->SpawnActor<AInnStage>();
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->bAutoManageActiveCameraTarget = false;
		PC->SetViewTarget(Stage);
		PC->bShowMouseCursor = true;
	}
}
