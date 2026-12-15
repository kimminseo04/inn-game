#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "InnInteractable.generated.h"

class AInnCharacter;

UINTERFACE(MinimalAPI, BlueprintType)
class UInnInteractable : public UInterface
{
	GENERATED_BODY()
};

// 다가가서 E로 대화하거나 살필 수 있는 대상.
class IInnInteractable
{
	GENERATED_BODY()

public:
	// 가까이 갔을 때 뜨는 표시. 예: "대화하기", "살피기"
	virtual FText GetPrompt() const = 0;
	// E를 눌렀을 때. 대화가 이어지면 true를 돌려준다.
	virtual bool Interact(AInnCharacter* Player) = 0;
	virtual void EndInteract() {}
};
