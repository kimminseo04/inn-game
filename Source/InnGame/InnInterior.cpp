#include "InnLayout.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"

void AInnLayout::BeginPlay()
{
	Super::BeginPlay();
	if (!bDressInterior || !Blocks->GetStaticMesh()) return;
	UStaticMesh* Cube = Blocks->GetStaticMesh();
	UStaticMesh* Round = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!Round) return;
	auto* Base = Cube->GetMaterial(0);
	// 색만 바꾸는 기본 재질(/Game/Materials/M_InnColor, make_materials.py가 만듦). 없으면 큐브 재질(체크무늬)
	if (auto* Plain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_InnColor.M_InnColor"), nullptr, LOAD_NoWarn | LOAD_Quiet))
		Base = Plain;
	if (!Base) return;
	enum EFinish { Frame, Cedar, Honey, Amber, Brass, Jade, Blue, Rose, Milk, Rock, Petal, Plum, Count };
	const FColor Palette[] = {
		{64,32,25},{136,69,43},{158,91,57},{255,185,82},{200,132,60},
		{51,155,130},{49,113,148},{200,116,106},{212,182,131},{95,85,77},{255,180,163},{103,42,61}
	};
	static_assert(UE_ARRAY_COUNT(Palette)==Count);
	// 실사 재질(/Game/Materials/MI_이름, Tools/ue/make_materials.py가 만듦)이 있으면 그것을 쓴다.
	static const TCHAR* FinishName[] = { TEXT("Frame"),TEXT("Cedar"),TEXT("Honey"),TEXT("Amber"),TEXT("Brass"),TEXT("Jade"),
		TEXT("Blue"),TEXT("Rose"),TEXT("Milk"),TEXT("Rock"),TEXT("Petal"),TEXT("Plum") };
	static_assert(UE_ARRAY_COUNT(FinishName)==Count);
	auto Tint = [&](EFinish K) -> UMaterialInterface*
	{
		const FString Path = FString::Printf(TEXT("/Game/Materials/MI_%s.MI_%s"), FinishName[K], FinishName[K]);
		if (auto* Real = LoadObject<UMaterialInterface>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
			return Real;
		auto* Mat = UMaterialInstanceDynamic::Create(Base,this);
		Mat->SetVectorParameterValue(TEXT("Color"),FLinearColor::FromSRGBColor(Palette[K]));
		return Mat;
	};
	Blocks->SetMaterial(0,Tint(Frame));
	// 벽: 아래 1m는 짙은 나무 판벽, 위는 붉은 잔무늬 벽지(GPT 피드백). 바닥·보는 그대로.
	UInstancedStaticMeshComponent* Paper = nullptr;
	if (auto* WallMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/MI_Wallpaper.MI_Wallpaper"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Paper = NewObject<UInstancedStaticMeshComponent>(this);
		Paper->SetupAttachment(Blocks);
		Paper->SetStaticMesh(Cube);
		Paper->SetMaterial(0, WallMat);
		Paper->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Paper->RegisterComponent();
		const int32 N = Blocks->GetInstanceCount();
		for (int32 I = 0; I < N; ++I)
		{
			FTransform T; Blocks->GetInstanceTransform(I, T, false);
			const FVector S = T.GetScale3D() * 100.f, P = T.GetLocation();
			const bool bWall = S.Z > 150.f && FMath::Min(S.X, S.Y) <= WallThickness + 1.f;
			if (!bWall) continue;
			const float Bottom = P.Z - S.Z * 0.5f, Split = Bottom + 100.f;
			const float Top = P.Z + S.Z * 0.5f;
			// 벽지는 벽 양면에 1cm 바깥으로 씌운다(충돌은 원래 벽이 맡음)
			const FVector Skin(S.X + (S.X <= WallThickness + 1.f ? 2.f : 0.f), S.Y + (S.Y <= WallThickness + 1.f ? 2.f : 0.f), Top - Split);
			Paper->AddInstance(FTransform(FRotator::ZeroRotator, FVector(P.X, P.Y, (Split + Top) * 0.5f), Skin / 100.f));
		}
	}
	// Batches share geometry and materials. All movement collision stays on Blocks.
	UInstancedStaticMeshComponent* Batches[Count][2] = {};
	auto Piece = [&](EFinish K,FVector Center,FVector Size,bool Oval=false)
	{
		auto*& Batch = Batches[K][Oval ? 1 : 0];
		if (!Batch)
		{
			Batch = NewObject<UInstancedStaticMeshComponent>(this);
			Batch->SetupAttachment(Blocks);
			Batch->SetStaticMesh(Oval ? Round : Cube);
			Batch->SetMaterial(0,Tint(K));
			// 이동은 막지 않고 카메라만 막는다(등불·소품을 카메라가 뚫지 않게).
			Batch->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Batch->SetCollisionResponseToAllChannels(ECR_Ignore);
			Batch->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
			Batch->SetCanEverAffectNavigation(false);
			Batch->RegisterComponent();
		}
		Batch->AddInstance(FTransform(FRotator::ZeroRotator,Center,Size/100.));
	};
	auto Lamp = [&](FVector P,float Drop,float Bright=1.f)
	{
		Piece(Frame,P+FVector(0,0,Drop*.5),FVector(3,3,Drop));
		Piece(Amber,P,FVector(48,48,61),true);
		for (int32 Sign : {-1,1})
			Piece(Brass,P+FVector(0,0,Sign*28),FVector(33,33,5));
		for (int32 J=-2; J<=2; ++J)
			Piece(Cedar,P+FVector(0,0,J*8),FVector(51-J*J*1.6,51-J*J*1.6,2),true);
		auto* Light = NewObject<UPointLightComponent>(this);
		Light->SetupAttachment(Blocks);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(P-FVector(0,0,43));
		Light->SetLightColor(FLinearColor(1,.78f,.58f));   // 누런 사우나 느낌을 줄임
		Light->SetAttenuationRadius(820.f*FMath::Sqrt(Bright));
		Light->SetIntensity(4800.f*Bright);
		Light->SetCastShadows(Bright >= 3.f);   // 내장 그래픽(Iris Xe): 그림자는 홀의 큰 등불만 (점광 그림자 = 6면 렌더)
		Light->RegisterComponent();
	};
	FRandomStream Grain(1042);
	for (const auto& Room : Rooms)
	{
		const FVector C = PlanPoint(Room.Center.X,Room.Center.Y,Room.Floor*(WallHeight+WallThickness));
		const double W = Room.Size.X*PlanScale, D = Room.Size.Y*PlanScale;
		if (W<100 || D<100) continue;
		const int32 Rows = Room.bOpenBelow ? 0 : FMath::Max(1,FMath::RoundToInt(D/32.));
		const double Pitch = D/Rows;
		for (int32 J=0; J<Rows; ++J)
		{
			double X = -W*.5;
			while (X<W*.5-1)
			{
				const double L = FMath::Min(W*.5-X,static_cast<double>(Grain.FRandRange(200,440)));
				Piece(Grain.RandRange(0,3) ? Cedar : Honey,C+FVector(X+L*.5,(J+.5)*Pitch-D*.5,0),FVector(L-.65,Pitch-.65,1.2));
				X+=L;
			}
		}
		const int32 Bays = FMath::Max(1,FMath::RoundToInt(W/460.));
		for (int32 I=0; I<=Bays; ++I)
		{
			const double X = W*(static_cast<double>(I)/Bays-.5);
			if (!Room.bOpenAbove) Piece(Cedar,C+FVector(X,0,WallHeight-23),FVector(29,D,42));
			for (int32 Sign : {-1,1})
			{
				if (FMath::Abs(X)<DoorWidth*.5+36 && (Sign>0 ? Room.bDoorE : Room.bDoorW)) continue;
				const FVector Post = C+FVector(X,Sign*(D*.5-17),0);
				Piece(Cedar,Post+FVector(0,0,WallHeight*.5),FVector(31,31,WallHeight));
				Piece(Brass,Post+FVector(0,0,39),FVector(34,34,6));
				Piece(Rock,Post+FVector(0,0,16),FVector(40,40,32));
			}
		}
		const int32 NX = FMath::Max(1,FMath::CeilToInt(W/880.));
		const int32 NY = FMath::Max(1,FMath::CeilToInt(D/880.));
		for (int32 I=0; I<NX; ++I)
			for (int32 J=0; J<NY; ++J)
			{
				// 트인 홀: 1층(Hall)엔 천장이 없으니 2층 천장(Gallery)에서 길게 늘어뜨린 큰 등불이 두 층을 함께 비춘다
				if (Room.Name=="Hall") continue;
				const bool Tall = Room.Name=="Gallery";
				Lamp(C+FVector(W*((I+.5)/NX-.5),D*((J+.5)/NY-.5),WallHeight-(Tall ? 360 : 105)),Tall ? 360 : 105,Tall ? 3.f : 1.f);
			}
		if (Room.Name=="Gallery")   // 발코니 아래(1층 로비 가장자리)도 밝게
			for (int32 Sign : {-1,1})
				for (int32 I=-1; I<=1; ++I)
					Lamp(C+FVector(I*650,Sign*650,-(WallHeight+WallThickness)+WallHeight-80),60,1.2f);
		if (Room.Name=="Bath")
		{
			auto Pool = [&](double X,double Y,double A,double B,EFinish K)
			{
				const FVector P = C+PlanPoint(X,Y,49);
				Piece(K,P,PlanPoint(A-8,B-8,1.5));
				for (int32 Side : {-1,1})
				{
					for (double U=-A/2; U<A/2; U+=26)
						Piece(Rock,P+PlanPoint(U,Side*B/2,8),PlanPoint(33,22,Grain.FRandRange(15,25)),true);
					for (double V=-B/2; V<B/2; V+=26)
						Piece(Rock,P+PlanPoint(Side*A/2,V,8),PlanPoint(22,33,Grain.FRandRange(15,25)),true);
				}
				if (K==Rose)
					for (int32 N=0; N<62; ++N)
						Piece(Petal,P+PlanPoint(A*Grain.FRandRange(-.42f,.42f),B*Grain.FRandRange(-.42f,.42f),1.2),FVector(9,6,1.1),true);
			};
			Pool(-300,-360,380,430,Jade);
			Pool(250,-365,270,280,Milk);
			Pool(250,365,270,280,Blue);
			Pool(-300,350,330,320,Rose);
		}
		if (Room.Name=="Hall")
		{
			const FVector Rack = C+PlanPoint(-295,-470,140);
			Piece(Cedar,Rack,FVector(310,20,200));
			for (int32 I=-4; I<=4; ++I)
				for (int32 J=-1; J<=1; ++J)
				{
					const FVector Peg = Rack+FVector(I*32,15,J*57);
					Piece(Brass,Peg,FVector(7,12,7),true);
					Piece(Milk,Peg+FVector(0,4,-21),FVector(17,4,35));
					Piece(Plum,Peg+FVector(0,7,-27),FVector(7,1,7));
				}
		}
	}
}
