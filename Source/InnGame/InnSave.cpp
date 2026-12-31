#include "InnSave.h"
#include "Kismet/GameplayStatics.h"

bool FInnDisk::Load(inn::SaveData& Out)
{
	const UInnSave* S = UGameplayStatics::DoesSaveGameExist(Slot, 0) ? Cast<UInnSave>(UGameplayStatics::LoadGameFromSlot(Slot, 0)) : nullptr;
	if (!S || S->NoteKeys.Num() != S->NoteTexts.Num()) return false;
	Out.Level = S->Level;
	Out.Night = S->bNight;
	Out.Notes.clear();
	for (int32 I = 0; I < S->NoteKeys.Num(); ++I) Out.Notes.push_back({TCHAR_TO_UTF8(*S->NoteKeys[I]), TCHAR_TO_UTF8(*S->NoteTexts[I])});
	Out.Tea = S->Tea;
	Out.Oil = S->Oil;
	Out.Unlocked = S->bUnlocked;
	Out.Exposed = S->Exposed;
	Out.Diff = S->Diff;
	Out.Hint = S->Hint;
	for (int32 I = 0; I < 3; ++I) Out.HintSeen[I] = S->HintSeen.IsValidIndex(I) ? S->HintSeen[I] : 0;
	return Out.Valid();
}

void FInnDisk::Save(const inn::SaveData& D)
{
	// 창을 여닫을 때마다 불리므로 바뀐 것이 있을 때만 쓴다
	if (bHasLast && D.Level == Last.Level && D.Night == Last.Night && D.Notes == Last.Notes && D.Tea == Last.Tea && D.Oil == Last.Oil
		&& D.Unlocked == Last.Unlocked && D.Exposed == Last.Exposed && D.Diff == Last.Diff && D.Hint == Last.Hint
		&& D.HintSeen[0] == Last.HintSeen[0] && D.HintSeen[1] == Last.HintSeen[1] && D.HintSeen[2] == Last.HintSeen[2]) return;
	UInnSave* S = NewObject<UInnSave>();
	S->Level = D.Level;
	S->bNight = D.Night;
	for (const auto& N : D.Notes)
	{
		S->NoteKeys.Add(UTF8_TO_TCHAR(N.first.c_str()));
		S->NoteTexts.Add(UTF8_TO_TCHAR(N.second.c_str()));
	}
	S->Tea = D.Tea;
	S->Oil = D.Oil;
	S->bUnlocked = D.Unlocked;
	S->Exposed = D.Exposed;
	S->Diff = D.Diff;
	S->Hint = D.Hint;
	S->HintSeen.Append(D.HintSeen, 3);
	bHasLast = UGameplayStatics::SaveGameToSlot(S, Slot, 0);
	Last = D;
	if (!bHasLast) UE_LOG(LogTemp, Error, TEXT("INN 저장 실패"));
}

void FInnDisk::Clear()
{
	bHasLast = false;
	if (UGameplayStatics::DoesSaveGameExist(Slot, 0)) UGameplayStatics::DeleteGameInSlot(Slot, 0);
}

void FInnDisk::LoadEffects(inn::Effects& Out)
{
	const FString Name = Slot + TEXT("Effects");
	if (!UGameplayStatics::DoesSaveGameExist(Name, 0)) return;
	if (const UInnEffects* S = Cast<UInnEffects>(UGameplayStatics::LoadGameFromSlot(Name, 0))) Out = {S->bSfx, S->bSudden, S->bShake};
}

void FInnDisk::SaveEffects(const inn::Effects& D)
{
	UInnEffects* S = NewObject<UInnEffects>();
	S->bSfx = D.Sfx;
	S->bSudden = D.Sudden;
	S->bShake = D.Shake;
	if (!UGameplayStatics::SaveGameToSlot(S, Slot + TEXT("Effects"), 0)) UE_LOG(LogTemp, Error, TEXT("INN 연출 설정 저장 실패"));
}
