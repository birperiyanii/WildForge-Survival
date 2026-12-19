# WildForge Development Roadmap

Base: `v1.0.0.3.1` (preserved; never modify this tag or its release artifacts)
Target update: `v1.0.0.3.3`
Working branch: `fix/world-generation-v1.0.0.3`

## Owner-approved decisions

- Work in a separate Git branch; keep the original release untouched.
- Use patch-style versions: v1.0.0.4, v1.0.0.5, and so on.
- Platform priority: Android, Windows, macOS, iOS, Web.
- Analyze the current engine first; migrate incrementally only if evidence justifies it.
- Multiplayer hosting must use free infrastructure. Do not create paid services or incur charges. Document free-tier limits and operational constraints.
- Implement granular multiplayer permissions.
- Support both shared and personal map markers.
- Support in-game mod discovery plus external mod sources, with validation and compatibility checks.
- Add cloud backup.
- Keep modded and unmodded worlds isolated.
- Prepare a test build at each development milestone where the available CI/build infrastructure permits it.
- Automate builds for every platform that can be built reliably.
- Make technical implementation decisions autonomously while preserving the approved game design and reporting material architectural trade-offs.

## Safety and release rules

1. Do not modify the `v1.0.0.3` or `v1.0.0.3.1` tags or their release artifacts.
2. Do not delete or overwrite player worlds, save files, credentials, signing keys, or user data.
3. Keep changes isolated to this branch until verified.
4. Run focused tests after each change and the full regression suite at milestone boundaries.
5. A feature is not complete until its tests pass; distinguish automated checks from real-device verification.
6. Do not publish an unverified build as stable.
7. Do not introduce paid infrastructure, subscriptions, or external spending.
8. Preserve backward compatibility for existing saves; add migrations and backups before changing save schemas.
9. Do not claim Android/iOS/macOS/Web compatibility until the platform-specific build and runtime checks pass.

## Milestone order

1. Baseline audit: world generation, deterministic seeds, chunk streaming, save/load integrity. Avoid changing working code without a reproducible defect.
2. Multiplayer independence: independent coordinates and underground layers, chunk residency for both players, permissions, reconnect and save consistency.
3. Bag inventory and inventory UI.
4. Crafting stations, batch crafting, queue behavior.
5. Equipment textures, structure variants and rotation.
6. Map markers, compass and navigation.
7. UI layout and readability.
8. In-game mod manager and mod isolation.
9. Cross-platform engine and packaging feasibility; incremental migration only if justified.
10. Cross-platform multiplayer.
11. Regression, performance, device testing and release preparation.

## v1.0.0.3.3 implementation status

- Baseline world-generation/save audit completed; no world-generation rewrite was justified.
- Independent multiplayer layer handling is implemented; the guest chunk-loading import defect was fixed.
- Bag inventory, crafting queues/stations, equipment, markers and responsive UI already exist in the base code.
- The in-game mod manager supports data-only items, recipes, verified PNG assets, HTTPS catalogs, and world-pinned manifests; three built-in sample mods can be installed and toggled.
- Full regression and Android emulator launch checks gate APK publication in GitHub Actions. Real-device verification remains a separate check. Modded multiplayer remains disabled until peers can verify identical mod data.

## Reporting format

At each milestone record: files changed, behavior changed, tests run and results, CI/build status, known limitations, and the next milestone. If a real device or external service is unavailable, explicitly mark that verification as pending.
