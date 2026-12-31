#include "InnScreen.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Fonts/CompositeFont.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
FText ToText(const inn::Str& S) { return FText::FromString(UTF8_TO_TCHAR(S.c_str())); }
FLinearColor Hex(const TCHAR* Code) { return FLinearColor::FromSRGBColor(FColor::FromHex(Code)); }

inn::Str CodeOf(const FKey& Key)
{
	if (Key == EKeys::LeftControl) return "ControlLeft";
	if (Key == EKeys::RightControl) return "ControlRight";
	if (Key == EKeys::LeftShift) return "ShiftLeft";
	if (Key == EKeys::RightShift) return "ShiftRight";
	if (Key == EKeys::Left) return "ArrowLeft";
	if (Key == EKeys::Right) return "ArrowRight";
	if (Key == EKeys::Up) return "ArrowUp";
	if (Key == EKeys::Down) return "ArrowDown";
	if (Key == EKeys::Enter) return "Enter";
	if (Key == EKeys::Escape) return "Escape";
	const FString Name = Key.ToString();
	return Name.Len() == 1 ? "Key" + inn::Str(TCHAR_TO_UTF8(*Name)) : inn::Str();
}

// 창 뒤의 왼쪽→오른쪽 그늘
class SInnVeil : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SInnVeil) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&) {}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		const FVector2D Size(G.GetLocalSize());
		TArray<FSlateGradientStop> Stops;
		Stops.Emplace(FVector2D(0, 0), Hex(TEXT("040e18ee")));
		Stops.Emplace(FVector2D(Size.X / 2, 0), Hex(TEXT("06101999")));
		Stops.Emplace(FVector2D(Size.X, 0), Hex(TEXT("06101900")));
		FSlateDrawElement::MakeGradient(Out, Layer, G.ToPaintGeometry(), Stops, Orient_Vertical);
		return Layer;
	}
};
}

FSlateFontInfo SInnScreen::Font(const TSharedPtr<const FCompositeFont>& Face, float Px, float Em) const
{
	FSlateFontInfo Info(Face, Px * .75f);   // Slate 글자 크기는 72dpi 기준
	Info.LetterSpacing = static_cast<int32>(Em * 1000);
	return Info;
}

FVector2D SInnScreen::Area() const
{
	const FVector2D Size(GetTickSpaceGeometry().GetLocalSize());
	return Size.X > 1 ? Size : FVector2D(1600, 900);
}

void SInnScreen::Construct(const FArguments&, TSharedRef<inn::Game> InGame)
{
	Game = InGame;
	auto Face = [](const TCHAR* File) -> TSharedPtr<const FCompositeFont>
	{
		TSharedRef<FStandaloneCompositeFont> Out = MakeShared<FStandaloneCompositeFont>(NAME_None, FPaths::ProjectContentDir() / TEXT("Fonts") / File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		// 나눔 글꼴에 없는 한자(〇四二)는 엔진에 든 글꼴로 그린다
		Out->FallbackTypeface.Typeface = FTypeface(NAME_None, FPaths::EngineContentDir() / TEXT("Slate/Fonts/DroidSansFallback.ttf"), EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		return Out;
	};
	Serif = Face(TEXT("NanumMyeongjo.ttf"));
	Sans = Face(TEXT("NanumGothic.ttf"));
	const FSlateRoundedBoxBrush Edge(Hex(TEXT("16202a")), 0.f, Hex(TEXT("bd915f")), 1.f), EdgeOver(Hex(TEXT("744129")), 0.f, Hex(TEXT("bd915f")), 1.f);
	ButtonStyle.SetNormal(Edge).SetHovered(EdgeOver).SetPressed(EdgeOver).SetDisabled(Edge).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0));

	const FLinearColor Cream = Hex(TEXT("ffefd3"));
	const FVector2D Drop(0, 2);
	const FLinearColor Shade(0, 0, 0, .8f);
	FSlateFontInfo Bold = Font(Sans, 40);   // 힌트 표시는 밝은 창 앞에서도 보여야 한다
	Bold.OutlineSettings = FFontOutlineSettings(2, Hex(TEXT("2a1408ff")));
	auto Open = [this] { return Game->PanelOpen() ? EVisibility::Visible : EVisibility::Collapsed; };

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(TAttribute<FMargin>::CreateLambda([this] { return FMargin(Area().X * .04f, Area().Y * .05f, 0, 0); }))
		[
			SNew(STextBlock).Text_Lambda([this] { return Status; }).Font(Font(Sans, 16, .2f)).ColorAndOpacity(Cream).ShadowOffset(Drop).ShadowColorAndOpacity(Shade)
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Text_Lambda([this] { return Focus; }).Font(Font(Sans, 16)).ColorAndOpacity_Lambda([this, Cream] { return FSlateColor(bClueNear ? Hex(TEXT("ffd994")) : Cream); }).ShadowOffset(Drop).ShadowColorAndOpacity(Shade)
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(TAttribute<FMargin>::CreateLambda([this] { return FMargin(0, 0, 0, Area().Y * .04f); }))
		[
			SNew(STextBlock).Font(Font(Sans, 13)).ColorAndOpacity(Cream).ShadowOffset(Drop).ShadowColorAndOpacity(Shade)
			.Text(FText::FromString(TEXT("WASD 이동　 마우스 드래그 / 방향키 시점　 E 조사　 G 인사　 Ctrl 은신　 Shift 달리기　 J 수첩　 Esc 정지")))
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(TAttribute<FMargin>::CreateLambda([this] { return FMargin(static_cast<float>(Area().X * FMath::Max(0., Clue.X)) - 20.f, static_cast<float>(Area().Y * FMath::Max(0., Clue.Z)) - 27.f, 0, 0); }))
		[
			SNew(STextBlock).Text(FText::FromString(TEXT("◇"))).Font(Bold).ColorAndOpacity(Hex(TEXT("ffe2a8ff"))).ShadowOffset(FVector2D(0, 0)).ShadowColorAndOpacity(Hex(TEXT("ffbd6d80")))
			.Visibility_Lambda([this] { return Clue.X >= 0 ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		]
		+ SOverlay::Slot()
		[
			SNew(SInnVeil).Visibility_Lambda([this] { return Game->PanelOpen() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(TAttribute<FMargin>::CreateLambda([this] { return FMargin(Area().X * .08f); }))
		[
			SNew(SVerticalBox).Visibility_Lambda(Open)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(STextBlock).Text(FText::FromString(TEXT("〇 四 二　·　물길에 남은 이름"))).Font(Font(Sans, 16, .3f)).ColorAndOpacity(Hex(TEXT("fbc37d")))
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 16)
			[
				SNew(STextBlock).Text_Lambda([this] { return Title; }).ColorAndOpacity(Cream)
				.Font_Lambda([this] { return Font(Serif, FMath::Clamp(static_cast<float>(Area().X) * .05f, 32.f, 76.f), .22f); })
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 16)
			[
				SNew(SBox)
				.WidthOverride_Lambda([this] { return FOptionalSize(FMath::Min(630.f, static_cast<float>(Area().X) * .72f)); })
				.MaxDesiredHeight_Lambda([this] { 
					// 웹판처럼 위아래 여백 8vw 안에 제목과 버튼(148px)이 들어가고 남는 만큼만
					const float W = static_cast<float>(Area().X), H = static_cast<float>(Area().Y);
					const float Rest = H - .16f * W - 1.36f * FMath::Clamp(W * .05f, 32.f, 76.f) - 148.f;
					return FOptionalSize(FMath::Clamp(Rest, 58.f, H * .46f));
				})
				[
					SNew(SScrollBox)
					+ SScrollBox::Slot()
					[
						SNew(STextBlock).Text_Lambda([this] { return Body; }).Font(Font(Sans, 16)).ColorAndOpacity(Cream).AutoWrapText(true).LineHeightPercentage(1.5f)
					]
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)[SAssignNew(Row, SHorizontalBox)]
		]
	];
	ActiveHandle = FSlateApplication::Get().OnApplicationActivationStateChanged().AddSP(this, &SInnScreen::OnActive);
	Refresh();
}

SInnScreen::~SInnScreen()
{
	if (FSlateApplication::IsInitialized()) FSlateApplication::Get().OnApplicationActivationStateChanged().Remove(ActiveHandle);
}

void SInnScreen::OnActive(bool bActive)
{
	if (!bActive && !bLocked) Game->Blur();
}

void SInnScreen::Refresh()
{
	// 웹판처럼 창이 떠 있는 동안에는 뒤 화면 글자를 바꾸지 않는다
	if (!Game->PanelOpen())
	{
		Status = ToText(Game->Status());
		Focus = ToText(Game->Focus());
		Clue = Game->ClueAt();
		bClueNear = Game->ClueNear();
	}
	if (SeenPanel == Game->PanelId) return;
	SeenPanel = Game->PanelId;
	Title = ToText(Game->Title());
	Body = FText::FromString(ToText(Game->Text()).ToString().Replace(TEXT("…"), TEXT("...")));   // 이 글꼴의 …는 가운데에 찍힌다
	Row->ClearChildren();
	for (int32 I = 0; I < static_cast<int32>(Game->Choices().size()); ++I)
	{
		Row->AddSlot().AutoWidth().Padding(4)
		[
			SNew(SButton).ButtonStyle(&ButtonStyle).IsFocusable(false).ContentPadding(FMargin(24, 12)).Visibility(bLocked ? EVisibility::HitTestInvisible : EVisibility::Visible)
			.OnClicked_Lambda([this, I] { Game->Press(I); return FReply::Handled(); })
			[
				SNew(STextBlock).Text(ToText(Game->Choices()[I].Label)).Font(Font(Sans, 15)).ColorAndOpacity(Hex(TEXT("ffe4b6")))
			]
		];
	}
}

FReply SInnScreen::OnKeyDown(const FGeometry&, const FKeyEvent& Event)
{
	const inn::Str Code = CodeOf(Event.GetKey());
	if (Code.empty() || bLocked) return FReply::Unhandled();
	if (!Event.IsRepeat()) Game->KeyDown(Code);
	return FReply::Handled();
}

FReply SInnScreen::OnKeyUp(const FGeometry&, const FKeyEvent& Event)
{
	const inn::Str Code = CodeOf(Event.GetKey());
	if (Code.empty() || bLocked) return FReply::Unhandled();
	Game->KeyUp(Code);
	return FReply::Handled();
}

FReply SInnScreen::OnMouseButtonDown(const FGeometry&, const FPointerEvent& Event)
{
	if (bLocked || Game->PanelOpen()) return FReply::Handled();
	Game->PointerDown();
	DragStart = FVector2D(Event.GetScreenSpacePosition());
	return FReply::Handled().CaptureMouse(AsShared()).UseHighPrecisionMouseMovement(AsShared()).SetUserFocus(AsShared());
}

FReply SInnScreen::OnMouseButtonUp(const FGeometry&, const FPointerEvent&)
{
	Game->PointerUp();
	if (!HasMouseCapture()) return FReply::Handled();
	return FReply::Handled().ReleaseMouseCapture().SetMousePos(DragStart.IntPoint());
}

FReply SInnScreen::OnMouseMove(const FGeometry&, const FPointerEvent& Event)
{
	if (!HasMouseCapture()) return FReply::Unhandled();
	Game->PointerMove(Event.GetCursorDelta().X, Event.GetCursorDelta().Y);
	return FReply::Handled();
}

void SInnScreen::OnMouseCaptureLost(const FCaptureLostEvent& Event)
{
	SCompoundWidget::OnMouseCaptureLost(Event);
	Game->PointerUp();
}

FCursorReply SInnScreen::OnCursorQuery(const FGeometry&, const FPointerEvent&) const
{
	return FCursorReply::Cursor(HasMouseCapture() ? EMouseCursor::None : EMouseCursor::Default);
}
