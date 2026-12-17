#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "InnCase.generated.h"

USTRUCT(BlueprintType)
struct FInnClue
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FName Id;
	UPROPERTY(EditAnywhere) FText Title;
	UPROPERTY(EditAnywhere, meta = (MultiLine = true)) FText Note;
};

// 증언 한 줄과, 그 말이 거짓임을 보여주는 단서.
USTRUCT(BlueprintType)
struct FInnContradiction
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FName TestimonyId;
	UPROPERTY(EditAnywhere) FName ClueId;
	// 모순을 찔렀을 때 새로 얻는 단서(숨겨진 진술 등)
	UPROPERTY(EditAnywhere) FName RevealsClue;
	UPROPERTY(EditAnywhere, meta = (MultiLine = true)) FText Reaction;
};

// 챕터 하나의 사건. GPT 기획을 이 에셋에 채운다.
UCLASS(BlueprintType)
class UInnCaseData : public UPrimaryDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere) int32 Chapter = 1;
	UPROPERTY(EditAnywhere) TArray<FInnClue> Clues;
	UPROPERTY(EditAnywhere) TArray<FInnContradiction> Contradictions;
	UPROPERTY(EditAnywhere) TArray<FName> Suspects;
	UPROPERTY(EditAnywhere) FName Culprit;
	// 지목할 때 함께 내야 하는 결정적 단서. 하나라도 빠지면 오답이다.
	UPROPERTY(EditAnywhere) TArray<FName> RequiredClues;
	// 틀릴 수 있는 횟수. 다 쓰면 나쁜 결말.
	UPROPERTY(EditAnywhere) int32 Lanterns = 3;
};

UENUM(BlueprintType)
enum class EInnVerdict : uint8 { Correct, Wrong, CaseLost };

// 지금 챕터의 단서 수첩과 지목 판정.
UCLASS()
class UInnCaseSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	UFUNCTION(BlueprintCallable) void StartCase(UInnCaseData* Data);
	UFUNCTION(BlueprintCallable) bool AddClue(FName Id);
	UFUNCTION(BlueprintPure) bool HasClue(FName Id) const { return Found.Contains(Id); }

	// 증언 중에 단서를 내밀었을 때. 맞으면 Reaction을 돌려준다.
	bool Present(FName TestimonyId, FName ClueId, FText& OutReaction);

	UFUNCTION(BlueprintCallable) EInnVerdict Accuse(FName Suspect, const TArray<FName>& Evidence);

	const TArray<FName>& FoundOrder() const { return Order; }
	const FInnClue* FindClue(FName Id) const;
	const UInnCaseData* Case() const { return Data; }
	int32 LanternsLeft() const { return Lanterns; }

	bool bSolved = false;
	bool Finished() const { return Data && (bSolved || Lanterns <= 0); }
private:
	UPROPERTY() TObjectPtr<UInnCaseData> Data;
	TSet<FName> Found;
	TArray<FName> Order;
	TSet<FName> UsedContradictions;
	int32 Lanterns = 0;
};
