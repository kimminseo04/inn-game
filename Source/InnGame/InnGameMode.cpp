#include "InnGameMode.h"
#include "InnCharacter.h"
#include "InnHUD.h"

AInnGameMode::AInnGameMode()
{
	DefaultPawnClass = AInnCharacter::StaticClass();
	HUDClass = AInnHUD::StaticClass();
}
