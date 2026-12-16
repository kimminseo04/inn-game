#include "InnStory.h"
#include "InnCase.h"
#include "InnHUD.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"

int32 InnStory::Current(const UObject* Ctx)
{
	const UGameInstance* GI = UGameplayStatics::GetGameInstance(Ctx);
	const UInnCaseSubsystem* C = GI ? GI->GetSubsystem<UInnCaseSubsystem>() : nullptr;
	if (!C) return 0;
	int32 N = 0;
	for (const FStage& S : Stages())
	{
		for (const FName& Id : S.Needs) if (!C->HasClue(Id)) return N;
		++N;
	}
	return N;
}

AInnGate::AInnGate()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	Block = CreateDefaultSubobject<UBoxComponent>(TEXT("Block"));
	Block->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	RootComponent = Block;
	Near = CreateDefaultSubobject<UBoxComponent>(TEXT("Near"));
	Near->SetupAttachment(Block);
	Near->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Rope = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rope"));
	Rope->SetupAttachment(Block);
	Rope->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded()) Rope->SetStaticMesh(Cube.Object);
}

void AInnGate::Setup(const FVector& Size)
{
	Block->SetBoxExtent(Size * 0.5f);
	Near->SetBoxExtent(Size * 0.5f + FVector(120.f));
	// 임시 표시: 허리 높이의 붉은 금줄 (GPT 디자인이 오면 교체)
	Rope->SetRelativeLocation(FVector(0, 0, -Size.Z*0.5f + 95.f));
	Rope->SetRelativeScale3D(FVector(FMath::Max(Size.X, 4.f), FMath::Max(Size.Y, 4.f), 4.f) / 100.f);
	if (UMaterialInstanceDynamic* M = Rope->CreateDynamicMaterialInstance(0))
		M->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.5f, 0.05f, 0.04f));
}

void AInnGate::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bOpen) return;
	if (InnStory::Current(this) >= OpensAtStage)
	{
		bOpen = true;
		Block->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rope->SetVisibility(false);
		return;
	}
	APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	const float Now = GetWorld()->GetTimeSeconds();
	if (P && Near->IsOverlappingActor(P) && Now - Said > 6.f)
	{
		Said = Now;
		if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
			if (AInnHUD* H = Cast<AInnHUD>(PC->GetHUD())) H->Toast(Reason, 3.f);
	}
}
