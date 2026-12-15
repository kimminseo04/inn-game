#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InnInteractable.h"
#include "InnTalkable.generated.h"

class USphereComponent;

// 손님이나 단서 물건. 레벨에 놓고 Prompt와 Lines만 채우면 된다.
UCLASS(Blueprintable)
class AInnTalkable : public AActor, public IInnInteractable
{
	GENERATED_BODY()

public:
	AInnTalkable();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inn")
	FText Prompt = NSLOCTEXT("Inn", "Talk", "대화하기");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inn")
	FText SpeakerName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inn", meta = (MultiLine = true))
	TArray<FText> Lines;

	// 대화할 때 플레이어 쪽으로 몸을 돌린다.
	UPROPERTY(EditAnywhere, Category = "Inn")
	bool bFacePlayer = true;

	UPROPERTY(VisibleAnywhere, Category = "Inn")
	TObjectPtr<USphereComponent> Range;

	virtual FText GetPrompt() const override { return Prompt; }
	virtual bool Interact(AInnCharacter* Player) override;
	virtual void EndInteract() override { LineIndex = INDEX_NONE; }

private:
	int32 LineIndex = INDEX_NONE;
};
