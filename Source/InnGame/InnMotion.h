#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InnMotion.generated.h"

class UStaticMeshComponent;
class USkeletalMeshComponent;
class UAnimSequence;

// Temporary articulated volumes for movement tests before skeletal art is approved.
UCLASS()
class UInnMotion : public UActorComponent
{
	GENERATED_BODY()
public:
	UInnMotion();
	FName Role;
	// Blender 모델 앞면 방향 보정(도)
	float ModelYaw = -90.f;
	virtual void BeginPlay() override;
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;
	// 뼈대 모델: Greet / Talk 를 한 번 재생 (대화 시작 때 부른다)
	void PlayOnce(FName Act);
	// 주인공이 G로 인사하면 가까운 NPC가 돌아보고 인사로 답한다
	static void GreetAround(AActor* From, float Radius = 300.f);
	bool IsFree() const { return bWanders && ChatLeft <= 0 && OnceLeft <= 0; }
private:
	bool TryRig(const FString& File, float Floor);
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Rig;
	UPROPERTY() TMap<FName, TObjectPtr<UAnimSequence>> Anims;
	FName Current;
	// NPC(캐릭터가 아닌 배우) 돌아다니기: 제자리 주변을 천천히 걷고, 쉬고, 주인공이 오면 멈춰서 바라본다
	void Wander(float Dt);
	FVector Home = FVector::ZeroVector, Goal = FVector::ZeroVector;
	float Rest = 2.f, NpcSpeed = 0.f;
	bool bWanders = false;
	// NPC끼리 대화: 가까이 마주치면 멈춰 서로 보고 말하기 동작
	TWeakObjectPtr<AActor> ChatWith;
	float ChatLeft = 0, ChatCheck = 0;
	static TArray<TWeakObjectPtr<UInnMotion>> All;
	// 밤: 요괴(사람이 아닌 역할)는 주인공을 보면 쫓는다. 벽 뒤나 웅크리면 잘 안 보인다.
	bool bSpirit = false;
	float Alert = 0.f;   // 0~1: 주인공을 본 정도
	FVector LastSeen = FVector::ZeroVector;   // 놓치면 마지막으로 본 곳을 뒤진다
	float Search = 0.f;
	void Step(const FVector& Dir, float V, float Dt);   // 벽에 막히면 미끄러져 돌아간다
	bool Hunt(float Dt);
	float OnceLeft = 0;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	float Phase = 0;
	float Time = 0;
	float Pace = 0;
	bool bBath = false;
};
