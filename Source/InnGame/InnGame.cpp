#include "Modules/ModuleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <processthreadsapi.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

// 윈도우가 이 게임을 절전 대상으로 다루면 0.1~0.3초 멈칫이 몰려 나온다(docs/unreal/world/pc-check.md).
// 이 프로세스만 절전 대상에서 빼며, 노트북의 전원 모드는 바꾸지 않는다. -InnEco는 비교용으로 그대로 둔다
class FInnModule : public FDefaultGameModuleImpl
{
	virtual void StartupModule() override
	{
#if PLATFORM_WINDOWS
		if (GIsEditor || FParse::Param(FCommandLine::Get(), TEXT("InnEco"))) return;
		PROCESS_POWER_THROTTLING_STATE State = {};
		State.Version = PROCESS_POWER_THROTTLING_CURRENT_VERSION;
		State.ControlMask = PROCESS_POWER_THROTTLING_EXECUTION_SPEED | PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION;
		State.StateMask = 0;
		const bool bOk = SetProcessInformation(GetCurrentProcess(), ProcessPowerThrottling, &State, sizeof(State)) != 0;
		UE_LOG(LogTemp, Display, TEXT("INN 절전 제외 %d"), bOk);
#endif
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FInnModule, InnGame, "InnGame");
