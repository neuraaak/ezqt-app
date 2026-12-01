# Examples

Self-contained, copy-paste snippets for the most common **EzQt App** workflows.

!!! tip
    All examples assume the package is installed: `pip install ezqt-app`

## 🚀 Bootstrap and launch

Minimal application lifecycle — the complete runnable skeleton:

```python
import sys
from ezqt_app import EzApplication, EzQt_App, init

init(mk_theme=True)
app = EzApplication(sys.argv)
window = EzQt_App().build()
window.show()
sys.exit(app.exec())
```

## 💡 Bootstrap with options

Control what gets generated during initialization:

```python
from ezqt_app import init

# Generate all assets (theme, config, translations) with verbose output
summary = init(mk_theme=True, verbose=True)
print(summary)

# Place generated assets under binaries/ instead of the default bin/
summary = init(bin_path="binaries")
```

## 💡 Add pages to the app shell

Register menus at startup to populate the sidebar:

```python
import sys
from ezqt_app import EzApplication, EzQt_App, init

init()
app = EzApplication(sys.argv)
window = EzQt_App().build()

home_page = window.add_menu("Home", "home")
settings_page = window.add_menu("Settings", "settings")
analytics_page = window.add_menu("Analytics", "analytics")

window.refresh_theme()
window.show()
sys.exit(app.exec())
```

## 💡 Access app icons and images after bootstrap

`AppIcons` and `AppImages` list your own files from `bin/icons/` and
`bin/images/`. Build them before launching the application:

```bash
ezqt-app build-assets   # or: ezqt-app watch-assets
```

```python
from ezqt_app import init
from ezqt_app.shared.resources import AppIcons, AppImages

init()

icon_path = AppIcons.my_icon   # ":/icons/my-icon.png"
logo_path = AppImages.my_logo  # ":/images/my-logo.png"
```

!!! warning "Assets not built yet"
    If the assets were never built, a top-level import of `AppIcons` or
    `AppImages` captures `None` on the first run, before `init()` builds them.
    Run `ezqt-app build-assets` first, or access symbols through the module
    object:

    ```python
    from ezqt_app.shared import resources

    init()
    icon_path = resources.AppIcons.my_icon  # always resolves to the live value
    ```

## 💡 Change language at runtime

Switch the application language programmatically:

```python
from ezqt_app.services.translation import change_language_by_code

# Switch to French
change_language_by_code("fr")

# Switch back to English
change_language_by_code("en")
```

## 💡 Disable auto-translation

Keep local `.ts` support while disabling external API calls:

```python
window = EzQt_App().build()
window.enable_auto_translation(False)
window.show()
```

## 💡 Apply a custom theme

All `.qss` files under `bin/themes/` are loaded automatically — no file name
needs to be passed explicitly:

```python
import sys
from ezqt_app import EzApplication, EzQt_App, init

init()
app = EzApplication(sys.argv)
window = EzQt_App().build()  # themes loaded from bin/themes/ automatically
window.show()
sys.exit(app.exec())
```

## 💡 Read configuration at runtime

```python
from ezqt_app.services.config import get_config_service

config = get_config_service().load_config("app")
theme = config["settings_panel"]["theme"]["default"]
language = config["settings_panel"]["language"]["default"]
```

!!! warning "Strict validation applies"
    Config payloads are validated with strict schemas when saved, and core runtime
    loading paths also validate known sections. Keep keys aligned with the shipped
    config contracts.

## 💡 Full app with pages and language switch

```python
import sys
from ezqt_app import EzApplication, EzQt_App, init
from ezqt_app.services.translation import change_language_by_code


class MyApp:
    def __init__(self):
        init(mk_theme=True, verbose=False)
        self.app = EzApplication(sys.argv)
        self.window = EzQt_App().build()

        self.window.add_menu("Dashboard", "dashboard")
        self.window.add_menu("Reports", "reports")
        self.window.add_menu("Settings", "settings")

        change_language_by_code("fr")

    def run(self) -> int:
        self.window.show()
        return self.app.exec()


if __name__ == "__main__":
    app = MyApp()
    sys.exit(app.run())
```

## ➡️ Related

- [Getting Started](../getting-started.md) — step-by-step first app tutorial
- [API Reference](../api/index.md) — full service and widget documentation
- [CLI Reference](../cli/index.md) — all `ezqt` commands
- [QSS style guide](../guides/style-guide.md) — theme and widget styling
