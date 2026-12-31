#include "InnWorld.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static FLinearColor Color3(const TArray<TSharedPtr<FJsonValue>>& A, int32 From = 0)
{
	return FLinearColor(static_cast<float>(A[From]->AsNumber()), static_cast<float>(A[From + 1]->AsNumber()), static_cast<float>(A[From + 2]->AsNumber()));
}

bool FInnWorld::Load(const FString& File)
{
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) return false;
	for (const auto& M : Root->GetObjectField(TEXT("materials"))->Values)
	{
		const TSharedPtr<FJsonObject> O = M.Value->AsObject();
		FInnLook& L = Looks.Add(FString(*M.Key));
		L.Tex = O->GetStringField(TEXT("tex"));
		L.Color = Color3(O->GetArrayField(TEXT("color")));
		L.Rough = static_cast<float>(O->GetNumberField(TEXT("rough")));
		L.Metal = static_cast<float>(O->GetNumberField(TEXT("metal")));
	}
	for (const auto& P : Root->GetObjectField(TEXT("places"))->Values)
	{
		const TSharedPtr<FJsonObject> O = P.Value->AsObject();
		FInnPlace& D = Places.Add(FString(*P.Key));
		D.Light = static_cast<float>(O->GetNumberField(TEXT("light")));
		D.Around = static_cast<float>(O->GetNumberField(TEXT("around")));
		D.Mean = static_cast<float>(O->GetNumberField(TEXT("mean")));
		double Sky = 1;
		if (O->TryGetNumberField(TEXT("sky"), Sky)) D.Sky = static_cast<float>(Sky);
		const TArray<TSharedPtr<FJsonValue>>& Mood = O->GetArrayField(TEXT("mood"));
		D.Exposure = static_cast<float>(Mood[0]->AsNumber());
		D.Fog = Color3(Mood[1]->AsArray());
		D.Fog.A = static_cast<float>(Mood[2]->AsNumber());
		D.FogDensity = static_cast<float>(Mood[3]->AsNumber());
		for (const auto& G : O->GetObjectField(TEXT("glow"))->Values) D.Glow.Add(FString(*G.Key), Color3(G.Value->AsArray()));
		const TSharedPtr<FJsonObject>* Paint = nullptr;
		if (O->TryGetObjectField(TEXT("paint"), Paint)) for (const auto& G : (*Paint)->Values) D.Paint.Add(FString(*G.Key), Color3(G.Value->AsArray()));
		auto Axis = [&O](const TCHAR* Name, TArray<double>& Out) { for (const TSharedPtr<FJsonValue>& V : O->GetArrayField(Name)) Out.Add(V->AsNumber()); };
		Axis(TEXT("xs"), D.Xs); Axis(TEXT("ys"), D.Ys); Axis(TEXT("zs"), D.Zs);
		const TArray<TSharedPtr<FJsonValue>>& All = O->GetArrayField(TEXT("probes"));
		if (All.Num() != D.Xs.Num() * D.Ys.Num() * D.Zs.Num() * 18) return false;
		for (int32 I = 0; I < All.Num(); I += 3) { const FLinearColor C = Color3(All, I); D.Probes.Add(FVector3f(C.R, C.G, C.B)); }
	}
	return Looks.Num() > 0 && Places.Num() > 0;
}

void FInnPlace::Sample(double X, double Y, double Z, FLinearColor Out[6]) const
{
	auto Find = [](const TArray<double>& A, double V, int32& I, float& T)
	{
		const double F = FMath::Clamp((V - A[0]) / (A[1] - A[0]), 0., A.Num() - 1.0001);
		I = static_cast<int32>(F);
		T = static_cast<float>(F - I);
	};
	int32 Ix, Iy, Iz;
	float Tx, Ty, Tz;
	Find(Xs, X, Ix, Tx); Find(Ys, Y, Iy, Ty); Find(Zs, Z, Iz, Tz);
	for (int32 S = 0; S < 6; ++S)
	{
		FVector3f Sum(0, 0, 0);
		for (int32 K = 0; K < 8; ++K)
		{
			const int32 Dx = K & 1, Dy = (K >> 1) & 1, Dz = K >> 2;
			const float W = (Dx ? Tx : 1 - Tx) * (Dy ? Ty : 1 - Ty) * (Dz ? Tz : 1 - Tz);
			Sum += Probes[(((Iz + Dz) * Ys.Num() + Iy + Dy) * Xs.Num() + Ix + Dx) * 6 + S] * W;
		}
		Out[S] = FLinearColor(Sum.X, Sum.Y, Sum.Z);
	}
}
