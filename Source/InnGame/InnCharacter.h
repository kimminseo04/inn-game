#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"
#include "InnCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class AInnHUD;

// 3인칭 주인공. WASD 이동, 마우스 시점, E 상호작용.
UCLASS()
class AInnCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AInnCharacter();

	AInnHUD* GetInnHUD() const;

	// 상호작용 대상을 찾는 거리(cm)
	UPROPERTY(EditAnywhere, Category = "Inn")
	float InteractRange = 260.f;
	float WalkSpeed = 210.f;
	float RunSpeed = 420.f;
	float MouseSensitivity = 0.5f;   // 1인칭: 3인칭보다 낮게

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
	void Move(const FInputActionValue& Value);
	void Look(const FInputActionValue& Value);
	void OnInteract();
	void OnNotebook();
	void RunOn();
	void OnGreet();
	void CrouchOn();
	void CrouchOff();
	void RunOff();
	void OnAccuse();
	void OnSubmit();
	void OnRetry();
	void PinItem();
	void TurnItem();
	void CompareItems();
	void OfferItem();
	void OnPresent(int32 Slot);
	AActor* FindInteractable() const;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Boom;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;

	UPROPERTY() TObjectPtr<UInputMappingContext> Mapping;
	UPROPERTY() TObjectPtr<UInputAction> MoveAction;
	UPROPERTY() TObjectPtr<UInputAction> LookAction;
	UPROPERTY() TObjectPtr<UInputAction> InteractAction;
	UPROPERTY() TObjectPtr<UInputAction> NotebookAction;
	UPROPERTY() TArray<TObjectPtr<UInputAction>> SlotActions;

	UPROPERTY() TObjectPtr<AActor> Focus;
	UPROPERTY(EditAnywhere, Category="Inn") float EyeHeight = 64.f;       // 캡슐 중심 기준(키 약 160cm)
	UPROPERTY(EditAnywhere, Category="Inn") float CrouchEyeHeight = 50.f;
	float BobPhase = 0.f;
	FVector2D LookPending = FVector2D::ZeroVector;
	UPROPERTY(EditAnywhere, Category="Inn") float LookSmoothing = 22.f;
	TWeakObjectPtr<AActor> LastClosed; float ClosedAt = -10.f;   // 대화를 닫은 직후 같은 E로 다시 열리지 않게
	void SkipTime();
	void ToggleStats();
	UPROPERTY() TObjectPtr<AActor> Talking;
};
