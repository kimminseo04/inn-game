#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InnCore.h"
#include "InnMotion.h"
#include "InnSave.h"
#include "InnWorld.h"
#include "InnStage.generated.h"

class SInnScreen;
class UCameraComponent;
class UInnSynth;
class UMaterialInstanceDynamic;
class UPoseableMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTexture2D;

USTRUCT()
struct FInnActor
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TArray<TObjectPtr<UPoseableMeshComponent>> Bodies;   // 가까이, 조금 멀리, 멀리에서 쓰는 같은 몸. 뒤로 갈수록 면이 적다
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Body;              // 지금 보이는 몸
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Label;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Night;         // 어려움 밤의 악몽 가면
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Plate;     // 이름표 재질
	TSharedPtr<inn::Actor> Motion;
	TArray<int32> Bones;            // 움직임 자료의 뼈 → 모델의 뼈
	TArray<FTransform> Rest;        // 모델이 처음 선 자세
	TArray<TPair<int32, FVector>> Soles;   // 발 뼈와 그 뼈에서 본 신발 바닥 귀퉁이
	int32 Head = -1;
	FTransform HeadRest;            // 처음 자세의 머리 자리
	double Gaze = 0;                // 어려움 밤에 이쪽으로 돌아오는 고개
	double Height = .9;             // 골반 높이 (m)
};

// inn::Game을 돌리고 그 상태를 그대로 그린다. 규칙은 여기에 두지 않는다.
UCLASS()
class AInnStage : public AActor
{
	GENERATED_BODY()
public:
	AInnStage();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

private:
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<UInnSynth> Synth;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Screen;
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Built;                 // 장소가 바뀌면 지우는 것
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Walls;        // 배경, 물 재질. 눈 자리와 윤의 등불빛을 매 프레임 받는다
	UPROPERTY() TMap<FString, TObjectPtr<UMaterialInstanceDynamic>> Mats;
	UPROPERTY() TMap<FString, TObjectPtr<UStaticMesh>> Meshes;
	UPROPERTY() TMap<FString, FInnActor> People;
	UPROPERTY() TObjectPtr<USceneComponent> Hand;
	UPROPERTY() TObjectPtr<USceneComponent> Sleeves;
	UPROPERTY() TObjectPtr<USceneComponent> Cup;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Puffs;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Water;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Gate;

	FInnDisk Disk;
	TSharedPtr<inn::Game> Game;
	TSharedPtr<SInnScreen> Hud;
	inn::MotionData Motions;
	FInnWorld World;
	const FInnPlace* Place = nullptr;
	int32 SeenBuild = -1, Missing = 0;
	float SeenHurt = 0;
	bool SeenNight = false;         // 어려움 밤의 모습인가
	double NightClock = 0;

	// 해상도 자동 낮추기 (웹판 adapt와 같은 기준)
	double AdaptTime = 0;
	int32 AdaptFrames = 0, AdaptBad = 0, AdaptGood = 0;
	int32 AdaptStep = 0, AdaptTop = 0, AdaptTrial = 0;   // 지금 단계, 올릴 수 있는 가장 높은 단계, 올려 본 뒤 지켜보는 횟수

	// 시험 재생: -InnReplay=<파일>. Tests/unreal-core/compare.mjs가 만든 입력을 그대로 다시 넣는다
	TArray<FString> Replay;
	int32 ReplayAt = 0, ReplayFrames = 0;
	double HoldLeft = 0, HoldTime = 0, HoldWorst = 0;
	double HoldGame = 0, HoldRender = 0, HoldRhi = 0, HoldGpu = 0;
	int32 HoldFrames = 0;
	FString HoldName, ShotDir;
	int32 ShotWait = 0;
	bool bAdaptReplay = false;   // -InnAdapt: 속도를 잴 때도 해상도 자동 낮추기를 켠다

	// 에디터 실행에서는 재질이 처음 그려질 때 만들어진다. 다 될 때까지 검은 막으로 가린다
	TSharedPtr<SWidget> Cover;
	int32 WarmCalm = 0;
	double WarmTime = 0;

	UStaticMesh* FindMesh(const FString& Name);
	UTexture2D* FindSign(const inn::Str& Label);
	UMaterialInstanceDynamic* Material(const char* Color, bool bProp = false);
	UStaticMeshComponent* AddMesh(USceneComponent* Parent, const FString& Mesh, UMaterialInterface* Mat, const FTransform& At);
	UStaticMeshComponent* AddPlace(const FString& Name, const FString& Light, const FVector& At);
	UStaticMeshComponent* AddPool(const FTransform& At, const FLinearColor& Deep, float Ripple, float Reach);
	UTexture2D* FindPicture(const FString& Name);
	void Shine(UMaterialInstanceDynamic* M, const FLinearColor Side[6]) const;
	UStaticMeshComponent* AddSign(USceneComponent* Parent, const inn::Str& Label);
	void MakeCast();
	void MakeCup();
	void Rebuild();
	void Paint(double Dt);
	void Move(const FString& Key, FInnActor& A, const inn::Target& T, double Dt);
	void Haunt(const FString& Key, FInnActor& A, const inn::Target& T, double Dt);
	void Step(double Dt);
	void RunReplay(double Dt);
	void ReadPreset();
	bool Warming();
	void Adapt(double Dt);
};
