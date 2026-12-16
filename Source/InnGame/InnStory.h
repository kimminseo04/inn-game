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
	// docs/design/stages.md (Gemini) 그대로. 단계 N의 단서를 모두 모아야 N+1단계 공간이 열린다.
	inline const TArray<FStage>& Stages()
	{
		static const TArray<FStage> S = {
			{ TEXT("위장의 시작"),   { "Tickets", "Tea", "Witness" } },          // → 2층 계단 금줄
			{ TEXT("7호실의 비밀"),  { "Seal", "Paper", "Counterfoil" } },       // → 지하 온천·보일러실 철문
			{ TEXT("첫 번째 밤"),    { "Bracelet", "Glove", "NightSchedule" } }, // → 주방 뒷문 빗장
			{ TEXT("여관 탈출"),     { "KitchenLatch", "PierWhistle", "TwinSeaTicket" } }, // → 나루터
			{ TEXT("목소리 장터"),   { "VoiceFragment", "MarketLedger" } },      // → 수몰 마을 목교
			{ TEXT("수몰 마을"),     { "HighMark", "FloodWaterRule" } },         // → 종루 상층
			{ TEXT("종루의 재회"),   { "HandClap", "TrueVoice" } },              // → 수문 제어실
			{ TEXT("돌아오는 나루"), { "FloodgateKey", "SisterPromise" } },      // → 귀환 나룻배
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
