#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InnStory.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

// 추리 단계: 앞 단계 단서를 다 모아야 다음 단계 공간이 열린다 (민서 2026-12-16).
// 막는 이유(잠긴 문, 당번패, 직원 통제 등)와 단계별 단서는 GPT/Gemini 기획(docs/design/stages.md)으로 바꾼다.
namespace InnStory
{
	struct FStage { const TCHAR* Name; TArray<FName> Needs; };
	// 지금은 임시 값: 1단계 = 1층 현장(배표·봉인지·찻잔)을 다 봐야 2층 계단이 열린다.
	inline const TArray<FStage>& Stages()
	{
		static const TArray<FStage> S = {
			{ TEXT("1층 현장"), { "Tickets", "Paper", "Tea" } },
			{ TEXT("2층 객실"), { "Glove", "Bracelet" } },
			{ TEXT("발권부"),   { "Seal", "Counterfoil" } },
		};
		return S;
	}
	// 지금 풀고 있는 단계 (0부터). 앞 단계를 다 풀어야 다음으로 센다.
	int32 Current(const UObject* Ctx);
}

// 단계가 되기 전까지 길을 막는 문/줄. 다가가면 이야기 속 이유를 보여준다.
UCLASS()
class AInnGate : public AActor
{
	GENERATED_BODY()
public:
	AInnGate();
	UPROPERTY(EditAnywhere, Category="Inn") int32 OpensAtStage = 1;
	UPROPERTY(EditAnywhere, Category="Inn") FText Reason;
	void Setup(const FVector& Size);
	virtual void Tick(float Dt) override;
private:
	UPROPERTY() TObjectPtr<UBoxComponent> Block;
	UPROPERTY() TObjectPtr<UBoxComponent> Near;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Rope;
	float Said = -10.f;
	bool bOpen = false;
};
