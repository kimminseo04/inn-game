#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "InnGameMode.generated.h"

class UInnCaseData;

UCLASS()
class AInnGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AInnGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;

	// 이 레벨에서 시작할 챕터 사건
	UPROPERTY(EditAnywhere, Category = "Inn") TObjectPtr<UInnCaseData> StartingCase;

protected:
	virtual void BeginPlay() override;
};
