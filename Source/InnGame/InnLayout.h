#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InnLayout.generated.h"

class UInstancedStaticMeshComponent;

// 방 하나. 위치와 크기는 cm, 문은 벽 가운데에 뚫린다.
USTRUCT(BlueprintType)
struct FInnRoom
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FName Name;
	UPROPERTY(EditAnywhere) int32 Floor = 0;
	UPROPERTY(EditAnywhere) FVector2D Center = FVector2D::ZeroVector;
	UPROPERTY(EditAnywhere) FVector2D Size = FVector2D(600.f, 600.f);
	// 문 방향: 북(+X), 남(-X), 동(+Y), 서(-Y)
	UPROPERTY(EditAnywhere) bool bDoorN = false;
	UPROPERTY(EditAnywhere) bool bDoorS = false;
	UPROPERTY(EditAnywhere) bool bDoorE = false;
	UPROPERTY(EditAnywhere) bool bDoorW = false;
	// 이 방이 사건 중심인 챕터 번호 (0 = 없음)
	UPROPERTY(EditAnywhere) int32 Chapter = 0;
	// 위가 뚫린 방(천장 없음: 2층까지 트인 홀), 아래가 뚫린 방(바닥 없음: 발코니/계단 구멍은 따로 만든다)
	UPROPERTY(EditAnywhere) bool bOpenAbove = false;
	UPROPERTY(EditAnywhere) bool bOpenBelow = false;
	// 세우지 않을 벽: 1=북 2=남 4=동 8=서 (옆 방 벽이 대신함)
	UPROPERTY(EditAnywhere) uint8 NoWalls = 0;
};

// 여관 실내 전체를 회색 상자로 세운다. 모델이 나오면 같은 배치에 교체한다.
UCLASS()
class AInnLayout : public AActor
{
	GENERATED_BODY()

public:
	AInnLayout();

	UPROPERTY(EditAnywhere, Category = "Inn") TArray<FInnRoom> Rooms;
	UPROPERTY(EditAnywhere, Category = "Inn") float WallHeight = 440.f;
	UPROPERTY(EditAnywhere, Category = "Inn") float WallThickness = 20.f;
	UPROPERTY(EditAnywhere, Category = "Inn") float DoorWidth = 230.f;
	UPROPERTY(EditAnywhere, Category = "Inn") float DoorHeight = 285.f;

	UPROPERTY(EditAnywhere, Category = "Inn", meta=(ClampMin="1.0")) float PlanScale = 1.0f;
	FVector PlanPoint(double X, double Y, double Z) const { return FVector(X*PlanScale,Y*PlanScale,Z); }

	UPROPERTY(EditAnywhere, Category = "Inn") bool bDressInterior = true;
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Blocks;

	void AddBox(const FVector& Center, const FVector& Size);
	void AddWall(const FVector& A, const FVector& B, float Z0, bool bDoor);
	static TArray<FInnRoom> DefaultInn();
};
