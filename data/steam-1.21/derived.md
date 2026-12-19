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


## Slot names confirmed in game (facts/slots.json: 0)

None yet: names come in with their proof.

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
| CombatManager::DoesAttackUseCategory | CombatManager:DoesAttackUseCategory | 0x27745c | `bool DoesAttackUseCategory(void* pArg1, void* pArg2)` | proven | - |
| DifficultyMgr::SetScriptDifficultyRange | DifficultyMgr:SetScriptDifficultyRange | 0x1d86fd8 | `void SetScriptDifficultyRange(void* pScriptDifficultyRange)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| Engine::GetActivePlayer | Engine:GetActivePlayer | 0x360950 | `BaseClass* GetActivePlayer()` | proven | - |
| Faction::ForceRemoveAllSimEvents | Faction:ForceRemoveAllSimEvents | 0x1d86c00 | `void ForceRemoveAllSimEvents(void* pArg1)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| Faction::ForceRepickBundles | Faction:ForceRepickBundles | 0x103ed80 | `void ForceRepickBundles()` | unproven | its code reads rdx, which its call site may set and the walk does not follow |
| Faction::IsEventOnEventList | Faction:IsEventOnEventList | 0x723ddc | `bool IsEventOnEventList(void* pArg1, void* pArg2)` | proven | - |
| Faction::IsTraitOnTraitList | Faction:IsTraitOnTraitList | 0x4b3788 | `bool IsTraitOnTraitList(void* pArg1, void* pArg2)` | proven | - |
| FortAssaultMgr::DeactivateJobGroup | FortAssaultMgr:DeactivateJobGroup | 0x11721e8 | `void DeactivateJobGroup(void* pArg1, void* pArg2)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| Math::GetRandomFloat | Math:GetRandomFloat | 0x114a314 | `float GetRandomFloat(float fArg1, float fArg2)` | proven | - |
| Math::GetRandomInt | Math:GetRandomInt | 0x164918 | `int32 GetRandomInt(int32 nArg1, int32 nArg2)` | proven | - |
| QuestSystem::MarkQuestComplete | QuestSystem:MarkQuestComplete | 0x103ef50 | `void MarkQuestComplete(uint64 nArg1, uint64 nArg2, uint64 nArg3)` | unproven | argument 2 has no C type; the call also passes a value (field) in r9, which its code reads; the call also passes a value (topv) in rdx, which its code reads; the parameters it is passed leave a position out |
| System::ActivatePerspectivePuzzle | System:ActivatePerspectivePuzzle | 0x1d86b40 | `void ActivatePerspectivePuzzle(void* pArg1)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::AdvanceTimeOfDay | System:AdvanceTimeOfDay | 0x1787d08 | `void AdvanceTimeOfDay()` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::ClearUIHUDCapturePointWidget | System:ClearUIHUDCapturePointWidget | 0x7e0f38 | `void ClearUIHUDCapturePointWidget()` | result | nothing uses its result, and its code may return one; none of its 2 call sites in the exe reads it |
| System::DisableAlarm | System:DisableAlarm | 0x1aa08a0 | `void DisableAlarm(void* pAlarm)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::DisplayTrialModeUpsell | System:DisplayTrialModeUpsell | 0xca3e80 | `void DisplayTrialModeUpsell()` | unproven | its code reads 557, 558, 559, 560, r8, r9, rdx, xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::ElevateAlarmLevel | System:ElevateAlarmLevel | 0x1aa0974 | `void ElevateAlarmLevel(void* pArg1)` | result | nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it |
| System::GetPlayer | System:GetPlayer | 0x2f9f90 | `BaseClass* GetPlayer()` | proven | - |
| System::OpenHierarchyMenuCommand | System:OpenHierarchyMenuCommand | 0x1d86cb0 | `void OpenHierarchyMenuCommand()` | unproven | its code reads xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::OpenHierarchyMenuInterrogation | System:OpenHierarchyMenuInterrogation | 0x1d86d50 | `void OpenHierarchyMenuInterrogation()` | unproven | its code reads xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::OpenHierarchyMenuNormal | System:OpenHierarchyMenuNormal | 0x1d86df8 | `void OpenHierarchyMenuNormal()` | unproven | its code reads r9, xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::OpenHierarchyMenuReplay | System:OpenHierarchyMenuReplay | 0x1d86e80 | `void OpenHierarchyMenuReplay()` | unproven | its code reads xmm1, xmm2, xmm3, which its call site may set and the walk does not follow |
| System::SetAlarmLevel | System:SetAlarmLevel | 0x1aa0a80 | `void SetAlarmLevel(void* pArg1, void* pArg2, uint32 nArg3)` | unproven | the call also passes the constant 0 in r8, which its code reads |

Static handlers that name no free function, and names refused (211):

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

## Fields of what members point to (35, in 8 views)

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
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x7A8 | m_pDisptachConfig | ptr | lua:NPC.SetDisptachConfig |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x878 | m_pSpawnSet | ptr | lua:NPC.GetSpawnSet |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x921 | m_bIsDispatched | uint8 | lua:NPC.IsDispatched |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0x922 | m_bDispatchedOnBrandActivation | uint8 | lua:NPC.SetDispatchedOnBrandActivation |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xBD2 | m_bInvestigateDeadBodies | uint8 | lua:NPC.SetInvestigateDeadBodies |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xBD8 | m_pQuestAssociation | ptr | lua:NPC.SetQuestAssociation |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xCBC | m_bRouteSuspension | uint8 | lua:NPC.SetRouteSuspension |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xCBD | m_bCanGiveUpOnPlayer | uint8 | lua:NPC.SetCanGiveUpOnPlayer |
| NPC | m_pUnk2CE8 (+0x2CE8) | Unk2CE8View | 0xFF0 | m_bPathfindingVIP | uint8 | lua:NPC.SetPathfindingVIP |
| NPC | m_pUnk2CF0 (+0x2CF0) | Unk2CF0View | 0xA8 | m_pPerceptionOverride | ptr | lua:NPC.SetPerceptionOverride |
| NavMarker | m_pUnk0180 (+0x180) | Unk0180View | 0x2C8 | m_pQuestRecord | ptr | lua:NavMarker.SetQuestRecord |
| Quest | m_pUnk0210 (+0x210) | Unk0210View | 0x48 | m_pSimEventRecord | ptr | lua:Quest.GetSimEventRecord |
| Quest | m_pUnk0210 (+0x210) | Unk0210View | 0x70 | m_pSimEventUnlockSubjectTrait | ptr | lua:Quest.GetSimEventUnlockSubjectTrait |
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

## Members named by accessor bindings (130)

| Class | Offset | Member | Type | Proof |
| --- | --- | --- | --- | --- |
| AINodeAbstract | 0x16C | m_bEnabled | uint8 | lua:AINodeAbstract.GetEnabled |
| AINodeAttract | 0x2B0 | m_nMovementSpeed | int32 | lua:AINodeAttract.SetMovementSpeed |
| AINodeAttract | 0x2F0 | m_nAttractionPaused | uint8 | lua:AINodeAttract.GetAttractionPaused, lua:AINodeAttract.SetAttractionPaused |
| AINodeBattle | 0x594 | m_fCaptureAmount | float | lua:AINodeBattle.GetCaptureAmount |
| AINodeBattle | 0x598 | m_fCaptureLimit | float | lua:AINodeBattle.GetCaptureLimit |
| AINodeBattle | 0x59C | m_nCaptureNumber | int32 | lua:AINodeBattle.GetCaptureNumber, lua:AINodeBattle.SetCaptureNumber |
| AINodeBattle | 0x5A9 | m_nPaused | uint8 | lua:AINodeBattle.GetPaused |
| AINodeBattle | 0x5BC | m_bCaptureAllowed | uint8 | lua:AINodeBattle.GetCaptureAllowed, lua:AINodeBattle.SetCaptureAllowed |
| AINodePatrol | 0x2DC | m_nMovementSpeed | int32 | lua:AINodePatrol.SetMovementSpeed |
| AINodeSet | 0x138 | m_bEnabled | uint8 | lua:AINodeSet.GetEnabled, lua:AINodeSet.SetEnabled |
| AINodeSet | 0x140 | m_nSmartObjectOverride | uint64 | lua:AINodeSet.SetSmartObjectOverride |
| AISpawnCloset | 0x1F8 | m_nFortAssaultSide | uint64 | lua:AISpawnCloset.SetFortAssaultSide |
| AISpawnVolume | 0x18C | m_bIsEnabled | uint8 | lua:AISpawnVolume.IsEnabled, lua:AISpawnVolume.SetEnabled |
| AISpawnerAmbientBase | 0x170 | m_nAutoNodeTag | uint64 | lua:AISpawnerAmbientBase.SetAutoNodeTag |
| AISpawnerAmbientLocation | 0x1C0 | m_nLocation | uint64 | lua:AISpawnerAmbientLocation.GetLocation, lua:AISpawnerAmbientLocation.SetLocation |
| AISpawnerAmbientQuestJob | 0x1C0 | m_nJob | uint64 | lua:AISpawnerAmbientQuestJob.GetJob, lua:AISpawnerAmbientQuestJob.SetJob |
| AISpawnerAmbientQuestJobNormal | 0x1C0 | m_nJob | uint64 | lua:AISpawnerAmbientQuestJobNormal.GetJob, lua:AISpawnerAmbientQuestJobNormal.SetJob |
| AISpawnerAmbientSet | 0x150 | m_fOptionalMinDistance | float | lua:AISpawnerAmbientSet.GetOptionalMinDistance |
| AISpawnerAmbientSet | 0x154 | m_fOptionalMaxDistance | float | lua:AISpawnerAmbientSet.GetOptionalMaxDistance |
| AISpawnerAmbientSet | 0x168 | m_nAreaRecord | uint64 | lua:AISpawnerAmbientSet.GetAreaRecord |
| AISpawnerAmbientSet | 0x178 | m_nSpawnPredicate | uint64 | lua:AISpawnerAmbientSet.GetSpawnPredicate, lua:AISpawnerAmbientSet.SetSpawnPredicate |
| AISpawnerAmbientSet | 0x188 | m_nRemovalRecord | uint64 | lua:AISpawnerAmbientSet.GetRemovalRecord, lua:AISpawnerAmbientSet.SetRemovalRecord |
| AISpawnerAmbientSet | 0x1B8 | m_nScenarioSetup | uint64 | lua:AISpawnerAmbientSet.GetScenarioSetup |
| AISpawnerAmbientSet | 0x256 | m_bEnabled | uint8 | lua:AISpawnerAmbientSet.GetEnabled |
| AISpawnerAmbientSet | 0x25A | m_bDisableOnScenarioSpawn | uint8 | lua:AISpawnerAmbientSet.GetDisableOnScenarioSpawn, lua:AISpawnerAmbientSet.SetDisableOnScenarioSpawn |
| AISpawnerAmbientSet | 0x25B | m_nPersistentScenario | uint8 | lua:AISpawnerAmbientSet.GetPersistentScenario, lua:AISpawnerAmbientSet.SetPersistentScenario |
| AISpawnerAmbientSet | 0x264 | m_nForceNextScenario | uint8 | lua:AISpawnerAmbientSet.GetForceNextScenario, lua:AISpawnerAmbientSet.SetForceNextScenario |
| AISpawnerVignetteSet | 0x310 | m_nGatherParams | uint64 | lua:AISpawnerVignetteSet.SetGatherParams |
| AlarmAreaListener | 0x130 | m_nAlarmAreaRecord | uint64 | lua:AlarmAreaListener.GetAlarmAreaRecord |
| AreaListener | 0x130 | m_nAreaRecord | uint64 | lua:AreaListener.GetAreaRecord |
| AreaListener | 0x138 | m_nAreaForAILocations | uint64 | lua:AreaListener.GetAreaForAILocations |
| AtmosphereController | 0x120 | m_bEnabled | uint8 | lua:AtmosphereController.GetEnabled |
| AvianMarker | 0x148 | m_bEnabled | uint8 | lua:AvianMarker.GetEnabled, lua:AvianMarker.SetEnabled |
| AvianMarker | 0x190 | m_nAvianRenderIDSetup | uint64 | lua:AvianMarker.SetAvianRenderIDSetup |
| BaseClass | 0xCC | m_nGore | int32 | lua:GameBase.SetGore |
| CCharacter | 0x20D8 | m_nActiveQuest | uint64 | lua:CCharacter.GetActiveQuest |
| CCharacter | 0x23B8 | m_bIsPlayerFollower | uint8 | lua:CCharacter.GetIsPlayerFollower |
| CCharacter | 0x24FD | m_bTraitCatalystEnabled | uint8 | lua:CCharacter.GetTraitCatalystEnabled, lua:CCharacter.SetTraitCatalystEnabled |
| CCharacter | 0x24FE | m_bRevengeCameraEnabled | uint8 | lua:CCharacter.GetRevengeCameraEnabled, lua:CCharacter.SetRevengeCameraEnabled |
| CCharacter | 0x2500 | m_fMinHealth | float | lua:CCharacter.SetMinHealth |
| CCharacter | 0x2578 | m_pMount | ptr | lua:CCharacter.GetMount |
| CCharacter | 0x25A0 | m_pRider | ptr | lua:CCharacter.GetRider |
| CCharacter | 0x26F0 | m_nSpawnArea | uint64 | lua:CCharacter.GetSpawnArea |
| CCharacter | 0x2700 | m_bIsPlayer | uint8 | lua:CCharacter.IsPlayer |
| CCharacter | 0x2708 | m_nFaction | uint64 | lua:CCharacter.GetFaction |
| CCharacter | 0x2B08 | m_nObjectAttachedTo | uint64 | lua:CCharacter.GetObjectAttachedTo |
| CCharacter | 0x2B20 | m_nCombatCharacterType | uint64 | lua:CCharacter.GetCombatCharacterType |
| CCharacter | 0x2B28 | m_nPersonality | uint64 | lua:CCharacter.SetPersonality |
| CCharacter | 0x2C0B | m_bIsVisionModeOn | uint8 | lua:CCharacter.IsVisionModeOn |
| CCharacter | 0x2C0D | m_bIsGangMember | uint8 | lua:CCharacter.IsGangMember |
| CCharacter | 0x2C16 | m_bTargetable | uint8 | lua:CCharacter.SetTargetable |
| CCharacter | 0x2C18 | m_bAllowEscapedNotice | uint8 | lua:CCharacter.SetAllowEscapedNotice |
| CCharacter | 0x2C1E | m_bCanSummonOnSpawn | uint8 | lua:CCharacter.SetCanSummonOnSpawn |
| CPlayerObj | 0x3882 | m_bSpectatorInvisible | uint8 | lua:CPlayerObj.SetSpectatorInvisible |
| CPlayerObj | 0x3914 | m_nPlayerBeingTargeted | uint8 | lua:CPlayerObj.GetPlayerBeingTargeted |
| Camera | 0x138 | m_fTargetFOV | float | lua:Camera.GetTargetFOV |
| Camera | 0x150 | m_nTransitionOut | uint64 | lua:Camera.SetTransitionOut |
| Camera | 0x278 | m_bEnabled | uint8 | lua:Camera.GetEnabled |
| CombatProjectileEmitter | 0x158 | m_nItemOverride | uint64 | lua:CombatProjectileEmitter.SetItemOverride |
| CombatProp | 0x4F8 | m_nDefaultState | uint64 | lua:CombatProp.SetDefaultState |
| DynamicObjectGroup | 0x138 | m_nScriptID | uint64 | lua:DynamicObjectGroup.GetScriptID |
| DynamicObjectGroupBrush | 0x1C8 | m_nAlignment | uint64 | lua:DynamicObjectGroupBrush.GetAlignment, lua:DynamicObjectGroupBrush.SetAlignment |
| DynamicObjectGroupBrush | 0x1D8 | m_fMinHealth | float | lua:DynamicObjectGroupBrush.SetMinHealth |
| DynamicObjectGroupBrush | 0x1E1 | m_bCanTakeDamage | uint8 | lua:DynamicObjectGroupBrush.SetCanTakeDamage |
| DynamicOffMeshLink | 0x190 | m_bEnabled | uint8 | lua:DynamicOffMeshLink.GetEnabled, lua:DynamicOffMeshLink.SetEnabled |
| EventCounter | 0x19C | m_nLock | uint8 | lua:EventCounter.SetLock |
| FireVolume | 0x1BC | m_bEnabled | uint8 | lua:FireVolume.GetEnabled, lua:FireVolume.SetEnabled |
| GameBase | 0xEA | m_nSolid | uint8 | lua:GameBase.GetSolid, lua:GameBase.SetSolid |
| InventoryItemUI | 0x960 | m_nOverrideNavMarker | uint64 | lua:InventoryItemUI.SetOverrideNavMarker |
| InventoryItemUI | 0x9AC | m_bScriptEnabled | uint8 | lua:InventoryItemUI.SetScriptEnabled |
| InventoryItemUI | 0x9AD | m_bScriptNavMarkerEnabled | uint8 | lua:InventoryItemUI.SetScriptNavMarkerEnabled |
| InventoryItemUI | 0x9AE | m_bLookAtEnabled | uint8 | lua:InventoryItemUI.SetLookAtEnabled |
| InventoryItemUI | 0x9BB | m_nLocationRevealed | uint8 | lua:InventoryItemUI.GetLocationRevealed |
| KeyFramer | 0x300 | m_bEnabled | uint8 | lua:KeyFramer.GetEnabled |
| KeyFramer | 0x301 | m_nPause | uint8 | lua:KeyFramer.GetPause |
| LightBase | 0x13B | m_nAlpha | uint8 | lua:LightBase.SetAlpha |
| LightBase | 0x144 | m_fIntensity | float | lua:LightBase.GetIntensity |
| LookAtTrigger | 0x1CE | m_bEnabled | uint8 | lua:LookAtTrigger.GetEnabled, lua:LookAtTrigger.SetEnabled |
| MapCanvas | 0x338 | m_nCanvasSettingsOverride | uint64 | lua:MapCanvas.SetCanvasSettingsOverride |
| MapPath | 0x120 | m_bEnabled | uint8 | lua:MapPath.GetEnabled |
| NPC | 0x2DD5 | m_nSenses | uint8 | lua:NPC.SetSenses |
| NPC | 0x2DE0 | m_nMandatoryNodeTags | uint8 | lua:NPC.GetMandatoryNodeTags, lua:NPC.SetMandatoryNodeTags |
| NPC | 0x2E77 | m_bCanFleeAlarmWave | uint8 | lua:NPC.SetCanFleeAlarmWave |
| NPC | 0x2E7C | m_nBlockMountedBehavior | uint8 | lua:NPC.SetBlockMountedBehavior |
| NPC | 0x2E80 | m_nNeverSimulate | uint8 | lua:NPC.SetNeverSimulate |
| NavMarker | 0x148 | m_bEnabled | uint8 | lua:NavMarker.GetEnabled |
| NavMarker | 0x1D0 | m_nTargetObject | uint64 | lua:NavMarker.SetTargetObject |
| NavMarker | 0x208 | m_nQuestRecord | uint64 | lua:NavMarker.GetQuestRecord, lua:NavMarker.SetQuestRecord |
| Quest | 0x258 | m_nQuestRecord | uint64 | lua:Quest.GetQuestRecord |
| Quest | 0x260 | m_nQuestOverride | uint64 | lua:Quest.GetQuestOverride |
| Quest | 0x268 | m_nAreaRecord | uint64 | lua:Quest.GetAreaRecord |
| Quest | 0x288 | m_nFailureReason | uint64 | lua:Quest.SetFailureReason |
| Quest | 0x290 | m_nDistanceFailureReason | uint64 | lua:Quest.SetDistanceFailureReason |
| Quest | 0x298 | m_nPlayerDeathFailureReason | uint64 | lua:Quest.SetPlayerDeathFailureReason |
| Quest | 0x468 | m_nNavMarkerTarget | uint64 | lua:Quest.SetNavMarkerTarget |
| Quest | 0x489 | m_bAllowWarchiefReplay | uint8 | lua:Quest.SetAllowWarchiefReplay |
| Quest | 0x48F | m_bCanAwardPower | uint8 | lua:Quest.SetCanAwardPower |
| Quest | 0x490 | m_bCanAwardItems | uint8 | lua:Quest.SetCanAwardItems |
| Quest | 0x491 | m_nClearSimEventOnCleanup | uint8 | lua:Quest.SetClearSimEventOnCleanup |
| ResurrectionPoint | 0x150 | m_bEnabled | uint8 | lua:ResurrectionPoint.GetEnabled |
| ResurrectionTower | 0x130 | m_bIsActive | uint8 | lua:ResurrectionTower.IsActive, lua:ResurrectionTower.SetActive |
| ScenarioOverrideVolume | 0x156 | m_bEnabled | uint8 | lua:ScenarioOverrideVolume.GetEnabled |
| ScriptRelay | 0x168 | m_nLocked | uint8 | lua:ScriptRelay.SetLocked |
| ScriptTimer | 0x134 | m_nIntervalMax | int32 | lua:ScriptTimer.GetIntervalMax |
| ScriptTimer | 0x140 | m_nTickLength | int32 | lua:ScriptTimer.GetTickLength |
| ScriptTimer | 0x14B | m_bIsPositive | uint8 | lua:ScriptTimer.SetIsPositive |
| SeeingStone | 0x211 | m_bIsPlayerOwned | uint8 | lua:SeeingStone.IsPlayerOwned |
| SeeingStone | 0x212 | m_bCanExit | uint8 | lua:SeeingStone.GetCanExit, lua:SeeingStone.SetCanExit |
| SeeingStone | 0x214 | m_bEnabled | uint8 | lua:SeeingStone.GetEnabled |
| ShadowVolume | 0x130 | m_bEnabled | uint8 | lua:ShadowVolume.GetEnabled, lua:ShadowVolume.SetEnabled |
| SnowVolume | 0x120 | m_bEnabled | uint8 | lua:SnowVolume.GetEnabled, lua:SnowVolume.SetEnabled |
| Sound | 0x178 | m_nOn | uint8 | lua:Sound.SetOn |
| SpecialFX | 0x160 | m_nTarget | uint64 | lua:SpecialFX.SetTarget |
| SpecialFX | 0x16C | m_bEnabled | uint8 | lua:SpecialFX.GetEnabled |
| SpecialFXSeq | 0x24C | m_bEnabled | uint8 | lua:SpecialFXSeq.GetEnabled |
| SpiderHabitatMarker | 0x1B0 | m_nSpiderRenderIDSetup | uint64 | lua:SpiderHabitatMarker.SetSpiderRenderIDSetup |
| SpiderHabitatMarker | 0x1E0 | m_bEnabled | uint8 | lua:SpiderHabitatMarker.GetEnabled, lua:SpiderHabitatMarker.SetEnabled |
| TeleportPoint | 0x140 | m_nRelativeObject | uint64 | lua:TeleportPoint.SetRelativeObject |
| TriggerSpatialBase | 0x1A0 | m_fTriggeringObjectX | float | lua:TriggerSpatialBase.GetTriggeringObjectX |
| TriggerSpatialBase | 0x1A4 | m_fTriggeringObjectY | float | lua:TriggerSpatialBase.GetTriggeringObjectY |
| TriggerSpatialBase | 0x1A8 | m_fTriggeringObjectZ | float | lua:TriggerSpatialBase.GetTriggeringObjectZ |
| TriggerSpatialShape | 0x1D8 | m_nDebugDraw | uint8 | lua:TriggerSpatialShape.SetDebugDraw |
| VolumeController | 0x138 | m_bEnabled | uint8 | lua:VolumeController.GetEnabled |
| WorldActiveTag | 0x120 | m_nTagRecord | uint64 | lua:WorldActiveTag.GetTagRecord |
| WorldCameraController | 0x138 | m_bIsEnabled | uint8 | lua:WorldCameraController.IsEnabled, lua:WorldCameraController.SetEnabled |
| WorldCameraController | 0x139 | m_bAllowHints | uint8 | lua:WorldCameraController.SetAllowHints |
| WorldModelBase | 0x121 | m_nAlphaScale | uint8 | lua:WorldModelBase.SetAlphaScale |
| WorldNote | 0x140 | m_nTargetObject | uint64 | lua:WorldNote.SetTargetObject |
| WorldNote | 0x158 | m_bEnabled | uint8 | lua:WorldNote.SetEnabled |
| WorldPerspectivePuzzle | 0x405 | m_bIsSolved | uint8 | lua:WorldPerspectivePuzzle.IsSolved |

## Table pointers the classes' methods store at this + offset (196)

| Class | Offset | Member | What | Evidence |
| --- | --- | --- | --- | --- |
| AINodeAnimatedAttack | 0x2C8 | m_pTable02C8 | the table of an object built in place here | The methods of AINodeAnimatedAttack store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeAnimatedAttack | 0x2F8 | m_pTable02F8 | the table of an object built in place here | The methods of AINodeAnimatedAttack store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeAnimatedAttack | 0x328 | m_pTable0328 | the table of an object built in place here | The methods of AINodeAnimatedAttack store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeAttackFixedTarget | 0x2C8 | m_pTable02C8 | the table of an object built in place here | The methods of AINodeAttackFixedTarget store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeAttract | 0x2C0 | m_pTable02C0 | the table of an object built in place here | The methods of AINodeAttract store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeConfinement | 0x180 | m_pTable0180 | the table of an object built in place here | The methods of AINodeConfinement store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeDetour | 0x2C0 | m_pTable02C0 | the table of an object built in place here | The methods of AINodeDetour store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeDetour | 0x2F0 | m_pTable02F0 | the table of an object built in place here | The methods of AINodeDetour store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeElevateTransientAlarm | 0x2C0 | m_pTable02C0 | the table of an object built in place here | The methods of AINodeElevateTransientAlarm store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeElevateTransientAlarm | 0x2F0 | m_pTable02F0 | the table of an object built in place here | The methods of AINodeElevateTransientAlarm store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeFixedArcher | 0x2C0 | m_pTable02C0 | the table of an object built in place here | The methods of AINodeFixedArcher store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeFixedArcher | 0x2F0 | m_pTable02F0 | the table of an object built in place here | The methods of AINodeFixedArcher store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeFixedArcher | 0x320 | m_pTable0320 | the table of an object built in place here | The methods of AINodeFixedArcher store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeFlee | 0x2C0 | m_pTable02C0 | the table of an object built in place here | The methods of AINodeFlee store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeGather | 0x250 | m_pTable0250 | the table of an object built in place here | The methods of AINodeGather store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeGather | 0x280 | m_pTable0280 | the table of an object built in place here | The methods of AINodeGather store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeGoto | 0x248 | m_pTable0248 | the table of an object built in place here | The methods of AINodeGoto store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeMenacePlace | 0x2C0 | m_pTable02C0 | the table of an object built in place here | The methods of AINodeMenacePlace store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeRangedAttack | 0x2C8 | m_pTable02C8 | the table of an object built in place here | The methods of AINodeRangedAttack store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeRangedAttack | 0x2F8 | m_pTable02F8 | the table of an object built in place here | The methods of AINodeRangedAttack store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeRangedAttack | 0x328 | m_pTable0328 | the table of an object built in place here | The methods of AINodeRangedAttack store 0x1daa9e0 (unnamed, 2 slots) here. |
| AINodeSmartObject | 0x258 | m_pTable0258 | the table of an object built in place here | The methods of AINodeAnimate, AINodeAnimatedAttack, AINodeAttackFixedTarget and 13 more store 0x1daaa00 (unnamed, 2 slots) here. |
| AINodeSmartObject | 0x288 | m_pTable0288 | the table of an object built in place here | The methods of AINodeAnimate, AINodeAnimatedAttack, AINodeAttackFixedTarget and 13 more store 0x1db0718 (unnamed, 2 slots) here. |
| AINodeUsableAbstract | 0x178 | m_pTable0178 | the table of an object built in place here | The methods of AINodeAnimate, AINodeAnimatedAttack, AINodeAttackFixedTarget and 17 more store 0x1db1080 (unnamed, 2 slots) here. |
| AINodeUsableAbstract | 0x1A0 | m_pTable01A0 | the table of an object built in place here | The methods of AINodeAnimate, AINodeAnimatedAttack, AINodeAttackFixedTarget and 17 more store 0x1db1080 (unnamed, 2 slots) here. |
| AINodeUsableAbstract | 0x1C8 | m_pTable01C8 | the table of an object built in place here | The methods of AINodeAnimate, AINodeAnimatedAttack, AINodeAttackFixedTarget and 17 more store 0x1db1080 (unnamed, 2 slots) here. |
| AINodeUsableAbstract | 0x208 | m_pTable0208 | the table of an object built in place here | The methods of AINodeAnimate, AINodeAnimatedAttack, AINodeAttackFixedTarget and 17 more store 0x1db09d8 (unnamed, 2 slots) here. |
| AISpawnCloset | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of AISpawnCloset store 0x1db7508 (unnamed, 5 slots), 0x1fb4f30 (second, 5 slots) here. |
| AISpawnCloset | 0x148 | m_pTable0148 | the table of an object built in place here | The methods of AISpawnCloset store 0x1fa08b0 (unnamed, 2 slots) here. |
| AISpawnCloset | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of AISpawnCloset store 0x1dc9e98 (unnamed, 2 slots) here. |
| AISpawnerAmbientBodyGuard | 0x1C0 | m_pTable01C0 | the table of an object built in place here | The methods of AISpawnerAmbientBodyGuard store 0x1daa840 (unnamed, 2 slots) here. |
| AISpawnerAmbientGangMember | 0x1C0 | m_pTable01C0 | the table of an object built in place here | The methods of AISpawnerAmbientGangMember store 0x1daa840 (unnamed, 2 slots) here. |
| AISpawnerAmbientSimEvent | 0x1C0 | m_pTable01C0 | the table of an object built in place here | The methods of AISpawnerAmbientSimEvent store 0x1db5860 (unnamed, 2 slots) here. |
| AIStimulusEmitterPersistent | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of AIStimulusEmitterPersistent store 0x1db5390 (unnamed, 2 slots) here. |
| AnimatedCameraRig | 0x350 | m_pTable0350 | the table of an object built in place here | The methods of AnimatedCameraRig store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| AtmosphereLinear | 0x140 | m_pTable0140 | the table of an object built in place here | The methods of AtmosphereLinear store 0x1daaa20 (unnamed, 1 slot), 0x1f67378 (unnamed, 2 slots), 0x1f673b8 (unnamed, 2 slots) here. |
| AtmosphereLinear | 0x168 | m_pTable0168 | the table of an object built in place here | The methods of AtmosphereLinear store 0x1daaa20 (unnamed, 1 slot), 0x1f67378 (unnamed, 2 slots), 0x1f673b8 (unnamed, 2 slots) here. |
| AtmosphereSpatialBlend | 0x150 | m_pTable0150 | the table of an object built in place here | The methods of AtmosphereSpatialBlend store 0x1daaa20 (unnamed, 1 slot), 0x1f67378 (unnamed, 2 slots), 0x1f673b8 (unnamed, 2 slots) here. |
| AtmosphereSpatialBlend | 0x178 | m_pTable0178 | the table of an object built in place here | The methods of AtmosphereSpatialBlend store 0x1daaa20 (unnamed, 1 slot), 0x1f67378 (unnamed, 2 slots), 0x1f673b8 (unnamed, 2 slots) here. |
| AvianMarker | 0x1B0 | m_pTable01B0 | the table of an object built in place here | The methods of AvianMarker store 0x1daaa20 (unnamed, 1 slot), 0x1fa4ba8 (unnamed, 2 slots), 0x1fa4de8 (unnamed, 2 slots) here. |
| AvianObject | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of AvianObject store 0x1dbbbd8 (second, 43 slots) here. |
| AvianObject | 0x3B0 | m_pTable03B0 | the table of an object built in place here | The methods of AvianObject store 0x1dbbe48 (unnamed, 6 slots) here. |
| AvianObject | 0x4B0 | m_pTable04B0 | the table of an object built in place here | The methods of AvianObject store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| AvianObject | 0x4D8 | m_pTable04D8 | the table of an object built in place here | The methods of AvianObject store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| CAnimatedExtra | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CAnimatedExtra store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| CAnimatedExtra | 0x148 | m_pTable0148 | the table of an object built in place here | The methods of CAnimatedExtra store 0x1daaa20 (unnamed, 1 slot), 0x1f77148 (unnamed, 2 slots), 0x1f77290 (unnamed, 2 slots) here. |
| CBehaviorVisualization | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CBehaviorVisualization store 0x1ffbd98 (second, 3 slots) here. |
| CBehaviorVisualization | 0x560 | m_pTable0560 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1ffbd80 (unnamed, 3 slots) here. |
| CBehaviorVisualization | 0x570 | m_pTable0570 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1daaa20 (unnamed, 1 slot), 0x1ffb4d8 (unnamed, 2 slots), 0x1ffb4e8 (unnamed, 2 slots) here. |
| CBehaviorVisualization | 0x598 | m_pTable0598 | the class's second table (a second base's part) | The methods of CBehaviorVisualization store 0x1ffbd68 (second, 3 slots) here. |
| CBehaviorVisualization | 0x5C0 | m_pTable05C0 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1ffbd38 (unnamed, 3 slots) here. |
| CBehaviorVisualization | 0x5E8 | m_pTable05E8 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1ffbd50 (unnamed, 3 slots) here. |
| CBehaviorVisualization | 0x628 | m_pTable0628 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1daaa20 (unnamed, 1 slot), 0x1db5880 (unnamed, 2 slots), 0x1db5890 (unnamed, 2 slots) here. |
| CBehaviorVisualization | 0xE918 | m_pTableE918 | the table of an object built in place here | The methods of CBehaviorVisualization store 0x1daaa20 (unnamed, 1 slot), 0x1db1ce0 (unnamed, 2 slots), 0x1db1d00 (unnamed, 2 slots) here. |
| CCharacter | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CPlayerObj, NPC store 0x1f96c68 (second, 11 slots), 0x1fb3aa8 (second, 11 slots) here. |
| CCharacter | 0x560 | m_pTable0560 | the class's second table (a second base's part) | The methods of CPlayerObj, NPC store 0x1f967e8 (second, 3 slots), 0x1fb3a90 (second, 3 slots) here. |
| CCharacter | 0x570 | m_pTable0570 | the class's second table (a second base's part) | The methods of CPlayerObj, NPC store 0x1f96800 (second, 3 slots), 0x1fb3628 (second, 3 slots) here. |
| CCharacterVisualization | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CCharacterVisualization store 0x1ffba60 (second, 43 slots) here. |
| CCharacterVisualization | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of CCharacterVisualization store 0x1ffbd08 (unnamed, 3 slots) here. |
| CCharacterVisualization | 0x138 | m_pTable0138 | the table of an object built in place here | The methods of CCharacterVisualization store 0x1ffba48 (unnamed, 3 slots) here. |
| CCharacterVisualization | 0x3C0 | m_pTable03C0 | the table of an object built in place here | The methods of CCharacterVisualization store 0x1daaa20 (unnamed, 1 slot), 0x1db4f00 (unnamed, 2 slots), 0x1db4f10 (unnamed, 2 slots) here. |
| CCharacterVisualization | 0x3E8 | m_pTable03E8 | the table of an object built in place here | The methods of CCharacterVisualization store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| CCinematicDefinition | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CCinematicDefinition store 0x1fde950 (second, 7 slots) here. |
| CClientCinematicEditorBase | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CClientCinematicCamera, CClientCinematicCrowd, CClientCinematicDirLight and 12 more store 0x1f74238 (second, 7 slots), 0x1f743a8 (second, 7 slots), 0x1f79a18 (second, 7 slots), 0x1f79a50 (second, 7 slots), 0x200b748 (second, 7 slots), 0x200bab8 (second, 7 slots), 0x200bc48 (second, 7 slots), 0x200bdd0 (second, 7 slots), 0x200c108 (second, 7 slots), 0x200c288 (second, 7 slots), 0x200c408 (second, 7 slots), 0x200c588 (second, 7 slots), 0x200c618 (second, 7 slots), 0x200c7a0 (second, 7 slots), 0x200cad8 (second, 7 slots), 0x200d5a8 (second, 7 slots) here. |
| CClientCinematicModel | 0x2F8 | m_pTable02F8 | the table of an object built in place here | The methods of CClientCinematicModel store 0x1daaa20 (unnamed, 1 slot), 0x1db4f00 (unnamed, 2 slots), 0x1db4f10 (unnamed, 2 slots) here. |
| CClientCinematicSound | 0x140 | m_pTable0140 | the table of an object built in place here | The methods of CClientCinematicSound store 0x1dbbe48 (unnamed, 6 slots) here. |
| CClientKeyframer | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CClientKeyframer store 0x200cc28 (second, 3 slots) here. |
| CClientKeyframer | 0x148 | m_pTable0148 | the class's second table (a second base's part) | The methods of CClientKeyframer store 0x200cc70 (second, 3 slots) here. |
| CClientKeyframer | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of CClientKeyframer store 0x200cc40 (unnamed, 3 slots) here. |
| CComplexAnimVisualization | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CComplexAnimVisualization store 0x1ffb5d8 (unnamed, 3 slots) here. |
| CComplexAnimVisualization | 0x148 | m_pTable0148 | the table of an object built in place here | The methods of CComplexAnimVisualization store 0x1daaa20 (unnamed, 1 slot), 0x1ffb5f0 (unnamed, 2 slots), 0x1ffb600 (unnamed, 2 slots) here. |
| CGlyphItemModel | 0x590 | m_pTable0590 | the table of an object built in place here | The methods of CGlyphItemModel store 0x1daaa20 (unnamed, 1 slot), 0x1db5840 (unnamed, 2 slots), 0x1db5850 (unnamed, 2 slots) here. |
| CParameterVisualization | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CParameterVisualization store 0x1ffb740 (unnamed, 3 slots) here. |
| CParameterVisualization | 0x158 | m_pTable0158 | the table of an object built in place here | The methods of CParameterVisualization store 0x1daaa20 (unnamed, 1 slot), 0x1db1ce0 (unnamed, 2 slots), 0x1db1d00 (unnamed, 2 slots) here. |
| CWorldUICharacter | 0x1D0 | m_pTable01D0 | the table of an object built in place here | The methods of CWorldUICharacter, CWorldUIFactionMember, CWorldUIMount and 2 more store 0x1dbce10 (second, 38 slots), 0x1f728a8 (second, 38 slots), 0x1f73138 (second, 38 slots), 0x1f73618 (second, 38 slots), 0x1f737e8 (unnamed, 38 slots) here. |
| CWorldUICharacter | 0x5D8 | m_pTable05D8 | the class's second table (a second base's part) | The methods of CWorldUICharacter, CWorldUIFactionMember, CWorldUIMount and 2 more store 0x1dbccb8 (second, 43 slots), 0x1f729d8 (second, 43 slots), 0x1f72b30 (second, 43 slots), 0x1f73268 (second, 43 slots), 0x1f73918 (second, 43 slots) here. |
| CWorldUIGarrison | 0x208 | m_pTable0208 | the table of an object built in place here | The methods of CWorldUIGarrison store 0x1daaa20 (unnamed, 1 slot), 0x1f79ee0 (unnamed, 2 slots) here. |
| CWorldUIStash | 0x1E8 | m_pTable01E8 | the table of an object built in place here | The methods of CWorldUIStash store 0x1daaa20 (unnamed, 1 slot), 0x1f79ee0 (unnamed, 2 slots) here. |
| CharacterRangedHitBox | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CharacterRangedHitBox store 0x1daaa20 (unnamed, 1 slot), 0x1db6be0 (unnamed, 2 slots), 0x1db6bf0 (unnamed, 2 slots) here. |
| CharacterSeverModel | 0x148 | m_pTable0148 | the table of an object built in place here | The methods of CharacterSeverModel store 0x1daaa20 (unnamed, 1 slot), 0x1db6bf0 (unnamed, 2 slots) here. |
| CharacterSeverModel | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of CharacterSeverModel store 0x1daaa20 (unnamed, 1 slot), 0x1db4f10 (unnamed, 2 slots) here. |
| CinemaPlayer | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CinemaPlayer store 0x1f97f20 (second, 4 slots), 0x1f98058 (unnamed, 4 slots) here. |
| CinematicMaterialController | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CinematicMaterialController store 0x1f79a50 (second, 7 slots), 0x200d420 (second, 7 slots) here. |
| CinematicVertexAnim | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CinematicVertexAnim store 0x200d838 (second, 7 slots) here. |
| CombatCompanionModelInstance | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of CombatCompanionModelInstance store 0x1daaa20 (unnamed, 1 slot), 0x1db4f00 (unnamed, 2 slots), 0x1db4f10 (unnamed, 2 slots) here. |
| CombatExplosion | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CombatExplosion store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| CombatExplosion | 0x148 | m_pTable0148 | the table of an object built in place here | The methods of CombatExplosion store 0x1daa5f8 (unnamed, 2 slots), 0x1daa608 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot) here. |
| CombatProjectile | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CombatProjectile store 0x1fac538 (second, 43 slots) here. |
| CombatProjectileEmitter | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CombatProjectileEmitter store 0x1fac298 (second, 43 slots) here. |
| CombatProjectileEmitter | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of CombatProjectileEmitter store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| CombatProjectileEmitter | 0x160 | m_pTable0160 | the table of an object built in place here | The methods of CombatProjectileEmitter store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| CombatProp | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CombatProp store 0x1dbd6f8 (second, 43 slots) here. |
| CombatProp | 0x3A8 | m_pTable03A8 | the table of an object built in place here | The methods of CombatProp store 0x1dbd6c8 (unnamed, 6 slots) here. |
| CombatProp | 0x3C8 | m_pTable03C8 | the table of an object built in place here | The methods of CombatProp store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| CombatProp | 0x400 | m_pTable0400 | the table of an object built in place here | The methods of CombatProp store 0x1daaa20 (unnamed, 1 slot), 0x1db4f00 (unnamed, 2 slots), 0x1db4f10 (unnamed, 2 slots) here. |
| CombatProp | 0x428 | m_pTable0428 | the table of an object built in place here | The methods of CombatProp store 0x1daaa20 (unnamed, 1 slot), 0x1db4f58 (unnamed, 2 slots), 0x1db4f68 (unnamed, 2 slots) here. |
| CombatProp | 0x468 | m_pTable0468 | the table of an object built in place here | The methods of CombatProp store 0x1daaa20 (unnamed, 1 slot), 0x1dbd6a8 (unnamed, 2 slots), 0x1dbd6b8 (unnamed, 2 slots) here. |
| CombatProp | 0x490 | m_pTable0490 | the table of an object built in place here | The methods of CombatProp store 0x1daaa20 (unnamed, 1 slot), 0x1dbd688 (unnamed, 2 slots), 0x1dbd698 (unnamed, 2 slots) here. |
| CombatProp | 0x4B8 | m_pTable04B8 | the table of an object built in place here | The methods of CombatProp store 0x1daaa20 (unnamed, 1 slot), 0x1dbd2e0 (unnamed, 2 slots), 0x1dbd2f0 (unnamed, 2 slots) here. |
| CombatTrapPlacement | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of CombatTrapPlacement store 0x1daaa20 (unnamed, 1 slot), 0x1dbd688 (unnamed, 2 slots), 0x1dbd698 (unnamed, 2 slots) here. |
| CombatTrapWorld | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of CombatTrapWorld store 0x1db7508 (unnamed, 5 slots), 0x1dcc110 (second, 5 slots) here. |
| CombatTrapWorld | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of CombatTrapWorld store 0x1daa5f8 (unnamed, 2 slots), 0x1daa608 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot) here. |
| ConstraintBase | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of ConstraintBase, ConstraintHinge, ConstraintLimitedHinge and 5 more store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| ConstraintBase | 0x158 | m_pTable0158 | the table of an object built in place here | The methods of ConstraintBase, ConstraintHinge, ConstraintLimitedHinge and 5 more store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| DecalLightDirectional | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of DecalLightDirectional store 0x1fe0cd0 (second, 7 slots) here. |
| DynamicObjectGroup | 0x168 | m_pTable0168 | the table of an object built in place here | The methods of DynamicObjectGroup store 0x1daaa20 (unnamed, 1 slot), 0x1dbcc20 (unnamed, 2 slots), 0x1dbcc30 (unnamed, 2 slots) here. |
| DynamicObjectGroup | 0x1A8 | m_pTable01A8 | the table of an object built in place here | The methods of DynamicObjectGroup store 0x1daaa20 (unnamed, 1 slot), 0x1dbcc00 (unnamed, 2 slots), 0x1dbcc10 (unnamed, 2 slots) here. |
| DynamicObjectGroup | 0x1D0 | m_pTable01D0 | the table of an object built in place here | The methods of DynamicObjectGroup store 0x1daaa20 (unnamed, 1 slot), 0x1dbd2e0 (unnamed, 2 slots), 0x1dbd2f0 (unnamed, 2 slots) here. |
| DynamicObjectGroupBrush | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of DynamicObjectGroupBrush store 0x1dbd418 (second, 43 slots) here. |
| DynamicObjectGroupBrush | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of DynamicObjectGroupBrush store 0x1daaa20 (unnamed, 1 slot), 0x1dbcc20 (unnamed, 2 slots), 0x1dbcc30 (unnamed, 2 slots) here. |
| DynamicObjectGroupBrush | 0x150 | m_pTable0150 | the table of an object built in place here | The methods of DynamicObjectGroupBrush store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| DynamicObjectGroupBrush | 0x178 | m_pTable0178 | the table of an object built in place here | The methods of DynamicObjectGroupBrush store 0x1daaa20 (unnamed, 1 slot), 0x1dbd2e0 (unnamed, 2 slots), 0x1dbd2f0 (unnamed, 2 slots) here. |
| DynamicObjectGroupState | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of DynamicObjectGroupState store 0x1daaa20 (unnamed, 1 slot), 0x1dbcc00 (unnamed, 2 slots), 0x1dbcc10 (unnamed, 2 slots) here. |
| DynamicObjectGroupState | 0x158 | m_pTable0158 | the table of an object built in place here | The methods of DynamicObjectGroupState store 0x1daaa20 (unnamed, 1 slot), 0x1dbcc00 (unnamed, 2 slots), 0x1dbcc10 (unnamed, 2 slots) here. |
| FactionMemberProp | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of FactionMemberProp store 0x1fabbb0 (second, 43 slots) here. |
| FactionMemberProp | 0x380 | m_pTable0380 | the table of an object built in place here | The methods of FactionMemberProp store 0x1daaa20 (unnamed, 1 slot), 0x1dab1d0 (unnamed, 2 slots) here. |
| FactionMemberProp | 0x3B0 | m_pTable03B0 | the table of an object built in place here | The methods of FactionMemberProp store 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| FactionMemberProp | 0x3E8 | m_pTable03E8 | the table of an object built in place here | The methods of FactionMemberProp store 0x1daaa20 (unnamed, 1 slot), 0x1db4f10 (unnamed, 2 slots) here. |
| FactionSimEventGauntlet | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of FactionSimEventGauntlet store 0x1daaa20 (unnamed, 1 slot), 0x1db5860 (unnamed, 2 slots), 0x1db5870 (unnamed, 2 slots) here. |
| FireProp | 0x138 | m_pTable0138 | the table of an object built in place here | The methods of FireProp store 0x1dca868 (unnamed, 2 slots) here. |
| FireProp | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of FireProp store 0x1dca858 (unnamed, 2 slots) here. |
| FireProp | 0x198 | m_pTable0198 | the table of an object built in place here | The methods of FireProp store 0x1daa9d0 (unnamed, 2 slots) here. |
| FireVolume | 0x150 | m_pTable0150 | the table of an object built in place here | The methods of FireVolume store 0x1dcb2b8 (unnamed, 2 slots) here. |
| FireVolume | 0x178 | m_pTable0178 | the table of an object built in place here | The methods of FireVolume store 0x1dcb2a8 (unnamed, 2 slots) here. |
| GameBase | 0xF0 | m_pTable00F0 | the table of an object built in place here | The methods of AINavMeshDynamicNavMeshPiece, AINavMeshObstacle, AINodeAnimate and 299 more store 0x1daaa20 (unnamed, 1 slot), 0x1db7120 (unnamed, 2 slots), 0x1db7130 (unnamed, 2 slots) here. |
| GameModeChangeTrigger | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of GameModeChangeTrigger store 0x1fac8e8 (unnamed, 3 slots) here. |
| InventoryItem | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of InventoryItem store 0x1daaa20 (unnamed, 1 slot), 0x1dab850 (unnamed, 2 slots) here. |
| InventoryItem | 0x160 | m_pTable0160 | the table of an object built in place here | The methods of InventoryItem store 0x1daaa20 (unnamed, 1 slot), 0x1db1f58 (unnamed, 2 slots) here. |
| InventoryItemUI | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of InventoryItemUI store 0x1dc00b8 (second, 43 slots) here. |
| InventoryItemUI | 0x8F8 | m_pTable08F8 | the table of an object built in place here | The methods of InventoryItemUI store 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| InventoryItemUI | 0x920 | m_pTable0920 | the table of an object built in place here | The methods of InventoryItemUI store 0x1daaa20 (unnamed, 1 slot), 0x1dc04a8 (unnamed, 2 slots) here. |
| KeyFramer | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of KeyFramer store 0x1faeb58 (second, 3 slots) here. |
| KeyFramer | 0x148 | m_pTable0148 | the class's second table (a second base's part) | The methods of KeyFramer store 0x1faeb40 (second, 3 slots) here. |
| KeyFramer | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of KeyFramer store 0x1faeca0 (unnamed, 3 slots) here. |
| KeyFramer | 0x198 | m_pTable0198 | the table of an object built in place here | The methods of KeyFramer store 0x1faecd0 (unnamed, 3 slots) here. |
| LightCube | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightCube store 0x1fe12a0 (second, 7 slots) here. |
| LightDirectional | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightDirectional store 0x1fe0d08 (second, 7 slots) here. |
| LightPoint | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightPoint store 0x1fe0b28 (second, 7 slots) here. |
| LightSpot | 0x158 | m_pTable0158 | the class's second table (a second base's part) | The methods of LightSpot store 0x1fe0af0 (second, 7 slots) here. |
| LookAtTrigger | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of LookAtTrigger store 0x1faeb08 (unnamed, 2 slots) here. |
| LookAtTrigger | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of LookAtTrigger store 0x1daaa20 (unnamed, 1 slot), 0x1db5840 (unnamed, 2 slots), 0x1db5850 (unnamed, 2 slots) here. |
| LookAtTrigger | 0x150 | m_pTable0150 | the table of an object built in place here | The methods of LookAtTrigger store 0x1daaa20 (unnamed, 1 slot), 0x1f66fb0 (unnamed, 2 slots), 0x1faeb18 (unnamed, 2 slots) here. |
| MapMarker | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of MapMarker store 0x1daaa20 (unnamed, 1 slot), 0x1db0718 (unnamed, 2 slots), 0x1db0728 (unnamed, 2 slots) here. |
| PerspectivePuzzle | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of PerspectivePuzzle store 0x1da95e8 (unnamed, 2 slots), 0x1da95f8 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot) here. |
| PhysicsTestRay | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of PhysicsTestRay store 0x1daaa20 (unnamed, 1 slot), 0x1db5840 (unnamed, 2 slots), 0x1db5850 (unnamed, 2 slots) here. |
| PortraitLocation | 0x318 | m_pTable0318 | the table of an object built in place here | The methods of PortraitLocation store 0x1daaa20 (unnamed, 1 slot), 0x1db4ef0 (unnamed, 2 slots) here. |
| PortraitLocation | 0x340 | m_pTable0340 | the table of an object built in place here | The methods of PortraitLocation store 0x1daaa20 (unnamed, 1 slot), 0x1dc0728 (unnamed, 2 slots) here. |
| Prop | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of CharacterProp, Prop store 0x1fab960 (second, 7 slots), 0x1fadf88 (second, 7 slots) here. |
| Prop | 0x148 | m_pTable0148 | the table of an object built in place here | The methods of CharacterProp, Prop store 0x1daaa20 (unnamed, 1 slot), 0x1db4f10 (unnamed, 2 slots) here. |
| Quest | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of Quest store 0x1db7508 (unnamed, 5 slots), 0x1f9dfb8 (unnamed, 5 slots) here. |
| Quest | 0x160 | m_pTable0160 | the table of an object built in place here | The methods of Quest store 0x1daaa20 (unnamed, 1 slot), 0x1dbd2e0 (unnamed, 2 slots), 0x1dbd2f0 (unnamed, 2 slots) here. |
| Quest | 0x1F0 | m_pTable01F0 | the table of an object built in place here | The methods of Quest store 0x1daaa20 (unnamed, 1 slot), 0x1db4fe0 (unnamed, 2 slots), 0x1db4ff0 (unnamed, 2 slots) here. |
| Quest | 0x448 | m_pTable0448 | the table of an object built in place here | The methods of Quest store 0x1daaa20 (unnamed, 1 slot), 0x1db5840 (unnamed, 2 slots), 0x1db5850 (unnamed, 2 slots) here. |
| QuestRelay | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of QuestRelay store 0x1daaa20 (unnamed, 1 slot), 0x1db5860 (unnamed, 2 slots), 0x1db5870 (unnamed, 2 slots) here. |
| ResurrectionTower | 0x138 | m_pTable0138 | the table of an object built in place here | The methods of ResurrectionTower store 0x1daaa20 (unnamed, 1 slot), 0x1dc80a0 (unnamed, 2 slots), 0x1fa08b0 (unnamed, 2 slots) here. |
| ResurrectionTower | 0x4B0 | m_pTable04B0 | the table of an object built in place here | The methods of ResurrectionTower store 0x1daaa20 (unnamed, 1 slot), 0x1dc80a0 (unnamed, 2 slots), 0x1fa08b0 (unnamed, 2 slots) here. |
| ResurrectionTower | 0x4D8 | m_pTable04D8 | the table of an object built in place here | The methods of ResurrectionTower store 0x1daaa20 (unnamed, 1 slot), 0x1fa08a0 (unnamed, 2 slots), 0x1fa09d8 (unnamed, 2 slots) here. |
| ScaleAlpha | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of ScaleAlpha store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| SeeingStone | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SeeingStone store 0x200b490 (second, 43 slots) here. |
| SeeingStone | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of SeeingStone store 0x200b700 (unnamed, 3 slots) here. |
| SeeingStone | 0x150 | m_pTable0150 | the table of an object built in place here | The methods of SeeingStone store 0x200b718 (unnamed, 3 slots) here. |
| SeeingStone | 0x1B8 | m_pTable01B8 | the table of an object built in place here | The methods of SeeingStone store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| Sound | 0x138 | m_pTable0138 | the table of an object built in place here | The methods of Sound store 0x1dbbe48 (unnamed, 6 slots) here. |
| SpecialFX | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SpecialFX store 0x1dc13a0 (second, 7 slots) here. |
| SpecialFX | 0x140 | m_pTable0140 | the table of an object built in place here | The methods of SpecialFX store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| SpecialFXSeq | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SpecialFXSeq store 0x1dc14f8 (second, 7 slots) here. |
| SpecialFXSeq | 0x250 | m_pTable0250 | the table of an object built in place here | The methods of SpecialFXSeq store 0x1daaa20 (unnamed, 1 slot), 0x1db5840 (unnamed, 2 slots), 0x1db5850 (unnamed, 2 slots) here. |
| SpiderObject | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of SpiderObject store 0x1fa4718 (second, 43 slots) here. |
| SpiderObject | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of SpiderObject store 0x1fa4870 (unnamed, 38 slots) here. |
| SpiderObject | 0x7B0 | m_pTable07B0 | the table of an object built in place here | The methods of SpiderObject store 0x1dbbe48 (unnamed, 6 slots) here. |
| SpiderObject | 0x8C0 | m_pTable08C0 | the table of an object built in place here | The methods of SpiderObject store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| SpiderObject | 0x910 | m_pTable0910 | the table of an object built in place here | The methods of SpiderObject store 0x1daaa20 (unnamed, 1 slot), 0x1db1080 (unnamed, 2 slots), 0x1db1090 (unnamed, 2 slots) here. |
| StreamingStamp | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of StreamingStamp store 0x1daaa20 (unnamed, 1 slot), 0x1fa9cf0 (unnamed, 2 slots), 0x1fa9d40 (unnamed, 2 slots) here. |
| StreamingStampController | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of StreamingStampController store 0x1daaa20 (unnamed, 1 slot), 0x1dac070 (unnamed, 2 slots), 0x1dac080 (unnamed, 2 slots) here. |
| TeleportPoint | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of TeleportPoint store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| TravelPoint | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of TravelPoint store 0x1f6b030 (unnamed, 3 slots) here. |
| TriggerSpatialBase | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of TriggerSpatialBase, TriggerSpatialDims, TriggerSpatialShape store 0x1dc1218 (second, 2 slots), 0x1dc1650 (second, 2 slots), 0x1fad998 (second, 2 slots) here. |
| TriggerSpatialBase | 0x178 | m_pTable0178 | the table of an object built in place here | The methods of TriggerSpatialBase store 0x1daaa20 (unnamed, 1 slot), 0x1db5850 (unnamed, 2 slots) here. |
| UIEffectPreviewer | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of UIEffectPreviewer store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| VegetationPlacementOverridable | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of VegetationPlacementOverridable store 0x1dc8bf8 (second, 1 slot) here. |
| WeatherFXController | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of WeatherFXController store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| WindDamper | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of WindDamper store 0x1fb0170 (second, 2 slots) here. |
| WorldFocusPuzzle | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of WorldFocusPuzzle store 0x200d158 (second, 43 slots) here. |
| WorldFocusPuzzle | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of WorldFocusPuzzle store 0x200d2b0 (unnamed, 3 slots) here. |
| WorldFocusPuzzle | 0x170 | m_pTable0170 | the table of an object built in place here | The methods of WorldFocusPuzzle store 0x1daa9c0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa48 (unnamed, 2 slots) here. |
| WorldFocusPuzzle | 0x198 | m_pTable0198 | the table of an object built in place here | The methods of WorldFocusPuzzle store 0x1daaa20 (unnamed, 1 slot), 0x1dbd2e0 (unnamed, 2 slots), 0x1dbd2f0 (unnamed, 2 slots) here. |
| WorldMapNavMarker | 0x128 | m_pTable0128 | the table of an object built in place here | The methods of CWorldUICharacter, CWorldUICollectible, CWorldUIFactionMember and 14 more store 0x1daaa20 (unnamed, 1 slot), 0x1dc0468 (unnamed, 2 slots), 0x1dc05d0 (unnamed, 2 slots) here. |
| WorldModel | 0x128 | m_pTable0128 | the class's second table (a second base's part) | The methods of WorldModel store 0x1dc7330 (second, 7 slots) here. |
| WorldModel | 0x130 | m_pTable0130 | the table of an object built in place here | The methods of WorldModel store 0x1dc7490 (unnamed, 1 slot) here. |
| WorldNote | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of WorldNote store 0x1daa9d0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot), 0x1daaa28 (unnamed, 2 slots) here. |
| WorldPerspectivePuzzle | 0x120 | m_pTable0120 | the table of an object built in place here | The methods of WorldPerspectivePuzzle store 0x200d028 (unnamed, 3 slots) here. |
| WorldPuzzleDoor | 0x120 | m_pTable0120 | the class's second table (a second base's part) | The methods of WorldPuzzleDoor store 0x1f78a88 (second, 43 slots) here. |
| WorldUIInteractable | 0x158 | m_pTable0158 | the table of an object built in place here | The methods of CWorldUICharacter, CWorldUICollectible, CWorldUIFactionMember and 10 more store 0x1dc0488 (unnamed, 2 slots) here. |
| WorldUIInteractable | 0x180 | m_pTable0180 | the table of an object built in place here | The methods of CWorldUICharacter, CWorldUICollectible, CWorldUIFactionMember and 10 more store 0x1dc0478 (unnamed, 2 slots) here. |
| WorldUIInteractionPoint | 0x1D0 | m_pTable01D0 | the table of an object built in place here | The methods of WorldUIInteractionPoint store 0x1daa9a0 (unnamed, 2 slots), 0x1daa9b0 (unnamed, 2 slots), 0x1daaa20 (unnamed, 1 slot) here. |
| WorldUIRegionPoint | 0x2A0 | m_pTable02A0 | the table of an object built in place here | The methods of WorldUIRegionPoint store 0x1daaa20 (unnamed, 1 slot), 0x1dc0488 (unnamed, 2 slots), 0x1dc0718 (unnamed, 2 slots) here. |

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

Refused (13):

- AISpawnVolume:SetDirectionBackFront: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetDirectionFrontBack: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetDirectionLeftRight: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetDirectionRightLeft: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetLayoutColumns: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AISpawnVolume:SetLayoutRows: 1 argument(s) and 0 result(s); a setter has 2 and 0
- AIStimulusEmitterPersistent::GetEnabled +0x140: its method returns whether a i64 field is nonzero, which is no flag byte
- AISpawnerAmbientSet:SetAIToSpawn: 3 argument(s) and 0 result(s); a setter has 2 and 0
- CCharacter+0x2500: its setters' methods name it ['m_fMinHealthPct']; ['m_fMinHealth'], from the other rules, stays
- AISpawnerAmbientSet+0x244: ['m_nCount', 'm_nSpawnCount'] / ['uint16'] disagree
- AISpawnerAmbientSet+0x2D8: ['m_nAutoNodeTag', 'm_nAutoNodeTagRecord'] / ['uint64'] disagree
- BaseClass+0xf0: no class on its line owns the offset
- NPC::IsInfighting +0x2ce8 -> +0xa60: its method returns whether a i64 field is nonzero, which is no flag byte
