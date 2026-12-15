#pragma once
#include "CoreMinimal.h"

namespace InnLedger
{
	struct FEntry { int32 Number; const TCHAR* Passenger; const TCHAR* Mark; };
	inline constexpr int32 Number = 42;
	inline constexpr FEntry Rows[] = {
		{41, TEXT("은호"), TEXT("해")},
		{42, TEXT("소리"), TEXT("해")},
		{43, TEXT("언니"), TEXT("달")}
	};
	inline constexpr int32 Count = static_cast<int32>(UE_ARRAY_COUNT(Rows));
}
