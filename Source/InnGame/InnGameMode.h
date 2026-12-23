#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "InnGameMode.generated.h"

UCLASS()
class AInnGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AInnGameMode();
	virtual void StartPlay() override;
};
