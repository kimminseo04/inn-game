#include "InnCharacter.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "InnHUD.h"
#include "InnInteractable.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "InnCase.h"
#include "InnMotion.h"
#include "Components/SkeletalMeshComponent.h"
#include "InnLedger.h"
#include "InnTalkable.h"

AInnCharacter::AInnCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	// 민서 피드백(너무 빠름): 걷기는 사람 걸음 속도, 천천히 붙는 가속, Shift로 달리기
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	GetCharacterMovement()->MaxAcceleration = 600.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 900.f;
	GetCharacterMovement()->GroundFriction = 6.f;
	GetCharacterMovement()->RotationRate = FRotator(0,300,0);

	// 좁은 방: 카메라가 벽에 닿으면 앞으로 당겨진다.
	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
	Boom->SetupAttachment(RootComponent);
	Boom->TargetArmLength = 370.f;
	Boom->bEnableCameraLag = true;
	Boom->CameraLagSpeed = 7.f;
	Boom->bEnableCameraRotationLag = true;
	Boom->CameraRotationLagSpeed = 12.f;
	Boom->CameraLagMaxDistance = 32.f;
	Boom->SocketOffset = FVector(0.f, 0.f, 90.f);
	Boom->bUsePawnControlRotation = true;
	Boom->bDoCollisionTest = true;
	Boom->ProbeSize = 22.f;
	Boom->ProbeChannel = ECC_Camera;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Boom);
	Camera->SetFieldOfView(86.f);
}

AInnHUD* AInnCharacter::GetInnHUD() const
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	return PC ? Cast<AInnHUD>(PC->GetHUD()) : nullptr;
}

void AInnCharacter::BeginPlay()
{
	Super::BeginPlay();
	GetCharacterMovement()->NavAgentProps.bCanCrouch = true;
	GetCharacterMovement()->MaxWalkSpeedCrouched = 110.f;
	if (!GetMesh()->GetSkeletalMeshAsset())
		NewObject<UInnMotion>(this)->RegisterComponent();
	// 카메라가 천장이나 바닥 쪽으로 넘어가지 않게 위아래 각도를 묶는다.
	if (auto* PC = Cast<APlayerController>(GetController()))
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->ViewPitchMin = -55.f;
			PC->PlayerCameraManager->ViewPitchMax = 20.f;
		}
}

// 빙의(Possess) 때 불린다. 이때는 Controller와 InputComponent가 준비돼 있다.
void AInnCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);
	// E는 키 이벤트로 직접 받는다(아주 짧게 눌러도 놓치지 않게).
	Input->BindKey(EKeys::E, IE_Pressed, this, &AInnCharacter::OnInteract);
	Input->BindKey(EKeys::LeftShift, IE_Pressed, this, &AInnCharacter::RunOn);
	Input->BindKey(EKeys::LeftShift, IE_Released, this, &AInnCharacter::RunOff);
	Input->BindKey(EKeys::P, IE_Pressed, this, &AInnCharacter::PinItem);
	Input->BindKey(EKeys::F, IE_Pressed, this, &AInnCharacter::TurnItem);
	Input->BindKey(EKeys::C, IE_Pressed, this, &AInnCharacter::CompareItems);
	Input->BindKey(EKeys::SpaceBar, IE_Pressed, this, &AInnCharacter::OfferItem);
	Input->BindKey(EKeys::Q, IE_Pressed, this, &AInnCharacter::OnAccuse);
	Input->BindKey(EKeys::Enter, IE_Pressed, this, &AInnCharacter::OnSubmit);
	Input->BindKey(EKeys::R, IE_Pressed, this, &AInnCharacter::OnRetry);
	Input->BindKey(EKeys::G, IE_Pressed, this, &AInnCharacter::OnGreet);
	Input->BindKey(EKeys::LeftControl, IE_Pressed, this, &AInnCharacter::CrouchOn);
	Input->BindKey(EKeys::LeftControl, IE_Released, this, &AInnCharacter::CrouchOff);

	// 입력 에셋 없이 코드로 키를 정한다. 나중에 게임패드·터치를 여기 추가한다.
	Mapping = NewObject<UInputMappingContext>(this);
	MoveAction = NewObject<UInputAction>(this);
	MoveAction->ValueType = EInputActionValueType::Axis2D;
	LookAction = NewObject<UInputAction>(this);
	LookAction->ValueType = EInputActionValueType::Axis2D;
	InteractAction = NewObject<UInputAction>(this);

	auto MapMove = [this](FKey Key, bool bSwizzle, bool bNegate)
	{
		FEnhancedActionKeyMapping& M = Mapping->MapKey(MoveAction, Key);
		if (bSwizzle) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));
		if (bNegate) M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	};
	MapMove(EKeys::W, true, false);
	MapMove(EKeys::S, true, true);
	MapMove(EKeys::D, false, false);
	MapMove(EKeys::A, false, true);

	Mapping->MapKey(LookAction, EKeys::Mouse2D);
	Mapping->MapKey(InteractAction, EKeys::E);

	NotebookAction = NewObject<UInputAction>(this);
	Mapping->MapKey(NotebookAction, EKeys::M);
	const FKey Nums[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	SlotActions.Reset();
	for (const FKey& K : Nums)
	{
		UInputAction* A = NewObject<UInputAction>(this);
		Mapping->MapKey(A, K);
		SlotActions.Add(A);
	}

	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (auto* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Sub->AddMappingContext(Mapping, 0);
		}
	}

	if (auto* EIC = Cast<UEnhancedInputComponent>(Input))
	{
		EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AInnCharacter::Move);
		EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &AInnCharacter::Look);
		EIC->BindAction(NotebookAction, ETriggerEvent::Started, this, &AInnCharacter::OnNotebook);
		for (int32 i = 0; i < SlotActions.Num(); ++i)
		{
			EIC->BindAction(SlotActions[i], ETriggerEvent::Started, this, &AInnCharacter::OnPresent, i);
		}
	}
}

void AInnCharacter::Move(const FInputActionValue& Value)
{
	if (Talking || (GetInnHUD() && GetInnHUD()->IsNotebookOpen())) return; // 대화 중에는 멈춘다
	const FVector2D V = Value.Get<FVector2D>();
	const FRotator Yaw(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::X), V.Y);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), V.X);
}

void AInnCharacter::Look(const FInputActionValue& Value)
{
	if (GetInnHUD() && GetInnHUD()->IsNotebookOpen()) return;
	const FVector2D V = Value.Get<FVector2D>() * MouseSensitivity;
	AddControllerYawInput(V.X);
	AddControllerPitchInput(-V.Y);
}

AActor* AInnCharacter::FindInteractable() const
{
	TArray<AActor*> Near;
	GetOverlappingActors(Near);
	AActor* Best = nullptr;
	float BestScore = -3.f;
	const FVector Fwd = GetActorForwardVector();
	for (AActor* A : Near)
	{
		if (!A || !A->Implements<UInnInteractable>()) continue;
		const FVector To = A->GetActorLocation() - GetActorLocation();
		const float Dist = To.Size2D();
		if (Dist > InteractRange) continue;
		FHitResult Hit;
		FCollisionQueryParams Query;
		Query.AddIgnoredActor(this);
		Query.AddIgnoredActor(A);
		if (GetWorld()->LineTraceSingleByChannel(Hit, GetActorLocation()+FVector(0,0,42),
			A->GetActorLocation()+FVector(0,0,35), ECC_Visibility, Query)) continue;
		// 앞에 있고 가까운 대상을 고른다.
		const float Score = FVector::DotProduct(Fwd, To.GetSafeNormal2D()) - Dist / InteractRange;
		if (Score > BestScore) { BestScore = Score; Best = A; }
	}
	return Best;
}

void AInnCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Pace = FMath::Clamp(static_cast<float>(GetVelocity().Size2D()) / RunSpeed, 0.f, 1.f);
	Boom->TargetArmLength = FMath::FInterpTo(Boom->TargetArmLength, Talking ? 275.f : 370.f + 75.f*Pace, DeltaSeconds, 4.f);
	if (Talking) return;

	Focus = FindInteractable();
	if (AInnHUD* HUD = GetInnHUD())
	{
		IInnInteractable* I = Cast<IInnInteractable>(Focus);
		HUD->SetPrompt(I ? I->GetPrompt() : FText::GetEmpty());
	}
}

void AInnCharacter::OnInteract()
{
	if (GetInnHUD() && GetInnHUD()->IsNotebookOpen()) return;
	AActor* Target = Talking ? Talking.Get() : Focus.Get();
	IInnInteractable* I = Cast<IInnInteractable>(Target);
	if (!I) return;

	if (AInnHUD* HUD = GetInnHUD()) HUD->SetPrompt(FText::GetEmpty());
	const bool bFirst = !Talking;
	const bool bContinues = I->Interact(this);
	// 뼈대 모델이면 말 걸 때 인사, 이어지는 대사마다 말하기 동작
	if (UInnMotion* M = Target->FindComponentByClass<UInnMotion>()) M->PlayOnce(bFirst ? FName("Greet") : FName("Talk"));
	Talking = bContinues ? Target : nullptr;
}

// 밤에 웅크리면 요괴 눈에 잘 안 띈다 (InnMotion::Hunt)
void AInnCharacter::CrouchOn() { Crouch(); }
void AInnCharacter::CrouchOff() { UnCrouch(); }

void AInnCharacter::OnGreet() { UInnMotion::GreetAround(this); }

void AInnCharacter::RunOn() { GetCharacterMovement()->MaxWalkSpeed = RunSpeed; }
void AInnCharacter::RunOff() { GetCharacterMovement()->MaxWalkSpeed = WalkSpeed; }

void AInnCharacter::OnNotebook()
{
	if (AInnHUD* HUD = GetInnHUD()) HUD->ToggleNotebook();
}

void AInnCharacter::PinItem()
{
	auto* H = GetInnHUD();
	if (!H || !H->IsNotebookOpen() || H->bAccusing) return;
	Swap(H->Current, H->Pinned);
	Swap(H->bReverse, H->bPinnedReverse);
}

void AInnCharacter::TurnItem()
{
	auto* H = GetInnHUD();
	if (!H || !H->IsNotebookOpen() || H->bAccusing) return;
	if (H->Current == "Tickets") H->bReverse = !H->bReverse;
	if (H->Current == "Seal") H->Row = (H->Row + 1) % InnLedger::Count;
}

void AInnCharacter::CompareItems()
{
	auto* H = GetInnHUD();
	auto* S = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	if (!H || !H->IsNotebookOpen() || H->bAccusing || !S || S->Finished()) return;
	const bool bMatch = (H->Pinned == "Tickets" && H->bPinnedReverse && H->Current == "Seal")
		|| (H->Current == "Tickets" && H->bReverse && H->Pinned == "Seal");
	if (bMatch && InnLedger::Rows[H->Row].Number == InnLedger::Number && S->HasClue("Tickets") && S->HasClue("Seal") && S->FindClue("Counterfoil"))
	{
		H->Toast(FText::FromString(S->AddClue("Counterfoil") ? TEXT("먹지에 대조 기록을 남겼다.") : TEXT("이미 옮겨 적은 기록이다.")));
		return;
	}
	H->Toast(FText::FromString(TEXT("새로 적을 내용이 없다.")));
}
void AInnCharacter::OnPresent(int32 Slot)
{
	AInnHUD* HUD = GetInnHUD();
	UInnCaseSubsystem* CaseSys = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	if (!HUD || !HUD->IsNotebookOpen() || !CaseSys) return;
	if (!CaseSys->FoundOrder().IsValidIndex(Slot)) return;

	if (HUD->bAccusing)
	{
		const FName Id = CaseSys->FoundOrder()[Slot];
		if (!HUD->Selected.Remove(Id)) HUD->Selected.Add(Id);
		return;
	}
	const FName Pick = CaseSys->FoundOrder()[Slot];
	if (Pick == HUD->Pinned) { PinItem(); return; }
	HUD->Current = Pick;
	HUD->bReverse = false;
}

void AInnCharacter::OfferItem()
{
	auto* HUD = GetInnHUD();
	if (Talking && HUD && !HUD->IsNotebookOpen()) { OnInteract(); return; }   // 대화 중 Space = 다음 대사
	auto* CaseSys = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	const auto* T = Cast<AInnTalkable>(Talking.Get());
	if (!HUD || !HUD->IsNotebookOpen() || HUD->bAccusing || !CaseSys) return;
	if (!T || T->TestimonyId.IsNone() || HUD->Current.IsNone())
	{
		HUD->Toast(FText::FromString(TEXT("대화 중 오른쪽에 펼친 물건을 내밀 수 있다.")));
		return;
	}
	FText Reaction;
	if (CaseSys->Present(T->GetTestimonyId(), HUD->Current, Reaction))
	{
		HUD->ToggleNotebook();
		HUD->ShowSubtitle(T->SpeakerName, Reaction);
	}
	else
	{
		HUD->Toast(NSLOCTEXT("Inn", "NoReaction", "상대는 아무 반응이 없다."));
	}
}


void AInnCharacter::OnAccuse()
{
	auto* H = GetInnHUD();
	auto* S = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	auto* T = Cast<AInnTalkable>(Talking.Get());
	if (!H || !H->IsNotebookOpen() || !S || !S->Case() || S->Finished()) return;
	if (!T || !S->Case()->Suspects.Contains(T->TestimonyId))
	{
		H->Toast(FText::FromString(TEXT("지목할 상대와 대화 중에 사용하세요.")));
		return;
	}
	H->bAccusing = !H->bAccusing;
	H->Selected.Reset();
}

void AInnCharacter::OnSubmit()
{
	auto* H = GetInnHUD();
	if (Talking && H && !H->IsNotebookOpen()) { OnInteract(); return; }   // 대화 중 Enter = 다음 대사
	auto* S = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	auto* T = Cast<AInnTalkable>(Talking.Get());
	if (!H || !H->bAccusing || !T || !S || !S->Case() || S->Finished()) return;
	// 필요한 증거 개수는 알려주지 않는다(힌트 금지). 개수가 틀려도 일반 오답으로 판정한다.
	if (H->Selected.Num() == 0)
	{
		H->Toast(FText::FromString(TEXT("내밀 증거를 고르세요.")));
		return;
	}
	const auto Verdict = S->Accuse(T->TestimonyId, H->Selected);
	H->ToggleNotebook();
	if (Verdict == EInnVerdict::Wrong)
		H->Toast(FText::FromString(TEXT("등불 하나가 꺼졌다.")));
}

void AInnCharacter::OnRetry()
{
	auto* S = GetGameInstance()->GetSubsystem<UInnCaseSubsystem>();
	if (S && S->Finished())
		UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)));
}
