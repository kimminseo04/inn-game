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

// docs/art/interior/layout.md (Gemini) 배치. cm, X=북 Y=동, 로비 가운데가 원점.
// 1층: 현관(남) - 로비(2층까지 트인 중앙 홀, 대계단) - 대욕장(북) / 연회장(서) / 주방(동, 지하 계단·뒷문)
// 2층: 홀을 두르는 발코니 복도, 서쪽에 5~9호실. 지하: 보일러실(주방 아래).
TArray<FInnRoom> AInnLayout::DefaultInn()
{
	auto R = [](FName N, int32 F, float X, float Y, float SX, float SY, bool DN, bool DS, bool DE, bool DW, int32 Ch = 0)
	{
		FInnRoom Room; Room.Name = N; Room.Floor = F; Room.Center = FVector2D(X, Y); Room.Size = FVector2D(SX, SY);
		Room.bDoorN = DN; Room.bDoorS = DS; Room.bDoorE = DE; Room.bDoorW = DW; Room.Chapter = Ch;
		return Room;
	};
	TArray<FInnRoom> Out = {
		R("Entrance", 0, -1200,     0,  400,  600, true,  false, false, false),
		R("Hall",     0,     0,     0, 2000, 1600, true,  true,  true,  true),
		R("Bath",     0,  1900,     0, 1800, 1400, false, true,  false, false),
		R("Banquet",  0,     0, -1400, 1600, 1200, false, false, true,  false),
		R("Kitchen",  0,     0,  1300, 1200, 1000, false, false, true,  true),
		R("Boiler",  -1,     0,  1300, 1200, 1000, false, false, false, false),
		R("Gallery",  1,     0,     0, 2000, 1600, false, false, false, false),
		R("Room5",    1,   800, -1100,  400,  600, false, false, true,  false),
		R("Room6",    1,   400, -1100,  400,  600, false, false, true,  false),
		R("Room7",    1,     0, -1100,  400,  600, false, false, true,  false, 1),
		R("Room8",    1,  -400, -1100,  400,  600, false, false, true,  false),
		R("Room9",    1,  -800, -1100,  400,  600, false, false, true,  false),
	};
	for (FInnRoom& Room : Out)
	{
		if (Room.Name == "Hall" || Room.Name == "Boiler") Room.bOpenAbove = true;
		if (Room.Name == "Gallery" || Room.Name == "Kitchen") Room.bOpenBelow = true;
		if (Room.Name == "Gallery") Room.NoWalls = 8;   // 서쪽 벽 = 5~9호실 문 벽
	}
	return Out;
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

		if (!Room.bOpenBelow)
			AddBox(FVector(C.X, C.Y, Z0 - WallThickness * 0.5f), FVector(2*HX, 2*HY, WallThickness)); // 바닥
		// 천장: 위층 바닥과 겹치지 않게 살짝 아래 + 짙은 나무 들보 (GPT 피드백: 천장)
		if (!Room.bOpenAbove)
		{
		AddBox(FVector(C.X, C.Y, Z0 + WallHeight - 3.f), FVector(2*HX, 2*HY, 6.f));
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
		const float Up = WallHeight + WallThickness;   // 한 층 높이
		if (!(Room.NoWalls & 1)) AddWall(NW, NE, Z0, Room.bDoorN);
		if (!(Room.NoWalls & 2)) AddWall(SW, SE, Z0, Room.bDoorS);
		if (Room.Name == "Hall")
		{
			// 대계단: 로비 가운데(X 100→700)에서 2층 북쪽 발코니로 곧게 오른다
			const int32 Steps = FMath::CeilToInt(Up / 18.f);
			const double Run = 600. / Steps;
			for (int32 I = 0; I < Steps; ++I)
			{
				const float Top = (I + 1) * Up / Steps;
				AddBox(FVector(100 + (I + .5) * Run, 0, Top / 2), FVector(Run, 400, Top));
				for (int32 Sign : {-1, 1})
					AddBox(FVector(100 + (I + .5) * Run, Sign * 195, Top + 55), FVector(Run, 14, 110));
			}
		}
		if (Room.Name == "Gallery")
		{
			// 발코니 복도: 홀 둘레 폭 300 바닥 + 안쪽 난간(계단 머리는 비움)
			const float Zf = Z0 - WallThickness * 0.5f, Zr = Z0 + 50.f;
			AddBox(FVector( 850, 0, Zf), FVector(300, 1600, WallThickness));
			AddBox(FVector(-850, 0, Zf), FVector(300, 1600, WallThickness));
			AddBox(FVector(0, -650, Zf), FVector(1400, 300, WallThickness));
			AddBox(FVector(0,  650, Zf), FVector(1400, 300, WallThickness));
			AddBox(FVector( 700, -350, Zr), FVector(8, 300, 100));
			AddBox(FVector( 700,  350, Zr), FVector(8, 300, 100));
			AddBox(FVector(-700,    0, Zr), FVector(8, 1000, 100));
			AddBox(FVector(0, -500, Zr), FVector(1400, 8, 100));
			AddBox(FVector(0,  500, Zr), FVector(1400, 8, 100));
		}
		if (Room.Name == "Kitchen")
		{
			// 주방 바닥 + 북쪽 벽을 따라 지하 보일러실로 내려가는 계단 구멍(X 380~600, Y 850~1750)
			const float Zf = Z0 - WallThickness * 0.5f;
			AddBox(FVector(-110, 1300, Zf), FVector(980, 1000, WallThickness));
			AddBox(FVector(490,  825, Zf), FVector(220, 50, WallThickness));
			AddBox(FVector(490, 1775, Zf), FVector(220, 50, WallThickness));
			// 계단 구멍 서쪽 난간(벽): 옆으로 들어가 철문(2단계)을 우회하지 못하게 (Codex 리뷰)
			AddBox(FVector(375, 1300, 60), FVector(10, 900, 120));
			const int32 Steps = FMath::CeilToInt(Up / 18.f);
			const double Run = 900. / Steps;
			for (int32 I = 0; I < Steps; ++I)
			{
				const float Top = -(I + 1) * Up / Steps;   // 내려갈수록 낮아진다
				AddBox(FVector(490, 850 + (I + .5) * Run, (Top - Up) / 2), FVector(220, Run, Top + Up));
			}
		}
		if (Room.Name == "Boiler")
		{
			// 보일러와 굵은 배관(밤에 숨을 틈)
			AddBox(FVector(-300, 1250, Z0 + 160), FVector(320, 320, 320));
			AddBox(FVector(-300, 1550, Z0 + 330), FVector(40, 300, 40));
			AddBox(FVector(150, 1000, Z0 + 60), FVector(200, 140, 120));   // 석탄함
		}
		if (!(Room.NoWalls & 4)) AddWall(SE, NE, Z0, Room.bDoorE);
		if (!(Room.NoWalls & 8)) AddWall(SW, NW, Z0, Room.bDoorW);
	}
}
