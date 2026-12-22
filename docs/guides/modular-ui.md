# Modular UI guide

EzQt_App v5.3.0 introduced a modular UI system that lets you enable or disable core
components (the left menu and the settings panel) using a fluent builder API.

## 🔧 The builder pattern

UI construction is decoupled from class instantiation. Call `.build()` explicitly
to generate the layout:

```python
from ezqt_app import EzQt_App

# Standard initialization — menu and settings panel both enabled
window = EzQt_App().build()
```

<div class="ez-window ez-window--picture" markdown>

![Window with the menu on the left and the settings button at the top](../assets/window/theme-blue-gray-light.png#only-light){ width="940" height="560" loading="lazy" }
![Window with the menu on the left and the settings button at the top](../assets/window/theme-blue-gray-dark.png#only-dark){ width="940" height="560" loading="lazy" }

</div>

The pictures of this page follow the light or dark mode of the site. The
[project generator](../examples/index.md#build-your-own-project) writes the code and
the configuration of each layout.

## 🎛️ Disabling components

### Disabling the left menu

```python
# Application window without the left sidebar
window = EzQt_App().no_menu().build()
```

<div class="ez-window ez-window--picture" markdown>

![Window without a menu](../assets/window/layout-no-menu-light.png#only-light){ width="940" height="560" loading="lazy" }
![Window without a menu](../assets/window/layout-no-menu-dark.png#only-dark){ width="940" height="560" loading="lazy" }

</div>

### Disabling the settings panel

```python
# Application window without the right settings panel
window = EzQt_App().no_settings_panel().build()
```

<div class="ez-window ez-window--picture" markdown>

![Window with a menu and no settings button](../assets/window/layout-no-settings-light.png#only-light){ width="940" height="560" loading="lazy" }
![Window with a menu and no settings button](../assets/window/layout-no-settings-dark.png#only-dark){ width="940" height="560" loading="lazy" }

</div>

### Combining options

Chain methods to create a minimal shell with only the header and content area:

```python
window = (
    EzQt_App()
    .no_menu()
    .no_settings_panel()
    .build()
)
```

<div class="ez-window ez-window--picture" markdown>

![Window with only the header, the page and the bottom bar](../assets/window/layout-content-light.png#only-light){ width="940" height="560" loading="lazy" }
![Window with only the header, the page and the bottom bar](../assets/window/layout-content-dark.png#only-dark){ width="940" height="560" loading="lazy" }

</div>

## 🏗️ Implementation details

### Null object pattern

When a component is disabled, `EzQt_App` injects a null object implementation
(e.g., `NullMenuContainer`, `NullSettingsPanel`). These objects:

- Satisfy the internal protocols and contracts.
- Occupy 0 px of space in the layout.
- Perform no-op operations for method calls.

This ensures that services (Translation, Theme, etc.) can still interact with
these components without requiring `if window.ui.menu_container is not None`
checks throughout the codebase.

### Backward compatibility

Calling `show()` on an instance where `.build()` has not been called will
trigger `build()` automatically. However, calling `.build()` explicitly is
strongly recommended for clarity and to enable the modular options.

```python
# Legacy style (still works — build() is triggered implicitly by show())
window = EzQt_App()
window.show()
```

!!! warning "Implicit build is deprecated"
    Relying on `show()` to trigger `build()` will be removed in a future
    version. Always call `.build()` explicitly.

## ➡️ See also

- [API Reference — Application Layer](../api/reference/application.md) — `EzQt_App` full API
- [Getting Started](../getting-started.md) — step-by-step first app
- [Examples](../examples/index.md) — copy-paste snippets
