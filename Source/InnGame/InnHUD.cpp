#include "InnHUD.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "InnCase.h"

void AInnHUD::Toast(const FText& Msg, float Seconds)
{
	ToastText = Msg;
	ToastUntil = GetWorld()->GetTimeSeconds() + Seconds;
}

void AInnHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;

	UFont* Font = GEngine->GetMediumFont();
	const float W = Canvas->ClipX, H = Canvas->ClipY;

	if (GetWorld()->GetTimeSeconds() < ToastUntil)
	{
		DrawText(ToastText.ToString(), FLinearColor(0.95f, 0.85f, 0.6f), W * 0.04f, H * 0.06f, Font);
	}

	// 수첩: 모은 단서만 보인다. 무엇이 중요한지는 표시하지 않는다.
	if (bNotebook)
	{
		const UInnCaseSubsystem* CaseSys = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
		DrawRect(FLinearColor(0.05f, 0.04f, 0.03f, 0.8f), W * 0.62f, H * 0.08f, W * 0.34f, H * 0.7f);
		float Y = H * 0.1f;
		DrawText(TEXT("수첩  (숫자키로 단서 내밀기)"), FLinearColor(0.95f, 0.75f, 0.45f), W * 0.64f, Y, Font);
		if (CaseSys)
		{
			int32 N = 1;
			for (FName Id : CaseSys->FoundOrder())
			{
				Y += 30.f;
				if (const FInnClue* C = CaseSys->FindClue(Id))
				{
					DrawText(FString::Printf(TEXT("%d. %s"), N, *C->Title.ToString()), FLinearColor::White, W * 0.64f, Y, Font);
				}
				if (++N > 9) break;
			}
		}
	}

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
