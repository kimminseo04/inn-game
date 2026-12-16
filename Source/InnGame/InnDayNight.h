#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InnDayNight.generated.h"

class APostProcessVolume;
class AExponentialHeightFog;
class UPointLightComponent;

// 낮과 밤이 계속 번갈아 온다. 낮: 일상, 요괴는 친절. 밤: 공포, 요괴는 주인공을 쫓는다(InnMotion).
UCLASS()
class AInnDayNight : public AActor
{
	GENERATED_BODY()
public:
	AInnDayNight();
	UPROPERTY(EditAnywhere, Category="Inn") float DaySeconds = 360.f;
	UPROPERTY(EditAnywhere, Category="Inn") float NightSeconds = 240.f;
	UPROPERTY(EditAnywhere, Category="Inn") float FadeSeconds = 20.f;
	UPROPERTY() TObjectPtr<APostProcessVolume> Grade;
	UPROPERTY() TObjectPtr<AExponentialHeightFog> Fog;

	// 0 = 한낮, 1 = 한밤 (전환 중엔 사이 값)
	static float Night() { return NightNow; }
	static bool IsNight() { return NightNow > 0.5f; }
	// 밤에 붙잡히면 돌아갈 곳
	FVector SafeSpot = FVector::ZeroVector;
	static void Caught(AActor* Player);
	// 위장 상태: 평소 밤엔 "규칙을 어긴 직원"으로 붙잡힌다. 신분이 드러나면(Exposed) 친숙한 요괴들도 사냥한다.
	static bool bExposed;
	static void Expose(UObject* Ctx);
	static void Skip();   // 다음 낮/밤 직전으로 시계를 넘긴다

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
private:
	static float NightNow;
	static TWeakObjectPtr<AInnDayNight> Instance;
	struct FLamp { TWeakObjectPtr<UPointLightComponent> L; float Base; FLinearColor Color; float Seed; };
	TArray<FLamp> Lamps;
	void GatherLamps();
	float Clock = 0.f;
	bool bWasNight = false;
	float Flicker = 0.f;
};
