#include "InnDayNight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "InnHUD.h"

float AInnDayNight::NightNow = 0.f;
TWeakObjectPtr<AInnDayNight> AInnDayNight::Instance;
bool AInnDayNight::bExposed = false;

AInnDayNight::AInnDayNight() { PrimaryActorTick.bCanEverTick = true; }

static void Say(UObject* Ctx, const TCHAR* Msg, float Sec = 4.f)
{
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(Ctx, 0))
		if (AInnHUD* H = Cast<AInnHUD>(PC->GetHUD())) H->Toast(FText::FromString(Msg), Sec);
}

void AInnDayNight::BeginPlay()
{
	Super::BeginPlay();
	Instance = this; NightNow = 0.f;
}

void AInnDayNight::GatherLamps()
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UPointLightComponent*> Ls(*It);
		for (UPointLightComponent* L : Ls)
			Lamps.Add({L, L->Intensity, L->GetLightColor(), FMath::FRand()*10.f});
	}
}

void AInnDayNight::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Lamps.Num() == 0) GatherLamps();   // 실내 장식이 등불을 만든 뒤에 모은다
	if (SafeSpot.IsZero())
		if (APawn* P = UGameplayStatics::GetPlayerPawn(this, 0)) SafeSpot = P->GetActorLocation();
	const float Cycle = DaySeconds + NightSeconds;
	Clock = FMath::Fmod(Clock + Dt, Cycle);
	// 낮(0) → 저녁 전환 → 밤(1) → 새벽 전환
	float N = 0.f;
	if (Clock > DaySeconds - FadeSeconds && Clock <= DaySeconds) N = (Clock - (DaySeconds - FadeSeconds)) / FadeSeconds;
	else if (Clock > DaySeconds && Clock <= Cycle - FadeSeconds) N = 1.f;
	else if (Clock > Cycle - FadeSeconds) N = (Cycle - Clock) / FadeSeconds;
	NightNow = FMath::SmoothStep(0.f, 1.f, N);

	const bool bNight = IsNight();
	if (bNight != bWasNight)
	{
		Say(this, bNight ? TEXT("밤이 되었다… 요괴들의 눈빛이 달라졌다. 들키지 마라. (Ctrl 웅크리기)")
		                 : TEXT("날이 밝았다. 여관이 다시 평온해졌다."));
		bWasNight = bNight;
	}
	if (Grade)
	{
		auto& S = Grade->Settings;
		S.WhiteTemp = FMath::Lerp(7200.f, 10500.f, NightNow);                 // 밤: 푸르고 차갑게
		const float Sat = FMath::Lerp(0.92f, 0.55f, NightNow);
		S.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f);
		S.bOverride_AutoExposureBias = true; S.AutoExposureBias = FMath::Lerp(0.f, -0.45f, NightNow);   // PC 테스트: -1.3은 새까매서 플레이 불가
		S.VignetteIntensity = FMath::Lerp(0.35f, 0.7f, NightNow);
		// 밤에도 어둠 속 윤곽은 보이게: 노출이 너무 내려가지 않게 바닥을 받친다
		S.AutoExposureMinBrightness = FMath::Lerp(0.6f, 0.25f, NightNow);
		S.bOverride_FilmGrainIntensity = true; S.FilmGrainIntensity = FMath::Lerp(0.f, 0.35f, NightNow);
	}
	if (Fog)
	{
		auto* F = Fog->GetComponent();
		F->SetFogDensity(FMath::Lerp(0.02f, 0.06f, NightNow));
		F->SetFogInscatteringColor(FMath::Lerp(FLinearColor(0.25f,0.2f,0.18f), FLinearColor(0.09f,0.12f,0.2f), NightNow));
	}
	// 등불: 밤엔 어둡고 붉게, 가끔 깜빡인다
	Flicker += Dt;
	for (FLamp& Lp : Lamps)
	{
		UPointLightComponent* L = Lp.L.Get(); if (!L) continue;
		const float Wobble = 1.f - NightNow * 0.5f * FMath::Max(0.f, FMath::Sin(Flicker*7.f + Lp.Seed) * FMath::Sin(Flicker*2.3f + Lp.Seed*3.f));
		L->SetIntensity(Lp.Base * FMath::Lerp(1.f, 0.6f, NightNow) * Wobble);
		L->SetLightColor(FMath::Lerp(Lp.Color, FLinearColor(1.f, 0.35f, 0.25f), NightNow * 0.7f));
	}
}

void AInnDayNight::Caught(AActor* Player)
{
	AInnDayNight* Me = Instance.Get();
	if (!Me || !Player) return;
	Player->TeleportTo(Me->SafeSpot, Player->GetActorRotation());
	if (bExposed) Say(Me, TEXT("……너, 여관의 것이 아니었구나.  (마지막으로 숨었던 곳에서 다시)"), 4.f);
	else Say(Me, TEXT("\"숙소로 돌아가.\" 요괴가 너를 현관에 내던졌다. 아직 들키진 않았다."), 4.f);
}

void AInnDayNight::Expose(UObject* Ctx)
{
	if (bExposed) return;
	bExposed = true;
	Say(Ctx, TEXT("……너, 여관의 것이 아니었구나."), 5.f);
}

void AInnDayNight::Skip()
{
	AInnDayNight* Me = Instance.Get(); if (!Me) return;
	const float Cycle = Me->DaySeconds + Me->NightSeconds;
	Me->Clock = IsNight() ? Cycle - Me->FadeSeconds : Me->DaySeconds - Me->FadeSeconds;
}
