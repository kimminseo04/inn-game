#include "InnSynth.h"
#include "Misc/ScopeLock.h"

bool UInnSynth::Init(int32& SampleRate)
{
	NumChannels = 2;
	Rate = SampleRate;
	return true;
}

void UInnSynth::Add(const inn::Tone& T)
{
	FVoice V;
	const double N = FMath::Max(1., T.Seconds * Rate);
	const bool bPlaced = T.EndFreq != T.Freq;   // 자리에서 나는 소리만 좌우로 나뉜다
	V.Freq = T.Freq;
	V.FreqStep = FMath::Pow(T.EndFreq / T.Freq, 1 / N);
	V.Gain = T.Volume;
	V.GainStep = FMath::Pow((bPlaced ? .00001 : .0001) / FMath::Max(T.Volume, .0001), 1 / N);
	V.Left = bPlaced ? FMath::Cos((T.Pan + 1) * UE_DOUBLE_PI / 4) : 1;
	V.Right = bPlaced ? FMath::Sin((T.Pan + 1) * UE_DOUBLE_PI / 4) : 1;
	V.Phase = 0;
	V.Samples = static_cast<int32>(N);
	FScopeLock Guard(&Lock);
	Voices.Add(V);
}

int32 UInnSynth::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	FMemory::Memzero(OutAudio, NumSamples * sizeof(float));
	FScopeLock Guard(&Lock);
	for (int32 I = Voices.Num() - 1; I >= 0; --I)
	{
		FVoice& V = Voices[I];
		for (int32 S = 0; S + 1 < NumSamples && V.Samples > 0; S += 2, --V.Samples)
		{
			const double A = FMath::Sin(V.Phase) * V.Gain;
			OutAudio[S] += static_cast<float>(A * V.Left);
			OutAudio[S + 1] += static_cast<float>(A * V.Right);
			V.Phase += UE_DOUBLE_TWO_PI * V.Freq / Rate;
			V.Freq *= V.FreqStep;
			V.Gain *= V.GainStep;
		}
		if (V.Samples <= 0) Voices.RemoveAtSwap(I);
	}
	return NumSamples;
}
