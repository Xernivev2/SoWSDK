# Derived from the Lua bindings (steam-1.21)

Everything here is recomputed by `python -m sdkgen headers` from data/ alone.

## Virtual slots named (64)

| Class | Slot | Name | Lua binding |
| --- | --- | --- | --- |
| AINodeAbstract | 0x24 | SetEnabled | AINodeAbstract:SetEnabled |
| AINodeAbstract | 0x25 | SetSmartObject | AINodeAbstract:SetSmartObject |
| AINodeAbstract | 0x26 | SetSmartObjectPicker | AINodeAbstract:SetSmartObjectPicker |
| AINodeAbstract | 0x28 | ClearReactivationTimer | AINodeAbstract:ClearReactivationTimer |
| AINodeAbstract | 0x29 | SetSelectionPriority | AINodeAbstract:SetSelectionPriority |
| AINodeAbstract | 0x2A | ClearSelectionPriority | AINodeAbstract:ClearSelectionPriority |
| AINodeAbstract | 0x2F | IsAvailable | AINodeAbstract:IsAvailable |
| AISpawnerAmbientBase | 0x2F | SetEnabled | AISpawnerAmbientBase:SetEnabled |
| BaseClass | 0x18 | SetVisible | GameBase:SetVisible |
| BaseClass | 0x19 | GetVisible | GameBase:GetVisible |
| BaseClass | 0x1A | Remove | CCharacter:Remove, GameStartPoint:Remove |
| BaseClass | 0x1B | RemoveFromWorld | GameBase:RemoveFromWorld |
| BaseLayerClass | 0x18 | SetVisible | GameBase:SetVisible |
| BaseLayerClass | 0x19 | GetVisible | GameBase:GetVisible |
| BaseLayerClass | 0x1A | Remove | CCharacter:Remove, GameStartPoint:Remove |
| BaseLayerClass | 0x1B | RemoveFromWorld | GameBase:RemoveFromWorld |
| BrushBase | 0x18 | SetVisible | GameBase:SetVisible |
| BrushBase | 0x19 | GetVisible | GameBase:GetVisible |
| BrushBase | 0x1A | Remove | CCharacter:Remove, GameStartPoint:Remove |
| BrushBase | 0x1B | RemoveFromWorld | GameBase:RemoveFromWorld |
| CCharacter | 0x3A | IsAI | CCharacter:IsAI |
| CCharacter | 0x3B | HasTag | CCharacter:HasTag |
| CCharacter | 0x3F | SetMotionBlur | CCharacter:SetMotionBlur |
| CCharacter | 0x40 | SetMotionBlurToDefaults | CCharacter:SetMotionBlurToDefaults |
| CCharacter | 0x41 | SetDepthOfField | CCharacter:SetDepthOfField |
| CCharacter | 0x42 | SetDepthOfFieldToDefaults | CCharacter:SetDepthOfFieldToDefaults |
| CCharacter | 0x4F | ClearMount | CCharacter:ClearMount |
| CCharacter | 0x51 | AddBrand | CCharacter:AddBrand |
| CCharacter | 0x52 | RemoveBrand | CCharacter:RemoveBrand |
| CCharacter | 0x58 | ApplyCommandSet | CCharacter:ApplyCommandSet |
| CCharacter | 0x59 | ReleaseCommandSet | CCharacter:ReleaseCommandSet |
| CCharacter | 0x5A | ShowHUD | CCharacter:ShowHUD |
| CCharacter | 0x5B | CinematicHUD | CCharacter:CinematicHUD |
| CCharacter | 0x61 | TutorialGameplayShow | CCharacter:TutorialGameplayShow |
| CCharacter | 0x62 | TutorialGameplayHide | CCharacter:TutorialGameplayHide |
| CCharacter | 0x63 | TutorialPausingShow | CCharacter:TutorialPausingShow |
| CCharacter | 0x64 | TutorialPausingHide | CCharacter:TutorialPausingHide |
| CCharacter | 0x65 | AllowInterrogationTarget | CCharacter:AllowInterrogationTarget |
| CCharacter | 0x66 | IncrementDynamicChallenge | CCharacter:IncrementDynamicChallenge |
| CCharacter | 0x67 | SetCombatHintEnabled | CCharacter:SetCombatHintEnabled |
| CCharacter | 0x68 | ResetCombatHint | CCharacter:ResetCombatHint |
| CCharacter | 0x69 | ResetCombatHints | CCharacter:ResetCombatHints |
| CCharacter | 0x6A | SetSpawnArea | CCharacter:SetSpawnArea |
| CCharacter | 0x6B | SetSpawnAlarmArea | CCharacter:SetSpawnAlarmArea |
| CCharacter | 0x6D | TeleportToObject | CCharacter:TeleportToObject |
| CCharacter | 0x6E | TeleportToPoint | CCharacter:TeleportToPoint |
| CCharacter | 0x84 | SetCheckpointRespawnObject | CCharacter:SetCheckpointRespawnObject |
| GameBase | 0x20 | SetHidden | GameBase:SetHidden |
| GameBase | 0x21 | GetHidden | GameBase:GetHidden |
| PhysicsTestCollect | 0x23 | SetEnabled | PhysicsTestCollect:SetEnabled |
| PhysicsTestCollect | 0x24 | GetEnabled | PhysicsTestCollect:GetEnabled |
| PhysicsTestRay | 0x23 | SetEnabled | PhysicsTestRay:SetEnabled |
| PhysicsTestRay | 0x24 | GetEnabled | PhysicsTestRay:GetEnabled |
| PhysicsTestRay | 0x27 | GetTriggeringObject | PhysicsTestRay:GetTriggeringObject |
| PhysicsTestRay | 0x28 | GetTriggeringCharacter | PhysicsTestRay:GetTriggeringCharacter |
| TriggerSpatialBase | 0x23 | GetTriggeringObject | TriggerSpatialBase:GetTriggeringObject |
| TriggerSpatialBase | 0x24 | GetTriggeringCharacter | TriggerSpatialBase:GetTriggeringCharacter |
| TriggerSpatialBase | 0x25 | SetEnabled | TriggerSpatialBase:SetEnabled |
| TriggerSpatialBase | 0x26 | GetEnabled | TriggerSpatialBase:GetEnabled |
| TriggerSpatialBase | 0x27 | DebugEnter | TriggerSpatialBase:DebugEnter |
| TriggerSpatialBase | 0x28 | DebugExit | TriggerSpatialBase:DebugExit |
| TriggerSpatialBase | 0x29 | DebugDumpState | TriggerSpatialBase:DebugDumpState |
| WorldModel | 0x23 | AttachObject | WorldModel:AttachObject |
| WorldModel | 0x24 | DetachObject | WorldModel:DetachObject |

Not named, with reasons (0):


## Slot names confirmed in game (facts/slots.json: 5)

- BaseClass slot 0xC: OnPrecreate (LEAD, static reading of both exes, 2026-12-20 (report D)): the creation routine (Steam 0x1CD454 / GOG 0x371638) calls it with the create params after ClassDef::m_ConstructFn; false destroys the object (MEASURED); the name is LithTech's for this contract
- BaseClass slot 0x10: OnObjectCreated (LEAD, static reading of both exes, 2026-12-20 (report D)): the creation routine calls it on every object once its transform, flags, name and class are set (MEASURED); the name is LithTech's for this contract
- BaseClass slot 0x12: OnUpdate (LEAD, static reading of both exes, 2026-12-20 (report D)): the per-frame tick calls it when the +0xD0 countdown SetNextUpdate writes runs out (MEASURED); the name is LithTech's for this contract
- BaseClass slot 0x13: OnModelStringKey (LEAD, static reading of both exes, 2026-12-20 (report D)): GameBase's fires the script event GameBase.OnModelStringKey on a SCRIPTEVENT key (MEASURED); the name is LithTech's for this contract
- BaseClass slot 0x15: OnAllObjectsCreated (LEAD, static reading of both exes, 2026-12-20 (report D)): every caller of the creation routine calls it on what it made, the loaders after their batch (MEASURED); the name is LithTech's for this contract

## Signatures of the named slots (64: 51 proven, 13 with proven parameters and an unproven return type, 0 unproven)

| Class | Slot | Signature | Status | Proven by | Reasons |
| --- | --- | --- | --- | --- | --- |
| AINodeAbstract | 0x24 | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| AINodeAbstract | 0x25 | `void SetSmartObject(db::AI_SmartObjects* pSmartObject)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| AINodeAbstract | 0x26 | `void SetSmartObjectPicker(db::AI_SmartObjectPicker* pSmartObjectPicker)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| AINodeAbstract | 0x28 | `void ClearReactivationTimer()` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| AINodeAbstract | 0x29 | `void SetSelectionPriority(int32 nSelectionPriority)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| AINodeAbstract | 0x2A | `void ClearSelectionPriority()` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| AINodeAbstract | 0x2F | `bool IsAvailable()` | proven | result: its uses, and every implementation (3) returns 0 or 1 | - |
| AISpawnerAmbientBase | 0x2F | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| BaseClass | 0x18 | `void SetVisible(bool bVisible)` | proven | result: 2 of its 22 implementations return nothing and none a value, which its overrides would share | - |
| BaseClass | 0x19 | `bool GetVisible()` | proven | result: its uses, and every implementation (4) returns 0 or 1 | - |
| BaseClass | 0x1A | `void Remove()` | proven | result: 1 of its 3 implementations return nothing and none a value, which its overrides would share | - |
| BaseClass | 0x1B | `void RemoveFromWorld()` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| BaseLayerClass | 0x18 | `void SetVisible(bool bVisible)` | proven | result: 2 of its 22 implementations return nothing and none a value, which its overrides would share; the same function as BaseClass's slot 0x18, whose signature this is | - |
| BaseLayerClass | 0x19 | `bool GetVisible()` | proven | result: its uses, and every implementation (4) returns 0 or 1; the same function as BaseClass's slot 0x19, whose signature this is | - |
| BaseLayerClass | 0x1A | `void Remove()` | proven | result: 1 of its 3 implementations return nothing and none a value, which its overrides would share; the same function as BaseClass's slot 0x1A, whose signature this is | - |
| BaseLayerClass | 0x1B | `void RemoveFromWorld()` | result | the same function as BaseClass's slot 0x1B, whose signature this is | no binding uses the result; 0 of 2 implementations return nothing |
| BrushBase | 0x18 | `void SetVisible(bool bVisible)` | proven | result: 2 of its 22 implementations return nothing and none a value, which its overrides would share; the same function as BaseClass's slot 0x18, whose signature this is | - |
| BrushBase | 0x19 | `bool GetVisible()` | proven | result: its uses, and every implementation (4) returns 0 or 1; the same function as BaseClass's slot 0x19, whose signature this is | - |
| BrushBase | 0x1A | `void Remove()` | proven | result: 1 of its 3 implementations return nothing and none a value, which its overrides would share; the same function as BaseClass's slot 0x1A, whose signature this is | - |
| BrushBase | 0x1B | `void RemoveFromWorld()` | result | the same function as BaseClass's slot 0x1B, whose signature this is | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x3A | `bool IsAI()` | proven | result: its uses, and every implementation (2) returns 0 or 1 | - |
| CCharacter | 0x3B | `bool HasTag(const char* pszTag)` | proven | result: its uses | - |
| CCharacter | 0x3F | `void SetMotionBlur(float fArg1, bool bArg2, int32 nArg3, float fArg4, float fArg5, float fArg6)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x40 | `void SetMotionBlurToDefaults(float fArg1)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x41 | `void SetDepthOfField(float fArg1, bool bArg2, float fArg3, float fArg4, float fArg5, float fArg6, float fArg7, float fArg8)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x42 | `void SetDepthOfFieldToDefaults(float fArg1)` | proven | result: every implementation (1) returns nothing | - |
| CCharacter | 0x4F | `void ClearMount(db::Combat_MountData* pMount)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x51 | `void AddBrand()` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x52 | `void RemoveBrand()` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x58 | `void ApplyCommandSet(const char* pszCommandSet)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x59 | `void ReleaseCommandSet(const char* pszCommandSet)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x5A | `void ShowHUD(bool bHUD)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x5B | `void CinematicHUD(bool bArg1)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x61 | `void TutorialGameplayShow(db::Interface_Tutorial_Gameplay* pTutorialGameplay)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x62 | `void TutorialGameplayHide()` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x63 | `void TutorialPausingShow(db::Interface_Tutorial_Pausing* pTutorialPausing)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x64 | `void TutorialPausingHide()` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x65 | `void AllowInterrogationTarget(bool bInterrogationTarget)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x66 | `void IncrementDynamicChallenge(db::Quest_DynamicChallenge* pDynamicChallenge, db::Quest_DynamicChallengeGoal* pDynamicChallengeGoal, int32 nArg3)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x67 | `void SetCombatHintEnabled(db::Combat_Hint* pHint, bool bArg2)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x68 | `void ResetCombatHint(db::Combat_Hint* pCombatHint)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x69 | `void ResetCombatHints(bool bArg1, bool bArg2)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| CCharacter | 0x6A | `void SetSpawnArea(db::AI_SpawnAmbientArea* pSpawnAmbientArea, bool bArg2)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share; parameter 2 (r8, the constant 1 at CCharacter:SetSpawnArea): every implementation that reads it (1) uses it as bool | - |
| CCharacter | 0x6B | `void SetSpawnAlarmArea(db::AI_SpawnAmbientAlarmArea* pSpawnAmbientAlarmArea, bool bArg2)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share; parameter 2 (r8, the constant 1 at CCharacter:SetSpawnAlarmArea): every implementation that reads it (1) uses it as bool | - |
| CCharacter | 0x6D | `void TeleportToObject(GameBase* pArg1)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x6E | `void TeleportToPoint(float fArg1, float fArg2, float fArg3)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x84 | `void SetCheckpointRespawnObject(GameBase* pCheckpointRespawnObject)` | proven | result: 1 of its 2 implementations return nothing and none a value, which its overrides would share | - |
| GameBase | 0x20 | `void SetHidden(bool bHidden)` | proven | result: 1 of its 16 implementations return nothing and none a value, which its overrides would share | - |
| GameBase | 0x21 | `bool GetHidden()` | proven | result: its uses, and every implementation (3) returns 0 or 1 | - |
| PhysicsTestCollect | 0x23 | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 1 implementations return nothing |
| PhysicsTestCollect | 0x24 | `bool GetEnabled()` | proven | result: its uses, and every implementation (1) returns 0 or 1 | - |
| PhysicsTestRay | 0x23 | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 1 implementations return nothing |
| PhysicsTestRay | 0x24 | `bool GetEnabled()` | proven | result: its uses, and every implementation (1) returns 0 or 1 | - |
| PhysicsTestRay | 0x27 | `BaseClass* GetTriggeringObject()` | proven | result: its uses | - |
| PhysicsTestRay | 0x28 | `BaseClass* GetTriggeringCharacter()` | proven | result: its uses | - |
| TriggerSpatialBase | 0x23 | `BaseClass* GetTriggeringObject()` | proven | result: its uses | - |
| TriggerSpatialBase | 0x24 | `BaseClass* GetTriggeringCharacter()` | proven | result: its uses | - |
| TriggerSpatialBase | 0x25 | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| TriggerSpatialBase | 0x26 | `bool GetEnabled()` | proven | result: its uses, and every implementation (1) returns 0 or 1 | - |
| TriggerSpatialBase | 0x27 | `void DebugEnter(GameBase* pArg1)` | proven | result: every implementation (1) returns nothing | - |
| TriggerSpatialBase | 0x28 | `void DebugExit(GameBase* pArg1)` | proven | result: every implementation (1) returns nothing | - |
| TriggerSpatialBase | 0x29 | `void DebugDumpState()` | result | - | no binding uses the result; 0 of 1 implementations return nothing |
| WorldModel | 0x23 | `bool AttachObject(GameBase* pObject)` | proven | result: its uses | - |
| WorldModel | 0x24 | `void DetachObject(GameBase* pObject)` | result | - | no binding uses the result; 0 of 1 implementations return nothing |

## Signatures the code proves of the unnamed slots (327: 117 with parameters and return type, 116 with parameters alone, 94 with neither whole)

Read from the game's code (roadmap 3.11, slotproof.py): what every implementation reads and returns, what callers pass and do with the result. A parameter no implementation reads and no known call passes is not seen.

| Class | Slot | Signature | Status | Return proven by | Parameters |
| --- | --- | --- | --- | --- | --- |
| AINodeAbstract | 0x23 | `void Unk_023(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x27 | `void Unk_027(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x2B | `void Unk_02B()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| AINodeAbstract | 0x2C | `float Unk_02C()` | proven | an implementation returns a float in xmm0; a caller's use | whole: no implementation may read another |
| AINodeAbstract | 0x2D | `void Unk_02D()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x2E | `void Unk_02E(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeAbstract | 0x30 | `bool Unk_030(void* pArg1)` | proven | every implementation (3) returns 0 or 1, in al | whole: no implementation may read another |
| AINodeAbstract | 0x31 | `void Unk_031(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x32 | `void Unk_032(void* pArg1, ...)` | partial | 1 of 4 implementations returns nothing, none a value | open: an implementation may read more |
| AINodeAbstract | 0x33 | `void Unk_033(void* pArg1, ...)` | partial | 1 of 4 implementations returns nothing, none a value | open: an implementation may read more |
| AINodeAbstract | 0x34 | `void Unk_034()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x35 | `void Unk_035()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| AINodeAbstract | 0x36 | `void Unk_036()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x37 | `void* Unk_037()` | proven | 4 callers' uses | whole: no implementation may read another |
| AINodeAbstract | 0x38 | `uint32 Unk_038()` | proven | 7 callers' uses | whole: no implementation may read another |
| AINodeAbstract | 0x39 | `void Unk_039(void* pArg1, uint32 nArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeAbstract | 0x3A | `bool Unk_03A()` | proven | every implementation (3) returns 0 or 1, in al; 4 callers' uses | whole: no implementation may read another |
| AINodeAbstract | 0x3B | `void Unk_03B(void* pArg1, uint64 nArg2, void* pArg3)` | proven | 1 of 3 implementations returns nothing, none a value | whole: no implementation may read another |
| AINodeAbstract | 0x3C | `void Unk_03C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x3D | `void Unk_03D(void* pArg1, void* pArg2, bool bArg3)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeAbstract | 0x3E | `void* Unk_03E(void* pArg1)` | proven | 2 callers' uses | whole: no implementation may read another |
| AINodeAbstract | 0x3F | `void Unk_03F()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| AINodeAbstract | 0x40 | `void Unk_040(uint64 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeAbstract | 0x41 | `void Unk_041(uint64 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeConfinement | 0x42 | `bool Unk_042()` | proven | every implementation (1) returns 0 or 1, in al | whole: no implementation may read another |
| AINodeRoute | 0x42 | `bool Unk_042()` | proven | every implementation (1) returns 0 or 1, in al | whole: no implementation may read another |
| AINodeUsableAbstract | 0x42 | `bool Unk_042()` | proven | every implementation (5) returns 0 or 1, in al | whole: no implementation may read another |
| AINodeUsableAbstract | 0x43 | `void Unk_043(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeUsableAbstract | 0x44 | `void Unk_044(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeUsableAbstract | 0x45 | `float Unk_045()` | proven | an implementation returns a float in xmm0 | whole: no implementation may read another |
| AINodeUsableAbstract | 0x46 | `void* Unk_046()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| AINodeUsableAbstract | 0x47 | `void* Unk_047()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| AINodeUsableAbstract | 0x48 | `void Unk_048(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeUsableAbstract | 0x49 | `void* Unk_049()` | proven | an implementation returns the address of a place in the image or its object | whole: no implementation may read another |
| AINodeUsableAbstract | 0x4A | `void Unk_04A(void* pArg1, ...)` | partial | 4 of 6 implementations return nothing, none a value | open: an implementation may read more |
| AINodeUsableAbstract | 0x4B | `void Unk_04B(void* pArg1)` | proven | 4 of 6 implementations return nothing, none a value | whole: no implementation may read another |
| AINodeUsableAbstract | 0x4C | `void Unk_04C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeUsableAbstract | 0x4D | `void Unk_04D(void* pArg1, ...)` | partial | 4 of 7 implementations return nothing, none a value | open: an implementation may read more |
| AINodeUsableAbstract | 0x4E | `void Unk_04E(uint64 nArg1, ...)` | partial | 4 of 6 implementations return nothing, none a value | open: an implementation may read more |
| AINodeUsableAbstract | 0x4F | `void Unk_04F(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AINodeUsableAbstract | 0x50 | `void Unk_050(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeUsableAbstract | 0x51 | `void Unk_051()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AINodeUsableAbstract | 0x52 | `float Unk_052()` | proven | an implementation returns a float in xmm0 | whole: no implementation may read another |
| AINodeUsableAbstract | 0x53 | `bool Unk_053()` | proven | every implementation (17) returns 0 or 1, in al | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x23 | `void Unk_023()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x24 | `void Unk_024(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AISpawnerAmbientBase | 0x25 | `void Unk_025(void* pArg1, uint64 nArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more; a position between is read by none |
| AISpawnerAmbientBase | 0x26 | `bool Unk_026(void* pArg1, void* pArg2, ...)` | partial | a caller's use | open: an implementation may read more |
| AISpawnerAmbientBase | 0x27 | `void Unk_027(void* pArg1, uint64 nArg2, void* pArg3)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x28 | `bool Unk_028()` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x29 | `bool Unk_029(void* pArg1)` | proven | a caller's use | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x2A | `void Unk_02A()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x2B | `bool Unk_02B()` | proven | every implementation (15) returns 0 or 1, in al | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x2C | `void* Unk_02C(...)` | partial | 2 callers' uses | open: an implementation may read more |
| AISpawnerAmbientBase | 0x2D | `void Unk_02D()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AISpawnerAmbientBase | 0x2E | `void Unk_02E(...)` | partial | not proven: callers use the result, which proves no type | open: an implementation may read more |
| AISpawnerAmbientBase | 0x30 | `void Unk_030(void* pArg1, void* pArg2, uint64 nArg3, uint64 nArg4, void* pArg5, void* pArg6)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AISpawnerAmbientNemesis | 0x31 | `void Unk_031(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AISpawnerAmbientQuestJob | 0x31 | `void Unk_031()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AISpawnerAmbientSet | 0x23 | `void Unk_023(bool bArg1, bool bArg2, uint32 nArg3)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AISpawnerAmbientSet | 0x24 | `void Unk_024()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| AtmosphereController | 0x23 | `void Unk_023(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AtmosphereController | 0x24 | `void Unk_024(...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| AtmosphereController | 0x25 | `void Unk_025(uint64 nArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AtmosphereController | 0x26 | `void Unk_026(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| AtmosphereController | 0x27 | `void Unk_027(uint64 nArg1, void* pArg2, void* pArg3, float fArg4, ...)` | partial | not proven: no implementation or caller proves its type | open: position 2 (xmm1) has no proven type |
| AtmosphereController | 0x28 | `bool Unk_028()` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| AtmosphereController | 0x29 | `void Unk_029(uint64 nArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AtmosphereLinear | 0x2A | `bool Unk_02A()` | proven | every implementation (1) returns 0 or 1, in al | whole: no implementation may read another |
| AtmosphereLinear | 0x2B | `float Unk_02B()` | proven | an implementation returns a float in xmm0 | whole: no implementation may read another |
| AtmosphereLinear | 0x2C | `void Unk_02C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AtmosphereSpatialBlend | 0x2A | `bool Unk_02A()` | proven | every implementation (1) returns 0 or 1, in al | whole: no implementation may read another |
| AtmosphereSpatialBlend | 0x2B | `float Unk_02B()` | proven | an implementation returns a float in xmm0 | whole: no implementation may read another |
| AtmosphereSpatialBlend | 0x2C | `void Unk_02C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AtmosphereVolume | 0x2A | `void Unk_02A()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AtmosphereVolume | 0x2B | `void Unk_02B()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| AtmosphereVolume | 0x2C | `void Unk_02C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BaseClass | 0x1 | `bool Unk_001()` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| BaseClass | 0x2 | `void* Unk_002()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| BaseClass | 0x3 | `void* Unk_003()` | proven | an implementation returns the address of a place in its object; 14 callers' uses | whole: no implementation may read another |
| BaseClass | 0x4 | `bool Unk_004(void* pArg1)` | proven | 2 callers' uses | whole: no implementation may read another |
| BaseClass | 0x5 | `void Unk_005(uint32 nArg1, void* pArg2)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BaseClass | 0x6 | `void* Unk_006()` | proven | an implementation returns the address of a place in the image; 26 callers' uses | whole: no implementation may read another |
| BaseClass | 0x7 | `void Unk_007(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0x8 | `void Unk_008(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0x9 | `void Unk_009()` | proven | 2 of 4 implementations return nothing, none a value | whole: no implementation may read another |
| BaseClass | 0xA | `void* Unk_00A()` | proven | an implementation returns the address of a place in its object; 2 callers' uses | whole: no implementation may read another |
| BaseClass | 0xB | `void Unk_00B()` | proven | 1 of 36 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| BaseClass | 0xC | `void Unk_00C(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0xD | `void Unk_00D(uint64 nArg1, ...)` | partial | 1 of 4 implementations returns nothing, none a value | open: an implementation may read more |
| BaseClass | 0xE | `void Unk_00E()` | proven | 1 of 4 implementations returns nothing, none a value | whole: no implementation may read another |
| BaseClass | 0xF | `void Unk_00F()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| BaseClass | 0x10 | `void Unk_010(...)` | partial | 3 of 188 implementations return nothing, none a value | open: an implementation may read more |
| BaseClass | 0x11 | `void Unk_011(...)` | partial | 4 of 75 implementations return nothing, none a value | open: an implementation may read more |
| BaseClass | 0x12 | `void Unk_012()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| BaseClass | 0x13 | `void Unk_013(void* pArg1, uint64 nArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0x14 | `void Unk_014()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BaseClass | 0x15 | `void Unk_015(...)` | partial | 6 of 107 implementations return nothing, none a value | open: an implementation may read more |
| BaseClass | 0x16 | `void Unk_016()` | proven | 1 of 20 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| BaseClass | 0x17 | `void Unk_017(uint64 nArg1, ...)` | partial | 1 of 38 implementations returns nothing, none a value | open: an implementation may read more |
| BaseClass | 0x1C | `void Unk_01C(uint64 nArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0x1D | `void Unk_01D(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0x1E | `void Unk_01E(uint64 nArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseClass | 0x1F | `void Unk_01F(uint64 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x1 | `bool Unk_001()` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| BaseLayerClass | 0x2 | `void* Unk_002()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| BaseLayerClass | 0x3 | `void* Unk_003()` | proven | an implementation returns the address of a place in its object; 14 callers' uses | whole: no implementation may read another |
| BaseLayerClass | 0x4 | `bool Unk_004(void* pArg1)` | proven | 2 callers' uses | whole: no implementation may read another |
| BaseLayerClass | 0x5 | `void Unk_005(uint32 nArg1, void* pArg2)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BaseLayerClass | 0x6 | `void* Unk_006()` | proven | an implementation returns the address of a place in the image; 26 callers' uses | whole: no implementation may read another |
| BaseLayerClass | 0x7 | `void Unk_007(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x8 | `void Unk_008(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x9 | `void Unk_009()` | proven | 2 of 4 implementations return nothing, none a value | whole: no implementation may read another |
| BaseLayerClass | 0xA | `void* Unk_00A()` | proven | an implementation returns the address of a place in its object; 2 callers' uses | whole: no implementation may read another |
| BaseLayerClass | 0xB | `void Unk_00B()` | proven | 1 of 36 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| BaseLayerClass | 0xC | `void Unk_00C(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0xD | `void Unk_00D(uint64 nArg1, ...)` | partial | 1 of 4 implementations returns nothing, none a value | open: an implementation may read more |
| BaseLayerClass | 0xE | `void Unk_00E()` | proven | 1 of 4 implementations returns nothing, none a value | whole: no implementation may read another |
| BaseLayerClass | 0xF | `void Unk_00F()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| BaseLayerClass | 0x10 | `void Unk_010(...)` | partial | 3 of 188 implementations return nothing, none a value | open: an implementation may read more |
| BaseLayerClass | 0x11 | `void Unk_011(...)` | partial | 4 of 75 implementations return nothing, none a value | open: an implementation may read more |
| BaseLayerClass | 0x12 | `void Unk_012()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| BaseLayerClass | 0x13 | `void Unk_013(void* pArg1, uint64 nArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x14 | `void Unk_014()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BaseLayerClass | 0x15 | `void Unk_015(...)` | partial | 6 of 107 implementations return nothing, none a value | open: an implementation may read more |
| BaseLayerClass | 0x16 | `void Unk_016()` | proven | 1 of 20 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| BaseLayerClass | 0x17 | `void Unk_017(uint64 nArg1, ...)` | partial | 1 of 38 implementations returns nothing, none a value | open: an implementation may read more |
| BaseLayerClass | 0x1C | `void Unk_01C(uint64 nArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x1D | `void Unk_01D(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x1E | `void Unk_01E(uint64 nArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BaseLayerClass | 0x1F | `void Unk_01F(uint64 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x1 | `bool Unk_001()` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| BrushBase | 0x2 | `void* Unk_002()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| BrushBase | 0x3 | `void* Unk_003()` | proven | an implementation returns the address of a place in its object; 14 callers' uses | whole: no implementation may read another |
| BrushBase | 0x4 | `bool Unk_004(void* pArg1)` | proven | 2 callers' uses | whole: no implementation may read another |
| BrushBase | 0x5 | `void Unk_005(uint32 nArg1, void* pArg2)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BrushBase | 0x6 | `void* Unk_006()` | proven | an implementation returns the address of a place in the image; 26 callers' uses | whole: no implementation may read another |
| BrushBase | 0x7 | `void Unk_007(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x8 | `void Unk_008(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x9 | `void Unk_009()` | proven | 2 of 4 implementations return nothing, none a value | whole: no implementation may read another |
| BrushBase | 0xA | `void* Unk_00A()` | proven | an implementation returns the address of a place in its object; 2 callers' uses | whole: no implementation may read another |
| BrushBase | 0xB | `void Unk_00B()` | proven | 1 of 36 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| BrushBase | 0xC | `void Unk_00C(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0xD | `void Unk_00D(uint64 nArg1, ...)` | partial | 1 of 4 implementations returns nothing, none a value | open: an implementation may read more |
| BrushBase | 0xE | `void Unk_00E()` | proven | 1 of 4 implementations returns nothing, none a value | whole: no implementation may read another |
| BrushBase | 0xF | `void Unk_00F()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| BrushBase | 0x10 | `void Unk_010(...)` | partial | 3 of 188 implementations return nothing, none a value | open: an implementation may read more |
| BrushBase | 0x11 | `void Unk_011(...)` | partial | 4 of 75 implementations return nothing, none a value | open: an implementation may read more |
| BrushBase | 0x12 | `void Unk_012()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| BrushBase | 0x13 | `void Unk_013(void* pArg1, uint64 nArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x14 | `void Unk_014()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| BrushBase | 0x15 | `void Unk_015(...)` | partial | 6 of 107 implementations return nothing, none a value | open: an implementation may read more |
| BrushBase | 0x16 | `void Unk_016()` | proven | 1 of 20 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| BrushBase | 0x17 | `void Unk_017(uint64 nArg1, ...)` | partial | 1 of 38 implementations returns nothing, none a value | open: an implementation may read more |
| BrushBase | 0x1C | `void Unk_01C(uint64 nArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x1D | `void Unk_01D(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x1E | `void Unk_01E(uint64 nArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| BrushBase | 0x1F | `void Unk_01F(uint64 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CBehaviorVisualization | 0x23 | `void Unk_023(uint32 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CBehaviorVisualization | 0x24 | `void Unk_024(uint32 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x23 | `void Unk_023()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x24 | `void Unk_024(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x25 | `void Unk_025()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x26 | `void Unk_026(uint32 nArg1, bool bArg2, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x27 | `void Unk_027(void* pArg1, uint64 nArg2, uint64 nArg3, uint8 nArg4)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x28 | `void Unk_028(void* pArg1, bool bArg2, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x29 | `void Unk_029()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x2A | `void Unk_02A()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x2B | `void Unk_02B()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x2C | `void Unk_02C()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x2D | `void Unk_02D()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x2E | `void Unk_02E()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x2F | `void Unk_02F(float fArg1)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x30 | `void Unk_030()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x31 | `void Unk_031(...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x32 | `void Unk_032(uint32 nArg1)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x33 | `void Unk_033(uint32 nArg1, uint64 nArg2, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x34 | `void Unk_034(...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x35 | `void Unk_035()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x36 | `void Unk_036(void* pArg1, uint32 nArg2, uint32 nArg3, uint8 nArg4, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x37 | `void Unk_037(void* pArg1, void* pArg2, void* pArg3, uint8 nArg4, uint8 nArg5, uint32 nArg6)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x38 | `void Unk_038(uint8 nArg1, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x39 | `void Unk_039(db::Client_VisionMode* pVisionMode, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x3C | `void Unk_03C(void* pArg1, bool bArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x3D | `void Unk_03D(...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| CCharacter | 0x3E | `void Unk_03E()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| CCharacter | 0x43 | `void Unk_043(bool bArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x44 | `void Unk_044(uint64 nArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x45 | `void Unk_045(uint64 nArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x46 | `void Unk_046()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x47 | `void Unk_047(uint64 nArg1)` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 3 unset |
| CCharacter | 0x48 | `void Unk_048(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 3 unset |
| CCharacter | 0x49 | `void Unk_049()` | proven | 1 of 2 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| CCharacter | 0x4A | `bool Unk_04A()` | proven | a caller's use | whole: a call leaves position 2 unset |
| CCharacter | 0x4B | `void Unk_04B()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another before position 3, which a call leaves unset |
| CCharacter | 0x4C | `bool Unk_04C()` | proven | a caller's use | whole: a call leaves position 2 unset |
| CCharacter | 0x4D | `void Unk_04D()` | proven | 1 of 2 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| CCharacter | 0x4E | `void Unk_04E()` | proven | 1 of 2 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| CCharacter | 0x50 | `void Unk_050(void* pArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x53 | `void Unk_053(void* pArg1, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more; a position between is read by none |
| CCharacter | 0x54 | `void Unk_054()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x55 | `float Unk_055()` | proven | an implementation returns a float in xmm0 | whole: no implementation may read another |
| CCharacter | 0x56 | `void Unk_056(db::Combat_Node* pNode, db::Combat_Attack* pAttack, void* pArg3, uint64 nArg4, uint64 nArg5, uint64 nArg6, uint64 nArg7)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x57 | `void Unk_057(db::Combat_Node* pNode, db::Combat_Attack* pAttack, uint64 nArg3, void* pArg4)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x5C | `void Unk_05C()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x5D | `void Unk_05D()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x5E | `void Unk_05E()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x5F | `void Unk_05F()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x60 | `void Unk_060()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x6C | `void Unk_06C(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x6F | `void Unk_06F(void* pArg1, void* pArg2, bool bArg3, uint8 nArg4, bool bArg5)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x70 | `bool Unk_070(int32 nArg1)` | proven | 6 callers' uses | whole: no implementation may read another |
| CCharacter | 0x71 | `bool Unk_071(uint32 nArg1)` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| CCharacter | 0x72 | `void Unk_072()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x73 | `void Unk_073(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x74 | `void Unk_074(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x75 | `void Unk_075()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| CCharacter | 0x76 | `void Unk_076(uint64 nArg1)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| CCharacter | 0x77 | `void Unk_077()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x78 | `void Unk_078()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x79 | `void Unk_079()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x7A | `void Unk_07A()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x7B | `void Unk_07B()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x7C | `void Unk_07C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x7D | `void Unk_07D()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x7E | `void Unk_07E()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x7F | `void Unk_07F(db::AI_CharacterTypes* pCharacterTypes)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x80 | `void Unk_080()` | proven | 1 of 2 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| CCharacter | 0x81 | `void Unk_081()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x82 | `void Unk_082(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x83 | `void Unk_083(bool bArg1)` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 3 unset |
| CCharacter | 0x85 | `void Unk_085(void* pArg1, void* pArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacter | 0x86 | `void Unk_086()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CCharacter | 0x87 | `void Unk_087()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacter | 0x88 | `void Unk_088(db::Character_Models* pModels)` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 3 unset |
| CCharacterVisualization | 0x23 | `void Unk_023(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacterVisualization | 0x24 | `void Unk_024(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CCharacterVisualization | 0x25 | `void* Unk_025()` | proven | an implementation returns the address of a place in the image | whole: no implementation may read another |
| CCharacterVisualization | 0x26 | `void Unk_026()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacterVisualization | 0x27 | `void Unk_027()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacterVisualization | 0x28 | `void Unk_028()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CCharacterVisualization | 0x29 | `void Unk_029(uint32 nArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| CClientCinematicEffectBase | 0x27 | `void Unk_027()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CClientCinematicEffectBase | 0x28 | `void Unk_028()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| CClientCinematicEffectBase | 0x29 | `bool Unk_029()` | proven | 2 callers' uses | whole: no implementation may read another |
| CClientCinematicLightBase | 0x27 | `void Unk_027()` | proven | 1 of 4 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| CClientCinematicLightBase | 0x28 | `void* Unk_028(void* pArg1)` | proven | 14 callers' uses | whole: a call leaves position 3 unset |
| CClientCinematicNonAnimPropEdit | 0x23 | `void Unk_023()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CClientCinematicNonAnimPropEdit | 0x24 | `void Unk_024(uint32 nArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CClientCinematicNonAnimPropEdit | 0x25 | `void Unk_025()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CClientCinematicNonAnimPropEdit | 0x26 | `void Unk_026()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CClientModelBase | 0x20 | `void Unk_020(void* pArg1, uint32 nArg2, ...)` | partial | not proven: no implementation or caller proves its type | open: a position between is read by none |
| CPlayerObj | 0x89 | `void Unk_089()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CinematicMaterialController | 0x23 | `void Unk_023()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| CinematicMaterialController | 0x24 | `void Unk_024(uint32 nArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CinematicMaterialController | 0x25 | `void Unk_025()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| CinematicMaterialController | 0x26 | `void Unk_026()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| ConstraintBase | 0x23 | `bool Unk_023(void* pArg1, void* pArg2)` | proven | a caller's use | whole: no implementation may read another |
| ConstraintBase | 0x24 | `void Unk_024(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 3 unset |
| ConstraintBase | 0x25 | `void Unk_025(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 3 unset |
| EffectPreviewer | 0x23 | `void Unk_023(uint64 nArg1, void* pArg2, bool bArg3, void* pArg4)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| EffectPreviewer | 0x24 | `void Unk_024(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| GameBase | 0x22 | `void Unk_022(void* pArg1, uint64 nArg2, uint32 nArg3)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| InventoryItem | 0x23 | `void Unk_023(void* pArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| InventoryItem | 0x24 | `bool Unk_024()` | proven | every implementation (2) returns 0 or 1, in al | whole: no implementation may read another |
| LightBase | 0x23 | `void Unk_023(void* pArg1, void* pArg2)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| LightBase | 0x24 | `void Unk_024()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| LightBase | 0x25 | `void Unk_025()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| LightBase | 0x26 | `void Unk_026()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| LightBase | 0x27 | `void Unk_027(bool bArg1)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| LightBase | 0x28 | `void Unk_028()` | result | not proven: no implementation or caller proves its type | whole: a call leaves position 2 unset |
| LightBase | 0x29 | `void Unk_029()` | proven | 1 of 9 implementations returns nothing, none a value | whole: a call leaves position 2 unset |
| LightBase | 0x2A | `void* Unk_02A(void* pArg1)` | proven | 20 callers' uses | whole: a call leaves position 3 unset |
| NPC | 0x89 | `bool Unk_089()` | proven | every implementation (1) returns 0 or 1, in al | whole: no implementation may read another |
| OutdoorShadowComponent | 0x23 | `void* Unk_023()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| OutdoorShadowComponent | 0x24 | `void* Unk_024()` | proven | an implementation returns the address of a place in its object | whole: no implementation may read another |
| PhysicsTestRay | 0x25 | `void Unk_025(uint8 nArg1)` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| PhysicsTestRay | 0x26 | `void Unk_026()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| PhysicsTestRay | 0x29 | `void Unk_029()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| ScriptRelay | 0x23 | `void Unk_023()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| SpecialFX | 0x23 | `void Unk_023(bool bArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| SpecialFXSeq | 0x23 | `void Unk_023(bool bArg1)` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| TriggerSpatialBase | 0x2A | `void Unk_02A(bool bArg1, ...)` | partial | not proven: callers use the result, which proves no type | open: an implementation may read more |
| TriggerSpatialBase | 0x2B | `void Unk_02B()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| TriggerSpatialBase | 0x2C | `void Unk_02C()` | proven | 1 of 1 implementations returns nothing, none a value | whole: no implementation may read another |
| TriggerSpatialBase | 0x2D | `void Unk_02D()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| TriggerSpatialBase | 0x2E | `void Unk_02E()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldMapNavMarker | 0x23 | `void Unk_023(bool bArg1, ...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| WorldMapNavMarker | 0x24 | `void Unk_024(...)` | partial | not proven: no implementation or caller proves its type | open: an implementation may read more |
| WorldUIInteractable | 0x25 | `void Unk_025(void* pArg1)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| WorldUIInteractable | 0x26 | `void Unk_026(...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x27 | `void* Unk_027()` | proven | a caller's use | whole: no implementation may read another |
| WorldUIInteractable | 0x28 | `void Unk_028()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| WorldUIInteractable | 0x29 | `void Unk_029(uint64 nArg1, bool bArg2, ...)` | partial | 1 of 2 implementations returns nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x2A | `void Unk_02A()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x2B | `void Unk_02B()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x2C | `void Unk_02C()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x2D | `void Unk_02D()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| WorldUIInteractable | 0x2E | `void Unk_02E()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x2F | `void Unk_02F()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x30 | `void Unk_030()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x31 | `void Unk_031()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x32 | `void Unk_032()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x33 | `void Unk_033()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| WorldUIInteractable | 0x34 | `void Unk_034()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x35 | `void Unk_035()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x36 | `void Unk_036()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x37 | `void Unk_037()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x38 | `void* Unk_038()` | proven | an implementation returns the address of a place in the image | whole: no implementation may read another |
| WorldUIInteractable | 0x39 | `void Unk_039()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x3A | `uint8 Unk_03A()` | proven | a caller's use | whole: no implementation may read another |
| WorldUIInteractable | 0x3B | `void Unk_03B()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x3C | `void* Unk_03C()` | proven | an implementation returns the address of a place in the image | whole: no implementation may read another |
| WorldUIInteractable | 0x3D | `void Unk_03D()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x3E | `void Unk_03E()` | result | not proven: no implementation or caller proves its type | whole: no implementation may read another |
| WorldUIInteractable | 0x3F | `void* Unk_03F()` | proven | 8 callers' uses | whole: no implementation may read another |
| WorldUIInteractable | 0x40 | `void Unk_040()` | result | not proven: callers use the result, which proves no type | whole: no implementation may read another |
| WorldUIInteractable | 0x41 | `void Unk_041(...)` | partial | 2 of 3 implementations return nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x42 | `void Unk_042(...)` | partial | 2 of 3 implementations return nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x43 | `void Unk_043(...)` | partial | 1 of 5 implementations returns nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x44 | `void Unk_044(uint8 nArg1, bool bArg2)` | proven | 2 of 5 implementations return nothing, none a value | whole: a call leaves position 4 unset |
| WorldUIInteractable | 0x45 | `void Unk_045(uint64 nArg1, bool bArg2, ...)` | partial | 2 of 5 implementations return nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x46 | `void Unk_046(...)` | partial | 1 of 5 implementations returns nothing, none a value | open: an implementation may read more |
| WorldUIInteractable | 0x47 | `void Unk_047()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| WorldUIInteractable | 0x48 | `void Unk_048()` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |
| WorldUIInteractable | 0x49 | `void* Unk_049()` | proven | a caller's use | whole: no implementation may read another |
| WorldUIInteractable | 0x4A | `void Unk_04A(void* pArg1)` | proven | 1 of 2 implementations returns nothing, none a value | whole: no implementation may read another |

## Non-virtual methods Lua reaches (744: 211 proven, 526 with proven parameters and an unproven return type, 7 unproven)

Each class's header lists its own, with the Lua method that proves each and its address on each build (roadmap 1.7). Reasons, by how many functions give each:

- 399: nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it
- 31: nothing uses its result, and its code may return one; its uses at its 2 call sites in the exe prove no type
- 27: nothing uses its result, and its code may return one; none of its 2 call sites in the exe reads it
- 16: nothing uses its result, and its code may return one; its uses at its 3 call sites in the exe prove no type
- 11: nothing uses its result, and its code may return one; its uses at its 4 call sites in the exe prove no type
- 11: nothing uses its result, and its code may return one; none of its 3 call sites in the exe reads it
- 7: nothing uses its result, and its code may return one; its uses at its 5 call sites in the exe prove no type
- 5: nothing uses its result, and its code may return one; none of its 4 call sites in the exe reads it
- 5: nothing uses its result, and its code may return one; none of its 5 call sites in the exe reads it
- 4: argument 3 (int32) is passed 1 bytes wide
- 3: argument 2 (int32) is passed 1 bytes wide
- 3: nothing uses its result, and its code may return one; its uses at its 8 call sites in the exe prove no type
- 3: nothing uses its result, and its code may return one; none of its 6 call sites in the exe reads it
- 2: nothing uses its result, and its code may return one; its uses at its 7 call sites in the exe prove no type
- 1: argument 4 (int32) is passed 1 bytes wide
- 1: nothing uses its result, and its code may return one; its uses at its 13 call sites in the exe prove no type
- 1: nothing uses its result, and its code may return one; its uses at its 18 call sites in the exe prove no type
- 1: nothing uses its result, and its code may return one; its uses at its 6 call sites in the exe prove no type
- 1: nothing uses its result, and its code may return one; its uses at its 9 call sites in the exe prove no type
- 1: nothing uses its result, and its code may return one; none of its 8 call sites in the exe reads it
- 1: nothing uses its result, and its code may return one; none of its 9 call sites in the exe reads it
- 1: the call also passes a value (self) in r9, which its code reads
- 1: the parameters it is passed leave a position out

Handlers that name no function, and names refused (116):

- AINavMeshObstacle:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeAbstract:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeAnimate:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeAnimatedAttack:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeAttackFixedTarget:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeAttract:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeBattle:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeConfinement:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeElevateTransientAlarm:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeFixedArcher:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeFlee:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeGoto:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodePatrol:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeRangedAttack:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeRetreat:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeRoute:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AINodeSet:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnCloset:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientBase:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientBodyGuard:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientGangMember:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientGangSimEvent:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientLocation:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientQuestJob:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientQuestJobNormal:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerAmbientSet:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AISpawnerVignetteSet:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AIStimulusEmitterEvent:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AIStimulusEmitterPersistent:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AlarmAreaListener:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AreaListener:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ArenaCameraDirector:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AtmosphereController:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AtmosphereVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- AvianMarker:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CCharacter:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CClientCinematicModel:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CClientKeyframer:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CPlayerObj:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- Camera:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CameraPoint:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CharacterProp:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CinemaPlayer:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CombatExplosion:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CombatListener:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CombatProjectileEmitter:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CombatProp:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CombatTrapPlacement:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- CombatTrapWorld:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ConstraintBase:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- DOGTagOverrideVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- DynamicObjectGroup:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- DynamicObjectGroupBrush:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- DynamicOffMeshLink:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- EventCounter:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- Faction:SetPlayerBodyguard: Lua argument 1, 3 goes elsewhere
- FactionMemberProp:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- FireProp:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- FireVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- GameBase:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- GameStartPoint:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- Group:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- InventoryItemUI:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- KeyFramer:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LightBase:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LightController:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LightCube:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LightDirectional:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LightSpot:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LightStaticVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- LookAtTrigger:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- MapCanvas:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- MapMarker:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- MapPath:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- MobController:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- NPC:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- NavMarker:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- PhysicsImpulseDirectional:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- PhysicsImpulseRadial:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- PhysicsTestCollect:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- PhysicsTestRay:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- Prop:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- Quest:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- QuestRelay:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- QuestSystem:StartAmbientQuest: Lua argument 1 is the receiver (the class table a colon call passes), unused
- QuestTrigger:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ResurrectionPoint:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ResurrectionTower:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ScaleAlpha:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ScenarioOverrideVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ScriptRelay:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ScriptTimer:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- SeeingStone:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- ShadowVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- SnowVolume:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- Sound:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- SpecialFX:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- SpecialFXSeq:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- SpiderHabitatMarker:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- StreamingStamp:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- System:FortDefenseEliminateFactionMember: Lua argument 1 is the receiver (the class table a colon call passes), unused
- System:SetCinematicReference: Lua argument 1, 2 goes elsewhere
- TeleportPoint:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- TriggerSpatialBase:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- TriggerSpatialDims:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- TriggerSpatialShape:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- VolumeController:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldActiveTag:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldCameraController:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldFocusPuzzle:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldModel:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldModelBase:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldNote:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldPerspectivePuzzle:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused
- WorldPuzzleDoor:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused

## Free functions static Lua functions name (23: 7 proven, 8 with proven parameters and an unproven return type, 8 unproven)

Each the one engine function a static script function's handler calls with every Lua argument, its other calls only keeping the Lua stack; declared in `include/sow/script/<Class>.hpp` (roadmap 3.10).

| Function | Lua | Address | Signature | Status | Why not proven |
| --- | --- | --- | --- | --- | --- |
| CombatManager::DoesAttackUseCategory | CombatManager:DoesAttackUseCategory | 0x27745c | `bool DoesAttackUseCategory(db::Record* pArg1, db::Record* pArg2)` | proven | - |
| DifficultyMgr::SetScriptDifficultyRange | DifficultyMgr:SetScriptDifficultyRange | 0x1d86fd8 | `void SetScriptDifficultyRange(db::Record* pScriptDifficultyRange)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| Engine::GetActivePlayer | Engine:GetActivePlayer | 0x360950 | `BaseClass* GetActivePlayer()` | proven | - |
| Faction::ForceRemoveAllSimEvents | Faction:ForceRemoveAllSimEvents | 0x1d86c00 | `void ForceRemoveAllSimEvents(db::Record* pArg1)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| Faction::ForceRepickBundles | Faction:ForceRepickBundles | 0x103ed80 | `void ForceRepickBundles()` | unproven | its code reads r9, xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| Faction::IsEventOnEventList | Faction:IsEventOnEventList | 0x723ddc | `bool IsEventOnEventList(db::Record* pArg1, db::Record* pArg2)` | proven | - |
| Faction::IsTraitOnTraitList | Faction:IsTraitOnTraitList | 0x4b3788 | `bool IsTraitOnTraitList(db::Record* pArg1, db::Record* pArg2)` | proven | - |
| FortAssaultMgr::DeactivateJobGroup | FortAssaultMgr:DeactivateJobGroup | 0x11721e8 | `void DeactivateJobGroup(db::Record* pArg1, db::Record* pArg2)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| Math::GetRandomFloat | Math:GetRandomFloat | 0x114a314 | `float GetRandomFloat(float fArg1, float fArg2)` | proven | - |
| Math::GetRandomInt | Math:GetRandomInt | 0x164918 | `int32 GetRandomInt(int32 nArg1, int32 nArg2)` | proven | - |
| QuestSystem::MarkQuestComplete | QuestSystem:MarkQuestComplete | 0x103ef50 | `void MarkQuestComplete(uint64 nArg1, uint64 nArg2)` | unproven | argument 2 has no C type; the call also passes a value (field) in r9, which its code reads; the parameters it is passed leave a position out |
| System::ActivatePerspectivePuzzle | System:ActivatePerspectivePuzzle | 0x1d86b40 | `void ActivatePerspectivePuzzle(db::Record* pArg1)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::AdvanceTimeOfDay | System:AdvanceTimeOfDay | 0x1787d08 | `void AdvanceTimeOfDay()` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::ClearUIHUDCapturePointWidget | System:ClearUIHUDCapturePointWidget | 0x7e0f38 | `void ClearUIHUDCapturePointWidget()` | result | nothing uses its result, and its code may return one; none of its 2 call sites in the exe reads it |
| System::DisableAlarm | System:DisableAlarm | 0x1aa08a0 | `void DisableAlarm(db::Record* pAlarm)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::DisplayTrialModeUpsell | System:DisplayTrialModeUpsell | 0xca3e80 | `void DisplayTrialModeUpsell()` | unproven | its code reads 557, 558, 559, 560, r8, r9, rdx, xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::ElevateAlarmLevel | System:ElevateAlarmLevel | 0x1aa0974 | `void ElevateAlarmLevel(db::Record* pArg1)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::GetPlayer | System:GetPlayer | 0x2f9f90 | `BaseClass* GetPlayer()` | proven | - |
| System::OpenHierarchyMenuCommand | System:OpenHierarchyMenuCommand | 0x1d86cb0 | `void OpenHierarchyMenuCommand()` | unproven | its code reads xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::OpenHierarchyMenuInterrogation | System:OpenHierarchyMenuInterrogation | 0x1d86d50 | `void OpenHierarchyMenuInterrogation()` | unproven | its code reads xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::OpenHierarchyMenuNormal | System:OpenHierarchyMenuNormal | 0x1d86df8 | `void OpenHierarchyMenuNormal()` | unproven | its code reads r9, xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::OpenHierarchyMenuReplay | System:OpenHierarchyMenuReplay | 0x1d86e80 | `void OpenHierarchyMenuReplay()` | unproven | its code reads xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::SetAlarmLevel | System:SetAlarmLevel | 0x1aa0a80 | `void SetAlarmLevel(db::Record* pArg1, db::Record* pArg2, uint32 nArg3)` | unproven | the call also passes the constant 0 in r8, which its code reads |

Static handlers that name no free function, and names refused (212):

- 0x1d86bcc: 2 script functions name it (System::ChangeForecast, System::ChangeWeather)
- 0x1d86f28: 2 script functions name it (System::DebugScreenFade, System::ScreenFadeForAll)
- 0x626c98: 2 script functions name it (System::SlowMoStart, System::SlowMoStop)
- AISpawnManager::RemoveAllAmbientAI: its code reads xmm0, which no Lua argument fills: position 1 may be a method's this or a parameter the walk does not follow
- AISpawnManager:AddScenarioOverrideRecord: it calls 0xf39810 on an object the global 0x26ffbe8 leads to: a method of that object's class, not a free function
- AISpawnManager:AddScenarioOverrideRecordPersistent: it calls 0xf39810 on an object the global 0x26ffbe8 leads to: a method of that object's class, not a free function
- AISpawnManager:CalcNumFactionMembersForHijackRecord: it pushes a value it makes of a Lua argument itself
- AISpawnManager:Debug_ResetScenarioMgr: it calls no engine function
- AISpawnManager:Disable: it calls no engine function
- AISpawnManager:Enable: it calls no engine function
- AISpawnManager:ForceAISpawnerSet: it calls 2 functions with its arguments or for its results
- AISpawnManager:ForceAISpots: it calls 0x713ed0 on an object the global 0x26ffbe8 leads to: a method of that object's class, not a free function
- AISpawnManager:RemoveScenarioOverrideRecord: it calls 0x5ef37c on an object the global 0x26ffbe8 leads to: a method of that object's class, not a free function
- AISystem:RemoveBodyStimuli: it calls 0x190f1c, 0x19b68d4, none given a Lua argument or pushed
- CCharacter:AttachCombatProp: it calls through a table
- CCharacter:DetachCombatProp: it calls through a table
- CCharacter:PreventFactionMemberDeath: it calls through a table
- CCharacter:TriggerBehaviorStateDispatchEvents: it stores a Lua argument in memory and calls through a table
- CPlayerObj:OnNPCReleasedFromCage: it calls through a table
- CPlayerObj:Script_OnEnterThermalVent: it calls through a table
- CPlayerObj:Script_OnExitThermalVent: it calls through a table
- CombatTrapPlacement:RemoveTrapInstance: it calls through a table
- DOGMgr:SetDOGsToState: it calls 0x19fd584 on an object the global 0x26ffab0 leads to: a method of that object's class, not a free function
- DOGMgr:SetDOGsToStateList: it calls 2 functions with its arguments or for its results
- DOGMgr:SetVisGroupVisible: it calls 0x19fd5e0 on an object the global 0x26ffab0 leads to: a method of that object's class, not a free function
- DifficultyMgr:ClearLockedAITemplates: it calls no engine function
- DifficultyMgr:GetSpawnLimit: it pushes a value it makes of a Lua argument itself
- DifficultyMgr:LockAITemplate: it calls no engine function
- DifficultyMgr:UnlockAITemplate: it calls no engine function
- Faction:AddFactionEventJobSourceAndOther: it calls 0x1b5a47c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:AddFactionEventJobSourceAndOtherForFaction: it calls 0x1b5a47c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:AddFactionSimEventPicker: it also calls 0x18de04
- Faction:ApplyAreaOwnershipTransform: it calls 0xf624e0 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:ApplyFortUpgradeTransform: it calls 4 functions with its arguments or for its results
- Faction:AutoFillAssaultGroups: it calls 0x1b5a96c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:CanSpawnLocation: it pushes a value it makes of a Lua argument itself
- Faction:ClearForcedBundleVolume: it calls no engine function
- Faction:CreateAndProcessFactionEvent_Job: it calls 2 functions with its arguments or for its results
- Faction:CreateEmergencyPlayerFollower: it calls 0x18de04, 0x1c1cb20, none given a Lua argument or pushed
- Faction:CreateFactionMemberBuilder: it calls 0x1b5b824 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:DEBUG_ActivateSimEventSequence: it calls no engine function
- Faction:DEBUG_AddFactionEvent: it calls no engine function
- Faction:DEBUG_AddFactionEventJobOther: it calls no engine function
- Faction:DEBUG_AddFactionEventJobSourceAndOther: it calls no engine function
- Faction:DEBUG_AddFactionEventPos: it calls no engine function
- Faction:DEBUG_AddFactionEventSubjectAndOtherRowCol: it calls no engine function
- Faction:DEBUG_AddZonePower: it calls no engine function
- Faction:DEBUG_ApplyFortUpgradeTransform: it calls no engine function
- Faction:DEBUG_ClearBundlePredicates: it calls 0x18de04, 0x191830, 0x4b1410, none given a Lua argument or pushed
- Faction:DEBUG_GetFactionBundleCountX: no result of it is pushed
- Faction:DEBUG_GetFactionBundleCountY: it calls 2 functions with its arguments or for its results
- Faction:DEBUG_GetFactionTarget: it calls no engine function
- Faction:DEBUG_GrantFortUpgrade: it calls 0x1b5ba1c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:DEBUG_LoadFactionBundle: it calls 0x1c3d3fc on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:DEBUG_PassBundlePredicate: it calls 0x1b5b974 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:DEBUG_ResetAllMonuments: it calls no engine function
- Faction:DEBUG_ResetAllMonumentsForFaction: it calls no engine function
- Faction:DEBUG_ResetFaction: it calls no engine function
- Faction:DEBUG_ResetFactionRole: it calls no engine function
- Faction:DEBUG_ResetFactionTrait: it calls no engine function
- Faction:DEBUG_SetFortToUpgradeGroup: it calls 0x1b5ba1c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:DEBUG_SetFortUpgrade: it calls 2 functions with its arguments or for its results
- Faction:DEBUG_SetJobFillChance: it calls no engine function
- Faction:DEBUG_SetJobGroupSize: it calls no engine function
- Faction:DEBUG_SetLocationSimEvent: it calls no engine function
- Faction:DEBUG_SetZoneOwnership: it calls no engine function
- Faction:DoJobsOverlap: it pushes a value it makes of a Lua argument itself
- Faction:FlipAllSpies: it calls 0x18de04, 0x1c1e818, none given a Lua argument or pushed
- Faction:ForceInsideBundleVolume: it stores a Lua argument in a global
- Faction:ForceOutsideAllBundleVolumes: it calls no engine function
- Faction:GenerateSimEventForOverlord: it calls 2 functions with its arguments or for its results
- Faction:GetAreaPlayerOwned: it pushes a value it makes of a Lua argument itself
- Faction:GetFactionPlayerOwned: it pushes a value it makes of a Lua argument itself
- Faction:GetMonumentIsAlive: it pushes a value it makes of a Lua argument itself
- Faction:GetOutpostCount_PlayerFollowerOrEmpty: it pushes a value it makes of a Lua argument itself
- Faction:GetOverlordTribe: it calls 0x1e4bd8 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:GetPlayerFollowerCount: it calls 0x1b5c7b8 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:GetPlayerFollowerCountWithFilter: it pushes a value it makes of a Lua argument itself
- Faction:HasFactionMemberAtPosition: it calls 0x16e128 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:HasFortUpgrade: it pushes a value it makes of a Lua argument itself
- Faction:HasFortUpgradeEquipped: it pushes a value it makes of a Lua argument itself
- Faction:IsOverlordTribeOnList: it pushes a value it makes of a Lua argument itself
- Faction:IsPlayerFollower: it calls 0x16e128 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:RemoveFortUpgradeList: it also calls 0x1150460, 0x1b5e448
- Faction:SetAllCurrentWorldAreasPlayerOwned: it calls 0x1b5eca8 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:SetAreaPlayerOwned: it calls 0x1b5eca8 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:SetMonumentIsAlive: it calls 0x1c5fdf4 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:TriggerAmbush: it calls 0x6ddcb8 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- Faction:VacateLocationList: it calls 0xf6c4d0 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- FireManager:ExtinguishAllFire: it calls no engine function
- FireManager:StartAllFiresOnScreen: it stores a Lua argument in a global
- FortAssaultMgr::DisableTagGroup: its Lua arguments begin at position 2: position 1 may be a method's this or a parameter the walk does not follow
- FortAssaultMgr::GetJobGroupActive: its Lua arguments begin at position 2: position 1 may be a method's this or a parameter the walk does not follow
- FortAssaultMgr:ActivateJobGroup: it calls 3 functions with its arguments or for its results
- FortAssaultMgr:ChangeComposition: it calls 0x1a9f088 on an object the global 0x26ffc08 leads to: a method of that object's class, not a free function
- FortAssaultMgr:GetCurrentStage: it calls no engine function
- FortAssaultMgr:GetEnabled: it calls no engine function
- FortAssaultMgr:GetJobGroupGangMembers: it calls 2 functions with its arguments or for its results
- FortAssaultMgr:GetPlayerSide: it calls no engine function
- FortAssaultMgr:InstantiateTagGroup: it pushes a value it makes of a Lua argument itself
- FortAssaultMgr:PublishDemoOrc: it calls no engine function
- FortAssaultMgr:SelectAllNPCsMatchingFilter: it also calls 0x115f358
- FortAssaultMgr:SetStage: it calls 0x74c1d8 on an object the global 0x26ffc08 leads to: a method of that object's class, not a free function
- FortAssaultMgr:TelemetryMarkAsWon: it calls no engine function
- MapMarkerUtilities:ClearNavMarkerObject: it calls 2 functions with its arguments or for its results
- Math:Ceiling: it pushes a value it makes of a Lua argument itself
- Math:Floor: it pushes a value it makes of a Lua argument itself
- Math:Modulus: it calls no engine function
- Math:Round: it pushes a value it makes of a Lua argument itself
- NPC:DEBUG_AnimateRecoil: it calls through a table
- NPC:QueuePresentation: it stores a Lua argument in memory and calls through a table
- ParticleSurface:Cast: it calls through a table
- QuestSystem::GetActiveQuest: its code reads rcx, which no Lua argument fills: position 1 may be a method's this or a parameter the walk does not follow
- QuestSystem:ActivateQuest: it calls 2 functions with its arguments or for its results
- QuestSystem:ClearFailObject: it calls 2 functions with its arguments or for its results
- QuestSystem:DEBUG_CompleteQuest: it calls no engine function
- QuestSystem:DisplayObjective: it calls 2 functions with its arguments or for its results
- QuestSystem:FailObjective: it calls 2 functions with its arguments or for its results
- QuestSystem:FailQuest: it calls 2 functions with its arguments or for its results
- QuestSystem:GetActiveOrActivatingQuest: it calls 2 functions with its arguments or for its results
- QuestSystem:GetIsActive: it pushes a value it makes of a Lua argument itself
- QuestSystem:GetIsComplete: it pushes a value it makes of a Lua argument itself
- QuestSystem:GetObjectiveComplete: it calls 2 functions with its arguments or for its results
- QuestSystem:GetObjectiveFailed: it calls 2 functions with its arguments or for its results
- QuestSystem:IncrementObjective: it calls 2 functions with its arguments or for its results
- QuestSystem:IsAnyCheckpointSet: it calls no engine function
- ScriptAudioManager:AddConversation: it calls 0x7b096c on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- ScriptAudioManager:AddConversationSoundObject: it calls 2 functions with its arguments or for its results
- ScriptAudioManager:KillConversation: it calls 3 functions with its arguments or for its results
- ScriptAudioManager:PauseConversation: it calls 3 functions with its arguments or for its results
- ScriptAudioManager:ResumeConversation: it calls 3 functions with its arguments or for its results
- System::AddCharacterTypeInventoryItem: its Lua arguments begin at position 2: position 1 may be a method's this or a parameter the walk does not follow
- System::BenchmarkBegin: its code reads rcx, which no Lua argument fills: position 1 may be a method's this or a parameter the walk does not follow
- System::RemoveCharacterTypeInventoryItem: its Lua arguments begin at position 2: position 1 may be a method's this or a parameter the walk does not follow
- System::RemoveDeadBodies: its code reads xmm0, which no Lua argument fills: position 1 may be a method's this or a parameter the walk does not follow
- System:ActivateRemoteScript: it pushes a value it makes of a Lua argument itself
- System:AddGlobalFXContext: it also calls 0x432078
- System:AdvanceDemoSequence: it calls through a table
- System:ApplyFactionTransform: it calls 3 functions with its arguments or for its results
- System:BenchmarkEnd: it calls 0x17c3014, 0x8c4370, none given a Lua argument or pushed
- System:CacheLoadWorldVideo: it calls 2 functions with its arguments or for its results
- System:ChangeWeatherPattern: it stores a Lua argument in a global
- System:ClearCharacterTypeInventoryItems: it calls 4 functions with its arguments or for its results
- System:ClearCurrentTarget: it calls 0x17a8c5c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:ClearCustomGPSPath: it calls 0x182e414, 0x182e80c, none given a Lua argument or pushed
- System:ClearCustomHuntLoop: it calls 0x17e686c on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- System:ClearRetreatCount: it calls 0x1ad4dc8, 0x405ea4, none given a Lua argument or pushed
- System:CreateAndProcessFactionEvent: it calls 2 functions with its arguments or for its results
- System:DEBUG_AssignFactionTargetToLocation: it calls no engine function
- System:DEBUG_GetInfoTarget: it calls no engine function
- System:DEBUG_GetNPC: it calls through a table
- System:DEBUG_SetAllFactionMemberLevel: it calls no engine function
- System:DEBUG_SimulateFramerateHitch: it calls no engine function
- System:DemoPerformInterrogation: it calls 0x1b5e044 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:DestroyBadAI: it calls 0x1154630, 0x19b3c54, none given a Lua argument or pushed
- System:DisableAlarmWaves: it calls 0x120000, 0x1a9b274, none given a Lua argument or pushed
- System:EnableAlarm: it calls 0x11fd20 on an object the global 0x26ffbf0 leads to: a method of that object's class, not a free function
- System:EnableAlarmWaves: it calls no engine function
- System:EnableCombatWidget: it calls 0x188bfa4, 0x437a9c, none given a Lua argument or pushed
- System:EnableFireObstacles: it calls through a table
- System:EnableLevelUpWidget: it calls 0x188bfa4, 0x437a9c, none given a Lua argument or pushed
- System:EndOfDemo: it calls no engine function
- System:EnterFortAssaultCompleteFlow: it calls 0x11551e4, 0x17bdcd4, none given a Lua argument or pushed
- System:EnterQuestCompleteMenu: it calls 0x17bdcd4 on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- System:FactionSimEventGenerate: it calls 0x18de04, 0x597a9c, none given a Lua argument or pushed
- System:ForceAISpawnWithName: it calls no engine function
- System:GetAlarmLevel: it calls 2 functions with its arguments or for its results
- System:GetFaction: it calls no engine function
- System:GetHierarchyTutorialViewed: it also calls 0x30c46c, 0x30f414
- System:GetObjectsWithTag: it also calls 0x115f358
- System:GetRegion: it calls no engine function
- System:GetSpawnableFactionMemberLocation: it calls 2 functions with its arguments or for its results
- System:GiveRandomFactionIntel: it calls 0x1b2c814, 0x1b5cd64, 0x30b254, 0x31cc08, none given a Lua argument or pushed
- System:HasRandomIntelToGive: it calls 0x712a34 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:HierarchyResetPreSetMemberData: it calls 2 functions with its arguments or for its results
- System:HierarchyUnlockPreSetMemberData: it calls 0x1b5cec0 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:HierarchyUnlockPreSetMemberDataTutorial: it calls 0x1b5cec0 on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:IsAnyFullScreenVideoPlaying: it calls 0x381cdc on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- System:IsDayTime: it calls 0x43ce3c on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:IsNPCBundleListLoaded: it pushes a value it makes of a Lua argument itself
- System:IsRetreatingEnabled: it calls no engine function
- System:IsTrialMode: it calls qword ptr [rdx + 0x550], none given a Lua argument or pushed
- System:LoadDefaultNPCBundleList: it calls 0xe9f300 on an object the global 0x26ffab0 leads to: a method of that object's class, not a free function
- System:LoadOverrideNPCBundleList: it calls 0xe9f330 on an object the global 0x26ffab0 leads to: a method of that object's class, not a free function
- System:LoadWorld: it calls 0x1780824 on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- System:LoadWorldCustom: it calls 0x1780824 on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- System:OnGameCompleted: it calls 0x30c46c, 0x679074, none given a Lua argument or pushed
- System:OverrideAlarmWaveTimer: it calls 0x11fd20 on an object the global 0x26ffbf0 leads to: a method of that object's class, not a free function
- System:QuitGame: it calls 0x1e6b58, qword ptr [rax + 0x130], none given a Lua argument or pushed
- System:RecalcFactionSpawnConditions: it calls no engine function
- System:RemoveBadAI: it calls 0x1154630, 0x6c0690, none given a Lua argument or pushed
- System:RemoveGlobalFXContext: it also calls 0x43509c
- System:ResetHierarchyTutorial: it also calls 0x30f414
- System:ScreenFadeWaitForStreamingStamps: it calls 0xff0b4 on an object the global 0x26ffa98 leads to: a method of that object's class, not a free function
- System:SetAICount: it stores a Lua argument in a global
- System:SetCanInterrogateAboutPresetFactionMember: it calls 2 functions with its arguments or for its results
- System:SetCanSave: it calls no engine function
- System:SetCustomHuntLoopObjects: it calls 3 functions with its arguments or for its results
- System:SetEnabledAvians: it stores a Lua argument in a global
- System:SetItemLocationRevealed: it calls 0x19c9afc on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:SetRegion: it calls 0x1b5ecdc on an object the global 0x26ffaa8 leads to: a method of that object's class, not a free function
- System:SetRegionFaction: it calls no engine function
- System:SetRetreatCount: it stores a Lua argument in a global
- System:SetRetreatingEnabled: it stores a Lua argument in a global
- System:ShowDebugMenu: it calls 0x188b120, 0x1890924, none given a Lua argument or pushed
- System:ShowHUDFortDefenseWave: it calls 0x19186dc on an object the global 0x26ffb08 leads to: a method of that object's class, not a free function
- System:WorldReset: it calls 0x178a4ac on an object the global 0x26ffab0 leads to: a method of that object's class, not a free function
- WBEventSystem:Add: it calls 2 functions with its arguments or for its results
- WBEventSystem:ClearAll: it calls 2 functions with its arguments or for its results
- WBEventSystem:Remove: it calls 2 functions with its arguments or for its results
- WorldActiveTagMgr:GetGroup: it calls 0x115f358, 0x19ff350, none given a Lua argument or pushed
- WorldActiveTagMgr:HasTag: it pushes a value it makes of a Lua argument itself

## Fields getters reach through a member (17)

What the method each getter calls returns, read as loads from `this` (roadmap 3.6): the member's offset, then the field's in the object it points at. Each getter names its field in the member's view (below).

| Method | Path | Read as | Function |
| --- | --- | --- | --- |
| CCharacter::GetCurrentCombatState | +0x26a8 -> +0x2f0 -> +0x58 | i64 | 0x3667d8 |
| CCharacter::GetHealth | +0x26a8 -> +0x42c | f32, then cvttss2si | 0x17dc5e8 |
| CCharacter::GetHealthMax | +0x26a8 -> +0x428 | f32, then cvttss2si | 0x17dc5fc |
| CCharacter::GetHealthPct | +0x26a8 -> +0x430 | f32 | 0x7aa928 |
| CCharacter::GetXPLevel | +0x26a8 -> +0x568 | i32 | 0x6b9e6c |
| CCharacter::IsDead | +0x26a8 -> +0x4a0 | i8, its truth | 0x190f1c |
| DynamicObjectGroup::GetStateRecord | +0x188 -> +0x180 | i64 | 0x5ae10c |
| NPC::GetLeader | +0x2d10 -> +0x8 -> +0x28 | i64 | 0x79fdb4 |
| NPC::IsDispatched | +0x2ce8 -> +0x921 | i8, its truth | 0x4a1c08 |
| NPC::IsInfighting | +0x2ce8 -> +0xa60 | i64, its truth | 0x1a8d1b8 |
| Quest::GetSimEventRecord | +0x210 -> +0x48 | i64 | 0x733754 |
| Quest::GetSimEventUnlockSubjectTrait | +0x210 -> +0x70 | i64 | 0x19f5464 |
| QuestRelay::GetAreaRecord | +0x140 -> +0x268 | i64 | 0x1a50cc8 |
| QuestRelay::GetQuestOverride | +0x140 -> +0x260 | i64 | 0x4f7e58 |
| QuestRelay::GetQuestRecord | +0x140 -> +0x258 | i64 | 0x7d8214 |
| QuestRelay::GetSimEventRecord | +0x140 -> +0x210 -> +0x48 | i64 | 0x1a50f3c |
| QuestRelay::GetSimEventUnlockSubjectTrait | +0x140 -> +0x210 -> +0x70 | i64 | 0x1a50f50 |

## Fields of what members point to (33, in 7 views)

The object a member points to, seen through the fields Lua methods reach in it (roadmap 3.4): each class declares a view of it nested in itself, with those fields and no size.

| Class | Member | View | Offset | Field | Type | Proof |
| --- | --- | --- | --- | --- | --- | --- |
| CCharacter | m_pCombat (+0x26A8) | CombatView | 0x428 | m_fHealthMax | float | lua:CCharacter.GetHealthMax |
| CCharacter | m_pCombat (+0x26A8) | CombatView | 0x42C | m_fHealth | float | lua:CCharacter.GetHealth |
| CCharacter | m_pCombat (+0x26A8) | CombatView | 0x430 | m_fHealthPct | float | lua:CCharacter.GetHealthPct |
| CCharacter | m_pCombat (+0x26A8) | CombatView | 0x4A0 | m_bIsDead | uint8 | lua:CCharacter.IsDead |
| CCharacter | m_pCombat (+0x26A8) | CombatView | 0x4A6 | m_bCanGainMenaceXP | uint8 | lua:CCharacter.SetCanGainMenaceXP |
| CCharacter | m_pCombat (+0x26A8) | CombatView | 0x568 | m_nXPLevel | int32 | lua:CCharacter.GetXPLevel |
| DynamicObjectGroup | m_pUnk0188 (+0x188) | Unk0188View | 0x180 | m_pStateRecord | ptr | lua:DynamicObjectGroup.GetStateRecord |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x110 | m_pFAStage | ptr | lua:NPC.GetFAStage |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x788 | m_pRemovalPolicy | ptr | lua:NPC.GetRemovalPolicy |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x7A8 | m_pDisptachConfig | record:AI_DispatchConfig | lua:NPC.SetDisptachConfig |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x878 | m_pSpawnSet | ptr | lua:NPC.GetSpawnSet |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x921 | m_bIsDispatched | uint8 | lua:NPC.IsDispatched |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x922 | m_bDispatchedOnBrandActivation | uint8 | lua:NPC.SetDispatchedOnBrandActivation |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xBD2 | m_bInvestigateDeadBodies | uint8 | lua:NPC.SetInvestigateDeadBodies |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xBD8 | m_pQuestAssociation | record:Quest_Quest | lua:NPC.SetQuestAssociation |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xCBC | m_bRouteSuspension | uint8 | lua:NPC.SetRouteSuspension |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xCBD | m_bCanGiveUpOnPlayer | uint8 | lua:NPC.SetCanGiveUpOnPlayer |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xFF0 | m_bPathfindingVIP | uint8 | lua:NPC.SetPathfindingVIP |
| NPC | m_pUnk2CF0 (+0x2CF0) | Unk2CF0View | 0xA8 | m_pPerceptionOverride | ptr | lua:NPC.SetPerceptionOverride |
| NavMarker | m_pUnk0180 (+0x180) | Unk0180View | 0x2C8 | m_pQuestRecord | record:Quest_Quest | lua:NavMarker.SetQuestRecord |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x258 | m_pQuestRecord | ptr | lua:QuestRelay.GetQuestRecord |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x260 | m_pQuestOverride | ptr | lua:QuestRelay.GetQuestOverride |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x268 | m_pAreaRecord | ptr | lua:QuestRelay.GetAreaRecord |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x288 | m_pFailureReason | ptr | lua:QuestRelay.SetFailureReason |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x290 | m_pDistanceFailureReason | ptr | lua:QuestRelay.SetDistanceFailureReason |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x298 | m_pPlayerDeathFailureReason | ptr | lua:QuestRelay.SetPlayerDeathFailureReason |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x468 | m_pNavMarkerTarget | ptr | lua:QuestRelay.SetNavMarkerTarget |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x489 | m_bAllowWarchiefReplay | uint8 | lua:QuestRelay.SetAllowWarchiefReplay |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x48F | m_bCanAwardPower | uint8 | lua:QuestRelay.SetCanAwardPower |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x490 | m_bCanAwardItems | uint8 | lua:QuestRelay.SetCanAwardItems |
| QuestRelay | m_pUnk0140 (+0x140) | Unk0140View | 0x491 | m_bClearSimEventOnCleanup | uint8 | lua:QuestRelay.SetClearSimEventOnCleanup |
| WorldCameraController | m_pUnk0120 (+0x120) | Unk0120View | 0x2A | m_bEnabled | uint8 | lua:WorldCameraController.SetEnabled |
| WorldCameraController | m_pUnk0120 (+0x120) | Unk0120View | 0x2B | m_bAllowHints | uint8 | lua:WorldCameraController.SetAllowHints |

## Abstract classes' table floors (7)

- AINodeAbstract: at least 66 slots
- AtmosphereController: at least 42 slots
- CCharacter: at least 137 slots
- CClientCinematicEditorBase: at least 39 slots
- CClientCinematicEffectBase: at least 42 slots
- CClientCinematicGameBase: at least 39 slots
- CClientCinematicNonAnimPropEdit: at least 39 slots

## Abstract classes' tables, recovered from their descendants (3)

- AINodeSmartObject: 84 slots
- AINodeUsableAbstract: 84 slots
- CinematicEffectBase: 35 slots

## C++ bases other than the ClassDef parent (7)

Each class's constructor and destructor store its C++ base's table; the header derives from that base.

- CinematicFireStream: CClientCinematicMovementBase (ClassDef parent: CinematicObject)
- SkyCamera: GameBase (ClassDef parent: BaseClass)
- WorldModelDetail: BaseClass (ClassDef parent: none, a ClassDef root)
- WorldUIFort: WorldUIInteractable (ClassDef parent: GameBase)
- WorldUIMapPointOfInterest: WorldMapNavMarker (ClassDef parent: GameBase)
- WorldUIMapZoneInfoNode: WorldMapNavMarker (ClassDef parent: GameBase)
- WorldUIRegionPoint: WorldMapNavMarker (ClassDef parent: GameBase)

## Members named by accessor bindings (288)

| Class | Offset | Member | Type | Proof |
| --- | --- | --- | --- | --- |
| AINodeAbstract | 0x16C | m_bEnabled | uint8 | lua:AINodeAbstract.GetEnabled |
| AINodeAnimate | 0x2B4 | m_bInteruptWithNewAnimate | uint8 | prop:AINodeAnimate.InteruptWithNewAnimate |
| AINodeAnimate | 0x2B5 | m_bAnimateInPlace | uint8 | prop:AINodeAnimate.AnimateInPlace |
| AINodeAnimatedAttack | 0x2B4 | m_bLockTarget | uint8 | prop:AINodeAnimatedAttack.LockTarget |
| AINodeAnimatedAttack | 0x320 | m_fRadius | float | prop:AINodeAnimatedAttack.Radius |
| AINodeAttackFixedTarget | 0x2C0 | m_fRadius | float | prop:AINodeAttackFixedTarget.Radius |
| AINodeAttract | 0x2B0 | m_nMovementSpeed | int32 | lua:AINodeAttract.SetMovementSpeed |
| AINodeAttract | 0x2B8 | m_fRadius | float | prop:AINodeAttract.Radius |
| AINodeAttract | 0x2EC | m_nMaximumCount | int32 | prop:AINodeAttract.MaximumCount |
| AINodeAttract | 0x2F0 | m_nAttractionPaused | uint8 | lua:AINodeAttract.GetAttractionPaused, lua:AINodeAttract.SetAttractionPaused |
| AINodeBattle | 0x240 | m_fReachRadius | float | prop:AINodeBattle.ReachRadius |
| AINodeBattle | 0x578 | m_pSetupRecord | record:AI_BattleNodeSetup | prop:AINodeBattle.SetupRecord |
| AINodeBattle | 0x594 | m_fCaptureAmount | float | lua:AINodeBattle.GetCaptureAmount |
| AINodeBattle | 0x598 | m_fCaptureLimit | float | lua:AINodeBattle.GetCaptureLimit |
| AINodeBattle | 0x59C | m_nCaptureNumber | int32 | lua:AINodeBattle.GetCaptureNumber, lua:AINodeBattle.SetCaptureNumber, prop:AINodeBattle.CaptureNumber |
| AINodeBattle | 0x5A0 | m_pPresentationBannerTextRecord | record:Interface_BannerPendingData | prop:AINodeBattle.PresentationBannerTextRecord |
| AINodeBattle | 0x5A9 | m_nPaused | uint8 | lua:AINodeBattle.GetPaused |
| AINodeBattle | 0x5BC | m_bCaptureAllowed | uint8 | lua:AINodeBattle.GetCaptureAllowed, lua:AINodeBattle.SetCaptureAllowed |
| AINodeConfinement | 0x178 | m_fRadius | float | prop:AINodeConfinement.Radius |
| AINodeConfinement | 0x1A8 | m_bConfineCombat | uint8 | prop:AINodeConfinement.ConfineCombat |
| AINodeDetour | 0x2B8 | m_fRadius | float | prop:AINodeDetour.Radius |
| AINodeElevateTransientAlarm | 0x2B8 | m_fRadius | float | prop:AINodeElevateTransientAlarm.Radius |
| AINodeFixedArcher | 0x318 | m_fRadius | float | prop:AINodeFixedArcher.Radius |
| AINodeFixedArcher | 0x34F | m_bIgnoreBoundaryFov | uint8 | prop:AINodeFixedArcher.IgnoreBoundaryFov |
| AINodeGather | 0x248 | m_fGatherRadius | float | prop:AINodeGather.GatherRadius |
| AINodeGoto | 0x240 | m_fReachRadius | float | prop:AINodeGoto.ReachRadius |
| AINodeGoto | 0x274 | m_bForceUsage | uint8 | prop:AINodeGoto.ForceUsage |
| AINodeGoto | 0x275 | m_bDiscardOnFailure | uint8 | prop:AINodeGoto.DiscardOnFailure |
| AINodeMenacePlace | 0x2B8 | m_fRadius | float | prop:AINodeMenacePlace.Radius |
| AINodePatrol | 0x2C8 | m_fReachedRadius | float | prop:AINodePatrol.ReachedRadius |
| AINodePatrol | 0x2DC | m_nMovementSpeed | int32 | lua:AINodePatrol.SetMovementSpeed |
| AINodeRangedAttack | 0x2B4 | m_bLockTarget | uint8 | prop:AINodeRangedAttack.LockTarget |
| AINodeRangedAttack | 0x320 | m_fRadius | float | prop:AINodeRangedAttack.Radius |
| AINodeRangedAttack | 0x350 | m_fOnAcquireRadius | float | prop:AINodeRangedAttack.OnAcquireRadius |
| AINodeRoute | 0x1D4 | m_fReachRadius | float | prop:AINodeRoute.ReachRadius |
| AINodeRoute | 0x1DC | m_nCapacity | int32 | prop:AINodeRoute.Capacity |
| AINodeSet | 0x138 | m_bEnabled | uint8 | lua:AINodeSet.GetEnabled, lua:AINodeSet.SetEnabled |
| AINodeSet | 0x140 | m_pSmartObjectOverride | record:AI_SmartObjects | lua:AINodeSet.SetSmartObjectOverride |
| AINodeSet | 0x150 | m_pAutoNodeTag | record:Record | prop:AINodeSet.AutoNodeTag |
| AINodeSmartObject | 0x240 | m_fReactivationTime | float | prop:AINodeSmartObject.ReactivationTime |
| AINodeUsableAbstract | 0x233 | m_bFace | uint8 | prop:AINodeUsableAbstract.Face |
| AINodeUsableAbstract | 0x238 | m_fAutoNodePriority | float | prop:AINodeUsableAbstract.AutoNodePriority |
| AINodeUsableAbstract | 0x23C | m_bAutoEngageOnly | uint8 | prop:AINodeUsableAbstract.AutoEngageOnly |
| AISpawnCloset | 0x1B8 | m_pOpenAnimation | record:ReferencedAssets_Animation | prop:AISpawnCloset.OpenAnimation |
| AISpawnCloset | 0x1C0 | m_pCloseAnimation | record:ReferencedAssets_Animation | prop:AISpawnCloset.CloseAnimation |
| AISpawnCloset | 0x1F8 | m_pFortAssaultSide | record:FortAssault_Side | lua:AISpawnCloset.SetFortAssaultSide, prop:AISpawnCloset.FortAssaultSide |
| AISpawnCloset | 0x200 | m_pFortAssaultTag | record:FortAssault_Side | prop:AISpawnCloset.FortAssaultTag |
| AISpawnCloset | 0x230 | m_fTimeBetweenSpawns | float | prop:AISpawnCloset.TimeBetweenSpawns |
| AISpawnCloset | 0x234 | m_fDoorCloseTime | float | prop:AISpawnCloset.DoorCloseTime |
| AISpawnCloset | 0x248 | m_nMaxAIAtOnce | int32 | prop:AISpawnCloset.MaxAIAtOnce |
| AISpawnCloset | 0x24C | m_bCanSpawnWithoutTemplate | uint8 | prop:AISpawnCloset.CanSpawnWithoutTemplate |
| AISpawnVolume | 0x180 | m_nLayout | int32 | lua:AISpawnVolume.SetLayoutColumns, lua:AISpawnVolume.SetLayoutRows |
| AISpawnVolume | 0x18C | m_bIsEnabled | uint8 | lua:AISpawnVolume.IsEnabled, lua:AISpawnVolume.SetEnabled, prop:AISpawnVolume.Enabled |
| AISpawnerAmbientBase | 0x158 | m_pArea | record:AI_SpawnAmbientArea | prop:AISpawnerAmbientBase.Area |
| AISpawnerAmbientBase | 0x168 | m_pPredicate | record:AI_SpawnAmbientPredicate | lua:AISpawnerAmbientBase.SetPredicate, prop:AISpawnerAmbientBase.Predicate |
| AISpawnerAmbientBase | 0x170 | m_pAutoNodeTag | record:Record | lua:AISpawnerAmbientBase.SetAutoNodeTag, prop:AISpawnerAmbientBase.AutoNodeTag |
| AISpawnerAmbientBase | 0x178 | m_pFortAssaultSide | record:FortAssault_Side | prop:AISpawnerAmbientBase.FortAssaultSide |
| AISpawnerAmbientBase | 0x180 | m_pFortAssaultStage | record:FortAssault_Stage | prop:AISpawnerAmbientBase.FortAssaultStage |
| AISpawnerAmbientBase | 0x188 | m_pFortAssaultTag | record:FortAssault_SpawnTag | prop:AISpawnerAmbientBase.FortAssaultTag |
| AISpawnerAmbientBase | 0x190 | m_pFortAssaultStageList | record:FortAssault_StageList | prop:AISpawnerAmbientBase.FortAssaultStageList |
| AISpawnerAmbientBase | 0x198 | m_pGruntInventoryTransform | record:Inventory_Transform | prop:AISpawnerAmbientBase.GruntInventoryTransform |
| AISpawnerAmbientBase | 0x1B0 | m_bAddToPlayersObjectSet | uint8 | prop:AISpawnerAmbientBase.AddToPlayersObjectSet |
| AISpawnerAmbientBase | 0x1B6 | m_bFortAssaultInitialSpawner | uint8 | prop:AISpawnerAmbientBase.FortAssaultInitialSpawner |
| AISpawnerAmbientBase | 0x1B7 | m_bFortAssaultCaptureSpawner | uint8 | prop:AISpawnerAmbientBase.FortAssaultCaptureSpawner |
| AISpawnerAmbientBodyGuard | 0x1F8 | m_bCanSpawnBeforeBoss | uint8 | prop:AISpawnerAmbientBodyGuard.CanSpawnBeforeBoss |
| AISpawnerAmbientGangMember | 0x1F8 | m_pAIType | record:AI_SpawnAmbientAIType | prop:AISpawnerAmbientGangMember.AIType |
| AISpawnerAmbientGangMember | 0x200 | m_bCanSpawnWithoutTrait | uint8 | prop:AISpawnerAmbientGangMember.CanSpawnWithoutGangLeaderTrait, text:AISpawnerAmbientGangMember.m_bCanSpawnWithoutTrait |
| AISpawnerAmbientGangMember | 0x201 | m_bCanSpawnBeforeGangLeader | uint8 | prop:AISpawnerAmbientGangMember.CanSpawnBeforeGangLeader, text:AISpawnerAmbientGangMember.m_bCanSpawnBeforeGangLeader |
| AISpawnerAmbientGangSimEvent | 0x1C0 | m_pAIType | record:AI_SpawnAmbientAIType | prop:AISpawnerAmbientGangSimEvent.AIType |
| AISpawnerAmbientGangSimEvent | 0x1D8 | m_bCanSpawnWithoutTrait | uint8 | prop:AISpawnerAmbientGangSimEvent.CanSpawnWithoutGangLeaderTrait, text:AISpawnerAmbientGangSimEvent.m_bCanSpawnWithoutTrait |
| AISpawnerAmbientGangSimEvent | 0x1D9 | m_bCanSpawnWithoutGangLeader | uint8 | prop:AISpawnerAmbientGangSimEvent.CanSpawnWithoutGangLeader, text:AISpawnerAmbientGangSimEvent.m_bCanSpawnWithoutGangLeader |
| AISpawnerAmbientLocation | 0x1C0 | m_pLocation | record:AI_SpawnAmbientLocation | lua:AISpawnerAmbientLocation.GetLocation, lua:AISpawnerAmbientLocation.SetLocation, prop:AISpawnerAmbientLocation.Location |
| AISpawnerAmbientNemesis | 0x1D8 | m_pFaction | record:Faction_Definition | prop:AISpawnerAmbientNemesis.Faction |
| AISpawnerAmbientNemesis | 0x1E0 | m_bBranded | uint8 | prop:AISpawnerAmbientNemesis.Branded |
| AISpawnerAmbientNormal | 0x1C0 | m_pAIType | record:AI_SpawnAmbientAIType | prop:AISpawnerAmbientNormal.AIType |
| AISpawnerAmbientQuestJob | 0x1C0 | m_pJob | record:Quest_Job | lua:AISpawnerAmbientQuestJob.GetJob, lua:AISpawnerAmbientQuestJob.SetJob, prop:AISpawnerAmbientQuestJob.QuestJob |
| AISpawnerAmbientQuestJob | 0x1C8 | m_pQuestJobGroup | record:Quest_JobGroup | prop:AISpawnerAmbientQuestJob.QuestJobGroup |
| AISpawnerAmbientQuestJob | 0x1D1 | m_bCanBeDead | uint8 | prop:AISpawnerAmbientQuestJob.CanBeDead |
| AISpawnerAmbientQuestJobNormal | 0x1C0 | m_pJob | record:Quest_Job | lua:AISpawnerAmbientQuestJobNormal.GetJob, lua:AISpawnerAmbientQuestJobNormal.SetJob, prop:AISpawnerAmbientQuestJobNormal.QuestJob |
| AISpawnerAmbientQuestJobNormal | 0x1C8 | m_pAIType | record:AI_SpawnAmbientAIType | prop:AISpawnerAmbientQuestJobNormal.AIType |
| AISpawnerAmbientQuestPreset | 0x1C0 | m_pQuestPresetMember | record:Record | prop:AISpawnerAmbientQuestPreset.QuestPresetMember |
| AISpawnerAmbientRow | 0x1C0 | m_pRequiredRow | record:Faction_Row | prop:AISpawnerAmbientRow.RequiredRow |
| AISpawnerAmbientRow | 0x1C8 | m_pRequirePlayerFollower | record:Combat_Bool | prop:AISpawnerAmbientRow.RequirePlayerFollower |
| AISpawnerAmbientSet | 0x150 | m_fOptionalMinDistance | float | lua:AISpawnerAmbientSet.GetOptionalMinDistance |
| AISpawnerAmbientSet | 0x154 | m_fOptionalMaxDistance | float | lua:AISpawnerAmbientSet.GetOptionalMaxDistance |
| AISpawnerAmbientSet | 0x168 | m_pAreaRecord | record:AI_SpawnAmbientAlarmArea | lua:AISpawnerAmbientSet.GetAreaRecord |
| AISpawnerAmbientSet | 0x178 | m_pSpawnPredicate | record:AI_SpawnAmbientPredicate | lua:AISpawnerAmbientSet.GetSpawnPredicate, lua:AISpawnerAmbientSet.SetSpawnPredicate, prop:AISpawnerAmbientSet.Predicate |
| AISpawnerAmbientSet | 0x188 | m_pRemovalRecord | record:AI_SpawnAmbientRemoval | lua:AISpawnerAmbientSet.GetRemovalRecord, lua:AISpawnerAmbientSet.SetRemovalRecord, prop:AISpawnerAmbientSet.Removal |
| AISpawnerAmbientSet | 0x1B8 | m_pScenarioSetup | record:AI_SpawnScenarioSetup | lua:AISpawnerAmbientSet.GetScenarioSetup, prop:AISpawnerAmbientSet.ScenarioSetup |
| AISpawnerAmbientSet | 0x1C0 | m_pScenarioCategory | record:Record | prop:AISpawnerAmbientSet.ScenarioCategory |
| AISpawnerAmbientSet | 0x244 | m_nSpawnCount | uint16 | lua:AISpawnerAmbientSet.GetCount, lua:AISpawnerAmbientSet.GetSpawnCount |
| AISpawnerAmbientSet | 0x254 | m_bTimeOfDay_DayOnly | uint8 | prop:AISpawnerAmbientSet.TimeOfDay_DayOnly |
| AISpawnerAmbientSet | 0x256 | m_bEnabled | uint8 | lua:AISpawnerAmbientSet.GetEnabled |
| AISpawnerAmbientSet | 0x25A | m_bDisableOnScenarioSpawn | uint8 | lua:AISpawnerAmbientSet.GetDisableOnScenarioSpawn, lua:AISpawnerAmbientSet.SetDisableOnScenarioSpawn, prop:AISpawnerAmbientSet.DisableOnScenarioSpawn |
| AISpawnerAmbientSet | 0x25B | m_nPersistentScenario | uint8 | lua:AISpawnerAmbientSet.GetPersistentScenario, lua:AISpawnerAmbientSet.SetPersistentScenario, prop:AISpawnerAmbientSet.PersistentScenario |
| AISpawnerAmbientSet | 0x25C | m_bRemainActive | uint8 | prop:AISpawnerAmbientSet.RemainActive |
| AISpawnerAmbientSet | 0x25D | m_bEnableAutoNodes | uint8 | prop:AISpawnerAmbientSet.EnableAutoNodes |
| AISpawnerAmbientSet | 0x260 | m_bCountAgainstRequiredSpawner1 | uint8 | prop:AISpawnerAmbientSet.CountAgainstRequiredSpawner1 |
| AISpawnerAmbientSet | 0x261 | m_bNamedSpawnerRequired | uint8 | prop:AISpawnerAmbientSet.NamedSpawnerRequired |
| AISpawnerAmbientSet | 0x263 | m_bUseSpawnClosets | uint8 | prop:AISpawnerAmbientSet.UseSpawnClosets |
| AISpawnerAmbientSet | 0x264 | m_nForceNextScenario | uint8 | lua:AISpawnerAmbientSet.GetForceNextScenario, lua:AISpawnerAmbientSet.SetForceNextScenario |
| AISpawnerAmbientSet | 0x270 | m_pHijackType | record:Faction_TraitSpawnerHijack | prop:AISpawnerAmbientSet.HijackType |
| AISpawnerAmbientSet | 0x2D8 | m_pAutoNodeTagRecord | record:Record | lua:AISpawnerAmbientSet.GetAutoNodeTagRecord, lua:AISpawnerAmbientSet.SetAutoNodeTag, prop:AISpawnerAmbientSet.AutoNodeTag |
| AISpawnerAmbientSimEvent | 0x1EA | m_bSimEventHenchmen | uint8 | prop:AISpawnerAmbientSimEvent.SimEventHenchmen |
| AISpawnerAmbientSocial | 0x1C0 | m_pSpawnSocialExcludeTypes | record:Record | prop:AISpawnerAmbientSocial.SpawnSocialExcludeTypes |
| AISpawnerVignetteSet | 0x310 | m_pGatherParams | record:AI_GatherParams | lua:AISpawnerVignetteSet.SetGatherParams, prop:AISpawnerVignetteSet.GatherParams |
| AlarmAreaListener | 0x130 | m_pAlarmAreaRecord | record:AI_SpawnAmbientAlarmArea | lua:AlarmAreaListener.GetAlarmAreaRecord |
| AreaListener | 0x130 | m_pAreaRecord | record:Record | lua:AreaListener.GetAreaRecord |
| AreaListener | 0x138 | m_pAreaForAILocations | record:Record | lua:AreaListener.GetAreaForAILocations |
| AtmosphereController | 0x120 | m_bEnabled | uint8 | lua:AtmosphereController.GetEnabled |
| AvianMarker | 0x148 | m_bEnabled | uint8 | lua:AvianMarker.GetEnabled, lua:AvianMarker.SetEnabled, prop:AvianMarker.StartEnabled |
| AvianMarker | 0x14C | m_fActivationRadius | float | prop:AvianMarker.ActivationRadius |
| AvianMarker | 0x15C | m_fActivationPercent | float | prop:AvianMarker.ActivationPercent |
| AvianMarker | 0x160 | m_bUnique | uint8 | prop:AvianMarker.Unique |
| AvianMarker | 0x161 | m_bAlwaysFlying | uint8 | prop:AvianMarker.AlwaysFlying |
| AvianMarker | 0x162 | m_bEating | uint8 | prop:AvianMarker.Eating |
| AvianMarker | 0x170 | m_fFearDistance | float | prop:AvianMarker.FearDistance |
| AvianMarker | 0x178 | m_fFlightBottom | float | prop:AvianMarker.FlightBottom |
| AvianMarker | 0x17C | m_fFlightTop | float | prop:AvianMarker.FlightTop |
| AvianMarker | 0x180 | m_fFlightRadius | float | prop:AvianMarker.FlightRadius |
| AvianMarker | 0x190 | m_pAvianRenderIDSetup | record:Record | lua:AvianMarker.SetAvianRenderIDSetup |
| AvianMarker | 0x1A8 | m_bFlyOff | uint8 | prop:AvianMarker.FlyOff |
| AvianMarker | 0x1AC | m_fFlyOffRange | float | prop:AvianMarker.FlyOffRange |
| BaseClass | 0x40 | m_pName | ptr | lua:GameBase.GetName |
| CCharacter | 0x20D8 | m_pActiveQuest | ptr | lua:CCharacter.GetActiveQuest |
| CCharacter | 0x23B8 | m_bIsPlayerFollower | uint8 | lua:CCharacter.GetIsPlayerFollower |
| CCharacter | 0x24FD | m_bTraitCatalystEnabled | uint8 | lua:CCharacter.GetTraitCatalystEnabled, lua:CCharacter.SetTraitCatalystEnabled |
| CCharacter | 0x24FE | m_bRevengeCameraEnabled | uint8 | lua:CCharacter.GetRevengeCameraEnabled, lua:CCharacter.SetRevengeCameraEnabled |
| CCharacter | 0x2500 | m_fMinHealth | float | lua:CCharacter.SetMinHealth |
| CCharacter | 0x2578 | m_pMount | ptr:CCharacter | lua:CCharacter.GetMount |
| CCharacter | 0x25A0 | m_pRider | ptr:CCharacter | lua:CCharacter.GetRider |
| CCharacter | 0x26F0 | m_pSpawnArea | record:AI_SpawnAmbientArea | lua:CCharacter.GetSpawnArea, lua:CCharacter.SetSpawnArea |
| CCharacter | 0x26F8 | m_pSpawnAlarmArea | record:AI_SpawnAmbientAlarmArea | lua:CCharacter.SetSpawnAlarmArea |
| CCharacter | 0x2700 | m_bIsPlayer | uint8 | lua:CCharacter.IsPlayer |
| CCharacter | 0x2708 | m_pFaction | record:Faction_Definition | lua:CCharacter.GetFaction |
| CCharacter | 0x2B08 | m_pObjectAttachedTo | ptr | lua:CCharacter.GetObjectAttachedTo |
| CCharacter | 0x2B20 | m_pCombatCharacterType | record:Record | lua:CCharacter.GetCombatCharacterType |
| CCharacter | 0x2B28 | m_pPersonality | record:Record | lua:CCharacter.SetPersonality |
| CCharacter | 0x2C04 | m_bHasBrand | uint8 | lua:CCharacter.HasBrand |
| CCharacter | 0x2C0B | m_bIsVisionModeOn | uint8 | lua:CCharacter.IsVisionModeOn |
| CCharacter | 0x2C0D | m_bIsGangMember | uint8 | lua:CCharacter.IsGangMember |
| CCharacter | 0x2C16 | m_bTargetable | uint8 | lua:CCharacter.SetTargetable |
| CCharacter | 0x2C18 | m_bAllowEscapedNotice | uint8 | lua:CCharacter.SetAllowEscapedNotice |
| CCharacter | 0x2C1E | m_bCanSummonOnSpawn | uint8 | lua:CCharacter.SetCanSummonOnSpawn |
| CClientCinematicCamera | 0x148 | m_bDepthOfFieldEnabled | uint8 | prop:CClientCinematicCamera.DepthOfFieldEnabled |
| CClientKeyframer | 0x26C | m_vTargetOffset | LTVector | lua:CClientKeyframer.SetTargetOffset |
| CPlayerObj | 0x2D90 | m_pCheckpointRespawnObject | ptr | lua:CCharacter.SetCheckpointRespawnObject |
| CPlayerObj | 0x3882 | m_bSpectatorInvisible | uint8 | lua:CPlayerObj.SetSpectatorInvisible |
| CPlayerObj | 0x3914 | m_nPlayerBeingTargeted | uint8 | lua:CPlayerObj.GetPlayerBeingTargeted |
| Camera | 0x138 | m_fTargetFOV | float | lua:Camera.GetTargetFOV |
| Camera | 0x150 | m_pTransitionOut | record:Camera_Transition | lua:Camera.SetTransitionOut |
| Camera | 0x278 | m_bEnabled | uint8 | lua:Camera.GetEnabled |
| CinemaPlayer | 0x1A0 | m_pLocator | record:Cinematic_Locator | prop:CinemaPlayer.Locator |
| CombatExplosion | 0x170 | m_pCombatSpecialAttack | record:Combat_AOE | prop:CombatExplosion.CombatSpecialAttack |
| CombatProjectileEmitter | 0x150 | m_pDefaultItem | record:Inventory_Item | prop:CombatProjectileEmitter.DefaultItem |
| CombatProjectileEmitter | 0x158 | m_pItemOverride | record:Record | lua:CombatProjectileEmitter.SetItemOverride |
| CombatProp | 0x4F8 | m_pDefaultState | record:Combat_AppliedState | lua:CombatProp.SetDefaultState |
| CombatTrapPlacement | 0x128 | m_pAlignment | record:Character_Alignments | prop:CombatTrapPlacement.Alignment |
| CombatTrapWorld | 0x190 | m_pAreaOverride | record:AI_SpawnAmbientArea | prop:CombatTrapWorld.AreaOverride |
| DEBUG_SimpleSpawner | 0x1C0 | m_pAIType | record:AI_SpawnAmbientAIType | prop:DEBUG_SimpleSpawner.AIType |
| DisableAIDetectionVolume | 0x138 | m_bStartEnabled | uint8 | prop:DisableAIDetectionVolume.StartEnabled |
| DynamicObjectGroup | 0x138 | m_pScriptID | record:DOG_ScriptID | lua:DynamicObjectGroup.GetScriptID |
| DynamicObjectGroupBrush | 0x1C8 | m_pAlignment | record:Record | lua:DynamicObjectGroupBrush.GetAlignment, lua:DynamicObjectGroupBrush.SetAlignment |
| DynamicObjectGroupBrush | 0x1D8 | m_fMinHealth | float | lua:DynamicObjectGroupBrush.SetMinHealth |
| DynamicObjectGroupBrush | 0x1E1 | m_bCanTakeDamage | uint8 | lua:DynamicObjectGroupBrush.SetCanTakeDamage |
| DynamicOffMeshLink | 0x170 | m_pMovementType | record:PathSystem_DynamicOffMeshLinkType | prop:DynamicOffMeshLink.MovementType |
| DynamicOffMeshLink | 0x190 | m_bEnabled | uint8 | lua:DynamicOffMeshLink.GetEnabled, lua:DynamicOffMeshLink.SetEnabled, prop:DynamicOffMeshLink.StartEnabled |
| DynamicOffMeshLink | 0x192 | m_bAttachToNavMesh | uint8 | prop:DynamicOffMeshLink.AttachToNavMesh |
| EventCounter | 0x198 | m_nStartingValue | int32 | prop:EventCounter.StartingValue |
| EventCounter | 0x19C | m_nLock | uint8 | lua:EventCounter.SetLock |
| FireVolume | 0x1BC | m_bEnabled | uint8 | lua:FireVolume.GetEnabled, lua:FireVolume.SetEnabled, prop:FireVolume.StartEnabled |
| FrontEndWorldManager | 0x24B | m_bLoadScreen | uint8 | prop:FrontEndWorldManager.LoadScreen |
| GameBase | 0xE9 | m_bVisible | uint8 | lua:GameBase.GetVisible, lua:GameBase.SetVisible |
| GameBase | 0xEA | m_nSolid | uint8 | lua:GameBase.GetSolid, lua:GameBase.SetSolid |
| InventoryItemUI | 0x960 | m_pOverrideNavMarker | record:Interface_NavMarkerType | lua:InventoryItemUI.SetOverrideNavMarker |
| InventoryItemUI | 0x9AC | m_bScriptEnabled | uint8 | lua:InventoryItemUI.SetScriptEnabled |
| InventoryItemUI | 0x9AD | m_bScriptNavMarkerEnabled | uint8 | lua:InventoryItemUI.SetScriptNavMarkerEnabled |
| InventoryItemUI | 0x9AE | m_bLookAtEnabled | uint8 | lua:InventoryItemUI.SetLookAtEnabled |
| InventoryItemUI | 0x9BB | m_nLocationRevealed | uint8 | lua:InventoryItemUI.GetLocationRevealed |
| InventoryItemUISpawner | 0x178 | m_pItem | record:Inventory_Item | prop:InventoryItemUISpawner.Item |
| InventoryItemUISpawner | 0x180 | m_pAreaOverride | record:AI_SpawnAmbientArea | prop:InventoryItemUISpawner.AreaOverride |
| InventoryItemUISpawner | 0x194 | m_fRadius | float | prop:InventoryItemUISpawner.Radius |
| InventoryItemUISpawner | 0x198 | m_fRespawnDelay | float | prop:InventoryItemUISpawner.RespawnDelay |
| InventoryItemUISpawner | 0x1A5 | m_bSpawnOnNavMesh | uint8 | prop:InventoryItemUISpawner.SpawnOnNavMesh |
| InventoryItemUISpawner | 0x1A6 | m_bRespawnWaitForBubbleReset | uint8 | prop:InventoryItemUISpawner.RespawnWaitForBubbleReset |
| KeyFramer | 0x294 | m_vTargetOffset | LTVector | lua:KeyFramer.SetTargetOffset |
| KeyFramer | 0x300 | m_bEnabled | uint8 | lua:KeyFramer.GetEnabled |
| KeyFramer | 0x301 | m_nPause | uint8 | lua:KeyFramer.GetPause |
| LightBase | 0x13B | m_nAlpha | uint8 | lua:LightBase.SetAlpha |
| LightBase | 0x140 | m_fLightRadius | float | prop:LightBase.LightRadius |
| LightBase | 0x144 | m_fIntensity | float | lua:LightBase.GetIntensity, prop:LightBase.IntensityScale |
| LookAtTrigger | 0x1A8 | m_fLineOfSightRadius | float | prop:LookAtTrigger.LineOfSightRadius |
| LookAtTrigger | 0x1CC | m_bLookAtLocked | uint8 | prop:LookAtTrigger.LookAtLocked |
| LookAtTrigger | 0x1CD | m_bLookAwayLocked | uint8 | prop:LookAtTrigger.LookAwayLocked |
| LookAtTrigger | 0x1CE | m_bEnabled | uint8 | lua:LookAtTrigger.GetEnabled, lua:LookAtTrigger.SetEnabled, prop:LookAtTrigger.StartEnabled |
| LookAtTrigger | 0x1CF | m_bIgnoreWorldInVisionMode | uint8 | prop:LookAtTrigger.IgnoreWorldInVisionMode |
| LookAtTrigger | 0x1D0 | m_bUseMaxAngleOffset | uint8 | prop:LookAtTrigger.UseMaxAngleOffset |
| MapCanvas | 0x338 | m_pCanvasSettingsOverride | record:Record | lua:MapCanvas.SetCanvasSettingsOverride |
| MapCanvas | 0x341 | m_bInitiallyVisible | uint8 | prop:MapCanvas.InitiallyVisible |
| MapPath | 0x120 | m_bEnabled | uint8 | lua:MapPath.GetEnabled, prop:MapPath.StartEnabled |
| MobController | 0x148 | m_pLocator | record:Mob_Locator | prop:MobController.Locator |
| NPC | 0x2DD5 | m_nSenses | uint8 | lua:NPC.SetSenses |
| NPC | 0x2DE0 | m_nMandatoryNodeTags | uint8 | lua:NPC.GetMandatoryNodeTags, lua:NPC.SetMandatoryNodeTags |
| NPC | 0x2E77 | m_bCanFleeAlarmWave | uint8 | lua:NPC.SetCanFleeAlarmWave |
| NPC | 0x2E7C | m_nBlockMountedBehavior | uint8 | lua:NPC.SetBlockMountedBehavior |
| NPC | 0x2E80 | m_nNeverSimulate | uint8 | lua:NPC.SetNeverSimulate |
| NavMarker | 0x148 | m_bEnabled | uint8 | lua:NavMarker.GetEnabled |
| NavMarker | 0x1D0 | m_pTargetObject | ptr:BaseClass | lua:NavMarker.SetTargetObject |
| NavMarker | 0x208 | m_pQuestRecord | record:Quest_Quest | lua:NavMarker.GetQuestRecord, lua:NavMarker.SetQuestRecord |
| PhysicsTestCollect | 0x128 | m_bEnabled | uint8 | lua:PhysicsTestCollect.GetEnabled, prop:PhysicsTestCollect.Enabled |
| PhysicsTestCollect | 0x12C | m_fRadius | float | prop:PhysicsTestCollect.Radius |
| PhysicsTestRay | 0x198 | m_pIncludedCharacterTypeList | record:Record | prop:PhysicsTestRay.IncludedCharacterTypeList |
| PhysicsTestRay | 0x1A0 | m_pExcludedCharacterTypeList | record:Record | prop:PhysicsTestRay.ExcludedCharacterTypeList |
| PhysicsTestRay | 0x1A8 | m_bEnabled | uint8 | lua:PhysicsTestRay.GetEnabled, prop:PhysicsTestRay.Enabled |
| PhysicsTestRay | 0x1A9 | m_bCollectAllObjectsOnPath | uint8 | prop:PhysicsTestRay.CollectAllObjectsOnPath |
| PhysicsTestRay | 0x1AA | m_bUseScript | uint8 | prop:PhysicsTestRay.UseScript |
| PhysicsTestRay | 0x1AC | m_fRayLength | float | prop:PhysicsTestRay.RayLength |
| Quest | 0x258 | m_pQuestRecord | record:Quest_Quest | lua:Quest.GetQuestRecord |
| Quest | 0x260 | m_pQuestOverride | record:Quest_Quest | lua:Quest.GetQuestOverride |
| Quest | 0x268 | m_pAreaRecord | record:AI_SpawnAmbientArea | lua:Quest.GetAreaRecord |
| Quest | 0x288 | m_pFailureReason | record:Quest_FailureReason | lua:Quest.SetFailureReason |
| Quest | 0x290 | m_pDistanceFailureReason | record:Quest_FailureReason | lua:Quest.SetDistanceFailureReason |
| Quest | 0x298 | m_pPlayerDeathFailureReason | record:Quest_FailureReason | lua:Quest.SetPlayerDeathFailureReason |
| Quest | 0x468 | m_pNavMarkerTarget | ptr:BaseClass | lua:Quest.SetNavMarkerTarget |
| Quest | 0x489 | m_bAllowWarchiefReplay | uint8 | lua:Quest.SetAllowWarchiefReplay |
| Quest | 0x48F | m_bCanAwardPower | uint8 | lua:Quest.SetCanAwardPower |
| Quest | 0x490 | m_bCanAwardItems | uint8 | lua:Quest.SetCanAwardItems |
| Quest | 0x491 | m_bClearSimEventOnCleanup | uint8 | lua:Quest.SetClearSimEventOnCleanup, lua:QuestRelay.SetClearSimEventOnCleanup |
| RemoteScript | 0x130 | m_pActivationRecord | record:RemoteScript | prop:RemoteScript.ActivationRecord |
| RemoteScript | 0x138 | m_nPriority | int32 | prop:RemoteScript.Priority |
| ResurrectionPoint | 0x148 | m_pGlobalVarPredicate | record:Quest_GlobalVarPredicate | prop:ResurrectionPoint.GlobalVarPredicate |
| ResurrectionPoint | 0x150 | m_bEnabled | uint8 | lua:ResurrectionPoint.GetEnabled |
| ResurrectionTower | 0x130 | m_bIsActive | uint8 | lua:ResurrectionTower.IsActive, lua:ResurrectionTower.SetActive |
| ScenarioOverrideVolume | 0x154 | m_nRank | int16 | prop:ScenarioOverrideVolume.Rank |
| ScenarioOverrideVolume | 0x156 | m_bEnabled | uint8 | lua:ScenarioOverrideVolume.GetEnabled |
| ScenarioOverrideVolume | 0x159 | m_bTriggerOnPlayer | uint8 | prop:ScenarioOverrideVolume.TriggerOnPlayer |
| ScriptRelay | 0x168 | m_nLocked | uint8 | lua:ScriptRelay.SetLocked, prop:ScriptRelay.Locked |
| ScriptTimer | 0x134 | m_nIntervalMax | uint32 | lua:ScriptTimer.GetIntervalMax |
| ScriptTimer | 0x140 | m_nTickLength | uint32 | lua:ScriptTimer.GetTickLength |
| ScriptTimer | 0x14B | m_bIsPositive | uint8 | lua:ScriptTimer.SetIsPositive |
| SeeingStone | 0x211 | m_bIsPlayerOwned | uint8 | lua:SeeingStone.IsPlayerOwned |
| SeeingStone | 0x212 | m_bCanExit | uint8 | lua:SeeingStone.GetCanExit, lua:SeeingStone.SetCanExit |
| SeeingStone | 0x214 | m_bEnabled | uint8 | lua:SeeingStone.GetEnabled |
| ShadowVolume | 0x130 | m_bEnabled | uint8 | lua:ShadowVolume.GetEnabled, lua:ShadowVolume.SetEnabled |
| SnowVolume | 0x120 | m_bEnabled | uint8 | lua:SnowVolume.GetEnabled, lua:SnowVolume.SetEnabled, prop:SnowVolume.StartEnabled |
| Sound | 0x130 | m_fOuterRadius | float | prop:Sound.OuterRadius |
| Sound | 0x134 | m_bApplyOcclusion | uint8 | prop:Sound.ApplyOcclusion |
| Sound | 0x135 | m_bNeedsPositionUpdates | uint8 | prop:Sound.NeedsPositionUpdates |
| Sound | 0x136 | m_bNeedsFrequentUpdates | uint8 | prop:Sound.NeedsFrequentUpdates |
| Sound | 0x178 | m_nOn | uint8 | lua:Sound.SetOn, prop:Sound.StartOn |
| SpecialFX | 0x160 | m_pTarget | ptr:BaseClass | lua:SpecialFX.SetTarget |
| SpecialFX | 0x16C | m_bEnabled | uint8 | lua:SpecialFX.GetEnabled |
| SpecialFX | 0x16E | m_bFaceTarget | uint8 | prop:SpecialFX.FaceTarget |
| SpecialFXSeq | 0x24B | m_bOneTime | uint8 | prop:SpecialFXSeq.OneTime |
| SpecialFXSeq | 0x24C | m_bEnabled | uint8 | lua:SpecialFXSeq.GetEnabled |
| SpecialFXSeq | 0x24D | m_bFaceTarget | uint8 | prop:SpecialFXSeq.FaceTarget |
| SpiderHabitatMarker | 0x19C | m_nSpawnChance | int32 | prop:SpiderHabitatMarker.SpawnChance |
| SpiderHabitatMarker | 0x1A0 | m_nMinSpiders | int32 | prop:SpiderHabitatMarker.MinSpiders |
| SpiderHabitatMarker | 0x1A4 | m_nMaxSpiders | int32 | prop:SpiderHabitatMarker.MaxSpiders |
| SpiderHabitatMarker | 0x1B0 | m_pSpiderRenderIDSetup | record:Record | lua:SpiderHabitatMarker.SetSpiderRenderIDSetup |
| SpiderHabitatMarker | 0x1E0 | m_bEnabled | uint8 | lua:SpiderHabitatMarker.GetEnabled, lua:SpiderHabitatMarker.SetEnabled, prop:SpiderHabitatMarker.StartEnabled |
| SpiderSpawnMarker | 0x14C | m_bUseGroundHeight | uint8 | prop:SpiderSpawnMarker.UseGroundHeight |
| StartupCommand | 0x130 | m_nPriority | int32 | prop:StartupCommand.Priority |
| TeleportPoint | 0x140 | m_pRelativeObject | ptr | lua:TeleportPoint.SetRelativeObject |
| TriggerSpatialBase | 0x1A0 | m_fTriggeringObjectX | float | lua:TriggerSpatialBase.GetTriggeringObjectX |
| TriggerSpatialBase | 0x1A4 | m_fTriggeringObjectY | float | lua:TriggerSpatialBase.GetTriggeringObjectY |
| TriggerSpatialBase | 0x1A8 | m_fTriggeringObjectZ | float | lua:TriggerSpatialBase.GetTriggeringObjectZ |
| TriggerSpatialBase | 0x1C0 | m_pIncludedCharacterTypeList | record:Record | prop:TriggerSpatialBase.IncludedCharacterTypeList |
| TriggerSpatialBase | 0x1C8 | m_pExcludedCharacterTypeList | record:Record | prop:TriggerSpatialBase.ExcludedCharacterTypeList |
| TriggerSpatialBase | 0x1D0 | m_bDisabled | uint8 | prop:TriggerSpatialBase.Disabled |
| TriggerSpatialBase | 0x1D4 | m_bCheckMount | uint8 | prop:TriggerSpatialBase.CheckMount |
| TriggerSpatialBase | 0x1D5 | m_bCheckRider | uint8 | prop:TriggerSpatialBase.CheckRider |
| TriggerSpatialShape | 0x1D8 | m_nDebugDraw | uint8 | lua:TriggerSpatialShape.SetDebugDraw |
| VolumeController | 0x138 | m_bEnabled | uint8 | lua:VolumeController.GetEnabled, prop:VolumeController.StartEnabled |
| WeatherAtmosphereController | 0x140 | m_pForecast | record:Weather_Forecast | prop:WeatherAtmosphereController.Forecast |
| WorldActiveTag | 0x120 | m_pTagRecord | record:WorldActiveTag_Definition | lua:WorldActiveTag.GetTagRecord |
| WorldCameraController | 0x138 | m_bIsEnabled | uint8 | lua:WorldCameraController.IsEnabled, lua:WorldCameraController.SetEnabled |
| WorldCameraController | 0x139 | m_bAllowHints | uint8 | lua:WorldCameraController.SetAllowHints |
| WorldFocusPuzzle | 0x398 | m_bScriptActivated | uint8 | prop:WorldFocusPuzzle.ScriptActivated |
| WorldModelBase | 0x121 | m_nAlphaScale | uint8 | lua:WorldModelBase.SetAlphaScale |
| WorldNote | 0x140 | m_pTargetObject | ptr:BaseClass | lua:WorldNote.SetTargetObject |
| WorldNote | 0x158 | m_bEnabled | uint8 | lua:WorldNote.SetEnabled, prop:WorldNote.Enabled |
| WorldPerspectivePuzzle | 0x405 | m_bIsSolved | uint8 | lua:WorldPerspectivePuzzle.IsSolved |
| WorldPuzzleDoor | 0x189 | m_bHidden | uint8 | lua:GameBase.SetHidden |
| WorldPuzzleDoor | 0x190 | m_pConfig | record:WorldPuzzle_Door | prop:WorldPuzzleDoor.Config |
| WorldUIInteractionPoint | 0x1F8 | m_pIncludedReplayType | record:Record | prop:WorldUIInteractionPoint.IncludedReplayType |
| WorldUIInteractionPoint | 0x200 | m_pExcludedReplayType | record:Record | prop:WorldUIInteractionPoint.ExcludedReplayType |
| WorldUIRegionPoint | 0x188 | m_pRegion | record:Region_Region | prop:WorldUIRegionPoint.Region |

## Table pointers the classes' methods store at this + offset (67)

| Class | Offset | Member | What | Evidence |
| --- | --- | --- | --- | --- |
| AISpawnCloset | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of AISpawnCloset store 0x1db7508 (unnamed, 5 slots), 0x1fb4f30 (second, 5 slots) here. |
| AvianObject | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of AvianObject store 0x1dbbbd8 (second, 43 slots) here. |
| AvianObject | 0x3B0 | m_pTable03B0 | the table of an object built in place here | The methods of AvianObject store 0x1dbbe48 (unnamed, 6 slots) here. |
| CBehaviorVisualization | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CBehaviorVisualization store 0x1ffbd98 (second, 3 slots) here. |
| CBehaviorVisualization | 0x560 | m_pTable0560 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1ffbd80 (unnamed, 3 slots) here. |
| CBehaviorVisualization | 0x598 | m_pTable0598 | the class's second table (a second base's part) | The methods of CBehaviorVisualization store 0x1ffbd68 (second, 3 slots) here. |
| CBehaviorVisualization | 0x5C0 | m_pTable05C0 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1ffbd38 (unnamed, 3 slots) here. |
| CBehaviorVisualization | 0x5E8 | m_pTable05E8 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1ffbd50 (unnamed, 3 slots) here. |
| CCharacter | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CPlayerObj, NPC store 0x1f96c68 (second, 11 slots), 0x1fb3aa8 (second, 11 slots) here. |
| CCharacter | 0x560 | m_pTable0560 | the class's second table (a second base's part) | The methods of CPlayerObj, NPC store 0x1f967e8 (second, 3 slots), 0x1fb3a90 (second, 3 slots) here. |
| CCharacter | 0x570 | m_pTable0570 | the class's second table (a second base's part) | The methods of CPlayerObj, NPC store 0x1f96800 (second, 3 slots), 0x1fb3628 (second, 3 slots) here. |
| CCharacterVisualization | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CCharacterVisualization store 0x1ffba60 (second, 43 slots) here. |
| CCharacterVisualization | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of CCharacterVisualization store 0x1ffbd08 (unnamed, 3 slots) here. |
| CCharacterVisualization | 0x138 | m_pTable0138 | the table of an object built in place here | The methods of CCharacterVisualization store 0x1ffba48 (unnamed, 3 slots) here. |
| CCinematicDefinition | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CCinematicDefinition store 0x1fde950 (second, 7 slots) here. |
| CClientCinematicEditorBase | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CClientCinematicCamera, CClientCinematicCrowd, CClientCinematicDirLight and 12 more store 0x1f74238 (second, 7 slots), 0x1f743a8 (second, 7 slots), 0x1f79a18 (second, 7 slots), 0x1f79a50 (second, 7 slots), 0x200b748 (second, 7 slots), 0x200bab8 (second, 7 slots), 0x200bc48 (second, 7 slots), 0x200bdd0 (second, 7 slots), 0x200c108 (second, 7 slots), 0x200c288 (second, 7 slots), 0x200c408 (second, 7 slots), 0x200c588 (second, 7 slots), 0x200c618 (second, 7 slots), 0x200c7a0 (second, 7 slots), 0x200cad8 (second, 7 slots), 0x200d5a8 (second, 7 slots) here. |
| CClientCinematicSound | 0x140 | m_pTable0140 | the table of an object built in place here | The methods of CClientCinematicSound store 0x1dbbe48 (unnamed, 6 slots) here. |
| CClientKeyframer | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CClientKeyframer store 0x200cc28 (second, 3 slots) here. |
| CClientKeyframer | 0x148 | m_pTable0148 | the class's second table (a second base's part) | The methods of CClientKeyframer store 0x200cc70 (second, 3 slots) here. |
| CClientKeyframer | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of CClientKeyframer store 0x200cc40 (unnamed, 3 slots) here. |
| CComplexAnimVisualization | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CComplexAnimVisualization store 0x1ffb5d8 (unnamed, 3 slots) here. |
| CParameterVisualization | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CParameterVisualization store 0x1ffb740 (unnamed, 3 slots) here. |
| CWorldUICharacter | 0x1D0 | m_pTable01D0 | the table of an object built in place here | The methods of CWorldUICharacter, CWorldUIFactionMember, CWorldUIMount and 2 more store 0x1dbce10 (second, 38 slots), 0x1f728a8 (second, 38 slots), 0x1f73138 (second, 38 slots), 0x1f73618 (second, 38 slots), 0x1f737e8 (unnamed, 38 slots) here. |
| CWorldUICharacter | 0x5D8 | m_pTable05D8 | the class's second table (a second base's part) | The methods of CWorldUICharacter, CWorldUIFactionMember, CWorldUIMount and 2 more store 0x1dbccb8 (second, 43 slots), 0x1f729d8 (second, 43 slots), 0x1f72b30 (second, 43 slots), 0x1f73268 (second, 43 slots), 0x1f73918 (second, 43 slots) here. |
| CinemaPlayer | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CinemaPlayer store 0x1f97f20 (second, 4 slots), 0x1f98058 (unnamed, 4 slots) here. |
| CinematicMaterialController | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CinematicMaterialController store 0x1f79a50 (second, 7 slots), 0x200d420 (second, 7 slots) here. |
| CinematicVertexAnim | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CinematicVertexAnim store 0x200d838 (second, 7 slots) here. |
| CombatProjectile | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CombatProjectile store 0x1fac538 (second, 43 slots) here. |
| CombatProjectileEmitter | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CombatProjectileEmitter store 0x1fac298 (second, 43 slots) here. |
| CombatProp | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CombatProp store 0x1dbd6f8 (second, 43 slots) here. |
| CombatProp | 0x3A8 | m_pTable03A8 | the table of an object built in place here | The methods of CombatProp store 0x1dbd6c8 (unnamed, 6 slots) here. |
| CombatTrapWorld | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CombatTrapWorld store 0x1db7508 (unnamed, 5 slots), 0x1dcc110 (second, 5 slots) here. |
| DecalLightDirectional | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of DecalLightDirectional store 0x1fe0cd0 (second, 7 slots) here. |
| DynamicObjectGroupBrush | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of DynamicObjectGroupBrush store 0x1dbd418 (second, 43 slots) here. |
| FactionMemberProp | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of FactionMemberProp store 0x1fabbb0 (second, 43 slots) here. |
| GameModeChangeTrigger | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of GameModeChangeTrigger store 0x1fac8e8 (unnamed, 3 slots) here. |
| InventoryItemUI | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of InventoryItemUI store 0x1dc00b8 (second, 43 slots) here. |
| KeyFramer | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of KeyFramer store 0x1faeb58 (second, 3 slots) here. |
| KeyFramer | 0x148 | m_pTable0148 | the class's second table (a second base's part) | The methods of KeyFramer store 0x1faeb40 (second, 3 slots) here. |
| KeyFramer | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of KeyFramer store 0x1faeca0 (unnamed, 3 slots) here. |
| KeyFramer | 0x198 | m_pTable0198 | the table of an object built in place here | The methods of KeyFramer store 0x1faecd0 (unnamed, 3 slots) here. |
| LightCube | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightCube store 0x1fe12a0 (second, 7 slots) here. |
| LightDirectional | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightDirectional store 0x1fe0d08 (second, 7 slots) here. |
| LightPoint | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightPoint store 0x1fe0b28 (second, 7 slots) here. |
| LightSpot | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightSpot store 0x1fe0af0 (second, 7 slots) here. |
| LookAtTrigger | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of LookAtTrigger store 0x1faeb08 (unnamed, 2 slots) here. |
| Prop | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CharacterProp, Prop store 0x1fab960 (second, 7 slots), 0x1fadf88 (second, 7 slots) here. |
| Quest | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of Quest store 0x1db7508 (unnamed, 5 slots), 0x1f9dfb8 (unnamed, 5 slots) here. |
| SeeingStone | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SeeingStone store 0x200b490 (second, 43 slots) here. |
| SeeingStone | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of SeeingStone store 0x200b700 (unnamed, 3 slots) here. |
| SeeingStone | 0x150 | m_pTable0150 | the table of an object built in place here | The methods of SeeingStone store 0x200b718 (unnamed, 3 slots) here. |
| Sound | 0x138 | m_pTable0138 | the table of an object built in place here | The methods of Sound store 0x1dbbe48 (unnamed, 6 slots) here. |
| SpecialFX | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SpecialFX store 0x1dc13a0 (second, 7 slots) here. |
| SpecialFXSeq | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SpecialFXSeq store 0x1dc14f8 (second, 7 slots) here. |
| SpiderObject | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SpiderObject store 0x1fa4718 (second, 43 slots) here. |
| SpiderObject | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of SpiderObject store 0x1fa4870 (unnamed, 38 slots) here. |
| SpiderObject | 0x7B0 | m_pTable07B0 | the table of an object built in place here | The methods of SpiderObject store 0x1dbbe48 (unnamed, 6 slots) here. |
| TravelPoint | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of TravelPoint store 0x1f6b030 (unnamed, 3 slots) here. |
| TriggerSpatialBase | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of TriggerSpatialBase, TriggerSpatialDims, TriggerSpatialShape store 0x1dc1218 (second, 2 slots), 0x1dc1650 (second, 2 slots), 0x1fad998 (second, 2 slots) here. |
| VegetationPlacementOverridable | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of VegetationPlacementOverridable store 0x1dc8bf8 (second, 1 slot) here. |
| WindDamper | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of WindDamper store 0x1fb0170 (second, 2 slots) here. |
| WorldFocusPuzzle | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of WorldFocusPuzzle store 0x200d158 (second, 43 slots) here. |
| WorldFocusPuzzle | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of WorldFocusPuzzle store 0x200d2b0 (unnamed, 3 slots) here. |
| WorldModel | 0x128 | m_pTable0128 | the class's second table (a second base's part) | The methods of WorldModel store 0x1dc7330 (second, 7 slots) here. |
| WorldModel | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of WorldModel store 0x1dc7490 (unnamed, 1 slot) here. |
| WorldPerspectivePuzzle | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of WorldPerspectivePuzzle store 0x200d028 (unnamed, 3 slots) here. |
| WorldPuzzleDoor | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of WorldPuzzleDoor store 0x1f78a88 (second, 43 slots) here. |

## Members their class's constructor fills through their address (32)

The class's constructor hands the member's address to a function that stores there a new object a builder makes of fresh memory (roadmap 3.4). What is stored there after that is not read, so no type is claimed for the member.

| Class | Offset | Member | Size | Table | Constructor | Filler | Builder |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CWorldUICharacter | 0x728 | m_pUnk0728 | 0x40 | none | 0x5bc588 | 0x62dc8c | 0x62dcb4 |
| CWorldUICharacter | 0x730 | m_pUnk0730 | 0xe8 | 0x1da9610 | 0x5bc588 | 0x1027f0 | 0x102818 |
| CWorldUICollectible | 0x1D8 | m_pUnk01D8 | 0x150 | none | 0x184fb9c | 0x184f9c4 | 0x184fc74 |
| CWorldUICollectible | 0x1E0 | m_pUnk01E0 | 0x150 | none | 0x184fb9c | 0x184f9c4 | 0x184fc74 |
| CWorldUIGarrison | 0x1D0 | m_pUnk01D0 | 0x258 | 0x1f6f950 | 0x187deac | 0x5bcdb0 | 0x4dccec |
| CWorldUIGarrison | 0x200 | m_pUnk0200 | 0x70 | 0x1fdd1f0 | 0x187deac | 0x187ddf4 | 0x1c12500 |
| CWorldUIProductDisplay | 0x228 | m_pUnk0228 | 0x258 | 0x1f6f950 | 0x1884c64 | 0x5bcdb0 | 0x4dccec |
| CWorldUIStash | 0x1D0 | m_pUnk01D0 | 0x258 | 0x1f6f950 | 0x187d3e4 | 0x5bcdb0 | 0x4dccec |
| CinemaPlayer | 0x170 | m_pUnk0170 | 0x258 | none | 0x19cd998 | 0x1785f08 | 0x1d297ec |
| NPC | 0x2C70 | m_pUnk2C70 | 0x80 | none | 0x49b858 | 0x70b440 | 0x70b478 |
| NPC | 0x2C78 | m_pUnk2C78 | 0x188 | none | 0x49b858 | 0x455410 | 0x455448 |
| NPC | 0x2CD8 | m_pUnk2CD8 | 0x530 | 0x1db73b0 | 0x49b858 | 0x4e5e18 | 0x4e5e50 |
| NPC | 0x2CE0 | m_pUnk2CE0 | 0x218 | none | 0x49b858 | 0x49cb48 | 0x49cb70 |
| NPC | 0x2CE8 | m_pUnk2CE8 | 0xff8 | none | 0x49b858 | 0x49cb20 | 0x45f354 |
| NPC | 0x2CF0 | m_pUnk2CF0 | 0x1c8 | none | 0x49b858 | 0x49b820 | 0x49add8 |
| NPC | 0x2CF8 | m_pUnk2CF8 | 0x4a0 | none | 0x49b858 | 0x49c4f8 | 0x49c530 |
| NPC | 0x2D00 | m_pUnk2D00 | 0x38 | none | 0x49b858 | 0x49c498 | 0x49c4d0 |
| NPC | 0x2D08 | m_pUnk2D08 | 0xa8 | none | 0x49b858 | 0x49c3f0 | 0x49c428 |
| NPC | 0x2D10 | m_pUnk2D10 | 0x38 | none | 0x49b858 | 0x49c38c | 0x49c3c4 |
| NPC | 0x2D18 | m_pUnk2D18 | 0x738 | none | 0x49b858 | 0x49c28c | 0x49c2c4 |
| NPC | 0x2D20 | m_pUnk2D20 | 0xc0 | none | 0x49b858 | 0x49c254 | 0x460550 |
| NPC | 0x2D28 | m_pUnk2D28 | 0x100 | none | 0x49b858 | 0x49c1a0 | 0x49c1d8 |
| NPC | 0x2D30 | m_pUnk2D30 | 0xf8 | none | 0x49b858 | 0x49c07c | 0x49c0b4 |
| WorldMap | 0x210 | m_pUnk0210 | 0x88 | none | 0x1a16ab4 | 0x1a16714 | 0x1a79388 |
| WorldUIFactionHierarchy | 0x1B8 | m_pUnk01B8 | 0x9f60 | 0x1dc08c0 | 0x1a27e20 | 0x19c19d4 | 0x62b574 |
| WorldUIFort | 0x1D8 | m_pUnk01D8 | 0x20 | none | 0x1a23ae0 | 0x1a23760 | 0x629ce4 |
| WorldUIFort | 0x1E0 | m_pUnk01E0 | 0x258 | 0x1f6f950 | 0x1a23ae0 | 0x5bcdb0 | 0x4dccec |
| WorldUIFort | 0x220 | m_pUnk0220 | 0x9f60 | 0x1dc08c0 | 0x1a23ae0 | 0x19c19d4 | 0x62b574 |
| WorldUIFortPiece | 0x1E8 | m_pUnk01E8 | 0x258 | none | 0x1a23bb0 | 0x1785f08 | 0x1d297ec |
| WorldUIMenuManager | 0x340 | m_pUnk0340 | 0x1000 | 0x1f74d30 | 0x19c1b70 | 0x19c199c | 0x182facc |
| WorldUIStore | 0x1D8 | m_pUnk01D8 | 0x258 | 0x1f6f950 | 0x6b43f00 | 0x5bcdb0 | 0x4dccec |
| WorldUIZoneMap | 0x2D0 | m_pUnk02D0 | 0x258 | none | 0x17fef44 | 0x1785f08 | 0x1d297ec |

## Fields named by the property their class's reader fills them with (174)

The class's reader stores there, on every path on from the call, the value its object's property record holds for the property: Get(record, Hash("Name"), default), the name a literal in the exe (roadmap 3.6, sdkgen/propnames.py). The member is the property's name where no other rule names the field; where one does, its name stays.

| Class | Offset | Property | Type | Member | Reader | Store |
| --- | --- | --- | --- | --- | --- | --- |
| AINodeAnimate | 0x2B4 | InteruptWithNewAnimate | bool | m_bInteruptWithNewAnimate | 0x529194 | 0x5291e3 |
| AINodeAnimate | 0x2B5 | AnimateInPlace | bool | m_bAnimateInPlace | 0x529194 | 0x5291fa |
| AINodeAnimatedAttack | 0x2B4 | LockTarget | bool | m_bLockTarget | 0x1ad04a8 | 0x1ad04f7 |
| AINodeAnimatedAttack | 0x320 | Radius | float | m_fRadius | 0x1ad0388 | 0x1ad03aa |
| AINodeAttackFixedTarget | 0x2C0 | Radius | float | m_fRadius | 0x6f0c7a0 | 0x6f0c7c7 |
| AINodeAttract | 0x2B8 | Radius | float | m_fRadius | 0x5d41c4 | 0x5d41e6 |
| AINodeAttract | 0x2EC | MaximumCount | int | m_nMaximumCount | 0x5d41c4 | 0x5d4242 |
| AINodeBattle | 0x240 | ReachRadius | float | m_fReachRadius | 0x4a62c4 | 0x4a6327 |
| AINodeBattle | 0x578 | SetupRecord | record | m_pSetupRecord | 0x528d4c | 0x528d80 |
| AINodeBattle | 0x59C | CaptureNumber | int | m_nCaptureNumber | 0x528d4c | 0x528dd4 |
| AINodeBattle | 0x5A0 | PresentationBannerTextRecord | record | m_pPresentationBannerTextRecord | 0x528d4c | 0x528eaf |
| AINodeConfinement | 0x178 | Radius | float | m_fRadius | 0x6bdf58 | 0x6bdf87 |
| AINodeConfinement | 0x1A8 | ConfineCombat | bool | m_bConfineCombat | 0x5290e0 | 0x52912e |
| AINodeDetour | 0x2B8 | Radius | float | m_fRadius | 0x1acbe7c | 0x1acbe9e |
| AINodeElevateTransientAlarm | 0x2B8 | Radius | float | m_fRadius | 0x1ab79d0 | 0x1ab79f2 |
| AINodeFixedArcher | 0x318 | Radius | float | m_fRadius | 0x48b9ec0 | 0x48b9ee7 |
| AINodeFixedArcher | 0x34F | IgnoreBoundaryFov | bool | m_bIgnoreBoundaryFov | 0x528620 | 0x528704 |
| AINodeGather | 0x248 | GatherRadius | float | m_fGatherRadius | 0x1acb758 | 0x1acb794 |
| AINodeGoto | 0x240 | ReachRadius | float | m_fReachRadius | 0x1acb1a4 | 0x1acb1fa |
| AINodeGoto | 0x274 | ForceUsage | bool | m_bForceUsage | 0x1acb28c | 0x1acb2db |
| AINodeGoto | 0x275 | DiscardOnFailure | bool | m_bDiscardOnFailure | 0x1acb28c | 0x1acb2f2 |
| AINodeMenacePlace | 0x2B8 | Radius | float | m_fRadius | 0x35c084 | 0x35c0a6 |
| AINodePatrol | 0x2C8 | ReachedRadius | float | m_fReachedRadius | 0x1acabd4 | 0x1acac23 |
| AINodeRangedAttack | 0x2B4 | LockTarget | bool | m_bLockTarget | 0x1acccd4 | 0x1accd23 |
| AINodeRangedAttack | 0x320 | Radius | float | m_fRadius | 0x1accc14 | 0x1accc36 |
| AINodeRangedAttack | 0x350 | OnAcquireRadius | float | m_fOnAcquireRadius | 0x1acccd4 | 0x1accd35 |
| AINodeRoute | 0x1D4 | ReachRadius | float | m_fReachRadius | 0x1ac9c7c | 0x1ac9ce3 |
| AINodeRoute | 0x1DC | Capacity | int | m_nCapacity | 0x1ac9c7c | 0x1ac9ccc |
| AINodeSet | 0x150 | AutoNodeTag | record | m_pAutoNodeTag | 0x788b04 | 0x788b23 |
| AINodeSmartObject | 0x240 | ReactivationTime | float | m_fReactivationTime | 0x3600c8 | 0x3600e9 |
| AINodeUsableAbstract | 0x233 | Face | bool | m_bFace | 0x35f7b0 | 0x35f7fc |
| AINodeUsableAbstract | 0x238 | AutoNodePriority | float | m_fAutoNodePriority | 0x35f7b0 | 0x35f81c |
| AINodeUsableAbstract | 0x23C | AutoEngageOnly | bool | m_bAutoEngageOnly | 0x35f7b0 | 0x35f82e |
| AISpawnCloset | 0x1B8 | OpenAnimation | record | m_pOpenAnimation | 0x1ab6c24 | 0x1ab6c7a |
| AISpawnCloset | 0x1C0 | CloseAnimation | record | m_pCloseAnimation | 0x1ab6c24 | 0x1ab6c91 |
| AISpawnCloset | 0x1F8 | FortAssaultSide | record | m_pFortAssaultSide | 0x1ab6c24 | 0x1ab6e21 |
| AISpawnCloset | 0x200 | FortAssaultTag | record | m_pFortAssaultTag | 0x1ab6c24 | 0x1ab6e38 |
| AISpawnCloset | 0x230 | TimeBetweenSpawns | float | m_fTimeBetweenSpawns | 0x1ab6a94 | 0x1ab6b76 |
| AISpawnCloset | 0x234 | DoorCloseTime | float | m_fDoorCloseTime | 0x1ab6a94 | 0x1ab6b86 |
| AISpawnCloset | 0x248 | MaxAIAtOnce | int | m_nMaxAIAtOnce | 0x1ab6a94 | 0x1ab6beb |
| AISpawnCloset | 0x24C | CanSpawnWithoutTemplate | bool | m_bCanSpawnWithoutTemplate | 0x1ab6c24 | 0x1ab6e44 |
| AISpawnVolume | 0x18C | Enabled | bool | m_bIsEnabled | 0x71aa24 | 0x71aa6e |
| AISpawnerAmbientBase | 0x158 | Area | record | m_pArea | 0x1684e8 | 0x168626 |
| AISpawnerAmbientBase | 0x168 | Predicate | record | m_pPredicate | 0x1684e8 | 0x16863d |
| AISpawnerAmbientBase | 0x170 | AutoNodeTag | record | m_pAutoNodeTag | 0x1684e8 | 0x168654 |
| AISpawnerAmbientBase | 0x178 | FortAssaultSide | record | m_pFortAssaultSide | 0x1684e8 | 0x16866b |
| AISpawnerAmbientBase | 0x180 | FortAssaultStage | record | m_pFortAssaultStage | 0x1684e8 | 0x168682 |
| AISpawnerAmbientBase | 0x188 | FortAssaultTag | record | m_pFortAssaultTag | 0x1684e8 | 0x1686b0 |
| AISpawnerAmbientBase | 0x190 | FortAssaultStageList | record | m_pFortAssaultStageList | 0x1684e8 | 0x168699 |
| AISpawnerAmbientBase | 0x198 | GruntInventoryTransform | record | m_pGruntInventoryTransform | 0x1684e8 | 0x1686e3 |
| AISpawnerAmbientBase | 0x1B0 | AddToPlayersObjectSet | bool | m_bAddToPlayersObjectSet | 0x1684e8 | 0x16870c |
| AISpawnerAmbientBase | 0x1B6 | FortAssaultInitialSpawner | bool | m_bFortAssaultInitialSpawner | 0x1684e8 | 0x1686bf |
| AISpawnerAmbientBase | 0x1B7 | FortAssaultCaptureSpawner | bool | m_bFortAssaultCaptureSpawner | 0x1684e8 | 0x1686cd |
| AISpawnerAmbientBodyGuard | 0x1F8 | CanSpawnBeforeBoss | bool | m_bCanSpawnBeforeBoss | 0x74a750 | 0x74a793 |
| AISpawnerAmbientGangMember | 0x1F8 | AIType | record | m_pAIType | 0x1ac5684 | 0x1ac56d6 |
| AISpawnerAmbientGangMember | 0x200 | CanSpawnWithoutGangLeaderTrait | bool | m_bCanSpawnWithoutTrait | 0x1ac5684 | 0x1ac56e5 |
| AISpawnerAmbientGangMember | 0x201 | CanSpawnBeforeGangLeader | bool | m_bCanSpawnBeforeGangLeader | 0x1ac5684 | 0x1ac56f0 |
| AISpawnerAmbientGangSimEvent | 0x1C0 | AIType | record | m_pAIType | 0x6f013a0 | 0x6f013c9 |
| AISpawnerAmbientGangSimEvent | 0x1D8 | CanSpawnWithoutGangLeaderTrait | bool | m_bCanSpawnWithoutTrait | 0x6f013a0 | 0x6f013d8 |
| AISpawnerAmbientGangSimEvent | 0x1D9 | CanSpawnWithoutGangLeader | bool | m_bCanSpawnWithoutGangLeader | 0x6f013a0 | 0x6f013e8 |
| AISpawnerAmbientLocation | 0x1C0 | Location | record | m_pLocation | 0x1ac3dd0 | 0x1ac3e1f |
| AISpawnerAmbientNemesis | 0x1D8 | Faction | record | m_pFaction | 0x1ac4534 | 0x1ac4586 |
| AISpawnerAmbientNemesis | 0x1E0 | Branded | bool | m_bBranded | 0x1ac4534 | 0x1ac4592 |
| AISpawnerAmbientNormal | 0x1C0 | AIType | record | m_pAIType | 0x6fbe88 | 0x6fbea5 |
| AISpawnerAmbientQuestJob | 0x1C0 | QuestJob | record | m_pJob | 0x6fbb00 | 0x6fbb52 |
| AISpawnerAmbientQuestJob | 0x1C8 | QuestJobGroup | record | m_pQuestJobGroup | 0x6fbb00 | 0x6fbb69 |
| AISpawnerAmbientQuestJob | 0x1D1 | CanBeDead | bool | m_bCanBeDead | 0x6fbb00 | 0x6fbb83 |
| AISpawnerAmbientQuestJobNormal | 0x1C0 | QuestJob | record | m_pJob | 0x6fbd84 | 0x6fbdbf |
| AISpawnerAmbientQuestJobNormal | 0x1C8 | AIType | record | m_pAIType | 0x6fbd84 | 0x6fbda8 |
| AISpawnerAmbientQuestPreset | 0x1C0 | QuestPresetMember | record | m_pQuestPresetMember | 0x1ac1e4c | 0x1ac1e9b |
| AISpawnerAmbientRow | 0x1C0 | RequiredRow | record | m_pRequiredRow | 0x1ac1b24 | 0x1ac1b76 |
| AISpawnerAmbientRow | 0x1C8 | RequirePlayerFollower | record | m_pRequirePlayerFollower | 0x1ac1b24 | 0x1ac1b8a |
| AISpawnerAmbientSet | 0x178 | Predicate | record | m_pSpawnPredicate | 0x1abf984 | 0x1abfcc9 |
| AISpawnerAmbientSet | 0x188 | Removal | record | m_pRemovalRecord | 0x1abf984 | 0x1abfce0 |
| AISpawnerAmbientSet | 0x1B8 | ScenarioSetup | record | m_pScenarioSetup | 0x1abf984 | 0x1abfb18 |
| AISpawnerAmbientSet | 0x1C0 | ScenarioCategory | record | m_pScenarioCategory | 0x1abf984 | 0x1abfb2f |
| AISpawnerAmbientSet | 0x254 | TimeOfDay_DayOnly | bool | m_bTimeOfDay_DayOnly | 0x1abf984 | 0x1abfb97 |
| AISpawnerAmbientSet | 0x25A | DisableOnScenarioSpawn | bool | m_bDisableOnScenarioSpawn | 0x1abf984 | 0x1abfcb2 |
| AISpawnerAmbientSet | 0x25B | PersistentScenario | bool | m_nPersistentScenario | 0x1abf984 | 0x1abfcef |
| AISpawnerAmbientSet | 0x25C | RemainActive | bool | m_bRemainActive | 0x1abf984 | 0x1abfcfb |
| AISpawnerAmbientSet | 0x25D | EnableAutoNodes | bool | m_bEnableAutoNodes | 0x1abf984 | 0x1abfd69 |
| AISpawnerAmbientSet | 0x260 | CountAgainstRequiredSpawner1 | bool | m_bCountAgainstRequiredSpawner1 | 0x1abee20 | 0x1abeef1 |
| AISpawnerAmbientSet | 0x261 | NamedSpawnerRequired | bool | m_bNamedSpawnerRequired | 0x1abee20 | 0x1abeefd |
| AISpawnerAmbientSet | 0x263 | UseSpawnClosets | bool | m_bUseSpawnClosets | 0x1abee20 | 0x1abf67f |
| AISpawnerAmbientSet | 0x270 | HijackType | record | m_pHijackType | 0x1abf984 | 0x1abfd9a |
| AISpawnerAmbientSet | 0x2D8 | AutoNodeTag | record | m_pAutoNodeTagRecord | 0x1abf984 | 0x1abfd40 |
| AISpawnerAmbientSimEvent | 0x1EA | SimEventHenchmen | bool | m_bSimEventHenchmen | 0x1ac2cb0 | 0x1ac2cf6 |
| AISpawnerAmbientSocial | 0x1C0 | SpawnSocialExcludeTypes | record | m_pSpawnSocialExcludeTypes | 0x1ac14ac | 0x1ac14fb |
| AISpawnerVignetteSet | 0x310 | GatherParams | record | m_pGatherParams | 0x1ab8a4c | 0x1ab8a9b |
| AvianMarker | 0x148 | StartEnabled | bool | m_bEnabled | 0x1a41df4 | 0x1a41e79 |
| AvianMarker | 0x14C | ActivationRadius | float | m_fActivationRadius | 0x1a41df4 | 0x1a41e84 |
| AvianMarker | 0x15C | ActivationPercent | float | m_fActivationPercent | 0x1a41df4 | 0x1a41ee4 |
| AvianMarker | 0x160 | Unique | bool | m_bUnique | 0x1a41df4 | 0x1a41ef4 |
| AvianMarker | 0x161 | AlwaysFlying | bool | m_bAlwaysFlying | 0x1a41df4 | 0x1a41f02 |
| AvianMarker | 0x162 | Eating | bool | m_bEating | 0x1a41df4 | 0x1a41f0d |
| AvianMarker | 0x170 | FearDistance | float | m_fFearDistance | 0x1a41df4 | 0x1a41f3c |
| AvianMarker | 0x178 | FlightBottom | float | m_fFlightBottom | 0x1a41df4 | 0x1a41f5b |
| AvianMarker | 0x17C | FlightTop | float | m_fFlightTop | 0x1a41df4 | 0x1a41f6b |
| AvianMarker | 0x180 | FlightRadius | float | m_fFlightRadius | 0x1a41df4 | 0x1a41f8f |
| AvianMarker | 0x1A8 | FlyOff | bool | m_bFlyOff | 0x1a41c34 | 0x1a41d05 |
| AvianMarker | 0x1AC | FlyOffRange | float | m_fFlyOffRange | 0x1a41c34 | 0x1a41d38 |
| CClientCinematicCamera | 0x148 | DepthOfFieldEnabled | bool | m_bDepthOfFieldEnabled | 0x6ab7cb0 | 0x6ab7d82 |
| CinemaPlayer | 0x1A0 | Locator | record | m_pLocator | 0x19ced2c | 0x19ced77 |
| CombatExplosion | 0x170 | CombatSpecialAttack | record | m_pCombatSpecialAttack | 0x3da438 | 0x3da490 |
| CombatProjectileEmitter | 0x150 | DefaultItem | record | m_pDefaultItem | 0x1a4ef3c | 0x1a4efd2 |
| CombatTrapPlacement | 0x128 | Alignment | record | m_pAlignment | 0x1a4e464 | 0x1a4e4f5 |
| CombatTrapWorld | 0x190 | AreaOverride | record | m_pAreaOverride | 0x696354 | 0x69659a |
| DEBUG_SimpleSpawner | 0x1C0 | AIType | record | m_pAIType | 0x1ac1830 | 0x1ac184d |
| DisableAIDetectionVolume | 0x138 | StartEnabled | bool | m_bStartEnabled | 0x1a45a3c | 0x1a45ad8 |
| DynamicOffMeshLink | 0x170 | MovementType | record | m_pMovementType | 0x6f0ef70 | 0x6f0effb |
| DynamicOffMeshLink | 0x190 | StartEnabled | bool | m_bEnabled | 0x6f0ef70 | 0x6f0efdf |
| DynamicOffMeshLink | 0x192 | AttachToNavMesh | bool | m_bAttachToNavMesh | 0x6f0ef70 | 0x6f0efed |
| EventCounter | 0x198 | StartingValue | int | m_nStartingValue | 0x1a5e674 | 0x1a5e75e |
| FireVolume | 0x1BC | StartEnabled | bool | m_bEnabled | 0x5d5db4 | 0x5d5e1d |
| FrontEndWorldManager | 0x24B | LoadScreen | bool | m_bLoadScreen | 0x1d6f0a8 | 0x1d6f0e5 |
| InventoryItemUISpawner | 0x178 | Item | record | m_pItem | 0x1a43518 | 0x1a435a3 |
| InventoryItemUISpawner | 0x180 | AreaOverride | record | m_pAreaOverride | 0x1a43518 | 0x1a43609 |
| InventoryItemUISpawner | 0x194 | Radius | float | m_fRadius | 0x1a43518 | 0x1a4366c |
| InventoryItemUISpawner | 0x198 | RespawnDelay | float | m_fRespawnDelay | 0x1a43518 | 0x1a436cc |
| InventoryItemUISpawner | 0x1A5 | SpawnOnNavMesh | bool | m_bSpawnOnNavMesh | 0x1a43518 | 0x1a438e7 |
| InventoryItemUISpawner | 0x1A6 | RespawnWaitForBubbleReset | bool | m_bRespawnWaitForBubbleReset | 0x1a43518 | 0x1a4372f |
| LightBase | 0x140 | LightRadius | float | m_fLightRadius | 0x1bec5f0 | 0x1bec656 |
| LightBase | 0x144 | IntensityScale | float | m_fIntensity | 0x1bec5f0 | 0x1bec616 |
| LookAtTrigger | 0x1A8 | LineOfSightRadius | float | m_fLineOfSightRadius | 0x6db63e0 | 0x6db6622 |
| LookAtTrigger | 0x1CC | LookAtLocked | bool | m_bLookAtLocked | 0x6db63e0 | 0x6db647a |
| LookAtTrigger | 0x1CD | LookAwayLocked | bool | m_bLookAwayLocked | 0x6db63e0 | 0x6db64e6 |
| LookAtTrigger | 0x1CE | StartEnabled | bool | m_bEnabled | 0x6db63e0 | 0x6db6552 |
| LookAtTrigger | 0x1CF | IgnoreWorldInVisionMode | bool | m_bIgnoreWorldInVisionMode | 0x6db63e0 | 0x6db65be |
| LookAtTrigger | 0x1D0 | UseMaxAngleOffset | bool | m_bUseMaxAngleOffset | 0x1a5c3a4 | 0x1a5c4b7 |
| MapCanvas | 0x341 | InitiallyVisible | bool | m_bInitiallyVisible | 0x738854 | 0x7388a5 |
| MapPath | 0x120 | StartEnabled | bool | m_bEnabled | 0x182e898 | 0x182e920 |
| MobController | 0x148 | Locator | record | m_pLocator | 0x7a4e48 | 0x7a4e67 |
| PhysicsTestCollect | 0x128 | Enabled | bool | m_bEnabled | 0x1a52f38 | 0x1a52fd5 |
| PhysicsTestCollect | 0x12C | Radius | float | m_fRadius | 0x1a52f38 | 0x1a5307e |
| PhysicsTestRay | 0x198 | IncludedCharacterTypeList | record | m_pIncludedCharacterTypeList | 0x1a53a0c | 0x1a53aac |
| PhysicsTestRay | 0x1A0 | ExcludedCharacterTypeList | record | m_pExcludedCharacterTypeList | 0x1a53a0c | 0x1a53acb |
| PhysicsTestRay | 0x1A8 | Enabled | bool | m_bEnabled | 0x6daa250 | 0x6daa27a |
| PhysicsTestRay | 0x1A9 | CollectAllObjectsOnPath | bool | m_bCollectAllObjectsOnPath | 0x6daa250 | 0x6daa28c |
| PhysicsTestRay | 0x1AA | UseScript | bool | m_bUseScript | 0x6daa250 | 0x6daa2b7 |
| PhysicsTestRay | 0x1AC | RayLength | float | m_fRayLength | 0x6daa250 | 0x6daa29e |
| RemoteScript | 0x130 | ActivationRecord | record | m_pActivationRecord | 0x60572c | 0x60575b |
| RemoteScript | 0x138 | Priority | int | m_nPriority | 0x60572c | 0x605748 |
| ResurrectionPoint | 0x148 | GlobalVarPredicate | record | m_pGlobalVarPredicate | 0x19ec0e4 | 0x19ec11b |
| ScenarioOverrideVolume | 0x154 | Rank | int | m_nRank | 0x1ab54b4 | 0x1ab551e |
| ScenarioOverrideVolume | 0x159 | TriggerOnPlayer | bool | m_bTriggerOnPlayer | 0x1ab54b4 | 0x1ab552d |
| ScriptRelay | 0x168 | Locked | bool | m_nLocked | 0x735698 | 0x735704 |
| SnowVolume | 0x120 | StartEnabled | bool | m_bEnabled | 0x1a55228 | 0x1a55251 |
| Sound | 0x130 | OuterRadius | float | m_fOuterRadius | 0x782fb4 | 0x783015 |
| Sound | 0x134 | ApplyOcclusion | bool | m_bApplyOcclusion | 0x782fb4 | 0x783025 |
| Sound | 0x135 | NeedsPositionUpdates | bool | m_bNeedsPositionUpdates | 0x782fb4 | 0x783033 |
| Sound | 0x136 | NeedsFrequentUpdates | bool | m_bNeedsFrequentUpdates | 0x782fb4 | 0x783041 |
| Sound | 0x178 | StartOn | bool | m_nOn | 0x782fb4 | 0x78305d |
| SpecialFX | 0x16E | FaceTarget | bool | m_bFaceTarget | 0x72235c | 0x722410 |
| SpecialFXSeq | 0x24B | OneTime | bool | m_bOneTime | 0x3d8a8c | 0x3d8aef |
| SpecialFXSeq | 0x24D | FaceTarget | bool | m_bFaceTarget | 0x3d8dbc | 0x3d8e3d |
| SpiderHabitatMarker | 0x19C | SpawnChance | int | m_nSpawnChance | 0x1a36ce0 | 0x1a36dd4 |
| SpiderHabitatMarker | 0x1A0 | MinSpiders | int | m_nMinSpiders | 0x1a36ce0 | 0x1a36dfe |
| SpiderHabitatMarker | 0x1A4 | MaxSpiders | int | m_nMaxSpiders | 0x1a36ce0 | 0x1a36e28 |
| SpiderHabitatMarker | 0x1E0 | StartEnabled | bool | m_bEnabled | 0x1a36ce0 | 0x1a36daa |
| SpiderSpawnMarker | 0x14C | UseGroundHeight | bool | m_bUseGroundHeight | 0x1a37450 | 0x1a374e7 |
| StartupCommand | 0x130 | Priority | int | m_nPriority | 0x6d1670 | 0x6d16c1 |
| TriggerSpatialBase | 0x1C0 | IncludedCharacterTypeList | record | m_pIncludedCharacterTypeList | 0x3da8ac | 0x3da91f |
| TriggerSpatialBase | 0x1C8 | ExcludedCharacterTypeList | record | m_pExcludedCharacterTypeList | 0x3da8ac | 0x3da936 |
| TriggerSpatialBase | 0x1D0 | Disabled | bool | m_bDisabled | 0x768020 | 0x76807e |
| TriggerSpatialBase | 0x1D4 | CheckMount | bool | m_bCheckMount | 0x3da8ac | 0x3da945 |
| TriggerSpatialBase | 0x1D5 | CheckRider | bool | m_bCheckRider | 0x3da8ac | 0x3da950 |
| VolumeController | 0x138 | StartEnabled | bool | m_bEnabled | 0x2b9758 | 0x2b98c5 |
| WeatherAtmosphereController | 0x140 | Forecast | record | m_pForecast | 0x1c2b9e4 | 0x1c2ba54 |
| WorldFocusPuzzle | 0x398 | ScriptActivated | bool | m_bScriptActivated | 0x1d73324 | 0x1d733a8 |
| WorldNote | 0x158 | Enabled | bool | m_bEnabled | 0x795cc8 | 0x795d5c |
| WorldPuzzleDoor | 0x190 | Config | record | m_pConfig | 0x1861694 | 0x18616e5 |
| WorldUIInteractionPoint | 0x1F8 | IncludedReplayType | record | m_pIncludedReplayType | 0x1a221f8 | 0x1a22221 |
| WorldUIInteractionPoint | 0x200 | ExcludedReplayType | record | m_pExcludedReplayType | 0x1a221f8 | 0x1a22238 |
| WorldUIRegionPoint | 0x188 | Region | record | m_pRegion | 0x1a34e78 | 0x1a34ee8 |

Property stores refused (123):

- AINodeAbstract +0x16c: a value made from StartDisabled, not the property itself
- AINodeAnimatedAttack +0x2b8 ThreatTargetType: the store at 0x1ad0530 does not follow the getter on every path
- AINodeAttackFixedTarget +0x2b8 ThreatTargetType: the store at 0x1acf680 does not follow the getter on every path
- AINodeBattle +0x368 SpecialOffensiveNodeTag: the store at 0x528e49 does not follow the getter on every path
- AINodeBattle +0x3a0 SpecialDefensiveNodeTag: the store at 0x528e8d does not follow the getter on every path
- AINodeBattle +0x588 JobListRecord: the store at 0x528dba does not follow the getter on every path
- AINodeDetour +0x318: a value made from Detour, not the property itself
- AINodeFixedArcher +0x350: a value made from BoundaryHorizFov, not the property itself
- AINodeFixedArcher +0x354: a value made from BoundaryVertFov, not the property itself
- AINodeFixedArcher +0x380 ThreatTargetType: the store at 0x5286df does not follow the getter on every path
- AINodeFixedArcher +0x388 SetupRecord: the store at 0x5286a5 does not follow the getter on every path
- AINodeRangedAttack +0x2b8 ThreatTargetType: the store at 0x1accd70 does not follow the getter on every path
- AINodeSet +0x138: a value made from StartDisabled, not the property itself
- AINodeSet +0x140 SmartObjectOverride: the store at 0x73e014 does not follow the getter on every path
- AINodeSet +0x148 SmartObjectPickerOverride: the store at 0x73e04e does not follow the getter on every path
- AINodeSmartObject +0x248 SmartObject: the store at 0x360170 does not follow the getter on every path
- AINodeSmartObject +0x250 SmartObjectPicker: the store at 0x360136 does not follow the getter on every path
- AINodeUsableAbstract +0x230 AllowOvershoot: only a subclass's method fills it (AINodeSmartObject)
- AISpawnCloset +0x208 EntranceSmartObject: the store at 0x1ab6cc4 does not follow the getter on every path
- AISpawnCloset +0x238: a value made from PlayerMinDistance, not the property itself
- AISpawnCloset +0x23c: a value made from PlayerMaxDistance, not the property itself
- AISpawnCloset +0x240: a value made from PlayerMinDistance_FortAssault, not the property itself
- AISpawnCloset +0x244: a value made from PlayerMaxDistance_FortAssault, not the property itself
- AISpawnVolume +0x168: a value made from SpawnVolumeRecord, not the property itself
- AISpawnVolume +0x180: a value made from SpawnVolumeRecord, not the property itself
- AISpawnerAmbientBase +0x1ad: a value made from MaxSimultaneousSpawned, not the property itself
- AISpawnerAmbientBase +0x1b4 SnapSpawnerToNavMesh: the store at 0x1685e5 does not follow the getter on every path
- AISpawnerAmbientQuestJob +0x1d0 Henchmen: 0x6fbb00 stores over the field again
- AISpawnerAmbientSet +0x148: a value made from MinDistance, not the property itself
- AISpawnerAmbientSet +0x14c: a value made from MaxDistance, not the property itself
- AISpawnerAmbientSet +0x150: a value made from OptionalMinDistance, not the property itself
- AISpawnerAmbientSet +0x154: a value made from OptionalMaxDistance, not the property itself
- AISpawnerAmbientSet +0x190: a value made from DispatchConfig, not the property itself
- AISpawnerAmbientSet +0x1c8 AutoShutdownDistance: read from another record than the object's own (0x1abee20)
- AISpawnerAmbientSet +0x24f EnableDistance: the store at 0x1abf9e1 does not follow the getter on every path
- AISpawnerAmbientSet +0x255 XZDistance: 0x1abf984 stores over the field again
- AISpawnerAmbientSet +0x262 EnableHijack: the store at 0x1abfd79 does not follow the getter on every path
- AtmosphereController +0x120 StartEnabled: only a subclass's method fills it (AtmosphereSpatialBlend)
- AtmosphereLinear +0x190 WeatherContext: the store at 0x1c2fc42 does not follow the getter on every path
- AtmosphereSpatialBlend +0x1a8 WeatherContext: the store at 0x1c2ea35 does not follow the getter on every path
- AtmosphereVolume +0x158 WeatherContext: the store at 0x1c301f3 does not follow the getter on every path
- AvianMarker +0x140: a value made from AvianDef, not the property itself
- AvianMarker +0x150: a value made from ActivationRadius, not the property itself
- AvianMarker +0x154 DeactivateRadius: 0x1a41df4 stores over the field again
- AvianMarker +0x174: a value made from FearDistance, not the property itself
- BaseClass +0xcc: a value made from CollisionProperty, not the property itself
- BaseClass +0xcc: a value made from SurfaceOverride, not the property itself
- CClientCinematicCamera +0x19c: a value made from FieldOfViewYDegrees, not the property itself
- CClientCinematicSpotLight +0x148: a value made from FovX, not the property itself
- CClientCinematicSpotLight +0x14c: a value made from FovY, not the property itself
- CPlayerObj +0x2eb8 DisableDistance: read from another record than the object's own (0x2b3b74)
- CPlayerObj +0x2ebc DisableIfSpotted: read from another record than the object's own (0x2b3b74)
- CPlayerObj +0x2ebd RequireStealth: read from another record than the object's own (0x2b3b74)
- Camera +0x130 FovY: the property fills 3 fields of the class
- Camera +0x134 FovY: the property fills 3 fields of the class
- Camera +0x138 FovY: the property fills 3 fields of the class
- CombatAura +0x140 Aura: the store at 0x1a30747 does not follow the getter on every path
- CombatProjectileEmitter +0x188: a value made from MinXOffset, not the property itself
- CombatProjectileEmitter +0x18c: a value made from MinYOffset, not the property itself
- CombatProjectileEmitter +0x190: a value made from MinZOffset, not the property itself
- CombatProjectileEmitter +0x194: a value made from MaxXOffset, MinXOffset, not the property itself
- CombatProjectileEmitter +0x198: a value made from MaxYOffset, MinYOffset, not the property itself
- CombatProjectileEmitter +0x19c: a value made from MaxZOffset, MinZOffset, not the property itself
- DynamicObjectGroup +0x138 ScriptID: the store at 0x5ad95d does not follow the getter on every path
- DynamicObjectGroup +0x140 PlacementDOGID: the store at 0x5ad97d does not follow the getter on every path
- DynamicObjectGroup +0x148 PlacementID: the store at 0x5ad99d does not follow the getter on every path
- DynamicObjectGroup +0x150 VisGroup: the store at 0x5ad9bd does not follow the getter on every path
- DynamicObjectGroup +0x158 Tag: the store at 0x5ad9dd does not follow the getter on every path
- DynamicObjectGroupBrush +0x1a8 BrushSetupRecord: the store at 0x56ca1d does not follow the getter on every path
- DynamicObjectGroupPlacement +0x130 PlacementID: the store at 0x1a4760d does not follow the getter on every path
- DynamicOffMeshLink +0x178: a value made from MovementType, not the property itself
- DynamicOffMeshLink +0x195: a value made from MovementType, not the property itself
- FireProp +0x130: a value made from FirePropRecord, not the property itself
- FireVolume +0x130: a value made from FireMaterialRecord, not the property itself
- FireVolume +0x138: a value made from FireMaterialRecord, not the property itself
- GameBase +0xeb: a value made from ShadowLOD, not the property itself
- InventoryItemUISpawner +0x19c: a value made from SpawnCount, not the property itself
- LightBase +0x138: a value made from IntensityScale, not the property itself
- LightBase +0x13c: a value made from IntensityScale, not the property itself
- LookAtTrigger +0x1c0: a value made from MaxAngleOffset, not the property itself
- MapCanvas +0x330 Style: the store at 0x738893 does not follow the getter on every path
- MapMarker +0x150 Config: the store at 0x1835f02 does not follow the getter on every path
- MapPath +0x128 Style: the store at 0x182e8d3 does not follow the getter on every path
- Movie +0x120: a value made from Movie, not the property itself
- NavMarker +0x228 FOWUnlock: the store at 0x113a8cf does not follow the getter on every path
- PhysicsTestCollect +0x120: a value made from LayerSetting, not the property itself
- PhysicsTestCollect +0x124: a value made from LayerSetting, not the property itself
- PhysicsTestCollect +0x130: a value made from ShapeType, not the property itself
- PhysicsTestRay +0x1c0: a value made from LayerSetting, not the property itself
- PortraitLocation +0x368 PortraitState: the store at 0x17e222b does not follow the getter on every path
- Prop +0x128 Model: 0x6dafae0 stores over the field again
- Prop +0x130 MoveToFloor: 0x6dafae0 stores over the field again
- Quest +0x268 AreaOverrideRecord: the store at 0x19f7c17 does not follow the getter on every path
- Quest +0x270 AlarmAreaOverrideRecord: the store at 0x19f7c33 does not follow the getter on every path
- QuestTrigger +0x1c0: a value made from ActivationCombatProp, not the property itself
- QuestTrigger +0x218: a value made from DOGActivateableState, not the property itself
- QuestTrigger +0x220: a value made from DOGActiveState, not the property itself
- QuestTrigger +0x228: a value made from DOGHiddenState, not the property itself
- ResurrectionTower +0x170: a value made from Setup, not the property itself
- ScaleAlpha +0x14c StartAlpha: the property fills 2 fields of the class
- ScaleAlpha +0x150 StartAlpha: the property fills 2 fields of the class
- ScenarioOverrideVolume +0x120: a value made from OverrideRecord, not the property itself
- ScenarioOverrideVolume +0x15a: a value made from LocalEffect, not the property itself
- ScenarioOverrideVolume +0x15b RemoveLocalAI: 0x1ab54b4 stores over the field again
- SnowVolume +0x160: a value made from CellSize, not the property itself
- Sound +0x120: a value made from AudioHookKey_On, not the property itself
- Sound +0x128: a value made from AudioHookKey_Off, not the property itself
- SpiderHabitatMarker +0x130: a value made from SpiderDef, not the property itself
- SpiderNoSpawnMarker +0x12c: a value made from NoSpawnRadius, not the property itself
- SpiderNoSpawnMarker +0x130: a value made from NoSpawnRadius, not the property itself
- SpiderNoSpawnMarker +0x134: a value made from NoSpawnHeight, not the property itself
- SpiderRegionMarker +0x12c: a value made from SpawnRadius, not the property itself
- SpiderRegionMarker +0x130: a value made from SpawnRadius, not the property itself
- SpiderRegionMarker +0x134: a value made from SpawnHeight, not the property itself
- SpiderSpawnMarker +0x148: a value made from EmergeDistance, not the property itself
- TravelPoint +0x588 TravelRecord: the store at 0x17b6b1e does not follow the getter on every path
- UISceneCamera +0x1d8 PortraitState: the store at 0x1a22a9b does not follow the getter on every path
- WeatherAreaFXController +0x130: a value made from AreaFX, not the property itself
- WorldModelBase +0x120: a value made from StartHidden, not the property itself
- WorldNote +0x154: a value made from Distance, not the property itself
- WorldUIMapZoneInfoNode +0x168 ZoneInfoConfig: the store at 0x1a2ea7d does not follow the getter on every path
- WorldUIRegionPoint +0x180: a value made from Region, not the property itself
- WorldUIZoneMap +0x2c0 Region: the store at 0x180187b does not follow the getter on every path

## C++ classes the exe's own texts name (73, and 4 singletons)

Classes outside the ClassDef line (roadmap 3.12, sdkgen/diagnostics.py); addresses are this build's.

| Class | Size | Slots | Table | Constructor | Base's constructor | Global |
| --- | --- | --- | --- | --- | --- | --- |
| CUI3DZoneMapLayer | 0xfad8 | 32 | 0x1f7e570 | 0x18e5814 | 0x7216ac | - |
| CUIAppendicesLayer | 0x11a28 | 32 | 0x1f8f578 | 0x1968fd4 | 0x7216ac | - |
| CUIAutosave | 0xf8 | 2 | 0x1f7d5d8 | 0x18d758c | - | - |
| CUIBaseView | 0x60 | 6 | 0x1f7cd48 | 0x18caa38 | 0x32e678 | - |
| CUICreditsMgr | 0x290 | 2 | 0x1f7d140 | 0x18d3410 | 0x32e678 | - |
| CUIFactionMemberLayer | 0x23348 | 32 | 0x1f7cb10 | 0x18c51c0 | 0x7216ac | - |
| CUIFeatsLayer | 0xc240 | 32 | 0x1f91340 | 0x197820c | 0x7216ac | - |
| CUIFrontEndBackground | 0x158 | 2 | 0x22f82d8 | 0x18d7674 | - | - |
| CUIFrontEndRootLayer | 0x61c8 | 32 | 0x1f90d08 | 0x1976838 | 0x7216ac | - |
| CUIGameModeCompleteLayer | 0x10f78 | 32 | 0x1f81888 | 0xdcb4a0 | 0x7216ac | - |
| CUIGameModeSelectLayer | 0x6888 | 32 | 0x1f92af0 | 0xe364f0 | 0x7216ac | - |
| CUIGarrisonAssignmentLayer | 0xde8 | 32 | 0x1f89388 | 0x1930b38 | 0x7216ac | - |
| CUIHUDChallengeCompleteEvent | 0x358 | 50 | 0x1f88fe0 | 0x192eb68 | 0x192ea34 | - |
| CUIHUDChallengePinned | 0x560 | 40 | 0x1f88a80 | 0x192d648 | 0x18edfe4 | - |
| CUIHUDCombat | 0x1730 | 40 | 0x1f7cf88 | 0x18cd8e0 | 0x18edfe4 | - |
| CUIHUDCombatHint | 0x3a0 | 40 | 0x1f95030 | 0x199f79c | 0x18edfe4 | - |
| CUIHUDCombo | 0x400 | 40 | 0x1f85878 | 0x1919b40 | 0x18edfe4 | - |
| CUIHUDCrosshair | 0x428 | 40 | 0x1f82030 | 0x190b988 | 0x18edfe4 | - |
| CUIHUDEventManager | 0x330 | 40 | 0x1f93508 | 0x198d27c | 0x18edfe4 | - |
| CUIHUDGameModeChangeConfirm | 0x450 | 50 | 0x1f80870 | 0xdc4800 | 0xdc42b0 | - |
| CUIHUDGameplayTutorial | 0x588 | 40 | 0x1f94d38 | 0x199ea2c | 0x18edfe4 | - |
| CUIHUDInvasionSelected | 0x4c8 | 50 | 0x1f7f5e8 | 0x19014b0 | 0x1901414 | - |
| CUIHUDItemWidget | 0x3a8 | 40 | 0x1f7d350 | 0x18d56d8 | 0x18edfe4 | - |
| CUIHUDMercenaryWidget | 0x13b8 | 40 | 0x1f7d1c0 | 0xd9d640 | 0x18edfe4 | - |
| CUIHUDPausingTutorial | 0x3a8 | 40 | 0x1f81e60 | 0x190a12c | 0x18edfe4 | - |
| CUIHUDPhotoMode | 0x82e8 | 40 | 0x1f7c818 | 0x18c474c | 0x18edfe4 | - |
| CUIHUDQuestConfirm | 0x450 | 50 | 0x1f7fbc8 | 0x19026fc | 0x1902598 | - |
| CUIHUDQuestFailWarning | 0x398 | 40 | 0x1f85a10 | 0x191a020 | 0x18edfe4 | - |
| CUIHUDQuestStartPresentation | 0x9780 | 40 | 0x1f82d78 | 0x190f8d0 | 0x18edfe4 | - |
| CUIHUDSubtitle | 0x390 | 2 | 0x1f7cde8 | 0x18cd1d4 | - | - |
| CUIHUDTimer | 0x620 | 40 | 0x1f82a08 | 0x190e80c | 0x18edfe4 | - |
| CUIHierarchyLayer | 0xe6c8 | 32 | 0x1f7b588 | 0x1896d44 | 0x7216ac | - |
| CUIImageRequest | 0x570 | 2 | 0x1f8f868 | 0xe0cfc0 | - | - |
| CUILoadingScreen | 0x250 | 2 | 0x22f8230 | 0x18d2024 | - | - |
| CUIMOTDCycler | 0xe0 | 2 | 0x1f96020 | 0x19af370 | - | - |
| CUIMenuComponentSlider | 0x838 | 12 | 0x1f94c50 | 0x199c900 | 0x19398d8 | - |
| CUIMenuLayerDescriptionImgHelper | 0x490 | 2 | 0x1dcf308 | 0x4b4554 | - | - |
| CUIMenuLayerImage | 0xb20 | 32 | 0x22fa5f0 | 0x19881b8 | 0x7216ac | - |
| CUIMenuLayerLanguageSelect | 0x5e00 | 32 | 0x1f92330 | 0x19815d8 | 0x7216ac | - |
| CUIMenuLayerLegal | 0xd80 | 32 | 0x1f92170 | 0x1980a14 | 0x7216ac | - |
| CUIMenuLayerMatchmaking | 0x152b0 | 32 | 0x1f7da70 | 0x18df1e4 | 0x7216ac | - |
| CUIMenuLayerOnlineSearch | 0x7128 | 32 | 0x1f911a8 | 0xe25ef0 | 0x7216ac | - |
| CUIMenuLayerStatusHeader | 0x570 | 7 | 0x1f92ec8 | 0x19829f0 | 0x7219b0 | - |
| CUIMenuLayerStore | 0x2d7a8 | 32 | 0x1f7f1b8 | 0x18f3968 | 0x7216ac | - |
| CUIMenuLayerVideo | 0xa30 | 32 | 0x22f91b0 | 0x192fdd4 | 0x7216ac | - |
| CUIMenuLayerWBPlay | 0xa18 | 32 | 0x1f92680 | 0x1981ac4 | 0x7216ac | - |
| CUIMenuPhotoMode | 0x8348 | 9 | 0x1f939f8 | 0xe50790 | 0x32e200 | - |
| CUIMessageBox | 0x5268 | 2 | 0x1f7d570 | 0x18d6d4c | - | - |
| CUINewUserConfigFlow | 0x130 | 10 | 0x1f932a0 | 0x19887ac | 0x1932ecc | - |
| CUIOptionsLayer | 0xcf00 | 32 | 0x1f8fb98 | 0x196afc4 | 0x7216ac | - |
| CUIPauseMenuBaseLayer | 0x65f0 | 32 | 0x1f8f0a0 | 0x195f9cc | 0x7216ac | - |
| CUIPauseMenuGemLayer | 0x11118 | 32 | 0x1f8f3c8 | 0x1967d4c | 0x7216ac | - |
| CUIPauseMenuSkinSelectLayer | 0x6e90 | 32 | 0x1f91870 | 0xe2fd60 | 0x7216ac | - |
| CUIPauseMenuStatsLayer | 0x6388 | 32 | 0x1f91688 | 0x1979e5c | 0x7216ac | - |
| CUIPauseMenuUpgradesLayer | 0x11190 | 32 | 0x1f88708 | 0x1927e74 | 0x7216ac | - |
| CUIPlayerCardLayer | 0x5d58 | 32 | 0x1f91fe0 | 0x197f4e0 | 0x7216ac | - |
| CUIProgressBar | 0xf0 | 2 | 0x1f94ab0 | 0x19995a4 | - | - |
| CUIPuzzleDoorLayer | 0x5e48 | 2 | 0x1f91ca8 | 0x197b4dc | - | - |
| CUIQuestCompleteLayer | 0xbc28 | 32 | 0x1dc7d50 | 0x7215bc | 0x7216ac | - |
| CUIQuestCompleteMgr | 0xae50 | 2 | 0x1f95db0 | 0x721064 | 0x32e678 | - |
| CUIQuestLogLayer | 0x113d0 | 32 | 0x1f91e30 | 0x197d8a8 | 0x7216ac | - |
| CUIQuestStartLayer | 0xe720 | 2 | 0x1f7e0f8 | 0x18e2c70 | - | - |
| CUITextfieldScroller | 0x410 | 2 | 0x1f952a0 | 0x19a14e4 | - | - |
| CUITreeNodeBoostsData | 0x240 | 21 | 0x1f8a8a0 | 0x193cb5c | 0x195b328 | - |
| CUITreeNodeCommunityChallengeData | 0x2c0 | 21 | 0x1f8a450 | 0x193cca8 | 0x195b328 | - |
| CUITreeNodeComponentButtonData | 0x240 | 21 | 0x1f8b420 | 0x193cd88 | 0x195b328 | - |
| CUITreeNodeDailyChallengeData | 0x2c0 | 21 | 0x1f8a228 | 0x193d024 | 0x195b328 | - |
| CUIUpgradeHighlightPane | 0x5960 | 16 | 0x1f94a00 | 0x71fd24 | 0x32e200 | - |
| CUIZoneMapWidget | 0x410 | 2 | 0x1f7da60 | 0x18dbc7c | 0x32e678 | - |
| avBinaryType | 0x18 | 10 | 0x1e41310 | 0xa21410 | 0xa25100 | - |
| avMutex | 0x10 | 3 | 0x1e440c8 | 0xa2b8a0 | - | - |
| avWinHttpRequest | 0x1108 | 4 | 0x1e42e80 | 0xa26c60 | 0xa2a820 | - |
| avWinHttpTransport | 0x20 | 6 | 0x1e40978 | 0xa1dd00 | - | - |
| CAvianMgr | not known | - | none | 0x19c7d8c | - | 0x2a86878 |
| CClutterMgr | 0x40 | 2 | 0x22f38f8 | 0x178db44 | - | 0x2a86840 |
| CNativeLifeMgr | 0x188 | 2 | 0x22f39f8 | 0x178fe5c | - | 0x2a86848 |
| CSpiderMgr | not known | - | none | 0x19c4ddc | - | 0x2a86870 |

Texts refused (11):

- CUIContractAssignmentLayer::CUIContractAssignmentLayer: its function loads another constructor's text
- CUICounterWidgetFloat::CUICounterWidgetFloat: a load of it lies where no function's flow reaches
- CUICounterWidgetInt32::CUICounterWidgetInt32: a load of it lies where no function's flow reaches
- CUIDisplayInfoInterpolator::CUIDisplayInfoInterpolator: a load of it lies where no function's flow reaches
- CUIFrameInterpolator::CUIFrameInterpolator: a load of it lies where no function's flow reaches
- CUIHeldNodeAction::CUIHeldNodeAction: 2 functions load it
- CUIMenuLayerOnlineArena::CUIMenuLayerOnlineArena: its function loads another constructor's text
- CUITimedMessage::CUITimedMessage: its function loads another constructor's text
- CUITreeAnalogInput::CUITreeAnalogInput: 3 functions load it
- CUITreeNodeAffixData::CUITreeNodeAffixData: nothing gives its class's size
- CUITreeNodeComponentSliderData::CUITreeNodeComponentSliderData: nothing gives its class's size

## Fields the classes' own functions use (7092 in 238 classes)

Every place the functions of a class's table, its constructor, destructor and named methods, and all they hand the object, an address inside it or a value read from it to, use on every build, where the uses of all builds together prove its width (roadmap 3.13, sdkgen/fields.py): 3536 pointers, 857 floats, 25 doubles, 147 flags, 408 integers, 2119 of a kind not proven. 4920 have no name from any other rule and are declared by their offset (`m_pUnk`, `m_fUnk`, `m_bUnk`, `m_nUnk`; `m_Unk` where only the width is proven). `fields.json` lists them all, with every use.

| Class | Fields | Declared by offset | Pointers | Floats | Flags | Integers | Width alone |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CCharacter | 616 | 436 | 242 | 84 | 13 | 31 | 246 |
| CBehaviorVisualization | 460 | 393 | 281 | 34 | 3 | 49 | 93 |
| CPlayerObj | 364 | 298 | 163 | 46 | 6 | 10 | 139 |
| CWorldUICharacter | 237 | 171 | 119 | 35 | 3 | 9 | 71 |
| InventoryItemUI | 222 | 170 | 103 | 19 | 2 | 8 | 90 |
| WorldMap | 214 | 147 | 108 | 29 | 0 | 10 | 67 |
| SpiderObject | 207 | 171 | 74 | 37 | 7 | 10 | 79 |
| ResurrectionTower | 140 | 88 | 82 | 9 | 1 | 4 | 44 |
| CGlyphItemModel | 133 | 94 | 79 | 9 | 0 | 2 | 43 |
| AvianObject | 128 | 107 | 54 | 29 | 2 | 7 | 36 |
| WorldUIMenuManager | 123 | 95 | 45 | 54 | 0 | 1 | 23 |
| CombatProp | 119 | 82 | 80 | 8 | 1 | 3 | 27 |
| NPC | 110 | 77 | 35 | 17 | 2 | 6 | 50 |
| DynamicObjectGroupState | 107 | 29 | 59 | 0 | 1 | 24 | 23 |
| Quest | 102 | 57 | 52 | 0 | 7 | 15 | 28 |
| CombatProjectile | 94 | 60 | 47 | 24 | 1 | 4 | 18 |
| CAnimatedExtra | 93 | 74 | 48 | 21 | 1 | 0 | 23 |
| TravelPoint | 90 | 73 | 35 | 6 | 0 | 2 | 47 |
| AISpawnerAmbientSet | 89 | 44 | 31 | 6 | 7 | 14 | 31 |
| AINodeBattle | 88 | 60 | 36 | 7 | 2 | 17 | 26 |
| CCharacterVisualization | 84 | 59 | 59 | 3 | 1 | 1 | 20 |
| NavMarker | 81 | 63 | 31 | 6 | 1 | 4 | 39 |
| WorldPerspectivePuzzle | 81 | 68 | 39 | 18 | 1 | 1 | 22 |
| FactionMemberProp | 77 | 53 | 53 | 3 | 0 | 1 | 20 |
| KeyFramer | 76 | 60 | 48 | 14 | 2 | 3 | 9 |
| CClientKeyframer | 72 | 59 | 43 | 14 | 3 | 3 | 9 |
| CWorldUICollectible | 68 | 55 | 44 | 6 | 0 | 0 | 18 |
| Prop | 68 | 50 | 43 | 3 | 2 | 2 | 18 |
| WorldUIRegionPoint | 63 | 43 | 34 | 9 | 3 | 2 | 15 |
| InventoryModelProjectile | 55 | 44 | 35 | 3 | 0 | 0 | 17 |
| AnimatedCameraAnchor | 53 | 42 | 33 | 3 | 0 | 0 | 17 |
| SpecialFXSeq | 53 | 33 | 27 | 3 | 1 | 3 | 19 |
| CClientModelBase | 52 | 41 | 33 | 3 | 0 | 0 | 16 |
| WorldUIFactionHierarchy | 52 | 21 | 31 | 0 | 3 | 2 | 16 |
| Camera | 51 | 36 | 26 | 6 | 0 | 3 | 16 |
| WorldFocusPuzzle | 51 | 37 | 20 | 16 | 4 | 4 | 7 |
| FireProp | 47 | 32 | 23 | 16 | 1 | 2 | 5 |
| InventoryItem | 45 | 32 | 16 | 1 | 0 | 6 | 22 |
| AISpawnCloset | 44 | 17 | 24 | 6 | 3 | 4 | 7 |
| DynamicObjectGroup | 43 | 22 | 29 | 1 | 3 | 3 | 7 |
| PortraitLocation | 41 | 29 | 30 | 0 | 0 | 1 | 10 |
| QuestTrigger | 41 | 25 | 33 | 0 | 1 | 0 | 7 |
| SeeingStone | 40 | 28 | 19 | 7 | 0 | 3 | 11 |
| BaseClass | 39 | 32 | 20 | 9 | 0 | 4 | 6 |
| AINodeFixedArcher | 38 | 24 | 16 | 16 | 0 | 1 | 5 |
| SpiderHabitatMarker | 38 | 26 | 7 | 13 | 0 | 2 | 16 |
| CClientCinematicEffectSeq | 37 | 25 | 20 | 3 | 1 | 1 | 12 |
| AvianMarker | 35 | 19 | 7 | 11 | 1 | 0 | 16 |
| CClientCinematicCamera | 35 | 25 | 5 | 6 | 3 | 2 | 19 |
| PerspectivePuzzleMgr | 35 | 31 | 10 | 20 | 1 | 2 | 2 |
| WorldUIZoneMap | 34 | 32 | 9 | 14 | 0 | 2 | 9 |
| AISpawnerAmbientBase | 33 | 19 | 14 | 0 | 1 | 5 | 13 |
| AINodeUsableAbstract | 31 | 10 | 21 | 1 | 0 | 0 | 9 |
| DynamicObjectGroupBrush | 29 | 14 | 21 | 3 | 0 | 1 | 4 |
| LookAtTrigger | 29 | 14 | 14 | 3 | 1 | 4 | 7 |
| CharacterSeverModel | 28 | 20 | 26 | 0 | 0 | 0 | 2 |
| CClientCinematicModel | 27 | 20 | 15 | 7 | 1 | 2 | 2 |
| TriggerSpatialBase | 27 | 8 | 14 | 0 | 3 | 3 | 7 |
| BaseLayerClass | 26 | 25 | 17 | 0 | 0 | 0 | 9 |
| BrushBase | 26 | 25 | 17 | 0 | 0 | 0 | 9 |
| PhysicsTestRay | 25 | 9 | 11 | 1 | 2 | 2 | 9 |
| UISceneCamera | 25 | 18 | 14 | 0 | 1 | 1 | 9 |
| InventoryItemUISpawner | 24 | 12 | 10 | 2 | 0 | 5 | 7 |
| StreamingStamp | 24 | 20 | 8 | 7 | 1 | 2 | 6 |
| CombatAura | 23 | 11 | 12 | 0 | 2 | 4 | 5 |
| WorldUIFortPiece | 23 | 8 | 10 | 0 | 0 | 0 | 13 |
| WorldUIInteractable | 23 | 15 | 10 | 7 | 0 | 1 | 5 |
| AINodeRangedAttack | 22 | 7 | 13 | 4 | 0 | 1 | 4 |
| AISpawnVolume | 22 | 18 | 2 | 9 | 0 | 0 | 11 |
| CombatTrapWorld | 22 | 10 | 10 | 0 | 3 | 4 | 5 |
| WorldPuzzleDoor | 22 | 11 | 18 | 0 | 1 | 0 | 3 |
| AINodeAnimatedAttack | 21 | 7 | 13 | 3 | 0 | 1 | 4 |
| CinemaPlayer | 21 | 12 | 14 | 0 | 4 | 3 | 0 |
| Sound | 21 | 15 | 4 | 1 | 0 | 1 | 15 |
| DynamicOffMeshLink | 20 | 9 | 12 | 0 | 0 | 1 | 7 |
| FireVolume | 20 | 12 | 15 | 0 | 0 | 2 | 3 |
| AINodeAbstract | 19 | 18 | 2 | 7 | 0 | 0 | 10 |
| CombatProjectileEmitter | 19 | 8 | 12 | 6 | 0 | 0 | 1 |
| AINodeAttract | 18 | 4 | 8 | 1 | 2 | 4 | 3 |
| AINodeRoute | 18 | 7 | 8 | 1 | 3 | 4 | 2 |
| ConstraintLimitedHinge | 18 | 18 | 0 | 12 | 0 | 0 | 6 |
| ConstraintPrismatic | 18 | 18 | 0 | 0 | 0 | 0 | 18 |
| ConstraintRagdoll | 18 | 18 | 0 | 0 | 0 | 0 | 18 |
| InventoryModel | 18 | 10 | 14 | 0 | 0 | 0 | 4 |
| WorldUIStore | 18 | 5 | 16 | 0 | 0 | 0 | 2 |
| CComplexAnimVisualization | 17 | 10 | 10 | 1 | 0 | 0 | 6 |
| SpecialFX | 17 | 10 | 8 | 0 | 1 | 0 | 8 |
| WindDamper | 17 | 16 | 2 | 15 | 0 | 0 | 0 |
| AtmosphereSpatialBlend | 16 | 8 | 16 | 0 | 0 | 0 | 0 |
| WorldUIFort | 16 | 9 | 10 | 0 | 0 | 0 | 6 |
| CinematicMaterialController | 15 | 14 | 3 | 0 | 2 | 4 | 6 |
| ConstraintWheel | 15 | 15 | 0 | 0 | 0 | 0 | 15 |
| ScenarioOverrideVolume | 15 | 9 | 5 | 0 | 1 | 2 | 7 |
| SnowVolume | 15 | 14 | 3 | 3 | 0 | 0 | 9 |
| AINodeDetour | 14 | 5 | 9 | 2 | 0 | 1 | 2 |
| AINodeSmartObject | 14 | 5 | 12 | 1 | 0 | 0 | 1 |
| CClientCinematicSound | 14 | 13 | 2 | 6 | 0 | 1 | 5 |
| CWorldUIGarrison | 14 | 6 | 10 | 0 | 0 | 0 | 4 |
| ConstraintBase | 14 | 6 | 12 | 0 | 1 | 0 | 1 |
| AINodeGather | 13 | 4 | 9 | 2 | 0 | 1 | 1 |
| AtmosphereLinear | 13 | 5 | 13 | 0 | 0 | 0 | 0 |
| CWorldUIProductDisplay | 13 | 6 | 6 | 0 | 0 | 1 | 6 |
| CharacterProp | 13 | 3 | 7 | 2 | 0 | 1 | 3 |
| LightBase | 13 | 10 | 2 | 2 | 0 | 0 | 9 |
| WorldUIMapPointOfInterest | 13 | 11 | 8 | 0 | 0 | 0 | 5 |
| AINodeAttackFixedTarget | 12 | 4 | 7 | 1 | 1 | 2 | 1 |
| ConstraintHinge | 12 | 12 | 0 | 6 | 0 | 0 | 6 |
| ScriptRelay | 12 | 11 | 2 | 3 | 1 | 2 | 4 |
| ScriptTimer | 12 | 9 | 2 | 0 | 0 | 7 | 3 |
| SpiderRegionMarker | 12 | 12 | 0 | 8 | 0 | 0 | 4 |
| SpiderSpawnMarker | 12 | 11 | 0 | 11 | 0 | 0 | 1 |
| AINodeElevateTransientAlarm | 11 | 3 | 8 | 1 | 0 | 1 | 1 |
| CombatExplosion | 11 | 2 | 11 | 0 | 0 | 0 | 0 |
| GameBase | 11 | 5 | 5 | 0 | 1 | 0 | 5 |
| GameModeChangeTrigger | 11 | 10 | 8 | 0 | 0 | 0 | 3 |
| WorldNote | 11 | 6 | 5 | 4 | 0 | 0 | 2 |
| CParameterVisualization | 10 | 6 | 9 | 0 | 0 | 0 | 1 |
| LightController | 10 | 3 | 5 | 3 | 0 | 2 | 0 |
| ScaleAlpha | 10 | 6 | 5 | 4 | 0 | 0 | 1 |
| AINodeGoto | 9 | 2 | 5 | 1 | 0 | 1 | 2 |
| AISpawnerAmbientGangMember | 9 | 2 | 5 | 0 | 0 | 1 | 3 |
| CClientCinematicEditorBase | 9 | 8 | 1 | 0 | 1 | 0 | 7 |
| CWorldUIStash | 9 | 4 | 8 | 0 | 0 | 0 | 1 |
| FrontEndWorldManager | 9 | 8 | 3 | 0 | 2 | 1 | 3 |
| MapCanvas | 9 | 8 | 1 | 0 | 0 | 0 | 8 |
| ResurrectionPoint | 9 | 4 | 5 | 0 | 1 | 1 | 2 |
| WeatherFXController | 9 | 5 | 8 | 0 | 0 | 0 | 1 |
| WorldUIMapZoneInfoNode | 9 | 9 | 4 | 0 | 0 | 1 | 4 |
| AINodePatrol | 8 | 6 | 2 | 2 | 0 | 1 | 3 |
| AINodeSet | 8 | 3 | 5 | 0 | 0 | 0 | 3 |
| AISpawnerAmbientSimEvent | 8 | 3 | 5 | 0 | 0 | 0 | 3 |
| FactionSimEventGauntlet | 8 | 5 | 7 | 0 | 0 | 0 | 1 |
| MobController | 8 | 4 | 4 | 0 | 2 | 2 | 0 |
| PerspectivePuzzle | 8 | 5 | 7 | 0 | 0 | 0 | 1 |
| WeatherCameraFXController | 8 | 8 | 4 | 3 | 0 | 1 | 0 |
| AINodeConfinement | 7 | 1 | 5 | 1 | 0 | 0 | 1 |
| AINodeFlee | 7 | 3 | 4 | 1 | 0 | 1 | 1 |
| AINodeMenacePlace | 7 | 2 | 4 | 1 | 0 | 1 | 1 |
| AISpawnerAmbientBodyGuard | 7 | 2 | 4 | 0 | 0 | 1 | 2 |
| AISpawnerVignetteSet | 7 | 4 | 4 | 0 | 0 | 1 | 2 |
| AnimatedCameraRig | 7 | 4 | 4 | 0 | 0 | 0 | 3 |
| AtmosphereVolume | 7 | 4 | 5 | 0 | 1 | 1 | 0 |
| CShaderTreeEditGeometry | 7 | 10 | 6 | 0 | 0 | 1 | 0 |
| CombatCompanionModelInstance | 7 | 3 | 7 | 0 | 0 | 0 | 0 |
| CombatTrapPlacement | 7 | 2 | 7 | 0 | 0 | 0 | 0 |
| ConstraintStiffSpring | 7 | 7 | 0 | 7 | 0 | 0 | 0 |
| DOGTagOverrideVolume | 7 | 4 | 4 | 0 | 2 | 1 | 0 |
| Group | 7 | 4 | 2 | 0 | 3 | 1 | 1 |
| MapMarker | 7 | 3 | 7 | 0 | 0 | 0 | 0 |
| VolumeController | 7 | 6 | 3 | 0 | 1 | 0 | 3 |
| WeatherAtmosphereController | 7 | 3 | 5 | 0 | 1 | 1 | 0 |
| WorldUIInteractionPoint | 7 | 2 | 6 | 0 | 0 | 0 | 1 |
| CGridVisualization | 6 | 6 | 1 | 1 | 0 | 0 | 4 |
| ConstraintPoint | 6 | 6 | 0 | 0 | 0 | 0 | 6 |
| SpiderNoSpawnMarker | 6 | 6 | 0 | 3 | 0 | 0 | 3 |
| UIEffectPreviewer | 6 | 2 | 6 | 0 | 0 | 0 | 0 |
| WeatherAreaFXController | 6 | 6 | 3 | 0 | 0 | 1 | 2 |
| WorldModel | 6 | 1 | 4 | 0 | 1 | 1 | 0 |
| AIStimulusEmitterPersistent | 5 | 1 | 4 | 0 | 0 | 0 | 1 |
| CinematicDemoUI | 5 | 2 | 2 | 0 | 0 | 2 | 1 |
| CinematicFireStream | 5 | 2 | 2 | 0 | 2 | 1 | 0 |
| CinematicVertexAnim | 5 | 1 | 3 | 0 | 0 | 1 | 1 |
| ClutterObject | 5 | 5 | 2 | 0 | 0 | 2 | 1 |
| DisableAIDetectionVolume | 5 | 4 | 2 | 0 | 0 | 0 | 3 |
| EventCounter | 5 | 1 | 0 | 0 | 0 | 1 | 4 |
| QuestRelay | 5 | 1 | 5 | 0 | 0 | 0 | 0 |
| RemoteScript | 5 | 3 | 3 | 0 | 0 | 1 | 1 |
| StreamingStampController | 5 | 1 | 5 | 0 | 0 | 0 | 0 |
| TeleportPoint | 5 | 1 | 4 | 0 | 0 | 0 | 1 |
| WeatherLightBaseController | 5 | 2 | 3 | 0 | 1 | 1 | 0 |
| WorldCameraController | 5 | 2 | 3 | 0 | 0 | 0 | 2 |
| WorldMapNavMarker | 5 | 2 | 5 | 0 | 0 | 0 | 0 |
| AISpawnerAmbientGangSimEvent | 4 | 2 | 1 | 0 | 0 | 1 | 2 |
| AISpawnerAmbientNemesis | 4 | 3 | 1 | 0 | 0 | 2 | 1 |
| AISpawnerAmbientQuestJob | 4 | 1 | 2 | 0 | 0 | 0 | 2 |
| CClientCinematicCrowd | 4 | 1 | 2 | 0 | 0 | 1 | 1 |
| CharacterRangedHitBox | 4 | 1 | 4 | 0 | 0 | 0 | 0 |
| CombatListener | 4 | 1 | 2 | 0 | 1 | 1 | 0 |
| DynamicObjectGroupPlacement | 4 | 4 | 3 | 0 | 0 | 0 | 1 |
| PhysicsImpulseDirectional | 4 | 1 | 2 | 0 | 1 | 1 | 0 |
| PhysicsTestCollect | 4 | 2 | 0 | 1 | 0 | 0 | 3 |
| AINodeAnimate | 3 | 1 | 0 | 0 | 0 | 1 | 2 |
| AlarmAreaListener | 3 | 2 | 3 | 0 | 0 | 0 | 0 |
| AvianOrbitMarker | 3 | 3 | 0 | 0 | 0 | 0 | 3 |
| CClientCinematicSpotLight | 3 | 3 | 1 | 2 | 0 | 0 | 0 |
| CombatTeleportPoint | 3 | 3 | 1 | 0 | 0 | 0 | 2 |
| HostEffectPreviewer | 3 | 4 | 1 | 0 | 0 | 0 | 2 |
| InventoryShield | 3 | 3 | 0 | 1 | 0 | 0 | 2 |
| MapPath | 3 | 2 | 1 | 0 | 0 | 0 | 2 |
| ObjectRemover | 3 | 3 | 1 | 0 | 0 | 2 | 0 |
| ShadowVolume | 3 | 2 | 2 | 0 | 0 | 0 | 1 |
| StartupCommand | 3 | 2 | 2 | 0 | 0 | 0 | 1 |
| WorldInitializer | 3 | 3 | 2 | 0 | 0 | 0 | 1 |
| WorldUICameraPoint | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| AINodeSearch | 2 | 2 | 0 | 0 | 0 | 1 | 1 |
| AIRegion | 2 | 2 | 1 | 0 | 0 | 0 | 1 |
| AISpawnerAmbientHijack | 2 | 2 | 0 | 1 | 0 | 0 | 1 |
| AISpawnerAmbientQuestJobNormal | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| AISpawnerAmbientRow | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| AreaListener | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| AtmosphereController | 2 | 1 | 0 | 0 | 0 | 1 | 1 |
| CShaderTreeEditGlobalOptions | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| DebugScript | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| DecalLightDirectional | 2 | 1 | 2 | 0 | 0 | 0 | 0 |
| LightCube | 2 | 1 | 2 | 0 | 0 | 0 | 0 |
| LightDirectional | 2 | 1 | 2 | 0 | 0 | 0 | 0 |
| LightPoint | 2 | 1 | 2 | 0 | 0 | 0 | 0 |
| LightSpot | 2 | 1 | 2 | 0 | 0 | 0 | 0 |
| Movie | 2 | 2 | 1 | 0 | 0 | 0 | 1 |
| ScriptObject | 2 | 2 | 0 | 0 | 0 | 0 | 2 |
| VegetationPlacementOverridable | 2 | 1 | 1 | 0 | 0 | 0 | 1 |
| WorldCameraInfluencePoint | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| WorldModelBase | 2 | 1 | 0 | 0 | 0 | 2 | 0 |
| WorldUICursorVolume | 2 | 2 | 1 | 0 | 0 | 0 | 1 |
| AINavMeshObstacle | 1 | 1 | 0 | 0 | 0 | 0 | 1 |
| AINodeRetreat | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| AINodeSpawnCloset | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| AISpawnerAmbientLocation | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| AISpawnerAmbientNormal | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| AISpawnerAmbientQuestPreset | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| AISpawnerAmbientSocial | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| CCinematicDefinition | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| CClientCinematicDirLight | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| CClientCinematicEffect | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| CClientCinematicPointLight | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| DEBUG_SimpleSpawner | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| EffectPreviewer | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| FireStreamEffectPreviewer | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| GameStartPoint | 1 | 1 | 0 | 0 | 0 | 0 | 1 |
| LightDirectionalShadow | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| LightStaticOctree | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| LightStaticVolume | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| OutdoorShadowComponent | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| ParticleSurface | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| TriggerSpatialShape | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| WorldActiveTag | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| WorldCamera | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| WorldCameraFocusPoint | 1 | 1 | 1 | 0 | 0 | 0 | 0 |

Named members whose type their uses give (82):

- AINodeBattle.m_nSetupRecord +0x578: void* m_pSetupRecord
- AINodeBattle.m_nPresentationBannerTextRecord +0x5A0: void* m_pPresentationBannerTextRecord
- AINodeSet.m_nSmartObjectOverride +0x140: void* m_pSmartObjectOverride
- AINodeSet.m_nAutoNodeTag +0x150: void* m_pAutoNodeTag
- AISpawnCloset.m_nOpenAnimation +0x1B8: void* m_pOpenAnimation
- AISpawnCloset.m_nCloseAnimation +0x1C0: void* m_pCloseAnimation
- AISpawnCloset.m_nFortAssaultSide +0x1F8: void* m_pFortAssaultSide
- AISpawnCloset.m_nFortAssaultTag +0x200: void* m_pFortAssaultTag
- AISpawnerAmbientBase.m_nArea +0x158: void* m_pArea
- AISpawnerAmbientBase.m_nPredicate +0x168: void* m_pPredicate
- AISpawnerAmbientBase.m_nAutoNodeTag +0x170: void* m_pAutoNodeTag
- AISpawnerAmbientBase.m_nFortAssaultSide +0x178: void* m_pFortAssaultSide
- AISpawnerAmbientBase.m_nFortAssaultStage +0x180: void* m_pFortAssaultStage
- AISpawnerAmbientBase.m_nFortAssaultTag +0x188: void* m_pFortAssaultTag
- AISpawnerAmbientBase.m_nFortAssaultStageList +0x190: void* m_pFortAssaultStageList
- AISpawnerAmbientBase.m_nGruntInventoryTransform +0x198: void* m_pGruntInventoryTransform
- AISpawnerAmbientGangMember.m_nAIType +0x1F8: void* m_pAIType
- AISpawnerAmbientGangSimEvent.m_nAIType +0x1C0: void* m_pAIType
- AISpawnerAmbientLocation.m_nLocation +0x1C0: void* m_pLocation
- AISpawnerAmbientNemesis.m_nFaction +0x1D8: void* m_pFaction
- AISpawnerAmbientNormal.m_nAIType +0x1C0: void* m_pAIType
- AISpawnerAmbientQuestJob.m_nJob +0x1C0: void* m_pJob
- AISpawnerAmbientQuestJob.m_nQuestJobGroup +0x1C8: void* m_pQuestJobGroup
- AISpawnerAmbientQuestJobNormal.m_nJob +0x1C0: void* m_pJob
- AISpawnerAmbientQuestJobNormal.m_nAIType +0x1C8: void* m_pAIType
- AISpawnerAmbientQuestPreset.m_nQuestPresetMember +0x1C0: void* m_pQuestPresetMember
- AISpawnerAmbientRow.m_nRequiredRow +0x1C0: void* m_pRequiredRow
- AISpawnerAmbientRow.m_nRequirePlayerFollower +0x1C8: void* m_pRequirePlayerFollower
- AISpawnerAmbientSet.m_nAreaRecord +0x168: void* m_pAreaRecord
- AISpawnerAmbientSet.m_nSpawnPredicate +0x178: void* m_pSpawnPredicate
- AISpawnerAmbientSet.m_nRemovalRecord +0x188: void* m_pRemovalRecord
- AISpawnerAmbientSet.m_nScenarioSetup +0x1B8: void* m_pScenarioSetup
- AISpawnerAmbientSet.m_nScenarioCategory +0x1C0: void* m_pScenarioCategory
- AISpawnerAmbientSet.m_nHijackType +0x270: void* m_pHijackType
- AISpawnerAmbientSet.m_nAutoNodeTagRecord +0x2D8: void* m_pAutoNodeTagRecord
- AISpawnerAmbientSocial.m_nSpawnSocialExcludeTypes +0x1C0: void* m_pSpawnSocialExcludeTypes
- AISpawnerVignetteSet.m_nGatherParams +0x310: void* m_pGatherParams
- AlarmAreaListener.m_nAlarmAreaRecord +0x130: void* m_pAlarmAreaRecord
- CCharacter.m_nSpawnArea +0x26F0: void* m_pSpawnArea
- CCharacter.m_nSpawnAlarmArea +0x26F8: void* m_pSpawnAlarmArea
- CCharacter.m_nFaction +0x2708: void* m_pFaction
- CCharacter.m_nPersonality +0x2B28: void* m_pPersonality
- Camera.m_nTransitionOut +0x150: void* m_pTransitionOut
- CinemaPlayer.m_nLocator +0x1A0: void* m_pLocator
- CombatExplosion.m_nCombatSpecialAttack +0x170: void* m_pCombatSpecialAttack
- CombatProjectileEmitter.m_nDefaultItem +0x150: void* m_pDefaultItem
- CombatProp.m_nDefaultState +0x4F8: void* m_pDefaultState
- CombatTrapPlacement.m_nAlignment +0x128: void* m_pAlignment
- CombatTrapWorld.m_nAreaOverride +0x190: void* m_pAreaOverride
- DEBUG_SimpleSpawner.m_nAIType +0x1C0: void* m_pAIType
- DynamicObjectGroup.m_nScriptID +0x138: void* m_pScriptID
- DynamicObjectGroupBrush.m_nAlignment +0x1C8: void* m_pAlignment
- DynamicOffMeshLink.m_nMovementType +0x170: void* m_pMovementType
- InventoryItemUI.m_nOverrideNavMarker +0x960: void* m_pOverrideNavMarker
- InventoryItemUISpawner.m_nItem +0x178: void* m_pItem
- InventoryItemUISpawner.m_nAreaOverride +0x180: void* m_pAreaOverride
- MobController.m_nLocator +0x148: void* m_pLocator
- NavMarker.m_nTargetObject +0x1D0: void* m_pTargetObject
- NavMarker.m_nQuestRecord +0x208: void* m_pQuestRecord
- PhysicsTestRay.m_nIncludedCharacterTypeList +0x198: void* m_pIncludedCharacterTypeList
- PhysicsTestRay.m_nExcludedCharacterTypeList +0x1A0: void* m_pExcludedCharacterTypeList
- Quest.m_nQuestRecord +0x258: void* m_pQuestRecord
- Quest.m_nQuestOverride +0x260: void* m_pQuestOverride
- Quest.m_nAreaRecord +0x268: void* m_pAreaRecord
- Quest.m_nFailureReason +0x288: void* m_pFailureReason
- Quest.m_nDistanceFailureReason +0x290: void* m_pDistanceFailureReason
- Quest.m_nPlayerDeathFailureReason +0x298: void* m_pPlayerDeathFailureReason
- Quest.m_nNavMarkerTarget +0x468: void* m_pNavMarkerTarget
- RemoteScript.m_nActivationRecord +0x130: void* m_pActivationRecord
- ResurrectionPoint.m_nGlobalVarPredicate +0x148: void* m_pGlobalVarPredicate
- ScriptTimer.m_nIntervalMax +0x134: uint32 m_nIntervalMax
- ScriptTimer.m_nTickLength +0x140: uint32 m_nTickLength
- SpecialFX.m_nTarget +0x160: void* m_pTarget
- TriggerSpatialBase.m_nIncludedCharacterTypeList +0x1C0: void* m_pIncludedCharacterTypeList
- TriggerSpatialBase.m_nExcludedCharacterTypeList +0x1C8: void* m_pExcludedCharacterTypeList
- WeatherAtmosphereController.m_nForecast +0x140: void* m_pForecast
- WorldActiveTag.m_nTagRecord +0x120: void* m_pTagRecord
- WorldNote.m_nTargetObject +0x140: void* m_pTargetObject
- WorldPuzzleDoor.m_nConfig +0x190: void* m_pConfig
- WorldUIInteractionPoint.m_nIncludedReplayType +0x1F8: void* m_pIncludedReplayType
- WorldUIInteractionPoint.m_nExcludedReplayType +0x200: void* m_pExcludedReplayType
- WorldUIRegionPoint.m_nRegion +0x188: void* m_pRegion

## What the pointers point to (11374 fields of 1129 kinds of object)

What the classes' functions, and all they call, do with what a pointer of a class leads to (roadmap 3.14, sdkgen/pointed.py), alike on every build. `pointers.json` lists it all, with every use.

Pointers to an object of a ClassDef class (138):

- AINodePatrol.m_pUnk02D0 +0x2D0: AINodePatrol*
- AINodeSmartObject.m_pUnk02A8 +0x2A8: NavMarker*
- AINodeUsableAbstract.m_pUnk0198 +0x198: NPC*
- AINodeUsableAbstract.m_pUnk01C0 +0x1C0: NPC*
- AINodeUsableAbstract.m_pUnk01E8 +0x1E8: NPC*
- AISpawnCloset.m_pUnk0190 +0x190: Prop*
- AISpawnerAmbientSimEvent.m_pUnk01E0 +0x1E0: Quest*
- AnimatedCameraAnchor.m_pUnk0180 +0x180: BaseClass*
- AvianObject.m_pUnk0190 +0x190: BaseClass*
- CAnimatedExtra.m_pUnk0140 +0x140: BaseClass*
- CAnimatedExtra.m_pUnk01D0 +0x1D0: BaseClass*
- CBehaviorVisualization.m_pUnk0590 +0x590: BaseClass*
- CBehaviorVisualization.m_pUnk6FE0 +0x6FE0: BaseClass*
- CBehaviorVisualization.m_pUnkF590 +0xF590: BaseClass*
- CCharacter.m_pMount +0x2578: CCharacter*
- CCharacter.m_pRider +0x25A0: CCharacter*
- CCharacter.m_pUnk05A0 +0x5A0: CCharacter*
- CCharacter.m_pUnk1B00 +0x1B00: BaseClass*
- CCharacter.m_pUnk1E70 +0x1E70: CCharacter*
- CCharacter.m_pUnk20B0 +0x20B0: Quest*
- CCharacter.m_pUnk2288 +0x2288: InventoryItem*
- CCharacter.m_pUnk24E8 +0x24E8: BaseClass*
- CCharacter.m_pUnk2680 +0x2680: CPlayerObj*
- CCharacter.m_pUnk26D0 +0x26D0: of a class below BaseClass
- CCharacter.m_pUnk2740 +0x2740: CCharacter*
- CCharacter.m_pUnk29D0 +0x29D0: BaseClass*
- CCharacterVisualization.m_pUnk01C8 +0x1C8: BaseClass*
- CClientCinematicEffectSeq.m_pUnk0198 +0x198: BaseClass*
- CClientCinematicEffectSeq.m_pUnk01C0 +0x1C0: BaseClass*
- CClientKeyframer.m_pUnk0138 +0x138: BaseClass*
- CClientKeyframer.m_pUnk0298 +0x298: BaseClass*
- CClientModelBase.m_pUnk0148 +0x148: BaseClass*
- CGlyphItemModel.m_pUnk0178 +0x178: BaseClass*
- CGlyphItemModel.m_pUnk01A0 +0x1A0: BaseClass*
- CGlyphItemModel.m_pUnk0280 +0x280: BaseClass*
- CGlyphItemModel.m_pUnk02A8 +0x2A8: BaseClass*
- CGlyphItemModel.m_pUnk0398 +0x398: BaseClass*
- CGlyphItemModel.m_pUnk05B0 +0x5B0: BaseClass*
- CPlayerObj.m_pUnk2CB0 +0x2CB0: CCharacter*
- CPlayerObj.m_pUnk3318 +0x3318: CPlayerObj*
- CPlayerObj.m_pUnk39F8 +0x39F8: CCharacter*
- CPlayerObj.m_pUnk3A48 +0x3A48: CPlayerObj*
- CPlayerObj.m_pUnk3B48 +0x3B48: BaseClass*
- CPlayerObj.m_pUnk3F58 +0x3F58: CPlayerObj*
- CWorldUICharacter.m_pUnk0668 +0x668: CWorldUICharacter*
- CWorldUICharacter.m_pUnk0690 +0x690: CWorldUICharacter*
- CWorldUICharacter.m_pUnk0810 +0x810: BaseClass*
- CWorldUICharacter.m_pUnk0A68 +0xA68: CCharacter*
- CWorldUICharacter.m_pUnk0A90 +0xA90: CWorldUICharacter*
- CWorldUICollectible.m_pUnk0280 +0x280: BaseClass*
- Camera.m_pUnk01C8 +0x1C8: BaseClass*
- Camera.m_pUnk01F0 +0x1F0: BaseClass*
- CharacterProp.m_pUnk03F8 +0x3F8: BaseClass*
- CharacterSeverModel.m_pUnk0168 +0x168: CCharacter*
- CombatProjectile.m_pUnk0210 +0x210: of a class below BaseClass
- CombatProjectile.m_pUnk0298 +0x298: BaseClass*
- CombatProjectile.m_pUnk02C0 +0x2C0: CombatProp*
- CombatProjectileEmitter.m_pUnk0180 +0x180: BaseClass*
- CombatProp.m_pUnk01B0 +0x1B0: BaseClass*
- ConstraintBase.m_pUnk0150 +0x150: BaseClass*
- ConstraintBase.m_pUnk0178 +0x178: BaseClass*
- DynamicObjectGroup.m_pUnk01C8 +0x1C8: DynamicObjectGroup*
- DynamicObjectGroup.m_pUnk01F0 +0x1F0: QuestTrigger*
- DynamicOffMeshLink.m_pUnk0140 +0x140: DynamicOffMeshLink*
- DynamicOffMeshLink.m_pUnk0168 +0x168: DynamicOffMeshLink*
- FactionMemberProp.m_pUnk0188 +0x188: BaseClass*
- FireProp.m_pUnk0158 +0x158: VegetationPlacementOverridable*
- FireProp.m_pUnk01B8 +0x1B8: BaseClass*
- InventoryItemUI.m_pUnk0198 +0x198: BaseClass*
- InventoryItemUI.m_pUnk03E8 +0x3E8: BaseClass*
- InventoryItemUI.m_pUnk0410 +0x410: BaseClass*
- InventoryItemUI.m_pUnk0550 +0x550: BaseClass*
- InventoryItemUI.m_pUnk0940 +0x940: of a class below BaseClass
- InventoryModel.m_pUnk0150 +0x150: BaseClass*
- InventoryModelProjectile.m_pUnk0180 +0x180: BaseClass*
- KeyFramer.m_pUnk0138 +0x138: BaseClass*
- KeyFramer.m_pUnk02C0 +0x2C0: BaseClass*
- LightController.m_pUnk0140 +0x140: LightBase*
- LookAtTrigger.m_pUnk0148 +0x148: BaseClass*
- LookAtTrigger.m_pUnk0170 +0x170: BaseClass*
- MapMarker.m_pUnk0148 +0x148: NavMarker*
- NPC.m_pUnk2CA8 +0x2CA8: BaseClass*
- NavMarker.m_pTargetObject +0x1D0: BaseClass*
- NavMarker.m_pUnk01A8 +0x1A8: BaseClass*
- PhysicsTestRay.m_pUnk0140 +0x140: BaseClass*
- PortraitLocation.m_pUnk0338 +0x338: CWorldUICharacter*
- Prop.m_pUnk01D0 +0x1D0: BaseClass*
- Quest.m_pNavMarkerTarget +0x468: BaseClass*
- Quest.m_pUnk0180 +0x180: QuestTrigger*
- QuestRelay.m_pUnk0140 +0x140: Quest*
- QuestTrigger.m_pUnk0138 +0x138: QuestTrigger*
- QuestTrigger.m_pUnk0168 +0x168: Quest*
- QuestTrigger.m_pUnk01E8 +0x1E8: CombatProp*
- QuestTrigger.m_pUnk0210 +0x210: DynamicObjectGroup*
- ResurrectionTower.m_pUnk01D8 +0x1D8: BaseClass*
- ResurrectionTower.m_pUnk0200 +0x200: BaseClass*
- ResurrectionTower.m_pUnk02E0 +0x2E0: BaseClass*
- ResurrectionTower.m_pUnk0308 +0x308: BaseClass*
- ResurrectionTower.m_pUnk03E8 +0x3E8: BaseClass*
- ResurrectionTower.m_pUnk0410 +0x410: BaseClass*
- ScaleAlpha.m_pUnk0140 +0x140: BaseClass*
- SeeingStone.m_pUnk0140 +0x140: SeeingStone*
- SpecialFX.m_pTarget +0x160: BaseClass*
- SpecialFXSeq.m_pUnk0190 +0x190: BaseClass*
- SpecialFXSeq.m_pUnk01B8 +0x1B8: BaseClass*
- SpecialFXSeq.m_pUnk0270 +0x270: BaseClass*
- SpiderObject.m_pUnk0598 +0x598: BaseClass*
- SpiderObject.m_pUnk0930 +0x930: NPC*
- StreamingStampController.m_pUnk0140 +0x140: StreamingStamp*
- TravelPoint.m_pUnk0218 +0x218: BaseClass*
- TriggerSpatialBase.m_pUnk0198 +0x198: BaseClass*
- UIEffectPreviewer.m_pUnk0150 +0x150: BaseClass*
- WeatherFXController.m_pUnk0150 +0x150: BaseClass*
- WorldCameraFocusPoint.m_pUnk0120 +0x120: WorldCamera*
- WorldCameraInfluencePoint.m_pUnk0120 +0x120: WorldCameraController*
- WorldCameraInfluencePoint.m_pUnk0128 +0x128: WorldCamera*
- WorldFocusPuzzle.m_pUnk0140 +0x140: WorldFocusPuzzle*
- WorldFocusPuzzle.m_pUnk01B8 +0x1B8: QuestTrigger*
- WorldMap.m_pUnk0278 +0x278: BaseClass*
- WorldMap.m_pUnk02A0 +0x2A0: BaseClass*
- WorldMap.m_pUnk0380 +0x380: BaseClass*
- WorldMap.m_pUnk03A8 +0x3A8: BaseClass*
- WorldMap.m_pUnk0458 +0x458: BaseClass*
- WorldMap.m_pUnk0498 +0x498: CWorldUICharacter*
- WorldMap.m_pUnk04F0 +0x4F0: WorldUIInteractable*
- WorldMap.m_pUnk0580 +0x580: BaseClass*
- WorldMap.m_pUnk05F8 +0x5F8: of a class below BaseClass
- WorldMap.m_pUnk0620 +0x620: of a class below BaseClass
- WorldNote.m_pTargetObject +0x140: BaseClass*
- WorldPerspectivePuzzle.m_pUnk0138 +0x138: WorldPerspectivePuzzle*
- WorldPerspectivePuzzle.m_pUnk01B8 +0x1B8: BaseClass*
- WorldPuzzleDoor.m_pUnk0150 +0x150: WorldPuzzleDoor*
- WorldPuzzleDoor.m_pUnk01B8 +0x1B8: BaseClass*
- WorldUIInteractable.m_pUnk0178 +0x178: WorldUIFactionHierarchy*
- WorldUIMenuManager.m_pUnk0368 +0x368: CWorldUICollectible*
- WorldUIMenuManager.m_pUnk03D0 +0x3D0: BaseClass*
- WorldUIRegionPoint.m_pUnk01F0 +0x1F0: BaseClass*
- WorldUIRegionPoint.m_pUnk0218 +0x218: BaseClass*

Fields of a class named by accessors that reach them through such a pointer (1):

- Quest.m_nClearSimEventOnCleanup +0x491: m_bClearSimEventOnCleanup, by lua:QuestRelay.SetClearSimEventOnCleanup

Views several members share (63, in `include/sow/views/`):

| View | Fields | Members |
| --- | --- | --- |
| AINodeBattleUnk0268View | 2 | AINodeAnimatedAttack::m_refUnk02C8, AINodeAnimatedAttack::m_refUnk02F8, AINodeAnimatedAttack::m_refUnk0328, AINodeAttackFixedTarget::m_refUnk02C8, AINodeAttract::m_refUnk02C0, AINodeBattle::m_refUnk0248, AINodeBattle::m_refUnk0278, AINodeConfinement::m_refUnk0180, AINodeDetour::m_refUnk02C0, AINodeDetour::m_refUnk02F0, AINodeElevateTransientAlarm::m_refUnk02C0, AINodeElevateTransientAlarm::m_refUnk02F0, AINodeFixedArcher::m_refUnk02C0, AINodeFixedArcher::m_refUnk02F0, AINodeFixedArcher::m_refUnk0320, AINodeFlee::m_refUnk02C0, AINodeGather::m_refUnk0250, AINodeGather::m_refUnk0280, AINodeGoto::m_refUnk0248, AINodeMenacePlace::m_refUnk02C0, AINodeRangedAttack::m_refUnk02C8, AINodeRangedAttack::m_refUnk02F8, AINodeRangedAttack::m_refUnk0328 |
| AINodeBattleUnk0570View | 62 | AINodeBattle::m_pUnk0570, CombatProjectile::m_pUnk02F0, CombatProp::m_pUnk04E0, MapMarker::m_pUnk0120 |
| AINodeSmartObjectUnk0278View | 6 | AINodeRoute::m_aUnk0188[i], AINodeSmartObject::m_refUnk0258, NPC::Unk2CE8View::m_refUnk03E8 |
| AINodeUsableAbstractUnk0228View | 7 | AINodeRoute::m_aUnk01A0[i], AINodeUsableAbstract::m_refUnk0208, NPC::Unk2CE8View::m_refUnk0C90 |
| CCharacterUnk21B0View | 1 | AIStimulusEmitterPersistent::m_refUnk0120, CCharacter::m_refUnk2190, CCharacter::m_refUnk21B8, CCharacter::m_refUnk21E0, CCharacter::m_refUnk2208, CCharacter::m_refUnk2230, CCharacterCombatView::m_refUnk0218, CPlayerObj::m_refUnk2F28, CPlayerObj::m_refUnk2F50, CombatProjectile::Unk01B0View::m_refUnk0218, NPC::Unk2C70View::m_aUnk0010[i] |
| AnimatedCameraAnchorUnk0130View | 2 | AnimatedCameraAnchor::m_pUnk0130, AvianObject::m_pUnk0140, CAnimatedExtra::m_pUnk0180, CBehaviorVisualization::m_pUnkF540, CCharacterVisualization::m_pUnk0178, CClientModelBase::m_pUnk00F8, CGlyphItemModel::m_pUnk0348, CWorldUICharacter::m_pUnk07C0, CWorldUICollectible::m_pUnk0230, CombatProp::m_pUnk0160, FactionMemberProp::m_pUnk0138, InventoryItemUI::m_pUnk0148, InventoryModelProjectile::m_pUnk0130, Prop::m_pUnk0180, SpiderObject::m_pUnk0548, WorldPerspectivePuzzle::m_pUnk0168 |
| AnimatedCameraAnchorUnk0148View | 2 | AnimatedCameraAnchor::m_pUnk0148, AvianObject::m_pUnk0158, CAnimatedExtra::m_pUnk0198, CBehaviorVisualization::m_pUnkF558, CCharacterVisualization::m_pUnk0190, CClientModelBase::m_pUnk0110, CGlyphItemModel::m_pUnk0360, CWorldUICharacter::m_pUnk07D8, CWorldUICollectible::m_pUnk0248, CombatProp::m_pUnk0178, FactionMemberProp::m_pUnk0150, InventoryItemUI::m_pUnk0160, InventoryModelProjectile::m_pUnk0148, Prop::m_pUnk0198, SpiderObject::m_pUnk0560, WorldPerspectivePuzzle::m_pUnk0180 |
| AnimatedCameraAnchorUnk0150View | 4 | AnimatedCameraAnchor::m_pUnk0150, AvianObject::m_pUnk0160, CAnimatedExtra::m_pUnk01A0, CBehaviorVisualization::m_pUnkF560, CCharacterVisualization::m_pUnk0198, CClientModelBase::m_pUnk0118, CGlyphItemModel::m_pUnk0368, CWorldUICharacter::m_pUnk07E0, CWorldUICollectible::m_pUnk0250, CombatProp::m_pUnk0180, FactionMemberProp::m_pUnk0158, InventoryItemUI::m_pUnk0168, InventoryModelProjectile::m_pUnk0150, Prop::m_pUnk01A0, SpiderObject::m_pUnk0568, WorldPerspectivePuzzle::m_pUnk0188 |
| AnimatedCameraAnchorUnk01E8View | 26 | AnimatedCameraAnchor::m_pUnk01E8, AvianObject::m_pUnk01F8, CAnimatedExtra::m_pUnk0238, CBehaviorVisualization::m_pUnkF5F8, CCharacterVisualization::m_pUnk0230, CClientModelBase::m_pUnk01B0, CGlyphItemModel::m_pUnk0400, CWorldUICharacter::m_pUnk0878, CWorldUICollectible::m_pUnk02E8, CombatProp::m_pUnk0218, FactionMemberProp::m_pUnk01F0, InventoryItemUI::m_pUnk0200, InventoryModelProjectile::m_pUnk01E8, Prop::m_pUnk0238, SpiderObject::m_pUnk0600, WorldPerspectivePuzzle::m_pUnk0220 |
| AnimatedCameraAnchorUnk01F0View | 21 | AnimatedCameraAnchor::m_pUnk01F0, AvianObject::m_pUnk0200, CAnimatedExtra::m_pUnk0240, CBehaviorVisualization::m_pUnkF600, CCharacterVisualization::m_pUnk0238, CClientModelBase::m_pUnk01B8, CGlyphItemModel::m_pUnk0408, CWorldUICharacter::m_pUnk0880, CWorldUICollectible::m_pUnk02F0, CombatProp::m_pUnk0220, FactionMemberProp::m_pUnk01F8, InventoryItemUI::m_pUnk0208, InventoryModelProjectile::m_pUnk01F0, Prop::m_pUnk0240, SpiderObject::m_pUnk0608, WorldPerspectivePuzzle::m_pUnk0228 |
| AnimatedCameraAnchorUnk01F8View | 10 | AnimatedCameraAnchor::m_pUnk01F8, AvianObject::m_pUnk0208, CAnimatedExtra::m_pUnk0248, CBehaviorVisualization::m_pUnkF608, CCharacterVisualization::m_pUnk0240, CClientModelBase::m_pUnk01C0, CGlyphItemModel::m_pUnk0410, CWorldUICharacter::m_pUnk0888, CWorldUICollectible::m_pUnk02F8, CombatProp::m_pUnk0228, FactionMemberProp::m_pUnk0200, InventoryItemUI::m_pUnk0210, InventoryModelProjectile::m_pUnk01F8, Prop::m_pUnk0248, SpiderObject::m_pUnk0610, WorldPerspectivePuzzle::m_pUnk0230 |
| AnimatedCameraAnchorUnk0200View | 8 | AnimatedCameraAnchor::m_pUnk0200, AvianObject::m_pUnk0210, CAnimatedExtra::m_pUnk0250, CBehaviorVisualization::m_pUnkF610, CCharacterVisualization::m_pUnk0248, CClientModelBase::m_pUnk01C8, CGlyphItemModel::m_pUnk0418, CWorldUICharacter::m_pUnk0890, CWorldUICollectible::m_pUnk0300, CombatProp::m_pUnk0230, FactionMemberProp::m_pUnk0208, InventoryItemUI::m_pUnk0218, InventoryModelProjectile::m_pUnk0200, Prop::m_pUnk0250, SpiderObject::m_pUnk0618, WorldPerspectivePuzzle::m_pUnk0238 |
| AnimatedCameraAnchorUnk0208View | 1 | AnimatedCameraAnchor::m_pUnk0208, AvianObject::m_pUnk0218, CAnimatedExtra::m_pUnk0258, CBehaviorVisualization::m_pUnkF618, CCharacterVisualization::m_pUnk0250, CClientModelBase::m_pUnk01D0, CGlyphItemModel::m_pUnk0420, CWorldUICharacter::m_pUnk0898, CWorldUICollectible::m_pUnk0308, CombatProp::m_pUnk0238, FactionMemberProp::m_pUnk0210, InventoryItemUI::m_pUnk0220, InventoryModelProjectile::m_pUnk0208, Prop::m_pUnk0258, SpiderObject::m_pUnk0620, WorldPerspectivePuzzle::m_pUnk0240 |
| AnimatedCameraAnchorUnk0220View | 33 | AnimatedCameraAnchor::m_pUnk0220, AvianObject::m_pUnk0230, CAnimatedExtra::m_pUnk0270, CBehaviorVisualization::m_pUnkF630, CCharacterVisualization::m_pUnk0268, CClientModelBase::m_pUnk01E8, CGlyphItemModel::m_pUnk0438, CWorldUICharacter::m_pUnk08B0, CWorldUICollectible::m_pUnk0320, CombatProp::m_pUnk0250, FactionMemberProp::m_pUnk0228, InventoryItemUI::m_pUnk0238, InventoryModelProjectile::m_pUnk0220, Prop::m_pUnk0270, SpiderObject::m_pUnk0638, WorldPerspectivePuzzle::m_pUnk0258 |
| AnimatedCameraAnchorUnk0228View | 12 | AnimatedCameraAnchor::m_aUnk0228, AvianObject::m_aUnk0238, CAnimatedExtra::m_aUnk0278, CBehaviorVisualization::m_aUnkF638, CCharacterVisualization::m_aUnk0270, CClientModelBase::m_aUnk01F0, CGlyphItemModel::m_aUnk0440, CWorldUICharacter::m_aUnk08B8, CWorldUICollectible::m_aUnk0328, CombatProp::m_aUnk0258, FactionMemberProp::m_aUnk0230, InventoryItemUI::m_aUnk0240, InventoryModelProjectile::m_aUnk0228, Prop::m_aUnk0278, SpiderObject::m_aUnk0640, WorldPerspectivePuzzle::m_aUnk0260 |
| AnimatedCameraAnchorUnk02E0View | 21 | AnimatedCameraAnchor::m_pUnk02E0, AvianObject::m_pUnk02F0, CAnimatedExtra::m_pUnk0330, CBehaviorVisualization::m_pUnkF6F0, CCharacterVisualization::m_pUnk0328, CClientModelBase::m_pUnk02A8, CGlyphItemModel::m_pUnk04F8, CWorldUICharacter::m_pUnk0970, CWorldUICollectible::m_pUnk03E0, CombatProp::m_pUnk0310, FactionMemberProp::m_pUnk02E8, InventoryItemUI::m_pUnk02F8, InventoryModelProjectile::m_pUnk02E0, Prop::m_pUnk0330, SpiderObject::m_pUnk06F8, WorldPerspectivePuzzle::m_pUnk0318 |
| AnimatedCameraAnchorUnk02E8View | 32 | AnimatedCameraAnchor::m_pUnk02E8, AvianObject::m_pUnk02F8, CAnimatedExtra::m_pUnk0338, CBehaviorVisualization::m_pUnkF6F8, CCharacterVisualization::m_pUnk0330, CClientModelBase::m_pUnk02B0, CGlyphItemModel::m_pUnk0500, CWorldUICharacter::m_pUnk0978, CWorldUICollectible::m_pUnk03E8, CombatProp::m_pUnk0318, FactionMemberProp::m_pUnk02F0, InventoryItemUI::m_pUnk0300, InventoryModelProjectile::m_pUnk02E8, Prop::m_pUnk0338, SpiderObject::m_pUnk0700, WorldPerspectivePuzzle::m_pUnk0320 |
| AnimatedCameraAnchorUnk0360View | 5 | AnimatedCameraAnchor::m_pUnk0360, AvianObject::m_pUnk0370, CAnimatedExtra::m_pUnk03B0, CBehaviorVisualization::m_pUnkF770, CCharacterVisualization::m_pUnk03A8, CClientModelBase::m_pUnk0328, CGlyphItemModel::m_pUnk0578, CWorldUICharacter::m_pUnk09F0, CWorldUICollectible::m_pUnk0460, CombatProp::m_pUnk0390, FactionMemberProp::m_pUnk0368, InventoryItemUI::m_pUnk0378, InventoryModelProjectile::m_pUnk0360, Prop::m_pUnk03B0, SpiderObject::m_pUnk0778, WorldPerspectivePuzzle::m_pUnk0398 |
| AnimatedCameraAnchorUnk0368View | 1 | AnimatedCameraAnchor::m_pUnk0368, AvianObject::m_pUnk0378, CAnimatedExtra::m_pUnk03B8, CBehaviorVisualization::m_pUnkF778, CCharacterVisualization::m_pUnk03B0, CClientModelBase::m_pUnk0330, CGlyphItemModel::m_pUnk0580, CWorldUICharacter::m_pUnk09F8, CWorldUICollectible::m_pUnk0468, CombatProp::m_pUnk0398, FactionMemberProp::m_pUnk0370, InventoryItemUI::m_pUnk0380, InventoryModelProjectile::m_pUnk0368, Prop::m_pUnk03B8, SpiderObject::m_pUnk0780, WorldPerspectivePuzzle::m_pUnk03A0 |
| AtmosphereLinearUnk0160View | 7 | AtmosphereLinear::m_refUnk0140, AtmosphereLinear::m_refUnk0168, AtmosphereSpatialBlend::m_refUnk0150, AtmosphereSpatialBlend::m_refUnk0178, UISceneCamera::Unk0178View::m_refUnk0008, UISceneCamera::Unk0180View::m_refUnk0008, UISceneCamera::Unk0188View::m_refUnk0008, UISceneCamera::Unk0190View::m_refUnk0008, UISceneCamera::Unk0198View::m_refUnk0008, UISceneCamera::Unk01A0View::m_refUnk0008, UISceneCamera::Unk01A8View::m_refUnk0008, UISceneCamera::Unk01B0View::m_refUnk0008 |
| AvianObjectUnk03C8View | 8 | AvianObject::m_pUnk03C8, CClientCinematicSound::m_pUnk0158, Sound::m_pUnk0150, SpiderObject::m_pUnk07C8 |
| CCharacterCombatView | 244 | AvianObject::m_refUnk04B0, AvianObject::m_refUnk04D8, CCharacter::m_pCombat, CCharacter::m_refUnk2600, CCharacter::m_refUnk2958, CCharacterCombatView::m_aUnk0400[i].m_refUnk0000, CCharacterCombatView::m_refUnk0088, CCharacterCombatView::m_refUnk00B0, CCharacterCombatView::m_refUnk0448, CCharacterVisualization::m_refUnk03E8, CPlayerObj::Unk2F88View::m_refUnk02D8, CPlayerObj::Unk2FA0View::m_aUnk04B0[i], CPlayerObj::Unk2FA0View::m_refUnk01C8, CPlayerObj::Unk2FA0View::m_refUnk01F0, CPlayerObj::Unk2FA0View::m_refUnk0698, CPlayerObj::Unk2FA0View::m_refUnk06C0, CPlayerObj::Unk2FA0View::m_refUnk0B80, CPlayerObj::Unk2FA0View::m_refUnk0E48, CPlayerObj::Unk2FA0View::m_refUnk0E70, CPlayerObj::Unk2FA0View::m_refUnk0E98, CPlayerObj::Unk2FA0View::m_refUnk0EC0, CPlayerObj::m_refUnk2CE0, CWorldUICharacter::Unk0770View::m_refUnk0000, CWorldUICharacter::m_refUnk04A8, CWorldUICharacter::m_refUnk05F8, CWorldUICharacter::m_refUnk0620, CombatExplosion::m_refUnk0120, CombatProjectile::Unk01B0View::m_refUnk0088, CombatProjectile::Unk01B0View::m_refUnk00B0, CombatProjectile::Unk01B0View::m_refUnk0448, CombatProjectile::m_refUnk0128, CombatProjectile::m_refUnk0250, CombatProjectileEmitter::m_refUnk0128, CombatProp::m_refUnk03C8, CombatPropUnk04B0View::m_refUnk02F0, CombatPropUnk04B0View::m_refUnk0470, CombatPropUnk04B0View::m_refUnk0498, DynamicObjectGroupBrush::m_refUnk0150, FactionMemberProp::m_refUnk03B0, InventoryItemUI::m_refUnk08F8, NPC::Unk2CD8View::m_refUnk02D8, NPC::Unk2CD8View::m_refUnk0468, NPC::Unk2CE8View::m_refUnk0008, NPC::Unk2CE8View::m_refUnk0030, NPC::Unk2CE8View::m_refUnk0070, NPC::Unk2CE8View::m_refUnk06E0, NPC::Unk2CE8View::m_refUnk07B0, NPC::Unk2CE8View::m_refUnk0BA8, NPC::Unk2CE8View::m_refUnk0CF0, NPC::Unk2CE8View::m_refUnk0D60, NPC::Unk2CE8View::m_refUnk0E10, NPC::Unk2CE8View::m_refUnk0E58, NPC::Unk2CE8View::m_refUnk0EB0, NPC::Unk2D08View::m_refUnk0060, NPC::Unk2D18View::Unk0010Entry::m_refUnk0010, NPC::Unk2D18View::Unk05B0Entry::m_refUnk0000, NPC::Unk2D18View::m_refUnk06F8, NPC::Unk2D28View::m_aUnk0020[i].m_refUnk0000, NPC::Unk2D28View::m_refUnk00D0, NPC::m_refUnk2E98, ResurrectionTower::Unk0178View::m_refUnk0010, SeeingStone::m_refUnk01B8, SpiderObject::m_refUnk0400, SpiderObject::m_refUnk08C0, WorldFocusPuzzle::m_refUnk0170, WorldPuzzleDoor::m_refUnk0160 |
| CAnimatedExtraUnk0168View | 2 | CAnimatedExtra::m_refUnk0148, CCharacter::m_refUnk2358 |
| CBehaviorVisualizationUnk0678View | 112 | CBehaviorVisualization::m_refUnk0658, CBehaviorVisualization::m_refUnk07D0 |
| CCharacterUnk1EA0View | 8 | CBehaviorVisualization::Unk6FC0Entry::m_pUnk0110, CCharacter::m_pUnk1EA0, CCharacter::m_pUnk1F40, CPlayerObj::m_pUnk3368, CPlayerObj::m_pUnk3870, CPlayerObj::m_pUnk3938, CPlayerObj::m_pUnk3968, CinemaPlayer::m_pUnk0180, CinemaPlayer::m_pUnk0190, ScriptRelay::m_pUnk0140, WorldUIMenuManager::m_pUnk0240, WorldUIMenuManager::m_pUnk0270, WorldUIMenuManager::m_pUnk02A0 |
| CCharacterUnk1970View | 29 | CBehaviorVisualization::m_refUnk0628, CCharacter::m_refUnk1950, CCharacter::m_refUnk22E8, CCharacter::m_refUnk2310, CPlayerObj::Unk2FA0View::m_refUnk0250, NPC::Unk2C78View::m_refUnk00F0 |
| CCharacterUnk22B0View | 40 | CCharacter::m_pUnk22B0, CWorldUIGarrison::m_pUnk01D0, CWorldUIProductDisplay::m_pUnk0228, CWorldUIStash::m_pUnk01D0, CharacterSeverModel::m_pUnk0130, CombatCompanionModelInstance::m_pUnk0120, WorldUIFort::m_pUnk01E0, WorldUIStore::m_pUnk01D8 |
| CCharacterUnk22E0View | 41 | CCharacter::m_refUnk22C0, CCharacterVisualization::m_refUnk03C0, CClientCinematicModel::m_refUnk02F8, CWorldUICharacter::m_refUnk0780, CharacterSeverModel::m_refUnk0170, CombatCompanionModelInstance::m_refUnk0130, CombatProp::m_refUnk0400, FactionMemberProp::m_refUnk03E8, Prop::m_refUnk0148 |
| CCharacterUnk2340View | 18 | CCharacter::m_pUnk2340, CWorldUICharacter::m_pUnk0730, CharacterSeverModel::m_pUnk0138, CombatProp::m_pUnk03F0, FactionMemberProp::m_pUnk03A8, Prop::m_pUnk0138 |
| CCharacterUnk05C8View | 4 | AnimatedCameraAnchor::m_refUnk0308, AvianObject::m_refUnk0318, CAnimatedExtra::m_refUnk0358, CBehaviorVisualization::m_refUnkF718, CCharacter::m_refUnk05A8, CCharacterUnk22B0View::m_aUnk0210[i], CCharacterUnk22B0View::m_refUnk01E8, CCharacterUnk22E0View::m_refUnk0040, CCharacterVisualization::m_refUnk0350, CClientCinematicModel::Unk02E0View::m_refUnk01E8, CClientModelBase::m_refUnk02D0, CGlyphItemModel::m_refUnk0520, CWorldUICharacter::m_refUnk0998, CWorldUICollectible::m_refUnk0408, CombatProp::m_refUnk0338, FactionMemberProp::m_refUnk0310, GameBase::m_refUnk00F0, InventoryItemUI::m_refUnk0320, InventoryModelProjectile::m_refUnk0308, Prop::m_refUnk0358, SpiderObject::m_refUnk0720, WorldPerspectivePuzzle::m_refUnk0340 |
| CClientCinematicEffectSeqUnk0158View | 2 | CClientCinematicEffectSeq::m_pUnk0158, CGlyphItemModel::m_pUnk0138, CGlyphItemModel::m_pUnk0240, Camera::m_pUnk0188, InventoryItemUI::m_pUnk03A8, ResurrectionTower::m_pUnk0198, ResurrectionTower::m_pUnk02A0, ResurrectionTower::m_pUnk03A8, SpecialFXSeq::m_pUnk0150, WorldMap::m_pUnk0238, WorldMap::m_pUnk0340, WorldUIRegionPoint::m_pUnk01B0 |
| CClientCinematicEffectSeqUnk0160View | 20 | CClientCinematicEffectSeq::m_pUnk0160, CGlyphItemModel::m_pUnk0140, CGlyphItemModel::m_pUnk0248, Camera::m_pUnk0190, InventoryItemUI::m_pUnk03B0, ResurrectionTower::m_pUnk01A0, ResurrectionTower::m_pUnk02A8, ResurrectionTower::m_pUnk03B0, SpecialFXSeq::m_pUnk0158, WorldMap::m_pUnk0240, WorldMap::m_pUnk0348, WorldUIRegionPoint::m_pUnk01B8 |
| CClientCinematicEffectSeqUnk0168View | 20 | CClientCinematicEffectSeq::m_pUnk0168, CGlyphItemModel::m_pUnk0148, CGlyphItemModel::m_pUnk0250, Camera::m_pUnk0198, InventoryItemUI::m_pUnk03B8, ResurrectionTower::m_pUnk01A8, ResurrectionTower::m_pUnk02B0, ResurrectionTower::m_pUnk03B8, SpecialFXSeq::m_pUnk0160, WorldMap::m_pUnk0248, WorldMap::m_pUnk0350, WorldUIRegionPoint::m_pUnk01C0 |
| CClientCinematicEffectSeqUnk0170View | 20 | CClientCinematicEffectSeq::m_pUnk0170, CGlyphItemModel::m_pUnk0150, CGlyphItemModel::m_pUnk0258, Camera::m_pUnk01A0, InventoryItemUI::m_pUnk03C0, ResurrectionTower::m_pUnk01B0, ResurrectionTower::m_pUnk02B8, ResurrectionTower::m_pUnk03C0, SpecialFXSeq::m_pUnk0168, WorldMap::m_pUnk0250, WorldMap::m_pUnk0358, WorldUIRegionPoint::m_pUnk01C8 |
| CPlayerObjUnk3908View | 24 | CPlayerObj::m_pUnk3908, CPlayerObj::m_pUnk3EC8, WeatherCameraFXController::m_pUnk0120 |
| CPlayerObjUnk3AA8View | 1 | CPlayerObj::m_pUnk3AA8, InventoryItemUI::m_pUnk04B0, NavMarker::m_pUnk0130, TravelPoint::m_pUnk0178 |
| CPlayerObjUnk3AB0View | 1 | CPlayerObj::m_pUnk3AB0, InventoryItemUI::m_pUnk04B8, NavMarker::m_pUnk0138, TravelPoint::m_pUnk0180 |
| NavMarkerUnk0180View | 20 | AINodeBattleUnk0570View::m_refUnk0040, CPlayerObj::Unk2FC8View::m_refUnk04F8, CPlayerObj::m_refUnk3AD8, InventoryItemUI::m_refUnk04E0, InventoryItemUISpawner::Unk0188View::m_refUnk00A0, NavMarker::m_refUnk0160, TravelPoint::m_refUnk01A8 |
| CPlayerObjUnk3B60View | 1 | CPlayerObj::m_pUnk3B60, InventoryItemUI::m_pUnk0568, NavMarker::m_pUnk01E8, TravelPoint::m_pUnk0230 |
| CPlayerObjUnk3B70View | 10 | CPlayerObj::m_pUnk3B70, InventoryItemUI::m_pUnk0578, NavMarker::m_pUnk01F8, TravelPoint::m_pUnk0240 |
| CPlayerObjUnk3BB8View | 7 | CPlayerObj::m_pUnk3BB8, InventoryItemUI::m_pUnk05C0, NavMarker::m_pUnk0240, TravelPoint::m_pUnk0288 |
| CWorldUICharacterUnk01D8View | 14 | CWorldUICharacter::m_pUnk01D8, SpiderObject::m_pUnk0130 |
| CWorldUICollectibleUnk01D8View | 4 | CWorldUICollectible::m_pUnk01D8, CWorldUICollectible::m_pUnk01E0 |
| CWorldUICollectibleUnk0208View | 12 | CWorldUICollectible::m_pUnk0208, CWorldUIGarrison::m_pUnk01E0, CWorldUIStash::m_pUnk01E0 |
| CinemaPlayerUnk0170View | 7 | CinemaPlayer::m_pUnk0170, WorldUIFortPiece::m_pUnk01E8, WorldUIMenuManager::m_pUnk03A0, WorldUIZoneMap::m_pUnk02D0 |
| CombatExplosionUnk0168View | 2 | CombatExplosion::m_refUnk0148, CombatTrapWorld::m_aUnk0170[i].m_refUnk0068, CombatTrapWorld::m_refUnk0130, DynamicObjectGroupState::m_aUnk02D8[i] |
| CombatPropUnk04B0View | 78 | CPlayerObj::m_refUnk38B8, CPlayerObj::m_refUnk38E0, CombatProp::m_refUnk0490, CombatTrapPlacement::m_refUnk0130 |
| DynamicObjectGroupUnk0188View | 47 | DynamicObjectGroup::m_aUnk0190[i], DynamicObjectGroup::m_refUnk0168, DynamicObjectGroupBrush::m_refUnk0128 |
| InventoryItemUnk0140View | 5 | InventoryItem::m_refUnk0120 |
| ResurrectionTowerUnk0158View | 3 | AISpawnCloset::m_refUnk0148, DynamicObjectGroupState::m_aUnk01A0[i], ResurrectionTower::m_refUnk0138, ResurrectionTower::m_refUnk04B0, WorldUIFortPiece::m_aUnk0158[i] |
| WorldMapUnk05F8View | 1 | WorldMap::m_aUnk0630[i], WorldMap::m_refUnk05B0, WorldMap::m_refUnk05D8, WorldMap::m_refUnk0600 |
| WorldUIFactionHierarchyUnk01B8View | 114 | WorldUIFactionHierarchy::m_pUnk01B8, WorldUIFort::m_pUnk0220 |
| WorldUIFactionHierarchyUnk01E8View | 9 | WorldMap::m_aUnk01F8[i], WorldUIFactionHierarchy::m_refUnk01C8, WorldUIFort::Unk01D0View::m_refUnk0000 |
| WorldUIMenuManagerUnk0338View | 2 | WorldUIMenuManager::m_refUnk0318, WorldUIStore::Unk01D0View::m_refUnk0000 |
| WorldUIStoreUnk0200View | 1 | CWorldUIGarrison::m_refUnk0208, CWorldUIStash::m_refUnk01E8, WorldUIStore::m_refUnk01E0 |
| CPlayerObjUnk3E38Entry | 3 | AINodeBattleUnk0570View::m_aUnk03A0, CPlayerObj::Unk2FC8View::m_aUnk0858, CPlayerObj::m_aUnk3E38, InventoryItemUI::m_aUnk0840, InventoryItemUISpawner::Unk0188View::m_aUnk0400, NavMarker::m_aUnk04C0, TravelPoint::m_aUnk0508 |
| AvianObjectUnk04D0Unk0400Entry | 1 | CCharacterCombatView::m_aUnk0400, CombatProjectile::Unk01B0View::m_aUnk0400 |
| WorldUIRegionPointUnk02E0Entry | 1 | CinemaPlayerUnk0170View::m_aUnk0018, WorldUIFactionHierarchy::Unk02E0View::m_aUnk0018, WorldUIRegionPoint::m_aUnk02E0 |
| CPlayerObjUnk2FC0Unk0498Entry | 2 | CPlayerObj::Unk2FC0View::m_aUnk0498, CPlayerObj::Unk2FC0View::m_aUnk04B0, CPlayerObj::Unk2FC0View::m_aUnk04C8, CPlayerObj::Unk2FC0View::m_aUnk04E0 |
| QuestUnk01D8Entry | 1 | Quest::m_aUnk01D8, WorldUIMenuManager::Unk0340View::m_aUnk0E60, WorldUIMenuManager::Unk0340View::m_aUnk0E78, WorldUIMenuManager::Unk0340View::m_aUnk0E90, WorldUIMenuManager::Unk0340View::m_aUnk0EA8, WorldUIMenuManager::Unk0340View::m_aUnk0EC0 |
| CCharacterUnk19D0Entry | 2 | CCharacter::m_aUnk19D0, WorldUIMenuManager::m_aUnk0120 |
| CCharacterUnk1AD8Entry | 10 | CCharacter::m_aUnk1AD8, WorldModel::m_aUnk0138 |
| CClientKeyframerUnk0238Entry | 10 | CClientKeyframer::m_aUnk0238, KeyFramer::m_aUnk0260 |

Views of one member's object (540), nested in its class:

| Class | Views | Fields |
| --- | --- | --- |
| CBehaviorVisualization | 138 | 730 |
| CPlayerObj | 41 | 2091 |
| CCharacter | 35 | 356 |
| KeyFramer | 21 | 49 |
| CClientKeyframer | 19 | 46 |
| NPC | 17 | 911 |
| CWorldUICharacter | 15 | 183 |
| CCharacterVisualization | 9 | 52 |
| BaseClass | 8 | 22 |
| Quest | 8 | 44 |
| UISceneCamera | 8 | 193 |
| CWorldUICollectible | 7 | 132 |
| CClientCinematicModel | 6 | 81 |
| CombatProjectile | 6 | 127 |
| CombatProp | 6 | 34 |
| InventoryItemUI | 6 | 78 |
| InventoryModel | 6 | 29 |
| PortraitLocation | 6 | 10 |
| WorldUIMenuManager | 6 | 148 |
| AINodeBattle | 5 | 5 |
| AtmosphereSpatialBlend | 5 | 23 |
| FireVolume | 5 | 24 |
| SpiderObject | 5 | 23 |
| TravelPoint | 5 | 36 |
| AISpawnerAmbientSet | 4 | 5 |
| BaseLayerClass | 4 | 7 |
| BrushBase | 4 | 7 |
| FireProp | 4 | 24 |
| GameModeChangeTrigger | 4 | 67 |
| QuestTrigger | 4 | 10 |
| ResurrectionTower | 4 | 26 |
| WorldUIFactionHierarchy | 4 | 14 |
| InventoryItemUISpawner | 3 | 65 |
| PerspectivePuzzleMgr | 3 | 22 |
| VolumeController | 3 | 14 |
| WorldCameraController | 3 | 27 |
| WorldMap | 3 | 23 |
| WorldUIFort | 3 | 6 |
| WorldUIRegionPoint | 3 | 10 |
| WorldUIZoneMap | 3 | 20 |
| AtmosphereLinear | 2 | 2 |
| AtmosphereVolume | 2 | 2 |
| CAnimatedExtra | 2 | 19 |
| CComplexAnimVisualization | 2 | 22 |
| CWorldUIGarrison | 2 | 61 |
| CharacterSeverModel | 2 | 4 |
| CinemaPlayer | 2 | 3 |
| CombatAura | 2 | 3 |
| CombatTrapWorld | 2 | 16 |
| DOGTagOverrideVolume | 2 | 4 |
| DisableAIDetectionVolume | 2 | 2 |
| NavMarker | 2 | 26 |
| Prop | 2 | 8 |
| ScenarioOverrideVolume | 2 | 4 |
| ShadowVolume | 2 | 2 |
| StreamingStamp | 2 | 13 |
| WorldInitializer | 2 | 8 |
| WorldPuzzleDoor | 2 | 2 |
| WorldUIFortPiece | 2 | 6 |
| WorldUIMapPointOfInterest | 2 | 14 |
| AINodePatrol | 1 | 3 |
| AINodeRoute | 1 | 1 |
| AIRegion | 1 | 1 |
| AISpawnCloset | 1 | 1 |
| AISpawnerAmbientBase | 1 | 1 |
| AvianMarker | 1 | 5 |
| AvianObject | 1 | 26 |
| CClientCinematicCrowd | 1 | 10 |
| CClientCinematicEditorBase | 1 | 2 |
| CClientCinematicEffect | 1 | 11 |
| CParameterVisualization | 1 | 3 |
| CShaderTreeEditGeometry | 1 | 1 |
| CShaderTreeEditGlobalOptions | 1 | 1 |
| CWorldUIStash | 1 | 55 |
| Camera | 1 | 1 |
| CharacterProp | 1 | 7 |
| CinematicDemoUI | 1 | 3 |
| DynamicObjectGroup | 1 | 1 |
| DynamicObjectGroupBrush | 1 | 2 |
| DynamicObjectGroupPlacement | 1 | 1 |
| EffectPreviewer | 1 | 10 |
| EventCounter | 1 | 3 |
| FactionMemberProp | 1 | 6 |
| FactionSimEventGauntlet | 1 | 1 |
| FireStreamEffectPreviewer | 1 | 32 |
| HostEffectPreviewer | 1 | 23 |
| InventoryModelProjectile | 1 | 2 |
| LightBase | 1 | 1 |
| LightController | 1 | 4 |
| MobController | 1 | 12 |
| PerspectivePuzzle | 1 | 1 |
| RemoteScript | 1 | 1 |
| ResurrectionPoint | 1 | 1 |
| ScriptTimer | 1 | 1 |
| SeeingStone | 1 | 1 |
| SnowVolume | 1 | 18 |
| SpecialFX | 1 | 13 |
| StartupCommand | 1 | 1 |
| UIEffectPreviewer | 1 | 10 |
| WeatherAreaFXController | 1 | 1 |
| WeatherCameraFXController | 1 | 6 |
| WindDamper | 1 | 5 |
| WorldCamera | 1 | 1 |
| WorldFocusPuzzle | 1 | 1 |
| WorldMapNavMarker | 1 | 63 |
| WorldPerspectivePuzzle | 1 | 1 |
| WorldUICameraPoint | 1 | 1 |
| WorldUICursorVolume | 1 | 1 |
| WorldUIInteractable | 1 | 15 |
| WorldUIMapZoneInfoNode | 1 | 1 |
| WorldUIStore | 1 | 4 |

## Fields a setting of the database fills (467)

Every place that the classes' functions, and all they call, store one setting in on every build, and nothing else but constants (roadmap 3.15, sdkgen/setnames.py). It names the field where no other rule does, it fills no other field of the object and no other member has the name.

| Class, or the pointer to the object | Offset | Setting | Holds | The name it gives |
| --- | --- | --- | --- | --- |
| AINodeBattle | 0x2F0 | AI.BattleNodeSetup.OffensiveSide | FortAssault.Side | m_pOffensiveSide |
| AINodeBattle | 0x328 | AI.BattleNodeSetup.DefensiveSide | FortAssault.Side | m_pDefensiveSide |
| AINodeBattle | 0x590 | AI.BattleNodeCapture.MaximumAmount | float | m_fMaximumAmount |
| AINodeBattle | 0x5AA | AI.BattleNodeSetup.AutoAdvanceToNextNode | bool | m_bAutoAdvanceToNextNode |
| AINodeBattle | 0x5AB | AI.BattleNodeSetup.UseIdleSlots | bool | m_bUseIdleSlots |
| AINodeFixedArcher | 0x34E | AI.FixedArcherSetup.DisableAgainstFlyingTargets | bool | m_bDisableAgainstFlyingTargets |
| AISpawnVolume | 0x174 | AI.SpawnVolume.FrontBackPadding | float | m_fFrontBackPadding |
| AISpawnVolume | 0x178 | AI.SpawnVolume.LeftRightPadding | float | m_fLeftRightPadding |
| AISpawnVolume | 0x180 | AI.SpawnVolume.Layout | EAISpawnVolumeLayout | m_eLayout |
| AISpawnVolume | 0x184 | AI.SpawnVolume.LeftRight | EAISpawnVolumeLeftRight | m_eLeftRight |
| AISpawnVolume | 0x188 | AI.SpawnVolume.FrontBack | EAISpawnVolumeFrontBack | m_eFrontBack |
| AvianMarker | 0x188 | Avian.Definition.RenderIDSetup | Character.RenderIDSetup | m_pRenderIDSetup |
| AvianObject | 0x3F0 | Avian.Definition.HeightChangePerSecond | float | m_fHeightChangePerSecond |
| AvianObject | 0x3F4 | Avian.Definition.DescentHeightChangePerSecond | float | m_fDescentHeightChangePerSecond |
| AvianObject | 0x3FC | Avian.Definition.LateralChangePerSecond | float | m_fLateralChangePerSecond |
| AvianObject | 0x400 | Avian.Definition.BlendTimeMS | int | m_nBlendTimeMS |
| CAnimatedExtra | 0x3D0 | AnimatedExtra.Object.Model | Model | m_pModel |
| CAnimatedExtra | 0x424 | AnimatedExtra.Object.StartVisible | bool | m_bStartVisible |
| CBehaviorVisualization | 0x7F8 | Character.Models.ModelRecord | Model | m_pModelRecord |
| CCharacter | 0xF88 | Character.Models.AIName | AI.CharacterTypes | m_pAIName |
| CCharacter | 0x1B08 | Ragdoll.Config.Brain | Ragdoll.Brain | m_pBrain |
| CCharacter | 0x1B10 | Character.Models.RagdollConfig | Ragdoll.Config | m_pRagdollConfig |
| CCharacter | 0x1B54 | Ragdoll.Sequence.PlaybackMethod | ERagdollSequencePlaybackMethod | m_ePlaybackMethod |
| CCharacter | 0x1B60 | Ragdoll.Sequence.MinPlaybackRate | float | m_fMinPlaybackRate |
| CCharacter | 0x1B64 | Ragdoll.Sequence.MaxPlaybackRate | float | m_fMaxPlaybackRate |
| CCharacter | 0x1B68 | Ragdoll.Sequence.TargetPlaybackRate | float | m_fTargetPlaybackRate |
| CCharacter | 0x1B6C | Ragdoll.Sequence.MinTime | float | m_fMinTime |
| CCharacter | 0x1E08 | Character.BodyCleanup.RemoveBodyFxSequence | Client.ClientFXSequence | m_pRemoveBodyFxSequence |
| CCharacter | 0x2130 | AI.CharacterTypes.PerceptionTarget | AI.Perception.TargetTypes | m_pPerceptionTarget |
| CCharacter | 0x2158 | Character.Models.Bundle | Server.NPCBundle | m_pBundle |
| CCharacter | 0x2160 | AI.Perception.TargetOverrides.TargetHeight | float | m_fTargetHeight |
| CCharacter | 0x24A8 | Character.BodyCleanup.MaterialSet | Model.MaterialSet | m_pMaterialSet |
| CCharacter | 0x2530 | AI.CharacterTypes.AllowCollisionAvoidance | bool | m_bAllowCollisionAvoidance |
| CCharacter | 0x2534 | AI.CharacterTypes.CollisionAvoidanceRank | int | m_nCollisionAvoidanceRank |
| CCharacter | 0x25D8 | Combat.MountData.MountDiedAttackType | Combat.TypeOfAttack | m_pMountDiedAttackType |
| CCharacter | 0x25E0 | Character.Models.MountedStateTag | Tags | m_pMountedStateTag |
| CCharacter | 0x263B | Combat.MountData.MountVisible | bool | m_bMountVisible |
| CCharacter | 0x263C | Combat.MountData.RiderVisible | bool | m_bRiderVisible |
| CCharacter | 0x2B38 | Character.Models.StateTagVolume | Character.StateTagVolume | m_pStateTagVolume |
| CCharacter | 0x2BD4 | Character.Models.CameraIgnoreFlags | int | m_nCameraIgnoreFlags |
| CPlayerObj | 0x39B8 | PathSystem.QueryProfiles.Shape | PathSystem.Shapes |  |
| CPlayerObj | 0x39C0 | PathSystem.QueryProfiles.Shape | PathSystem.Shapes |  |
| CPlayerObj | 0x39C8 | PathSystem.QueryProfiles.ObstacleExclusionSet | PathSystem.ObstacleExclusionSets | m_pObstacleExclusionSet |
| CPlayerObj | 0x3AD0 | Interface.Shared.LastKnownPositionNavMarker | Interface.NavMarkerType | m_pLastKnownPositionNavMarker |
| CPlayerObj | 0x3B78 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| CPlayerObj | 0x3EB8 | Interface.Shared.LastKnownPositionMinimumSeparation | float | m_fLastKnownPositionMinimumSeparation |
| CombatProjectile | 0x318 | Inventory.Item.RangedWeaponData | Inventory.RangedWeaponData | m_pRangedWeaponData |
| CombatProjectile | 0x320 | Inventory.RangedWeaponData.ProjectileTimer | EInventoryProjectileTimer | m_eProjectileTimer |
| CombatProjectile | 0x358 | Inventory.RangedWeaponData.AttackableSphereRadius | float |  |
| CombatProjectile | 0x35C | Inventory.RangedWeaponData.AttackableSphereRadius | float |  |
| CombatProjectile | 0x360 | Inventory.RangedWeaponData.AttackableSphereRadius | float |  |
| CombatProjectile | 0x3AC | Inventory.RangedWeaponData.MaxTurnSpeed | float | m_fMaxTurnSpeed |
| CombatProjectile | 0x3B8 | Inventory.RangedWeaponData.GravityWeight | float | m_fGravityWeight |
| CombatProjectile | 0x3BC | Inventory.RangedWeaponData.ShapeRadius | float | m_fShapeRadius |
| CombatProjectile | 0x3CB | Inventory.RangedWeaponData.ImmediateImpact | bool | m_bImmediateImpact |
| CombatProjectile | 0x3CD | Inventory.RangedWeaponData.EnableGravity | bool | m_bEnableGravity |
| CombatProjectile | 0x3D0 | Inventory.RangedWeaponData.OnlyHitOriginalTarget | bool | m_bOnlyHitOriginalTarget |
| CombatProjectile | 0x3D2 | Inventory.RangedWeaponData.NeverHitExceptMainWorld | bool | m_bNeverHitExceptMainWorld |
| CombatProjectile | 0x3D4 | Inventory.RangedWeaponData.EnableGravityCulling | bool | m_bEnableGravityCulling |
| CombatProp | 0x378 | Combat.CompanionModel.MaterialSet | Model.MaterialSet | m_pMaterialSet |
| CombatProp | 0x4F8 | Combat.Prop.DefaultState | Combat.AppliedState | m_pDefaultState |
| CombatProp | 0x510 | Combat.Prop.Model | Model | m_pModel |
| CombatProp | 0x51C | Combat.Prop.Health | float | m_fHealth |
| CombatProp | 0x524 | Combat.Prop.CanPlayerTargetWithRanged | bool | m_bCanPlayerTargetWithRanged |
| DynamicObjectGroup | 0x22E | DOG.Setup.ValidateBrushDamage | bool | m_bValidateBrushDamage |
| DynamicObjectGroup | 0x22F | DOG.Setup.ValidateStateTransitions | bool | m_bValidateStateTransitions |
| DynamicObjectGroupBrush | 0x1B0 | DOG.BrushSetup.VisionModeJamming | Combat.VisionModeJam | m_pVisionModeJamming |
| DynamicObjectGroupBrush | 0x1B8 | DOG.BrushSetup.RequiredAttackItem | Inventory.Item | m_pRequiredAttackItem |
| DynamicObjectGroupBrush | 0x1C0 | DOG.BrushSetup.RequiredWeaponType | Combat.WeaponTypeList | m_pRequiredWeaponType |
| DynamicObjectGroupBrush | 0x1D0 | DOG.BrushSetup.MaxHP | float | m_fMaxHP |
| DynamicObjectGroupBrush | 0x1E2 | DOG.BrushSetup.CanHitWithFire | bool | m_bCanHitWithFire |
| DynamicObjectGroupBrush | 0x1E3 | DOG.BrushSetup.GenerateSurfaceImpactsOnColliderHit | bool | m_bGenerateSurfaceImpactsOnColliderHit |
| FireProp | 0x234 | Fire.FireProp.ShutdownDelay | float | m_fShutdownDelay |
| FireProp | 0x23F | Character.RenderID.Value | int |  |
| FireVolume | 0x130 | Fire.ObstaclePropertiesStruct.Cost | PathSystem.ObstacleCosts | m_pCost |
| FireVolume | 0x138 | Fire.ObstaclePropertiesStruct.IgnoredBy | PathSystem.ObstacleExclusionSetsObstacle | m_pIgnoredBy |
| InventoryItem | 0x188 | Inventory.Item.WeaponType | Combat.WeaponType | m_pWeaponType |
| InventoryItem | 0x190 | Inventory.EquippedItemData.SecondaryWeaponType | Combat.WeaponType | m_pSecondaryWeaponType |
| InventoryItem | 0x1A0 | Inventory.Item.ActiveAndUnsheathedWeaponBuff | Combat.Buff | m_pActiveAndUnsheathedWeaponBuff |
| InventoryItem | 0x1E6 | Inventory.BaseWeaponData.CanSheath | bool | m_bCanSheath |
| InventoryItem | 0x1EE | Character.RenderID.Value | int |  |
| InventoryItemUI | 0x580 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| InventoryItemUI | 0x958 | Inventory.WorldItemData.CombatTree | Combat.Tree | m_pCombatTree |
| InventoryItemUI | 0x980 | Inventory.WorldItemData.AOECollectionAttack | Combat.Attack | m_pAOECollectionAttack |
| InventoryItemUI | 0x988 | Inventory.WorldItemData.AutoPickupRequiredItem | Inventory.Item | m_pAutoPickupRequiredItem |
| InventoryItemUI | 0x994 | Inventory.WorldItemData.AutoPickupDistance | float | m_fAutoPickupDistance |
| InventoryItemUI | 0x9BA | Inventory.WorldItemData.AutoPickupEnabled | bool | m_bAutoPickupEnabled |
| InventoryShield | 0x208 | InventoryShieldDamageState.IsBroken | bool | m_bIsBroken |
| NPC | 0x2DD8 | AI.CharacterTypes.SenseUpdateRate | float | m_fSenseUpdateRate |
| NavMarker | 0x200 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| NavMarker | 0x248 | Interface.NavMarkerType.IconTexture | Texture | m_szIconTexture |
| Prop | 0x3D0 | Props.Loop | bool | m_bLoop |
| Quest | 0x280 | Quest.Quest.OverrideScenarioList | AI.SpawnScenarioOverrideList | m_pOverrideScenarioList |
| Quest | 0x2B8 | QuestRetryBuffEntry.Buff | Combat.Buff | m_pBuff |
| Quest | 0x2C0 | QuestRetryBuffEntry.DifficultyVariable | Difficulty.VariableFloat | m_pDifficultyVariable |
| Quest | 0x470 | Quest.Quest.InventorySaveData | Quest.InventorySaveData | m_pInventorySaveData |
| Quest | 0x478 | Quest.InventorySaveData.Slot | EInventorySlot | m_eSlot |
| ResurrectionTower | 0x460 | Region.ResurrectionTowerSetup.PlayerFXSequence | Client.ClientFXSequence | m_pPlayerFXSequence |
| SeeingStone | 0x178 | WorldPuzzle.SeeingStone.Rumble | WorldPuzzle.Rumble | m_pRumble |
| SpiderObject | 0x7F0 | Spider.Animation.BlendTimeMS | int | m_nBlendTimeMS |
| SpiderObject | 0x7F8 | Spider.Movement.TurnRate | float | m_fTurnRate |
| SpiderObject | 0x808 | Spider.Behavior.CanBeSteppedOn | bool | m_bCanBeSteppedOn |
| TravelPoint | 0x248 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| TravelPoint | 0x595 | Region.TravelPoint.AutoActivate | bool | m_bAutoActivate |
| WorldFocusPuzzle | 0x158 | WorldPuzzle.Focus.Rumble | WorldPuzzle.Rumble | m_pRumble |
| WorldMap | 0x1D0 | Region.CameraSequence.ShowCursor | bool | m_bShowCursor |
| WorldMap | 0x1D8 | Region.CameraSequence.FinishVideo | Interface.Movies | m_pFinishVideo |
| WorldMap | 0x1E0 | Region.CameraSequence.FinishItem | Inventory.Item | m_pFinishItem |
| WorldMap | 0x1E8 | Region.CameraSequence.FinishGameDataVar | GameData.Variable | m_pFinishGameDataVar |
| WorldMap | 0x1F0 | Region.CameraSequence.FinishVideoBundle | AssetBundle | m_szFinishVideoBundle |
| WorldMap | 0x2F0 | Interface.Menu.MenuLayer.WorldMap.CursorFX | Client.ClientFXSequence | m_pCursorFX |
| WorldMap | 0x3F8 | Interface.Menu.MenuLayer.WorldMap.CursorFXHighlight | Client.ClientFXSequence | m_pCursorFXHighlight |
| WorldMap | 0x518 | Region.CameraState.IdleCamera | Region.IdleCameraConfig | m_pIdleCamera |
| WorldMap | 0x648 | AudioHook.List.WorldMapFreeCamMoveIn | AudioHook.Key | m_pWorldMapFreeCamMoveIn |
| WorldMap | 0x650 | AudioHook.List.WorldMapFreeCamMoveOut | AudioHook.Key | m_pWorldMapFreeCamMoveOut |
| WorldMap | 0x660 | AudioHook.List.WorldMapFreeCamZoomIn | AudioHook.Key | m_pWorldMapFreeCamZoomIn |
| WorldMap | 0x668 | AudioHook.List.WorldMapFreeCamZoomOut | AudioHook.Key | m_pWorldMapFreeCamZoomOut |
| WorldMap | 0x678 | AudioHook.List.WorldMapFreeCamRotateIn | AudioHook.Key | m_pWorldMapFreeCamRotateIn |
| WorldMap | 0x680 | AudioHook.List.WorldMapFreeCamRotateOut | AudioHook.Key | m_pWorldMapFreeCamRotateOut |
| WorldMap | 0x690 | AudioHook.List.WorldMapHighlightRegionIn | AudioHook.Key | m_pWorldMapHighlightRegionIn |
| WorldMap | 0x698 | AudioHook.List.WorldMapHighlightRegionOut | AudioHook.Key | m_pWorldMapHighlightRegionOut |
| WorldMap | 0x6A8 | AudioHook.List.WorldMapZoomRTPC | string | m_szWorldMapZoomRTPC |
| WorldPerspectivePuzzle | 0x148 | WorldPuzzle.Perspective.Rumble | WorldPuzzle.Rumble | m_pRumble |
| WorldPerspectivePuzzle | 0x1C0 | WorldPuzzle.Perspective.ModelConfig | Model | m_pModelConfig |
| AINodeBattle+0x570 | 0xE0 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| AINodeSmartObject+0x2a8 | 0x200 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| AISpawnCloset+0x190 | 0x3C8 | ReferencedAssets.Animation.Name | string | m_szName |
| AvianObject+0x390 | 0x1DC | Character.RenderID.Value | int |  |
| AvianObject+0x4d0 | 0x60 | Combat.Tree.CharacterType | Combat.CharacterType | m_pCharacterType |
| AvianObject+0x4d0 | 0x174 | CombatAttackData.IsBlock | bool | m_bIsBlock |
| AvianObject+0x4d0 | 0x438 | Combat.Buff.PlayerStateListener | Combat.BuffPlayerStateListener | m_pPlayerStateListener |
| AvianObject+0x4d0 | 0x47C | Combat.InventorySlot.Slot | EInventorySlot | m_eSlot |
| AvianObject+0x4d0 | 0x480 | Combat.Tree.PreferredWeaponSlot | EInventorySlot | m_ePreferredWeaponSlot |
| AvianObject+0x4d0 | 0x49B | CombatAttackPostData.CanNextAttackCrit | bool | m_bCanNextAttackCrit |
| AvianObject+0x4d0 | 0x49E | Combat.Bool.Value | bool |  |
| AvianObject+0x4d0 | 0x520 | CombatAttackPostData.SequenceFX | Combat.SequenceFX | m_pSequenceFX |
| AvianObject+0x4d0 | 0x67B | Combat.CounterType.CanCounter | bool | m_bCanCounter |
| AvianObject+0x4d0 | 0x681 | CombatAttackData.CancelProjectileHoming | bool | m_bCancelProjectileHoming |
| AvianObject+0x4d0 | 0x683 | CombatAttackAnimationData.EnableCollision | bool | m_bEnableCollision |
| AvianObject+0x4d0 | 0x684 | CombatAttackAnimationData.EnableContextActionClipping | bool | m_bEnableContextActionClipping |
| AvianObject+0x4d0 | 0x686 | CombatAttackAnimationData.EnableGravity | bool | m_bEnableGravity |
| AvianObject+0x4d0 | 0x68A | Combat.Tree.CanGainThreatAgainst | bool | m_bCanGainThreatAgainst |
| CAnimatedExtra+0x3e0 | 0xD0 | AnimatedExtra.Object.PersistentFX | Client.ClientFXSequence | m_pPersistentFX |
| CCharacter+0x22b0 | 0x68 | WorldUI.Garrison.BaseModel, WorldUI.ProductDisplay.BaseModel, WorldUI.Stash.BaseModel, WorldUI.Store.BaseModel | Model | m_pBaseModel |
| CCharacter+0x2340 | 0xA8 | Character.Models.SimpleModel, Combat.CompanionModel.SimpleModel | Model.SimpleModel | m_pSimpleModel |
| CCharacter+0x2380 | 0xE0 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| CCharacter+0x23c0 | 0x38 | Character.PossibleActionSettings.NavMarkerMarker | Interface.NavMarkerType | m_pNavMarkerMarker |
| CCharacter+0x23c0 | 0xE0 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| CCharacter+0x23d0 | 0xE0 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| CCharacter+0x5a0 | 0x263B | Combat.MountData.MountVisible | bool | m_bMountVisible |
| CClientCinematicModel+0x2e8 | 0xC8 | Combat.Tree.SeverSetup | Combat.SeverSetup | m_pSeverSetup |
| CPlayerObj+0x2f88 | 0x550 | Client.PlayerMovement.BaseSpeedMultiplier | float | m_fBaseSpeedMultiplier |
| CPlayerObj+0x2f88 | 0x558 | Client.PlayerMovement.FallMinHeight | float | m_fFallMinHeight |
| CPlayerObj+0x2f90 | 0x258 | CharacterDissolveSettings.Target | float |  |
| CPlayerObj+0x2f90 | 0x25C | CharacterDissolveSettings.Smooth | float |  |
| CPlayerObj+0x2f90 | 0x260 | CharacterDissolveSettings.Target | float |  |
| CPlayerObj+0x2f90 | 0x264 | CharacterDissolveSettings.Smooth | float |  |
| CPlayerObj+0x2f90 | 0x268 | CharacterDissolveSettings.Target | float |  |
| CPlayerObj+0x2f90 | 0x26C | CharacterDissolveSettings.Smooth | float |  |
| CPlayerObj+0x2fa0 | 0x190 | Combat.Input.ActionId | EActions | m_eActionId |
| CPlayerObj+0x2fa0 | 0x24D | CombatAttackData.AlignDuringSyncAction | bool | m_bAlignDuringSyncAction |
| CPlayerObj+0x2fa0 | 0x24F | CombatAttackData.AlignMatchTargetRotation | bool | m_bAlignMatchTargetRotation |
| CPlayerObj+0x2fa0 | 0x4A3 | CombatAttackAnimationData.PlayerValidateBehaviorNodeAnims | bool | m_bPlayerValidateBehaviorNodeAnims |
| CPlayerObj+0x2fa0 | 0x658 | CombatAttackData.Target | Combat.Target | m_pTarget |
| CPlayerObj+0x2fa0 | 0xB6C | CombatAttackData.IsBlock | bool | m_bIsBlock |
| CPlayerObj+0x2fa0 | 0xF44 | Combat.InventorySlot.Slot | EInventorySlot | m_eSlot |
| CPlayerObj+0x2fa0 | 0xF4C | CombatAttackAnimationData.UpperBodyOnly | bool | m_bUpperBodyOnly |
| CPlayerObj+0x2fa8 | 0x45 | VisionModeFXEntry.EnableFXForGrunts | bool | m_bEnableFXForGrunts |
| CPlayerObj+0x2fa8 | 0x46 | VisionModeFXEntry.EnableFXForKnownFMs | bool | m_bEnableFXForKnownFMs |
| CPlayerObj+0x2fa8 | 0x47 | VisionModeFXEntry.EnableFXForUnknownFMs | bool | m_bEnableFXForUnknownFMs |
| CPlayerObj+0x2fc0 | 0x178 | Presentation.Settings.PlayerActorID | Presentation.ActorID | m_pPlayerActorID |
| CPlayerObj+0x2fc0 | 0x180 | Presentation.Settings.TargetActorID | Presentation.ActorID | m_pTargetActorID |
| CPlayerObj+0x2fc0 | 0x188 | Presentation.Settings.SourceActorID | Presentation.ActorID | m_pSourceActorID |
| CPlayerObj+0x2fc0 | 0x190 | Presentation.Settings.PlayerMountActorID | Presentation.ActorID | m_pPlayerMountActorID |
| CPlayerObj+0x2fc0 | 0x1B0 | Presentation.Settings.RecitalRelay | Presentation.Relay | m_pRecitalRelay |
| CPlayerObj+0x2fc0 | 0x1B8 | Presentation.Settings.RelayStubEvent | Presentation.Event | m_pRelayStubEvent |
| CPlayerObj+0x2fc0 | 0x1D0 | Presentation.Settings.TargetSettings | Presentation.TargetSettings | m_pTargetSettings |
| CPlayerObj+0x2fc0 | 0x3B8 | Presentation.Settings.IdentifySettings | Presentation.IdentifySettings | m_pIdentifySettings |
| CPlayerObj+0x2fc0 | 0x3F4 | Presentation.IdentifySettings.MaxIdentifyTargets | int | m_nMaxIdentifyTargets |
| CPlayerObj+0x2fc0 | 0x418 | Presentation.IdentifySettings.StartActionId | EActions | m_eStartActionId |
| CPlayerObj+0x2fc0 | 0x41C | Presentation.IdentifySettings.CycleActionId | EActions | m_eCycleActionId |
| CPlayerObj+0x2fc0 | 0x428 | Presentation.IdentifySettings.InputPrompt | Combat.Prompt | m_pInputPrompt |
| CPlayerObj+0x2fc0 | 0x438 | Presentation.IdentifySettings.TargetPredicate | Presentation.ObjectPredicate | m_pTargetPredicate |
| CPlayerObj+0x2fc0 | 0x440 | Presentation.IdentifySettings.PrimaryMarker | Interface.NavMarkerType | m_pPrimaryMarker |
| CPlayerObj+0x2fc0 | 0x448 | Presentation.IdentifySettings.SecondaryMarker | Interface.NavMarkerType | m_pSecondaryMarker |
| CPlayerObj+0x2fc0 | 0x450 | Presentation.IdentifySettings.OnMarkedTarget | record | m_pOnMarkedTarget |
| CPlayerObj+0x2fc0 | 0x458 | Presentation.IdentifySettings.CommandSet | Profile.CommandSet | m_pCommandSet |
| CPlayerObj+0x2fc0 | 0x460 | Presentation.IdentifySettings.FirstEvent | Presentation.Event | m_pFirstEvent |
| CPlayerObj+0x2fc0 | 0x468 | Presentation.IdentifySettings.CycleEvent | Presentation.Event | m_pCycleEvent |
| CPlayerObj+0x2fc8 | 0x60 | PhotoMode.Settings.Apertures | PhotoMode.ApertureSet | m_pApertures |
| CPlayerObj+0x2fc8 | 0x70 | PhotoMode.Settings.SlowMo | SlowMo | m_pSlowMo |
| CPlayerObj+0x2fc8 | 0x4F0 | PhotoMode.Settings.AnchorNavMarker | Interface.NavMarkerType | m_pAnchorNavMarker |
| CPlayerObj+0x2fc8 | 0x598 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| CPlayerObj+0x2fc8 | 0x940 | PhotoMode.Settings.CameraDistance | PhotoMode.SpringValue | m_pCameraDistance |
| CPlayerObj+0x2fc8 | 0x954 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x970 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x971 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x978 | PhotoMode.Settings.CameraStrafe | PhotoMode.SpringValue | m_pCameraStrafe |
| CPlayerObj+0x2fc8 | 0x98C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x9A8 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x9A9 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x9B0 | PhotoMode.Settings.CameraPedestal | PhotoMode.SpringValue | m_pCameraPedestal |
| CPlayerObj+0x2fc8 | 0x9C4 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x9E0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x9E1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0xB01 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0xB02 | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0xB28 | PhotoModeVisualOptions.Brightness | PhotoMode.MaterialSet | m_pBrightness |
| CPlayerObj+0x2fc8 | 0xE99 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0xE9A | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0xEC0 | PhotoModeVisualOptions.Contrast | PhotoMode.MaterialSet | m_pContrast |
| CPlayerObj+0x2fc8 | 0x1231 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x1232 | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x1258 | PhotoModeVisualOptions.Sharpness | PhotoMode.MaterialSet | m_pSharpness |
| CPlayerObj+0x2fc8 | 0x15C9 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x15CA | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x15F0 | PhotoModeVisualOptions.Saturation | PhotoMode.MaterialSet | m_pSaturation |
| CPlayerObj+0x2fc8 | 0x1961 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x1962 | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x1988 | PhotoMode.Settings.Filters | PhotoMode.MaterialSet | m_pFilters |
| CPlayerObj+0x2fc8 | 0x1CF9 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x1CFA | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x1D20 | PhotoMode.Settings.Styles | PhotoMode.MaterialSet | m_pStyles |
| CPlayerObj+0x2fc8 | 0x2091 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x2092 | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x20B8 | PhotoMode.Settings.Vignette | PhotoMode.MaterialSet | m_pVignette |
| CPlayerObj+0x2fc8 | 0x2429 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x242A | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x2450 | PhotoMode.Settings.Textures | PhotoMode.MaterialSet | m_pTextures |
| CPlayerObj+0x2fc8 | 0x27C1 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x27C2 | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x27E8 | PhotoMode.Settings.Frames | PhotoMode.MaterialSet | m_pFrames |
| CPlayerObj+0x2fc8 | 0x2B59 | PhotoMode.MaterialSet.IsSelectable | bool |  |
| CPlayerObj+0x2fc8 | 0x2B5A | PhotoMode.MaterialSet.IsBindable | bool |  |
| CPlayerObj+0x2fc8 | 0x2B80 | PhotoMode.Settings.Backdrops | PhotoMode.MaterialSet | m_pBackdrops |
| CPlayerObj+0x2fc8 | 0x3088 | PhotoMode.Settings.Logos | PhotoMode.ElementSet | m_pLogos |
| CPlayerObj+0x2fc8 | 0x30A0 | PhotoMode.ElementSet.PositionSpring | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x30B4 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x30D0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x30D1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x30D8 | PhotoMode.ElementSet.PositionSpring | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x30EC | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3108 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3109 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3178 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x318C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x31A8 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x31A9 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3278 | PhotoMode.ElementSet.ScaleParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x3280 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x3289 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x328A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x328B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x32E0 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x32F4 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3310 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3311 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x33E0 | PhotoMode.ElementSet.RotationParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x33E8 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x33F1 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x33F2 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x33F3 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3448 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x345C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3478 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3479 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3548 | PhotoMode.ElementSet.OpacityParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x3550 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x3559 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x355A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x355B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x35B0 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x35C4 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x35E0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x35E1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x36B0 | PhotoMode.ElementSet.ColorHueParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x36B8 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x36C1 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x36C2 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x36C3 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3718 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x372C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3748 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3749 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3818 | PhotoMode.ElementSet.ColorSaturationParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x3820 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x3829 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x382A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x382B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3880 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x3894 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x38B0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x38B1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3980 | PhotoMode.ElementSet.ColorValueParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x3988 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x3991 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3992 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x3993 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3C30 | PhotoMode.Settings.Stickers | PhotoMode.ElementSet | m_pStickers |
| CPlayerObj+0x2fc8 | 0x3C48 | PhotoMode.ElementSet.PositionSpring | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x3C5C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3C78 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3C79 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3C80 | PhotoMode.ElementSet.PositionSpring | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x3C94 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3CB0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3CB1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3D20 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x3D34 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3D50 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3D51 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3E20 | PhotoMode.ElementSet.ScaleParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x3E28 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x3E31 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3E32 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x3E33 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3E88 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x3E9C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x3EB8 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x3EB9 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x3F88 | PhotoMode.ElementSet.RotationParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x3F90 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x3F99 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3F9A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x3F9B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x3FF0 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x4004 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x4020 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x4021 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x40F0 | PhotoMode.ElementSet.OpacityParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x40F8 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x4101 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4102 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x4103 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4158 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x416C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x4188 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x4189 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x4258 | PhotoMode.ElementSet.ColorHueParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x4260 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x4269 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x426A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x426B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x42C0 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x42D4 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x42F0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x42F1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x43C0 | PhotoMode.ElementSet.ColorSaturationParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x43C8 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x43D1 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x43D2 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x43D3 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4428 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x443C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x4458 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x4459 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x4528 | PhotoMode.ElementSet.ColorValueParam | PhotoMode.MaterialParam |  |
| CPlayerObj+0x2fc8 | 0x4530 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x4539 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x453A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x453B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4894 | PhotoMode.Settings.EnterWindowTime | int | m_nEnterWindowTime |
| CPlayerObj+0x2fc8 | 0x4CA0 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x4CB4 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x4CD0 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x4CD1 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x4DA0 | PhotoMode.Settings.CameraRollParam | PhotoMode.MaterialParam | m_pCameraRollParam |
| CPlayerObj+0x2fc8 | 0x4DA8 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x4DB1 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4DB2 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x4DB3 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4E08 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x4E1C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x4E38 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x4E39 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x4F08 | PhotoMode.Settings.CameraFOVParam | PhotoMode.MaterialParam | m_pCameraFOVParam |
| CPlayerObj+0x2fc8 | 0x4F10 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x4F19 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x4F1A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x4F1B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x5010 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x5024 | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x5040 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x5041 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x5110 | PhotoMode.Settings.FocusDistanceParam | PhotoMode.MaterialParam | m_pFocusDistanceParam |
| CPlayerObj+0x2fc8 | 0x5118 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x5121 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x5122 | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x5123 | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fc8 | 0x5178 | PhotoMode.MaterialParam.SpringValue | PhotoMode.SpringValue |  |
| CPlayerObj+0x2fc8 | 0x518C | PhotoMode.SpringValue.Smooth | float |  |
| CPlayerObj+0x2fc8 | 0x51A8 | PhotoMode.SpringValue.Rotation | bool |  |
| CPlayerObj+0x2fc8 | 0x51A9 | PhotoMode.SpringValue.WrapAngle | bool |  |
| CPlayerObj+0x2fc8 | 0x5278 | PhotoMode.Settings.BlurIntensityParam | PhotoMode.MaterialParam | m_pBlurIntensityParam |
| CPlayerObj+0x2fc8 | 0x5280 | PhotoMode.MaterialParam.DisplayScale | float |  |
| CPlayerObj+0x2fc8 | 0x5289 | PhotoMode.MaterialParam.ShowRange | bool |  |
| CPlayerObj+0x2fc8 | 0x528A | PhotoMode.MaterialParam.ShowValue | bool |  |
| CPlayerObj+0x2fc8 | 0x528B | PhotoMode.MaterialParam.SwapRange | bool |  |
| CPlayerObj+0x2fe8 | 0x10 | Camera.BehaviorPicker.BehaviorRuleset | Camera.BehaviorRuleList | m_pBehaviorRuleset |
| CPlayerObj+0x2fe8 | 0x38 | Camera.BehaviorPicker.DefaultBehavior | Camera.Behavior | m_pDefaultBehavior |
| CPlayerObj+0x2fe8 | 0x40 | Camera.BehaviorPicker.SpectatorBehavior | Camera.Behavior | m_pSpectatorBehavior |
| CPlayerObj+0x2fe8 | 0x48 | Camera.BaseSettings.DefaultCharacterDissolve | Camera.CharacterDissolve | m_pDefaultCharacterDissolve |
| CPlayerObj+0x3af8 | 0x318 | Interface.NavMarkerType.IconTexture | Texture | m_szIconTexture |
| CWorldUICharacter+0x740 | 0x468 | Combat.Tree.RenderIDSetup | Character.RenderIDSetup | m_pRenderIDSetup |
| CWorldUICharacter+0x740 | 0x494 | Character.RenderID.Value | int |  |
| CWorldUICharacter+0x740 | 0x528 | Faction.HierarchyPreviewTypeStateData.SoundEvent | AudioHook.Key | m_pSoundEvent |
| CWorldUICharacter+0x740 | 0x540 | Faction.HierarchyPreviewTypeStateData.MaterialState | Combat.MaterialState | m_pMaterialState |
| CWorldUICharacter+0x740 | 0x548 | Faction.HierarchyPreviewTypeStateData.FXSetup | WorldUI.InteractableFXSetup | m_pFXSetup |
| CWorldUICharacter+0x760 | 0x238 | Faction.HierarchyPreviewTypeModelSwapData.RevealFX | Client.ClientFXSequence | m_pRevealFX |
| CWorldUICollectible+0x200 | 0x468 | Combat.Tree.RenderIDSetup | Character.RenderIDSetup | m_pRenderIDSetup |
| CWorldUICollectible+0x200 | 0x494 | Character.RenderID.Value | int |  |
| CWorldUICollectible+0x200 | 0x528 | Faction.HierarchyPreviewTypeStateData.SoundEvent | AudioHook.Key | m_pSoundEvent |
| CWorldUICollectible+0x200 | 0x540 | Faction.HierarchyPreviewTypeStateData.MaterialState | Combat.MaterialState | m_pMaterialState |
| CWorldUICollectible+0x200 | 0x548 | Faction.HierarchyPreviewTypeStateData.FXSetup | WorldUI.InteractableFXSetup | m_pFXSetup |
| CWorldUICollectible+0x218 | 0x170 | Faction.HierarchyPreviewTypeModelSwapData.RevealFX | Client.ClientFXSequence | m_pRevealFX |
| CWorldUIGarrison+0x1d8 | 0x468 | Combat.Tree.RenderIDSetup | Character.RenderIDSetup | m_pRenderIDSetup |
| CWorldUIGarrison+0x1d8 | 0x494 | Character.RenderID.Value | int |  |
| CWorldUIGarrison+0x1d8 | 0x528 | Faction.HierarchyPreviewTypeStateData.SoundEvent | AudioHook.Key | m_pSoundEvent |
| CWorldUIGarrison+0x1d8 | 0x540 | Faction.HierarchyPreviewTypeStateData.MaterialState | Combat.MaterialState | m_pMaterialState |
| CWorldUIGarrison+0x1d8 | 0x548 | Faction.HierarchyPreviewTypeStateData.FXSetup | WorldUI.InteractableFXSetup | m_pFXSetup |
| CWorldUIStash+0x1d8 | 0x468 | Combat.Tree.RenderIDSetup | Character.RenderIDSetup | m_pRenderIDSetup |
| CWorldUIStash+0x1d8 | 0x494 | Character.RenderID.Value | int |  |
| CWorldUIStash+0x1d8 | 0x528 | Faction.HierarchyPreviewTypeStateData.SoundEvent | AudioHook.Key | m_pSoundEvent |
| CWorldUIStash+0x1d8 | 0x540 | Faction.HierarchyPreviewTypeStateData.MaterialState | Combat.MaterialState | m_pMaterialState |
| CWorldUIStash+0x1d8 | 0x548 | Faction.HierarchyPreviewTypeStateData.FXSetup | WorldUI.InteractableFXSetup | m_pFXSetup |
| CharacterProp+0x400 | 0x48 | Character.Models.Skeletons.TrackerNodes.AimerIsObjectRelative | bool | m_bAimerIsObjectRelative |
| CombatProp+0x4b0 | 0x4C8 | Combat.Trap.LimitGroup | Combat.TrapLimitGroup | m_pLimitGroup |
| CombatProp+0x4b0 | 0x5E0 | Combat.Trap.TrapFXSequence | Client.ClientFXSequence | m_pTrapFXSequence |
| CombatProp+0x4b0 | 0x6F8 | Combat.Trap.PropFXSequence | Client.ClientFXSequence | m_pPropFXSequence |
| FireStreamEffectPreviewer+0x128 | 0x120 | Fire.FireStreamFX.ImpactFlameDelay | int | m_nImpactFlameDelay |
| FireStreamEffectPreviewer+0x128 | 0x124 | Fire.FireStreamFX.Distance | float | m_fDistance |
| FireStreamEffectPreviewer+0x128 | 0x12B | Fire.FireStreamFX.ImpactFXUseSurfaceNormal | bool | m_bImpactFXUseSurfaceNormal |
| GameModeChangeTrigger+0x148 | 0x38 | GameModes.NavMarker | Interface.NavMarkerType | m_pNavMarker |
| GameModeChangeTrigger+0x148 | 0xE0 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| NPC+0x2c70 | 0x7C | AI.TargetSelects.UseSuperJumpAgainstPlayer | bool | m_bUseSuperJumpAgainstPlayer |
| NPC+0x2ce8 | 0x440 | AI.CharacterTypes.TargetSelectSet | AI.TargetSelectSets | m_pTargetSelectSet |
| NPC+0x2ce8 | 0x7A8 | AI.CharacterTypes.DispatchConfig | AI.DispatchConfig | m_pDispatchConfig |
| NPC+0x2cf0 | 0x1AC | AI.Alertness.Level.UseSneakingPerceptionDistanceFactor | bool | m_bUseSneakingPerceptionDistanceFactor |
| NPC+0x2cf0 | 0x1B0 | AI.Perception.Duration.RecognizeDuration | float | m_fRecognizeDuration |
| NPC+0x2cf0 | 0x1B4 | AI.Perception.Duration.SurpriseDuration | float | m_fSurpriseDuration |
| NPC+0x2cf0 | 0x1B8 | AI.Perception.Duration.PerceiveDuration | float | m_fPerceiveDuration |
| NPC+0x2cf0 | 0x1BC | AI.Perception.Duration.GlimpseDuration | float | m_fGlimpseDuration |
| NPC+0x2cf0 | 0x1C0 | AI.Perception.Duration.TargetVisiblePersistence | float | m_fTargetVisiblePersistence |
| NPC+0x2cf0 | 0x1C4 | AI.Perception.Duration.TargetedVisiblePersistence | float | m_fTargetedVisiblePersistence |
| NPC+0x2cf8 | 0x34 | PathSystem.ConnectionGeneration.MaximumUsageTime | float |  |
| NPC+0x2cf8 | 0x68 | PathSystem.ConnectionGeneration.ExpectedMoveState | PathSystem.MoveStates |  |
| NPC+0x2cf8 | 0xBC | PathSystem.ConnectionGeneration.MaximumUsageTime | float |  |
| NPC+0x2cf8 | 0xF0 | PathSystem.ConnectionGeneration.ExpectedMoveState | PathSystem.MoveStates |  |
| NPC+0x2cf8 | 0x134 | PathSystem.ConnectionGeneration.MaximumUsageTime | float |  |
| NPC+0x2cf8 | 0x268 | PathSystem.DynamicOffMeshLinkType.ReachCondition | EDOMLReachCondition | m_eReachCondition |
| NPC+0x2cf8 | 0x270 | PathSystem.DynamicOffMeshLinkType.DesiredMoveState | PathSystem.MoveStates | m_pDesiredMoveState |
| NPC+0x2d08 | 0x8 | AI.CharacterTypes.MoraleProfile | AI.Morale.Profile | m_pMoraleProfile |
| NPC+0x2d20 | 0xA8 | AI.Talk.BeckonAudioPrompt | AudioHook.Key | m_pBeckonAudioPrompt |
| NPC+0x2d30 | 0xED | AI.LeadPlayer.AllowRepathing | bool | m_bAllowRepathing |
| Quest+0x190 | 0x0 | Quest.ObjectivePickerEntry.Objective | Quest.Objective | m_pObjective |
| Quest+0x190 | 0x1C | Quest.Objective.InitialProgress | int | m_nInitialProgress |
| Quest+0x190 | 0x1E | Quest.Objective.CompleteProgress | int | m_nCompleteProgress |
| Quest+0x190 | 0x21 | Quest.Objective.Required | bool | m_bRequired |
| Quest+0x1d0 | 0x430 | Combat.Tree.CharacterType | Combat.CharacterType | m_pCharacterType |
| Quest+0x440 | 0x28 | Quest.Quest.XPReward | Combat.XPEventQuest | m_pXPReward |
| ResurrectionTower+0x178 | 0x60 | Region.ResurrectionTowerSetup.TowerMaterialControllerSetup | Combat.MaterialOverrideSetup | m_pTowerMaterialControllerSetup |
| SpiderObject+0x798 | 0x1E8 | Character.RenderID.Value | int |  |
| WorldFocusPuzzle+0x140 | 0x394 | WorldPuzzle.Focus.SolutionHoldTime | float | m_fSolutionHoldTime |
| WorldMapNavMarker+0x120 | 0x38 | Region.PointOfInterest.NavMarker, Region.ZoneInfoNode.NavMarker, WorldUI.Store.NavMarker | Interface.NavMarkerType | m_pNavMarker |
| WorldMapNavMarker+0x120 | 0xE0 | Interface.NavMarkerType.DefaultMapTarget | Interface.MapDisplay.Targets | m_pDefaultMapTarget |
| WorldUIMenuManager+0x340 | 0x4AC | Faction.HierarchyMenuSetup.FidgetGlobalStartDelay | float | m_fFidgetGlobalStartDelay |
| WorldUIMenuManager+0x340 | 0xFD8 | Faction.Global.HierarchyMenuSetup | Faction.HierarchyMenuSetup | m_pHierarchyMenuSetup |

CONTROL: members another rule names that a setting fills too (2, 2 of them by the same words):

- AISpawnVolume.m_nLayout: AI.SpawnVolume.Layout
- CombatProp.m_pDefaultState: Combat.Prop.DefaultState

## Pointers to records of the database (519: 484 to 209 types, 35 to a type not known)

Each is handed to getters of a record type on every build, or a setting that declares the type of record it leads to is stored there, or the game's own search for a setting is handed it (roadmap 3.15, sdkgen/recordtypes.py): it is declared as a pointer to that type's struct (`include/sow/db/`), or to a `db::Record`. CONTROL: at 132 a getter and a setting both show a type.

| Class, or the pointer to the object | Offset | Type | Shown by |
| --- | --- | --- | --- |
| AINodeAnimatedAttack | 0x2B8 | Combat.CharacterType/CharacterType | a record of the category Combat/CharacterType is stored in it |
| AINodeAttackFixedTarget | 0x2B8 | Combat.CharacterType/CharacterType | a record of the category Combat/CharacterType is stored in it |
| AINodeBattle | 0x2F0 | FortAssault.Side/Side | the setting AI.BattleNodeSetup.OffensiveSide is stored in it |
| AINodeBattle | 0x328 | FortAssault.Side/Side | the setting AI.BattleNodeSetup.DefensiveSide is stored in it |
| AINodeBattle | 0x368 | AI.SpawnAmbientNodeTag/SpawnAmbientNodeTag | a record of the category AI/SpawnAmbient/NodeTags is stored in it |
| AINodeBattle | 0x3A0 | AI.SpawnAmbientNodeTag/SpawnAmbientNodeTag | a record of the category AI/SpawnAmbient/NodeTags is stored in it |
| AINodeBattle | 0x578 | AI.BattleNodeSetup/BattleNodeSetup | a getter of its settings is handed it |
| AINodeBattle | 0x580 | AI.BattleNodeCapture/BattleNodeCapture | a getter of its settings is handed it |
| AINodeBattle | 0x588 | Quest.JobList/JobList | a record of the category Quest/Jobs/List is stored in it |
| AINodeBattle | 0x5A0 | Interface.BannerPendingData/BannerPendingData | a record of the category Interface/BannerPendingData is stored in it |
| AINodeBattle | 0x5B0 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| AINodeBattle+0x570 | 0x38 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| AINodeBattle+0x570 | 0xE0 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| AINodeDetour | 0x318 | AI.Detours/Detours | a record of the category AI/Detours is stored in it |
| AINodeFixedArcher | 0x380 | Combat.CharacterType/CharacterType | a record of the category Combat/CharacterType is stored in it |
| AINodeFixedArcher | 0x388 | AI.FixedArcherSetup/FixedArcherSetup | a getter of its settings is handed it |
| AINodeRangedAttack | 0x2B8 | Combat.CharacterType/CharacterType | a record of the category Combat/CharacterType is stored in it |
| AINodeSet | 0x140 | AI.SmartObjects/SmartObjects | a record of the category AI/SmartObjects is stored in it |
| AINodeSet | 0x148 | AI.SmartObjectPicker/SmartObjectPicker | a record of the category AI/SmartObjectPicker is stored in it |
| AINodeSet | 0x150 | not known | only records are stored in it, those of the category AI/SpawnAmbient/AutoNodeTag |
| AINodeSet | 0x158 | AI.SpawnAmbientNodeTag/SpawnAmbientNodeTag | a record of the category AI/SpawnAmbient/NodeTags is stored in it |
| AINodeSmartObject | 0x248 | AI.SmartObjects/SmartObjects | a getter of its settings is handed it |
| AINodeSmartObject | 0x250 | AI.SmartObjectPicker/SmartObjectPicker | a getter of its settings is handed it |
| AISpawnCloset | 0x1B8 | ReferencedAssets.Animation/Animation | a record of the category ReferencedAssets/Animation is stored in it |
| AISpawnCloset | 0x1C0 | ReferencedAssets.Animation/Animation | a record of the category ReferencedAssets/Animation is stored in it |
| AISpawnCloset | 0x1F8 | FortAssault.Side/Side | a record of the category FortAssault/Side is stored in it |
| AISpawnCloset | 0x200 | FortAssault.Side/Side | a record of the category FortAssault/Side is stored in it |
| AISpawnCloset | 0x208 | AI.SmartObjects/SmartObjects | a record of the category AI/SmartObjects is stored in it |
| AISpawnCloset+0x1c8 | 0x0 | not known | getters of a record's settings are handed those of one list or more |
| AISpawnVolume | 0x168 | AI.SpawnVolume/SpawnVolume | a getter of its settings is handed it |
| AISpawnerAmbientBase | 0x158 | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |
| AISpawnerAmbientBase | 0x160 | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | a getter of its settings is handed it |
| AISpawnerAmbientBase | 0x168 | AI.SpawnAmbientPredicate/SpawnAmbientPredicate | a record of the category AI/SpawnAmbient/Predicates is stored in it |
| AISpawnerAmbientBase | 0x170 | not known | only records are stored in it, those of the category AI/SpawnAmbient/AutoNodeTag |
| AISpawnerAmbientBase | 0x178 | FortAssault.Side/Side | a record of the category FortAssault/Side is stored in it |
| AISpawnerAmbientBase | 0x180 | FortAssault.Stage/Stage | a record of the category FortAssault/Stage is stored in it |
| AISpawnerAmbientBase | 0x188 | FortAssault.SpawnTag/SpawnTag | a record of the category FortAssault/SpawnTag is stored in it |
| AISpawnerAmbientBase | 0x190 | FortAssault.StageList/StageList | a record of the category FortAssault/StageList is stored in it |
| AISpawnerAmbientBase | 0x198 | Inventory.Transform/Transform | a getter of its settings is handed it |
| AISpawnerAmbientBase+0x130 | 0x0 | AI.SpawnAmbientArea/SpawnAmbientArea | a getter of its settings is handed it |
| AISpawnerAmbientGangMember | 0x1F8 | AI.SpawnAmbientAIType/SpawnAmbientAIType | a record of the category AI/SpawnAmbient/AITypes is stored in it |
| AISpawnerAmbientGangSimEvent | 0x1C0 | AI.SpawnAmbientAIType/SpawnAmbientAIType | a getter of its settings is handed it |
| AISpawnerAmbientLocation | 0x1C0 | AI.SpawnAmbientLocation/SpawnAmbientLocation | a record of the category AI/SpawnAmbient/Locations is stored in it |
| AISpawnerAmbientNemesis | 0x1D8 | Faction.Definition/Definition | a getter of its settings is handed it |
| AISpawnerAmbientNormal | 0x1C0 | AI.SpawnAmbientAIType/SpawnAmbientAIType | a getter of its settings is handed it |
| AISpawnerAmbientQuestJob | 0x1C0 | Quest.Job/Job | a getter of its settings is handed it |
| AISpawnerAmbientQuestJob | 0x1C8 | Quest.JobGroup/JobGroup | a record of the category Quest/Jobs/Group is stored in it |
| AISpawnerAmbientQuestJobNormal | 0x1C0 | Quest.Job/Job | a record of the category Quest/Jobs/Definition is stored in it |
| AISpawnerAmbientQuestJobNormal | 0x1C8 | AI.SpawnAmbientAIType/SpawnAmbientAIType | a getter of its settings is handed it |
| AISpawnerAmbientQuestPreset | 0x1C0 | not known | only records are stored in it, those of the category Faction/PresetMembers |
| AISpawnerAmbientRow | 0x1C0 | Faction.Row/Row | a record of the category Faction/Rows is stored in it |
| AISpawnerAmbientRow | 0x1C8 | Combat.Bool/Bool | a getter of its settings is handed it |
| AISpawnerAmbientSet | 0x168 | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | a getter of its settings is handed it |
| AISpawnerAmbientSet | 0x178 | AI.SpawnAmbientPredicate/SpawnAmbientPredicate | a record of the category AI/SpawnAmbient/Predicates is stored in it |
| AISpawnerAmbientSet | 0x188 | AI.SpawnAmbientRemoval/SpawnAmbientRemoval | a record of the category AI/SpawnAmbient/Removal is stored in it |
| AISpawnerAmbientSet | 0x190 | AI.DispatchConfig/DispatchConfig | a record of the category AI/DispatchConfig is stored in it |
| AISpawnerAmbientSet | 0x1B0 | not known | the game's search for a setting is handed it |
| AISpawnerAmbientSet | 0x1B8 | AI.SpawnScenarioSetup/SpawnScenarioSetup | a getter of its settings is handed it |
| AISpawnerAmbientSet | 0x1C0 | not known | only records are stored in it, those of the category AI/SpawnAmbient/SpawnScenarioCategory |
| AISpawnerAmbientSet | 0x270 | Faction.TraitSpawnerHijack/TraitSpawnerHijack | a record of the category Faction/Traits/SpawnerHijack is stored in it |
| AISpawnerAmbientSet | 0x2D8 | not known | only records are stored in it, those of the category AI/SpawnAmbient/AutoNodeTag |
| AISpawnerAmbientSocial | 0x1C0 | not known | only records are stored in it, those of the category Combat/Predicates/CharacterType |
| AISpawnerVignetteSet | 0x310 | AI.GatherParams/GatherParams | a getter of its settings is handed it |
| AlarmAreaListener | 0x130 | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | a getter of its settings is handed it |
| AnimatedCameraAnchor | 0x188 | Model/Model | a getter of its settings is handed it |
| AtmosphereLinear | 0x190 | Weather.Context/Context | a record of the category Weather/Contexts/Context is stored in it |
| AtmosphereSpatialBlend | 0x1A8 | Weather.Context/Context | a record of the category Weather/Contexts/Context is stored in it |
| AtmosphereVolume | 0x158 | Weather.Context/Context | a record of the category Weather/Contexts/Context is stored in it |
| AvianMarker | 0x140 | Avian.Definition/Definition | a getter of its settings is handed it |
| AvianMarker | 0x188 | Character.RenderIDSetup/RenderIDSetup | the setting Avian.Definition.RenderIDSetup is stored in it |
| AvianObject | 0x128 | Model/Model | a getter of its settings is handed it |
| AvianObject | 0x198 | Model/Model | a getter of its settings is handed it |
| AvianObject | 0x398 | Avian.Definition/Definition | a getter of its settings is handed it |
| AvianObject | 0x500 | Combat.Attack/Attack | a getter of its settings is handed it |
| AvianObject | 0x508 | Combat.Node/Node | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0x58 | Combat.Tree/Tree | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0x60 | Combat.CharacterType/CharacterType | the setting Combat.Tree.CharacterType is stored in it |
| AvianObject+0x4d0 | 0x68 | FXLookup.Key/Key | the setting Combat.Buff.OverrideFXLookupKey is stored in it |
| AvianObject+0x4d0 | 0xD8 | Combat.Node/Node | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0xE0 | Combat.Attack/Attack | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0xE8 | CombatAttackAnimOverride/CombatAttackAnimOverride | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0x438 | Combat.BuffPlayerStateListener/BuffPlayerStateListener | the setting Combat.Buff.PlayerStateListener is stored in it |
| AvianObject+0x4d0 | 0x490 | not known | only records are stored in it, those of the category Combat/BehaviorState |
| AvianObject+0x4d0 | 0x500 | Combat.MeleeFX/MeleeFX | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0x520 | Combat.SequenceFX/SequenceFX | the setting CombatAttackPostData.SequenceFX is stored in it |
| AvianObject+0x4d0 | 0x560 | Combat.PlayerWeaponMode/PlayerWeaponMode | a getter of its settings is handed it |
| AvianObject+0x4d0 | 0x658 | Combat.CounterType/CounterType | a getter of its settings is handed it |
| BaseClass | 0x50 | not known | the game's search for a setting is handed it |
| CAnimatedExtra | 0x1D8 | Model/Model | a getter of its settings is handed it |
| CAnimatedExtra | 0x3C8 | AnimatedExtra.Object/Object | a getter of its settings is handed it |
| CAnimatedExtra | 0x3D0 | Model/Model | a getter of its settings is handed it |
| CAnimatedExtra+0x3e0 | 0xD0 | Client.ClientFXSequence/ClientFXSequence | the setting AnimatedExtra.Object.PersistentFX is stored in it |
| CBehaviorVisualization | 0x7F8 | Model/Model | the setting Character.Models.ModelRecord is stored in it |
| CBehaviorVisualization | 0xF598 | Model/Model | a getter of its settings is handed it |
| CBehaviorVisualization | 0xF788 | not known | the game's search for a setting is handed it |
| CCharacter | 0xF88 | AI.CharacterTypes/CharacterTypes | the setting Character.Models.AIName is stored in it |
| CCharacter | 0x1B08 | Ragdoll.Brain/Brain | a getter of its settings is handed it |
| CCharacter | 0x1B10 | Ragdoll.Config/Config | the setting Character.Models.RagdollConfig is stored in it |
| CCharacter | 0x1B18 | not known | the game's search for a setting is handed it |
| CCharacter | 0x1B30 | Ragdoll.Behavior/Behavior | a getter of its settings is handed it |
| CCharacter | 0x1B48 | Ragdoll.Sequence/Sequence | a getter of its settings is handed it |
| CCharacter | 0x1DF8 | not known | the game's search for a setting is handed it |
| CCharacter | 0x1E00 | Character.BodyCleanup/BodyCleanup | a getter of its settings is handed it |
| CCharacter | 0x1E08 | Client.ClientFXSequence/ClientFXSequence | the setting Character.BodyCleanup.RemoveBodyFxSequence is stored in it |
| CCharacter | 0x2128 | AI.CharacterTypes/CharacterTypes | a getter of its settings is handed it |
| CCharacter | 0x2130 | AI.Perception.TargetTypes/PerceptionTargetType | the setting AI.CharacterTypes.PerceptionTarget is stored in it |
| CCharacter | 0x2158 | Server.NPCBundle/NPCBundle | the setting Character.Models.Bundle is stored in it |
| CCharacter | 0x2390 | Interface.NavMarkerType/NavMarkerType | a record of the category Interface/NavMarkerTypes is stored in it |
| CCharacter | 0x2398 | Quest.Quest/Quest | a record of the category Quest/Quests is stored in it |
| CCharacter | 0x23A0 | Interface.NavMarkerCharacterData.Override/NavMarkerCharacterOverride | a record of the category Interface/NavMarkerCharacterData/Override is stored in it |
| CCharacter | 0x2438 | not known | the game's search for a setting is handed it |
| CCharacter | 0x2450 | Surface.AnimImpact/AnimImpact | a getter of its settings is handed it |
| CCharacter | 0x24A8 | Model.MaterialSet/MaterialSet | the setting Character.BodyCleanup.MaterialSet is stored in it |
| CCharacter | 0x25D0 | Combat.MountData/MountData | a getter of its settings is handed it |
| CCharacter | 0x25D8 | Combat.TypeOfAttack/TypeOfAttack | the setting Combat.MountData.MountDiedAttackType is stored in it |
| CCharacter | 0x25E0 | Tags/Tags | the setting Character.Models.MountedStateTag is stored in it |
| CCharacter | 0x26F0 | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |
| CCharacter | 0x26F8 | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | a getter of its settings is handed it |
| CCharacter | 0x2708 | not known | the game's search for a setting is handed it |
| CCharacter | 0x2B30 | Character.Models/Models | a getter of its settings is handed it |
| CCharacter | 0x2B38 | Character.StateTagVolume/StateTagVolume | the setting Character.Models.StateTagVolume is stored in it |
| CCharacter | 0x2B40 | Character.StateTagVolume/StateTagVolume | a record of the category Character/StateTagVolume is stored in it |
| CCharacter | 0x2B98 | Faction.GruntTrait/GruntTrait | a getter of its settings is handed it |
| CCharacter+0x22b0 | 0x68 | Model/Model | the setting WorldUI.Garrison.BaseModel is stored in it |
| CCharacter+0x2340 | 0xA0 | Character.Models/Models | a getter of its settings is handed it |
| CCharacter+0x2340 | 0xA8 | Model.SimpleModel/SimpleModel | the setting Character.Models.SimpleModel is stored in it |
| CCharacter+0x2380 | 0x38 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| CCharacter+0x2380 | 0xE0 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| CCharacter+0x23c0 | 0x38 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| CCharacter+0x23c0 | 0xE0 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| CCharacter+0x23d0 | 0x38 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| CCharacter+0x23d0 | 0xE0 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| CCharacterVisualization | 0x1D0 | Model/Model | a getter of its settings is handed it |
| CCharacterVisualization+0x410 | 0x960 | Character.Models/Models | a getter of its settings is handed it |
| CClientCinematicEffectSeq | 0x210 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| CClientCinematicModel | 0x350 | Combat.Tree/Tree | a getter of its settings is handed it |
| CClientCinematicModel+0x2e8 | 0xC8 | Combat.SeverSetup/SeverSetup | a getter of its settings is handed it |
| CClientModelBase | 0x150 | Model/Model | a getter of its settings is handed it |
| CGlyphItemModel | 0x1F0 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| CGlyphItemModel | 0x2F8 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| CGlyphItemModel | 0x3A0 | Model/Model | a getter of its settings is handed it |
| CGlyphItemModel | 0x5B8 | Model/Model | a getter of its settings is handed it |
| CPlayerObj | 0x2ED8 | Character.Models/Models | a getter of its settings is handed it |
| CPlayerObj | 0x39A0 | not known | the game's search for a setting is handed it |
| CPlayerObj | 0x39B8 | PathSystem.Shapes/Shapes | the setting PathSystem.QueryProfiles.Shape is stored in it |
| CPlayerObj | 0x39C0 | PathSystem.Shapes/Shapes | the setting PathSystem.QueryProfiles.Shape is stored in it |
| CPlayerObj | 0x39C8 | PathSystem.ObstacleExclusionSets/ObstacleExclusionSets | the setting PathSystem.QueryProfiles.ObstacleExclusionSet is stored in it |
| CPlayerObj | 0x3AD0 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| CPlayerObj | 0x3B78 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| CPlayerObj+0x2f88 | 0x548 | Client.PlayerMovement/PlayerMovement | a getter of its settings is handed it |
| CPlayerObj+0x2f98 | 0x70 | Interface.Tutorial.Gameplay/Tutorial_Gameplay | a getter of its settings is handed it |
| CPlayerObj+0x2f98 | 0x78 | Interface.Tutorial.Pausing/Tutorial_Pausing | a getter of its settings is handed it |
| CPlayerObj+0x2f98 | 0xD8 | Interface.Tutorial.Pausing/Tutorial_Pausing | a record of the category Interface/Tutorial/Pausing is stored in it |
| CPlayerObj+0x2fa0 | 0x228 | Combat.Tree/Tree | a getter of its settings is handed it |
| CPlayerObj+0x2fa0 | 0x658 | Combat.Target/Target | a getter of its settings is handed it |
| CPlayerObj+0x2fa0 | 0xC48 | Combat.HintList/HintList | a getter of its settings is handed it |
| CPlayerObj+0x2fa0 | 0xEF0 | Combat.Tree/Tree | a getter of its settings is handed it |
| CPlayerObj+0x2fa0 | 0xEF8 | Combat.Node/Node | a getter of its settings is handed it |
| CPlayerObj+0x2fa8 | 0x28 | Client.VisionMode/VisionMode | a getter of its settings is handed it |
| CPlayerObj+0x2fc0 | 0xF8 | Presentation.Settings/Settings | a getter of its settings is handed it |
| CPlayerObj+0x2fc0 | 0x178 | Presentation.ActorID/ActorID | the setting Presentation.Settings.PlayerActorID is stored in it |
| CPlayerObj+0x2fc0 | 0x180 | Presentation.ActorID/ActorID | the setting Presentation.Settings.TargetActorID is stored in it |
| CPlayerObj+0x2fc0 | 0x188 | Presentation.ActorID/ActorID | the setting Presentation.Settings.SourceActorID is stored in it |
| CPlayerObj+0x2fc0 | 0x190 | Presentation.ActorID/ActorID | the setting Presentation.Settings.PlayerMountActorID is stored in it |
| CPlayerObj+0x2fc0 | 0x1B0 | Presentation.Relay/Relay | the setting Presentation.Settings.RecitalRelay is stored in it |
| CPlayerObj+0x2fc0 | 0x1B8 | Presentation.Event/Event | the setting Presentation.Settings.RelayStubEvent is stored in it |
| CPlayerObj+0x2fc0 | 0x1D0 | Presentation.TargetSettings/TargetSettings | the setting Presentation.Settings.TargetSettings is stored in it |
| CPlayerObj+0x2fc0 | 0x3B8 | Presentation.IdentifySettings/IdentifySettings | a getter of its settings is handed it |
| CPlayerObj+0x2fc0 | 0x428 | Combat.Prompt/Prompt | the setting Presentation.IdentifySettings.InputPrompt is stored in it |
| CPlayerObj+0x2fc0 | 0x430 | Presentation.SequencePredicate/SequencePredicate | the setting Combat.Tree.IdentifyContextPredicate is stored in it |
| CPlayerObj+0x2fc0 | 0x438 | Presentation.ObjectPredicate/ObjectPredicate | the setting Presentation.IdentifySettings.TargetPredicate is stored in it |
| CPlayerObj+0x2fc0 | 0x440 | Interface.NavMarkerType/NavMarkerType | the setting Presentation.IdentifySettings.PrimaryMarker is stored in it |
| CPlayerObj+0x2fc0 | 0x448 | Interface.NavMarkerType/NavMarkerType | the setting Presentation.IdentifySettings.SecondaryMarker is stored in it |
| CPlayerObj+0x2fc0 | 0x450 | not known | only records are stored in it, that of the setting Presentation.IdentifySettings.OnMarkedTarget |
| CPlayerObj+0x2fc0 | 0x458 | Profile.CommandSet/CommandSet | the setting Presentation.IdentifySettings.CommandSet is stored in it |
| CPlayerObj+0x2fc0 | 0x460 | Presentation.Event/Event | the setting Presentation.IdentifySettings.FirstEvent is stored in it |
| CPlayerObj+0x2fc0 | 0x468 | Presentation.Event/Event | the setting Presentation.IdentifySettings.CycleEvent is stored in it |
| CPlayerObj+0x2fc8 | 0x50 | PhotoMode.Settings/Settings | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x60 | PhotoMode.ApertureSet/ApertureSet | the setting PhotoMode.Settings.Apertures is stored in it |
| CPlayerObj+0x2fc8 | 0x70 | SlowMo/SlowMo | the setting PhotoMode.Settings.SlowMo is stored in it |
| CPlayerObj+0x2fc8 | 0x4F0 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x598 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x940 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.Settings.CameraDistance is stored in it |
| CPlayerObj+0x2fc8 | 0x978 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.Settings.CameraStrafe is stored in it |
| CPlayerObj+0x2fc8 | 0x9B0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.Settings.CameraPedestal is stored in it |
| CPlayerObj+0x2fc8 | 0xB28 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0xB30 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0xEC0 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0xEC8 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x1258 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x1260 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x15F0 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x15F8 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x1988 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x1990 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x1D20 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x1D28 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x20B8 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x20C0 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x2450 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x2458 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x27E8 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x27F0 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x2B80 | PhotoMode.MaterialSet/MaterialSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x2B88 | PhotoMode.Settings/Settings | a record of the category PhotoMode/Settings is stored in it |
| CPlayerObj+0x2fc8 | 0x2EF8 | PhotoMode.FacialAnimSet/FacialAnimSet | a getter of its settings is handed it |
| CPlayerObj+0x2fc8 | 0x3088 | PhotoMode.ElementSet/ElementSet | the setting PhotoMode.Settings.Logos is stored in it |
| CPlayerObj+0x2fc8 | 0x30A0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.ElementSet.PositionSpring is stored in it |
| CPlayerObj+0x2fc8 | 0x30D8 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.ElementSet.PositionSpring is stored in it |
| CPlayerObj+0x2fc8 | 0x3178 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x3278 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ScaleParam is stored in it |
| CPlayerObj+0x2fc8 | 0x32E0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x33E0 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.RotationParam is stored in it |
| CPlayerObj+0x2fc8 | 0x3448 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x3548 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.OpacityParam is stored in it |
| CPlayerObj+0x2fc8 | 0x35B0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x36B0 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ColorHueParam is stored in it |
| CPlayerObj+0x2fc8 | 0x3718 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x3818 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ColorSaturationParam is stored in it |
| CPlayerObj+0x2fc8 | 0x3880 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x3980 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ColorValueParam is stored in it |
| CPlayerObj+0x2fc8 | 0x3C30 | PhotoMode.ElementSet/ElementSet | the setting PhotoMode.Settings.Stickers is stored in it |
| CPlayerObj+0x2fc8 | 0x3C48 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.ElementSet.PositionSpring is stored in it |
| CPlayerObj+0x2fc8 | 0x3C80 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.ElementSet.PositionSpring is stored in it |
| CPlayerObj+0x2fc8 | 0x3D20 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x3E20 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ScaleParam is stored in it |
| CPlayerObj+0x2fc8 | 0x3E88 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x3F88 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.RotationParam is stored in it |
| CPlayerObj+0x2fc8 | 0x3FF0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x40F0 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.OpacityParam is stored in it |
| CPlayerObj+0x2fc8 | 0x4158 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x4258 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ColorHueParam is stored in it |
| CPlayerObj+0x2fc8 | 0x42C0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x43C0 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ColorSaturationParam is stored in it |
| CPlayerObj+0x2fc8 | 0x4428 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x4528 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.ElementSet.ColorValueParam is stored in it |
| CPlayerObj+0x2fc8 | 0x4CA0 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x4DA0 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.Settings.CameraRollParam is stored in it |
| CPlayerObj+0x2fc8 | 0x4E08 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x4F08 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.Settings.CameraFOVParam is stored in it |
| CPlayerObj+0x2fc8 | 0x5010 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x5110 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.Settings.FocusDistanceParam is stored in it |
| CPlayerObj+0x2fc8 | 0x5178 | PhotoMode.SpringValue/SpringValue | the setting PhotoMode.MaterialParam.SpringValue is stored in it |
| CPlayerObj+0x2fc8 | 0x5278 | PhotoMode.MaterialParam/MaterialParam | the setting PhotoMode.Settings.BlurIntensityParam is stored in it |
| CPlayerObj+0x2fe8 | 0x8 | Camera.BehaviorPicker/BehaviorPicker | a getter of its settings is handed it |
| CPlayerObj+0x2fe8 | 0x10 | Camera.BehaviorRuleList/BehaviorRuleList | the setting Camera.BehaviorPicker.BehaviorRuleset is stored in it |
| CPlayerObj+0x2fe8 | 0x30 | Camera.Behavior/Behavior | a getter of its settings is handed it |
| CPlayerObj+0x2fe8 | 0x38 | Camera.Behavior/Behavior | the setting Camera.BehaviorPicker.DefaultBehavior is stored in it |
| CPlayerObj+0x2fe8 | 0x40 | Camera.Behavior/Behavior | the setting Camera.BehaviorPicker.SpectatorBehavior is stored in it |
| CPlayerObj+0x2fe8 | 0x48 | Camera.CharacterDissolve/CharacterDissolve | the setting Camera.BaseSettings.DefaultCharacterDissolve is stored in it |
| CPlayerObj+0x2fe8 | 0x50 | Profile.GlobalOptions/GlobalOptions | a getter of its settings is handed it |
| CPlayerObj+0x3908 | 0xD0 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| CPlayerObj+0x3a50 | 0x548 | Client.PlayerMovement/PlayerMovement | a getter of its settings is handed it |
| CPlayerObj+0x3af8 | 0x2C8 | Quest.Quest/Quest | a record of the category Quest/Quests is stored in it |
| CPlayerObj+0x3af8 | 0x2E0 | Inventory.Item/Item | a record of the category Inventory/Items is stored in it |
| CWorldUICharacter | 0x818 | Model/Model | a getter of its settings is handed it |
| CWorldUICharacter | 0xB18 | WorldUI.Character/Character | a getter of its settings is handed it |
| CWorldUICharacter | 0xB20 | WorldUI.MountingSetup/WorldUIMountingSetup | a getter of its settings is handed it |
| CWorldUICharacter+0x740 | 0x468 | Character.RenderIDSetup/RenderIDSetup | a getter of its settings is handed it |
| CWorldUICharacter+0x740 | 0x528 | AudioHook.Key/Key | the setting Faction.HierarchyPreviewTypeStateData.SoundEvent is stored in it |
| CWorldUICharacter+0x740 | 0x540 | Combat.MaterialState/MaterialState | a getter of its settings is handed it |
| CWorldUICharacter+0x740 | 0x548 | WorldUI.InteractableFXSetup/InteractableFXSetup | the setting Faction.HierarchyPreviewTypeStateData.FXSetup is stored in it |
| CWorldUICharacter+0x760 | 0x238 | Client.ClientFXSequence/ClientFXSequence | the setting Faction.HierarchyPreviewTypeModelSwapData.RevealFX is stored in it |
| CWorldUICollectible | 0x288 | Model/Model | a getter of its settings is handed it |
| CWorldUICollectible | 0x480 | WorldUI.Collectible/Collectible | a getter of its settings is handed it |
| CWorldUICollectible+0x200 | 0x468 | Character.RenderIDSetup/RenderIDSetup | a getter of its settings is handed it |
| CWorldUICollectible+0x200 | 0x528 | AudioHook.Key/Key | the setting Faction.HierarchyPreviewTypeStateData.SoundEvent is stored in it |
| CWorldUICollectible+0x200 | 0x540 | Combat.MaterialState/MaterialState | a getter of its settings is handed it |
| CWorldUICollectible+0x200 | 0x548 | WorldUI.InteractableFXSetup/InteractableFXSetup | the setting Faction.HierarchyPreviewTypeStateData.FXSetup is stored in it |
| CWorldUICollectible+0x210 | 0xD0 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| CWorldUICollectible+0x218 | 0x170 | Client.ClientFXSequence/ClientFXSequence | the setting Faction.HierarchyPreviewTypeModelSwapData.RevealFX is stored in it |
| CWorldUIGarrison | 0x230 | WorldUI.Garrison/WorldUIGarrison | a getter of its settings is handed it |
| CWorldUIGarrison+0x1d8 | 0x468 | Character.RenderIDSetup/RenderIDSetup | a getter of its settings is handed it |
| CWorldUIGarrison+0x1d8 | 0x528 | AudioHook.Key/Key | the setting Faction.HierarchyPreviewTypeStateData.SoundEvent is stored in it |
| CWorldUIGarrison+0x1d8 | 0x540 | Combat.MaterialState/MaterialState | a getter of its settings is handed it |
| CWorldUIGarrison+0x1d8 | 0x548 | WorldUI.InteractableFXSetup/InteractableFXSetup | the setting Faction.HierarchyPreviewTypeStateData.FXSetup is stored in it |
| CWorldUIProductDisplay | 0x248 | WorldUI.ProductDisplay/WorldUIProductDisplay | a getter of its settings is handed it |
| CWorldUIStash | 0x210 | WorldUI.Stash/WorldUIStash | a getter of its settings is handed it |
| CWorldUIStash+0x1d8 | 0x468 | Character.RenderIDSetup/RenderIDSetup | a getter of its settings is handed it |
| CWorldUIStash+0x1d8 | 0x528 | AudioHook.Key/Key | the setting Faction.HierarchyPreviewTypeStateData.SoundEvent is stored in it |
| CWorldUIStash+0x1d8 | 0x540 | Combat.MaterialState/MaterialState | a getter of its settings is handed it |
| CWorldUIStash+0x1d8 | 0x548 | WorldUI.InteractableFXSetup/InteractableFXSetup | the setting Faction.HierarchyPreviewTypeStateData.FXSetup is stored in it |
| Camera | 0x150 | Camera.Transition/Transition | a record of the category Camera/Transition is stored in it |
| Camera | 0x158 | Profile.CommandSet/CommandSet | a record of the category Profile/CommandSets is stored in it |
| Camera | 0x160 | Interface.HUD.State/HUDState | a getter of its settings is handed it |
| Camera | 0x168 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| Camera | 0x240 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| CharacterProp | 0x408 | Character.Models.Skeletons.TrackerNodes/ModelsSkeletonsTrackerNodes | a getter of its settings is handed it |
| CharacterSeverModel | 0x1F8 | not known | the game's search for a setting is handed it |
| CharacterSeverModel | 0x200 | Combat.SeverAction/SeverAction | a getter of its settings is handed it |
| CinemaPlayer | 0x1A0 | Cinematic.Locator/Locator | a record of the category Cinematic/Locator is stored in it |
| CinematicDemoUI+0x128 | 0x8 | Interface.Movies.Events/MovieBaseEvent | records of 5 types are read or stored there (Interface.Movies.Events.BossHealthEvent/MovieBossHealthEvent, Interface.Movies.Events.GameEvent/MovieGameEvent, Interface.Movies.Events.PresentationEvent/MoviePresentationEvent, Interface.Movies.Events.UIVideoElementEvent/UIVideoElementEvent, Interface.Movies.Events.WidgetHUDStateEvent/MovieWidgetHUDStateEvent) |
| CombatAura | 0x140 | not known | only records are stored in it, those of the category Combat/Buffs/Auras |
| CombatExplosion | 0x170 | Combat.AOE/AOE | a getter of its settings is handed it |
| CombatProjectile | 0x2F8 | Inventory.Item/Item | a getter of its settings is handed it |
| CombatProjectile | 0x300 | not known | the game's search for a setting is handed it |
| CombatProjectile | 0x318 | Inventory.RangedWeaponData/RangedWeaponData | a getter of its settings is handed it |
| CombatProjectile+0x1b0 | 0x58 | Combat.Tree/Tree | a getter of its settings is handed it |
| CombatProjectile+0x1b0 | 0xE0 | Combat.Attack/Attack | a getter of its settings is handed it |
| CombatProjectileEmitter | 0x150 | Inventory.Item/Item | a record of the category Inventory/Items is stored in it |
| CombatProp | 0x1B8 | Model/Model | a getter of its settings is handed it |
| CombatProp | 0x378 | Model.MaterialSet/MaterialSet | the setting Combat.CompanionModel.MaterialSet is stored in it |
| CombatProp | 0x380 | Model.MaterialSet/MaterialSet | the setting Combat.CompanionModel.MaterialSet is stored in it |
| CombatProp | 0x4F8 | Combat.AppliedState/AppliedState | a getter of its settings is handed it |
| CombatProp | 0x508 | Combat.Prop/Prop | a getter of its settings is handed it |
| CombatProp | 0x510 | Model/Model | a getter of its settings is handed it |
| CombatProp+0x4b0 | 0x4C0 | Combat.Trap/Trap | a getter of its settings is handed it |
| CombatProp+0x4b0 | 0x4C8 | Combat.TrapLimitGroup/TrapLimitGroup | the setting Combat.Trap.LimitGroup is stored in it |
| CombatProp+0x4b0 | 0x5E0 | Client.ClientFXSequence/ClientFXSequence | the setting Combat.Trap.TrapFXSequence is stored in it |
| CombatProp+0x4b0 | 0x6F8 | Client.ClientFXSequence/ClientFXSequence | the setting Combat.Trap.PropFXSequence is stored in it |
| CombatTeleportPoint | 0x120 | not known | only records are stored in it, those of the category Combat/Teleport/CombatTeleportPointType |
| CombatTrapPlacement | 0x120 | Combat.Trap/Trap | a getter of its settings is handed it |
| CombatTrapPlacement | 0x128 | Character.Alignments/Alignments | a record of the category Character/Alignments is stored in it |
| CombatTrapWorld | 0x190 | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |
| DEBUG_SimpleSpawner | 0x1C0 | AI.SpawnAmbientAIType/SpawnAmbientAIType | a getter of its settings is handed it |
| DynamicObjectGroup | 0x130 | DOG.Setup/Setup | a getter of its settings is handed it |
| DynamicObjectGroup | 0x138 | DOG.ScriptID/ScriptID | a record of the category DynamicObjectGroup/ScriptID is stored in it |
| DynamicObjectGroup | 0x140 | DOG.ScriptID/ScriptID | a record of the category DynamicObjectGroup/ScriptID is stored in it |
| DynamicObjectGroup | 0x148 | DOG.PlacementID/PlacementID | a record of the category DynamicObjectGroup/PlacementID is stored in it |
| DynamicObjectGroup | 0x150 | DOG.VisGroup/VisGroup | a record of the category DynamicObjectGroup/VisGroup is stored in it |
| DynamicObjectGroup | 0x158 | DOG.Tag/Tag | a record of the category DynamicObjectGroup/Tag is stored in it |
| DynamicObjectGroupBrush | 0x1A8 | DOG.BrushSetup/BrushSetup | a getter of its settings is handed it |
| DynamicObjectGroupBrush | 0x1B0 | Combat.VisionModeJam/VisionModeJam | the setting DOG.BrushSetup.VisionModeJamming is stored in it |
| DynamicObjectGroupBrush | 0x1B8 | Inventory.Item/Item | the setting DOG.BrushSetup.RequiredAttackItem is stored in it |
| DynamicObjectGroupBrush | 0x1C0 | Combat.WeaponTypeList/WeaponTypeList | the setting DOG.BrushSetup.RequiredWeaponType is stored in it |
| DynamicObjectGroupPlacement | 0x130 | DOG.PlacementID/PlacementID | a record of the category DynamicObjectGroup/PlacementID is stored in it |
| DynamicObjectGroupState | 0x180 | DOG.StateType/StateType | a record of the category DynamicObjectGroup/StateType is stored in it |
| DynamicOffMeshLink | 0x170 | PathSystem.DynamicOffMeshLinkType/DynamicOffMeshLinkType | a getter of its settings is handed it |
| DynamicOffMeshLink | 0x178 | PathSystem.DynamicOffMeshLinkType/DynamicOffMeshLinkType | a getter of its settings is handed it |
| FactionMemberProp | 0x190 | Model/Model | a getter of its settings is handed it |
| FactionSimEventGauntlet | 0x160 | Faction.SimEventGauntlet/SimEventGauntlet | a record of the category Faction/SimEvent/Gauntlet is stored in it |
| FireProp | 0x130 | Fire.FireProp/FireProp | a getter of its settings is handed it |
| FireStreamEffectPreviewer+0x128 | 0x110 | Fire.FireStreamFX/FireStreamFX | a getter of its settings is handed it |
| FireVolume | 0x130 | PathSystem.ObstacleCosts/ObstacleCosts | a getter of its settings is handed it |
| FireVolume | 0x138 | PathSystem.ObstacleExclusionSetsObstacle/ObstacleExclusionSetsObstacle | the setting Fire.ObstaclePropertiesStruct.IgnoredBy is stored in it |
| FrontEndWorldManager | 0x120 | Interface.FrontEndWorld/FrontEndWorld | a getter of its settings is handed it |
| GameModeChangeTrigger | 0x160 | GameModes/GameModes | a getter of its settings is handed it |
| GameModeChangeTrigger+0x148 | 0x38 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| GameModeChangeTrigger+0x148 | 0xE0 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| InventoryItem | 0x188 | Combat.WeaponType/WeaponType | the setting Inventory.Item.WeaponType is stored in it |
| InventoryItem | 0x190 | Combat.WeaponType/WeaponType | the setting Inventory.EquippedItemData.SecondaryWeaponType is stored in it |
| InventoryItem | 0x1A0 | Combat.Buff/Buff | a getter of its settings is handed it |
| InventoryItem+0x140 | 0x38 | Inventory.Item/Item | a getter of its settings is handed it |
| InventoryItemUI | 0x1A0 | Model/Model | a getter of its settings is handed it |
| InventoryItemUI | 0x460 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| InventoryItemUI | 0x4D8 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| InventoryItemUI | 0x580 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| InventoryItemUI | 0x8E0 | Inventory.Item/Item | a getter of its settings is handed it |
| InventoryItemUI | 0x958 | Combat.Tree/Tree | a getter of its settings is handed it |
| InventoryItemUI | 0x960 | Interface.NavMarkerType/NavMarkerType | a record of the category Interface/NavMarkerTypes is stored in it |
| InventoryItemUI | 0x968 | GameData.Variable/GameDataVariable | a getter of its settings is handed it |
| InventoryItemUI | 0x970 | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |
| InventoryItemUI | 0x978 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| InventoryItemUI | 0x980 | Combat.Attack/Attack | the setting Inventory.WorldItemData.AOECollectionAttack is stored in it |
| InventoryItemUI | 0x988 | Inventory.Item/Item | the setting Inventory.WorldItemData.AutoPickupRequiredItem is stored in it |
| InventoryItemUI+0x8d8 | 0x40 | Inventory.EquippedItemData/EquippedItemData | a getter of its settings is handed it |
| InventoryItemUI+0x8d8 | 0x48 | Inventory.ArmorData/ArmorData | a getter of its settings is handed it |
| InventoryItemUISpawner | 0x178 | Inventory.Item/Item | a getter of its settings is handed it |
| InventoryItemUISpawner | 0x180 | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |
| InventoryItemUISpawner+0x188 | 0x98 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| InventoryModelProjectile | 0x188 | Model/Model | a getter of its settings is handed it |
| InventoryModelProjectile | 0x380 | Model/Model | a getter of its settings is handed it |
| MapCanvas | 0x330 | Interface.MapCanvasSettings/MapCanvasSettings | a getter of its settings is handed it |
| MapMarker | 0x150 | Interface.MapMarker/MapMarker | a record of the category Interface/MapMarker is stored in it |
| MapPath | 0x128 | Interface.MapPathSettings/MapPathSettings | a record of the category Interface/MapPathSettings is stored in it |
| MobController | 0x148 | Mob.Locator/Locator | a record of the category Mob/Locator is stored in it |
| Movie | 0x120 | Interface.Movies/Movies | a getter of its settings is handed it |
| NPC | 0x2E68 | AI.Template/Template | a getter of its settings is handed it |
| NPC+0x2c70 | 0x48 | not known | only records are stored in it, those of the category AI/PursuitConstraint |
| NPC+0x2cd8 | 0x498 | Combat.TranslationScaling/TranslationScaling | a getter of its settings is handed it |
| NPC+0x2ce8 | 0x440 | AI.TargetSelectSets/TargetSelectSets | the setting AI.CharacterTypes.TargetSelectSet is stored in it |
| NPC+0x2ce8 | 0x4D0 | PathSystem.OffMeshCapabilitySet/OffMeshCapabilitySet | a record of the category PathSystem/OffMeshCapabilitySets is stored in it |
| NPC+0x2ce8 | 0x740 | AI.CircleAlly/CircleAlly | a record of the category AI/CircleAlly is stored in it |
| NPC+0x2ce8 | 0x7A8 | AI.DispatchConfig/DispatchConfig | the setting AI.CharacterTypes.DispatchConfig is stored in it |
| NPC+0x2ce8 | 0xA60 | Combat.TargetInfighting/TargetInfighting | a getter of its settings is handed it |
| NPC+0x2ce8 | 0xBD8 | Quest.Quest/Quest | a record of the category Quest/Quests is stored in it |
| NPC+0x2ce8 | 0xBE8 | AI.Posture/Posture | a record of the category AI/Posture is stored in it |
| NPC+0x2ce8 | 0xC48 | AI.Investigation/Investigation | a record of the category AI/Investigation is stored in it |
| NPC+0x2cf0 | 0x98 | AI.Perception.PerceptionWeatherMod/PerceptionWeatherModifier | a getter of its settings is handed it |
| NPC+0x2cf8 | 0x38 | PathSystem.ConnectionGeneration/ConnectionGeneration | a getter of its settings is handed it |
| NPC+0x2cf8 | 0x68 | PathSystem.MoveStates/MoveStates | the setting PathSystem.ConnectionGeneration.ExpectedMoveState is stored in it |
| NPC+0x2cf8 | 0xC0 | PathSystem.ConnectionGeneration/ConnectionGeneration | a getter of its settings is handed it |
| NPC+0x2cf8 | 0xF0 | PathSystem.MoveStates/MoveStates | the setting PathSystem.ConnectionGeneration.ExpectedMoveState is stored in it |
| NPC+0x2cf8 | 0x138 | PathSystem.ConnectionGeneration/ConnectionGeneration | a getter of its settings is handed it |
| NPC+0x2cf8 | 0x258 | PathSystem.DynamicOffMeshLinkType/DynamicOffMeshLinkType | a getter of its settings is handed it |
| NPC+0x2cf8 | 0x270 | PathSystem.MoveStates/MoveStates | the setting PathSystem.DynamicOffMeshLinkType.DesiredMoveState is stored in it |
| NPC+0x2d08 | 0x8 | AI.Morale.Profile/MoraleProfile | a getter of its settings is handed it |
| NPC+0x2d18 | 0x8 | AI.Alertness.Profile/AlertnessProfile | a getter of its settings is handed it |
| NPC+0x2d18 | 0x6D0 | AI.Alertness.Level/AlertnessLevel | a getter of its settings is handed it |
| NPC+0x2d20 | 0x8 | AI.Talk/Talk | a getter of its settings is handed it |
| NPC+0x2d20 | 0xA8 | AudioHook.Key/Key | the setting AI.Talk.BeckonAudioPrompt is stored in it |
| NPC+0x2d30 | 0x8 | AI.LeadPlayer/LeadPlayer | a getter of its settings is handed it |
| NPC+0x3168 | 0x0 | Inventory.Item/Item | a getter of its settings is handed it |
| NavMarker | 0x158 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| NavMarker | 0x200 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| NavMarker | 0x208 | Quest.Quest/Quest | a record of the category Quest/Quests is stored in it |
| NavMarker | 0x228 | Inventory.Item/Item | a record of the category Inventory/Items is stored in it |
| PerspectivePuzzle | 0x158 | PerspectivePuzzle.Puzzle/Puzzle | a record of the category PerspectivePuzzle/Puzzle is stored in it |
| PhysicsTestRay | 0x198 | not known | only records are stored in it, those of the category Combat/Predicates/CharacterType |
| PhysicsTestRay | 0x1A0 | not known | only records are stored in it, those of the category Combat/Predicates/CharacterType |
| PortraitLocation | 0x368 | Faction.PortraitState/PortraitState | a record of the category Faction/PortraitState is stored in it |
| Prop | 0x128 | Props/Props | a getter of its settings is handed it |
| Prop | 0x1D8 | Model/Model | a getter of its settings is handed it |
| Quest | 0x188 | not known | the game's search for a setting is handed it |
| Quest | 0x250 | SlowMo/SlowMo | a record of the category SlowMo is stored in it |
| Quest | 0x258 | Quest.Quest/Quest | a getter of its settings is handed it |
| Quest | 0x260 | Quest.Quest/Quest | a getter of its settings is handed it |
| Quest | 0x268 | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |
| Quest | 0x270 | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | a record of the category AI/SpawnAmbient/AlarmAreas is stored in it |
| Quest | 0x280 | AI.SpawnScenarioOverrideList/SpawnScenarioOverrideList | the setting Quest.Quest.OverrideScenarioList is stored in it |
| Quest | 0x288 | Quest.FailureReason/FailureReason | a record of the category Quest/FailureReason is stored in it |
| Quest | 0x290 | Quest.FailureReason/FailureReason | a record of the category Quest/FailureReason is stored in it |
| Quest | 0x298 | Quest.FailureReason/FailureReason | a record of the category Quest/FailureReason is stored in it |
| Quest | 0x2B8 | Combat.Buff/Buff | the setting QuestRetryBuffEntry.Buff is stored in it |
| Quest | 0x2C0 | Difficulty.VariableFloat/VariableFloat | a getter of its settings is handed it |
| Quest | 0x2D0 | Quest.Challenge/Challenge | a getter of its settings is handed it |
| Quest | 0x470 | Quest.InventorySaveData/InventorySaveData | the setting Quest.Quest.InventorySaveData is stored in it |
| Quest+0x190 | 0x0 | Quest.Objective/Objective | a getter of its settings is handed it |
| Quest+0x1d0 | 0x430 | Combat.CharacterType/CharacterType | the setting Combat.Tree.CharacterType is stored in it |
| Quest+0x438 | 0x28 | Quest.Quest/Quest | a getter of its settings is handed it |
| Quest+0x438 | 0x30 | Quest.Objective/Objective | a getter of its settings is handed it |
| Quest+0x440 | 0x28 | Combat.XPEventQuest/XPEventQuest | the setting Quest.Quest.XPReward is stored in it |
| QuestTrigger | 0x1B8 | Quest.CannotTriggerReason/CannotTriggerReason | a getter of its settings is handed it |
| QuestTrigger | 0x1C0 | Combat.Prop/Prop | a record of the category Combat/Prop is stored in it |
| QuestTrigger | 0x218 | DOG.StateType/StateType | a record of the category DynamicObjectGroup/StateType is stored in it |
| QuestTrigger | 0x220 | DOG.StateType/StateType | a record of the category DynamicObjectGroup/StateType is stored in it |
| QuestTrigger | 0x228 | DOG.StateType/StateType | a record of the category DynamicObjectGroup/StateType is stored in it |
| RemoteScript | 0x130 | RemoteScript/DBRemoteScript | a record of the category RemoteScript is stored in it |
| ResurrectionPoint | 0x148 | Quest.GlobalVarPredicate/GlobalVarPredicate | a record of the category Quest/GlobalVarPredicates is stored in it |
| ResurrectionTower | 0x170 | Region.ResurrectionTowerSetup/ResurrectionTowerSetup | a getter of its settings is handed it |
| ResurrectionTower | 0x250 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| ResurrectionTower | 0x358 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| ResurrectionTower | 0x460 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| ResurrectionTower+0x178 | 0x60 | Combat.MaterialOverrideSetup/MaterialOverrideSetup | a getter of its settings is handed it |
| ResurrectionTower+0x178 | 0xE0 | Combat.MaterialTransform/MaterialTransform | a getter of its settings is handed it |
| ResurrectionTower+0x178 | 0xF0 | Combat.MaterialTransform/MaterialTransform | a getter of its settings is handed it |
| ScenarioOverrideVolume | 0x120 | not known | only records are stored in it, those of the category AI/SpawnAmbient/SpawnScenarioOverrideList |
| SeeingStone | 0x178 | WorldPuzzle.Rumble/Rumble | the setting WorldPuzzle.SeeingStone.Rumble is stored in it |
| SeeingStone | 0x1B0 | WorldPuzzle.SeeingStone/SeeingStone | a getter of its settings is handed it |
| Sound | 0x120 | AudioHook.Key/Key | a record of the category AudioHooks/Keys is stored in it |
| Sound | 0x128 | AudioHook.Key/Key | a record of the category AudioHooks/Keys is stored in it |
| SpecialFXSeq | 0x208 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| SpiderHabitatMarker | 0x130 | Spider.Definition/Definition | a record of the category Spider/Definition is stored in it |
| SpiderObject | 0x530 | Model/Model | a getter of its settings is handed it |
| SpiderObject | 0x5A0 | Model/Model | a getter of its settings is handed it |
| SpiderObject | 0x7A8 | not known | the game's search for a setting is handed it |
| SpiderObject | 0x940 | Combat.Node/Node | a getter of its settings is handed it |
| SpiderObject | 0x948 | Combat.Attack/Attack | a getter of its settings is handed it |
| TravelPoint | 0x1A0 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| TravelPoint | 0x248 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| TravelPoint | 0x588 | Region.TravelPoint/TravelPoint | a getter of its settings is handed it |
| TravelPoint+0x148 | 0x588 | Region.TravelPoint/TravelPoint | a getter of its settings is handed it |
| TriggerSpatialBase | 0x1C0 | not known | only records are stored in it, those of the category Combat/Predicates/CharacterType |
| TriggerSpatialBase | 0x1C8 | not known | only records are stored in it, those of the category Combat/Predicates/CharacterType |
| UISceneCamera | 0x1D8 | Faction.PortraitState/PortraitState | a record of the category Faction/PortraitState is stored in it |
| UISceneCamera | 0x1E0 | Interface.UISceneCameraTag/UISceneCameraTag | a record of the category Interface/UISceneCameraTag is stored in it |
| UISceneCamera+0x1a0 | 0x108 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| WeatherAreaFXController | 0x130 | not known | only records are stored in it, those of the category Weather/FX/Area |
| WeatherAreaFXController | 0x138 | Weather.AreaFXData/WeatherAreaFXData | a getter of its settings is handed it |
| WeatherAtmosphereController | 0x138 | Weather.SystemPattern/SystemPattern | a getter of its settings is handed it |
| WeatherAtmosphereController | 0x140 | Weather.Forecast/Forecast | a getter of its settings is handed it |
| WeatherAtmosphereController | 0x148 | Weather.AtmosphereControllerPredicate/AtmosphereControllerPredicate | a getter of its settings is handed it |
| WeatherCameraFXController | 0x130 | not known | the game's search for a setting is handed it |
| WeatherCameraFXController | 0x138 | WeatherCamXOptions/WeatherCamXOptions | a getter of its settings is handed it |
| WeatherLightBaseController | 0x138 | not known | only records are stored in it, those of the category Weather/Lighting/Base |
| WorldActiveTag | 0x120 | WorldActiveTag.Definition/Definition | a record of the category WorldActiveTag/Definition is stored in it |
| WorldCameraController+0x120 | 0xA8 | Camera.Transition/Transition | a record of the category Camera/Transition is stored in it |
| WorldCameraController+0x120 | 0xB0 | Camera.Transition/Transition | a record of the category Camera/Transition is stored in it |
| WorldCameraController+0x120 | 0x470 | Tags/Tags | a record of the category Tags is stored in it |
| WorldCameraController+0x120 | 0x478 | Camera.Transition/Transition | a record of the category Camera/Transition is stored in it |
| WorldCameraController+0x120 | 0x480 | Camera.Transition/Transition | a record of the category Camera/Transition is stored in it |
| WorldFocusPuzzle | 0x158 | WorldPuzzle.Rumble/Rumble | the setting WorldPuzzle.Focus.Rumble is stored in it |
| WorldFocusPuzzle | 0x168 | WorldPuzzle.Focus/Focus | a getter of its settings is handed it |
| WorldMap | 0x140 | Region.Region/Region | a getter of its settings is handed it |
| WorldMap | 0x1D8 | Interface.Movies/Movies | the setting Region.CameraSequence.FinishVideo is stored in it |
| WorldMap | 0x1E0 | Inventory.Item/Item | a getter of its settings is handed it |
| WorldMap | 0x1E8 | GameData.Variable/GameDataVariable | a getter of its settings is handed it |
| WorldMap | 0x2F0 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| WorldMap | 0x3F8 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| WorldMap | 0x468 | Interface.Menu.MenuLayer.WorldMap.CameraState/WorldMapCameraState | a getter of its settings is handed it |
| WorldMap | 0x470 | Interface.Menu.MenuLayer.WorldMap.CameraState/WorldMapCameraState | a getter of its settings is handed it |
| WorldMap | 0x518 | Region.IdleCameraConfig/IdleCameraConfig | a getter of its settings is handed it |
| WorldMap | 0x590 | Region.Region/Region | a getter of its settings is handed it |
| WorldMap | 0x598 | Interface.Menu.MenuLayer.WorldMap/MenuLayerWorldMap | a getter of its settings is handed it |
| WorldMap | 0x648 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapFreeCamMoveIn is stored in it |
| WorldMap | 0x650 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapFreeCamMoveOut is stored in it |
| WorldMap | 0x660 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapFreeCamZoomIn is stored in it |
| WorldMap | 0x668 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapFreeCamZoomOut is stored in it |
| WorldMap | 0x678 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapFreeCamRotateIn is stored in it |
| WorldMap | 0x680 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapFreeCamRotateOut is stored in it |
| WorldMap | 0x690 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapHighlightRegionIn is stored in it |
| WorldMap | 0x698 | AudioHook.Key/Key | the setting AudioHook.List.WorldMapHighlightRegionOut is stored in it |
| WorldMapNavMarker+0x120 | 0x38 | Interface.NavMarkerType/NavMarkerType | a getter of its settings is handed it |
| WorldMapNavMarker+0x120 | 0xE0 | Interface.MapDisplay.Targets/MapDisplayTargets | a getter of its settings is handed it |
| WorldPerspectivePuzzle | 0x148 | WorldPuzzle.Rumble/Rumble | the setting WorldPuzzle.Perspective.Rumble is stored in it |
| WorldPerspectivePuzzle | 0x1C0 | Model/Model | a getter of its settings is handed it |
| WorldPerspectivePuzzle | 0x3D0 | WorldPuzzle.Perspective/Perspective | a getter of its settings is handed it |
| WorldPuzzleDoor | 0x190 | WorldPuzzle.Door/Door | a getter of its settings is handed it |
| WorldUICameraPoint | 0x130 | not known | only records are stored in it, those of the category Faction/HierarchyMenu/Cameras/Tags |
| WorldUIFortPiece+0x1d0 | 0x0 | Faction.Definition/Definition | a getter of its settings is handed it |
| WorldUIInteractable+0x150 | 0xB0 | Combat.MaterialState/MaterialState | a getter of its settings is handed it |
| WorldUIInteractionPoint | 0x1F8 | not known | only records are stored in it, those of the category Faction/Events/Replay/PlaybackEvents/Lists |
| WorldUIInteractionPoint | 0x200 | not known | only records are stored in it, those of the category Faction/Events/Replay/PlaybackEvents/Lists |
| WorldUIMapPointOfInterest | 0x168 | Region.PointOfInterest/PointOfInterest | a record of the category Regions/PointOfInterest is stored in it |
| WorldUIMapZoneInfoNode | 0x168 | Region.ZoneInfoNode/ZoneInfoNode | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0x2F8 | Faction.HierarchyReplaySettings/HierarchyReplaySettings | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0x3A0 | Faction.HierarchyTutorialState/HierarchyTutorialState | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0x498 | Faction.Definition/Definition | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0x5C8 | Faction.HierarchyCameraState/HierarchyCameraState | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0x5D8 | Camera.CharacterDissolve/CharacterDissolve | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0x640 | Interface.CameraState/CameraState | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0xE00 | Faction.Definition/Definition | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0xE10 | Faction.Definition/Definition | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0xE20 | Faction.Definition/Definition | a getter of its settings is handed it |
| WorldUIMenuManager+0x340 | 0xFD8 | Faction.HierarchyMenuSetup/HierarchyMenuSetup | a getter of its settings is handed it |
| WorldUIRegionPoint | 0x188 | Region.Region/Region | a getter of its settings is handed it |
| WorldUIRegionPoint | 0x268 | Client.ClientFXSequence/ClientFXSequence | a getter of its settings is handed it |
| WorldUIStore | 0x258 | WorldUI.Store/Store | a getter of its settings is handed it |
| WorldUIZoneMap | 0x2C0 | Region.Region/Region | a record of the category Regions/Region is stored in it |

Not typed (16):

- AnimatedCameraAnchor+0x1f0+0x8: a setting leads to a record, but not all that is stored there is known
- CCharacter+0x2138: a setting leads to a record, but not all that is stored there is known
- CCharacter+0x2B28: a setting leads to a record, but not all that is stored there is known
- CWorldUICharacter+0x740+0x518: a setting leads to a record, but not all that is stored there is known
- DynamicObjectGroup+0x160: a setting leads to a record, but not all that is stored there is known
- DynamicObjectGroupBrush+0x1C8: a setting leads to a record, but not all that is stored there is known
- NPC+0x2EC0: a setting leads to a record, but not all that is stored there is known
- NPC+0x2EC8: a setting leads to a record, but not all that is stored there is known
- NPC+0x2EE8: a setting leads to a record, but not all that is stored there is known
- NPC+0x2EF0: a setting leads to a record, but not all that is stored there is known
- NPC+0x2ce8+0xCD8: a setting leads to a record, but not all that is stored there is known
- NPC+0x2ce8+0xCE0: a setting leads to a record, but not all that is stored there is known
- NPC+0x2ce8+0xD50: a setting leads to a record, but not all that is stored there is known
- NPC+0x2cf0+0xA8: a setting leads to a record, but not all that is stored there is known
- NPC+0x2d18+0x6E8: a setting leads to a record, but not all that is stored there is known
- Quest+0x318: a setting leads to a record, but not all that is stored there is known

## Parameters and results that are records of the database (271, 246 of them of a known type)

The function hands the parameter to getters of a record type, or the Lua method that calls it looks its argument up in a category of the database (roadmap 3.21, sdkgen/recordparams.py). The records of 841 of the 1260 categories are of a known type (sdkgen/categories.py): the one the category's name is the path of, or whose getters the game hands them to.

| Function | Parameter | Type | Shown by | Categories Lua looks it up in |
| --- | --- | --- | --- | --- |
| AINodeAbstract slot 0x25 | pSmartObject | AI.SmartObjects/SmartObjects | Lua looks it up in a category of the database | AI/SmartObjects |
| AINodeAbstract slot 0x26 | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | Lua looks it up in a category of the database | AI/SmartObjectPicker |
| AINodeFixedArcher::SetSetupRecord | pSetupRecord | AI.FixedArcherSetup/FixedArcherSetup | Lua looks it up in a category of the database | AI/FixedArcherSetup |
| AINodeSet::SetSmartObjectOverride | pSmartObjectOverride | AI.SmartObjects/SmartObjects | Lua looks it up in a category of the database | AI/SmartObjects |
| AINodeSet::SetSmartObjectPickerOverride | pSmartObjectPickerOverride | AI.SmartObjectPicker/SmartObjectPicker | Lua looks it up in a category of the database | AI/SmartObjectPicker |
| AISpawnCloset::SetFortAssaultSide | pFortAssaultSide | FortAssault.Side/Side | Lua looks it up in a category of the database | FortAssault/Side |
| AISpawnerAmbientLocation::SetLocation | pLocation | AI.SpawnAmbientLocation/SpawnAmbientLocation | Lua looks it up in a category of the database | AI/SpawnAmbient/Locations |
| AISpawnerAmbientSet::HasScenarioCategory | pScenarioCategory | not known | Lua looks it up in the database | AI/SpawnAmbient/SpawnScenarioCategory |
| AvianMarker::Script_StartAttack | pArg1 | not known | Lua looks it up in the database | Combat/Predicates/TypeOfAttack |
| CCharacter slot 0x39 | pVisionMode | Client.VisionMode/VisionMode | getters of its settings are handed it (steam 0x6a706c, gog 0x532d18) |  |
| CCharacter slot 0x4f | pMount | Combat.MountData/MountData | getters of its settings are handed it (steam 0xf5820, gog 0x450f28) | Combat/MountData |
| CCharacter slot 0x56 | pNode | Combat.Node/Node | getters of its settings are handed it (steam 0x278480, gog 0x2b5a28) |  |
| CCharacter slot 0x56 | pAttack | Combat.Attack/Attack | getters of its settings are handed it (steam 0x6b8328, gog 0x6b801c) |  |
| CCharacter slot 0x57 | pNode | Combat.Node/Node | getters of its settings are handed it (steam 0x278480, gog 0x2b5a28) |  |
| CCharacter slot 0x57 | pAttack | Combat.Attack/Attack | getters of its settings are handed it (steam 0x6b8328, gog 0x6b801c) |  |
| CCharacter slot 0x61 | pTutorialGameplay | Interface.Tutorial.Gameplay/Tutorial_Gameplay | getters of its settings are handed it (steam 0x199edec, gog 0x19c32f4) | Interface/Tutorial/Gameplay |
| CCharacter slot 0x63 | pTutorialPausing | Interface.Tutorial.Pausing/Tutorial_Pausing | getters of its settings are handed it (steam 0x17be818, gog 0x17e9430) | Interface/Tutorial/Pausing |
| CCharacter slot 0x66 | pDynamicChallenge | Quest.DynamicChallenge/DynamicChallenge | getters of its settings are handed it (steam 0x1804248, gog 0x182cb54) | Quest/DynamicChallenge |
| CCharacter slot 0x66 | pDynamicChallengeGoal | Quest.DynamicChallengeGoal/DynamicChallengeGoal | Lua looks it up in a category of the database | Quest/DynamicChallengeGoal |
| CCharacter slot 0x67 | pHint | Combat.Hint/Hint | Lua looks it up in a category of the database | Combat/Hint |
| CCharacter slot 0x68 | pCombatHint | Combat.Hint/Hint | Lua looks it up in a category of the database | Combat/Hint |
| CCharacter slot 0x6a | pSpawnAmbientArea | AI.SpawnAmbientArea/SpawnAmbientArea | Lua looks it up in a category of the database | AI/SpawnAmbient/Areas |
| CCharacter slot 0x6b | pSpawnAmbientAlarmArea | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | getters of its settings are handed it (steam 0x11fcb4, gog 0x13b23c) | AI/SpawnAmbient/AlarmAreas |
| CCharacter slot 0x7f | pCharacterTypes | AI.CharacterTypes/CharacterTypes | getters of its settings are handed it (steam 0x583134, gog 0x54e314) |  |
| CCharacter slot 0x88 | pModels | Character.Models/Models | getters of its settings are handed it (steam 0x3faf18, gog 0x4268b4) |  |
| CCharacter::AddAudioHookKey | pAudioHookKey | AudioHook.Key/Key | Lua looks it up in a category of the database | AudioHooks/Keys |
| CCharacter::AddCombatHitCategory | pCategory | Combat.Category/Category | Lua looks it up in a category of the database | Combat/Category |
| CCharacter::AddFactionEvent | pFactionEvent | Faction.Event/Event | Lua looks it up in a category of the database | Faction/Events/Events |
| CCharacter::AddInventoryItem | pInventoryItem | Inventory.Item/Item | getters of its settings are handed it (steam 0x1bfe54, gog 0x1714f8) | Inventory/Items |
| CCharacter::AddScar | pScar | Combat.ScarType/ScarType | Lua looks it up in a category of the database | Combat/Scar/Type |
| CCharacter::ApplyBuff | pBuff | Combat.Buff/Buff | getters of its settings are handed it (steam 0x36ad8c, gog 0x510280) | Combat/Buffs |
| CCharacter::ApplyCombatState | pCombatState | Combat.AppliedState/AppliedState | getters of its settings are handed it (steam 0x1049fc, gog 0x454a24) | Combat/States/AppliedState |
| CCharacter::ApplyCombatStatePreDeath | pCombatStatePreDeath | Combat.AppliedState/AppliedState | getters of its settings are handed it (steam 0x1049fc, gog 0x454a24) | Combat/States/AppliedState |
| CCharacter::ApplyThreatRecord | pThreat | Combat.Threat/Threat | getters of its settings are handed it (steam 0x6060c0, gog 0x2c7074) | Combat/Threat |
| CCharacter::AttachCinemaWeapon | pCinemaWeapon | not known | Lua looks it up in the database | Inventory/EquippedWeaponData |
| CCharacter::AttachStateTagVolume | pStateTagVolume | Character.StateTagVolume/StateTagVolume | Lua looks it up in a category of the database | Character/StateTagVolume |
| CCharacter::ClearWeaponModeScriptLock | pWeaponModeScriptLock | Combat.PlayerWeaponMode/PlayerWeaponMode | Lua looks it up in a category of the database | Combat/PlayerWeaponModes/Modes |
| CCharacter::DamageFromAttack | pAttack | Combat.Attack/Attack | Lua looks it up in a category of the database | Combat/Attack |
| CCharacter::DisableTraitCatalyst | pTraitCatalyst | Faction.Trait/Trait | Lua looks it up in a category of the database | Faction/Traits/Definitions |
| CCharacter::EvalCanActivateWeaponMode | pPlayerWeaponMode | Combat.PlayerWeaponMode/PlayerWeaponMode | getters of its settings are handed it (steam 0x3115dc, gog 0x46560c) | Combat/PlayerWeaponModes/Modes |
| CCharacter::GetAIWithinDistance | pArg3 | not known | Lua looks it up in the database | Combat/Predicates/CharacterType |
| CCharacter::GetCharacterTypeOnList | pArg1 | not known | Lua looks it up in the database | Combat/Predicates/CharacterType |
| CCharacter::GetIsRidingCharacterType | pArg1 | not known | Lua looks it up in the database | Combat/Predicates/CharacterType |
| CCharacter::HasBuff | pBuff | Combat.Buff/Buff | Lua looks it up in a category of the database | Combat/Buffs |
| CCharacter::HasInventoryItem | pInventoryItem | Inventory.Item/Item | Lua looks it up in a category of the database | Inventory/Items |
| CCharacter::HasTraitFromList | pTraitFromList | not known | Lua looks it up in the database | Faction/Predicates/TraitLists |
| CCharacter::HideHealthBarObjective | pQuest | Quest.Quest/Quest | Lua looks it up in a category of the database | Quest/Quests |
| CCharacter::HideHealthBarObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| CCharacter::RegenResource | pResourceGain | Combat.ResourceGain/ResourceGain | Lua looks it up in a category of the database | Combat/ResourceGain |
| CCharacter::RemoveInventoryItem | pInventoryItem | Inventory.Item/Item | getters of its settings are handed it (steam 0x1c007c, gog 0x171720) | Inventory/Items |
| CCharacter::SetCharacterRenderIDSetup | pCharacterRenderIDSetup | Character.RenderIDSetup/RenderIDSetup | Lua looks it up in a category of the database | Character/RenderIDs/Setup |
| CCharacter::SetGruntTrait | pGruntTrait | Faction.GruntTrait/GruntTrait | getters of its settings are handed it (steam 0x19b5d18, gog 0x19d9c68) | Faction/Grunt/Trait |
| CCharacter::SetLocationSimEventResultType | pLocationSimEventResultType | Faction.SimEventResultType/SimEventResultType | getters of its settings are handed it (steam 0x6229f0, gog 0x5aec04) | Faction/Events/SimEventResultTypePicker |
| CCharacter::SetMount | pMountData | Combat.MountData/MountData | getters of its settings are handed it (steam 0xf35ac, gog 0x450f28) | Combat/MountData |
| CCharacter::SetOverrideNavMarker | pNavMarkerType | Interface.NavMarkerType/NavMarkerType | Lua looks it up in a category of the database | Interface/NavMarkerTypes |
| CCharacter::SetOverrideNavMarker | pQuest | Quest.Quest/Quest | Lua looks it up in a category of the database | Quest/Quests |
| CCharacter::SetOverrideNavMarkerCharacterStates | pOverrideNavMarkerCharacterStates | Interface.NavMarkerCharacterData.Override/NavMarkerCharacterOverride | Lua looks it up in a category of the database | Interface/NavMarkerCharacterData/Override |
| CCharacter::SetPerceptionTargetType | pPerceptionTargetType | AI.Perception.TargetTypes/PerceptionTargetType | Lua looks it up in a category of the database | AI/Perception/TargetTypes |
| CCharacter::SetPersonality | pPersonality | Faction.Personality/Personality | Lua looks it up in a category of the database | Faction/Personalities |
| CCharacter::SetVisionModeFXSetup | pVisionModeFXSetup | not known | Lua looks it up in the database | Combat/FX/VisionModeSetup |
| CCharacter::SetWeaponModeActive | pWeaponModeActive | Combat.PlayerWeaponMode/PlayerWeaponMode | getters of its settings are handed it (steam 0x2d6c94, gog 0x2c4f10) | Combat/PlayerWeaponModes/Modes |
| CCharacter::ShowHealthBarObjective | pQuest | Quest.Quest/Quest | Lua looks it up in a category of the database | Quest/Quests |
| CCharacter::ShowHealthBarObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| CCharacter::StartDeferredCooldown | pCooldown | Combat.Cooldown/Cooldown | getters of its settings are handed it (steam 0x60b268, gog 0x54649c) | Combat/Cooldown |
| CCharacter::StartEffectOnCharacter | pClientFXList | Client.ClientFXList/ClientFXList | Lua looks it up in a category of the database | Client/ClientFXList |
| CCharacter::StartEffectSequenceOnCharacter | pClientFXSequence | Client.ClientFXSequence/ClientFXSequence | getters of its settings are handed it (steam 0x15acd0, gog 0x5f7300) | Client/ClientFXSequence |
| CCharacter::StartScriptInterrogation | pInterrogationOption | Combat.InterrogationOption/InterrogationOption | getters of its settings are handed it (steam 0x7d9c24, gog 0x7d62cc) | Combat/Interrogation/Options |
| CCharacter::StartScriptInterrogationWithCaptive | pInterrogationOption | Combat.InterrogationOption/InterrogationOption | getters of its settings are handed it (steam 0x7d9c24, gog 0x7d62cc) | Combat/Interrogation/Options |
| CCharacter::StartScriptedInterrogation | pInterrogationOption | Combat.InterrogationOption/InterrogationOption | getters of its settings are handed it (steam 0x7d9c24, gog 0x7d62cc) | Combat/Interrogation/Options |
| CCharacter::StopEffectOnCharacter | pClientFXList | Client.ClientFXList/ClientFXList | Lua looks it up in a category of the database | Client/ClientFXList |
| CCharacter::StopEffectSequenceOnCharacter | pClientFXSequence | Client.ClientFXSequence/ClientFXSequence | Lua looks it up in a category of the database | Client/ClientFXSequence |
| CCharacter::TrackCombatBehaviorState | pArg1 | not known | Lua looks it up in the database | Combat/BehaviorState |
| CClientCinematicModel::ApplySeverAction | pSeverAction | Combat.SeverAction/SeverAction | getters of its settings are handed it (steam 0x577c60, gog 0x5a03e8) | Combat/Sever/Actions |
| CClientCinematicModel::AttachCinemaArmor | pCinemaArmor | Inventory.ArmorData/ArmorData | getters of its settings are handed it (steam 0x4c5cd8, gog 0x2eb5e0) | Inventory/ArmorData |
| CClientCinematicModel::AttachCinemaWeapon | pCinemaWeapon | not known | Lua looks it up in the database | Inventory/EquippedWeaponData |
| CClientCinematicModel::StartCinemaEffectOnCharacter | pClientFXList | Client.ClientFXList/ClientFXList | Lua looks it up in a category of the database | Client/ClientFXList |
| CClientCinematicModel::StartCinemaEffectSequenceOnCharacter | pClientFXSequence | Client.ClientFXSequence/ClientFXSequence | getters of its settings are handed it (steam 0x15acd0, gog 0x5f7300) | Client/ClientFXSequence |
| CClientCinematicModel::StopCinemaEffectOnCharacter | pClientFXList | Client.ClientFXList/ClientFXList | Lua looks it up in a category of the database | Client/ClientFXList |
| CClientCinematicModel::StopCinemaEffectSequenceOnCharacter | pClientFXSequence | Client.ClientFXSequence/ClientFXSequence | Lua looks it up in a category of the database | Client/ClientFXSequence |
| CPlayerObj::ActivateAchievement | pAchievements | Interface.Achievements/Achievements | Lua looks it up in a category of the database | Interface/Achievements |
| CPlayerObj::AddMaterialState | pMaterialState | Combat.MaterialState/MaterialState | getters of its settings are handed it (steam 0x58bc3c, gog 0x27a09c) | Combat/FX/MaterialController/States |
| CPlayerObj::BaitTypeActivated | pGameProfileData | Interface.GameProfileData/GameProfileData | Lua looks it up in a category of the database | Interface/GameProfileData |
| CPlayerObj::QueuePresentation | pRelay | Presentation.Relay/Relay | getters of its settings are handed it (steam 0x734ea8, gog 0x784d7c) | Presentation/Relays |
| CPlayerObj::RemMaterialState | pMaterialState | Combat.MaterialState/MaterialState | getters of its settings are handed it (steam 0x58bc3c, gog 0x27a09c) | Combat/FX/MaterialController/States |
| CPlayerObj::Script_ClearCharacterModelOverride | pModels | Character.Models/Models | Lua looks it up in a category of the database | Character/Models |
| CPlayerObj::Script_ClearCharacterModelOverride | pItemCategoryList | Inventory.ItemCategoryList/ItemCategoryList | Lua looks it up in a category of the database | Inventory/ItemCategoryList |
| CPlayerObj::Script_SetCharacterModelOverride | pModels | Character.Models/Models | getters of its settings are handed it (steam 0x19bc4a0, gog 0x19e0230) | Character/Models |
| CPlayerObj::Script_SetCharacterModelOverride | pItemCategoryList | Inventory.ItemCategoryList/ItemCategoryList | Lua looks it up in a category of the database | Inventory/ItemCategoryList |
| CPlayerObj::StartAttackType | pAttackTypePicker | Combat.AttackTypePicker/AttackTypePicker | Lua looks it up in a category of the database | Combat/AttackTypePicker |
| CPlayerObj::StartPresentation | pRelay | Presentation.Relay/Relay | getters of its settings are handed it (steam 0x734ea8, gog 0x784d7c) | Presentation/Relays |
| CharacterProp::SetNodeTrackingCamera | pNodeTrackingCamera | Character.NodeTrackingContext/NodeTrackingContext | getters of its settings are handed it (steam 0x1a4ae50, gog 0x1a6c834) | Character/NodeTrackingContext |
| CharacterProp::SetNodeTrackingTarget | pNodeTrackingContext | Character.NodeTrackingContext/NodeTrackingContext | getters of its settings are handed it (steam 0x1a4ae50, gog 0x1a6c834) | Character/NodeTrackingContext |
| CombatListener::StartListen | pDispatchPredicate | Combat.DispatchPredicate/DispatchPredicate | getters of its settings are handed it (steam 0x27870c, gog 0x2b5cac) | Quest/AutoObjectives |
| CombatListener::StopListen | pDispatchPredicate | Combat.DispatchPredicate/DispatchPredicate | getters of its settings are handed it (steam 0x27870c, gog 0x2b5cac) | Quest/AutoObjectives |
| CombatManager::DoesAttackUseCategory | pAttack | Combat.Attack/Attack | Lua looks it up in a category of the database | Combat/Attack |
| CombatManager::DoesAttackUseCategory | pCategory | Combat.Category/Category | Lua looks it up in a category of the database | Combat/Category |
| CombatProp::ApplyCombatState | pCombatState | Combat.AppliedState/AppliedState | getters of its settings are handed it (steam 0x1049fc, gog 0x454a24) | Combat/States/AppliedState |
| CombatProp::PlayAttack | pAttack | Combat.Attack/Attack | getters of its settings are handed it (steam 0x6b8328, gog 0x6b801c) | Combat/Attack |
| CombatProp::SetRenderIDSetup | pRenderIDSetup | Character.RenderIDSetup/RenderIDSetup | Lua looks it up in a category of the database | Character/RenderIDs/Setup |
| DOGTagOverrideVolume::GetDOGsWithTag | pTag | DOG.Tag/Tag | Lua looks it up in a category of the database | DynamicObjectGroup/Tag |
| DOGTagOverrideVolume::SetDOGsWithTag | pTag | DOG.Tag/Tag | Lua looks it up in a category of the database | DynamicObjectGroup/Tag |
| DOGTagOverrideVolume::SetDOGsWithTag | pStateType | DOG.StateType/StateType | Lua looks it up in a category of the database | DynamicObjectGroup/StateType |
| DOGTagOverrideVolume::SetDOGsWithTagList | pTagList | DOG.TagList/TagList | Lua looks it up in a category of the database | DynamicObjectGroup/TagList |
| DOGTagOverrideVolume::SetDOGsWithTagList | pStateType | DOG.StateType/StateType | Lua looks it up in a category of the database | DynamicObjectGroup/StateType |
| DifficultyMgr::SetScriptDifficultyRange | pScriptDifficultyRange | Difficulty.Range/Range | Lua looks it up in a category of the database | Difficulty/Ranges |
| DynamicObjectGroup::Script_SetState | pStateType | DOG.StateType/StateType | Lua looks it up in a category of the database | DynamicObjectGroup/StateType |
| DynamicObjectGroupBrush::SetAlignment | pAlignment | Character.Alignments/Alignments | Lua looks it up in a category of the database | Character/Alignments |
| DynamicObjectGroupBrush::SetRenderIDSetup | pRenderIDSetup | Character.RenderIDSetup/RenderIDSetup | Lua looks it up in a category of the database | Character/RenderIDs/Setup |
| Faction::ForceRemoveAllSimEvents | pDefinition | Faction.Definition/Definition | Lua looks it up in a category of the database | Faction/Definition |
| Faction::IsEventOnEventList | pArg1 | not known | Lua looks it up in the database | Faction/Events/EventLists |
| Faction::IsEventOnEventList | pEvent | Faction.Event/Event | Lua looks it up in a category of the database | Faction/Events/Events |
| Faction::IsTraitOnTraitList | pArg1 | not known | Lua looks it up in the database | Faction/Predicates/TraitLists |
| Faction::IsTraitOnTraitList | pTrait | Faction.Trait/Trait | Lua looks it up in a category of the database | Faction/Traits/Definitions |
| FactionMemberProp::SetRenderID | pRenderID | Character.RenderID/RenderID | getters of its settings are handed it (steam 0x3fd568, gog 0x42a020) | Character/RenderIDs/IDs |
| FireProp::SetRenderIDSetup | pRenderIDSetup | Character.RenderIDSetup/RenderIDSetup | getters of its settings are handed it (steam 0x3fd19c, gog 0x429c54) | Character/RenderIDs/Setup |
| FortAssaultMgr::DeactivateJobGroup | pSide | FortAssault.Side/Side | Lua looks it up in a category of the database | FortAssault/Side |
| FortAssaultMgr::DeactivateJobGroup | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Group::GetFilteredGroup | pArg2 | not known | Lua looks it up in the database | ScriptGroupFilter |
| Group::GetFilteredObjectsWithTag | pArg3 | not known | Lua looks it up in the database | ScriptGroupFilter |
| InventoryItemUI::SetOverrideNavMarker | pOverrideNavMarker | Interface.NavMarkerType/NavMarkerType | Lua looks it up in a category of the database | Interface/NavMarkerTypes |
| MobController::AddMood | pMood | Mob.MobMood/MobMood | Lua looks it up in a category of the database | Mob/MobMood |
| MobController::AddMoodList | pMoodList | not known | Lua looks it up in the database | Mob/MobMood/List |
| MobController::RemoveMoodList | pMoodList | not known | Lua looks it up in the database | Mob/MobMood/List |
| NPC::AddNodeTag | pNodeTag | AI.SpawnAmbientNodeTag/SpawnAmbientNodeTag | Lua looks it up in a category of the database | AI/SpawnAmbient/NodeTags |
| NPC::AddSensorSet | pSensorSet | AI.SensorSets/SensorSets | Lua looks it up in a category of the database | AI/SensorSets |
| NPC::AmbientAnimateSmartObject | pSmartObjects | AI.SmartObjects/SmartObjects | getters of its settings are handed it (steam 0xf0e2c, gog 0x4a1cd8) | AI/SmartObjects |
| NPC::AmbientAnimateSmartObjectPicker | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AmbientAnimateSmartObjectPickerLooping | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AmbientAnimateSmartObjectPickerWithTarget | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AmbientAnimateSmartObjectPickerWithTargetLooping | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AmbientAnimateSmartObjectWithTarget | pSmartObjects | AI.SmartObjects/SmartObjects | getters of its settings are handed it (steam 0xf0e2c, gog 0x4a1cd8) | AI/SmartObjects |
| NPC::AnimateSmartObject | pSmartObjects | AI.SmartObjects/SmartObjects | getters of its settings are handed it (steam 0xf0e2c, gog 0x4a1cd8) | AI/SmartObjects |
| NPC::AnimateSmartObjectPicker | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AnimateSmartObjectPickerLooping | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AnimateSmartObjectPickerWithTarget | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AnimateSmartObjectPickerWithTargetLooping | pSmartObjectPicker | AI.SmartObjectPicker/SmartObjectPicker | getters of its settings are handed it (steam 0x7580ac, gog 0x79d9bc) | AI/SmartObjectPicker |
| NPC::AnimateSmartObjectWithTarget | pSmartObjects | AI.SmartObjects/SmartObjects | getters of its settings are handed it (steam 0xf0e2c, gog 0x4a1cd8) | AI/SmartObjects |
| NPC::ApplyMoraleModifier | pMoraleModifier | AI.Morale.Modifier/MoraleModifier | getters of its settings are handed it (steam 0x2ad624, gog 0x48e1e4) | AI/Morale/Modifiers |
| NPC::CircleAlly | pCircleAlly | AI.CircleAlly/CircleAlly | Lua looks it up in a category of the database | AI/CircleAlly |
| NPC::CircleMidPoint | pCircleAlly | AI.CircleAlly/CircleAlly | Lua looks it up in a category of the database | AI/CircleAlly |
| NPC::GetFollowers | pBandType | AI.BandType/BandType | Lua looks it up in a category of the database | AI/BandTypes |
| NPC::HasNodeTag | pNodeTag | AI.SpawnAmbientNodeTag/SpawnAmbientNodeTag | Lua looks it up in a category of the database | AI/SpawnAmbient/NodeTags |
| NPC::IsMoraleInRange | pMoraleInRange | AI.Morale.Range/MoraleRange | Lua looks it up in a category of the database | AI/Morale/Ranges |
| NPC::IsPresetFactionMember | pPresetFactionMember | not known | Lua looks it up in the database | Faction/PresetMembers |
| NPC::LeadPlayer | pLeadPlayer | AI.LeadPlayer/LeadPlayer | getters of its settings are handed it (steam 0x1ae686c, gog 0x1b05e24) | AI/LeadPlayer |
| NPC::RemoveNodeTag | pNodeTag | AI.SpawnAmbientNodeTag/SpawnAmbientNodeTag | Lua looks it up in a category of the database | AI/SpawnAmbient/NodeTags |
| NPC::Search | pInvestigation | AI.Investigation/Investigation | Lua looks it up in a category of the database | AI/Investigation |
| NPC::SearchNear | pInvestigation | AI.Investigation/Investigation | Lua looks it up in a category of the database | AI/Investigation |
| NPC::SetAlertnessProfile | pAlertnessProfile | AI.Alertness.Profile/AlertnessProfile | Lua looks it up in a category of the database | AI/Alertness/Profile |
| NPC::SetAlignment | pAlignment | Character.Alignments/Alignments | Lua looks it up in a category of the database | Character/Alignments |
| NPC::SetFollowLeader | pBandType | AI.BandType/BandType | Lua looks it up in a category of the database | AI/BandTypes |
| NPC::SetMorale | pMorale | AI.Morale.Range/MoraleRange | Lua looks it up in a category of the database | AI/Morale/Ranges |
| NPC::SetOffMeshCapabilities | pOffMeshCapabilities | PathSystem.OffMeshCapabilitySet/OffMeshCapabilitySet | Lua looks it up in a category of the database | PathSystem/OffMeshCapabilitySets |
| NPC::SetPerceptionOverride | pPerceptionOverride | AI.Perception/Perception | Lua looks it up in a category of the database | AI/Perception |
| NPC::SetPursuitConstraint | pPursuitConstraint | not known | Lua looks it up in the database | AI/PursuitConstraint |
| NPC::SetQuestAssociation | pQuestAssociation | Quest.Quest/Quest | Lua looks it up in a category of the database | Quest/Quests |
| NPC::TalkToPlayer | pTalk | AI.Talk/Talk | getters of its settings are handed it (steam 0x1ad997c, gog 0x1af8f34) | AI/Talk |
| NavMarker::SetOverrideNavMarkerCharacterStates | pOverrideNavMarkerCharacterStates | Interface.NavMarkerCharacterData.Override/NavMarkerCharacterOverride | Lua looks it up in a category of the database | Interface/NavMarkerCharacterData/Override |
| NavMarker::SetQuestRecord | pQuestRecord | Quest.Quest/Quest | Lua looks it up in a category of the database | Quest/Quests |
| NavMarker::SetType | pType | Interface.NavMarkerType/NavMarkerType | getters of its settings are handed it (steam 0x108894, gog 0x19f5b4) | Interface/NavMarkerTypes |
| Prop::Animate | pAnimation | ReferencedAssets.Animation/Animation | getters of its settings are handed it (steam 0x6d3a64, gog 0x6d29d4) | ReferencedAssets/Animation |
| Prop::AnimateLoop | pAnimation | ReferencedAssets.Animation/Animation | getters of its settings are handed it (steam 0x6d3a64, gog 0x6d29d4) | ReferencedAssets/Animation |
| Quest::AddQuestItem | pQuestItem | Inventory.Item/Item | getters of its settings are handed it (steam 0x1bfe54, gog 0x1714f8) | Inventory/Items |
| Quest::AddStateTag | pStateTag | Tags/Tags | Lua looks it up in a category of the database | Tags |
| Quest::ApplyCommandSet | pCommandSet | Profile.CommandSet/CommandSet | Lua looks it up in a category of the database | Profile/CommandSets |
| Quest::ApplyFactionEvent | pEvent | Faction.Event/Event | Lua looks it up in a category of the database | Faction/Events/Events |
| Quest::ApplyFactionEvent | pArg2 | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::ApplyFactionEvent | pArg3 | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::CalcJobsAssignedFromGroup | pJobGroup | Quest.JobGroup/JobGroup | Lua looks it up in a category of the database | Quest/Jobs/Group |
| Quest::DEBUG_SelectNextObjectiveFromPicker | pArg1 | not known | Lua looks it up in the database | Quest/ObjectivePicker/Lists |
| Quest::DecrementObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| Quest::DisplayObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| Quest::DisplayObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::FailObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| Quest::FailObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::GetFactionMemberHasPersonality | pPersonality | Faction.Personality/Personality | Lua looks it up in a category of the database | Faction/Personalities |
| Quest::GetFactionMemberHasTrait | pTrait | Faction.Trait/Trait | Lua looks it up in a category of the database | Faction/Traits/Definitions |
| Quest::GetFactionMemberOnRoleList | pRoleList | Faction.RoleList/RoleList | Lua looks it up in a category of the database | Faction/Predicates/RoleLists |
| Quest::GetFactionMemberOnTribeList | pTribeList | Faction.TribeList/TribeList | Lua looks it up in a category of the database | Faction/Tribes/Lists |
| Quest::GetIsJobAssigned | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::GetIsJobGroupAssigned | pJobGroup | Quest.JobGroup/JobGroup | Lua looks it up in a category of the database | Quest/Jobs/Group |
| Quest::GetIsQuestOverrideOnQuestList | pQuestList | Quest.QuestList/QuestList | Lua looks it up in a category of the database | Quest/QuestLists |
| Quest::GetIsQuestRecordOnQuestList | pQuestList | Quest.QuestList/QuestList | Lua looks it up in a category of the database | Quest/QuestLists |
| Quest::GetIsSimEventRecordOnSimEventList | pArg1 | not known | Lua looks it up in the database | Faction/Events/SimEventList |
| Quest::GetJobHenchmenCount | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::GetJobItem | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::GetObjectiveComplete | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| Quest::GetObjectiveFailed | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| Quest::GetObjectiveListComplete | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::GetObjectiveListFailed | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::GetObjectiveProgress | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| Quest::GetRewardForJob | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::HideObjectiveHealthBar | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| Quest::IncrementObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| Quest::IncrementObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::ReleaseCommandSet | pCommandSet | Profile.CommandSet/CommandSet | Lua looks it up in a category of the database | Profile/CommandSets |
| Quest::RemoveQuestItem | pQuestItem | Inventory.Item/Item | getters of its settings are handed it (steam 0x1c007c, gog 0x171720) | Inventory/Items |
| Quest::RemoveStateTag | pStateTag | Tags/Tags | Lua looks it up in a category of the database | Tags |
| Quest::ResetObjective | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| Quest::ResetObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::SetCheckpointRecord | pCheckpointRecord | Quest.Checkpoint/Checkpoint | Lua looks it up in a category of the database | Quest/Checkpoints |
| Quest::SetFactionMemberTarget | pFactionMemberTarget | not known | Lua looks it up in the database | Faction/PresetMembers |
| Quest::SetFactionMemberTarget_Job | pFactionMemberTargetJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| Quest::SetFailObjectWithFakeObjective | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| Quest::SetObjectiveHealthBar | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| Quest::SetObjectiveListProgressMax | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| Quest::SetObjectiveProgressMax | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| Quest::SetSimEventResultType | pSimEventResultType | Faction.SimEventResultType/SimEventResultType | Lua looks it up in a category of the database | Faction/Events/SimEventResultTypePicker |
| Quest::StartSlowMo | pSlowMo | SlowMo/SlowMo | Lua looks it up in a category of the database | SlowMo |
| QuestRelay::AddQuestItem | pQuestItem | Inventory.Item/Item | getters of its settings are handed it (steam 0x1bfe54, gog 0x1714f8) | Inventory/Items |
| QuestRelay::AddStateTag | pStateTag | Tags/Tags | Lua looks it up in a category of the database | Tags |
| QuestRelay::ApplyCommandSet | pCommandSet | Profile.CommandSet/CommandSet | Lua looks it up in a category of the database | Profile/CommandSets |
| QuestRelay::ApplyFactionEvent | pEvent | Faction.Event/Event | Lua looks it up in a category of the database | Faction/Events/Events |
| QuestRelay::ApplyFactionEvent | pArg2 | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::ApplyFactionEvent | pArg3 | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::CalcJobsAssignedFromGroup | pJobGroup | Quest.JobGroup/JobGroup | Lua looks it up in a category of the database | Quest/Jobs/Group |
| QuestRelay::DEBUG_SelectNextObjectiveFromPicker | pArg1 | not known | Lua looks it up in the database | Quest/ObjectivePicker/Lists |
| QuestRelay::DecrementObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| QuestRelay::DisplayObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| QuestRelay::DisplayObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::FailObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| QuestRelay::FailObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::GetAreaRecord | result | AI.SpawnAmbientArea/SpawnAmbientArea | a record of the category AI/SpawnAmbient/Areas is stored in it |  |
| QuestRelay::GetFactionMemberHasPersonality | pPersonality | Faction.Personality/Personality | Lua looks it up in a category of the database | Faction/Personalities |
| QuestRelay::GetFactionMemberHasTrait | pTrait | Faction.Trait/Trait | Lua looks it up in a category of the database | Faction/Traits/Definitions |
| QuestRelay::GetFactionMemberOnRoleList | pRoleList | Faction.RoleList/RoleList | Lua looks it up in a category of the database | Faction/Predicates/RoleLists |
| QuestRelay::GetFactionMemberOnTribeList | pTribeList | Faction.TribeList/TribeList | Lua looks it up in a category of the database | Faction/Tribes/Lists |
| QuestRelay::GetIsJobAssigned | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::GetIsJobGroupAssigned | pJobGroup | Quest.JobGroup/JobGroup | Lua looks it up in a category of the database | Quest/Jobs/Group |
| QuestRelay::GetIsQuestOverrideOnQuestList | pQuestList | Quest.QuestList/QuestList | Lua looks it up in a category of the database | Quest/QuestLists |
| QuestRelay::GetIsQuestRecordOnQuestList | pQuestList | Quest.QuestList/QuestList | Lua looks it up in a category of the database | Quest/QuestLists |
| QuestRelay::GetIsSimEventRecordOnSimEventList | pArg1 | not known | Lua looks it up in the database | Faction/Events/SimEventList |
| QuestRelay::GetJobHenchmenCount | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::GetJobItem | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::GetObjectiveComplete | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| QuestRelay::GetObjectiveFailed | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| QuestRelay::GetObjectiveListComplete | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::GetObjectiveListFailed | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::GetObjectiveProgress | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| QuestRelay::GetQuestOverride | result | Quest.Quest/Quest | a getter of its settings is handed it |  |
| QuestRelay::GetQuestRecord | result | Quest.Quest/Quest | a getter of its settings is handed it |  |
| QuestRelay::GetRewardForJob | pJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::HideObjectiveHealthBar | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| QuestRelay::IncrementObjective | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| QuestRelay::IncrementObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::ReleaseCommandSet | pCommandSet | Profile.CommandSet/CommandSet | Lua looks it up in a category of the database | Profile/CommandSets |
| QuestRelay::RemoveQuestItem | pQuestItem | Inventory.Item/Item | getters of its settings are handed it (steam 0x1c007c, gog 0x171720) | Inventory/Items |
| QuestRelay::RemoveStateTag | pStateTag | Tags/Tags | Lua looks it up in a category of the database | Tags |
| QuestRelay::ResetObjective | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| QuestRelay::ResetObjectiveList | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::SetCheckpointRecord | pCheckpointRecord | Quest.Checkpoint/Checkpoint | Lua looks it up in a category of the database | Quest/Checkpoints |
| QuestRelay::SetDistanceFailureReason | pDistanceFailureReason | Quest.FailureReason/FailureReason | Lua looks it up in a category of the database | Quest/FailureReason |
| QuestRelay::SetFactionMemberTarget | pFactionMemberTarget | not known | Lua looks it up in the database | Faction/PresetMembers |
| QuestRelay::SetFactionMemberTarget_Job | pFactionMemberTargetJob | Quest.Job/Job | Lua looks it up in a category of the database | Quest/Jobs/Definition |
| QuestRelay::SetFailObjectWithFakeObjective | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| QuestRelay::SetFailureReason | pFailureReason | Quest.FailureReason/FailureReason | Lua looks it up in a category of the database | Quest/FailureReason |
| QuestRelay::SetObjectiveHealthBar | pObjective | Quest.Objective/Objective | getters of its settings are handed it (steam 0x4aedb4, gog 0x5e55cc) | Quest/Objectives |
| QuestRelay::SetObjectiveListProgressMax | pObjectiveList | Quest.ObjectiveList/ObjectiveList | Lua looks it up in a category of the database | Quest/ObjectiveLists |
| QuestRelay::SetObjectiveProgressMax | pObjective | Quest.Objective/Objective | Lua looks it up in a category of the database | Quest/Objectives |
| QuestRelay::SetPlayerDeathFailureReason | pPlayerDeathFailureReason | Quest.FailureReason/FailureReason | Lua looks it up in a category of the database | Quest/FailureReason |
| QuestRelay::SetSimEventResultType | pSimEventResultType | Faction.SimEventResultType/SimEventResultType | Lua looks it up in a category of the database | Faction/Events/SimEventResultTypePicker |
| QuestRelay::StartSlowMo | pSlowMo | SlowMo/SlowMo | Lua looks it up in a category of the database | SlowMo |
| QuestSystem::MarkQuestComplete | pQuest | Quest.Quest/Quest | getters of its settings are handed it (steam 0x16d2cc, gog 0x49f690) |  |
| ResurrectionTower::OverrideCombatMaterialTransform | pMaterialTransform | Combat.MaterialTransform/MaterialTransform | getters of its settings are handed it (steam 0x1a0da1c, gog 0x1a2f750) | Combat/FX/MaterialController/Transforms |
| ScenarioOverrideVolume::GetSetsFromCategory | pArg2 | not known | Lua looks it up in the database | AI/SpawnAmbient/SpawnScenarioCategory |
| Sound::SendAudioHookKey | pKey | AudioHook.Key/Key | Lua looks it up in a category of the database | AudioHooks/Keys |
| System::ActivatePerspectivePuzzle | pPuzzle | PerspectivePuzzle.Puzzle/Puzzle | Lua looks it up in a category of the database | PerspectivePuzzle/Puzzle |
| System::DisableAlarm | pAlarm | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | getters of its settings are handed it (steam 0x11fcb4, gog 0x13b23c) | AI/SpawnAmbient/AlarmAreas |
| System::ElevateAlarmLevel | pSpawnAmbientAlarmArea | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | getters of its settings are handed it (steam 0x11fcb4, gog 0x13b23c) | AI/SpawnAmbient/AlarmAreas |
| System::SetAlarmLevel | pSpawnAmbientAlarmArea | AI.SpawnAmbientAlarmArea/SpawnAmbientAlarmArea | getters of its settings are handed it (steam 0x11fcb4, gog 0x13b23c) | AI/SpawnAmbient/AlarmAreas |
| System::SetAlarmLevel | pSpawnAmbientAlarmLevel | AI.SpawnAmbientAlarmLevel/SpawnAmbientAlarmLevel | Lua looks it up in a category of the database | AI/SpawnAmbient/AlarmLevels |

Categories whose name and getters say two types: Inventory/GemSocketType: Inventory.GemSocketType/GemSocketType, Inventory.Item/Item.

## The objects the game saves, from the classes (11 pointers, 4 keys)

Each pointer leads to an object of `include/sow/saved.hpp`: a function that works on objects of that kind alone is handed what it points to, on every build (roadmap 3.16, sdkgen/savedptrs.py). What the classes do through it joins what the saved objects' own code does with FactionMember, FactionMemberInventory, Inventory, SMCStorage, SimEvent.

- CCharacter.m_pInventory +0x2348: saved::Inventory*
- CPlayerObj.m_pUnk2EC8 +0x2EC8: saved::SMCStorage*
- CWorldUICharacter.m_pUnk0768 +0x768: saved::Inventory*
- CombatProp.m_pUnk03F8 +0x3F8: saved::Inventory*
- FactionMemberProp.m_pUnk03A0 +0x3A0: saved::FactionMember*
- FactionMemberProp.m_pUnk03D8 +0x3D8: saved::Inventory*
- InventoryItem.m_pUnk0180 +0x180: saved::Inventory*
- PortraitLocation.m_pUnk0148 +0x148: saved::SMCStorage*
- PortraitLocation.m_pUnk01A0 +0x1A0: saved::FactionMemberInventory*
- Quest.m_pUnk0210 +0x210: saved::SimEvent*
- WorldUIMenuManager.m_pUnk0428 +0x428: saved::SimEvent*
- AISpawnerAmbientGangSimEvent +0x1C8: a captain's key
- AISpawnerAmbientNemesis +0x1C0: a captain's key
- CCharacter +0x2708: a captain's key
- InventoryItemUI +0x8C0: a captain's key

## The engine's objects the classes hold (27 members)

Each member leads to an object of `include/sow/engine/`: every new object the class's own code stores there is one the engine makes, on every build (roadmap 3.20, sdkgen/engineptrs.py).

- CAnimatedExtra.m_pUnk03E8 +0x3E8: engine::CMaterialOverrideHandle*
- CCharacter.m_pUnk29A8 +0x29A8: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk0198 +0x198: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01A0 +0x1A0: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01A8 +0x1A8: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01B0 +0x1B0: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01B8 +0x1B8: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01C0 +0x1C0: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01C8 +0x1C8: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01D0 +0x1D0: engine::CMaterialOverrideHandle*
- CharacterSeverModel.m_pUnk01D8 +0x1D8: engine::CMaterialOverrideHandle*
- CinematicMaterialController.m_pUnk0140 +0x140: engine::CMaterialOverrideHandle*
- FireProp.m_pUnk01C0 +0x1C0: engine::CMaterialOverrideHandle*
- FrontEndWorldManager.m_pUnk0128 +0x128: engine::EngineMade_078_018*
- OutdoorShadowComponent.m_pUnk0120 +0x120: engine::EngineMade_090_012*
- ParticleSurface.m_pUnk0128 +0x128: engine::EngineMade_090_012*
- QuestTrigger.m_pUnk01A0 +0x1A0: engine::EngineMade_078_018*
- SeeingStone.m_pUnk01E0 +0x1E0: engine::CMaterialOverrideHandle*
- SnowVolume.m_pUnk0170 +0x170: engine::CMaterialOverrideHandle*
- StreamingStamp.m_pUnk0170 +0x170: engine::EngineMade_078_018*
- WorldFocusPuzzle.m_pUnk01C0 +0x1C0: engine::CMaterialOverrideHandle*
- WorldMap.m_pUnk0170 +0x170: engine::EngineMade_090_002*
- WorldUIFort.m_pUnk0250 +0x250: engine::CMaterialOverrideHandle*
- WorldUIMapPointOfInterest.m_pUnk0190 +0x190: engine::CMaterialOverrideHandle*
- WorldUIMenuManager.m_pUnk02E8 +0x2E8: engine::EngineMade_078_018*
- WorldUIZoneMap.m_pUnk0140 +0x140: engine::EngineMade_018_067*
- WorldUIZoneMap.m_pUnk0148 +0x148: engine::CMaterialOverrideHandle*

## Functions the exe's own texts name (66 confirmed, 95 leads)

Each says its own name in a text it loads (roadmap 3.20, sdkgen/said.py). A confirmed one is shown to be a method of that class by something else too, and has an ID; a LEAD may be the function's caller, with the function written out in place, or the name a thread's or a timer's. The parameters are those after the object.

| Function | steam-1.21 | gog-1.21 | Status | Result and parameters |
| --- | --- | --- | --- | --- |
| AK::BankManager | 0x1312008 | 0x133d39c | LEAD | not proven () |
| AK::EventManager | 0x1310c10 | 0x133bfa4 | LEAD | not proven () |
| AK::IOThread | 0x132e474 | 0x1359808 | LEAD | not proven (void*) |
| AvmSprite::SpriteGotoAndPlay | 0x12a6a70 | 0x12d2054 | LEAD | not proven (...) |
| AvmSprite::SpriteGotoAndStop | 0x12a6b5c | 0x12d2140 | LEAD | not proven (...) |
| BitmapData::LoadBitmap | 0x12dba84 | 0x1306e18 | LEAD | not proven (void*) |
| CCinematicMgr::SendInstruction | 0x179aab8 | 0x17c5740 | LEAD | not proven (uint64, uint64) |
| CGameAudioManagerThread::AddKey | 0x18e560 | 0x1fabf4 | LEAD | not proven (void*, uint64, uint64) |
| CGameAudioManagerThread::AddRequest | 0x760eb0 | 0x75ca48 | LEAD | not proven (void*) |
| CInterfaceMgr::Init | 0x17804c4 | 0x17ab734 | LEAD | bool () |
| CLifetimeSet::SetElement | 0x1caa490 | 0x1cc5170 | LEAD | void* (void*) |
| CRenderComputeBufferHandle::Release | 0x25458c | 0x1104cc | LEAD | not proven () |
| CRenderComputeTextureHandle::Release | 0x6b4a88 | 0x6b2cec | LEAD | not proven () |
| CRenderDynamicComputeBufferHandle::Release | 0x661108 | 0x655f4c | LEAD | not proven () |
| CRenderGPUInfo::AddRef | 0x1cb4534 | 0x1ccf000 | LEAD | not proven () |
| CRenderResourceComputeBufferHandle::AddRef | 0x66b4fc | 0x65d060 | LEAD | not proven () |
| CRenderResourceComputeBufferHandle::Release | 0x3e23d8 | 0x1b8cf8 | LEAD | not proven () |
| CUIBannerWidget::CB_PopulateBannerWidget | 0x18f0684 | 0x19164b8 | LEAD | not proven (void*, ...) |
| CUIElementSequence::StartCurrentStep | 0x32b000 | 0x66ffcc | LEAD | not proven () |
| CUIHUDCharacterPresentation::IInitMember | 0xe7da4 | 0x665d74 | LEAD | not proven (void*, uint64, uint64, bool, uint8, uint8, uint8) |
| CUIHUDCharacterPresentation::IInitTwoMembers | 0x1917748 | 0x193c9e8 | LEAD | not proven (void*, void*, uint64, uint64, ...) |
| CUIHUDCharacterPresentation::ShowEnemyFeared | 0x1918298 | 0x193d538 | LEAD | not proven (void*, void*, ...) |
| CUIHUDCharacterPresentation::ShowEnemyTrait | 0x19185cc | 0x193d86c | LEAD | not proven (void*, void*) |
| CUIHUDCharacterPresentation::ShowFortDefenseWave | 0x19186dc | 0x193d97c | LEAD | not proven (void*, uint64) |
| CUIHUDCharacterPresentation::ShowFortIntroBanner | 0x19189c4 | 0x193dc64 | LEAD | not proven (...) |
| CUIHUDQuestSelected::Populate | 0x4a7960 | 0x641c70 | LEAD | not proven () |
| CUIHUDQuestSelected::Refresh | 0x4aea60 | 0x66bd84 | LEAD | not proven (uint8, void*) |
| CUIHUDTimer::BeginTimerUpdates | 0x190ebf8 | 0x1933e98 | LEAD | not proven () |
| CUIMgr::Render | 0x1ab28c | 0x28c4bc | LEAD | not proven (uint64, uint64, uint64, uint64, uint64, ...) |
| CUIPauseMenuBaseLayer::AgoraTimeout | 0x195fcbc | 0x1984c5c | LEAD | not proven (void*) |
| CUIPauseMenuBaseLayer::OnActivate | 0x1961068 | 0x1985f64 | MEASURED | not proven (bool, ...) |
| Directory::md5Hash | 0xa070b0 | 0x9d8c50 | MEASURED | not proven (void*, void*, ...) |
| DisplayObjContainer::ReplaceDisplayObject | 0x6e5634 | 0x479cb0 | LEAD | not proven (void*, void*, void*) |
| DrawText::ProcessImageTags | 0x121c2f0 | 0x1248870 | LEAD | not proven (void*, void*) |
| FAMgr::OnRemoveSlotAI | 0x4a360c | 0x54c44c | LEAD | not proven (void*) |
| FactionMgr::EquipFortUpgrade | 0x746138 | 0x73f588 | MEASURED | not proven (void*, void*) |
| FactionMgr::RemoveFortUpgrade | 0x1b5e39c | 0x1b7c898 | MEASURED | not proven (void*, void*) |
| FactionMgr::RemoveNonPlayerPurchasedFortUpgrade | 0x1b5e540 | 0x1b7ca44 | MEASURED | not proven (void*, void*) |
| FactionMgr::UnequipFortUpgrade | 0x1b5f440 | 0x1b7d968 | MEASURED | not proven (void*, void*) |
| Field::createFromStaticType | 0x145c2d8 | 0x1487624 | LEAD | not proven (uint64, void*) |
| FileStorageSyncWorker::cleanupOlderFileVersions | 0x9d2420 | 0x9a8bf0 | LEAD | not proven (void*, void*) |
| FileStorageSyncWorker::getLatestFileVersion | 0x9d2f00 | 0x9a96d0 | LEAD | not proven (void*, void*, uint64, uint64, void*) |
| FileStorageSyncWorker::initialize | 0x9d3b20 | 0x9aa2f0 | LEAD | not proven (void*, void*, uint64, uint8, void*) |
| Foo::wasDeleted | 0x13fb0d0 | 0x142641c | LEAD | not proven () |
| ForwardingPointerImpl::setValue | 0x6455320 | 0x147eddc | MEASURED | not proven (void*) |
| HAL::BeginFrame | 0x546ad0 | 0x3ac8e4 | LEAD | not proven (...) |
| HAL::ClearSolidRectangle | 0x1caeb78 | 0x1cc9858 | LEAD | not proven (void*, void*, bool) |
| HAL::DrawProcessedComplexMeshes | 0x63fadc | 0x62f6fc | LEAD | not proven (void*, void*, ...) |
| HAL::DrawProcessedPrimitive | 0x21aa38 | 0x2540b8 | LEAD | not proven (void*, void*, uint64) |
| HAL::DrawableCompare | 0x1caedf8 | 0x1cc9ad8 | LEAD | not proven (void*, uint64, ...) |
| HAL::DrawableCopyPixels | 0x1caeec8 | 0x1cc9ba8 | LEAD | not proven (uint64, uint64, uint64, uint8, uint8) |
| HAL::DrawableCopyback | 0x1caefb4 | 0x1cc9c94 | LEAD | not proven (void*, uint64, uint64, uint32, ...) |
| HAL::DrawableCxform | 0x1caf0f4 | 0x1cc9dd4 | LEAD | not proven (void*, uint64, uint64) |
| HAL::DrawableMerge | 0x1caf364 | 0x1cca044 | LEAD | not proven (void*, uint64, uint64) |
| HAL::DrawablePaletteMap | 0x1caf43c | 0x1cca11c | LEAD | not proven (uint64, uint32, void*, ...) |
| HAL::PopMask | 0x20d440 | 0x2468f0 | LEAD | not proven (...) |
| HAL::PushBlendMode | 0x5fda54 | 0x5ddcac | LEAD | not proven (void*, ...) |
| HAL::PushFilters | 0x2146d4 | 0x24db50 | LEAD | not proven (void*, ...) |
| HAL::PushMask_BeginSubmit | 0x20de7c | 0x24732c | LEAD | not proven (void*, ...) |
| HAL::PushRenderTarget | 0x20efec | 0x24849c | LEAD | not proven (void*, uint64, void*, void*) |
| HAL::applyDepthStencilMode | 0x219274 | 0x2528f4 | LEAD | not proven (int32, uint64, ...) |
| HAL::beginDisplay | 0x21063c | 0x249aec | LEAD | not proven (void*, ...) |
| HAL::drawMaskClearRectangles | 0x20e2fc | 0x2477ac | LEAD | not proven (uint64, uint32, ...) |
| IConvexShape::getMaxIndex | 0x5705070 | 0xa66a00 | MEASURED | not proven () |
| ImageCreator::LoadProtocolImage | 0x128f834 | 0x12baf8c | LEAD | not proven (void*, void*, ...) |
| LibwebsocketsTransport::onWriteable | 0x9f5e30 | 0x9c8840 | LEAD | not proven (...) |
| LibwebsocketsTransport::send | 0x53b5a80 | 0x9c8c40 | MEASURED | not proven (uint64, uint64, ...) |
| Load::toOwnedResource | 0x13e88f0 | 0x1413c3c | LEAD | not proven (void*, void*) |
| Load::toVarInplace | 0x4bc9a0 | 0x1c9380 | LEAD | not proven (void*, uint64, uint64, uint64) |
| PlayerCombat::InternalExitCombat | 0x5b6484 | 0x4b031c | LEAD | not proven (bool) |
| Realtime::connectToServer | 0x9b0860 | 0x9872b0 | LEAD | not proven (void*, void*, int32) |
| RealtimeWebsocketConnection::send | 0x53aa520 | 0x9c6990 | MEASURED | not proven (uint64, uint64, ...) |
| SimplexBoundingSphere::Expand | 0xbf0580 | 0xbbfe00 | LEAD | not proven (uint64) |
| Sprite::AddDisplayObject | 0x2a5df0 | 0x486cec | LEAD | not proven (void*, uint64, uint64, uint64, uint32, uint32, void*, uint64) |
| TthkMath2d::convexHullIndices | 0x3d15f8 | 0x400c88 | LEAD | not proven (void*) |
| TthkSerialize::Save | 0x13e79f0 | 0x1412d3c | LEAD | not proven (void*, void*, void*) |
| XMLNode::appendChild | 0x12bc4f8 | 0x12e7a8c | LEAD | not proven (...) |
| XMLNodeCtorFunction::GlobalCtor | 0x12bdbb4 | 0x12e9148 | LEAD | not proven (...) |
| XMLNodeObject::SetMember | 0x12be938 | 0x12e9ecc | LEAD | not proven (void*, void*, void*, uint64) |
| avArray::print | 0xa1cc00 | 0x9ee700 | MEASURED | not proven () |
| avBinaryType::packIntoRecord | 0x54feec0 | 0x9f2920 | MEASURED | not proven (void*, void*) |
| avBinaryType::print | 0x54ff940 | 0x9f29c0 | MEASURED | not proven () |
| avBinaryType::unpackFromBuffer | 0x5500960 | 0x9f2a70 | MEASURED | not proven (void*, ...) |
| avBitstructType::print | 0x554aa60 | 0x9fb430 | MEASURED | not proven () |
| avBool::packIntoRecord | 0x5505e80 | 0x9f2d20 | MEASURED | not proven (void*, void*) |
| avBool::print | 0x55069a0 | 0x9f2dc0 | MEASURED | not proven () |
| avBool::unpackFromBuffer | 0x55074f0 | 0x9f2e20 | MEASURED | not proven (void*) |
| avByteBuffer::readInt32 | 0xa25580 | 0x9f65b0 | LEAD | not proven (void*, bool) |
| avByteBuffer::readTypeFromBuffer | 0xa25780 | 0x9f67b0 | LEAD | bool (uint32) |
| avByteBuffer::readUChar8 | 0xa25810 | 0x9f6840 | LEAD | bool (void*) |
| avDatetimeType::packIntoRecord | 0x55285e0 | 0x9f3e80 | MEASURED | not proven (void*, void*) |
| avDatetimeType::print | 0x5529440 | 0x9f3f20 | MEASURED | not proven () |
| avFloat32::packIntoRecord | 0x5520130 | 0x9f3ac0 | MEASURED | not proven (void*, void*) |
| avFloat32::print | 0x5522780 | 0x9f3c00 | MEASURED | not proven () |
| avFloat64::packIntoRecord | 0x5520d70 | 0x9f3b60 | MEASURED | not proven (void*, void*) |
| avFloat64::print | 0x55234b0 | 0x9f3c40 | MEASURED | not proven () |
| avHashMap::print | 0x552ecc0 | 0x9f5430 | MEASURED | not proven () |
| avHashMap::unpackFromBuffer | 0xa24660 | 0x9f5700 | MEASURED | not proven (void*) |
| avInt32::packIntoRecord | 0x55125a0 | 0x9f3480 | MEASURED | not proven (void*, void*) |
| avInt32::print | 0x5513220 | 0x9f3520 | MEASURED | not proven () |
| avInt64::packIntoRecord | 0x550cba0 | 0x9f3040 | MEASURED | not proven (void*, void*) |
| avInt64::print | 0x550dbd0 | 0x9f30e0 | MEASURED | not proven () |
| avMutex::lock | 0x554f800 | 0x9fca10 | MEASURED | not proven () |
| avMutex::unlock | 0x5550330 | 0x9fca60 | MEASURED | not proven (...) |
| avNoneType::packIntoRecord | 0x5533500 | 0x9f5a60 | MEASURED | not proven (void*, void*, ...) |
| avNoneType::print | 0x55344a0 | 0x9f5ae0 | MEASURED | not proven () |
| avTransportRequest::setupRequestBuffer | 0xa2aca0 | 0x9fbcd0 | MEASURED | bool () |
| avTransportRequest::setupRequestUrl | 0xa2b100 | 0x9fc130 | MEASURED | not proven (...) |
| avTransportRequest::unpackJsonResponseBuffer | 0xa2b440 | 0x9fc470 | LEAD | not proven (uint64, ...) |
| avTransportRequest::unpackResponseBuffer | 0xa2b790 | 0x9fc7c0 | LEAD | not proven (void*, ...) |
| avUByte::print | 0x5517720 | 0x9f3730 | MEASURED | not proven () |
| avUInt64::print | 0x55419b0 | 0x9f7050 | MEASURED | not proven () |
| avUnion::packIntoRecord | 0xa24c90 | 0x9f5d30 | MEASURED | not proven (void*, void*, ...) |
| avUnion::print | 0x553ae80 | 0x9f6060 | MEASURED | not proven () |
| avUtf8String::packIntoRecord | 0x54f82d0 | 0x9f23e0 | MEASURED | not proven (void*, void*) |
| avUtf8String::print | 0x54f9140 | 0x9f2490 | MEASURED | not proven () |
| avUtf8String::setFromWChar | 0xa21250 | 0x9f24e0 | MEASURED | not proven (uint64, ...) |
| avUtf8String::unpackFromBuffer | 0x54f9e20 | 0x9f2640 | MEASURED | not proven (void*) |
| avWinHttpRequest::addHeadersFrom | 0xa27040 | 0x9f8070 | MEASURED | not proven (void*) |
| avWinHttpRequest::dispatchWinHttpStatusChangeEvent | 0xa27610 | 0x9f8640 | LEAD | not proven (void*) |
| avWinHttpRequest::init | 0xa27c00 | 0x9f8c30 | MEASURED | bool (...) |
| avWinHttpRequest::onHeadersAvailable | 0xa28350 | 0x9f9380 | LEAD | not proven () |
| avWinHttpRequest::onSendRequestComplete | 0xa28bb0 | 0x9f9be0 | LEAD | not proven () |
| avWinHttpRequest::onWriteComplete | 0xa28f80 | 0x9f9fb0 | LEAD | not proven () |
| avWinHttpRequest::shutdown | 0xa290a0 | 0x9fa0d0 | MEASURED | not proven () |
| avWinHttpRequest::startReadData | 0xa29390 | 0x9fa3c0 | LEAD | not proven () |
| avWinHttpRequest::startRequest | 0xa29690 | 0x9fa6c0 | MEASURED | not proven () |
| avWinHttpTransport::createConnectionForClient | 0xa1e160 | 0x9efc10 | LEAD | not proven (uint64, ...) |
| avWinHttpTransport::doRequest | 0x54ef9a0 | 0x9efdc0 | MEASURED | not proven (uint64, uint64, ...) |
| avWinHttpTransport::init | 0xa1e940 | 0x9f03f0 | MEASURED | bool () |
| avWinHttpTransport::shutdown | 0xa1ea70 | 0x9f0520 | MEASURED | not proven () |
| buffer_hkHashMapDetail::Index | 0x13eb238 | 0x1416584 | LEAD | not proven (void*, ...) |
| hclStorageSetupMesh::getBoneFromSkinTransform | 0x147dd44 | 0x14a9090 | MEASURED | not proven (int32, void*, ...) |
| hclStorageSetupMesh::getBoneName | 0x147dde8 | 0x14a9134 | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getEdgeChannelName | 0x649fbc0 | 0x14a928c | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getEdgeChannelType | 0x147dfc4 | 0x14a9310 | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getSetupMeshSection | 0x147e044 | 0x14a9390 | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getTriangleChannelName | 0x147e190 | 0x14a94dc | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getTriangleChannelType | 0x147e214 | 0x14a9560 | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getVertexChannelName | 0x147e35c | 0x14a96a8 | MEASURED | not proven (int32, ...) |
| hclStorageSetupMesh::getVertexChannelType | 0x147e3dc | 0x14a9728 | MEASURED | not proven (int32, ...) |
| hclStorageSetupMeshSection::getBoneInfluence | 0x649b6f0 | 0x14a82ec | LEAD | not proven (int32, int32, void*, void*) |
| hclStorageSetupMeshSection::getEdgeSelectionArray | 0x147d0a0 | 0x14a83ec | LEAD | not proven (void*, int32, void*, void*) |
| hclStorageSetupMeshSection::getNumberOfBoneInfluences | 0x147d1ec | 0x14a8538 | LEAD | not proven (int32, ...) |
| hclStorageSetupMeshSection::getTriangle | 0x649dea0 | 0x14a860c | LEAD | not proven (void*, int32, void*) |
| hclStorageSetupMeshSection::getTriangleSelectionArray | 0x147d35c | 0x14a86a8 | LEAD | not proven (void*, int32, void*, void*) |
| hclStorageSetupMeshSection::getVertexBiTangent | 0x147d4ac | 0x14a87f8 | LEAD | not proven (void*, int32, void*) |
| hclStorageSetupMeshSection::getVertexFloatValue | 0x147d53c | 0x14a8888 | LEAD | not proven (void*, int32, int32, void*) |
| hclStorageSetupMeshSection::getVertexNormal | 0x147d67c | 0x14a89c8 | LEAD | not proven (void*, int32, void*) |
| hclStorageSetupMeshSection::getVertexPosition | 0x147d7ac | 0x14a8af8 | LEAD | not proven (void*, int32, void*) |
| hclStorageSetupMeshSection::getVertexSelectionArray | 0x147d83c | 0x14a8b88 | LEAD | not proven (void*, int32, void*, void*) |
| hclStorageSetupMeshSection::getVertexTangent | 0x649eec0 | 0x14a8ccc | LEAD | not proven (void*, int32, void*) |
| hkString::strNcmp | 0x13f8e00 | 0x142414c | LEAD | not proven () |
| hkaiSingleCharacterBehavior::getSavedCharacterState | 0x159c3f8 | 0x15c7744 | MEASURED | not proven () |
| hkgpConvexHull::ensureContainment | 0xa69a70 | 0xa3aaa0 | LEAD | not proven (void*, void*) |
| hkgpMesh::fixTJunctions | 0xa8cb10 | 0xa5db40 | LEAD | not proven (float, uint8, ...) |
| hknpBroadPhase::setFromCopy | 0x156dac8 | 0x1598e14 | MEASURED | not proven () |
| hknpCollisionDetector::collide | 0x661b740 | 0x15744bc | MEASURED | not proven () |
| hknpVehicleLinearCastWheelCollide::setCollisionFilterInfo | 0x155e08c | 0x15893d8 | MEASURED | not proven () |
| hkp6DofConstraintData::setBodyToNotify | 0x6567780 | 0x15637fc | MEASURED | not proven (uint8) |
| hkp6DofConstraintData::setBreachImpulse | 0x1538524 | 0x1563870 | MEASURED | not proven (float) |

Named by one build's texts only (5), LEADS all:

- CInventory::IUpdatePersistentInventory: gog-1.21 0x1beb358
- CheatMgr::InitCheats: gog-1.21 0x18376c4
- FactionMgr::DEBUG_SetFortToUpgradeGroup: gog-1.21 0x1b79f18
- FactionMgr::ResetFaction: gog-1.21 0x1b7cc88
- FactionMgr::UpdateBundleVolumes: gog-1.21 0x1819d4

## References to objects that may go (661, of 111 types)

Each is one object in place, by its tables, and leads to what every reference of its type is shown to lead to (roadmap 3.18, sdkgen/references.py). 492 say what that is.

- AINodeAnimatedAttack.m_refUnk02C8 +0x2C8: Reference<AINodeBattleUnk0268View>
- AINodeAnimatedAttack.m_refUnk02F8 +0x2F8: Reference<AINodeBattleUnk0268View>
- AINodeAnimatedAttack.m_refUnk0328 +0x328: Reference<AINodeBattleUnk0268View>
- AINodeAttackFixedTarget.m_refUnk02C8 +0x2C8: Reference<AINodeBattleUnk0268View>
- AINodeAttract.m_refUnk02C0 +0x2C0: Reference<AINodeBattleUnk0268View>
- AINodeBattle.m_refUnk0248 +0x248: Reference<AINodeBattleUnk0268View>
- AINodeBattle.m_refUnk0278 +0x278: Reference<AINodeBattleUnk0268View>
- AINodeBattle.m_refUnk03D8 +0x3D8: Reference<void>
- AINodeBattle.m_refUnk0480 +0x480: Reference<void>
- AINodeBattleUnk0570View.m_refUnk0040 +0x40: Reference<NavMarkerUnk0180View>
- AINodeBattleUnk0570View.m_refUnk0068 +0x68: Reference<BaseClass>
- AINodeBattleUnk0570View.m_refUnk0090 +0x90: Reference<BaseClass>
- AINodeConfinement.m_refUnk0180 +0x180: Reference<AINodeBattleUnk0268View>
- AINodeDetour.m_refUnk02C0 +0x2C0: Reference<AINodeBattleUnk0268View>
- AINodeDetour.m_refUnk02F0 +0x2F0: Reference<AINodeBattleUnk0268View>
- AINodeElevateTransientAlarm.m_refUnk02C0 +0x2C0: Reference<AINodeBattleUnk0268View>
- AINodeElevateTransientAlarm.m_refUnk02F0 +0x2F0: Reference<AINodeBattleUnk0268View>
- AINodeFixedArcher.m_refUnk02C0 +0x2C0: Reference<AINodeBattleUnk0268View>
- AINodeFixedArcher.m_refUnk02F0 +0x2F0: Reference<AINodeBattleUnk0268View>
- AINodeFixedArcher.m_refUnk0320 +0x320: Reference<AINodeBattleUnk0268View>
- AINodeFlee.m_refUnk02C0 +0x2C0: Reference<AINodeBattleUnk0268View>
- AINodeGather.m_refUnk0250 +0x250: Reference<AINodeBattleUnk0268View>
- AINodeGather.m_refUnk0280 +0x280: Reference<AINodeBattleUnk0268View>
- AINodeGoto.m_refUnk0248 +0x248: Reference<AINodeBattleUnk0268View>
- AINodeMenacePlace.m_refUnk02C0 +0x2C0: Reference<AINodeBattleUnk0268View>
- AINodeRangedAttack.m_refUnk02C8 +0x2C8: Reference<AINodeBattleUnk0268View>
- AINodeRangedAttack.m_refUnk02F8 +0x2F8: Reference<AINodeBattleUnk0268View>
- AINodeRangedAttack.m_refUnk0328 +0x328: Reference<AINodeBattleUnk0268View>
- AINodeSmartObject.m_refUnk0258 +0x258: Reference<AINodeSmartObjectUnk0278View>
- AINodeSmartObject.m_refUnk0288 +0x288: Reference<NavMarker>
- AINodeUsableAbstract.m_refUnk0178 +0x178: Reference<NPC>
- AINodeUsableAbstract.m_refUnk01A0 +0x1A0: Reference<NPC>
- AINodeUsableAbstract.m_refUnk01C8 +0x1C8: Reference<NPC>
- AINodeUsableAbstract.m_refUnk0208 +0x208: Reference<AINodeUsableAbstractUnk0228View>
- AISpawnCloset.m_refUnk0148 +0x148: Reference<ResurrectionTowerUnk0158View>
- AISpawnCloset.m_refUnk0170 +0x170: Reference<Prop>
- AISpawnerAmbientBodyGuard.m_refUnk01C0 +0x1C0: Reference<void>
- AISpawnerAmbientGangMember.m_refUnk01C0 +0x1C0: Reference<void>
- AISpawnerAmbientSet.m_refUnk01D0 +0x1D0: Reference<Unk01F0View>
- AISpawnerAmbientSimEvent.m_refUnk01C0 +0x1C0: Reference<Quest>
- AIStimulusEmitterPersistent.m_refUnk0120 +0x120: Reference<CCharacterUnk21B0View>
- AnimatedCameraAnchor.m_refUnk0308 +0x308: Reference<CCharacterUnk05C8View>
- AnimatedCameraAnchorUnk01E8View.m_refUnk01F0 +0x1F0: Reference<BaseClass>
- AnimatedCameraAnchorUnk0208View.m_refUnk0050 +0x50: Reference<GameBase>
- AnimatedCameraAnchorUnk02E0View.m_refUnk00F8 +0xF8: Reference<BaseClass>
- AnimatedCameraRig.m_refUnk0350 +0x350: Reference<BaseClass>
- AtmosphereLinear.m_refUnk0140 +0x140: Reference<AtmosphereLinearUnk0160View>
- AtmosphereLinear.m_refUnk0168 +0x168: Reference<AtmosphereLinearUnk0160View>
- AtmosphereSpatialBlend.m_refUnk0150 +0x150: Reference<AtmosphereLinearUnk0160View>
- AtmosphereSpatialBlend.m_refUnk0178 +0x178: Reference<AtmosphereLinearUnk0160View>
- AvianMarker.m_refUnk01B0 +0x1B0: Reference<Unk01D0View>
- AvianObject.m_refUnk0318 +0x318: Reference<CCharacterUnk05C8View>
- AvianObject.m_refUnk04B0 +0x4B0: Reference<CCharacterCombatView>
- AvianObject.m_refUnk04D8 +0x4D8: Reference<CCharacterCombatView>
- CAnimatedExtra.m_refUnk0120 +0x120: Reference<BaseClass>
- CAnimatedExtra.m_refUnk0148 +0x148: Reference<CAnimatedExtraUnk0168View>
- CAnimatedExtra.m_refUnk0358 +0x358: Reference<CCharacterUnk05C8View>
- CBehaviorVisualization.m_refUnk0570 +0x570: Reference<BaseClass>
- CBehaviorVisualization.m_refUnk0628 +0x628: Reference<CCharacterUnk1970View>
- CBehaviorVisualization.m_refUnk0658 +0x658: Reference<CBehaviorVisualizationUnk0678View>
- CBehaviorVisualization.m_refUnk07D0 +0x7D0: Reference<CBehaviorVisualizationUnk0678View>
- CBehaviorVisualization.m_refUnk0878 +0x878: Reference<void>
- CBehaviorVisualization.m_refUnk0C70 +0xC70: Reference<void>
- CBehaviorVisualization.m_refUnk6FC0 +0x6FC0: Reference<BaseClass>
- CBehaviorVisualization.m_refUnk6FF0 +0x6FF0: Reference<BaseClass>
- CBehaviorVisualization.m_refUnk7020 +0x7020: Reference<BaseClass>
- CBehaviorVisualization.m_refUnkE918 +0xE918: Reference<void>
- CBehaviorVisualization.m_refUnkF718 +0xF718: Reference<CCharacterUnk05C8View>
- CBehaviorVisualization::Unk08B8View.m_refUnk0018 +0x18: Reference<void>
- CBehaviorVisualization::Unk0BA8View.m_refUnk0058 +0x58: Reference<void>
- CBehaviorVisualization::Unk0BA8View.m_refUnk0080 +0x80: Reference<void>
- CBehaviorVisualization::Unk0BD8View.m_refUnk0020 +0x20: Reference<void>
- CBehaviorVisualization::Unk0BD8View.m_refUnk0048 +0x48: Reference<void>
- CCharacter.m_refUnk0580 +0x580: Reference<CCharacter>
- CCharacter.m_refUnk05A8 +0x5A8: Reference<CCharacterUnk05C8View>
- CCharacter.m_refUnk1950 +0x1950: Reference<CCharacterUnk1970View>
- CCharacter.m_refUnk1E50 +0x1E50: Reference<CCharacter>
- CCharacter.m_refUnk2090 +0x2090: Reference<Quest>
- CCharacter.m_pActiveQuest +0x20D8: Quest*, in a reference
- CCharacter.m_refUnk2190 +0x2190: Reference<CCharacterUnk21B0View>
- CCharacter.m_refUnk21B8 +0x21B8: Reference<CCharacterUnk21B0View>
- CCharacter.m_refUnk21E0 +0x21E0: Reference<CCharacterUnk21B0View>
- CCharacter.m_refUnk2208 +0x2208: Reference<CCharacterUnk21B0View>
- CCharacter.m_refUnk2230 +0x2230: Reference<CCharacterUnk21B0View>
- CCharacter.m_refUnk2268 +0x2268: Reference<InventoryItem>
- CCharacter.m_refUnk22C0 +0x22C0: Reference<CCharacterUnk22E0View>
- CCharacter.m_refUnk22E8 +0x22E8: Reference<CCharacterUnk1970View>
- CCharacter.m_refUnk2310 +0x2310: Reference<CCharacterUnk1970View>
- CCharacter.m_refUnk2358 +0x2358: Reference<CAnimatedExtraUnk0168View>
- CCharacter.m_refUnk24C8 +0x24C8: Reference<BaseClass>
- CCharacter.m_pMount +0x2578: CCharacter*, in a reference
- CCharacter.m_pRider +0x25A0: CCharacter*, in a reference
- CCharacter.m_refUnk25A8 +0x25A8: Reference<void>
- CCharacter.m_refUnk2600 +0x2600: Reference<CCharacterCombatView>
- CCharacter.m_pCombat +0x26A8: CCharacterCombatView*, in a reference
- CCharacter.m_refUnk26B0 +0x26B0: Reference<Unk26D0View>
- CCharacter.m_refUnk2810 +0x2810: Reference<BaseClass>
- CCharacter.m_refUnk2900 +0x2900: Reference<BaseClass>
- CCharacter.m_refUnk2958 +0x2958: Reference<CCharacterCombatView>
- CCharacter.m_refUnk29B0 +0x29B0: Reference<BaseClass>
- CCharacter.m_pObjectAttachedTo +0x2B08: BaseClass*, in a reference
- CCharacter::Unk2808View.m_refUnk0018 +0x18: Reference<CCharacter>
- CCharacter::Unk2808View.m_refUnk0040 +0x40: Reference<CWorldUICharacter>
- CCharacter::Unk29D8View.m_refUnk0000 +0x0: Reference<BaseClass>
- CCharacter::Unk29D8View.m_refUnk0068 +0x68: Reference<GameBase>
- CCharacterCombatView.m_refUnk0088 +0x88: Reference<CCharacterCombatView>
- CCharacterCombatView.m_refUnk00B0 +0xB0: Reference<CCharacterCombatView>
- CCharacterCombatView.m_refUnk0218 +0x218: Reference<CCharacterUnk21B0View>
- CCharacterCombatView.m_refUnk0240 +0x240: Reference<void>
- CCharacterCombatView.m_refUnk0268 +0x268: Reference<void>
- CCharacterCombatView.m_refUnk0448 +0x448: Reference<CCharacterCombatView>
- CCharacterUnk22B0View.m_refUnk01E8 +0x1E8: Reference<CCharacterUnk05C8View>
- CCharacterUnk22E0View.m_refUnk0040 +0x40: Reference<CCharacterUnk05C8View>
- CCharacterUnk22E0View.m_refUnk0088 +0x88: Reference<BaseClass>
- CCharacterUnk2340View.m_refUnk0018 +0x18: Reference<BaseClass>
- CCharacterUnk2340View.m_refUnk0040 +0x40: Reference<void>
- CCharacterUnk2340View.m_refUnk0068 +0x68: Reference<saved::Inventory>
- CCharacterVisualization.m_refUnk0350 +0x350: Reference<CCharacterUnk05C8View>
- CCharacterVisualization.m_refUnk03C0 +0x3C0: Reference<CCharacterUnk22E0View>
- CCharacterVisualization.m_refUnk03E8 +0x3E8: Reference<CCharacterCombatView>
- CCharacterVisualization.m_refUnk0438 +0x438: Reference<BaseClass>
- CCharacterVisualization::Unk0460View.m_refUnk0000 +0x0: Reference<BaseClass>
- CCharacterVisualization::Unk0460View.m_refUnk0068 +0x68: Reference<GameBase>
- CClientCinematicEffectSeq.m_refUnk0178 +0x178: Reference<BaseClass>
- CClientCinematicEffectSeq.m_refUnk01A0 +0x1A0: Reference<BaseClass>
- CClientCinematicEffectSeq.m_refUnk01E8 +0x1E8: Reference<void>
- CClientCinematicModel.m_refUnk02F8 +0x2F8: Reference<CCharacterUnk22E0View>
- CClientCinematicModel::Unk02E0View.m_refUnk01E8 +0x1E8: Reference<CCharacterUnk05C8View>
- CClientKeyframer.m_refUnk0278 +0x278: Reference<BaseClass>
- CClientModelBase.m_refUnk02D0 +0x2D0: Reference<CCharacterUnk05C8View>
- CComplexAnimVisualization.m_refUnk0148 +0x148: Reference<Unk0168View>
- CGlyphItemModel.m_refUnk0158 +0x158: Reference<BaseClass>
- CGlyphItemModel.m_refUnk0180 +0x180: Reference<BaseClass>
- CGlyphItemModel.m_refUnk01C8 +0x1C8: Reference<void>
- CGlyphItemModel.m_refUnk0260 +0x260: Reference<BaseClass>
- CGlyphItemModel.m_refUnk0288 +0x288: Reference<BaseClass>
- CGlyphItemModel.m_refUnk02D0 +0x2D0: Reference<void>
- CGlyphItemModel.m_refUnk0520 +0x520: Reference<CCharacterUnk05C8View>
- CGlyphItemModel.m_refUnk0590 +0x590: Reference<BaseClass>
- CParameterVisualization.m_refUnk0158 +0x158: Reference<void>
- CPlayerObj.m_refUnk2C90 +0x2C90: Reference<CCharacter>
- CPlayerObj.m_refUnk2CE0 +0x2CE0: Reference<CCharacterCombatView>
- CPlayerObj.m_refUnk2D48 +0x2D48: Reference<BaseClass>
- CPlayerObj.m_pCheckpointRespawnObject +0x2D90: BaseClass*, in a reference
- CPlayerObj.m_refUnk2F28 +0x2F28: Reference<CCharacterUnk21B0View>
- CPlayerObj.m_refUnk2F50 +0x2F50: Reference<CCharacterUnk21B0View>
- CPlayerObj.m_refUnk3890 +0x3890: Reference<Unk38B0View>
- CPlayerObj.m_refUnk38B8 +0x38B8: Reference<CombatPropUnk04B0View>
- CPlayerObj.m_refUnk38E0 +0x38E0: Reference<CombatPropUnk04B0View>
- CPlayerObj.m_refUnk39D8 +0x39D8: Reference<CCharacter>
- CPlayerObj.m_refUnk3AD8 +0x3AD8: Reference<NavMarkerUnk0180View>
- CPlayerObj.m_refUnk3B00 +0x3B00: Reference<BaseClass>
- CPlayerObj.m_refUnk3B28 +0x3B28: Reference<BaseClass>
- CPlayerObj::Unk2F88View.m_refUnk01B8 +0x1B8: Reference<CCharacter>
- CPlayerObj::Unk2F88View.m_refUnk0298 +0x298: Reference<BaseClass>
- CPlayerObj::Unk2F88View.m_refUnk02D8 +0x2D8: Reference<CCharacterCombatView>
- CPlayerObj::Unk2F90View.m_refUnk0088 +0x88: Reference<BaseClass>
- CPlayerObj::Unk2F98View.m_refUnk00A8 +0xA8: Reference<void>
- CPlayerObj::Unk2FA0View.m_refUnk01C8 +0x1C8: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk01F0 +0x1F0: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk0250 +0x250: Reference<CCharacterUnk1970View>
- CPlayerObj::Unk2FA0View.m_refUnk0698 +0x698: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk06C0 +0x6C0: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk0730 +0x730: Reference<BaseClass>
- CPlayerObj::Unk2FA0View.m_refUnk07B0 +0x7B0: Reference<BaseClass>
- CPlayerObj::Unk2FA0View.m_refUnk0860 +0x860: Reference<void>
- CPlayerObj::Unk2FA0View.m_refUnk0890 +0x890: Reference<BaseClass>
- CPlayerObj::Unk2FA0View.m_refUnk0B80 +0xB80: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk0E48 +0xE48: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk0E70 +0xE70: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk0E98 +0xE98: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FA0View.m_refUnk0EC0 +0xEC0: Reference<CCharacterCombatView>
- CPlayerObj::Unk2FC0View.m_refUnk0290 +0x290: Reference<CCharacter>
- CPlayerObj::Unk2FC8View.m_refUnk0440 +0x440: Reference<CCharacter>
- CPlayerObj::Unk2FC8View.m_refUnk0468 +0x468: Reference<CCharacter>
- CPlayerObj::Unk2FC8View.m_refUnk0490 +0x490: Reference<CWorldUICharacter>
- CPlayerObj::Unk2FC8View.m_refUnk04F8 +0x4F8: Reference<NavMarkerUnk0180View>
- CPlayerObj::Unk2FC8View.m_refUnk0520 +0x520: Reference<BaseClass>
- CPlayerObj::Unk2FC8View.m_refUnk0548 +0x548: Reference<BaseClass>
- CPlayerObj::Unk2FC8View.m_refUnk0AD0 +0xAD0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk0D08 +0xD08: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk0DA8 +0xDA8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk0E68 +0xE68: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk10A0 +0x10A0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1140 +0x1140: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1200 +0x1200: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1438 +0x1438: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk14D8 +0x14D8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1598 +0x1598: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk17D0 +0x17D0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1870 +0x1870: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1930 +0x1930: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1B68 +0x1B68: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1C08 +0x1C08: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1CC8 +0x1CC8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1F00 +0x1F00: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk1FA0 +0x1FA0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2060 +0x2060: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2298 +0x2298: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2338 +0x2338: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk23F8 +0x23F8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2630 +0x2630: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk26D0 +0x26D0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2790 +0x2790: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk29C8 +0x29C8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2A68 +0x2A68: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2B28 +0x2B28: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2D60 +0x2D60: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2E00 +0x2E00: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2EC0 +0x2EC0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk2F60 +0x2F60: Reference<CPlayerObj>
- CPlayerObj::Unk2FC8View.m_refUnk2FA0 +0x2FA0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3000 +0x3000: Reference<CPlayerObj>
- CPlayerObj::Unk2FC8View.m_refUnk3048 +0x3048: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3140 +0x3140: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk32A8 +0x32A8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3410 +0x3410: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3578 +0x3578: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk36E0 +0x36E0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3848 +0x3848: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk39B0 +0x39B0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3A70 +0x3A70: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3B30 +0x3B30: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3BF0 +0x3BF0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3CE8 +0x3CE8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3E50 +0x3E50: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk3FB8 +0x3FB8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4120 +0x4120: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4288 +0x4288: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk43F0 +0x43F0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4558 +0x4558: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4618 +0x4618: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk46D8 +0x46D8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4C68 +0x4C68: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4DD0 +0x4DD0: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4F38 +0x4F38: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk4FD8 +0x4FD8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk5140 +0x5140: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk52A8 +0x52A8: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk5348 +0x5348: Reference<void>
- CPlayerObj::Unk2FC8View.m_refUnk53E8 +0x53E8: Reference<void>
- CPlayerObj::Unk2FD8View.m_refUnk0030 +0x30: Reference<void>
- CPlayerObj::Unk2FD8View.m_refUnk0058 +0x58: Reference<void>
- CPlayerObj::Unk2FE0View.m_refUnk0198 +0x198: Reference<BaseClass>
- CPlayerObj::Unk2FE0View.m_refUnk01C0 +0x1C0: Reference<BaseClass>
- CPlayerObj::Unk2FE0View.m_refUnk0208 +0x208: Reference<void>
- CPlayerObj::Unk2FE8View.m_refUnk00A0 +0xA0: Reference<BaseClass>
- CPlayerObj::Unk2FE8View.m_refUnk00C8 +0xC8: Reference<BaseClass>
- CPlayerObj::Unk2FE8View.m_refUnk0110 +0x110: Reference<void>
- CPlayerObjUnk3908View.m_refUnk0038 +0x38: Reference<BaseClass>
- CPlayerObjUnk3908View.m_refUnk0060 +0x60: Reference<BaseClass>
- CPlayerObjUnk3908View.m_refUnk00A8 +0xA8: Reference<void>
- CWorldUICharacter.m_refUnk0388 +0x388: Reference<CCharacter>
- CWorldUICharacter.m_refUnk0468 +0x468: Reference<BaseClass>
- CWorldUICharacter.m_refUnk04A8 +0x4A8: Reference<CCharacterCombatView>
- CWorldUICharacter.m_refUnk05F8 +0x5F8: Reference<CCharacterCombatView>
- CWorldUICharacter.m_refUnk0620 +0x620: Reference<CCharacterCombatView>
- CWorldUICharacter.m_refUnk0648 +0x648: Reference<CWorldUICharacter>
- CWorldUICharacter.m_refUnk0670 +0x670: Reference<CWorldUICharacter>
- CWorldUICharacter.m_refUnk0698 +0x698: Reference<Quest>
- CWorldUICharacter.m_refUnk06C0 +0x6C0: Reference<saved::SimEvent>
- CWorldUICharacter.m_refUnk06E8 +0x6E8: Reference<void>
- CWorldUICharacter.m_refUnk0780 +0x780: Reference<CCharacterUnk22E0View>
- CWorldUICharacter.m_refUnk0998 +0x998: Reference<CCharacterUnk05C8View>
- CWorldUICharacter.m_refUnk0A48 +0xA48: Reference<CCharacter>
- CWorldUICharacter.m_refUnk0A70 +0xA70: Reference<CWorldUICharacter>
- CWorldUICharacter::Unk0710View.m_refUnk0000 +0x0: Reference<GameBase>
- CWorldUICharacter::Unk0710View.m_refUnk0030 +0x30: Reference<BaseClass>
- CWorldUICharacter::Unk0710View.m_refUnk0058 +0x58: Reference<BaseClass>
- CWorldUICharacter::Unk0738View.m_refUnk0080 +0x80: Reference<WorldUIInteractable>
- CWorldUICharacter::Unk0740View.m_refUnk0000 +0x0: Reference<WorldUIInteractable>
- CWorldUICharacter::Unk0740View.m_refUnk0028 +0x28: Reference<CWorldUICharacter>
- CWorldUICharacter::Unk0740View.m_refUnk0050 +0x50: Reference<void>
- CWorldUICharacter::Unk0740View.m_refUnk0078 +0x78: Reference<void>
- CWorldUICharacter::Unk0740View.m_refUnk00A0 +0xA0: Reference<void>
- CWorldUICharacter::Unk0740View.m_refUnk00C8 +0xC8: Reference<void>
- CWorldUICharacter::Unk0740View.m_refUnk04D8 +0x4D8: Reference<void>
- CWorldUICharacter::Unk0748View.m_refUnk0040 +0x40: Reference<BaseClass>
- CWorldUICharacter::Unk0748View.m_refUnk0068 +0x68: Reference<BaseClass>
- CWorldUICharacter::Unk0748View.m_refUnk00B0 +0xB0: Reference<void>
- CWorldUICharacter::Unk0748View.m_refUnk0118 +0x118: Reference<WorldUIInteractable>
- CWorldUICharacter::Unk0750View.m_refUnk0098 +0x98: Reference<WorldUIInteractable>
- CWorldUICharacter::Unk0758View.m_refUnk0008 +0x8: Reference<WorldUIInteractable>
- CWorldUICharacter::Unk0760View.m_refUnk0008 +0x8: Reference<WorldUIInteractable>
- CWorldUICharacter::Unk0760View.m_refUnk0128 +0x128: Reference<CWorldUICharacter>
- CWorldUICharacter::Unk0760View.m_refUnk01A0 +0x1A0: Reference<BaseClass>
- CWorldUICharacter::Unk0760View.m_refUnk01C8 +0x1C8: Reference<BaseClass>
- CWorldUICharacter::Unk0760View.m_refUnk0210 +0x210: Reference<void>
- CWorldUICharacter::Unk0760View.m_refUnk02A8 +0x2A8: Reference<BaseClass>
- CWorldUICharacter::Unk0760View.m_refUnk02D0 +0x2D0: Reference<BaseClass>
- CWorldUICharacter::Unk0760View.m_refUnk0318 +0x318: Reference<void>
- CWorldUICharacter::Unk0770View.m_refUnk0000 +0x0: Reference<CCharacterCombatView>
- CWorldUICharacter::Unk0770View.m_refUnk0058 +0x58: Reference<BaseClass>
- CWorldUICharacter::Unk0770View.m_refUnk00B0 +0xB0: Reference<CWorldUICharacter>
- CWorldUICharacter::Unk0778View.m_refUnk0038 +0x38: Reference<BaseClass>
- CWorldUICharacter::Unk0AF0View.m_refUnk0000 +0x0: Reference<CWorldUICharacter>
- CWorldUICollectible.m_refUnk0408 +0x408: Reference<CCharacterUnk05C8View>
- CWorldUICollectible::Unk01D0View.m_refUnk0000 +0x0: Reference<CWorldUICollectible>
- CWorldUICollectible::Unk01E8View.m_refUnk0040 +0x40: Reference<BaseClass>
- CWorldUICollectible::Unk01E8View.m_refUnk0068 +0x68: Reference<BaseClass>
- CWorldUICollectible::Unk01E8View.m_refUnk00B0 +0xB0: Reference<void>
- CWorldUICollectible::Unk01E8View.m_refUnk0118 +0x118: Reference<WorldUIInteractable>
- CWorldUICollectible::Unk01F0View.m_refUnk0098 +0x98: Reference<WorldUIInteractable>
- CWorldUICollectible::Unk01F8View.m_refUnk0008 +0x8: Reference<WorldUIInteractable>
- CWorldUICollectible::Unk0200View.m_refUnk0000 +0x0: Reference<WorldUIInteractable>
- CWorldUICollectible::Unk0200View.m_refUnk0028 +0x28: Reference<CWorldUICharacter>
- CWorldUICollectible::Unk0200View.m_refUnk0050 +0x50: Reference<void>
- CWorldUICollectible::Unk0200View.m_refUnk0078 +0x78: Reference<void>
- CWorldUICollectible::Unk0200View.m_refUnk00A0 +0xA0: Reference<void>
- CWorldUICollectible::Unk0200View.m_refUnk00C8 +0xC8: Reference<void>
- CWorldUICollectible::Unk0200View.m_refUnk04D8 +0x4D8: Reference<void>
- CWorldUICollectible::Unk0218View.m_refUnk0008 +0x8: Reference<WorldUIInteractable>
- CWorldUICollectible::Unk0218View.m_refUnk0078 +0x78: Reference<CWorldUICollectible>
- CWorldUICollectible::Unk0218View.m_refUnk00D8 +0xD8: Reference<BaseClass>
- CWorldUICollectible::Unk0218View.m_refUnk0100 +0x100: Reference<BaseClass>
- CWorldUICollectible::Unk0218View.m_refUnk0148 +0x148: Reference<void>
- CWorldUICollectibleUnk0208View.m_refUnk0080 +0x80: Reference<WorldUIInteractable>
- CWorldUIGarrison.m_refUnk0208 +0x208: Reference<WorldUIStoreUnk0200View>
- CWorldUIGarrison::Unk01D8View.m_refUnk0000 +0x0: Reference<WorldUIInteractable>
- CWorldUIGarrison::Unk01D8View.m_refUnk0028 +0x28: Reference<CWorldUICharacter>
- CWorldUIGarrison::Unk01D8View.m_refUnk0050 +0x50: Reference<void>
- CWorldUIGarrison::Unk01D8View.m_refUnk0078 +0x78: Reference<void>
- CWorldUIGarrison::Unk01D8View.m_refUnk00A0 +0xA0: Reference<void>
- CWorldUIGarrison::Unk01D8View.m_refUnk00C8 +0xC8: Reference<void>
- CWorldUIGarrison::Unk01D8View.m_refUnk04D8 +0x4D8: Reference<void>
- CWorldUIStash.m_refUnk01E8 +0x1E8: Reference<WorldUIStoreUnk0200View>
- CWorldUIStash::Unk01D8View.m_refUnk0000 +0x0: Reference<WorldUIInteractable>
- CWorldUIStash::Unk01D8View.m_refUnk0028 +0x28: Reference<CWorldUICharacter>
- CWorldUIStash::Unk01D8View.m_refUnk0050 +0x50: Reference<void>
- CWorldUIStash::Unk01D8View.m_refUnk0078 +0x78: Reference<void>
- CWorldUIStash::Unk01D8View.m_refUnk00A0 +0xA0: Reference<void>
- CWorldUIStash::Unk01D8View.m_refUnk00C8 +0xC8: Reference<void>
- CWorldUIStash::Unk01D8View.m_refUnk04D8 +0x4D8: Reference<void>
- Camera.m_refUnk01A8 +0x1A8: Reference<BaseClass>
- Camera.m_refUnk01D0 +0x1D0: Reference<BaseClass>
- Camera.m_refUnk0218 +0x218: Reference<void>
- CharacterProp.m_refUnk03D8 +0x3D8: Reference<BaseClass>
- CharacterProp::Unk0400View.m_refUnk0000 +0x0: Reference<BaseClass>
- CharacterProp::Unk0400View.m_refUnk0068 +0x68: Reference<GameBase>
- CharacterRangedHitBox.m_refUnk0120 +0x120: Reference<CCharacter>
- CharacterSeverModel.m_refUnk0148 +0x148: Reference<CCharacter>
- CharacterSeverModel.m_refUnk0170 +0x170: Reference<CCharacterUnk22E0View>
- CharacterSeverModel::Unk0140View.m_refUnk0000 +0x0: Reference<CCharacter>
- CharacterSeverModel::Unk0140View.m_refUnk0028 +0x28: Reference<void>
- CharacterSeverModel::Unk0140View.m_refUnk0050 +0x50: Reference<saved::FactionMember>
- CombatCompanionModelInstance.m_refUnk0130 +0x130: Reference<CCharacterUnk22E0View>
- CombatExplosion.m_refUnk0120 +0x120: Reference<CCharacterCombatView>
- CombatExplosion.m_refUnk0148 +0x148: Reference<CombatExplosionUnk0168View>
- CombatProjectile.m_refUnk0128 +0x128: Reference<CCharacterCombatView>
- CombatProjectile.m_refUnk01F0 +0x1F0: Reference<Unk0210View>
- CombatProjectile.m_refUnk0228 +0x228: Reference<CCharacter>
- CombatProjectile.m_refUnk0250 +0x250: Reference<CCharacterCombatView>
- CombatProjectile.m_refUnk0278 +0x278: Reference<BaseClass>
- CombatProjectile.m_refUnk02A0 +0x2A0: Reference<CombatProp>
- CombatProjectile.m_refUnk02C8 +0x2C8: Reference<void>
- CombatProjectile::Unk01B0View.m_refUnk0088 +0x88: Reference<CCharacterCombatView>
- CombatProjectile::Unk01B0View.m_refUnk00B0 +0xB0: Reference<CCharacterCombatView>
- CombatProjectile::Unk01B0View.m_refUnk0218 +0x218: Reference<CCharacterUnk21B0View>
- CombatProjectile::Unk01B0View.m_refUnk0240 +0x240: Reference<void>
- CombatProjectile::Unk01B0View.m_refUnk0268 +0x268: Reference<void>
- CombatProjectile::Unk01B0View.m_refUnk0448 +0x448: Reference<CCharacterCombatView>
- CombatProjectileEmitter.m_refUnk0128 +0x128: Reference<CCharacterCombatView>
- CombatProjectileEmitter.m_refUnk0160 +0x160: Reference<BaseClass>
- CombatProp.m_refUnk0338 +0x338: Reference<CCharacterUnk05C8View>
- CombatProp.m_refUnk03C8 +0x3C8: Reference<CCharacterCombatView>
- CombatProp.m_refUnk0400 +0x400: Reference<CCharacterUnk22E0View>
- CombatProp.m_refUnk0428 +0x428: Reference<void>
- CombatProp.m_refUnk0468 +0x468: Reference<Unk0488View>
- CombatProp.m_refUnk0490 +0x490: Reference<CombatPropUnk04B0View>
- CombatProp.m_refUnk04B8 +0x4B8: Reference<QuestTrigger>
- CombatPropUnk04B0View.m_refUnk01D0 +0x1D0: Reference<CCharacter>
- CombatPropUnk04B0View.m_refUnk02B0 +0x2B0: Reference<BaseClass>
- CombatPropUnk04B0View.m_refUnk02F0 +0x2F0: Reference<CCharacterCombatView>
- CombatPropUnk04B0View.m_refUnk0448 +0x448: Reference<CombatProp>
- CombatPropUnk04B0View.m_refUnk0470 +0x470: Reference<CCharacterCombatView>
- CombatPropUnk04B0View.m_refUnk0498 +0x498: Reference<CCharacterCombatView>
- CombatPropUnk04B0View.m_refUnk0548 +0x548: Reference<BaseClass>
- CombatPropUnk04B0View.m_refUnk0570 +0x570: Reference<BaseClass>
- CombatPropUnk04B0View.m_refUnk05B8 +0x5B8: Reference<void>
- CombatPropUnk04B0View.m_refUnk0660 +0x660: Reference<BaseClass>
- CombatPropUnk04B0View.m_refUnk0688 +0x688: Reference<BaseClass>
- CombatPropUnk04B0View.m_refUnk06D0 +0x6D0: Reference<void>
- CombatTrapPlacement.m_refUnk0130 +0x130: Reference<CombatPropUnk04B0View>
- CombatTrapWorld.m_refUnk0130 +0x130: Reference<CombatExplosionUnk0168View>
- ConstraintBase.m_refUnk0130 +0x130: Reference<BaseClass>
- ConstraintBase.m_refUnk0158 +0x158: Reference<BaseClass>
- DynamicObjectGroup.m_refUnk0168 +0x168: Reference<DynamicObjectGroupUnk0188View>
- DynamicObjectGroup.m_refUnk01A8 +0x1A8: Reference<DynamicObjectGroup>
- DynamicObjectGroup.m_refUnk01D0 +0x1D0: Reference<QuestTrigger>
- DynamicObjectGroupBrush.m_refUnk0128 +0x128: Reference<DynamicObjectGroupUnk0188View>
- DynamicObjectGroupBrush.m_refUnk0150 +0x150: Reference<CCharacterCombatView>
- DynamicObjectGroupBrush.m_refUnk0178 +0x178: Reference<QuestTrigger>
- DynamicObjectGroupState.m_refUnk0130 +0x130: Reference<DynamicObjectGroup>
- DynamicObjectGroupState.m_refUnk0158 +0x158: Reference<DynamicObjectGroup>
- DynamicOffMeshLink.m_refUnk0120 +0x120: Reference<DynamicOffMeshLink>
- DynamicOffMeshLink.m_refUnk0148 +0x148: Reference<DynamicOffMeshLink>
- FactionMemberProp.m_refUnk0310 +0x310: Reference<CCharacterUnk05C8View>
- FactionMemberProp.m_refUnk0380 +0x380: Reference<saved::FactionMember>
- FactionMemberProp.m_refUnk03B0 +0x3B0: Reference<CCharacterCombatView>
- FactionMemberProp.m_refUnk03E8 +0x3E8: Reference<CCharacterUnk22E0View>
- FactionMemberProp::Unk03E0View.m_refUnk0018 +0x18: Reference<void>
- FactionSimEventGauntlet.m_refUnk0120 +0x120: Reference<Quest>
- FireProp.m_refUnk0138 +0x138: Reference<VegetationPlacementOverridable>
- FireProp.m_refUnk0170 +0x170: Reference<Unk0190View>
- FireProp.m_refUnk0198 +0x198: Reference<BaseClass>
- FireStreamEffectPreviewer::Unk0128View.m_refUnk0010 +0x10: Reference<BaseClass>
- FireStreamEffectPreviewer::Unk0128View.m_refUnk0038 +0x38: Reference<void>
- FireVolume.m_refUnk0150 +0x150: Reference<void>
- FireVolume.m_refUnk0178 +0x178: Reference<void>
- GameBase.m_refUnk00F0 +0xF0: Reference<CCharacterUnk05C8View>
- InventoryItem.m_refUnk0120 +0x120: Reference<InventoryItemUnk0140View>
- InventoryItem.m_refUnk0160 +0x160: Reference<saved::Inventory>
- InventoryItemUI.m_refUnk0320 +0x320: Reference<CCharacterUnk05C8View>
- InventoryItemUI.m_refUnk03C8 +0x3C8: Reference<BaseClass>
- InventoryItemUI.m_refUnk03F0 +0x3F0: Reference<BaseClass>
- InventoryItemUI.m_refUnk0438 +0x438: Reference<void>
- InventoryItemUI.m_refUnk04E0 +0x4E0: Reference<NavMarkerUnk0180View>
- InventoryItemUI.m_refUnk0508 +0x508: Reference<BaseClass>
- InventoryItemUI.m_refUnk0530 +0x530: Reference<BaseClass>
- InventoryItemUI.m_refUnk08F8 +0x8F8: Reference<CCharacterCombatView>
- InventoryItemUI.m_refUnk0920 +0x920: Reference<Unk0940View>
- InventoryItemUISpawner::Unk0188View.m_refUnk00A0 +0xA0: Reference<NavMarkerUnk0180View>
- InventoryItemUISpawner::Unk0188View.m_refUnk00C8 +0xC8: Reference<BaseClass>
- InventoryItemUISpawner::Unk0188View.m_refUnk00F0 +0xF0: Reference<BaseClass>
- InventoryModel.m_refUnk0130 +0x130: Reference<BaseClass>
- InventoryModelProjectile.m_refUnk0308 +0x308: Reference<CCharacterUnk05C8View>
- KeyFramer.m_refUnk02A0 +0x2A0: Reference<BaseClass>
- LightController.m_refUnk0120 +0x120: Reference<LightBase>
- LookAtTrigger.m_refUnk0128 +0x128: Reference<BaseClass>
- LookAtTrigger.m_refUnk0150 +0x150: Reference<BaseClass>
- MapMarker.m_refUnk0128 +0x128: Reference<NavMarker>
- MobController::Unk0138View.m_refUnk0000 +0x0: Reference<void>
- NPC.m_refUnk2C88 +0x2C88: Reference<BaseClass>
- NPC.m_refUnk2E98 +0x2E98: Reference<CCharacterCombatView>
- NPC::Unk2C70View.m_refUnk0050 +0x50: Reference<void>
- NPC::Unk2C78View.m_refUnk00F0 +0xF0: Reference<CCharacterUnk1970View>
- NPC::Unk2CD8View.m_refUnk01B8 +0x1B8: Reference<CCharacter>
- NPC::Unk2CD8View.m_refUnk0298 +0x298: Reference<BaseClass>
- NPC::Unk2CD8View.m_refUnk02D8 +0x2D8: Reference<CCharacterCombatView>
- NPC::Unk2CD8View.m_refUnk0418 +0x418: Reference<CCharacter>
- NPC::Unk2CD8View.m_refUnk0468 +0x468: Reference<CCharacterCombatView>
- NPC::Unk2CD8View.m_refUnk0500 +0x500: Reference<NPC>
- NPC::Unk2CE8View.m_refUnk0008 +0x8: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0030 +0x30: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0070 +0x70: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0128 +0x128: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0180 +0x180: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk01D8 +0x1D8: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0230 +0x230: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0288 +0x288: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk02E0 +0x2E0: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0338 +0x338: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk03E8 +0x3E8: Reference<AINodeSmartObjectUnk0278View>
- NPC::Unk2CE8View.m_refUnk0410 +0x410: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0478 +0x478: Reference<void>
- NPC::Unk2CE8View.m_refUnk04A0 +0x4A0: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0508 +0x508: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0540 +0x540: Reference<AINodePatrol>
- NPC::Unk2CE8View.m_refUnk0568 +0x568: Reference<AINodePatrol>
- NPC::Unk2CE8View.m_refUnk0590 +0x590: Reference<AINodeFixedArcher>
- NPC::Unk2CE8View.m_refUnk05E0 +0x5E0: Reference<void>
- NPC::Unk2CE8View.m_refUnk06A0 +0x6A0: Reference<void>
- NPC::Unk2CE8View.m_refUnk06E0 +0x6E0: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0718 +0x718: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk07B0 +0x7B0: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk07F0 +0x7F0: Reference<void>
- NPC::Unk2CE8View.m_refUnk0830 +0x830: Reference<void>
- NPC::Unk2CE8View.m_pSpawnSet +0x878: AISpawnerAmbientSet*, in a reference
- NPC::Unk2CE8View.m_refUnk0880 +0x880: Reference<void>
- NPC::Unk2CE8View.m_refUnk08B0 +0x8B0: Reference<void>
- NPC::Unk2CE8View.m_refUnk0948 +0x948: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk0970 +0x970: Reference<void>
- NPC::Unk2CE8View.m_refUnk09E0 +0x9E0: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk0A10 +0xA10: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk0A38 +0xA38: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk0A70 +0xA70: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk0B28 +0xB28: Reference<GameBase>
- NPC::Unk2CE8View.m_refUnk0B50 +0xB50: Reference<GameBase>
- NPC::Unk2CE8View.m_refUnk0B78 +0xB78: Reference<GameBase>
- NPC::Unk2CE8View.m_refUnk0BA8 +0xBA8: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0C10 +0xC10: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0C50 +0xC50: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0C90 +0xC90: Reference<AINodeUsableAbstractUnk0228View>
- NPC::Unk2CE8View.m_refUnk0CF0 +0xCF0: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0D60 +0xD60: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0DA8 +0xDA8: Reference<BaseClass>
- NPC::Unk2CE8View.m_refUnk0E10 +0xE10: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0E58 +0xE58: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0EB0 +0xEB0: Reference<CCharacterCombatView>
- NPC::Unk2CE8View.m_refUnk0F10 +0xF10: Reference<void>
- NPC::Unk2CE8View.m_refUnk0F48 +0xF48: Reference<CCharacter>
- NPC::Unk2CE8View.m_refUnk0F70 +0xF70: Reference<void>
- NPC::Unk2CE8View.m_refUnk0FC8 +0xFC8: Reference<void>
- NPC::Unk2CF8View.m_refUnk0188 +0x188: Reference<DynamicOffMeshLink>
- NPC::Unk2CF8View.m_refUnk01B0 +0x1B0: Reference<DynamicOffMeshLink>
- NPC::Unk2CF8View.m_refUnk01D8 +0x1D8: Reference<DynamicOffMeshLink>
- NPC::Unk2CF8View.m_refUnk0200 +0x200: Reference<DynamicOffMeshLink>
- NPC::Unk2CF8View.m_refUnk0228 +0x228: Reference<DynamicOffMeshLink>
- NPC::Unk2CF8View.m_refUnk03A0 +0x3A0: Reference<void>
- NPC::Unk2CF8View.m_refUnk03E8 +0x3E8: Reference<BaseClass>
- NPC::Unk2CF8View.m_refUnk0410 +0x410: Reference<GameBase>
- NPC::Unk2D08View.m_refUnk0060 +0x60: Reference<CCharacterCombatView>
- NPC::Unk2D18View.m_refUnk0020 +0x20: Reference<CCharacterCombatView>
- NPC::Unk2D18View.m_refUnk05B0 +0x5B0: Reference<CCharacterCombatView>
- NPC::Unk2D18View.m_refUnk06F8 +0x6F8: Reference<CCharacterCombatView>
- NPC::Unk2D20View.m_refUnk0048 +0x48: Reference<CCharacter>
- NPC::Unk2D20View.m_refUnk0070 +0x70: Reference<CCharacter>
- NPC::Unk2D28View.m_refUnk0038 +0x38: Reference<void>
- NPC::Unk2D28View.m_refUnk0078 +0x78: Reference<void>
- NPC::Unk2D28View.m_refUnk00D0 +0xD0: Reference<CCharacterCombatView>
- NPC::Unk2D30View.m_refUnk0010 +0x10: Reference<BaseClass>
- NavMarker.m_refUnk0160 +0x160: Reference<NavMarkerUnk0180View>
- NavMarker.m_refUnk0188 +0x188: Reference<BaseClass>
- NavMarker.m_pTargetObject +0x1D0: BaseClass*, in a reference
- PerspectivePuzzle.m_refUnk0130 +0x130: Reference<void>
- PerspectivePuzzleMgr.m_refUnk0150 +0x150: Reference<Unk0170View>
- PhysicsTestRay.m_refUnk0120 +0x120: Reference<BaseClass>
- PortraitLocation.m_refUnk0318 +0x318: Reference<CWorldUICharacter>
- PortraitLocation.m_refUnk0340 +0x340: Reference<void>
- PortraitLocation::Unk0188View.m_refUnk0020 +0x20: Reference<BaseClass>
- Prop.m_refUnk0148 +0x148: Reference<CCharacterUnk22E0View>
- Prop.m_refUnk0358 +0x358: Reference<CCharacterUnk05C8View>
- Prop::Unk0140View.m_refUnk0018 +0x18: Reference<Prop>
- Quest.m_refUnk0160 +0x160: Reference<QuestTrigger>
- Quest.m_refUnk01F0 +0x1F0: Reference<saved::SimEvent>
- Quest.m_pNavMarkerTarget +0x468: BaseClass*, in a reference
- Quest::Unk0428View.m_refUnk0000 +0x0: Reference<CCharacter>
- Quest::Unk0430View.m_refUnk0000 +0x0: Reference<saved::FactionMember>
- Quest::Unk0438View.m_refUnk0000 +0x0: Reference<BaseClass>
- QuestRelay.m_refUnk0120 +0x120: Reference<Quest>
- QuestTrigger.m_refUnk0148 +0x148: Reference<Quest>
- QuestTrigger.m_refUnk0170 +0x170: Reference<Unk0190View>
- QuestTrigger.m_refUnk01C8 +0x1C8: Reference<CombatProp>
- QuestTrigger.m_refUnk01F0 +0x1F0: Reference<DynamicObjectGroup>
- ResurrectionTower.m_refUnk0138 +0x138: Reference<ResurrectionTowerUnk0158View>
- ResurrectionTower.m_refUnk01B8 +0x1B8: Reference<BaseClass>
- ResurrectionTower.m_refUnk01E0 +0x1E0: Reference<BaseClass>
- ResurrectionTower.m_refUnk0228 +0x228: Reference<void>
- ResurrectionTower.m_refUnk02C0 +0x2C0: Reference<BaseClass>
- ResurrectionTower.m_refUnk02E8 +0x2E8: Reference<BaseClass>
- ResurrectionTower.m_refUnk0330 +0x330: Reference<void>
- ResurrectionTower.m_refUnk03C8 +0x3C8: Reference<BaseClass>
- ResurrectionTower.m_refUnk03F0 +0x3F0: Reference<BaseClass>
- ResurrectionTower.m_refUnk0438 +0x438: Reference<void>
- ResurrectionTower.m_refUnk04B0 +0x4B0: Reference<ResurrectionTowerUnk0158View>
- ResurrectionTower.m_refUnk04D8 +0x4D8: Reference<void>
- ResurrectionTower::Unk0178View.m_refUnk0010 +0x10: Reference<CCharacterCombatView>
- ResurrectionTower::Unk0178View.m_refUnk0038 +0x38: Reference<BaseClass>
- ScaleAlpha.m_refUnk0120 +0x120: Reference<BaseClass>
- SeeingStone.m_refUnk01B8 +0x1B8: Reference<CCharacterCombatView>
- SpecialFX.m_pTarget +0x160: BaseClass*, in a reference
- SpecialFXSeq.m_refUnk0170 +0x170: Reference<BaseClass>
- SpecialFXSeq.m_refUnk0198 +0x198: Reference<BaseClass>
- SpecialFXSeq.m_refUnk01E0 +0x1E0: Reference<void>
- SpecialFXSeq.m_refUnk0250 +0x250: Reference<BaseClass>
- SpiderObject.m_refUnk02E0 +0x2E0: Reference<CCharacter>
- SpiderObject.m_refUnk03C0 +0x3C0: Reference<BaseClass>
- SpiderObject.m_refUnk0400 +0x400: Reference<CCharacterCombatView>
- SpiderObject.m_refUnk0720 +0x720: Reference<CCharacterUnk05C8View>
- SpiderObject.m_refUnk08C0 +0x8C0: Reference<CCharacterCombatView>
- SpiderObject.m_refUnk0910 +0x910: Reference<NPC>
- StreamingStamp.m_refUnk0128 +0x128: Reference<void>
- StreamingStampController.m_refUnk0120 +0x120: Reference<StreamingStamp>
- TeleportPoint.m_pRelativeObject +0x140: BaseClass*, in a reference
- TravelPoint.m_refUnk01A8 +0x1A8: Reference<NavMarkerUnk0180View>
- TravelPoint.m_refUnk01D0 +0x1D0: Reference<BaseClass>
- TravelPoint.m_refUnk01F8 +0x1F8: Reference<BaseClass>
- TriggerSpatialBase.m_refUnk0178 +0x178: Reference<BaseClass>
- UIEffectPreviewer.m_refUnk0130 +0x130: Reference<BaseClass>
- UISceneCamera::Unk0178View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk0180View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk0188View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk0188View.m_refUnk0090 +0x90: Reference<BaseClass>
- UISceneCamera::Unk0190View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk0198View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk01A0View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk01A0View.m_refUnk0070 +0x70: Reference<BaseClass>
- UISceneCamera::Unk01A0View.m_refUnk0098 +0x98: Reference<BaseClass>
- UISceneCamera::Unk01A0View.m_refUnk00E0 +0xE0: Reference<void>
- UISceneCamera::Unk01A8View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- UISceneCamera::Unk01B0View.m_refUnk0008 +0x8: Reference<AtmosphereLinearUnk0160View>
- WeatherFXController.m_refUnk0130 +0x130: Reference<BaseClass>
- WorldCameraController::Unk0120View.m_refUnk0038 +0x38: Reference<void>
- WorldCameraController::Unk0120View.m_refUnk0068 +0x68: Reference<BaseClass>
- WorldCameraController::Unk0120View.m_refUnk0498 +0x498: Reference<void>
- WorldFocusPuzzle.m_refUnk0170 +0x170: Reference<CCharacterCombatView>
- WorldFocusPuzzle.m_refUnk0198 +0x198: Reference<QuestTrigger>
- WorldMap.m_refUnk0258 +0x258: Reference<BaseClass>
- WorldMap.m_refUnk0280 +0x280: Reference<BaseClass>
- WorldMap.m_refUnk02C8 +0x2C8: Reference<void>
- WorldMap.m_refUnk0360 +0x360: Reference<BaseClass>
- WorldMap.m_refUnk0388 +0x388: Reference<BaseClass>
- WorldMap.m_refUnk03D0 +0x3D0: Reference<void>
- WorldMap.m_refUnk0438 +0x438: Reference<BaseClass>
- WorldMap.m_refUnk0478 +0x478: Reference<CWorldUICharacter>
- WorldMap.m_refUnk04A8 +0x4A8: Reference<WorldUIInteractable>
- WorldMap.m_refUnk04D0 +0x4D0: Reference<WorldUIInteractable>
- WorldMap.m_refUnk0560 +0x560: Reference<BaseClass>
- WorldMap.m_refUnk05B0 +0x5B0: Reference<WorldMapUnk05F8View>
- WorldMap.m_refUnk05D8 +0x5D8: Reference<WorldMapUnk05F8View>
- WorldMap.m_refUnk0600 +0x600: Reference<WorldMapUnk05F8View>
- WorldMapNavMarker.m_refUnk0128 +0x128: Reference<void>
- WorldNote.m_pTargetObject +0x140: BaseClass*, in a reference
- WorldPerspectivePuzzle.m_refUnk0340 +0x340: Reference<CCharacterUnk05C8View>
- WorldPuzzleDoor.m_refUnk0160 +0x160: Reference<CCharacterCombatView>
- WorldPuzzleDoor.m_refUnk0198 +0x198: Reference<BaseClass>
- WorldUIFactionHierarchy.m_refUnk0138 +0x138: Reference<void>
- WorldUIFactionHierarchy.m_refUnk01C8 +0x1C8: Reference<WorldUIFactionHierarchyUnk01E8View>
- WorldUIFactionHierarchy.m_refUnk01F0 +0x1F0: Reference<void>
- WorldUIFactionHierarchy.m_refUnk0218 +0x218: Reference<void>
- WorldUIFactionHierarchy.m_refUnk0240 +0x240: Reference<void>
- WorldUIFactionHierarchy::Unk0198View.m_refUnk0000 +0x0: Reference<CWorldUICharacter>
- WorldUIFactionHierarchy::Unk01A8View.m_refUnk0000 +0x0: Reference<CWorldUICharacter>
- WorldUIFort::Unk01D0View.m_refUnk0000 +0x0: Reference<WorldUIFactionHierarchyUnk01E8View>
- WorldUIFortPiece::Unk0128View.m_refUnk0060 +0x60: Reference<BaseClass>
- WorldUIFortPiece::Unk0128View.m_refUnk0088 +0x88: Reference<BaseClass>
- WorldUIFortPiece::Unk0128View.m_refUnk00D0 +0xD0: Reference<void>
- WorldUIInteractable.m_refUnk0158 +0x158: Reference<WorldUIFactionHierarchy>
- WorldUIInteractable.m_refUnk0180 +0x180: Reference<void>
- WorldUIInteractable::Unk0150View.m_refUnk0000 +0x0: Reference<WorldUIInteractable>
- WorldUIInteractable::Unk0150View.m_refUnk0030 +0x30: Reference<void>
- WorldUIInteractionPoint.m_refUnk01D0 +0x1D0: Reference<WorldUIInteractable>
- WorldUIMenuManager.m_refUnk02F0 +0x2F0: Reference<void>
- WorldUIMenuManager.m_refUnk0318 +0x318: Reference<WorldUIMenuManagerUnk0338View>
- WorldUIMenuManager.m_refUnk0348 +0x348: Reference<CWorldUICollectible>
- WorldUIMenuManager.m_refUnk0370 +0x370: Reference<CWorldUICharacter>
- WorldUIMenuManager.m_refUnk03B0 +0x3B0: Reference<BaseClass>
- WorldUIMenuManager.m_refUnk0408 +0x408: Reference<saved::SimEvent>
- WorldUIMenuManager::Unk02B8View.m_refUnk0028 +0x28: Reference<WorldUIFactionHierarchy>
- WorldUIMenuManager::Unk0340View.m_refUnk0018 +0x18: Reference<CWorldUICharacter>
- WorldUIMenuManager::Unk0340View.m_refUnk0040 +0x40: Reference<CWorldUICharacter>
- WorldUIMenuManager::Unk0340View.m_refUnk02B0 +0x2B0: Reference<void>
- WorldUIMenuManager::Unk0340View.m_refUnk0408 +0x408: Reference<WorldUIInteractable>
- WorldUIMenuManager::Unk0340View.m_refUnk04E0 +0x4E0: Reference<WorldUIInteractable>
- WorldUIMenuManager::Unk0340View.m_refUnk0520 +0x520: Reference<BaseClass>
- WorldUIMenuManager::Unk0340View.m_refUnk0550 +0x550: Reference<BaseClass>
- WorldUIMenuManager::Unk0340View.m_refUnk05A0 +0x5A0: Reference<WorldUIInteractable>
- WorldUIMenuManager::Unk0340View.m_refUnk05E0 +0x5E0: Reference<BaseClass>
- WorldUIMenuManager::Unk0340View.m_refUnk0610 +0x610: Reference<BaseClass>
- WorldUIMenuManager::Unk0340View.m_refUnk0660 +0x660: Reference<WorldUIInteractable>
- WorldUIMenuManager::Unk0340View.m_refUnk06A0 +0x6A0: Reference<BaseClass>
- WorldUIMenuManager::Unk0340View.m_refUnk06D0 +0x6D0: Reference<BaseClass>
- WorldUIMenuManager::Unk0340View.m_refUnk0F20 +0xF20: Reference<CWorldUICharacter>
- WorldUIMenuManager::Unk0340View.m_refUnk0F60 +0xF60: Reference<WorldUIMenuManager>
- WorldUIMenuManager::Unk0340View.m_refUnk0F88 +0xF88: Reference<CPlayerObj>
- WorldUIMenuManager::Unk0340View.m_refUnk0FB0 +0xFB0: Reference<WorldUIFactionHierarchy>
- WorldUIMenuManager::Unk0398View.m_refUnk0000 +0x0: Reference<BaseClass>
- WorldUIMenuManager::Unk0398View.m_refUnk0030 +0x30: Reference<BaseClass>
- WorldUIMenuManager::Unk03F0View.m_refUnk0000 +0x0: Reference<WorldUIMenuManager>
- WorldUIMenuManager::Unk03F0View.m_refUnk0028 +0x28: Reference<WorldUIFactionHierarchy>
- WorldUIMenuManager::Unk03F0View.m_refUnk0050 +0x50: Reference<Quest>
- WorldUIMenuManager::Unk03F0View.m_refUnk0078 +0x78: Reference<saved::SimEvent>
- WorldUIMenuManager::Unk03F0View.m_refUnk00A0 +0xA0: Reference<void>
- WorldUIRegionPoint.m_refUnk01D0 +0x1D0: Reference<BaseClass>
- WorldUIRegionPoint.m_refUnk01F8 +0x1F8: Reference<BaseClass>
- WorldUIRegionPoint.m_refUnk0240 +0x240: Reference<void>
- WorldUIRegionPoint.m_refUnk02A0 +0x2A0: Reference<WorldUIFactionHierarchy>
- WorldUIStore.m_refUnk01E0 +0x1E0: Reference<WorldUIStoreUnk0200View>
- WorldUIStore.m_refUnk0208 +0x208: Reference<void>
- WorldUIStore.m_refUnk0230 +0x230: Reference<void>
- WorldUIStore::Unk01D0View.m_refUnk0000 +0x0: Reference<WorldUIMenuManagerUnk0338View>

## Lists that grow (473)

Each is handed to functions that, run on a made-up list, add an element to it or free it, or is freed by code where it lies, on every build (roadmap 3.18, sdkgen/growing.py). Of 193 what they hold is known.

- AINodeAttackFixedTarget.m_aUnk02F0 +0x2F0: DynArray<Reference<BaseClass>>
- AINodeAttract.m_aUnk02F8 +0x2F8: DynArray<Reference<BaseClass>>
- AINodeAttract.m_aUnk0310 +0x310: DynArray<Reference<BaseClass>>
- AINodeBattle.m_aUnk02A8 +0x2A8: DynArray<Reference<AINodeBattle>>
- AINodeBattle.m_aUnk02C0 +0x2C0: DynArray<uint32>
- AINodeBattle.m_aUnk02D8 +0x2D8: DynArray<Reference<AINodeBattle>>
- AINodeBattle::Unk0568View.m_aUnk0000 +0x0: DynArray<Bytes<0x38>>
- AINodeBattleUnk0570View.m_aUnk03A0 +0x3A0: DynArray<CPlayerObjUnk3E38Entry>
- AINodeRoute.m_aUnk0188 +0x188: DynArray<Reference<AINodeSmartObjectUnk0278View>>
- AINodeRoute.m_aUnk01A0 +0x1A0: DynArray<Reference<AINodeUsableAbstractUnk0228View>>
- AINodeRoute.m_aUnk01B8 +0x1B8: DynArray<Reference<AINodeUsableAbstractUnk0228View>>
- AINodeSet.m_aUnk0120 +0x120: DynArray<Reference<BaseClass>>
- AINodeUsableAbstract.m_aUnk01F0 +0x1F0: DynArray<uint64>
- AISpawnCloset.m_aUnk0198 +0x198: DynArray<Reference<void>>
- AISpawnCloset.m_aUnk01C8 +0x1C8: DynArray<db::Record*>
- AISpawnCloset.m_aUnk01E0 +0x1E0: DynArray<db::Record*>
- AISpawnCloset.m_aUnk0210 +0x210: DynArray<Reference<NPC>>
- AISpawnVolume.m_aUnk0120 +0x120: DynArray<Bytes<0x10>>
- AISpawnerAmbientBase.m_aUnk0140 +0x140: DynArray<Reference<void>>
- AISpawnerAmbientSet.m_aUnk0130 +0x130: DynArray<void*>
- AISpawnerAmbientSet.m_aUnk0198 +0x198: DynArray<uint64>
- AISpawnerAmbientSet.m_aUnk01F8 +0x1F8: DynArray<Bytes<0xC>>
- AISpawnerAmbientSet.m_aUnk0278 +0x278: DynArray<uint64>
- AISpawnerAmbientSet.m_aUnk0290 +0x290: DynArray<uint64>
- AISpawnerAmbientSet.m_aUnk02A8 +0x2A8: DynArray<db::Record*>
- AISpawnerAmbientSet.m_aUnk02C0 +0x2C0: DynArray<db::Record*>
- AISpawnerAmbientSet.m_aUnk02E0 +0x2E0: DynArray<Reference<AISpawnCloset>>
- AISpawnerVignetteSet.m_aUnk0318 +0x318: DynArray<Reference<NPC>>
- AnimatedCameraAnchor.m_aUnk0198 +0x198: DynArray<uint32>
- AnimatedCameraAnchor.m_aUnk01C0 +0x1C0: DynArray<uint32>
- AnimatedCameraAnchor.m_aUnk02F0 +0x2F0: DynArray<uint64>
- AnimatedCameraAnchor.m_aUnk0330 +0x330: DynArray<Reference<CCharacterUnk05C8View>>
- AnimatedCameraAnchorUnk01E8View.m_aUnk0120 +0x120: DynArray<uint64>
- AnimatedCameraAnchorUnk01E8View.m_aUnk0138 +0x138: DynArray<uint64>
- AnimatedCameraAnchorUnk01E8View.m_aUnk0150 +0x150: DynArray<Bytes<0x20>>
- AnimatedCameraAnchorUnk01E8View.m_aUnk01B8 +0x1B8: DynArray<uint16>
- AnimatedCameraAnchorUnk01F0View.m_aUnk0050 +0x50: DynArray<Bytes<0x10>>
- AnimatedCameraAnchorUnk0200View.m_aUnk0010 +0x10: DynArray<Unk0010Entry>
- AnimatedCameraAnchorUnk02E0View.m_aUnk0008 +0x8: DynArray<Bytes<0xA0>>
- AnimatedCameraAnchorUnk02E0View.m_aUnk0020 +0x20: DynArray<Bytes<0xA0>>
- AnimatedCameraAnchorUnk02E0View.m_aUnk0078 +0x78: DynArray<Bytes<0x14>>
- AnimatedCameraAnchorUnk02E0View.m_aUnk0098 +0x98: DynArray<Bytes<0x18>>
- AnimatedCameraAnchorUnk02E0View.m_aUnk00B0 +0xB0: DynArray<Bytes<0x18>>
- AnimatedCameraAnchorUnk02E0View.m_aUnk00D8 +0xD8: DynArray<Bytes<0x14>>
- AnimatedCameraAnchorUnk0368View.m_aUnk0000 +0x0: DynArray<Bytes<0x30>>
- AtmosphereVolume.m_aUnk0140 +0x140: DynArray<Reference<void>>
- AvianObject.m_aUnk01A8 +0x1A8: DynArray<uint32>
- AvianObject.m_aUnk01D0 +0x1D0: DynArray<uint32>
- AvianObject.m_aUnk0300 +0x300: DynArray<uint64>
- AvianObject.m_aUnk0340 +0x340: DynArray<Reference<CCharacterUnk05C8View>>
- CAnimatedExtra.m_aUnk01E8 +0x1E8: DynArray<uint32>
- CAnimatedExtra.m_aUnk0210 +0x210: DynArray<uint32>
- CAnimatedExtra.m_aUnk0340 +0x340: DynArray<uint64>
- CAnimatedExtra.m_aUnk0380 +0x380: DynArray<Reference<CCharacterUnk05C8View>>
- CBehaviorVisualization.m_aUnk06E0 +0x6E0: DynArray<void*>
- CBehaviorVisualization.m_aUnk0760 +0x760: DynArray<db::Record*>
- CBehaviorVisualization.m_aUnk0778 +0x778: DynArray<db::Record*>
- CBehaviorVisualization.m_aUnkE508 +0xE508: DynArray<uint32>
- CBehaviorVisualization.m_aUnkF5A8 +0xF5A8: DynArray<uint32>
- CBehaviorVisualization.m_aUnkF5D0 +0xF5D0: DynArray<uint32>
- CBehaviorVisualization.m_aUnkF700 +0xF700: DynArray<uint64>
- CBehaviorVisualization.m_aUnkF740 +0xF740: DynArray<Reference<CCharacterUnk05C8View>>
- CBehaviorVisualization::Unk0758View.m_aUnk0050 +0x50: DynArray<db::Record*>
- CBehaviorVisualization::Unk0758View.m_aUnk0068 +0x68: DynArray<db::Record*>
- CBehaviorVisualization::UnkE848View.m_aUnk0020 +0x20: DynArray<Bytes<0x48>>
- CCharacter.m_aUnk05E0 +0x5E0: DynArray<Bytes<0x30>>
- CCharacter.m_aUnk19B8 +0x19B8: DynArray<Unk19B8Entry>
- CCharacter.m_aUnk19D0 +0x19D0: DynArray<CCharacterUnk19D0Entry>
- CCharacter.m_aUnk19E8 +0x19E8: DynArray<Unk19E8Entry>
- CCharacter.m_aUnk1AD8 +0x1AD8: DynArray<CCharacterUnk1AD8Entry>
- CCharacter.m_aUnk1F60 +0x1F60: DynArray<Unk1F60Entry>
- CCharacter.m_aUnk2168 +0x2168: DynArray<void*>
- CCharacter.m_aUnk2510 +0x2510: DynArray<Reference<void>>
- CCharacter.m_aUnk27B0 +0x27B0: DynArray<void*>
- CCharacter.m_aUnk27C8 +0x27C8: DynArray<void*>
- CCharacter.m_aUnk27E0 +0x27E0: DynArray<Reference<CCharacter>>
- CCharacter.m_aUnk2930 +0x2930: DynArray<Bytes<0x50>>
- CCharacter.m_aUnk2C48 +0x2C48: DynArray<Bytes<0x50>>
- CCharacter::Unk0578View.m_aUnk6708 +0x6708: DynArray<uint64>
- CCharacter::Unk23D0View.m_aUnk03A0 +0x3A0: DynArray<Bytes<0x20>>
- CCharacter::Unk27F8View.m_aUnk0000 +0x0: DynArray<uint64>
- CCharacter::Unk27F8View.m_aUnk0018 +0x18: DynArray<uint64>
- CCharacterCombatView.m_aUnk0140 +0x140: DynArray<uint64>
- CCharacterCombatView.m_aUnk0188 +0x188: DynArray<db::Record*>
- CCharacterCombatView.m_aUnk01A0 +0x1A0: DynArray<uint64>
- CCharacterCombatView.m_aUnk01B8 +0x1B8: DynArray<db::Record*>
- CCharacterCombatView.m_aUnk01D0 +0x1D0: DynArray<db::Record*>
- CCharacterCombatView.m_aUnk01E8 +0x1E8: DynArray<Bytes<0x10>>
- CCharacterCombatView.m_aUnk02A0 +0x2A0: DynArray<uint64>
- CCharacterCombatView.m_aUnk02B8 +0x2B8: DynArray<db::Record*>
- CCharacterCombatView.m_aUnk03D8 +0x3D8: DynArray<uint64>
- CCharacterCombatView.m_aUnk0400 +0x400: DynArray<AvianObjectUnk04D0Unk0400Entry>
- CCharacterCombatView.m_aUnk04C8 +0x4C8: DynArray<uint64>
- CCharacterCombatView.m_aUnk05A8 +0x5A8: DynArray<uint64>
- CCharacterCombatView.m_aUnk05C0 +0x5C0: DynArray<uint64>
- CCharacterCombatView.m_aUnk05D8 +0x5D8: DynArray<void*>
- CCharacterCombatView.m_aUnk0618 +0x618: DynArray<uint64>
- CCharacterCombatView.m_aUnk0638 +0x638: DynArray<uint64>
- CCharacterUnk22B0View.m_aUnk0078 +0x78: DynArray<uint32>
- CCharacterUnk22B0View.m_aUnk00A0 +0xA0: DynArray<uint32>
- CCharacterUnk22B0View.m_aUnk01D0 +0x1D0: DynArray<uint64>
- CCharacterUnk22B0View.m_aUnk0210 +0x210: DynArray<Reference<CCharacterUnk05C8View>>
- CCharacterUnk22E0View.m_aUnk20F8 +0x20F8: DynArray<Bytes<0xC>>
- CCharacterUnk2340View.m_aUnk00D0 +0xD0: DynArray<uint64>
- CCharacterVisualization.m_aUnk01E0 +0x1E0: DynArray<uint32>
- CCharacterVisualization.m_aUnk0208 +0x208: DynArray<uint32>
- CCharacterVisualization.m_aUnk0338 +0x338: DynArray<uint64>
- CCharacterVisualization.m_aUnk0378 +0x378: DynArray<Reference<CCharacterUnk05C8View>>
- CCharacterVisualization::Unk0410View.m_aUnk0638 +0x638: DynArray<uint64>
- CCharacterVisualization::Unk0410View.m_aUnk0690 +0x690: DynArray<uint64>
- CCharacterVisualization::Unk0410View.m_aUnk06A8 +0x6A8: DynArray<uint64>
- CCharacterVisualization::Unk0410View.m_aUnk0700 +0x700: DynArray<uint64>
- CCharacterVisualization::Unk0410View.m_aUnk07F0 +0x7F0: DynArray<uint64>
- CCharacterVisualization::Unk0410View.m_aUnk0970 +0x970: DynArray<uint64>
- CClientCinematicCamera.m_aUnk01B0 +0x1B0: DynArray<uint64>
- CClientCinematicCamera.m_aUnk01C8 +0x1C8: DynArray<uint64>
- CClientCinematicCamera.m_aUnk01E0 +0x1E0: DynArray<db::Record*>
- CClientCinematicCrowd.m_aUnk0140 +0x140: DynArray<Unk0140Entry>
- CClientCinematicModel.m_aUnk0320 +0x320: DynArray<Reference<void>>
- CClientCinematicModel::Unk02E0View.m_aUnk0078 +0x78: DynArray<uint32>
- CClientCinematicModel::Unk02E0View.m_aUnk00A0 +0xA0: DynArray<uint32>
- CClientCinematicModel::Unk02E0View.m_aUnk01D0 +0x1D0: DynArray<uint64>
- CClientCinematicModel::Unk02E0View.m_aUnk0210 +0x210: DynArray<Reference<CCharacterUnk05C8View>>
- CClientCinematicModel::Unk02F0View.m_aUnk0000 +0x0: DynArray<uint64>
- CClientKeyframer.m_aUnk0238 +0x238: DynArray<CClientKeyframerUnk0238Entry>
- CClientModelBase.m_aUnk0160 +0x160: DynArray<uint32>
- CClientModelBase.m_aUnk0188 +0x188: DynArray<uint32>
- CClientModelBase.m_aUnk02B8 +0x2B8: DynArray<uint64>
- CClientModelBase.m_aUnk02F8 +0x2F8: DynArray<Reference<CCharacterUnk05C8View>>
- CComplexAnimVisualization.m_aUnk0178 +0x178: DynArray<Reference<BaseClass>>
- CComplexAnimVisualization::Unk0138View.m_aUnk0178 +0x178: DynArray<Reference<BaseClass>>
- CGlyphItemModel.m_aUnk03B0 +0x3B0: DynArray<uint32>
- CGlyphItemModel.m_aUnk03D8 +0x3D8: DynArray<uint32>
- CGlyphItemModel.m_aUnk0508 +0x508: DynArray<uint64>
- CGlyphItemModel.m_aUnk0548 +0x548: DynArray<Reference<CCharacterUnk05C8View>>
- CPlayerObj.m_aUnk2EF0 +0x2EF0: DynArray<void>
- CPlayerObj.m_aUnk3328 +0x3328: DynArray<db::Record*>
- CPlayerObj.m_aUnk3E38 +0x3E38: DynArray<CPlayerObjUnk3E38Entry>
- CPlayerObj.m_aUnk3F00 +0x3F00: DynArray<Reference<StreamingStamp>>
- CPlayerObj.m_aUnk3F18 +0x3F18: DynArray<Reference<StreamingStamp>>
- CPlayerObj.m_aUnk3F30 +0x3F30: DynArray<Reference<StreamingStamp>>
- CPlayerObj::Unk2F88View.m_aUnk0078 +0x78: DynArray<Bytes<0x14>>
- CPlayerObj::Unk2F90View.m_aUnk0110 +0x110: DynArray<uint64>
- CPlayerObj::Unk2F98View.m_aUnk00E8 +0xE8: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0080 +0x80: DynArray<Bytes<0xC>>
- CPlayerObj::Unk2FA0View.m_aUnk00D0 +0xD0: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk00E8 +0xE8: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk0100 +0x100: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk0118 +0x118: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk0130 +0x130: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk0148 +0x148: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk0160 +0x160: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk0178 +0x178: DynArray<uint32>
- CPlayerObj::Unk2FA0View.m_aUnk04B0 +0x4B0: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk04C8 +0x4C8: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk04E0 +0x4E0: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk04F8 +0x4F8: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk0528 +0x528: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk0540 +0x540: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk0570 +0x570: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk0588 +0x588: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk05D8 +0x5D8: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FA0View.m_aUnk05F0 +0x5F0: DynArray<Bytes<0x108>>
- CPlayerObj::Unk2FA0View.m_aUnk0620 +0x620: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0638 +0x638: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0B10 +0xB10: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0B38 +0xB38: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0BB0 +0xBB0: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0C00 +0xC00: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0C18 +0xC18: DynArray<Bytes<0x218>>
- CPlayerObj::Unk2FA0View.m_aUnk0C30 +0xC30: DynArray<Reference<CCharacterCombatView>>
- CPlayerObj::Unk2FA0View.m_aUnk0C98 +0xC98: DynArray<uint64>
- CPlayerObj::Unk2FA0View.m_aUnk0CB0 +0xCB0: DynArray<Bytes<0x50>>
- CPlayerObj::Unk2FA0View.m_aUnk0D80 +0xD80: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0D98 +0xD98: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0DB0 +0xDB0: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0DC8 +0xDC8: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0DE0 +0xDE0: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0DF8 +0xDF8: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0E10 +0xE10: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FA0View.m_aUnk0F18 +0xF18: DynArray<db::Record*>
- CPlayerObj::Unk2FA8View.m_aUnk0010 +0x10: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FC0View.m_aUnk0198 +0x198: DynArray<db::Record*>
- CPlayerObj::Unk2FC0View.m_aUnk01F0 +0x1F0: DynArray<uint32>
- CPlayerObj::Unk2FC0View.m_aUnk0218 +0x218: DynArray<uint32>
- CPlayerObj::Unk2FC0View.m_aUnk0260 +0x260: DynArray<Reference<NPC>>
- CPlayerObj::Unk2FC0View.m_aUnk0350 +0x350: DynArray<Bytes<0x40>>
- CPlayerObj::Unk2FC0View.m_aUnk03C0 +0x3C0: DynArray<uint64>
- CPlayerObj::Unk2FC0View.m_aUnk03D8 +0x3D8: DynArray<Bytes<0x28>>
- CPlayerObj::Unk2FC0View.m_aUnk0400 +0x400: DynArray<Bytes<0x10>>
- CPlayerObj::Unk2FC0View.m_aUnk0498 +0x498: DynArray<CPlayerObjUnk2FC0Unk0498Entry>
- CPlayerObj::Unk2FC0View.m_aUnk04B0 +0x4B0: DynArray<CPlayerObjUnk2FC0Unk0498Entry>
- CPlayerObj::Unk2FC0View.m_aUnk04C8 +0x4C8: DynArray<CPlayerObjUnk2FC0Unk0498Entry>
- CPlayerObj::Unk2FC0View.m_aUnk04E0 +0x4E0: DynArray<CPlayerObjUnk2FC0Unk0498Entry>
- CPlayerObj::Unk2FC0View.m_aUnk04F8 +0x4F8: DynArray<db::Record*>
- CPlayerObj::Unk2FC0View.m_aUnk0528 +0x528: DynArray<Bytes<0x18>>
- CPlayerObj::Unk2FC0View.m_aUnk0540 +0x540: DynArray<db::Record*>
- CPlayerObj::Unk2FC0View.m_aUnk0558 +0x558: DynArray<Bytes<0x38>>
- CPlayerObj::Unk2FC8View.m_aUnk0858 +0x858: DynArray<CPlayerObjUnk3E38Entry>
- CPlayerObj::Unk2FC8View.m_aUnk0E20 +0xE20: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk11B8 +0x11B8: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk1550 +0x1550: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk18E8 +0x18E8: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk1C80 +0x1C80: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk2018 +0x2018: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk23B0 +0x23B0: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk2748 +0x2748: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk2AE0 +0x2AE0: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk2E78 +0x2E78: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk3110 +0x3110: DynArray<Bytes<0x168>>
- CPlayerObj::Unk2FC8View.m_aUnk3A28 +0x3A28: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk3AE8 +0x3AE8: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk3BA8 +0x3BA8: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk3CB8 +0x3CB8: DynArray<Bytes<0x168>>
- CPlayerObj::Unk2FC8View.m_aUnk45D0 +0x45D0: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk4690 +0x4690: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk4750 +0x4750: DynArray<Bytes<0x80>>
- CPlayerObj::Unk2FC8View.m_aUnk48C0 +0x48C0: DynArray<Reference<void>>
- CPlayerObj::Unk3340View.m_aUnk0010 +0x10: DynArray<uint64>
- CPlayerObj::Unk3340View.m_aUnk0028 +0x28: DynArray<uint64>
- CPlayerObj::Unk3340View.m_aUnk0040 +0x40: DynArray<db::Record*>
- CPlayerObj::Unk3F60View.m_aUnk0000 +0x0: DynArray<Bytes<0x30>>
- CWorldUICharacter.m_aUnk0248 +0x248: DynArray<Bytes<0x14>>
- CWorldUICharacter.m_aUnk0828 +0x828: DynArray<uint32>
- CWorldUICharacter.m_aUnk0850 +0x850: DynArray<uint32>
- CWorldUICharacter.m_aUnk0980 +0x980: DynArray<uint64>
- CWorldUICharacter.m_aUnk09C0 +0x9C0: DynArray<Reference<CCharacterUnk05C8View>>
- CWorldUICharacter.m_aUnk0A18 +0xA18: DynArray<void*>
- CWorldUICharacter::Unk0740View.m_aUnk04B8 +0x4B8: DynArray<uint64>
- CWorldUICharacter::Unk0750View.m_aUnk0068 +0x68: DynArray<db::Record*>
- CWorldUICharacter::Unk0750View.m_aUnk0080 +0x80: DynArray<Bytes<0x38>>
- CWorldUICharacter::Unk0770View.m_aUnk0088 +0x88: DynArray<Bytes<0x50>>
- CWorldUICharacter::Unk0778View.m_aUnk0008 +0x8: DynArray<uint64>
- CWorldUICollectible.m_aUnk0298 +0x298: DynArray<uint32>
- CWorldUICollectible.m_aUnk02C0 +0x2C0: DynArray<uint32>
- CWorldUICollectible.m_aUnk03F0 +0x3F0: DynArray<uint64>
- CWorldUICollectible.m_aUnk0430 +0x430: DynArray<Reference<CCharacterUnk05C8View>>
- CWorldUICollectible::Unk01F0View.m_aUnk0068 +0x68: DynArray<db::Record*>
- CWorldUICollectible::Unk01F0View.m_aUnk0080 +0x80: DynArray<Bytes<0x38>>
- CWorldUICollectible::Unk0200View.m_aUnk04B8 +0x4B8: DynArray<uint64>
- CWorldUIGarrison.m_aUnk01E8 +0x1E8: DynArray<Reference<saved::FactionMember>>
- CWorldUIGarrison::Unk01D8View.m_aUnk04B8 +0x4B8: DynArray<uint64>
- CWorldUIProductDisplay.m_aUnk01D0 +0x1D0: DynArray<void*>
- CWorldUIProductDisplay.m_aUnk01F0 +0x1F0: DynArray<void*>
- CWorldUIProductDisplay.m_aUnk0210 +0x210: DynArray<void*>
- CWorldUIStash::Unk01D8View.m_aUnk04B8 +0x4B8: DynArray<uint64>
- CinemaPlayer.m_aUnk0140 +0x140: DynArray<void*>
- CinemaPlayer.m_aUnk0158 +0x158: DynArray<void*>
- CinemaPlayerUnk0170View.m_aUnk0018 +0x18: DynArray<WorldUIRegionPointUnk02E0Entry>
- CinematicDemoUI.m_aUnk0128 +0x128: DynArray<Unk0128Entry>
- CinematicFireStream.m_aUnk0148 +0x148: DynArray<void*>
- CinematicVertexAnim.m_aUnk0128 +0x128: DynArray<void*>
- CombatAura.m_aUnk0148 +0x148: DynArray<db::Record*>
- CombatAura.m_aUnk0160 +0x160: DynArray<db::Record*>
- CombatAura.m_aUnk0178 +0x178: DynArray<db::Record*>
- CombatAura.m_aUnk0190 +0x190: DynArray<db::Record*>
- CombatListener.m_aUnk0120 +0x120: DynArray<db::Record*>
- CombatProjectile.m_aUnk01C0 +0x1C0: DynArray<Reference<BaseClass>>
- CombatProjectile.m_aUnk01D8 +0x1D8: DynArray<Reference<BaseClass>>
- CombatProjectile::Unk01B0View.m_aUnk0140 +0x140: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk0188 +0x188: DynArray<db::Record*>
- CombatProjectile::Unk01B0View.m_aUnk01A0 +0x1A0: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk01B8 +0x1B8: DynArray<db::Record*>
- CombatProjectile::Unk01B0View.m_aUnk01D0 +0x1D0: DynArray<db::Record*>
- CombatProjectile::Unk01B0View.m_aUnk01E8 +0x1E8: DynArray<Bytes<0x10>>
- CombatProjectile::Unk01B0View.m_aUnk02A0 +0x2A0: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk02B8 +0x2B8: DynArray<db::Record*>
- CombatProjectile::Unk01B0View.m_aUnk03D8 +0x3D8: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk0400 +0x400: DynArray<AvianObjectUnk04D0Unk0400Entry>
- CombatProjectile::Unk01B0View.m_aUnk04C8 +0x4C8: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk05A8 +0x5A8: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk05C0 +0x5C0: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk05D8 +0x5D8: DynArray<void*>
- CombatProjectile::Unk01B0View.m_aUnk0618 +0x618: DynArray<uint64>
- CombatProjectile::Unk01B0View.m_aUnk0638 +0x638: DynArray<uint64>
- CombatProp.m_aUnk01C8 +0x1C8: DynArray<uint32>
- CombatProp.m_aUnk01F0 +0x1F0: DynArray<uint32>
- CombatProp.m_aUnk0320 +0x320: DynArray<uint64>
- CombatProp.m_aUnk0360 +0x360: DynArray<Reference<CCharacterUnk05C8View>>
- CombatPropUnk04B0View.m_aUnk0090 +0x90: DynArray<Bytes<0x14>>
- CombatPropUnk04B0View.m_aUnk0420 +0x420: DynArray<Bytes<0x28>>
- CombatTrapWorld.m_aUnk0158 +0x158: DynArray<Unk0158Entry>
- CombatTrapWorld.m_aUnk0170 +0x170: DynArray<Unk0170Entry>
- DOGTagOverrideVolume.m_aUnk0130 +0x130: DynArray<Reference<DynamicObjectGroup>>
- DynamicObjectGroup.m_aUnk0190 +0x190: DynArray<Reference<DynamicObjectGroupUnk0188View>>
- DynamicObjectGroup.m_aUnk01F8 +0x1F8: DynArray<Reference<DynamicObjectGroup>>
- DynamicObjectGroup.m_aUnk0210 +0x210: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0188 +0x188: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk01A0 +0x1A0: DynArray<Reference<ResurrectionTowerUnk0158View>>
- DynamicObjectGroupState.m_aUnk01B8 +0x1B8: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk01D0 +0x1D0: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk01E8 +0x1E8: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0200 +0x200: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0218 +0x218: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0230 +0x230: DynArray<Reference<AISpawnerAmbientSet>>
- DynamicObjectGroupState.m_aUnk0248 +0x248: DynArray<Reference<Prop>>
- DynamicObjectGroupState.m_aUnk0260 +0x260: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0278 +0x278: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0290 +0x290: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk02A8 +0x2A8: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk02C0 +0x2C0: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk02D8 +0x2D8: DynArray<Reference<CombatExplosionUnk0168View>>
- DynamicObjectGroupState.m_aUnk02F0 +0x2F0: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0308 +0x308: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0320 +0x320: DynArray<Reference<CombatProp>>
- DynamicObjectGroupState.m_aUnk0338 +0x338: DynArray<Reference<NavMarker>>
- DynamicObjectGroupState.m_aUnk0350 +0x350: DynArray<Reference<DynamicOffMeshLink>>
- DynamicObjectGroupState.m_aUnk0368 +0x368: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0380 +0x380: DynArray<Reference<void>>
- DynamicObjectGroupState.m_aUnk0398 +0x398: DynArray<Reference<LightBase>>
- DynamicObjectGroupState.m_aUnk03B0 +0x3B0: DynArray<Reference<void>>
- FactionMemberProp.m_aUnk01A0 +0x1A0: DynArray<uint32>
- FactionMemberProp.m_aUnk01C8 +0x1C8: DynArray<uint32>
- FactionMemberProp.m_aUnk02F8 +0x2F8: DynArray<uint64>
- FactionMemberProp.m_aUnk0338 +0x338: DynArray<Reference<CCharacterUnk05C8View>>
- FireProp.m_aUnk01D0 +0x1D0: DynArray<Unk01D0Entry>
- FireStreamEffectPreviewer::Unk0128View.m_aUnk0060 +0x60: DynArray<Bytes<0x18>>
- FireStreamEffectPreviewer::Unk0128View.m_aUnk0078 +0x78: DynArray<Bytes<0xC>>
- FireStreamEffectPreviewer::Unk0128View.m_aUnk0090 +0x90: DynArray<uint64>
- FireVolume::Unk01A0View.m_aUnk0010 +0x10: DynArray<Bytes<0x1C>>
- Group.m_aUnk0120 +0x120: DynArray<Reference<BaseClass>>
- InventoryItem.m_aUnk0148 +0x148: DynArray<void*>
- InventoryItem.m_aUnk01B8 +0x1B8: DynArray<void*>
- InventoryItemUI.m_aUnk01B0 +0x1B0: DynArray<uint32>
- InventoryItemUI.m_aUnk01D8 +0x1D8: DynArray<uint32>
- InventoryItemUI.m_aUnk0308 +0x308: DynArray<uint64>
- InventoryItemUI.m_aUnk0348 +0x348: DynArray<Reference<CCharacterUnk05C8View>>
- InventoryItemUI.m_aUnk0840 +0x840: DynArray<CPlayerObjUnk3E38Entry>
- InventoryItemUI::Unk08D8View.m_aUnk0060 +0x60: DynArray<uint64>
- InventoryItemUI::Unk08D8View.m_aUnk0078 +0x78: DynArray<uint64>
- InventoryItemUI::Unk08D8View.m_aUnk0090 +0x90: DynArray<uint64>
- InventoryItemUI::Unk0940View.m_aUnk0150 +0x150: DynArray<uint64>
- InventoryItemUISpawner.m_aUnk0120 +0x120: DynArray<Unk0120Entry>
- InventoryItemUISpawner.m_aUnk0138 +0x138: DynArray<void*>
- InventoryItemUISpawner::Unk0188View.m_aUnk0400 +0x400: DynArray<CPlayerObjUnk3E38Entry>
- InventoryModel.m_aUnk0158 +0x158: DynArray<void*>
- InventoryModel.m_aUnk0170 +0x170: DynArray<void*>
- InventoryModelProjectile.m_aUnk0198 +0x198: DynArray<uint32>
- InventoryModelProjectile.m_aUnk01C0 +0x1C0: DynArray<uint32>
- InventoryModelProjectile.m_aUnk02F0 +0x2F0: DynArray<uint64>
- InventoryModelProjectile.m_aUnk0330 +0x330: DynArray<Reference<CCharacterUnk05C8View>>
- KeyFramer.m_aUnk0260 +0x260: DynArray<CClientKeyframerUnk0238Entry>
- MobController.m_aUnk0120 +0x120: DynArray<uint64>
- NPC.m_aUnk2D40 +0x2D40: DynArray<uint64>
- NPC.m_aUnk2F50 +0x2F50: DynArray<Reference<AINodeSmartObjectUnk0278View>>
- NPC.m_aUnk3168 +0x3168: DynArray<Unk3168Entry>
- NPC::Unk2C70View.m_aUnk0010 +0x10: DynArray<Reference<CCharacterUnk21B0View>>
- NPC::Unk2CD8View.m_aUnk0078 +0x78: DynArray<Bytes<0x14>>
- NPC::Unk2CE8View.m_aUnk03B8 +0x3B8: DynArray<uint64>
- NPC::Unk2CE8View.m_aUnk03D0 +0x3D0: DynArray<uint64>
- NPC::Unk2CE8View.m_aUnk0B00 +0xB00: DynArray<Reference<CCharacterUnk21B0View>>
- NPC::Unk2CF0View.m_aUnk0080 +0x80: DynArray<Bytes<0x138>>
- NPC::Unk2CF0View.m_aUnk0178 +0x178: DynArray<uint64>
- NPC::Unk2CF0View.m_aUnk0190 +0x190: DynArray<uint64>
- NPC::Unk2D00View.m_aUnk0008 +0x8: DynArray<Bytes<0x18>>
- NPC::Unk2D00View.m_aUnk0020 +0x20: DynArray<Bytes<0x18>>
- NPC::Unk2D08View.m_aUnk0038 +0x38: DynArray<Bytes<0x18>>
- NPC::Unk2D10View.m_aUnk0010 +0x10: DynArray<uint64>
- NPC::Unk2D28View.m_aUnk0020 +0x20: DynArray<Unk0020Entry>
- NPC::Unk2D28View.m_aUnk00B8 +0xB8: DynArray<Unk00B8Entry>
- NPC::Unk2D30View.m_aUnk0048 +0x48: DynArray<Bytes<0x14>>
- NPC::Unk2D30View.m_aUnk0060 +0x60: DynArray<Bytes<0x14>>
- NPC::Unk2D38View.m_aUnk0018 +0x18: DynArray<Bytes<0x18>>
- NPC::Unk2D38View.m_aUnk0030 +0x30: DynArray<Bytes<0x10>>
- NavMarker.m_aUnk04C0 +0x4C0: DynArray<CPlayerObjUnk3E38Entry>
- NavMarkerUnk0180View.m_aUnk0028 +0x28: DynArray<Bytes<0x10>>
- PhysicsImpulseDirectional.m_aUnk0120 +0x120: DynArray<Reference<BaseClass>>
- PhysicsTestRay.m_aUnk0168 +0x168: DynArray<uint32>
- PhysicsTestRay.m_aUnk0180 +0x180: DynArray<uint32>
- PortraitLocation.m_aUnk01C8 +0x1C8: DynArray<uint64>
- PortraitLocation.m_aUnk01E0 +0x1E0: DynArray<uint64>
- PortraitLocation::Unk01B0View.m_aUnk0008 +0x8: DynArray<Bytes<0x10>>
- PortraitLocation::Unk01B0View.m_aUnk0158 +0x158: DynArray<uint64>
- Prop.m_aUnk01E8 +0x1E8: DynArray<uint32>
- Prop.m_aUnk0210 +0x210: DynArray<uint32>
- Prop.m_aUnk0340 +0x340: DynArray<uint64>
- Prop.m_aUnk0380 +0x380: DynArray<Reference<CCharacterUnk05C8View>>
- Quest.m_aUnk0130 +0x130: DynArray<Reference<BaseClass>>
- Quest.m_aUnk0148 +0x148: DynArray<Reference<void>>
- Quest.m_aUnk0190 +0x190: DynArray<Unk0190Entry>
- Quest.m_aUnk01D8 +0x1D8: DynArray<QuestUnk01D8Entry>
- Quest.m_aUnk0220 +0x220: DynArray<db::Record*>
- Quest.m_aUnk0238 +0x238: DynArray<db::Record*>
- Quest.m_aUnk02E0 +0x2E0: DynArray<uint32>
- Quest.m_aUnk02F8 +0x2F8: DynArray<uint32>
- Quest::Unk01C8View.m_aUnk0000 +0x0: DynArray<Bytes<0x38>>
- Quest::Unk01C8View.m_aUnk0018 +0x18: DynArray<Bytes<0x38>>
- Quest::Unk01C8View.m_aUnk0030 +0x30: DynArray<db::Record*>
- Quest::Unk01C8View.m_aUnk0048 +0x48: DynArray<db::Record*>
- ResurrectionPoint.m_aUnk0130 +0x130: DynArray<uint64>
- ResurrectionTower.m_aUnk0498 +0x498: DynArray<Reference<BaseClass>>
- ResurrectionTower::Unk0178View.m_aUnk0068 +0x68: DynArray<uint64>
- ResurrectionTower::Unk0178View.m_aUnk0098 +0x98: DynArray<Bytes<0x40>>
- ResurrectionTower::Unk0178View.m_aUnk00B0 +0xB0: DynArray<Bytes<0x40>>
- ResurrectionTower::Unk0178View.m_aUnk0100 +0x100: DynArray<uint64>
- ScenarioOverrideVolume.m_aUnk0138 +0x138: DynArray<Reference<AISpawnerAmbientSet>>
- SeeingStone.m_aUnk0188 +0x188: DynArray<Reference<void>>
- SpiderHabitatMarker.m_aUnk0138 +0x138: DynArray<void*>
- SpiderHabitatMarker.m_aUnk0150 +0x150: DynArray<uint64>
- SpiderHabitatMarker.m_aUnk01F8 +0x1F8: DynArray<uint64>
- SpiderObject.m_aUnk01A0 +0x1A0: DynArray<Bytes<0x14>>
- SpiderObject.m_aUnk05B0 +0x5B0: DynArray<uint32>
- SpiderObject.m_aUnk05D8 +0x5D8: DynArray<uint32>
- SpiderObject.m_aUnk0708 +0x708: DynArray<uint64>
- SpiderObject.m_aUnk0748 +0x748: DynArray<Reference<CCharacterUnk05C8View>>
- SpiderObject.m_aUnk0950 +0x950: DynArray<Bytes<0x10>>
- TravelPoint.m_aUnk0508 +0x508: DynArray<CPlayerObjUnk3E38Entry>
- TriggerSpatialBase.m_aUnk0148 +0x148: DynArray<uint32>
- TriggerSpatialBase.m_aUnk0160 +0x160: DynArray<uint32>
- UISceneCamera.m_aUnk0130 +0x130: DynArray<uint64>
- UISceneCamera.m_aUnk0148 +0x148: DynArray<uint64>
- UISceneCamera.m_aUnk0160 +0x160: DynArray<db::Record*>
- WeatherAtmosphereController.m_aUnk0120 +0x120: DynArray<Reference<AtmosphereController>>
- WeatherLightBaseController.m_aUnk0120 +0x120: DynArray<void*>
- WorldFocusPuzzle.m_aUnk01D0 +0x1D0: DynArray<Bytes<0x18>>
- WorldMap.m_aUnk0128 +0x128: DynArray<db::Record*>
- WorldMap.m_aUnk0180 +0x180: DynArray<void*>
- WorldMap.m_aUnk01B8 +0x1B8: DynArray<db::Region_CameraSequence*>
- WorldMap.m_aUnk01F8 +0x1F8: DynArray<Reference<WorldUIFactionHierarchyUnk01E8View>>
- WorldMap.m_aUnk0630 +0x630: DynArray<Reference<WorldMapUnk05F8View>>
- WorldMap::Unk0210View.m_aUnk0000 +0x0: DynArray<Bytes<0x118>>
- WorldMap::Unk0210View.m_aUnk0018 +0x18: DynArray<Bytes<0x14>>
- WorldMap::Unk0210View.m_aUnk0030 +0x30: DynArray<Bytes<0x14>>
- WorldMap::Unk0218View.m_aUnk0018 +0x18: DynArray<Bytes<0x14>>
- WorldMap::Unk0218View.m_aUnk0030 +0x30: DynArray<Bytes<0x14>>
- WorldModel.m_aUnk0138 +0x138: DynArray<CCharacterUnk1AD8Entry>
- WorldPerspectivePuzzle.m_aUnk01D0 +0x1D0: DynArray<uint32>
- WorldPerspectivePuzzle.m_aUnk01F8 +0x1F8: DynArray<uint32>
- WorldPerspectivePuzzle.m_aUnk0328 +0x328: DynArray<uint64>
- WorldPerspectivePuzzle.m_aUnk0368 +0x368: DynArray<Reference<CCharacterUnk05C8View>>
- WorldUIFactionHierarchy.m_aUnk0120 +0x120: DynArray<Reference<void>>
- WorldUIFactionHierarchy.m_aUnk0280 +0x280: DynArray<Reference<void>>
- WorldUIFactionHierarchy.m_aUnk0298 +0x298: DynArray<Reference<void>>
- WorldUIFactionHierarchy::Unk01C0View.m_aUnk0000 +0x0: DynArray<uint64>
- WorldUIFactionHierarchy::Unk01C0View.m_aUnk0018 +0x18: DynArray<uint64>
- WorldUIFactionHierarchy::Unk01C0View.m_aUnk0030 +0x30: DynArray<uint64>
- WorldUIFactionHierarchy::Unk01C0View.m_aUnk0048 +0x48: DynArray<uint64>
- WorldUIFactionHierarchy::Unk01C0View.m_aUnk0060 +0x60: DynArray<uint64>
- WorldUIFactionHierarchy::Unk02E0View.m_aUnk0018 +0x18: DynArray<WorldUIRegionPointUnk02E0Entry>
- WorldUIFactionHierarchyUnk01B8View.m_aUnk0078 +0x78: DynArray<uint64>
- WorldUIFactionHierarchyUnk01B8View.m_aUnk0090 +0x90: DynArray<uint64>
- WorldUIFactionHierarchyUnk01B8View.m_aUnk3580 +0x3580: DynArray<uint64>
- WorldUIFactionHierarchyUnk01B8View.m_aUnk3598 +0x3598: DynArray<uint64>
- WorldUIFactionHierarchyUnk01B8View.m_aUnk6A88 +0x6A88: DynArray<uint64>
- WorldUIFactionHierarchyUnk01B8View.m_aUnk6AA0 +0x6AA0: DynArray<uint64>
- WorldUIFactionHierarchyUnk01E8View.m_aUnk01F0 +0x1F0: DynArray<Reference<void>>
- WorldUIFactionHierarchyUnk01E8View.m_aUnk0208 +0x208: DynArray<Reference<void>>
- WorldUIFort.m_aUnk01F0 +0x1F0: DynArray<Reference<void>>
- WorldUIFort.m_aUnk0208 +0x208: DynArray<Reference<void>>
- WorldUIFort::Unk01D8View.m_aUnk0000 +0x0: DynArray<uint64>
- WorldUIFortPiece.m_aUnk0158 +0x158: DynArray<Reference<ResurrectionTowerUnk0158View>>
- WorldUIFortPiece.m_aUnk0170 +0x170: DynArray<Reference<ResurrectionTowerUnk0158View>>
- WorldUIFortPiece.m_aUnk0188 +0x188: DynArray<Reference<ResurrectionTowerUnk0158View>>
- WorldUIFortPiece.m_aUnk01A0 +0x1A0: DynArray<void*>
- WorldUIFortPiece.m_aUnk01B8 +0x1B8: DynArray<Reference<void>>
- WorldUIFortPiece.m_aUnk01D0 +0x1D0: DynArray<Unk01D0Entry>
- WorldUIFortPiece::Unk0128View.m_aUnk0010 +0x10: DynArray<uint16>
- WorldUIMapPointOfInterest.m_aUnk0198 +0x198: DynArray<void*>
- WorldUIMenuManager.m_aUnk0120 +0x120: DynArray<CCharacterUnk19D0Entry>
- WorldUIMenuManager.m_aUnk03D8 +0x3D8: DynArray<Reference<WorldUIInteractable>>
- WorldUIMenuManager::Unk0340View.m_aUnk0368 +0x368: DynArray<db::Record*>
- WorldUIMenuManager::Unk0340View.m_aUnk0380 +0x380: DynArray<db::Record*>
- WorldUIMenuManager::Unk0340View.m_aUnk03D8 +0x3D8: DynArray<db::Record*>
- WorldUIMenuManager::Unk0340View.m_aUnk03F0 +0x3F0: DynArray<Reference<WorldUIInteractable>>
- WorldUIMenuManager::Unk0340View.m_aUnk0468 +0x468: DynArray<Bytes<0x50>>
- WorldUIMenuManager::Unk0340View.m_aUnk0E60 +0xE60: DynArray<QuestUnk01D8Entry>
- WorldUIMenuManager::Unk0340View.m_aUnk0E78 +0xE78: DynArray<QuestUnk01D8Entry>
- WorldUIMenuManager::Unk0340View.m_aUnk0E90 +0xE90: DynArray<QuestUnk01D8Entry>
- WorldUIMenuManager::Unk0340View.m_aUnk0EA8 +0xEA8: DynArray<QuestUnk01D8Entry>
- WorldUIMenuManager::Unk0340View.m_aUnk0EC0 +0xEC0: DynArray<QuestUnk01D8Entry>
- WorldUIMenuManager::Unk03F0View.m_aUnk00C8 +0xC8: DynArray<Reference<WorldUIInteractable>>
- WorldUIMenuManager::Unk03F0View.m_aUnk00E0 +0xE0: DynArray<uint64>
- WorldUIRegionPoint.m_aUnk02E0 +0x2E0: DynArray<WorldUIRegionPointUnk02E0Entry>

## Arrays in place (90)

What the classes, and what their pointers lead to, hold a fixed number of (roadmap 3.18, sdkgen/arrays.py), alike on every build: the game indexes it through a function that stops past the last, or MSVC builds each through its constructor.

- AINodeBattleUnk0570View.m_aUnk0160 +0x160: Unk0160Entry[36], 0x10 bytes each
- CCharacterCombatView.m_aUnk04E0 +0x4E0: void*[2], 0x8 bytes each
- CCharacterCombatView.m_aUnk04F0 +0x4F0: void*[2], 0x8 bytes each
- CCharacterUnk22B0View.m_aUnk0108 +0x108: void*[23], 0x8 bytes each
- CombatPropUnk04B0View.m_aUnk0338 +0x338: Unk0338Entry[3], 0x1C bytes each
- CombatPropUnk04B0View.m_aUnk002C +0x2C: Unk002CEntry[6], 0x10 bytes each
- AINodeBattle::Unk0568View.m_aUnk0000 +0x0: DynArray<Bytes<0x38>>[2], 0x18 bytes each
- CCharacter::Unk26D8View.m_aUnk0000 +0x0: void*[4], 0x8 bytes each
- CCharacterVisualization::Unk0410View.m_aUnk0700 +0x700: DynArray<uint64>[10], 0x18 bytes each
- CCharacterVisualization::Unk0410View.m_aUnk07F0 +0x7F0: DynArray<uint64>[15], 0x18 bytes each
- CCharacterVisualization::Unk0410View.m_aUnk0248 +0x248: Unk0248Entry[10], 0x28 bytes each
- CCharacterVisualization::Unk0410View.m_aUnk03D8 +0x3D8: Unk03D8Entry[15], 0x28 bytes each
- CClientCinematicModel::Unk02E0View.m_aUnk0108 +0x108: void*[23], 0x8 bytes each
- CPlayerObj::Unk2F88View.m_aUnk0320 +0x320: Unk0320Entry[3], 0x1C bytes each
- CPlayerObj::Unk2F88View.m_aUnk0014 +0x14: Unk0014Entry[6], 0x10 bytes each
- CPlayerObj::Unk2FC8View.m_aUnk0618 +0x618: Unk0618Entry[36], 0x10 bytes each
- CPlayerObj::Unk2FC8View.m_aUnk48A8 +0x48A8: Unk48A8Entry[12], 0x38 bytes each
- CPlayerObj::Unk2FE8View.m_aUnk0068 +0x68: Unk0068Entry[4], 0x108 bytes each
- CWorldUICharacter::Unk0750View.m_aUnk0000 +0x0: Unk0000Entry[4], 0x18 bytes each
- CWorldUICollectible::Unk01F0View.m_aUnk0000 +0x0: Unk0000Entry[4], 0x18 bytes each
- CombatProjectile::Unk01B0View.m_aUnk04E0 +0x4E0: void*[2], 0x8 bytes each
- CombatProjectile::Unk01B0View.m_aUnk04F0 +0x4F0: void*[2], 0x8 bytes each
- InventoryItemUISpawner::Unk0188View.m_aUnk01C0 +0x1C0: Unk01C0Entry[36], 0x10 bytes each
- NPC::Unk2CD8View.m_aUnk0320 +0x320: Unk0320Entry[3], 0x1C bytes each
- NPC::Unk2CD8View.m_aUnk0014 +0x14: Unk0014Entry[6], 0x10 bytes each
- NPC::Unk2CE0View.m_aUnk0008 +0x8: Unk0008Entry[1], 0x10 bytes each
- NPC::Unk2CE0View.m_aUnk0028 +0x28: Unk0028Entry[1], 0x10 bytes each
- NPC::Unk2CE0View.m_aUnk0048 +0x48: Unk0048Entry[1], 0x10 bytes each
- NPC::Unk2CE0View.m_aUnk0068 +0x68: Unk0068Entry[1], 0x10 bytes each
- NPC::Unk2CE0View.m_aUnk0088 +0x88: Unk0088Entry[1], 0x10 bytes each
- NPC::Unk2CE0View.m_aUnk00A8 +0xA8: Unk00A8Entry[1], 0x10 bytes each
- NPC::Unk2CF8View.m_aUnk02A8 +0x2A8: Unk02A8Entry[3], 0xC bytes each
- NPC::Unk2CF8View.m_aUnk02E4 +0x2E4: Unk02E4Entry[3], 0xC bytes each
- NPC::Unk2D18View.m_aUnk05B0 +0x5B0: Unk05B0Entry[5], 0x38 bytes each
- NPC::Unk2D18View.m_aUnk0010 +0x10: Unk0010Entry[20], 0x48 bytes each
- PortraitLocation::Unk01B0View.m_aUnk0178 +0x178: uint32[17], 0x4 bytes each
- PortraitLocation::Unk0208View.m_aUnk0000 +0x0: Unk0000Entry[36], 0x10 bytes each
- WorldCameraController::Unk0120View.m_aUnk0068 +0x68: Unk0068Entry[10], 0x58 bytes each
- WorldUIMenuManager::Unk0340View.m_aUnk0660 +0x660: Unk0660Entry[10], 0xC0 bytes each
- AINodeSet.m_aUnk0158 +0x158: db::AI_SpawnAmbientNodeTag*[4], 0x8 bytes each
- AnimatedCameraAnchor.m_aUnk0228 +0x228: void*[23], 0x8 bytes each
- AvianObject.m_aUnk0238 +0x238: void*[23], 0x8 bytes each
- CAnimatedExtra.m_aUnk0278 +0x278: void*[23], 0x8 bytes each
- CBehaviorVisualization.m_aUnkF638 +0xF638: void*[23], 0x8 bytes each
- CBehaviorVisualization.m_aUnk6FC0 +0x6FC0: Unk6FC0Entry[4], 0x130 bytes each
- CBehaviorVisualization.m_aUnk0CE0 +0xCE0: Unk0CE0Entry[256], 0x60 bytes each
- CCharacter.m_aUnk275C +0x275C: Unk275CEntry[6], 0xC bytes each
- CCharacter.m_aUnk29D8 +0x29D8: Unk29D8Entry[8], 0x20 bytes each
- CCharacter.m_aUnk1B40 +0x1B40: Unk1B40Entry[8], 0x50 bytes each
- CCharacterVisualization.m_aUnk0270 +0x270: void*[23], 0x8 bytes each
- CCharacterVisualization.m_aUnk0460 +0x460: Unk0460Entry[8], 0x20 bytes each
- CClientCinematicModel.m_aUnk0170 +0x170: void*[23], 0x8 bytes each
- CClientCinematicModel.m_aUnk0228 +0x228: void*[23], 0x8 bytes each
- CClientModelBase.m_aUnk01F0 +0x1F0: void*[23], 0x8 bytes each
- CGlyphItemModel.m_aUnk0440 +0x440: void*[23], 0x8 bytes each
- CPlayerObj.m_aUnk2FF8 +0x2FF8: Unk2FF8Entry[2], 0x108 bytes each
- CPlayerObj.m_aUnk3BF8 +0x3BF8: Unk3BF8Entry[36], 0x10 bytes each
- CShaderTreeEditGeometry.m_aUnk0130 +0x130: uint32[8], 0x4 bytes each
- CShaderTreeEditGeometry.m_aUnk0160 +0x160: uint32[8], 0x4 bytes each
- CShaderTreeEditGeometry.m_aUnk0184 +0x184: uint32[8], 0x4 bytes each
- CWorldUICharacter.m_aUnk04F0 +0x4F0: Unk04F0Entry[3], 0x1C bytes each
- CWorldUICharacter.m_aUnk01E4 +0x1E4: Unk01E4Entry[6], 0x10 bytes each
- CWorldUICharacter.m_aUnk08B8 +0x8B8: void*[23], 0x8 bytes each
- CWorldUICollectible.m_aUnk0328 +0x328: void*[23], 0x8 bytes each
- CharacterProp.m_aUnk0400 +0x400: Unk0400Entry[8], 0x20 bytes each
- CinematicMaterialController.m_aUnk0148 +0x148: uint32[6], 0x4 bytes each
- CinematicMaterialController.m_aUnk0160 +0x160: uint32[6], 0x4 bytes each
- CinematicMaterialController.m_aUnk0178 +0x178: uint32[6], 0x4 bytes each
- CinematicMaterialController.m_aUnk0190 +0x190: uint32[6], 0x4 bytes each
- CombatListener.m_aUnk0120 +0x120: DynArray<db::Record*>[30], 0x18 bytes each
- CombatProjectile.m_aUnk0368 +0x368: Unk0368Entry[3], 0xC bytes each
- CombatProp.m_aUnk0258 +0x258: void*[23], 0x8 bytes each
- EventCounter.m_aUnk0120 +0x120: Unk0120Entry[10], 0xC bytes each
- FactionMemberProp.m_aUnk0230 +0x230: void*[23], 0x8 bytes each
- HostEffectPreviewer.m_aUnk023A +0x23A: uint16[12], 0x2 bytes each
- InventoryItemUI.m_aUnk0240 +0x240: void*[23], 0x8 bytes each
- InventoryItemUI.m_aUnk0600 +0x600: Unk0600Entry[36], 0x10 bytes each
- InventoryModelProjectile.m_aUnk0228 +0x228: void*[23], 0x8 bytes each
- LightController.m_aUnk0120 +0x120: Unk0120Entry[4], 0x38 bytes each
- NPC.m_aUnk2F50 +0x2F50: DynArray<Reference<AINodeSmartObjectUnk0278View>>[22], 0x18 bytes each
- NavMarker.m_aUnk0280 +0x280: Unk0280Entry[36], 0x10 bytes each
- Prop.m_aUnk0278 +0x278: void*[23], 0x8 bytes each
- SpiderObject.m_aUnk0448 +0x448: Unk0448Entry[3], 0x1C bytes each
- SpiderObject.m_aUnk013C +0x13C: Unk013CEntry[6], 0x10 bytes each
- SpiderObject.m_aUnk0640 +0x640: void*[23], 0x8 bytes each
- TravelPoint.m_aUnk02C8 +0x2C8: Unk02C8Entry[36], 0x10 bytes each
- WorldPerspectivePuzzle.m_aUnk0260 +0x260: void*[23], 0x8 bytes each
- WorldUIFactionHierarchy.m_aUnk02B0 +0x2B0: Unk02B0Entry[2], 0x38 bytes each
- WorldUIFortPiece.m_aUnk0120 +0x120: Unk0120Entry[2], 0x18 bytes each
- WorldUIZoneMap.m_aUnk0270 +0x270: Unk0270Entry[4], 0x8 bytes each

Refused (15):

- AIStimulusEmitterPersistent::GetEnabled +0x140: its method returns whether a i64 field is nonzero, which is no flag byte
- CCharacter::HasAmbientQuest +0x20b0: its method returns whether a i64 field is nonzero, which is no flag byte
- NPC::HasAnyNodeTags +0x2de8: its method returns whether a i32 field is nonzero, which is no flag byte
- CCharacter+0x2500: its setters' methods name it ['m_fMinHealthPct']; ['m_fMinHealth'], from the other rules, stays
- CCharacter+0x2C13: the implementations of GameBase:GetVisible name it ['m_bVisible'], a name GameBase+0xE9 has on its line
- FactionMemberProp+0x428: the implementations of GameBase:GetVisible, GameBase:SetVisible name it ['m_bVisible'], and those of another setter put a value there (m_bnHidden)
- InventoryItemUI+0x9AC: the implementations of GameBase:SetVisible name it ['m_bVisible']; ['m_bScriptEnabled'], from the other rules, stays
- LightBase+0x121: the implementations of GameBase:SetHidden name it ['m_bHidden'], and those of another setter put a value there (m_bnVisible)
- MapCanvas+0x341: the implementations of GameBase:SetVisible name it ['m_bVisible']; ['m_bInitiallyVisible'], from the other rules, stays
- SpecialFX+0x170: the implementations of GameBase:SetHidden name it ['m_bHidden'], and those of another setter put a value there (m_bnVisible)
- SpecialFXSeq+0x279: the implementations of GameBase:SetHidden name it ['m_bHidden'], and those of another setter put a value there (m_bnVisible)
- AISpawnVolume.m_nDirection: names 2 offsets
- AISpawnVolume.m_nDirection: names 2 offsets
- BaseClass+0xf0: no class on its line owns the offset
- NPC::IsInfighting +0x2ce8 -> +0xa60: its method returns whether a i64 field is nonzero, which is no flag byte
