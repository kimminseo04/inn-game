#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "InnHUD.generated.h"

// 절제된 UI: 근접 표시 "E 대화하기"와 대화 중 하단 자막만 그린다.
UCLASS()
class AInnHUD : public AHUD
{
	GENERATED_BODY()

public:
	void SetPrompt(const FText& InPrompt) { Prompt = InPrompt; }
	void ShowSubtitle(const FText& Speaker, const FText& Line) { SubSpeaker = Speaker; SubLine = Line; }
	void ClearSubtitle() { SubSpeaker = FText::GetEmpty(); SubLine = FText::GetEmpty(); }

	virtual void DrawHUD() override;

private:
	FText Prompt;
	FText SubSpeaker;
	FText SubLine;
};
