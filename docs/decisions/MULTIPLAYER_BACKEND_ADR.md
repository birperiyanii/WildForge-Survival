# Architecture Decision: Multiplayer Backend Selection

Date: 2026-12-18
Status: Accepted for prototype; production adoption is conditional on validation.

## Decision

Use **Nakama as the first multiplayer-backend prototype** for WildForge. Do not integrate Colyseus into the production game at this stage.

## Why Nakama is the better first fit

1. WildForge's current client is Python/Kivy. Nakama exposes backend APIs over standard network protocols, so a thin Python client adapter can be implemented without adopting a Node.js/TypeScript game-server stack in the client.
2. The required scope extends beyond room state synchronization: player identity, permissions, authoritative validation, reconnects, persistent storage, and cross-platform accounts are all relevant. Nakama provides a broader game-backend feature set for this scope.
3. Nakama's server-side runtime and authoritative match model are a better starting point for validating world ownership, guest permissions, player separation, and anti-cheat rules.
4. Colyseus remains a valid alternative if the prototype shows that its room/state synchronization model is materially simpler or more performant for WildForge. Its Node.js/TypeScript server and lack of a first-party Python/Kivy client make it a less direct first choice today.

## Important constraints

- This is a prototype selection, not approval for immediate production migration.
- Nakama's server software is open source under Apache-2.0, but operating a publicly reachable server is not automatically free. A provider's free tier may have sleep, bandwidth, compute, or usage limits. Do not promise unlimited or permanent free hosting.
- No service-role key, database administrator credential, or private server secret may be embedded in the APK.
- The client must treat the server as authoritative for permissions and shared world mutations.
- Offline single-player must continue to work without a backend connection.
- Evaluate the exact Nakama client protocol/SDK compatibility for Python/Kivy and Android before implementation. If no maintained compatible SDK meets requirements, implement a small, tested adapter over supported APIs rather than adding an unmaintained dependency.

## Prototype acceptance criteria

Build a separate, disposable test environment and prove:

1. Two Android clients can authenticate and join one private test world.
2. Host and guest can move independently and occupy different vertical layers.
3. Neither player's movement forces the other to move or change layers.
4. World owner and guest permissions are enforced server-side.
5. Disconnect/reconnect restores the correct player and world state.
6. Save revisions are conflict-safe; no silent overwrite of newer data.
7. The game remains playable offline when the backend is unavailable.
8. Latency, bandwidth, memory, and APK-size overhead are measured on real Android devices.
9. Automated unit and integration tests cover the protocol and authorization boundaries.

## Rollback

Keep the current multiplayer implementation intact behind an adapter/interface. Do not delete or replace it until the Nakama prototype passes the acceptance criteria and a migration plan is reviewed.

## Colyseus fallback

Keep https://github.com/colyseus/colyseus as a benchmark/fallback candidate. Reconsider it if Nakama's client integration, operational footprint, or real-time performance proves unsuitable.
