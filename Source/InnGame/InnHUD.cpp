#include "InnHUD.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"

void AInnHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;

	UFont* Font = GEngine->GetMediumFont();
	const float W = Canvas->ClipX, H = Canvas->ClipY;

	if (!Prompt.IsEmpty())
	{
		const FString S = FString::Printf(TEXT("[E] %s"), *Prompt.ToString());
		float TW, TH;
		GetTextSize(S, TW, TH, Font);
		DrawText(S, FLinearColor(1.f, 0.95f, 0.85f), (W - TW) * 0.5f, H * 0.62f, Font);
	}

	if (!SubLine.IsEmpty())
	{
		const float BoxH = H * 0.14f;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), W * 0.15f, H - BoxH - H * 0.05f, W * 0.7f, BoxH);
		const float X = W * 0.18f, Y = H - BoxH - H * 0.05f + 14.f;
		if (!SubSpeaker.IsEmpty())
		{
			DrawText(SubSpeaker.ToString(), FLinearColor(0.95f, 0.75f, 0.45f), X, Y, Font);
		}
		DrawText(SubLine.ToString(), FLinearColor::White, X, Y + 28.f, Font);
		DrawText(TEXT("E ▶"), FLinearColor(1.f, 1.f, 1.f, 0.6f), W * 0.82f, H - H * 0.05f - 30.f, Font);
	}
}
