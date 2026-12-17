#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InnMotion.generated.h"

class UStaticMeshComponent;

// Temporary articulated volumes for movement tests before skeletal art is approved.
UCLASS()
class UInnMotion : public UActorComponent
{
	GENERATED_BODY()
public:
	UInnMotion();
	FName Role;
	virtual void BeginPlay() override;
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;
private:
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	float Phase = 0;
	float Time = 0;
	float Pace = 0;
	bool bBath = false;
};
