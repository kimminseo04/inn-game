#include "InnStage.h"
#include "InnNight.h"
#include "InnWounds.h"
#include "InnScreen.h"
#include "InnSynth.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "RenderTimer.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "UnrealClient.h"

namespace
{
// 웹판(미터, y 위, 오른손) → 언리얼(센티미터, z 위, 왼손). 웹의 -z가 언리얼의 앞(+X)이다.
FVector Pos(double X, double Y, double Z) { return FVector(-Z, X, Y) * 100; }

FQuat Turn(double X, double Y, double Z)   // three.js Euler XYZ
{
	const FQuat Qx(FVector(1, 0, 0), X), Qy(FVector(0, 1, 0), Y), Qz(FVector(0, 0, 1), Z);
	const FQuat Q = Qx * Qy * Qz;
	return FQuat(Q.Z, -Q.X, -Q.Y, Q.W);
}

// glTF로 가져온 모델은 웹의 x, z, y가 언리얼의 X, Y, Z가 된다. 그 모델을 웹과 같은 방향으로 세우는 회전
const FQuat Base(FVector::UpVector, UE_DOUBLE_HALF_PI);

FTransform Put(double X, double Y, double Z, double W, double H, double D, double Rx = 0, double Ry = 0, double Rz = 0)
{
	return FTransform(Turn(Rx, Ry, Rz) * Base, Pos(X, Y, Z), FVector(W, D, H));
}

FLinearColor Hex(const char* Code) { return FLinearColor::FromSRGBColor(FColor::FromHex(UTF8_TO_TCHAR(Code))); }
FString SignName(const inn::Str& Label)   // tools/unreal/make_assets.mjs의 이름과 같다
{
	uint32 H = 0x811c9dc5;
	for (const char C : Label) H = (H ^ static_cast<uint8>(C)) * 0x01000193;
	return FString::Printf(TEXT("Sign_%08x"), H);
}

template <class T> TArray<T*> LoadAll(const FString& Folder)
{
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry").Get();
	Registry.ScanPathsSynchronous({Folder});
	TArray<FAssetData> Found;
	Registry.GetAssetsByPath(FName(*Folder), Found, true);
	TArray<T*> Out;
	for (const FAssetData& A : Found) if (A.IsInstanceOf(T::StaticClass())) if (T* Asset = Cast<T>(A.GetAsset())) Out.Add(Asset);
	return Out;
}

// 뼈의 회전을 웹 좌표에서 가져온 모델의 좌표(x, z, y)로
// 밤의 인물 색조 (웹판 paintActor와 같은 색과 세기). 원래 색에 곱한다
FLinearColor Pall(const inn::Str& Key, bool bNight, inn::Difficulty Mode)
{
	if (Key == "Sori" || Mode == inn::Difficulty::Easy) return FLinearColor::White;
	const bool bHard = Mode == inn::Difficulty::Hard;
	const float K = bNight ? (bHard ? .82f : .42f) : (bHard ? .16f : 0.f);
	const TCHAR* Code = Key == "Yeon" ? TEXT("9f888f") : Key == "Dan" ? TEXT("ad8194") : Key == "Mu" ? TEXT("a49378") : Key == "Yun" ? TEXT("927f7f") : TEXT("939799");
	return FMath::Lerp(FLinearColor::White, FLinearColor::FromSRGBColor(FColor::FromHex(Code)), K);
}
FQuat BoneTurn(const inn::Quat& Q) { return FQuat(-Q.X, -Q.Z, -Q.Y, Q.W); }

// 부모를 따라 올라가 구한, 모델 안에서의 뼈 자리
FTransform BoneAt(const FReferenceSkeleton& Ref, const TArray<FTransform>& Local, int32 At)
{
	FTransform T = Local[At];
	for (int32 Up = Ref.GetParentIndex(At); Up >= 0; Up = Ref.GetParentIndex(Up)) T = T * Local[Up];
	return T;
}
}

AInnStage::AInnStage()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;   // 인물 동작 계산보다 먼저
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Synth = CreateDefaultSubobject<UInnSynth>(TEXT("Synth"));
	Synth->SetupAttachment(RootComponent);
	Synth->bAllowSpatialization = false;
}

UStaticMesh* AInnStage::FindMesh(const FString& Name)
{
	if (const TObjectPtr<UStaticMesh>* Had = Meshes.Find(Name)) return *Had;
	const TArray<UStaticMesh*> Found = LoadAll<UStaticMesh>(TEXT("/Game/Inn/Meshes/") + Name);
	if (Found.IsEmpty()) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 도형 없음 %s"), *Name); }
	return Meshes.Add(Name, Found.IsEmpty() ? nullptr : Found[0]);
}

UTexture2D* AInnStage::FindSign(const inn::Str& Label)
{
	const FString Name = SignName(Label);
	UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Inn/Textures/%s.%s"), *Name, *Name));
	if (!T) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 간판 없음 %s"), UTF8_TO_TCHAR(Label.c_str())); }
	return T;
}

// 손과 찻잔, 이름판 재질. 색 이름 하나가 재질 하나다
UMaterialInstanceDynamic* AInnStage::Material(const char* Color, bool bProp)
{
	const FString Name = FString(bProp ? TEXT("prop") : TEXT("")) + UTF8_TO_TCHAR(Color);
	if (const TObjectPtr<UMaterialInstanceDynamic>* Had = Mats.Find(Name)) return *Had;
	const bool bUnlit = Color[0] == '!';
	UMaterialInterface* Parent = LoadObject<UMaterialInterface>(nullptr, bUnlit ? TEXT("/Game/Inn/Materials/M_Unlit.M_Unlit") : TEXT("/Game/Inn/Materials/M_Lit.M_Lit"));
	if (!Parent) ++Missing;
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Parent, this);
	M->SetVectorParameterValue(TEXT("Color"), Hex(bUnlit ? Color + 1 : Color));
	if (bProp) M->SetScalarParameterValue(TEXT("Rough"), .39f);
	return Mats.Add(Name, M);
}

UStaticMeshComponent* AInnStage::AddMesh(USceneComponent* Parent, const FString& Mesh, UMaterialInterface* Mat, const FTransform& At)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetupAttachment(Parent);
	C->SetStaticMesh(FindMesh(Mesh));
	C->SetMaterial(0, Mat);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetRelativeTransform(At);
	C->RegisterComponent();
	return C;
}

UStaticMeshComponent* AInnStage::AddSign(USceneComponent* Parent, const inn::Str& Label)
{
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Unlit.M_Unlit")), this);
	M->SetTextureParameterValue(TEXT("Map"), FindSign(Label));
	return AddMesh(Parent, TEXT("Card"), M, FTransform::Identity);
}

void AInnStage::MakeCast()
{
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectContentDir() / TEXT("Motion/motion.bin"))) || !Motions.Load(Bytes.GetData(), Bytes.Num()))
	{
		++Missing;
		UE_LOG(LogTemp, Error, TEXT("INN 움직임 자료 없음"));
	}
	UMaterialInstanceDynamic* Shade = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Fade.M_Fade")), this);
	Shade->SetTextureParameterValue(TEXT("Map"), LoadObject<UTexture2D>(nullptr, TEXT("/Game/Inn/Textures/Shade.Shade")));
	Shade->SetVectorParameterValue(TEXT("Color"), FLinearColor::Black);   // 그림의 남색은 새 노출에서 바닥보다 밝아 빛나 보인다
	Shade->SetScalarParameterValue(TEXT("Curve"), 1.35f);   // 웹판은 sRGB에서, 언리얼은 선형에서 섞으므로 어둡기를 맞춘다
	const TPair<const TCHAR*, const char*> Names[] = {{TEXT("Yeon"), "연"}, {TEXT("Mu"), "무"}, {TEXT("Dan"), "단"}, {TEXT("Yun"), "윤"}, {TEXT("Sori"), ""}};
	for (const auto& N : Names)
	{
		FInnActor& A = People.Add(N.Key);
		A.Root = NewObject<USceneComponent>(this);
		A.Root->SetupAttachment(RootComponent);
		A.Root->RegisterComponent();
		for (int32 L = 0; L < 3; ++L)
		{
			const TArray<USkeletalMesh*> Found = LoadAll<USkeletalMesh>(FString::Printf(TEXT("/Game/Inn/Cast/%s/L%d"), N.Key, L));
			if (Found.IsEmpty()) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 인물 없음 %s L%d"), N.Key, L); break; }
			UPoseableMeshComponent* B = NewObject<UPoseableMeshComponent>(this);
			B->SetupAttachment(A.Root);
			B->SetSkinnedAssetAndUpdate(Found[0]);
			B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			B->SetCastShadow(false);
			B->SetBoundsScale(1.5f);
			B->SetRelativeRotation(Base);
			B->SetHiddenInGame(L > 0);
			B->RegisterComponent();
			for (int32 I = 0; I < B->GetNumMaterials(); ++I) A.Skins.Add(B->CreateDynamicMaterialInstance(I));
			// 뼈 순서가 다르면 자세를 나눠 쓸 수 없다
			const FReferenceSkeleton& Ref = Found[0]->GetRefSkeleton();
			bool bSame = true;
			if (L) for (int32 I = 0; I < Ref.GetNum() || I < A.Bodies[0]->GetSkinnedAsset()->GetRefSkeleton().GetNum(); ++I)
				bSame &= Ref.IsValidIndex(I) && A.Bodies[0]->GetSkinnedAsset()->GetRefSkeleton().IsValidIndex(I) && Ref.GetBoneName(I) == A.Bodies[0]->GetSkinnedAsset()->GetRefSkeleton().GetBoneName(I);
			if (!bSame) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN %s L%d 뼈 순서가 다름"), N.Key, L); B->DestroyComponent(); break; }
			A.Bodies.Add(B);
		}
		if (A.Bodies.Num())
		{
			A.Body = A.Bodies[0];
			for (const FInnWound& W : InnWounds) if (FString(W.Key) == N.Key) for (UMaterialInstanceDynamic* M : A.Skins) if (M)
			{
				M->SetVectorParameterValue(TEXT("W0"), FLinearColor(W.Center[0], W.Center[1], W.Center[2], static_cast<float>(W.Kind)));
				M->SetVectorParameterValue(TEXT("W1"), FLinearColor(W.Radius[0], W.Radius[1], W.Radius[2], 0));
				M->SetVectorParameterValue(TEXT("W2"), FLinearColor(W.Blood[0], W.Blood[1], W.Blood[2], W.Blood[3]));
				M->SetVectorParameterValue(TEXT("W3"), FLinearColor(W.Stain[0], W.Stain[1], W.Stain[2], W.Stain[3]));
				for (int32 S = 0; S < 8; ++S) M->SetVectorParameterValue(*FString::Printf(TEXT("S%d"), S), FLinearColor(W.Seg[S][0], W.Seg[S][1], W.Seg[S][2], W.Seg[S][3]));
			}

			for (const FInnNight& W : InnNights) if (FString(W.Key) == N.Key)
			{
				for (UMaterialInstanceDynamic* M : A.Skins) if (M) M->SetVectorParameterValue(TEXT("R1"), FLinearColor(W.Blood[0], W.Blood[1], W.Blood[2]));
				const TArray<UStaticMesh*> Mask = LoadAll<UStaticMesh>(FString(TEXT("/Game/Inn/Night/")) + N.Key);
				UTexture2D* Face = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Inn/Night/Tex/%s_mask.%s_mask"), N.Key, N.Key));
				UMaterialInterface* Dark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Night.M_Night"));
				if (Mask.IsEmpty() || !Face || !Dark) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 악몽 가면 없음 %s"), N.Key); continue; }
				UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Dark, this);
				M->SetTextureParameterValue(TEXT("Map"), Face);
				A.Night = NewObject<UStaticMeshComponent>(this);
				A.Night->SetupAttachment(A.Root);
				A.Night->SetStaticMesh(Mask[0]);
				for (int32 I = 0; I < A.Night->GetNumMaterials(); ++I) A.Night->SetMaterial(I, M);
				A.Night->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				A.Night->SetCastShadow(false);
				A.Night->SetHiddenInGame(true);
				A.Night->RegisterComponent();
				A.Skins.Add(M);   // 빛과 둘레 그림을 몸과 똑같이 받는다
			}

			// 뼈를 이름으로 잇고, 두 뼈대의 처음 자세가 정말 같은지 확인한다
			const FReferenceSkeleton& Ref = A.Body->GetSkinnedAsset()->GetRefSkeleton();
			A.Rest = Ref.GetRefBonePose();
			double Off = 0;
			for (const inn::MotionData::Bone& Bone : Motions.Bones)
			{
				const FString Name = UTF8_TO_TCHAR(Bone.Name.c_str());
				int32 At = Ref.FindBoneIndex(FName(*Name));
				if (At < 0) At = Ref.FindBoneIndex(FName(*Name.Replace(TEXT("."), TEXT("_"))));
				A.Bones.Add(At);
				if (At < 0) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN %s 뼈 없음 %s"), N.Key, *Name); continue; }
				Off = FMath::Max(Off, FMath::RadiansToDegrees(A.Rest[At].GetRotation().AngularDistance(BoneTurn(Bone.Bind))));
				if (Bone.Name == "Head") { A.Head = At; A.HeadRest = BoneAt(Ref, A.Rest, At); }
				if (Bone.Name == "Pelvis") A.Height = A.Rest[At].GetTranslation().Size() / 100;
			}
			if (Off > 1) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN %s 뼈대가 %.1f도 어긋남"), N.Key, Off); }
			UE_LOG(LogTemp, Display, TEXT("INN 뼈대 %s 골반 %.3fm 차이 %.2f도"), N.Key, A.Height, Off);
			// 신발 바닥의 네 귀퉁이(골반 높이에 대한 비율은 다섯 명이 같다). 걸을 때 디딘 발을 바닥에 맞추는 데 쓴다
			for (const TCHAR* Foot : {TEXT("Foot.L"), TEXT("Foot.R")})
			{
				int32 At = Ref.FindBoneIndex(Foot);
				if (At < 0) At = Ref.FindBoneIndex(FName(*FString(Foot).Replace(TEXT("."), TEXT("_"))));
				if (At < 0) continue;
				const FTransform Ankle = BoneAt(Ref, A.Rest, At);
				for (const double X : {-.055, .055}) for (const double Z : {-.068, .194})
				{
					const FVector Corner = Ankle.GetTranslation() + FVector(X, Z, 0) * A.Height * 100;
					A.Soles.Emplace(At, Ankle.InverseTransformPosition(FVector(Corner.X, Corner.Y, 0)));
				}
			}
			A.Motion = MakeShared<inn::Actor>(Motions, inn::Str(TCHAR_TO_UTF8(N.Key)), A.Height);
		}
		AddMesh(A.Root, TEXT("Card"), Shade, Put(0, .028, 0, 1.12, .8, 1, -UE_DOUBLE_HALF_PI));
		if (N.Value[0])
		{
			A.Label = AddSign(RootComponent, N.Value);
			A.Plate = Cast<UMaterialInstanceDynamic>(A.Label->GetMaterial(0));
		}
	}
}

void AInnStage::MakeCup()
{
	auto Group = [this](USceneComponent* Parent)
	{
		USceneComponent* C = NewObject<USceneComponent>(this);
		C->SetupAttachment(Parent);
		C->RegisterComponent();
		return C;
	};
	Hand = Group(Camera);
	Sleeves = Group(Hand);
	Cup = Group(RootComponent);
	AddMesh(Cup, TEXT("CupSaucer"), Material("#e7c492", true), Put(0, .006, 0, 1, 1, 1));
	AddMesh(Cup, TEXT("CupBowl"), Material("#93b9ac", true), Put(0, .065, 0, 1, 1, 1));
	AddMesh(Cup, TEXT("CupRim"), Material("#bc8746", true), Put(0, .115, 0, 1, 1, 1));
	AddMesh(Cup, TEXT("CupTea"), Material("#843b13", true), Put(0, .118, 0, 1, 1, 1));
	for (const int32 S : {-1, 1})
	{
		AddMesh(Sleeves, TEXT("Sleeve"), Material("#294656", true), Put(S * .155, -.117, .15, 1, 1, 1, -.9, 0, S * .54));
		AddMesh(Sleeves, TEXT("Ball"), Material("#eab48f", true), Put(S * .094, -.025, .028, .05 * .74, .05 * .59, .05 * 1.24));
		for (int32 I = 0; I < 4; ++I) AddMesh(Sleeves, TEXT("Finger"), Material("#eab48f", true), Put(S * .066, -.016, .038 - I * .021, 1, 1, 1, 0, 0, 1.5));
		AddMesh(Sleeves, TEXT("Thumb"), Material("#f0bf9f", true), Put(S * .087, .008, .043, 1, 1, 1, 1.08));
	}
	for (int32 I = 0; I < 8; ++I)
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Fade.M_Fade")), this);
		M->SetVectorParameterValue(TEXT("Color"), FLinearColor(.2f, .2f, .2f));   // 위와 같은 이유로 김은 옅게
		Puffs.Add(AddMesh(Cup, TEXT("Ball"), M, FTransform::Identity));
	}
}

void AInnStage::BeginPlay()
{
	Super::BeginPlay();
	FString File;
	if (FParse::Value(FCommandLine::Get(), TEXT("InnReplay="), File))
	{
		Disk.Slot = TEXT("InnReplay");   // 사람의 저장은 건드리지 않는다
		Disk.Clear();
		if (!FFileHelper::LoadFileToStringArray(Replay, *File)) UE_LOG(LogTemp, Error, TEXT("INN 재생 파일 없음 %s"), *File);
		ReadPreset();
		bAdaptReplay = FParse::Param(FCommandLine::Get(), TEXT("InnAdapt"));
		ShotDir = FPaths::ProjectSavedDir() / TEXT("InnShots");
	}
	Game = MakeShared<inn::Game>(Disk);
	if (Replay.IsEmpty()) Game->Random = [] { return static_cast<double>(FMath::FRand()); };

	UMaterialInterface* ScreenMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Screen.M_Screen"));
	if (!ScreenMat) ++Missing;
	Screen = UMaterialInstanceDynamic::Create(ScreenMat, this);
	FPostProcessSettings& P = Camera->PostProcessSettings;
	P.AddBlendable(Screen.Get(), 1.f);
	P.bOverride_AutoExposureMethod = true;
	P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true;
	P.AutoExposureBias = 0;

	MakeCast();
	MakeCup();
	if (!World.Load(FPaths::ProjectContentDir() / TEXT("World/world.json"))) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 배경 자료를 읽지 못함")); }
	Synth->Start();

	SAssignNew(Hud, SInnScreen, Game.ToSharedRef());
	Hud->bLocked = !Replay.IsEmpty();
	if (GEngine && GEngine->GameViewport) GEngine->GameViewport->AddViewportWidgetContent(Hud.ToSharedRef(), 10);
	FSlateApplication::Get().SetKeyboardFocus(Hud);
	Step(0);
#if WITH_EDITOR
	GAreScreenMessagesEnabled = false;
	Cover = SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(FLinearColor::Black);
	if (GEngine && GEngine->GameViewport) GEngine->GameViewport->AddViewportWidgetContent(Cover.ToSharedRef(), 20);
#endif
	UE_LOG(LogTemp, Display, TEXT("INN 시작, 빠진 재료 %d"), Missing);
}

void AInnStage::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Hud && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Hud.ToSharedRef());
	if (Cover && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Cover.ToSharedRef());
	Cover.Reset();
	Hud.Reset();
	Super::EndPlay(Reason);
}

void AInnStage::Rebuild()
{
	SeenBuild = Game->BuildId;
	for (auto& C : People) if (C.Value.Motion) C.Value.Motion->Jump();
	for (USceneComponent* C : Built) if (C) C->DestroyComponent();
	Built.Reset();
	Walls.Reset();
	Water = Gate = nullptr;
	const bool bNight = Game->IsNight(), bInn = !Game->LevelIndex();
	const FString Room = bInn ? FString(TEXT("inn")) : FString::Printf(TEXT("p%d"), Game->LevelIndex());
	FString Name = Room;
	if (bInn || Game->LevelIndex() == 3) Name += bNight ? TEXT("_night") : TEXT("_day");
	Place = World.Places.Find(Name);
	if (!Place) { UE_LOG(LogTemp, Error, TEXT("INN 배경 자료 없음 %s"), *Name); return; }

	// 자리와 부딪힘은 규칙이 그대로 정하고, 여기서는 같은 자리에 구운 배경을 세운다
	AddPlace(Room, Name, FVector::ZeroVector);
	if (bInn && !Game->IsUnlocked()) AddPlace(TEXT("door"), TEXT("door"), FVector::ZeroVector);
	if (Game->GatePart >= 0) Gate = AddPlace(TEXT("gate"), TEXT("gate"), FVector::ZeroVector);
	if (bInn) AddPool(Put(-6.2, .3, 1, 2.3, .02, 2.75), bNight ? FLinearColor(.006f, .012f, .012f) : FLinearColor(.03f, .05f, .048f), .03f, 9);
	else Water = AddPool(FTransform::Identity, bNight ? FLinearColor(.0015f, .0035f, .0045f) : FLinearColor(.035f, .055f, .056f), .035f, 40);
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Sky.M_Sky")), this);
		M->SetTextureParameterValue(TEXT("Sky"), FindPicture(bNight ? TEXT("sky_night") : TEXT("sky_day")));
		M->SetScalarParameterValue(TEXT("Scale"), Place->Sky);
		Built.Add(AddMesh(Camera, TEXT("Ball"), M, FTransform(FQuat::Identity, FVector::ZeroVector, FVector(800))));
	}

	const float Dim = Place->Mean * 2.2f;
	for (const inn::Sign& S : Game->Signs)
	{
		UStaticMeshComponent* C = AddSign(RootComponent, S.Text);
		C->SetRelativeTransform(Put(S.X, S.Y, S.Z + (S.Y > 2.5 ? .14 : .13), 1.5, .375, 1));
		if (auto* M = Cast<UMaterialInstanceDynamic>(C->GetMaterial(0))) M->SetVectorParameterValue(TEXT("Color"), FLinearColor(Dim, Dim * .86f, Dim * .66f));
		Built.Add(C);
	}
	for (const auto& C : People) if (C.Value.Plate) C.Value.Plate->SetVectorParameterValue(TEXT("Color"), FLinearColor(Dim, Dim * .88f, Dim * .7f));

	UTexture2D* Around = FindPicture(Name + TEXT("_around"));
	auto Set = [&](UMaterialInstanceDynamic* M)
	{
		if (!M) return;
		M->SetTextureParameterValue(TEXT("Around"), Around);
		M->SetVectorParameterValue(TEXT("K"), FLinearColor(Place->Around, Place->Mean, bNight ? .25f : .5f, 0));
	};
	for (const auto& M : Mats) Set(M.Value);
	for (const auto& C : People) for (UMaterialInstanceDynamic* M : C.Value.Skins) Set(M);
	Screen->SetVectorParameterValue(TEXT("Fog"), Place->Fog);
	Screen->SetScalarParameterValue(TEXT("FogDensity"), Place->FogDensity);
	Screen->SetScalarParameterValue(TEXT("Exposure"), Place->Exposure);
}

UTexture2D* AInnStage::FindPicture(const FString& Name)
{
	UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Inn/World/Tex/%s.%s"), *Name, *Name));
	if (!T) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 배경 그림 없음 %s"), *Name); }
	return T;
}

UStaticMeshComponent* AInnStage::AddPlace(const FString& Name, const FString& Light, const FVector& At)
{
	UStaticMesh* Mesh = nullptr;
	if (const TObjectPtr<UStaticMesh>* Had = Meshes.Find(TEXT("world/") + Name)) Mesh = *Had;
	else
	{
		const TArray<UStaticMesh*> Found = LoadAll<UStaticMesh>(TEXT("/Game/Inn/World/") + Name);
		Mesh = Found.IsEmpty() ? nullptr : Found[0];
		Meshes.Add(TEXT("world/") + Name, Mesh);
	}
	if (!Mesh) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 배경 모형 없음 %s"), *Name); return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetRelativeTransform(FTransform(Base, At));
	UMaterialInterface* Parent = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_World.M_World"));
	UTexture2D *Shadow = FindPicture(Light + TEXT("_light")), *Around = nullptr;
	for (const auto& P : World.Places) if (&P.Value == Place) Around = FindPicture(P.Key + TEXT("_around"));
	const bool bInn = !Game->LevelIndex();
	const TArray<FStaticMaterial>& Slots = Mesh->GetStaticMaterials();
	for (int32 I = 0; I < Slots.Num(); ++I)
	{
		FString Slot = Slots[I].MaterialSlotName.ToString();
		const FInnLook* L = World.Looks.Find(Slot);
		if (!L) for (const auto& Each : World.Looks) if (Slot.EndsWith(TEXT("_") + Each.Key) || Slots[I].ImportedMaterialSlotName.ToString() == Each.Key) { L = &Each.Value; Slot = Each.Key; break; }
		if (!L) { ++Missing; UE_LOG(LogTemp, Error, TEXT("INN 배경 재질 없음 %s %s"), *Name, *Slot); continue; }
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Parent, this);
		M->SetTextureParameterValue(TEXT("Map"), FindPicture(L->Tex + TEXT("_a")));
		M->SetTextureParameterValue(TEXT("Relief"), FindPicture(L->Tex + TEXT("_n")));
		M->SetTextureParameterValue(TEXT("Light"), Shadow);
		M->SetTextureParameterValue(TEXT("Around"), Around);
		const FLinearColor* Tint = Place->Paint.Find(Slot);
		M->SetVectorParameterValue(TEXT("Color"), Tint ? L->Color * *Tint : L->Color);
		const FLinearColor* G = Place->Glow.Find(Slot);
		M->SetVectorParameterValue(TEXT("Glow"), G ? *G : FLinearColor::Black);
		const bool bSelf = Slot == TEXT("lamp") || Slot == TEXT("ember") || Slot == TEXT("houselit") || Slot == TEXT("moon");   // 스스로 빛나는 것은 그림자 지도가 없다
		M->SetVectorParameterValue(TEXT("K"), FLinearColor(bSelf ? 0 : Place->Light, bSelf ? 0 : Place->Around, L->Rough, L->Metal));
		M->SetVectorParameterValue(TEXT("Room"), bInn ? FLinearColor(8, 2.05f, 8.85f, 0) : FLinearColor(0, 0, 0, 24));
		M->SetVectorParameterValue(TEXT("Mean"), FLinearColor(Place->Mean, .9f, 0, 0));
		C->SetMaterial(I, M);
		Walls.Add(M);
	}
	C->RegisterComponent();
	Built.Add(C);
	return C;
}

UStaticMeshComponent* AInnStage::AddPool(const FTransform& At, const FLinearColor& Deep, float Ripple, float Reach)
{
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Inn/Materials/M_Water.M_Water")), this);
	for (const auto& P : World.Places) if (&P.Value == Place) M->SetTextureParameterValue(TEXT("Around"), FindPicture(P.Key + TEXT("_around")));
	M->SetVectorParameterValue(TEXT("Deep"), Deep);
	M->SetVectorParameterValue(TEXT("K"), FLinearColor(Place->Around * (Game->IsNight() && !Game->LevelIndex() ? .5f : 1), Ripple, Reach, 0));
	UStaticMeshComponent* C = AddMesh(RootComponent, TEXT("Cube"), M, At);
	Built.Add(C);
	Walls.Add(M);
	return C;
}

void AInnStage::Shine(UMaterialInstanceDynamic* M, const FLinearColor Side[6]) const
{
	static const FName Names[] = {TEXT("C0"), TEXT("C1"), TEXT("C2"), TEXT("C3"), TEXT("C4"), TEXT("C5")};
	if (M) for (int32 I = 0; I < 6; ++I) M->SetVectorParameterValue(Names[I], Side[I]);
}

// 규칙이 정한 자리와 방향은 그대로 두고, 그 사이의 몸짓만 만든다
void AInnStage::Move(const FString& Key, FInnActor& A, const inn::Target& T, double Dt)
{
	if (!A.Motion || !A.Body) return;
	const inn::Str Name = TCHAR_TO_UTF8(*Key);
	const bool bGuard = Game->Guard >= 0 && &Game->Targets[Game->Guard] == &T && Game->IsNight();
	inn::Doing Now;
	Now.X = T.X; Now.Z = T.Z; Now.Rot = T.Rot;
	Now.EyeX = Game->PX; Now.EyeY = Game->PY; Now.EyeZ = Game->PZ;
	Now.Look = !Game->IsHidden() && (bGuard ? Game->Alarmed() : FMath::Square(Game->PX - T.X) + FMath::Square(Game->PZ - T.Z) < 3.6 * 3.6);
	Now.Talk = Game->Talking(Name);
	Now.Serve = Name == "Dan" ? FMath::Sin(Game->Serving() * UE_DOUBLE_PI) : 0;
	Now.Low = Game->Mode == inn::Difficulty::Hard;
	A.Motion->Step(Now, Dt);
	// 멀어지면 면이 적은 몸으로 바꾼다. 경계에서 깜박이지 않게 30cm 겹쳐 둔다
	const double Far = FMath::Sqrt(FMath::Square(Game->PX - T.X) + FMath::Square(Game->PZ - T.Z));
	static const double Edge[2] = {3.2, 8};
	int32 Level = FMath::Max(0, A.Bodies.Find(A.Body));
	while (Level < 2 && Far > Edge[Level] + .3) ++Level;
	while (Level > 0 && Far < Edge[Level - 1]) --Level;
	Level = FMath::Min(Level, A.Bodies.Num() - 1);
	if (A.Bodies.IsValidIndex(Level) && A.Body != A.Bodies[Level])
	{
		A.Body = A.Bodies[Level];
		for (int32 L = 0; L < A.Bodies.Num(); ++L) A.Bodies[L]->SetHiddenInGame(L != Level);
	}
	Haunt(Key, A, T, Dt);
	const inn::Point Lean = Game->Lean(Name);
	A.Root->SetRelativeLocationAndRotation(Pos(T.X, 0, T.Z), Turn(0, A.Motion->Yaw, 0) * Turn(Lean.X, 0, Lean.Z));
	if (A.Body->BoneSpaceTransforms.Num() != A.Rest.Num()) return;
	for (int32 I = 0; I < A.Bones.Num() && I < static_cast<int32>(A.Motion->Pose.size()); ++I)
	{
		const int32 At = A.Bones[I];
		if (At < 0) continue;
		FTransform& B = A.Body->BoneSpaceTransforms[At];
		B = A.Rest[At];
		B.SetRotation(BoneTurn(A.Motion->Pose[I]));
		if (Motions.Bones[I].Name == "Pelvis") B.SetTranslation(FVector(A.Motion->Hip[0], A.Motion->Hip[2], A.Motion->Hip[1]) * A.Height * 100);
	}
	// 동작 자료는 다리 길이가 다른 사람의 것이라 몇 cm 뜨거나 잠긴다. 더 낮은 발이 바닥에 닿게 몸을 올리고 내린다
	const USkinnedAsset* Asset = A.Body->GetSkinnedAsset();
	if (Asset && A.Soles.Num())
	{
		const FReferenceSkeleton& Ref = Asset->GetRefSkeleton();
		double Low = UE_DOUBLE_BIG_NUMBER;
		for (const TPair<int32, FVector>& S : A.Soles) Low = FMath::Min(Low, BoneAt(Ref, A.Body->BoneSpaceTransforms, S.Key).TransformPosition(S.Value).Z);
		if (Low > 0) Low = FMath::Max(0., Low - 14 * A.Motion->Run);   // 달릴 때 두 발이 다 뜨는 순간은 그대로 둔다
		for (int32 I = 0; I < A.Bones.Num(); ++I) if (A.Bones[I] >= 0 && Motions.Bones[I].Name == "Pelvis") A.Body->BoneSpaceTransforms[A.Bones[I]].AddToTranslation(FVector(0, 0, -Low));
	}
	A.Body->RefreshBoneTransforms();
	if (SeenNight && A.Night && Asset && A.Head >= 0) A.Night->SetRelativeTransform(A.HeadRest.Inverse() * BoneAt(Asset->GetRefSkeleton(), A.Body->BoneSpaceTransforms, A.Head) * FTransform(Base));
}

// 어려움 밤에만 고개를 비틀고 떤다 (GPT의 nightmare.mjs poseNightmare와 같은 값). 자리와 속도는 바뀌지 않는다
void AInnStage::Haunt(const FString& Key, FInnActor& A, const inn::Target& T, double Dt)
{
	if (!SeenNight || !A.Night) { A.Gaze = 0; return; }
	const FInnNight* W = nullptr;
	for (const FInnNight& Each : InnNights) if (FString(Each.Key) == Key) W = &Each;
	if (!W) return;
	const bool bYun = Key == TEXT("Yun"), bChase = Game->Guard >= 0 && &Game->Targets[Game->Guard] == &T && Game->Alarmed();
	const double Way = FMath::FindDeltaAngleRadians(A.Motion->Yaw, FMath::Atan2(Game->PX - T.X, Game->PZ - T.Z)), Seed = W->Seed, C = NightClock;
	// 이미 이쪽을 보는 동작이면 고개를 두 번 돌리지 않는다
	const bool bLooks = !Game->IsHidden() && (bYun ? bChase : FMath::Square(Game->PX - T.X) + FMath::Square(Game->PZ - T.Z) < 3.6 * 3.6);
	A.Gaze += ((bLooks ? 0 : FMath::Clamp(Way, -.5, .5)) - A.Gaze) * (1 - FMath::Exp(-FMath::Min(Dt, .05) * (bYun ? 7 : 1.8)));
	const double Wave = FMath::Sin(C * .89 + Seed), Tick = FMath::Pow(FMath::Max(0., FMath::Sin(C * 1.32 + Seed * 2)), 18.), Roll = W->Pose[0], Nod = W->Pose[1], Twitch = W->Pose[2];
	auto Turned = [&](const char* Bone, double X, double Y, double Z)
	{
		auto Half = [](double V, int32 Axis) { const double S = FMath::Sin(V / 2); return inn::Quat{Axis == 0 ? S : 0, Axis == 1 ? S : 0, Axis == 2 ? S : 0, FMath::Cos(V / 2)}; };
		for (size_t I = 0; I < A.Motion->Pose.size(); ++I) if (Motions.Bones[I].Name == Bone)
			A.Motion->Pose[I] = inn::Mul(A.Motion->Pose[I], inn::Mul(inn::Mul(Half(X, 0), Half(Y, 1)), Half(Z, 2)));
	};
	Turned("Neck", (bChase ? .10 : Nod * .25) * Wave, A.Gaze * .38, Roll * .32 * Wave);
	Turned("Head", (bChase ? -.18 : -Nod * .49) + Nod * .31 * Wave, A.Gaze * .62 + Twitch * Tick, Roll * (.46 + .54 * FMath::Sin(C * .61 + Seed)) + .055 * Tick);
	if (bYun) Turned("Chest", bChase ? .105 + .04 * FMath::Sin(C * 6.2) : .025, 0, bChase ? .024 * FMath::Sin(C * 4.9) : 0);
}

void AInnStage::Paint(double Dt)
{
	const FQuat Eye = Turn(0, Game->Yaw, 0) * Turn(Game->Pitch, 0, 0) * Turn(0, 0, Game->Roll());
	Camera->SetWorldLocationAndRotation(Pos(Game->PX, Game->PY, Game->PZ), Eye);
	FVector2D View(1600, 900);
	if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(View);
	if (View.Y > 0) Game->ClueAspect = View.X / View.Y;
	if (View.Y > 0) Camera->SetFieldOfView(static_cast<float>(FMath::RadiansToDegrees(2 * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(34.)) * View.X / View.Y))));   // 웹판은 세로 68도
	Screen->SetVectorParameterValue(TEXT("Px"), FLinearColor(static_cast<float>(View.X), static_cast<float>(View.Y), 0.f));
	Screen->SetScalarParameterValue(TEXT("Alarm"), Game->Alarmed() ? (Game->Mode == inn::Difficulty::Easy ? .5f : 1.f) : 0.f);
	// 난이도에 따라 밤의 밝기와 안개만 달라진다 (웹판의 비율). 보통은 그대로다
	const int32 Hard = Game->IsNight() ? static_cast<int32>(Game->Mode) : 1;
	static const float Bright[3] = {1.2f, 1.f, .8f}, Mist[3] = {.82f, 1.f, 1.29f};
	if (Place)
	{
		Screen->SetScalarParameterValue(TEXT("Exposure"), Place->Exposure * Bright[Hard]);
		Screen->SetScalarParameterValue(TEXT("FogDensity"), Place->FogDensity * Mist[Hard]);
	}
	Screen->SetScalarParameterValue(TEXT("Hide"), Game->IsHidden() && !Game->Alarmed() ? 1 : 0);

	// 어려움 밤에만 악몽의 모습이 된다. 보통 밤은 상처만, 쉬움과 낮은 원래 모습이다
	const bool bNightmare = Game->IsNight() && Game->Mode == inn::Difficulty::Hard;
	NightClock += Dt;
	if (bNightmare != SeenNight)
	{
		SeenNight = bNightmare;
		for (const FInnNight& W : InnNights) if (FInnActor* A = People.Find(FString(W.Key))) if (A->Night)
		{
			A->Night->SetHiddenInGame(!bNightmare);
			for (UMaterialInstanceDynamic* M : A->Skins) if (M) M->SetVectorParameterValue(TEXT("R0"), FLinearColor(W.Ash[0], W.Ash[1], W.Ash[2], bNightmare ? 1 : 0));
		}
	}

	for (auto& C : People)
	{
		const inn::Str Key = TCHAR_TO_UTF8(*C.Key);
		const inn::Target* T = nullptr;
		for (const inn::Target& Each : Game->Targets) if (Each.Key == Key) T = &Each;
		C.Value.Root->SetVisibility(T != nullptr, true);
		if (C.Value.Label)
		{
			C.Value.Label->SetVisibility(T && T->LabelOn);
			if (T) C.Value.Label->SetWorldTransform(FTransform(Eye * Base, Pos(T->X, Key == "Yun" ? 2.22 : 2.02, T->Z), FVector(1.65 * .34, 1, .4125 * .5)));
		}
		if (!T) continue;
		Move(C.Key, C.Value, *T, Dt);
	}
	// 상처는 밤에만. 보통은 옅게(1), 어려움은 진하게(2)
	const float Hurt = !Game->IsNight() || Game->Mode == inn::Difficulty::Easy ? 0.f : Game->Mode == inn::Difficulty::Hard ? 2.f : 1.f;
	if (Hurt != SeenHurt)
	{
		SeenHurt = Hurt;
		for (const FInnWound& W : InnWounds) if (const FInnActor* A = People.Find(FString(W.Key))) for (UMaterialInstanceDynamic* M : A->Skins)
			if (M) M->SetVectorParameterValue(TEXT("W1"), FLinearColor(W.Radius[0], W.Radius[1], W.Radius[2], Hurt > 1 ? W.Hard : Hurt > 0 ? W.Normal : 0));
	}
	// 눈 자리와, 밤에 윤이 들고 다니는 등불빛
	FLinearColor Yun(0, -99, 0, 0), YunLight(0, 0, 0, 0);
	if (Game->IsNight() && !Game->LevelIndex()) for (const inn::Target& T : Game->Targets) if (T.Key == "Yun")
	{
		const double A = People[TEXT("Yun")].Motion ? People[TEXT("Yun")].Motion->Yaw : T.Rot;
		Yun = FLinearColor(static_cast<float>(T.X + .5 * FMath::Sin(A)), 1.45f, static_cast<float>(T.Z + .5 * FMath::Cos(A)), 0);
		YunLight = FLinearColor(1.f, .42f, .14f) * static_cast<float>(Game->GlowCandela * .16);
	}
	const FLinearColor EyeAt(static_cast<float>(Game->PX), static_cast<float>(Game->PY), static_cast<float>(Game->PZ), 0);
	for (UMaterialInstanceDynamic* M : Walls)
	{
		M->SetVectorParameterValue(TEXT("Eye"), EyeAt);
		M->SetVectorParameterValue(TEXT("Yun"), Yun);
		M->SetVectorParameterValue(TEXT("YunLight"), YunLight);
	}
	if (Place)
	{
		FLinearColor Side[6];
		for (const auto& C : People) for (const inn::Target& T : Game->Targets) if (T.Key == TCHAR_TO_UTF8(*C.Key))
		{
			Place->Sample(T.X, 1.2, T.Z, Side);
			if (YunLight.R > 0)
			{
				// 가까이 있으면 윤의 등불빛도 받는다. 윤 자신은 앞쪽에서 받는다
				const FVector D(Yun.R - T.X, .3, Yun.B - T.Z);
				const double L = FMath::Max(D.Size(), .3), Near = .32 / (L * L + .5);
				const double Way[3] = {D.X / L, D.Y / L, D.Z / L};
				for (int32 I = 0; I < 6; ++I) Side[I] += YunLight * static_cast<float>(FMath::Max(0., Way[I / 2] * (I % 2 ? -1 : 1)) * Near);
			}
			const FLinearColor Skin = Pall(T.Key, Game->IsNight(), Game->Mode);
			for (FLinearColor& S : Side) S *= Skin;
			for (UMaterialInstanceDynamic* M : C.Value.Skins) Shine(M, Side);
		}
		Place->Sample(Game->PX, 1.3, Game->PZ, Side);
		for (const auto& M : Mats) Shine(M.Value, Side);
	}
	if (Water && Game->WaterPart >= 0) Water->SetRelativeTransform(Put(0, Game->Parts[Game->WaterPart].Y - .02, 0, 320, .1, 320));
	if (Gate) Gate->SetRelativeLocation(Pos(Game->Parts[Game->GatePart].X, Game->Parts[Game->GatePart].Y, Game->Parts[Game->GatePart].Z));

	Hand->SetRelativeLocation(Pos(Game->Carry[0], Game->Carry[1], Game->Carry[2]));
	Sleeves->SetVisibility(Game->CupVisible && Game->CupHeld, true);
	USceneComponent* Holder = Game->CupHeld ? Hand.Get() : RootComponent.Get();
	if (Cup->GetAttachParent() != Holder) Cup->AttachToComponent(Holder, FAttachmentTransformRules::KeepRelativeTransform);
	Cup->SetRelativeLocationAndRotation(Pos(Game->Cup[0], Game->Cup[1], Game->Cup[2]), Turn(Game->CupPitch, 0, 0));
	Cup->SetVisibility(Game->CupVisible, true);
	for (int32 I = 0; I < Puffs.Num() && I < static_cast<int32>(Game->Steam.size()); ++I)
	{
		const inn::Puff& S = Game->Steam[I];
		const double R = .016 * S.Scale;
		Puffs[I]->SetRelativeTransform(Put(S.X, S.Y, S.Z, R, R, R));
		if (auto* M = Cast<UMaterialInstanceDynamic>(Puffs[I]->GetMaterial(0))) M->SetScalarParameterValue(TEXT("Opacity"), static_cast<float>(S.Opacity));
	}
}

void AInnStage::Step(double Dt)
{
	Game->Frame(Dt);
	if (SeenBuild != Game->BuildId) Rebuild();
	for (const inn::Tone& T : Game->Tones) Synth->Add(T);
	Game->Tones.clear();
	Paint(Dt);
	Hud->Refresh();
}

// 2초 평균이 57fps 아래로 두 번 이어지면 한 단계 낮춘다. 눈에 덜 띄는 가장자리 다듬기(MSAA)부터 줄이고, 그다음 그리는 해상도를 낮춘다
static const float AdaptSteps[] = {100.f, 100.f, 75.f, 60.f};
static const int32 AdaptEdges[] = {4, 2, 2, 2};
void AInnStage::Adapt(double Dt)
{
	// 덮개를 닫았거나 다른 창을 보는 동안, 장면을 불러오는 한순간은 세지 않는다
	if (Dt > .25 || !FSlateApplication::Get().IsActive()) { AdaptTime = AdaptFrames = AdaptBad = 0; return; }
	AdaptTime += Dt;
	++AdaptFrames;
	if (AdaptTime < 2) return;
	const bool bSlow = AdaptFrames / AdaptTime < 57;
	UE_LOG(LogTemp, Log, TEXT("INN 실제 %s %s %.1ffps 해상도 %.0f%% MSAA %d"), UTF8_TO_TCHAR(inn::Game::Place(Game->LevelIndex())), Game->IsNight() ? TEXT("밤") : TEXT("낮"), AdaptFrames / AdaptTime, AdaptSteps[AdaptStep], AdaptEdges[AdaptStep]);
	AdaptTime = AdaptFrames = 0;
	AdaptBad = bSlow ? AdaptBad + 1 : 0;
	AdaptGood = bSlow ? 0 : AdaptGood + 1;

	// 1분 동안 매끄러우면 한 단계 올려 보고, 1분 안에 다시 느려지면 그 단계로는 더 올리지 않는다
	int32 Next = AdaptStep;
	if (AdaptBad >= 2 && AdaptStep < 3)
	{
		++Next;
		if (AdaptTrial > 0) AdaptTop = Next;
		AdaptTrial = 0;
	}
	else if (AdaptGood >= 30 && AdaptStep > AdaptTop)
	{
		--Next;
		AdaptTrial = 30;
	}
	else if (AdaptTrial > 0) --AdaptTrial;
	if (Next == AdaptStep) return;
	AdaptStep = Next;
	AdaptBad = AdaptGood = 0;
	if (IConsoleVariable* Scale = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) Scale->Set(AdaptSteps[Next], ECVF_SetByGameSetting);
	if (IConsoleVariable* Edge = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MSAACount"))) if (Edge->GetInt() != AdaptEdges[Next]) Edge->Set(AdaptEdges[Next], ECVF_SetByGameSetting);
	UE_LOG(LogTemp, Display, TEXT("INN 해상도 %.0f%% MSAA %d"), AdaptSteps[Next], AdaptEdges[Next]);
}

bool AInnStage::Warming()
{
	if (!Cover) return false;
#if WITH_EDITOR
	const double From = FPlatformTime::Seconds();
	const bool bBusy = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
	if (bBusy) GShaderCompilingManager->FinishAllCompilation();
	WarmCalm = bBusy ? 0 : WarmCalm + 1;
	WarmTime += FPlatformTime::Seconds() - From;
	if (WarmCalm < 20 && WarmTime < 180) return true;   // 새로 만들 것이 20프레임 동안 없으면 끝
	UE_LOG(LogTemp, Display, TEXT("INN 재질 준비 %.1f초"), WarmTime);
	GAreScreenMessagesEnabled = true;
#endif
	if (GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Cover.ToSharedRef());
	Cover.Reset();
	return false;
}

void AInnStage::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Warming()) return;
	if (!Replay.IsEmpty()) { RunReplay(Dt); return; }
	if (!Hud->HasKeyboardFocus() && FSlateApplication::Get().IsActive() && !Hud->HasFocusedDescendants()) FSlateApplication::Get().SetKeyboardFocus(Hud);
	Step(Dt);
	if (!Game->PanelOpen()) Adapt(Dt);
}

// 첫 줄이 V면 그 저장에서 시작한다 (V 장소 밤 찻잔 등불 빗장 노출 수첩…, 탭으로 나눔. runner.cpp와 같다)
void AInnStage::ReadPreset()
{
	TArray<FString> W;
	if (Replay.IsEmpty() || !Replay[0].StartsWith(TEXT("V"))) return;
	Replay[0].ParseIntoArray(W, TEXT("\t"));
	if (W.Num() < 7) return;
	inn::SaveData D;
	D.Level = FCString::Atoi(*W[1]);
	D.Night = W[2] == TEXT("1");
	D.Tea = FCString::Atoi(*W[3]);
	D.Oil = FCString::Atoi(*W[4]);
	D.Unlocked = W[5] == TEXT("1");
	D.Exposed = FCString::Atod(*W[6]);
	FParse::Value(FCommandLine::Get(), TEXT("InnMode="), D.Diff);   // 확인용: 그 저장의 난이도 (0 쉬움, 1 보통, 2 어려움)
	for (int32 I = 7; I < W.Num(); ++I) D.Notes.push_back({TCHAR_TO_UTF8(*W[I]), TCHAR_TO_UTF8(*W[I])});
	Disk.Save(D);
}

// 명령: D/U/B/P/d/u/M/T/Y/S/F는 compare.mjs와 같다. X 이름 = 화면 저장, H 이름 초 = 게임 시간을 멈추고 그리면서 FPS 재기
void AInnStage::RunReplay(double Dt)
{
	if (ShotWait > 0) { --ShotWait; return; }
	if (HoldLeft > 0)
	{
		HoldLeft -= Dt;
		if (bAdaptReplay) Adapt(Dt);
		HoldTime += Dt;
		HoldWorst = FMath::Max(HoldWorst, Dt);
		if (Dt > .08) UE_LOG(LogTemp, Display, TEXT("INN 멈칫 %.0fms 남은 %.1f초 | 게임 %.1f 렌더 %.1f RHI %.1f GPU %.1fms"), Dt * 1000, HoldLeft, FPlatformTime::ToMilliseconds(GGameThreadTime),
			FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
		++HoldFrames;
		HoldGame += FPlatformTime::ToMilliseconds(GGameThreadTime);
		HoldRender += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		HoldRhi += FPlatformTime::ToMilliseconds(GRHIThreadTime);
		HoldGpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		Step(0);
		if (HoldLeft <= 0) UE_LOG(LogTemp, Display, TEXT("INN FPS %s 평균 %.1f 최장 %.0fms | 게임 %.1f 렌더 %.1f RHI %.1f GPU %.1fms"), *HoldName, HoldFrames / HoldTime, HoldWorst * 1000,
			HoldGame / HoldFrames, HoldRender / HoldFrames, HoldRhi / HoldFrames, HoldGpu / HoldFrames);
		return;
	}
	while (ReplayAt < Replay.Num())
	{
		TArray<FString> W;
		Replay[ReplayAt++].ParseIntoArrayWS(W);
		if (W.IsEmpty()) continue;
		const FString& C = W[0];
		auto Num = [&W](int32 I) { return W.IsValidIndex(I) ? FCString::Atod(*W[I]) : 0.; };
		const inn::Str Key = W.IsValidIndex(1) ? inn::Str(TCHAR_TO_UTF8(*W[1])) : inn::Str();
		if (C.Equals(TEXT("D"), ESearchCase::CaseSensitive)) Game->KeyDown(Key);
		else if (C.Equals(TEXT("d"), ESearchCase::CaseSensitive)) Game->PointerDown();
		else if (C.Equals(TEXT("U"), ESearchCase::CaseSensitive)) Game->KeyUp(Key);
		else if (C.Equals(TEXT("u"), ESearchCase::CaseSensitive)) Game->PointerUp();
		else if (C == TEXT("B")) Game->Blur();
		else if (C == TEXT("P")) Game->Press(static_cast<int>(Num(1)));
		else if (C == TEXT("M")) Game->PointerMove(Num(1), Num(2));
		else if (C == TEXT("T")) Game->Teleport(Num(1), Num(2), Num(3));
		else if (C == TEXT("Y")) Game->Teleport(Game->PX, Game->PZ, Num(1));
		else if (C == TEXT("S")) Game->SetDay(Num(1));
		else if (C == TEXT("H")) { HoldName = W[1]; HoldLeft = Num(2); HoldTime = HoldWorst = HoldGame = HoldRender = HoldRhi = HoldGpu = 0; HoldFrames = 0; return; }
		else if (C == TEXT("X"))
		{
			FScreenshotRequest::RequestScreenshot(ShotDir / W[1] + TEXT(".png"), true, false);
			ShotWait = 3;
			return;
		}
		else if (C == TEXT("F"))
		{
			++ReplayFrames;
			Step(Num(1));
			return;
		}
	}
	UE_LOG(LogTemp, Display, TEXT("INN 재생 끝: %d프레임, 엔딩 %d, 빠진 재료 %d"), ReplayFrames, Game->IsEnding() ? 1 : 0, Missing);
	Replay.Reset();
	UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, true);
}
