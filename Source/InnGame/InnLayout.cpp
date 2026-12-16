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
		R("Entrance", 0,     0,    0, 600, 800,  true, false, false, false),
		R("Hall",     0,   900,    0, 1200, 1000, true, true, true,  true),
		R("Bath",     0,  2200,    0, 1400, 1400, false, true, false, false),
		R("Kitchen",  0,   900, 800, 800,  600, false, false, false, true),
		R("Corridor1",0,   900, -650, 1200, 300, false, false, true,  true),
		R("StairFoot",0,900,-1000,300,400,true,false,true,false),
		R("StairHead",1,1700,-1000,300,400,false,true,true,false),
		R("TeaGallery",1,1700,-475,300,650,false,false,true,true),
		R("WestWalk",1,500,0,600,300,true,false,true,true),
		R("Corridor2",1,1100,0,600,300,true,true,true,true),
		R("EastWalk",1,1700,0,600,300,false,true,true,true),
		R("Room5",    1,   500,  450, 600,  600, false, false, false, true, 0),
		R("Room6",    1,  1100,  450, 600,  600, false, false, false, true, 0),
		R("Room7",    1,  1700,  450, 600,  600, false, false, false, true, 1),
		R("Room8",    1,   500, -450, 600,  600, false, false, true,  false, 2),
		R("Room9",    1,  1100, -450, 600,  600, false, false, true,  false, 3),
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
		const float HX = Room.Size.X * PlanScale * 0.5f, HY = Room.Size.Y * PlanScale * 0.5f;
		const FVector C = PlanPoint(Room.Center.X, Room.Center.Y, 0);

		AddBox(FVector(C.X, C.Y, Z0 - WallThickness * 0.5f), FVector(2*HX, 2*HY, WallThickness)); // 바닥
		// 천장: 위층 바닥과 겹치지 않게 살짝 아래 + 짙은 나무 들보 (GPT 피드백: 천장)
		AddBox(FVector(C.X, C.Y, Z0 + WallHeight - 3.f), FVector(2*HX, 2*HY, 6.f));
		{
			const bool bAcrossY = HX >= HY; // 들보는 짧은 변 방향으로 건다
			const float Long = bAcrossY ? 2*HX : 2*HY;
			const int32 N = FMath::Max(1, FMath::FloorToInt(Long / 160.f));
			for (int32 I = 1; I < N; ++I)
			{
				const float T = -Long*0.5f + I*Long/N;
				const FVector P = bAcrossY ? FVector(C.X+T, C.Y, 0) : FVector(C.X, C.Y+T, 0);
				const FVector S = bAcrossY ? FVector(16.f, 2*HY, 20.f) : FVector(2*HX, 16.f, 20.f);
				AddBox(FVector(P.X, P.Y, Z0 + WallHeight - 16.f), S);
			}
		}
		const FVector NW(C.X + HX, C.Y - HY, 0), NE(C.X + HX, C.Y + HY, 0);
		const FVector SW(C.X - HX, C.Y - HY, 0), SE(C.X - HX, C.Y + HY, 0);
		if (Room.Name == "Bath" && Room.Floor == 0)
		{
			// Raised bath blockouts. Keep the central aisle and perimeter clear.
			auto Bath = [&](double X, double Y, double Width, double Depth)
			{
				const FVector P = C + PlanPoint(X,Y,0);
				AddBox(P + FVector(0,0,24), PlanPoint(Width,Depth,48));
				for (int32 Side : {-1,1})
				{
					AddBox(P + PlanPoint(Side*Width/2,0,55), PlanPoint(12,Depth+12,14));
					AddBox(P + PlanPoint(0,Side*Depth/2,55), PlanPoint(Width,12,14));
				}
			};
			Bath(-300,-360,380,430);
			Bath(250,-365,270,280);
			Bath(250,365,270,280);
			Bath(-300,350,330,320);
		}
		// The hall and bath share one observation window, including both wall layers.
		auto WindowWall = [&](FVector A, FVector B)
		{
			FVector L(A.X,-340*PlanScale,0), R(A.X,-200*PlanScale,0);
			AddWall(A,L,Z0,false);
			AddWall(R,B,Z0,false);
			AddBox(FVector(A.X,-270*PlanScale,Z0+48),FVector(WallThickness,140*PlanScale,96));
			AddBox(FVector(A.X,-270*PlanScale,Z0+(WallHeight+230)/2),FVector(WallThickness,140*PlanScale,WallHeight-230));
		};
		if (Room.Name=="Hall" || Room.Name=="Bath")
		{
			const bool Hall = Room.Name=="Hall";
			const FVector A = Hall ? NW : SW;
			const FVector B = Hall ? NE : SE;
			const FVector Edge(A.X,-170*PlanScale,0);
			WindowWall(A,Edge);
			AddWall(Edge,FVector(A.X,170*PlanScale,0),Z0,true);
			AddWall(FVector(A.X,170*PlanScale,0),B,Z0,false);
			if (Hall) AddWall(SW,SE,Z0,Room.bDoorS);
			else AddWall(NW,NE,Z0,Room.bDoorN);
		}
		else
		{
			AddWall(NW, NE, Z0, Room.bDoorN);
			AddWall(SW, SE, Z0, Room.bDoorS);
		}
		if (Room.Name=="StairFoot")
		{
			const float Rise = WallHeight + WallThickness;
			const int32 Steps = FMath::CeilToInt(Rise/18.f);
			const double Run = 500.*PlanScale/Steps;
			for (int32 I=0; I<Steps; ++I)
			{
				const float Top = (I+1)*Rise/Steps;
				AddBox(FVector(1050*PlanScale+(I+.5)*Run,-1000*PlanScale,Top/2),FVector(Run,400*PlanScale,Top));
				for (int32 Sign : {-1,1})
					AddBox(FVector(1050*PlanScale+(I+.5)*Run,(-1000+Sign*195)*PlanScale,Top+55),FVector(Run,14,110));
			}
		}
		AddWall(SE, NE, Z0, Room.bDoorE);
		AddWall(SW, NW, Z0, Room.bDoorW);
	}
}
