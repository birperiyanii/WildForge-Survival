# Multiplayer Independence — Technical Audit and Implementation Plan

Base: `v1.0.0.3`
Target: `v1.0.0.4`
Status: Audit complete; implementation not yet changed.

## Confirmed constraints in the current code

- `game/actors.py` swaps player-specific values through `PER_PLAYER`, but the active `world` and `depth` are not actor-specific. The world, depth, wildlife and most simulation state are shared.
- `game/underground_play.py::change_depth` explicitly blocks a guest from changing layers unless within six tiles of the Host. It then moves the Host and guest together.
- The same method moves all guest player coordinates whenever the Host changes layer.
- `game/net/session.py::on_layer_change` only detects the Host's depth change and sends a single shared layer transition.
- `game/net/session.py::_send_world` reads the Host's active world and depth while centering chunk updates on the guest. That cannot represent a guest who is on another layer.
- `game/net/client_game.py::apply_world` ignores world packets whose depth differs from the client's current depth.
- Current tests explicitly assert that the guest follows the Host's layer and cannot independently change layer.

## Required behavior

1. Host and guest may move independently, including far beyond the previous six-tile interaction range.
2. Either player may enter or leave an underground layer without moving the other.
3. Players on the same layer must observe the same modified world objects and terrain.
4. Players on different layers must receive updates for their own active layer, without cross-layer object or terrain corruption.
5. Chunk loading must follow both active players, including when they are far apart or on different layers.
6. Trading/healing may remain proximity-gated; ordinary movement and layer transitions must not be.
7. Reconnect and save data must preserve each player's own position and active layer.

## Architectural work required before changing behavior

A simple addition of `depth` and `world` to the actor swap list is insufficient: wildlife, bosses, projectiles, NPCs, drops, layer timers and other simulation state are currently shared. It could make visuals appear independent while allowing the wrong layer's simulation to run.

Implement a per-layer runtime context shared by all actors currently on that layer. The context should own at least the active `World`, depth, wildlife manager, layer-bound NPC/boss/projectile state and other simulation state proven to be layer-local. Actor switching selects the runtime context for that actor's layer. Same-layer players share the same runtime; different-layer players use different contexts.

Network messages must carry the guest's layer and position independently. Host-to-guest state and chunk snapshots must be generated from the guest's runtime context, while remote-avatar metadata reports each actor's own layer. Chunk residency must be maintained for every active player/runtime.

## Tests to add before declaring completion

- Guest changes layer while Host remains on surface.
- Host changes layer while guest remains on surface.
- Both players occupy different underground depths.
- Both players independently return to surface.
- Same-layer players see the same placed/removed objects.
- Different-layer terrain/object updates do not leak across layers.
- Players can separate by thousands of pixels without forced teleportation or collision corrections caused by the other player.
- Each player's chunks remain loaded while the other player moves far away.
- Disconnect/reconnect preserves the guest's own depth, coordinates, inventory and equipment.
- Save/reload restores both the Host's and guest's independent layer/position state.

## Current status

No multiplayer implementation changes have been made yet. The current behavior is intentionally documented as a confirmed incompatibility with the approved requirements. The architecture must be refactored and covered by regression tests before the feature is considered complete.
