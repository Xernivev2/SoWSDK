# Derived from the Lua bindings (steam-1.21)

Everything here is recomputed by `python -m sdkgen headers` from data/ alone.

## Virtual slots named (56)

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


## Signatures of the named slots (56: 16 proven, 40 with proven parameters and an unproven return type, 0 unproven)

| Class | Slot | Signature | Status | Proven by | Reasons |
| --- | --- | --- | --- | --- | --- |
| AINodeAbstract | 0x24 | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| AINodeAbstract | 0x25 | `void SetSmartObject(void* pSmartObject)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| AINodeAbstract | 0x26 | `void SetSmartObjectPicker(void* pSmartObjectPicker)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| AINodeAbstract | 0x28 | `void ClearReactivationTimer()` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| AINodeAbstract | 0x29 | `void SetSelectionPriority(int32 nSelectionPriority)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| AINodeAbstract | 0x2A | `void ClearSelectionPriority()` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| AINodeAbstract | 0x2F | `bool IsAvailable()` | proven | result: its uses, and every implementation (3) returns 0 or 1 | - |
| AISpawnerAmbientBase | 0x2F | `void SetEnabled(bool bEnabled)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| BaseClass | 0x18 | `void SetVisible(bool bVisible)` | result | - | no binding uses the result; 2 of 22 implementations return nothing |
| BaseClass | 0x19 | `bool GetVisible()` | proven | result: its uses, and every implementation (4) returns 0 or 1 | - |
| BaseClass | 0x1A | `void Remove()` | result | - | no binding uses the result; 1 of 3 implementations return nothing |
| BaseClass | 0x1B | `void RemoveFromWorld()` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x3A | `bool IsAI()` | proven | result: its uses, and every implementation (2) returns 0 or 1 | - |
| CCharacter | 0x3B | `bool HasTag(const char* pszTag)` | proven | result: its uses | - |
| CCharacter | 0x3F | `void SetMotionBlur(float fArg1, bool bArg2, int32 nArg3, float fArg4, float fArg5, float fArg6)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x40 | `void SetMotionBlurToDefaults(float fArg1)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x41 | `void SetDepthOfField(float fArg1, bool bArg2, float fArg3, float fArg4, float fArg5, float fArg6, float fArg7, float fArg8)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x42 | `void SetDepthOfFieldToDefaults(float fArg1)` | proven | result: every implementation (1) returns nothing | - |
| CCharacter | 0x4F | `void ClearMount(void* pMount)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x51 | `void AddBrand()` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x52 | `void RemoveBrand()` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x58 | `void ApplyCommandSet(const char* pszCommandSet)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x59 | `void ReleaseCommandSet(const char* pszCommandSet)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x5A | `void ShowHUD(bool bHUD)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x5B | `void CinematicHUD(bool bArg1)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x61 | `void TutorialGameplayShow(void* pArg1)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x62 | `void TutorialGameplayHide()` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x63 | `void TutorialPausingShow(void* pArg1)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x64 | `void TutorialPausingHide()` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x65 | `void AllowInterrogationTarget(bool bInterrogationTarget)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x66 | `void IncrementDynamicChallenge(void* pArg1, void* pArg2, int32 nArg3)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x67 | `void SetCombatHintEnabled(void* pArg1, bool bArg2)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x68 | `void ResetCombatHint(void* pCombatHint)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x69 | `void ResetCombatHints(bool bArg1, bool bArg2)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x6A | `void SetSpawnArea(void* pArg1, bool bArg2)` | result | parameter 2 (r8, the constant 1 at CCharacter:SetSpawnArea): every implementation that reads it (1) uses it as bool | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x6B | `void SetSpawnAlarmArea(void* pArg1, bool bArg2)` | result | parameter 2 (r8, the constant 1 at CCharacter:SetSpawnAlarmArea): every implementation that reads it (1) uses it as bool | no binding uses the result; 1 of 2 implementations return nothing |
| CCharacter | 0x6D | `void TeleportToObject(GameBase* pArg1)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x6E | `void TeleportToPoint(float fArg1, float fArg2, float fArg3)` | result | - | no binding uses the result; 0 of 2 implementations return nothing |
| CCharacter | 0x84 | `void SetCheckpointRespawnObject(GameBase* pCheckpointRespawnObject)` | result | - | no binding uses the result; 1 of 2 implementations return nothing |
| GameBase | 0x20 | `void SetHidden(bool bHidden)` | result | - | no binding uses the result; 1 of 16 implementations return nothing |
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

## Abstract classes' table floors (6)

- AINodeAbstract: at least 66 slots
- AtmosphereController: at least 36 slots
- CCharacter: at least 133 slots
- CClientCinematicEditorBase: at least 39 slots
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

## Members named by accessor bindings (71)

| Class | Offset | Member | Type | Proof |
| --- | --- | --- | --- | --- |
| AINodeAttract | 0x2F0 | m_nAttractionPaused | uint8 | lua:AINodeAttract.SetAttractionPaused |
| AINodeBattle | 0x594 | m_fCaptureAmount | float | lua:AINodeBattle.GetCaptureAmount |
| AINodeBattle | 0x598 | m_fCaptureLimit | float | lua:AINodeBattle.GetCaptureLimit |
| AINodeBattle | 0x59C | m_nCaptureNumber | int32 | lua:AINodeBattle.GetCaptureNumber |
| AINodeBattle | 0x5BC | m_bCaptureAllowed | uint8 | lua:AINodeBattle.SetCaptureAllowed |
| AISpawnVolume | 0x18C | m_bEnabled | uint8 | lua:AISpawnVolume.SetEnabled |
| AISpawnerAmbientBase | 0x170 | m_nAutoNodeTag | uint64 | lua:AISpawnerAmbientBase.SetAutoNodeTag |
| AISpawnerAmbientLocation | 0x1C0 | m_nLocation | uint64 | lua:AISpawnerAmbientLocation.GetLocation |
| AISpawnerAmbientQuestJob | 0x1C0 | m_nJob | uint64 | lua:AISpawnerAmbientQuestJob.GetJob, lua:AISpawnerAmbientQuestJob.SetJob |
| AISpawnerAmbientQuestJobNormal | 0x1C0 | m_nJob | uint64 | lua:AISpawnerAmbientQuestJobNormal.GetJob, lua:AISpawnerAmbientQuestJobNormal.SetJob |
| AISpawnerAmbientSet | 0x150 | m_fOptionalMinDistance | float | lua:AISpawnerAmbientSet.GetOptionalMinDistance |
| AISpawnerAmbientSet | 0x154 | m_fOptionalMaxDistance | float | lua:AISpawnerAmbientSet.GetOptionalMaxDistance |
| AISpawnerAmbientSet | 0x168 | m_nAreaRecord | uint64 | lua:AISpawnerAmbientSet.GetAreaRecord |
| AISpawnerAmbientSet | 0x178 | m_nSpawnPredicate | uint64 | lua:AISpawnerAmbientSet.GetSpawnPredicate, lua:AISpawnerAmbientSet.SetSpawnPredicate |
| AISpawnerAmbientSet | 0x188 | m_nRemovalRecord | uint64 | lua:AISpawnerAmbientSet.GetRemovalRecord, lua:AISpawnerAmbientSet.SetRemovalRecord |
| AISpawnerAmbientSet | 0x1B8 | m_nScenarioSetup | uint64 | lua:AISpawnerAmbientSet.GetScenarioSetup |
| AISpawnerAmbientSet | 0x25A | m_bDisableOnScenarioSpawn | uint8 | lua:AISpawnerAmbientSet.SetDisableOnScenarioSpawn |
| AISpawnerAmbientSet | 0x25B | m_nPersistentScenario | uint8 | lua:AISpawnerAmbientSet.SetPersistentScenario |
| AISpawnerAmbientSet | 0x264 | m_nForceNextScenario | uint8 | lua:AISpawnerAmbientSet.SetForceNextScenario |
| AISpawnerVignetteSet | 0x310 | m_nGatherParams | uint64 | lua:AISpawnerVignetteSet.SetGatherParams |
| AlarmAreaListener | 0x130 | m_nAlarmAreaRecord | uint64 | lua:AlarmAreaListener.GetAlarmAreaRecord |
| AreaListener | 0x130 | m_nAreaRecord | uint64 | lua:AreaListener.GetAreaRecord |
| AreaListener | 0x138 | m_nAreaForAILocations | uint64 | lua:AreaListener.GetAreaForAILocations |
| AtmosphereController | 0x120 | m_bEnabled | uint8 | lua:AtmosphereController.GetEnabled |
| AvianMarker | 0x148 | m_bEnabled | uint8 | lua:AvianMarker.SetEnabled |
| AvianMarker | 0x190 | m_nAvianRenderIDSetup | uint64 | lua:AvianMarker.SetAvianRenderIDSetup |
| CCharacter | 0x20D8 | m_nActiveQuest | uint64 | lua:CCharacter.GetActiveQuest |
| CCharacter | 0x24FD | m_bTraitCatalystEnabled | uint8 | lua:CCharacter.SetTraitCatalystEnabled |
| CCharacter | 0x24FE | m_bRevengeCameraEnabled | uint8 | lua:CCharacter.SetRevengeCameraEnabled |
| CCharacter | 0x2500 | m_fMinHealth | float | lua:CCharacter.SetMinHealth |
| CCharacter | 0x26F0 | m_nSpawnArea | uint64 | lua:CCharacter.GetSpawnArea |
| CCharacter | 0x2708 | m_nFaction | uint64 | lua:CCharacter.GetFaction |
| CCharacter | 0x2B08 | m_nObjectAttachedTo | uint64 | lua:CCharacter.GetObjectAttachedTo |
| CCharacter | 0x2B20 | m_nCombatCharacterType | uint64 | lua:CCharacter.GetCombatCharacterType |
| CCharacter | 0x2C16 | m_bTargetable | uint8 | lua:CCharacter.SetTargetable |
| CCharacter | 0x2C18 | m_bAllowEscapedNotice | uint8 | lua:CCharacter.SetAllowEscapedNotice |
| CCharacter | 0x2C1E | m_bCanSummonOnSpawn | uint8 | lua:CCharacter.SetCanSummonOnSpawn |
| Camera | 0x138 | m_fTargetFOV | float | lua:Camera.GetTargetFOV |
| Camera | 0x150 | m_nTransitionOut | uint64 | lua:Camera.SetTransitionOut |
| CombatProjectileEmitter | 0x158 | m_nItemOverride | uint64 | lua:CombatProjectileEmitter.SetItemOverride |
| CombatProp | 0x4F8 | m_nDefaultState | uint64 | lua:CombatProp.SetDefaultState |
| DynamicObjectGroup | 0x138 | m_nScriptID | uint64 | lua:DynamicObjectGroup.GetScriptID |
| DynamicObjectGroupBrush | 0x1C8 | m_nAlignment | uint64 | lua:DynamicObjectGroupBrush.GetAlignment |
| DynamicObjectGroupBrush | 0x1D8 | m_fMinHealth | float | lua:DynamicObjectGroupBrush.SetMinHealth |
| DynamicObjectGroupBrush | 0x1E1 | m_bCanTakeDamage | uint8 | lua:DynamicObjectGroupBrush.SetCanTakeDamage |
| EventCounter | 0x19C | m_nLock | uint8 | lua:EventCounter.SetLock |
| LightBase | 0x144 | m_fIntensity | float | lua:LightBase.GetIntensity |
| MapCanvas | 0x338 | m_nCanvasSettingsOverride | uint64 | lua:MapCanvas.SetCanvasSettingsOverride |
| MapPath | 0x120 | m_bEnabled | uint8 | lua:MapPath.GetEnabled |
| NPC | 0x2E77 | m_bCanFleeAlarmWave | uint8 | lua:NPC.SetCanFleeAlarmWave |
| NavMarker | 0x208 | m_nQuestRecord | uint64 | lua:NavMarker.GetQuestRecord |
| Quest | 0x258 | m_nQuestRecord | uint64 | lua:Quest.GetQuestRecord |
| Quest | 0x260 | m_nQuestOverride | uint64 | lua:Quest.GetQuestOverride |
| Quest | 0x268 | m_nAreaRecord | uint64 | lua:Quest.GetAreaRecord |
| Quest | 0x288 | m_nFailureReason | uint64 | lua:Quest.SetFailureReason |
| Quest | 0x290 | m_nDistanceFailureReason | uint64 | lua:Quest.SetDistanceFailureReason |
| Quest | 0x298 | m_nPlayerDeathFailureReason | uint64 | lua:Quest.SetPlayerDeathFailureReason |
| Quest | 0x491 | m_nClearSimEventOnCleanup | uint8 | lua:Quest.SetClearSimEventOnCleanup |
| ScriptTimer | 0x134 | m_nIntervalMax | int32 | lua:ScriptTimer.GetIntervalMax |
| ScriptTimer | 0x140 | m_nTickLength | int32 | lua:ScriptTimer.GetTickLength |
| ScriptTimer | 0x14B | m_bIsPositive | uint8 | lua:ScriptTimer.SetIsPositive |
| SeeingStone | 0x212 | m_bCanExit | uint8 | lua:SeeingStone.SetCanExit |
| ShadowVolume | 0x130 | m_bEnabled | uint8 | lua:ShadowVolume.GetEnabled |
| Sound | 0x178 | m_nOn | uint8 | lua:Sound.SetOn |
| SpiderHabitatMarker | 0x1B0 | m_nSpiderRenderIDSetup | uint64 | lua:SpiderHabitatMarker.SetSpiderRenderIDSetup |
| SpiderHabitatMarker | 0x1E0 | m_bEnabled | uint8 | lua:SpiderHabitatMarker.SetEnabled |
| TriggerSpatialBase | 0x1A0 | m_fTriggeringObjectX | float | lua:TriggerSpatialBase.GetTriggeringObjectX |
| TriggerSpatialBase | 0x1A4 | m_fTriggeringObjectY | float | lua:TriggerSpatialBase.GetTriggeringObjectY |
| TriggerSpatialBase | 0x1A8 | m_fTriggeringObjectZ | float | lua:TriggerSpatialBase.GetTriggeringObjectZ |
| VolumeController | 0x138 | m_bEnabled | uint8 | lua:VolumeController.GetEnabled |
| WorldActiveTag | 0x120 | m_nTagRecord | uint64 | lua:WorldActiveTag.GetTagRecord |

Refused (8):

- AISpawnVolume:SetDirectionBackFront: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetDirectionFrontBack: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetDirectionLeftRight: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetDirectionRightLeft: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetLayoutColumns: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetLayoutRows: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnerAmbientSet+0x244: ['m_nCount', 'm_nSpawnCount'] / ['uint16'] disagree
- AISpawnerAmbientSet+0x2D8: ['m_nAutoNodeTag', 'm_nAutoNodeTagRecord'] / ['uint64'] disagree
