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
	float OnceLeft = 0;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	float Phase = 0;
	float Time = 0;
	float Pace = 0;
	bool bBath = false;
};
