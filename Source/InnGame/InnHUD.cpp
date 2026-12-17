#include "InnHUD.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "InnCase.h"
#include "InnLedger.h"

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
	// 1인칭 조준점: 작고 흐린 점 (무엇을 보고 있는지)
	if (!bNotebook) DrawRect(FLinearColor(1,1,1,0.45f), W*0.5f-2.f, H*0.5f-2.f, 4.f, 4.f);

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
		if (!bNotebook && SubLine.IsEmpty() && GetWorld()->GetTimeSeconds() < 15.f)
		{
			DrawRect(Ink, W*.1f, H*.11f, W*.8f, H*.06f);
			Line(bFirst ? TEXT("누가 동생 소리의 배표를 바꿨을까?    WASD 이동    E 조사    M 접수대") : TEXT("E 조사    M 수첩"), .12f, Gold);
		}
		if (bNotebook)
		{
			const FLinearColor Paper(.91f,.74f,.46f), Red(.46f,.055f,.025f), Wood(.16f,.066f,.028f);
			auto Box = [&](float X, float Y, float Width, float Height, FLinearColor Tint)
			{
				DrawRect(Tint,W*X,H*Y,W*Width,H*Height);
			};
			auto Write = [&](float X, float Y, float Width, const FString& Str, FLinearColor Color)
			{
				float TW = 0, TH = 0;
				GetTextSize(Str,TW,TH,Font);
				DrawText(Str,Color,W*X,H*Y,Font,FMath::Min3(1.3f,W*Width/FMath::Max(1.f,TW),H*.031f/FMath::Max(1.f,TH)));
			};
			Box(.04f,.105f,.92f,.68f,Wood);
			Box(.05f,.12f,.9f,.065f,Ink);
			Write(.07f,.136f,.61f,bAccusing ? FString::Printf(TEXT("%s에게 내밀 증거    %d / %d"),*SubSpeaker.ToString(),Selected.Num(),S->Case()->RequiredClues.Num()) : FString(TEXT("천등여관    /    야간 접수대")),Gold);
			Write(.72f,.136f,.21f,FString::Printf(TEXT("등불 %d    M 덮기"),S->LanternsLeft()),Gold);
			int32 I = 0;
			for (FName Id : S->FoundOrder())
			{
				if (I >= 9) break;
				const auto* C = S->FindClue(Id);
				if (!C) continue;
				const float Y = .208f + I*.05f;
				const bool Mark = bAccusing ? Selected.Contains(Id) : (Id == Pinned || Id == Current);
				Box(.06f,Y,.21f,.045f,Mark ? Red : Paper);
				Write(.07f,Y+.006f,.19f,FString::Printf(TEXT("%d   %s"),I+1,*C->Title.ToString()),Mark ? FLinearColor::White : Ink);
				++I;
			}
			auto Spread = [&](float X, FName Id, bool Back, bool Left)
			{
				const auto* C = S->HasClue(Id) ? S->FindClue(Id) : nullptr;
				if (!C)
				{
					Write(X+.02f,.39f,.26f,Left ? TEXT("P   여기에 고정") : (I ? TEXT("숫자키로 꺼내기") : TEXT("E로 조사를 마치면 기록된다")),Gold);
					return;
				}
				const bool Ticket = Id == "Tickets";
				const float Y = Ticket ? .30f : .22f;
				Box(X+.006f,Y+.009f,.30f,.86f-2*Y,Ink);
				Box(X,Y,.30f,.86f-2*Y,Id == "Bracelet" ? FLinearColor(.71f,.44f,.19f) : Paper);
				Box(X+.012f,Y+.014f,.003f,.83f-2*Y,Red);
				Write(X+.025f,Y+.026f,.25f,C->Title.ToString(),Red);
				Box(X+.025f,Y+.077f,.25f,.002f,Red);
				if (Id == "Seal")
				{
					Write(X+.026f,.32f,.24f,TEXT("번호      이름         표식"),Ink);
					for (int32 J=0; J<InnLedger::Count; ++J)
					{
						const float R = .38f+.061f*J;
						const auto& Entry = InnLedger::Rows[J];
						Write(X+.026f,R,.25f,FString::Printf(TEXT("%03d        %s          %s"), Entry.Number, Entry.Passenger, Entry.Mark),Ink);
						Box(X+.024f,R+.037f,.25f,J==Row ? .005f : .001f,J==Row ? Red : Wood);
					}
					Write(X+.026f,.575f,.25f,Left ? TEXT("P   오른쪽으로 옮기기") : TEXT("F   다음 줄에 자 놓기"),Red);
				}
				else if (Ticket)
				{
					Write(X+.025f,.40f,.25f,Back ? FString::Printf(TEXT("발권 번호    %03d"),InnLedger::Number) : FString(TEXT("나루 승선권     /     해")),Ink);
					Write(X+.025f,.47f,.25f,Back ? TEXT("야간편   ·   한 사람") : TEXT("해는 산 사람, 달은 망자"),Red);
				}
				else
				{
					const FString Note = C->Note.ToString();
					for (int32 J=0; J<4 && 16*J<Note.Len(); ++J)
						Write(X+.025f,.34f+.055f*J,.25f,Note.Mid(16*J,16),Ink);
					if (Id=="Paper" || Id=="Counterfoil")
					{
						Box(X+.203f,.54f,.061f,.064f,Red);
						Write(X+.21f,.555f,.046f,Id=="Paper" ? TEXT("봉인") : TEXT("대조"),Paper);
					}
				}
			};
			Spread(.30f,Pinned,bPinnedReverse,true);
			Spread(.63f,Current,bReverse,false);
			Box(.05f,.672f,.90f,.10f,Ink);
			Line(bAccusing ? TEXT("숫자   선택·해제      Enter   지목 확정      Q   취소") : TEXT("숫자   꺼내기      P   고정·교환      F   오른쪽 뒤집기·줄 이동      C   대조"),.683f,Gold);
			if (!bAccusing) Line(TEXT("대화 중    Space   오른쪽 물건 내밀기      Q   지목 준비"),.727f,Paper);
		}
	}

	if (!bNotebook && !Prompt.IsEmpty())
	{
		const FString PromptText = FString::Printf(TEXT("[E] %s"), *Prompt.ToString());
		float TW, TH;
		GetTextSize(PromptText, TW, TH, Font);
		DrawText(PromptText, FLinearColor(1.f, 0.95f, 0.85f), (W - TW) * 0.5f, H * 0.62f, Font);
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
		DrawText(bNotebook ? TEXT("M 닫기") : TEXT("E ▶"), FLinearColor(1.f, 1.f, 1.f, 0.6f), W * 0.82f, H - H * 0.05f - 30.f, Font);
	}
}
