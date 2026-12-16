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
#include "InnDayNight.h"
#include "Components/SkeletalMeshComponent.h"
#include "InnLedger.h"
#include "InnTalkable.h"

AInnCharacter::AInnCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);

	// 1인칭 (민서 2026-12-16): 몸은 마우스 방향을 따르고, 카메라는 눈높이에 붙는다.
	bUseControllerRotationYaw = true;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	GetCharacterMovement()->MaxAcceleration = 900.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 1400.f;
	GetCharacterMovement()->GroundFriction = 8.f;

	// Boom은 눈 위치를 잡는 지지대로만 쓴다 (길이 0, 충돌 검사 없음).
	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
	Boom->SetupAttachment(RootComponent);
	Boom->TargetArmLength = 0.f;
	Boom->SetRelativeLocation(FVector(0.f, 0.f, EyeHeight));
	Boom->bUsePawnControlRotation = true;
	Boom->bDoCollisionTest = false;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Boom);
	Camera->SetFieldOfView(88.f);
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
	// 1인칭: 주인공 몸은 그리지 않는다. 손·팔 모델은 GPT 손 시트가 오면 붙인다.
	// 카메라가 천장이나 바닥 쪽으로 넘어가지 않게 위아래 각도를 묶는다.
	if (auto* PC = Cast<APlayerController>(GetController()))
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->ViewPitchMin = -80.f;
			PC->PlayerCameraManager->ViewPitchMax = 80.f;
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
	Input->BindKey(EKeys::N, IE_Pressed, this, &AInnCharacter::SkipTime);
	Input->BindKey(EKeys::F3, IE_Pressed, this, &AInnCharacter::ToggleStats);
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
	// 바로 돌리지 않고 쌓아 두었다가 Tick에서 부드럽게 나눠 적용한다 (낮은 FPS에서 뚝뚝 끊김 방지)
	LookPending += Value.Get<FVector2D>() * MouseSensitivity;
}

AActor* AInnCharacter::FindInteractable() const
{
	TArray<AActor*> Near;
	GetOverlappingActors(Near);
	AActor* Best = nullptr;
	float BestScore = -3.f;
	const FVector Fwd = Camera->GetForwardVector();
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
		// 1인칭: 화면 가운데 쪽에 있고 가까운 대상을 고른다.
		const float Aim = FVector::DotProduct(Fwd, (A->GetActorLocation() + FVector(0,0,40) - Camera->GetComponentLocation()).GetSafeNormal());
		if (Aim < 0.6f) continue;
		const float Score = 2.f*Aim - Dist / InteractRange;
		if (Score > BestScore) { BestScore = Score; Best = A; }
	}
	return Best;
}

void AInnCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Pace = FMath::Clamp(static_cast<float>(GetVelocity().Size2D()) / RunSpeed, 0.f, 1.f);
	// 마우스 시점 스무딩: 쌓인 입력의 일정 비율만 이번 프레임에 적용 (반응은 빠르고 끊김은 없게)
	{
		const float A = 1.f - FMath::Exp(-LookSmoothing * DeltaSeconds);
		const FVector2D Step = LookPending * A;
		LookPending -= Step;
		AddControllerYawInput(Step.X);
		AddControllerPitchInput(-Step.Y);
	}
	// 눈높이: 웅크리면 낮아지고, 걸을 때 살짝 흔들린다.
	BobPhase = FMath::Fmod(BobPhase + DeltaSeconds * (6.f + 5.f*Pace) * FMath::Min(1.f, Pace*3.f), 2.f*PI);
	const float Eye = bIsCrouched ? CrouchEyeHeight : EyeHeight;
	FVector L = Boom->GetRelativeLocation();
	L.Z = FMath::FInterpTo(L.Z, Eye + FMath::Sin(BobPhase*2.f) * 2.2f * Pace, DeltaSeconds, 10.f);
	L.Y = FMath::Sin(BobPhase) * 0.4f * Pace;
	Boom->SetRelativeLocation(L);
	if (Talking)
	{
		// 대화 중엔 상대 얼굴 쪽으로 시선이 천천히 돌아간다.
		if (AController* C = GetController())
		{
			const FVector Head = Talking->GetActorLocation() + FVector(0,0,60);
			const FRotator Want = (Head - Camera->GetComponentLocation()).Rotation();
			C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), Want, DeltaSeconds, 4.f));
		}
		return;
	}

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
	if (!Talking && Target == LastClosed.Get() && GetWorld()->GetTimeSeconds() - ClosedAt < 0.5f) return;
	IInnInteractable* I = Cast<IInnInteractable>(Target);
	if (!I) return;

	if (AInnHUD* HUD = GetInnHUD()) HUD->SetPrompt(FText::GetEmpty());
	const bool bFirst = !Talking;
	const bool bContinues = I->Interact(this);
	// 뼈대 모델이면 말 걸 때 인사, 이어지는 대사마다 말하기 동작
	if (UInnMotion* M = Target->FindComponentByClass<UInnMotion>()) M->PlayOnce(bFirst ? FName("Greet") : FName("Talk"));
	if (!bContinues) { LastClosed = Target; ClosedAt = GetWorld()->GetTimeSeconds(); }
	Talking = bContinues ? Target : nullptr;
}

// 밤에 웅크리면 요괴 눈에 잘 안 띈다 (InnMotion::Hunt)
void AInnCharacter::CrouchOn() { Crouch(); }
void AInnCharacter::CrouchOff() { UnCrouch(); }

void AInnCharacter::OnGreet()
{
	UInnMotion::GreetAround(this);
	if (AInnHUD* H = GetInnHUD()) H->Toast(FText::FromString(TEXT("고개 숙여 인사했다.")), 1.5f);
	// 1인칭: 인사할 때 시선이 살짝 아래로
	AddControllerPitchInput(6.f);
}

// 시험용: N = 낮/밤 바로 넘기기 (콘솔이 안 먹는 패키징판에서도)
// 시험용: F3 = 프레임(ms)·FPS·내부 해상도 표시 (Iris Xe 성능 확인용)
void AInnCharacter::ToggleStats()
{
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		PC->ConsoleCommand(TEXT("stat fps")); PC->ConsoleCommand(TEXT("stat unit"));
		PC->ConsoleCommand(TEXT("r.ScreenPercentage"));   // 로그에 현재 내부 해상도 비율
	}
}

void AInnCharacter::SkipTime() { AInnDayNight::Skip(); }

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
