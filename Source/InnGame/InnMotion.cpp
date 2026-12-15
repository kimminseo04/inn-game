#include "InnMotion.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"

UInnMotion::UInnMotion()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UInnMotion::BeginPlay()
{
	Super::BeginPlay();
	bBath = Role=="Reed" || Role=="Stone" || Role=="Petal";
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
