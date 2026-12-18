# Multiplayer Independence — Technical Audit and Implementation Plan

Base: `v1.0.0.3`
Target: `v1.0.0.4`
Status: CI baseline fixed; state ownership audit complete; per-layer runtime implementation next.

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

## Baseline CI result (18 December 2026)

The GitHub Actions run triggered by commit `db13d01d7a4d6a40611c01c1f471ccac817a0106` completed with **454 tests run, 1 failure and 5 skipped**. The failure is outside multiplayer:

- Test: `tests/test_v1001.py::CharacterLayers::test_style_packs_have_new_layers`
- Missing asset: `assets/packs/gercekci/pc_beard_full_down.png`
- The base asset `assets/sprites/pc_beard_full_down.png` exists, but the corresponding style-pack asset is absent from the branch tree.
- The multiplayer tests in that run, including the existing layer-follow behavior test, passed. That does not validate the requested independent-layer behavior.

This is a pre-existing CI baseline failure, not caused by the multiplayer audit. Do not weaken or skip the asset test to make CI green; inspect the style-pack generation/packaging pipeline and restore the correct generated asset set.

## Implementation sequence

1. Establish and fix the CI baseline asset-generation issue without changing test expectations.
2. Inventory every state field and update path that depends on the active layer: world, wildlife, bosses, projectiles, NPCs, drops, hazards, timers, chunk residency, actor interactions and save serialization.
3. Introduce a per-layer runtime context. Actors on the same layer share one context; actors on different layers select separate contexts. Keep world persistence shared at the world-save boundary.
4. Refactor layer transitions and actor switching to select contexts without moving the other actor.
5. Refactor network state, layer notifications and chunk deltas to use the guest's active context while retaining the Host's own context.
6. Add regression tests for independent movement, independent layer transitions, same-layer sharing, cross-layer isolation, chunk residency and reconnect/save restoration.
7. Run the full unit suite and multiplayer socket tests. Only then proceed to Android device testing and release packaging.

No gameplay code has been changed as part of this audit update.


## Layer-state ownership inventory (18 December 2026)

The source audit confirms that layer ownership is broader than the active world pointer. The following state must be considered before an actor can switch runtime contexts safely.

| State | Current owner / evidence | Required ownership |
|---|---|---|
| World, depth, surface/layer cache | `UndergroundMixin`; `world`, `depth`, `layers`, `_layer_saves` | World-wide layer registry; each actor selects one active layer context |
| Wildlife and carcasses | `AnimalManager` in `Game.animals`; `update_guests` also runs guest survival but does not update an independent wildlife manager | Per-layer manager; same-layer actors share it |
| Bosses | `BossMixin` stores `self.bosses`; combat targets nearest actor | Per-layer boss list and encounter timers |
| Projectiles | `CombatMixin` stores `self.projectiles`; projectile collision reads active world and animals | Per-layer projectile list |
| NPCs and village simulation | `VillageMixin` stores `active_npcs`; village records and persistent structures are partly attached to surface/world data | Active NPC simulation per layer; village persistence remains tied to its owning world/surface records |
| Drops | Stored on each `World.drops`; guest pickup reads current world | Naturally layer-local with the World, but packet snapshots must use the actor's world |
| Hazards and underground timers | `_collapse`, `_wall_hp`, `_gas_t`, `_drip_t`, `_portal_t`, `_lava_t`, `_flood` and similar mixin fields | Per-layer where they describe a layer; player-specific cooldown/warning state stays with the actor |
| Farming and crops | Farming update explicitly selects `surface` in some paths; crop data is world-object data | Keep surface-only rules explicit; do not accidentally tick surface farming for an underground actor |
| Wildfire | Fire state is attached to `World.__dict__['fires']` | Per-world, already naturally isolated if correct world is selected |
| Chunk residency and deltas | `ensure_chunks` runs for the active player; network host sends chunks from `g.world` around guest coordinates | Ensure chunks independently for every active actor's selected world; send deltas from the matching world |
| Time, day, seasons, global progression | `Game.time`, `day`, `play_time`, season/progression mixins | Explicitly world-global unless design requires otherwise; must not advance once per active layer |
| Player inventory, health, movement, equipment | Existing `PER_PLAYER` actor state | Remain per actor |
| Save/reconnect | `guest_dump` currently records player/inventory/combat/health/crafting but not an independent layer runtime | Persist actor layer/depth/coordinates and the world's per-layer runtime state |

### Additional implementation hazards

- `Game.update()` is currently a single-world tick. Simply adding a second runtime object will not update a remote layer; the simulation scheduler must tick each active layer exactly once per frame (or at a bounded fixed cadence), independent of how many actors share it.
- The Host's global clock and world progression must not advance once per layer. Layer ticks need a separate entry point that advances only layer-bound systems.
- `_send_state()` currently serializes wildlife, drops, bosses, projectiles and NPCs from the Host's active context. The protocol needs a per-layer snapshot keyed by depth/runtime identity; a guest on another layer must not receive the Host layer's entities.
- `_send_world()` currently pairs the guest's coordinates with the Host's `g.world`. This is a confirmed cross-layer synchronization defect once independent transitions are enabled.
- Client-side `apply_layer()` clears local wildlife, bosses and drops. A robust reconnect/layer packet must deliver a complete snapshot for the destination layer, not only its terrain overrides.
- `guest_dump()` and `_load_guest_state()` do not currently persist depth. This must be fixed together with the layer runtime, not as an isolated field addition.
- Pet ownership and movement need an explicit rule when owner and pet are on different layers. The initial safe behavior should keep pets with their owner and serialize them with the owning layer context; do not duplicate a pet between layer managers.

## Next implementation slice

1. Add focused regression tests for current failing behavior and the required independent transitions. Keep the tests deterministic and isolate world mutation.
2. Introduce a small `LayerRuntime` abstraction and explicit actor-to-runtime association without changing global time semantics.
3. Move only state proven to be layer-bound in the first pass: world/depth, wildlife, bosses, projectiles, active NPCs and layer hazard timers. Keep actor-owned state in `PER_PLAYER`.
4. Add a single scheduler that updates each active runtime once, then update network snapshots to select the guest's runtime.
5. Extend save/reconnect data with the actor's runtime depth and coordinates, and test round trips before changing the wire protocol further.
