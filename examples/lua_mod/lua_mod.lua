-- lua_mod.lua: the mod runs this file in the game, and runs it again each time you save it.
-- All there is to call is listed in the SDK's folder lua/library: an editor that knows Lua completes the names from it.

Mod.Log("hello from the game's own Lua")

local LastHealth = -1

function Mod.Update()                           -- ten times a second
    local Player = System:GetPlayer()
    if Player == GameBase.None then             -- an object that is not there is None, never nil: no level is loaded
        return
    end
    local Health = Player:GetHealth()
    if Health ~= LastHealth then
        LastHealth = Health
        Mod.Log(Player, "has", Health, "health of", Player:GetHealthMax())
    end
end

-- To try, take the dashes away from one of these and save:
-- System:GetPlayer():SetVisible(false)         -- true brings the player back
-- System:AdvanceTimeOfDay()
-- Mod.List("Weather/Types")                    -- the names of a category's records, into lua_mod.log
