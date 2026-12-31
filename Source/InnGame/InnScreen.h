#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateTypes.h"
#include "Widgets/SCompoundWidget.h"
#include "InnCore.h"

class SHorizontalBox;

// 화면 글자와 창, 그리고 모든 키·마우스 입력. 웹판의 DOM이 하던 일을 한다.
class SInnScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SInnScreen) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs, TSharedRef<inn::Game> InGame);
	virtual ~SInnScreen() override;
	void Refresh();              // 매 프레임, 게임 상태를 화면에 옮긴다
	bool bLocked = false;        // 시험 재생 중에는 사람 입력을 받지 않는다

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnKeyUp(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& Event) override;
	virtual FCursorReply OnCursorQuery(const FGeometry& Geometry, const FPointerEvent& Event) const override;

private:
	TSharedPtr<inn::Game> Game;
	TSharedPtr<const FCompositeFont> Serif, Sans;
	TSharedPtr<SHorizontalBox> Row;
	FText Status, Focus, Title, Body;
	inn::Point Clue{-1, -1};   // 쉬움에서 가까운 단서 표시 자리
	bool bClueNear = false;
	int32 SeenPanel = -1;
	FButtonStyle ButtonStyle;
	FDelegateHandle ActiveHandle;
	FVector2D DragStart = FVector2D::ZeroVector;

	FSlateFontInfo Font(const TSharedPtr<const FCompositeFont>& Face, float Px, float Em = 0) const;
	FVector2D Area() const;
	void OnActive(bool bActive);
};
