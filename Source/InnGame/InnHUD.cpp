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

	const auto* S = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	const FLinearColor Gold(1.f, .74f, .4f);
	const FLinearColor Ink(.045f, .024f, .018f, .95f);
	auto Line = [&](const FString& Str, float Y, FLinearColor Color)
	{
		float TW = 0, TH = 0;
		GetTextSize(Str, TW, TH, Font);
		DrawText(Str, Color, W*.12f, H*Y, Font,
			FMath::Min3(1.25f, W*.76f/FMath::Max(1.f,TW), H*.034f/FMath::Max(1.f,TH)));
	};
	if (S && S->Case())
	{
		const bool bFirst = S->Case()->Culprit == FName("Keeper") && S->FindClue("Tickets");
		if (S->Finished())
		{
			DrawRect(Ink, 0, 0, W, H);
			Line(S->bSolved ? TEXT("사건 해결") : TEXT("마지막 등불이 꺼졌다"), .29f, Gold);
			if (bFirst && S->bSolved)
			{
				Line(TEXT("윤  “네가 동생을 건져 올리고 가라앉던 날, 난 네게 하루만 더 주고 싶었어.”"), .41f, FLinearColor::White);
				Line(TEXT("“그래서 소리를 대신 태웠어?”   윤은 대답 없이 배를 돌렸다."), .49f, FLinearColor::White);
				Line(TEXT("소리의 손에 해표를 쥐여 줬다. 그제야 강물 속에서 놓친 손의 온기가 돌아왔다."), .57f, Gold);
			}
			else if (bFirst) Line(TEXT("물안개가 걷혔을 때, 소리의 배는 이미 강을 건넌 뒤였다."), .46f, FLinearColor::White);
			Line(TEXT("R   처음부터 다시"), .72f, Gold);
			return;
		}
		if (!bNotebook && SubLine.IsEmpty())
		{
			DrawRect(Ink, W*.1f, H*.11f, W*.8f, H*.06f);
			Line(bFirst ? TEXT("누가 동생 소리의 배표를 바꿨을까?    WASD 이동    E 조사    M 수첩") : TEXT("E 조사    M 수첩"), .12f, Gold);
		}
		if (bNotebook)
		{
			DrawRect(Ink, W*.09f, H*.1f, W*.82f, H*.68f);
			Line(FString::Printf(TEXT("%s    등불 %d    M 닫기"), bAccusing ? *SubSpeaker.ToString() : TEXT("수첩"), S->LanternsLeft()), .13f, Gold);
			Line(bAccusing ? FString::Printf(TEXT("증거 %d / %d    숫자 선택·해제    Enter 지목 확정    Q 취소"), Selected.Num(), S->Case()->RequiredClues.Num())
				: FString(TEXT("증언 중 숫자키로 단서 제시    Q 지목 준비")), .19f, Gold);
			int32 I = 0;
			for (FName Id : S->FoundOrder())
			{
				if (I >= 9) break;
				if (const auto* C = S->FindClue(Id))
				{
					const bool Pick = Selected.Contains(Id);
					Line(FString::Printf(TEXT("%d  %s%s   %s"), I+1, Pick ? TEXT("[선택] ") : TEXT(""), *C->Title.ToString(), *C->Note.ToString()),
						.26f + I*.055f, Pick ? Gold : FLinearColor::White);
					++I;
				}
			}
			if (!I) Line(TEXT("아직 기록이 없다. E로 조사를 끝까지 마치면 여기에 기록된다."), .3f, FLinearColor::White);
		}
	}

	if (!bNotebook && !Prompt.IsEmpty())
	{
		const FString S = FString::Printf(TEXT("[E] %s"), *Prompt.ToString());
		float TW, TH;
		GetTextSize(S, TW, TH, Font);
		DrawText(S, FLinearColor(1.f, 0.95f, 0.85f), (W - TW) * 0.5f, H * 0.62f, Font);
	}

	if (!SubLine.IsEmpty())
	{
		const float BoxH = H * 0.14f;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), W * 0.09f, H - BoxH - H * 0.05f, W * 0.82f, BoxH);
		const float X = W * 0.12f, Y = H - BoxH - H * 0.05f + 4.f;
		if (!SubSpeaker.IsEmpty())
		{
			DrawText(SubSpeaker.ToString(), FLinearColor(0.95f, 0.75f, 0.45f), X, Y, Font);
		}
		Line(SubLine.ToString(), .87f, FLinearColor::White);
		DrawText(TEXT("E ▶"), FLinearColor(1.f, 1.f, 1.f, 0.6f), W * 0.82f, H - H * 0.05f - 30.f, Font);
	}
}
