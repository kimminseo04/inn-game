#include "InnLayout.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

AInnLayout::AInnLayout()
{
	Blocks = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Blocks"));
	RootComponent = Blocks;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded()) Blocks->SetStaticMesh(Cube.Object);
	Rooms = DefaultInn();
}

// 기본 배치(임시). GPT 기획이 나오면 Rooms만 바꾼다.
TArray<FInnRoom> AInnLayout::DefaultInn()
{
	auto R = [](FName N, int32 F, float X, float Y, float SX, float SY, bool DN, bool DS, bool DE, bool DW, int32 Ch = 0)
	{
		FInnRoom Room; Room.Name = N; Room.Floor = F; Room.Center = FVector2D(X, Y); Room.Size = FVector2D(SX, SY);
		Room.bDoorN = DN; Room.bDoorS = DS; Room.bDoorE = DE; Room.bDoorW = DW; Room.Chapter = Ch;
		return Room;
	};
	return {
		// 1층: 현관 - 접객 홀 - 큰 욕탕, 복도 양옆 객실
		R("Entrance", 0,     0,    0, 600, 800,  true, true, false, false),
		R("Hall",     0,   900,    0, 1200, 1000, true, true, true,  true),
		R("Bath",     0,  2000,    0, 1000, 1400, false, true, false, false),
		R("Kitchen",  0,   900, 1000, 800,  600, false, false, false, true),
		R("Corridor1",0,   900, -900, 1200, 300, false, false, true,  true),
		// 2층: 복도와 객실들
		R("Corridor2",1,   900,    0, 1800, 300, false, false, true, true),
		R("Room5",    1,   500,  500, 600,  600, false, false, false, true, 0),
		R("Room6",    1,  1100,  500, 600,  600, false, false, false, true, 0),
		R("Room7",    1,  1700,  500, 600,  600, false, false, false, true, 1),
		R("Room8",    1,   500, -500, 600,  600, false, false, true,  false, 2),
		R("Room9",    1,  1100, -500, 600,  600, false, false, true,  false, 3),
	};
}

void AInnLayout::AddBox(const FVector& Center, const FVector& Size)
{
	// 기본 큐브는 100cm 정육면체
	Blocks->AddInstance(FTransform(FRotator::ZeroRotator, Center, Size / 100.f));
}

void AInnLayout::AddWall(const FVector& A, const FVector& B, float Z0, bool bDoor)
{
	const FVector Dir = (B - A).GetSafeNormal();
	const float Len = FVector::Dist(A, B);
	const bool bAlongX = FMath::Abs(Dir.X) > 0.5f;
	auto Segment = [&](float From, float To, float ZFrom, float ZTo)
	{
		if (To - From < 1.f || ZTo - ZFrom < 1.f) return;
		const FVector Mid = A + Dir * ((From + To) * 0.5f);
		const float L = To - From;
		const FVector Size = bAlongX ? FVector(L, WallThickness, ZTo - ZFrom) : FVector(WallThickness, L, ZTo - ZFrom);
		AddBox(FVector(Mid.X, Mid.Y, Z0 + (ZFrom + ZTo) * 0.5f), Size);
	};

	if (!bDoor || Len <= DoorWidth + 20.f)
	{
		Segment(0.f, Len, 0.f, WallHeight);
		return;
	}
	const float D0 = (Len - DoorWidth) * 0.5f, D1 = D0 + DoorWidth;
	Segment(0.f, D0, 0.f, WallHeight);
	Segment(D1, Len, 0.f, WallHeight);
	Segment(D0, D1, DoorHeight, WallHeight); // 문 위 상인방
}

void AInnLayout::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Blocks->ClearInstances();

	for (const FInnRoom& Room : Rooms)
	{
		const float Z0 = Room.Floor * (WallHeight + WallThickness);
		const float HX = Room.Size.X * 0.5f, HY = Room.Size.Y * 0.5f;
		const FVector C(Room.Center.X, Room.Center.Y, 0.f);

		AddBox(FVector(C.X, C.Y, Z0 - WallThickness * 0.5f), FVector(Room.Size.X, Room.Size.Y, WallThickness)); // 바닥
		const FVector NW(C.X + HX, C.Y - HY, 0), NE(C.X + HX, C.Y + HY, 0);
		const FVector SW(C.X - HX, C.Y - HY, 0), SE(C.X - HX, C.Y + HY, 0);
		AddWall(NW, NE, Z0, Room.bDoorN);
		AddWall(SW, SE, Z0, Room.bDoorS);
		AddWall(SE, NE, Z0, Room.bDoorE);
		AddWall(SW, NW, Z0, Room.bDoorW);
	}
}
