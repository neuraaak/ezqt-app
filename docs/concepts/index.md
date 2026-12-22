# Concepts

Design rationale, architectural decisions, and background understanding for `ezqt-app`.

!!! abstract "About this section"
    These pages explain _why_ `ezqt-app` works the way it does.
    They are not instructions — for task-oriented help, see [User Guides](../guides/index.md).

## 🧠 Available topics

| Concept                            | Description                                  |
| :--------------------------------- | :------------------------------------------- |
| [Architecture](../architecture.md) | Layer dependency graph and import boundaries |

## 🎯 Main components

EzQt-App is organized around architectural modules:

### Domain module

- **`domain/ports`** — service contracts (protocols)
- **`domain/models`** — typed domain models and constants
- **`domain/results`** — typed initialization/result payloads

### Services module

- **`services/bootstrap`** — initialization sequence and options
- **`services/config`** — configuration load/save/path resolution
- **`services/settings`** — mutable app/gui settings state
- **`services/translation`** — language manager, helpers, auto-translation
- **`services/ui`** — UI orchestration services (theme/menu/panel/window)

### Widgets module

- **`widgets/core`** — application containers (`EzApplication`, `SettingsPanel`, etc.)
- **`widgets/extended`** — extended reusable controls

Each module is documented in the [API reference](../api/index.md).
