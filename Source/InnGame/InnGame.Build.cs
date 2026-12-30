using UnrealBuildTool;

public class InnGame : ModuleRules
{
	public InnGame(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore", "AudioMixer", "AssetRegistry", "ApplicationCore", "RHI", "RenderCore", "Json" });
	}
}
