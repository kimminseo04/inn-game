#include "InnCase.h"

void UInnCaseSubsystem::StartCase(UInnCaseData* InData)
{
	Data = InData;
	bSolved = false;
	Found.Reset();
	Order.Reset();
	UsedContradictions.Reset();
	Lanterns = Data ? Data->Lanterns : 0;
}

bool UInnCaseSubsystem::AddClue(FName Id)
{
	if (Finished() || Id.IsNone() || Found.Contains(Id) || !FindClue(Id)) return false;
	Found.Add(Id);
	Order.Add(Id);
	return true;
}

const FInnClue* UInnCaseSubsystem::FindClue(FName Id) const
{
	return Data ? Data->Clues.FindByPredicate([Id](const FInnClue& C) { return C.Id == Id; }) : nullptr;
}

bool UInnCaseSubsystem::Present(FName TestimonyId, FName ClueId, FText& OutReaction)
{
	OutReaction = FText::GetEmpty();
	if (Finished() || !Data || !Found.Contains(ClueId)) return false;
	for (const FInnContradiction& C : Data->Contradictions)
	{
		if (C.TestimonyId == TestimonyId && C.ClueId == ClueId)
		{
			OutReaction = C.Reaction;
			if (!UsedContradictions.Contains(TestimonyId))
			{
				UsedContradictions.Add(TestimonyId);
				AddClue(C.RevealsClue);
			}
			return true;
		}
	}
	return false; // 엉뚱한 단서: 반응 없음. 힌트를 주지 않는다.
}

EInnVerdict UInnCaseSubsystem::Accuse(FName Suspect, const TArray<FName>& Evidence)
{
	if (!Data) return EInnVerdict::Wrong;
	if (bSolved) return EInnVerdict::Correct;
	if (Finished()) return EInnVerdict::CaseLost;
	bool bOk = Data->Suspects.Contains(Suspect) && Suspect == Data->Culprit
		&& Evidence.Num() == Data->RequiredClues.Num();
	for (FName Id : Evidence) bOk &= Found.Contains(Id);
	for (FName Need : Data->RequiredClues)
	{
		bOk &= Evidence.Contains(Need);
	}
	if (bOk)
	{
		bSolved = true;
		return EInnVerdict::Correct;
	}

	Lanterns = FMath::Max(0, Lanterns - 1);
	return Lanterns == 0 ? EInnVerdict::CaseLost : EInnVerdict::Wrong;
}
