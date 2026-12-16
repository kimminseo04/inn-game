#include "InnMotion.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "Kismet/GameplayStatics.h"
#include "InnDayNight.h"
#include "Engine/World.h"

TArray<TWeakObjectPtr<UInnMotion>> UInnMotion::All;

UInnMotion::UInnMotion()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UInnMotion::BeginPlay()
{
	Super::BeginPlay();
	bBath = Role=="Reed" || Role=="Stone" || Role=="Petal";
	{
		const FString File = Role.IsNone() ? TEXT("player") : Role.ToString().ToLower();
		float Floor = 80.f;
		if (auto* C = Cast<ACharacter>(GetOwner())) Floor = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		// 돌아다니는 NPC: 캐릭터가 아닌 사람 역할(목욕 중인 손님은 제외)
		bWanders = !Cast<ACharacter>(GetOwner()) && !bBath && Role != "Stone";
		bSpirit = !Cast<ACharacter>(GetOwner()) && !Role.IsNone() &&
			Role != "Sori" && Role != "Clerk" && Role != "Keeper" && Role != "Boat";
		Home = Goal = GetOwner()->GetActorLocation();
		Rest = FMath::FRandRange(1.f, 4.f);
		All.RemoveAll([](const TWeakObjectPtr<UInnMotion>& W) { return !W.IsValid(); });
		All.Add(this);
		if (TryRig(File, Floor)) return;
	}
	// 원화 기반 모델(/Game/Models, Blender로 만든 glb를 가져온 것)이 있으면 그것을 쓴다.
	{
		const FString File = Role.IsNone() ? TEXT("player") : Role.ToString().ToLower();
		const FString Path = FString::Printf(TEXT("/Game/Models/%s.%s"), *File, *File);
		if (auto* Art = LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			auto* M = NewObject<UStaticMeshComponent>(GetOwner());
			M->SetupAttachment(GetOwner()->GetRootComponent());
			M->SetStaticMesh(Art);
			M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			float Floor = 80.f;
			if (auto* C = Cast<ACharacter>(GetOwner())) Floor = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			M->SetRelativeLocationAndRotation(FVector(0, 0, -Floor), FRotator(0, ModelYaw, 0));
			M->RegisterComponent();
			SetComponentTickEnabled(false);
			return;
		}
	}
	auto* Shape = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!Shape) { SetComponentTickEnabled(false); return; }
	const float Width = Role=="Boat" ? 1.5f : Role=="Stone" ? 1.75f :
		Role=="Reed" ? .68f : Role=="Soot" ? 1.4f : Role=="Fold" ? .8f : 1.f;
	const FColor Coat = Role.IsNone() ? FColor(225,151,42) :
		Role=="Keeper" ? FColor(28,87,90) : Role=="Boat" ? FColor(48,61,82) :
		Role=="Petal" ? FColor(219,112,96) : Role=="Stone" ? FColor(91,87,72) :
		Role=="Reed" ? FColor(126,133,76) : Role=="Soot" ? FColor(81,55,40) : FColor(223,191,141);
	const FColor Face = Role.IsNone() || Role=="Keeper" ? FColor(239,179,131) :
		Role=="Boat" ? FColor(95,127,107) : Coat;
	auto Part = [&](float X,float Y,float Z)
	{
		auto* M = NewObject<UStaticMeshComponent>(GetOwner());
		M->SetupAttachment(GetOwner()->GetRootComponent());
		M->SetStaticMesh(Shape);
		const int32 Index = Parts.Num();
		const bool Leg = Index==3 || Index==4 || Index==6 || Index==7;
		const FColor Dye = Index==1 ? Face : (Leg && Role.IsNone() ? FColor(98,43,67) : Coat);
		if (auto* Fabric = M->CreateDynamicMaterialInstance(0))
			Fabric->SetVectorParameterValue(TEXT("Color"),FLinearColor::FromSRGBColor(Dye));
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetRelativeScale3D(FVector(X,Y,Z)/100.);
		M->RegisterComponent();
		Parts.Add(M);
	};
	Part(29*Width,39*Width,65);
	Part(29*Width,30*Width,Role=="Reed" ? 56.f : Role=="Stone" ? 22.f : 34.f);
	for (int32 I=0; I<2; ++I)
	{
		Part(11,11,53);
		Part(15,15,40);
		Part(12,13,37);
	}
}

void UInnMotion::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt,Type,Fn);
	if (Rig)
	{
		// 속도에 맞춰 서기/걷기/뛰기, 발이 미끄러지지 않게 재생 속도를 맞춘다
		if (OnceLeft > 0) { OnceLeft -= Dt; return; }
		const bool bHunting = bSpirit && Hunt(Dt);
		if (!bHunting && bWanders) Wander(Dt);
		if (!bHunting && ChatLeft > 0) return;   // NPC끼리 대화 중: Wander가 튼 Talk를 덮지 않는다
		const float Speed = (bWanders || bSpirit) ? NpcSpeed : GetOwner()->GetVelocity().Size2D();
		const FName Want = Speed < 15.f ? FName("Idle") : Speed < 300.f ? FName("Walk") : FName("Run");
		UAnimSequence* S = Anims.FindRef(Want);
		if (S && Want != Current) { Rig->PlayAnimation(S, true); Current = Want; }
		if (S) Rig->SetPlayRate(Want == "Walk" ? Speed/210.f : Want == "Run" ? Speed/420.f : 1.f);
		return;
	}
	if (Parts.Num()!=8) return;
	Time += Dt;
	const float Speed = GetOwner()->GetVelocity().Size2D();
	Pace = FMath::FInterpTo(Pace,FMath::Min(1.f,Speed/340.f),Dt,10.f);
	Phase = FMath::Fmod(Phase + Dt*Speed*2.f*PI/165.f,2.f*PI);
	const float Rate = Role=="Stone" ? 1.1f : Role=="Petal" ? 2.6f : Role=="Reed" ? 1.8f : 2.1f;
	const float Breath = FMath::Sin(Time*Rate);
	const float Lift = (bBath ? 3.f : 1.2f)*Breath + 3.f*Pace*FMath::Square(FMath::Sin(Phase));
	const float Base = bBath ? -36.f : Role.IsNone() ? -12.f : -5.f;
	const FVector Hip(0,0,Base+Lift);
	Parts[0]->SetRelativeLocationAndRotation(Hip+FVector(3*Pace,0,27),FRotator(-7*Pace,0,2*Pace*FMath::Sin(Phase)));
	Parts[1]->SetRelativeLocationAndRotation(Hip+FVector(5*Pace,0,72),FRotator(Breath*3,8*Breath,0));
	auto Limb = [&](int32 Index,FVector Start,float Angle,float Length)
	{
		const FRotator R(Angle,0,0);
		const FVector D = R.RotateVector(FVector(0,0,-Length));
		Parts[Index]->SetRelativeLocationAndRotation(Start+D*.5,R);
		return Start+D;
	};
	for (int32 I=0; I<2; ++I)
	{
		const float Side = I ? 1.f : -1.f;
		const float Swing = Side*FMath::Sin(Phase)*Pace;
		const float Step = FMath::Max(0.f,Side*FMath::Cos(Phase))*Pace;
		const int32 K = 2+I*3;
		float Arm = -25*Swing + 3*Breath;
		if (bBath) Arm = 65 + 5*Breath;
		if (Role=="Petal") Arm += Side*20*Breath;
		if (Role=="Fold") Arm = 40+30*Breath;
		if (Role=="Soot") Arm = 50+10*Side*Breath;
		if (Role=="Keeper" && I) Arm = 76 + 8*Breath;
		if (Role=="Clerk" && I) Arm = 38 + 17*FMath::Sin(Time*4);
		Limb(K,Hip+FVector(0,Side*(Role=="Boat"?32:22),47),Arm,53);
		const FVector Knee = Limb(K+1,Hip+FVector(0,9*Side,0),28*Swing+14*Step,40);
		Limb(K+2,Knee,28*Swing-38*Step,36);
	}
}

// /Game/Rigs/<name>/SK + Idle/Walk/Run/Greet/Talk (tools/blender/rig.py → Tools/ue/import_models.py)
bool UInnMotion::TryRig(const FString& File, float Floor)
{
	const FString Dir = FString::Printf(TEXT("/Game/Rigs/%s/"), *File);
	auto* Mesh = LoadObject<USkeletalMesh>(nullptr, *(Dir + TEXT("SK.SK")), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Mesh) { UE_LOG(LogTemp, Warning, TEXT("InnMotion %s: no rig at %sSK, static fallback"), *File, *Dir); return false; }
	for (const TCHAR* A : {TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Greet"), TEXT("Talk")})
		if (auto* S = LoadObject<UAnimSequence>(nullptr, *(Dir + A + TEXT(".") + A), nullptr, LOAD_NoWarn | LOAD_Quiet))
			Anims.Add(A, S);
	if (Anims.Num() < 5) UE_LOG(LogTemp, Warning, TEXT("InnMotion %s: only %d/5 clips"), *File, Anims.Num());
	Rig = NewObject<USkeletalMeshComponent>(GetOwner());
	Rig->SetupAttachment(GetOwner()->GetRootComponent());
	Rig->SetSkeletalMesh(Mesh);
	Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rig->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Rig->SetRelativeLocationAndRotation(FVector(0, 0, -Floor), FRotator(0, ModelYaw, 0));
	Rig->RegisterComponent();
	Current = NAME_None;
	return true;
}

void UInnMotion::PlayOnce(FName Act)
{
	if (!Rig) return;
	if (UAnimSequence* S = Anims.FindRef(Act))
	{
		Rig->SetPlayRate(1.f);   // 걷기 속도에 맞춘 재생 속도가 인사·말하기에 남지 않게
		Rig->PlayAnimation(S, false);
		Current = Act; OnceLeft = S->GetPlayLength();
	}
}

void UInnMotion::Wander(float Dt)
{
	AActor* Me = GetOwner();
	const FVector P = Me->GetActorLocation();
	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	auto Face = [&](FVector Dir, float Rate)
	{
		Dir.Z = 0; if (Dir.IsNearlyZero()) return;
		Me->SetActorRotation(FMath::RInterpTo(Me->GetActorRotation(), Dir.Rotation(), Dt, Rate));
	};
	NpcSpeed = FMath::FInterpTo(NpcSpeed, 0.f, Dt, 6.f);
	if (ChatLeft > 0)
	{
		ChatLeft -= Dt;
		if (AActor* O = ChatWith.Get()) Face(O->GetActorLocation() - P, 4.f);
		if (Current != "Talk" && Anims.Contains("Talk")) { Rig->PlayAnimation(Anims["Talk"], true); Current = "Talk"; }
		if (ChatLeft <= 0) { ChatWith = nullptr; Rest = 1.f; Goal = P; }
		return;
	}
	if ((ChatCheck -= Dt) <= 0)
	{
		ChatCheck = FMath::FRandRange(1.5f, 3.f);
		for (const TWeakObjectPtr<UInnMotion>& W : All)
		{
			UInnMotion* O = W.Get();
			if (!O || O == this || !O->IsFree() || !IsFree()) continue;
			if (FVector::Dist2D(O->GetOwner()->GetActorLocation(), P) > 200.f || FMath::FRand() > 0.5f) continue;
			const float T = FMath::FRandRange(4.f, 8.f);
			ChatLeft = O->ChatLeft = T; ChatWith = O->GetOwner(); O->ChatWith = Me;
			return;
		}
	}
	if (Player && FVector::Dist2D(Player->GetActorLocation(), P) < 170.f)
	{
		Face(Player->GetActorLocation() - P, 4.f);   // 주인공이 다가오면 멈추고 바라본다
		return;
	}
	if (Rest > 0) { Rest -= Dt; return; }
	const FVector To = Goal - P;
	if (To.Size2D() < 12.f)
	{
		const FVector2D R = FVector2D(FMath::FRandRange(-1.f,1.f), FMath::FRandRange(-1.f,1.f)).GetSafeNormal() * FMath::FRandRange(40.f,140.f);
		Goal = Home + FVector(R.X, R.Y, 0);
		Rest = FMath::FRandRange(2.f, 6.f);
		return;
	}
	const float V = 70.f;
	FHitResult Hit;
	Me->SetActorLocation(P + To.GetSafeNormal2D() * V * Dt, true, &Hit);
	if (Hit.bBlockingHit) { Goal = P; Rest = 1.f; return; }   // 막히면 쉬었다 다른 곳으로
	NpcSpeed = V;   // 위에서 0으로 보간한 값에 다시 보간하면 실제보다 느리게 재생돼 미끄러진다
	Face(To, 3.f);
}

void UInnMotion::GreetAround(AActor* From, float Radius)
{
	if (!From) return;
	if (UInnMotion* Mine = From->FindComponentByClass<UInnMotion>()) Mine->PlayOnce("Greet");
	for (const TWeakObjectPtr<UInnMotion>& W : All)
	{
		UInnMotion* O = W.Get();
		if (!O || O->GetOwner() == From) continue;
		AActor* A = O->GetOwner();
		const FVector D = From->GetActorLocation() - A->GetActorLocation();
		if (D.Size2D() > Radius) continue;
		A->SetActorRotation(FRotator(0, D.Rotation().Yaw, 0));
		O->ChatLeft = 0; O->PlayOnce("Greet");
	}
}

bool UInnMotion::Hunt(float Dt)
{
	// 신분이 드러나면 낮에도 쫓는다
	if (AInnDayNight::Night() < 0.5f && !AInnDayNight::bExposed) { Alert = 0; Search = 0; return false; }
	AActor* Me = GetOwner();
	ACharacter* Player = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player) return false;
	const FVector P = Me->GetActorLocation(), Q = Player->GetActorLocation();
	const float Dist = FVector::Dist2D(P, Q);
	const bool bLow = Player->bIsCrouched;
	const float Sight = bLow ? 280.f : 900.f;
	// 앞쪽 120도 + 벽에 가리지 않으면 본다. 뛰는 발소리는 뒤에서도 들린다.
	const FVector To = (Q - P).GetSafeNormal2D();
	const bool bFront = FVector::DotProduct(Me->GetActorForwardVector().GetSafeNormal2D(), To) > 0.5f;
	const bool bLoud = !bLow && Player->GetVelocity().Size2D() > 300.f && Dist < 600.f;
	bool bSee = false;
	if (Dist < Sight && (bFront || bLoud))
	{
		FHitResult Hit; FCollisionQueryParams Q2; Q2.AddIgnoredActor(Me); Q2.AddIgnoredActor(Player);
		bSee = !GetWorld()->LineTraceSingleByChannel(Hit, P + FVector(0,0,130), Q + FVector(0,0,50), ECC_Visibility, Q2);
	}
	Alert = FMath::Clamp(Alert + (bSee ? Dt*1.5f : -Dt*0.25f), 0.f, 1.f);
	if (bSee) { LastSeen = Q; Search = 6.f; }
	else Search -= Dt;
	if (Alert <= 0.05f && Search <= 0.f)
	{
		NpcSpeed = FMath::FInterpTo(NpcSpeed, 0.f, Dt, 4.f);
		return false;   // 못 봤으면 평소처럼 서성인다
	}
	// 보이면 주인공에게, 놓쳤으면 마지막으로 본 곳으로
	const FVector Target = bSee ? Q : LastSeen;
	const FVector Dir = (Target - P).GetSafeNormal2D();
	const float V = bSee && Alert > 0.6f ? 250.f : 120.f;   // 주인공 걷기 210, 뛰기 420
	if (FVector::Dist2D(Target, P) > 30.f) Step(Dir, V, Dt);
	else if (!bSee) Me->AddActorWorldRotation(FRotator(0, 90.f*Dt, 0));   // 두리번거린다
	if (Dist < 85.f && bSee) { AInnDayNight::Caught(Player); Alert = 0; Search = 0; }
	return true;
}

void UInnMotion::Step(const FVector& Dir, float V, float Dt)
{
	AActor* Me = GetOwner();
	FHitResult Hit;
	Me->SetActorLocation(Me->GetActorLocation() + Dir * V * Dt, true, &Hit);
	if (Hit.bBlockingHit)
	{
		// 벽을 따라 미끄러진다
		const FVector Slide = FVector::VectorPlaneProject(Dir, Hit.ImpactNormal).GetSafeNormal2D();
		Me->SetActorLocation(Me->GetActorLocation() + Slide * V * Dt, true);
	}
	Me->SetActorRotation(FMath::RInterpTo(Me->GetActorRotation(), FRotator(0, Dir.Rotation().Yaw, 0), Dt, 6.f));
	NpcSpeed = V;
}
