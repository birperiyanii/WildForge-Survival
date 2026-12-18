# WildForge Open-Source Integration Research

Date: 2026-12-18

This document records candidate projects only. No third-party code is integrated by this research note. Every dependency must be pinned to a reviewed release/commit, checked for transitive licenses, tested in the target Android build, and documented in a third-party notices file before shipping.

## Candidate projects

### 1. Multiplayer backend: Nakama
- Repository: https://github.com/heroiclabs/nakama
- License in repository: Apache-2.0.
- Relevant capabilities: accounts/authentication, storage, social features, real-time and turn-based multiplayer, server-authoritative game logic.
- Fit: strong backend candidate for room/session management, player permissions, reconnect flows, and cross-platform services.
- Constraint: this is a separately hosted game backend, not a drop-in Python/Kivy library. Validate SDK availability and protocol compatibility for the current client before selecting it. A free self-hosted server still needs compute, bandwidth, operations, and hosting; the software license does not make hosting free.

### 2. Multiplayer framework: Colyseus
- Repository: https://github.com/colyseus/colyseus
- License in repository: MIT.
- Relevant capabilities: authoritative Node.js game server, rooms, matchmaking, real-time state synchronization, reconnection support.
- Fit: candidate if WildForge adopts a small TypeScript server service.
- Constraint: current documented client SDK list does not show a first-party Python/Kivy SDK. A custom Python client adapter or a platform architecture change would be required. Colyseus Cloud is a paid optional service; self-hosting is possible but still incurs infrastructure costs.

### 3. Cloud save client: Supabase Python
- Repository: https://github.com/supabase/supabase-py
- License in repository: MIT.
- Relevant capabilities: Python client for Supabase Auth, Postgres/PostgREST, Storage, Functions, and Realtime.
- Fit: candidate for account identity, cloud save metadata, save-file upload/download, and backup manifests.
- Constraint: SDK main branch currently describes v3 as early development; evaluate the stable supported branch/release for production. Never embed service-role secrets in the APK. Enforce per-user/per-world authorization with database policies and server-side validation.

### 4. iOS packaging path: Kivy iOS
- Repository: https://github.com/kivy/kivy-ios
- License in repository: MIT.
- Relevant capabilities: toolchain for compiling Python/Kivy dependencies and creating Xcode projects for iOS.
- Fit: useful evidence that the current Kivy codebase may have a route to iOS without an immediate engine rewrite.
- Constraint: requires macOS and Xcode; native dependencies need compatible recipes. This does not solve Windows/macOS/Web packaging by itself.

### 5. Existing engine: Kivy
- Repository: https://github.com/kivy/kivy
- License in repository: MIT.
- Fit: preserve and improve the current Android renderer/UI where practical; evaluate dependency and platform constraints before migration.

## Preliminary architecture recommendation

- Keep the current game simulation and save schema independent from the network transport.
- Introduce a versioned multiplayer protocol and a server-authoritative permission/validation layer.
- Evaluate Nakama first for backend capabilities; compare Colyseus if a focused real-time room server is preferable.
- Evaluate Supabase separately for account-linked cloud backup. Do not assume Supabase is a suitable authoritative real-time game host.
- Prototype one small vertical slice (login, create/join a test world, move two players independently across layers, reconnect, persist/restore) before committing to a backend.
- Preserve offline single-player operation if cloud services are unavailable.
- For cloud-save conflicts, use immutable revision IDs, checksums, timestamps plus explicit conflict handling; do not silently overwrite a newer world.
- Treat downloaded mods as untrusted. Prefer declarative data/config mods; do not execute arbitrary Python code from mods inside the game process. Use an explicit permission manifest, compatibility checks, signatures/hashes, and a restricted format/runtime.

## Hosting and free-tier caveat

A free software license and a provider's free tier are different things. Supabase's published Free plan has quotas and may pause inactive projects; it is suitable for prototyping and modest backup workloads, not a guarantee of permanently available, unlimited game hosting. Recheck provider terms and quotas before public launch. Real-time multiplayer hosting requires a continuously reachable server or a peer-to-peer fallback, and free tiers can change.

## Required gate before integration

1. Confirm exact release/commit and all direct/transitive licenses.
2. Check security advisories, maintenance activity, and supported runtime versions.
3. Build a minimal isolated prototype; do not replace the existing multiplayer path yet.
4. Add automated tests for disconnect/reconnect, layer separation, authorization, save conflicts, and offline fallback.
5. Measure APK size, memory, latency, bandwidth, and Android compatibility.
6. Record third-party notices and rollback instructions.
