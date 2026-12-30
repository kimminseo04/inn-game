#pragma once
#include "CoreMinimal.h"

// 구운 배경의 자료(world.json): 재질표, 장소마다 빛의 배율과 분위기, 인물이 받을 빛의 표본
struct FInnLook { FString Tex; FLinearColor Color; float Rough = 1, Metal = 0; };

struct FInnPlace
{
	float Light = 1, Around = 1, Sky = 1, Mean = .1f, Exposure = 1, FogDensity = 0;
	FLinearColor Fog;                                  // a는 안개가 가릴 수 있는 최대
	TMap<FString, FLinearColor> Glow, Paint;           // Paint: 이 장소에서만 재질 색에 곱하는 값
	TArray<double> Xs, Ys, Zs;
	TArray<FVector3f> Probes;                          // [z][y][x][±x ±y ±z]
	void Sample(double X, double Y, double Z, FLinearColor Out[6]) const;
};

struct FInnWorld
{
	TMap<FString, FInnLook> Looks;
	TMap<FString, FInnPlace> Places;
	bool Load(const FString& File);
};
