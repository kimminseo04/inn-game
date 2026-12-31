#pragma once
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "InnCore.h"
#include "InnSave.generated.h"

UCLASS()
class UInnSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() int32 Level = 0;
	UPROPERTY() bool bNight = false;
	UPROPERTY() TArray<FString> NoteKeys;
	UPROPERTY() TArray<FString> NoteTexts;
	UPROPERTY() int32 Tea = 0;
	UPROPERTY() int32 Oil = 3;
	UPROPERTY() bool bUnlocked = false;
	UPROPERTY() double Exposed = 0;
	UPROPERTY() int32 Diff = 1;   // 옛 저장에는 없으므로 보통으로 읽힌다
	UPROPERTY() int32 Hint = 3;   // 옛 저장은 3개로 시작
	UPROPERTY() TArray<int32> HintSeen;
};

UCLASS()
class UInnEffects : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() bool bSfx = true;
	UPROPERTY() bool bSudden = true;
	UPROPERTY() bool bShake = true;
};

// 저장 파일은 Saved/SaveGames/<Slot>.sav
class FInnDisk : public inn::Store
{
public:
	FString Slot = TEXT("Inn042");
	virtual bool Load(inn::SaveData& Out) override;
	virtual void Save(const inn::SaveData& Data) override;
	virtual void Clear() override;
	virtual void LoadEffects(inn::Effects& Out) override;
	virtual void SaveEffects(const inn::Effects& Data) override;
private:
	inn::SaveData Last;
	bool bHasLast = false;
};
