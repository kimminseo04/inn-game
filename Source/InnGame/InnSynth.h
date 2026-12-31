#pragma once
#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "HAL/CriticalSection.h"
#include "InnCore.h"
#include "InnSynth.generated.h"

// 웹판과 같은 사인파 소리: 크기와 높이가 지수로 줄어든다
UCLASS()
class UInnSynth : public USynthComponent
{
	GENERATED_BODY()
public:
	void Add(const inn::Tone& Tone);
protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;
private:
	struct FVoice { double Freq, FreqStep, Gain, GainStep, Left, Right, Phase; int32 Samples; };
	FCriticalSection Lock;
	TArray<FVoice> Voices;
	int32 Rate = 48000;
};
