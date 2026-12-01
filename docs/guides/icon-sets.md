# Icon sets

ezqt_app loads icons from icon sets such as Lucide, Material Symbols or
Material Design Icons on demand, as a JavaScript project does with an icon
package. Only the icons you use are read, and each one is drawn as a vector:
it stays sharp at any size and screen density, in any color.

The sets use the [Iconify](https://iconify.design/) JSON format, so more than
200 sets work the same way. Browse them at
<https://icon-sets.iconify.design/>.

## 🚀 Use an icon

An icon is named `"<set>:<icon>"`, as on the Iconify site.
[Lucide](https://lucide.dev/icons/) is bundled with ezqt_app and works
without any setup:

```python
from ezqt_app.shared.resources import get_icon

button.setIcon(get_icon("lucide:house"))             # black
button.setIcon(get_icon("lucide:settings", "#E6E6E6"))  # in a color
```

To follow the light and dark themes, wrap the icon in `ThemeIcon`:

```python
from ezqt_widgets import ThemeIcon

icon = ThemeIcon(get_icon("lucide:bell"), theme="dark")
```

Menu entries accept the name directly:

```python
window.add_menu("Home", "lucide:house")
```

`get_icon` raises `IconNotFoundError` when the set or the icon does not
exist, and `ValueError` when the name is not `"<set>:<icon>"`.

!!! tip "Autocompletion"
    `get_icon` is typed with the names of the bundled Lucide icons, so your
    editor suggests them as you type `"lucide:`.

## ➕ Add another set

```bash
ezqt-app icons add material-symbols mdi
ezqt-app icons list
```

`icons add` downloads each set into `bin/iconsets/<set>.json`, with its author
and license in `bin/iconsets/<set>.info.json`. Network access is needed only
for this command; the application reads the local file.

```python
get_icon("material-symbols:settings-outline")
get_icon("mdi:account-circle")
```

| Set                | Prefix             | Icons  | License    | Size   |
| :----------------- | :----------------- | :----- | :--------- | :----- |
| Lucide (bundled)   | `lucide`           | 2 200  | ISC        | 0.7 MB |
| Material Symbols   | `material-symbols` | 16 500 | Apache-2.0 | 8.5 MB |
| Material Design    | `mdi`              | 7 400  | Apache-2.0 | 3.5 MB |

## 📦 Ship only the icons you use

A set file holds every icon of the set. To ship only the icons your
application uses, list them in `app.config.yaml`:

```yaml
icons:
  embed:
    - lucide:house
    - material-symbols:settings-outline
```

`ezqt-app build-assets` (and `init()`) then copies them into
`bin/app_iconsets.json`, which `get_icon` reads first. A frozen application
(PyInstaller…) that ships this file needs neither `bin/iconsets/` nor the sets
bundled with ezqt_app. The build fails on an icon that does not exist, so a
typo shows up before the application runs.

The lookup order is:

1. `bin/app_iconsets.json` — icons listed in `icons.embed`;
2. `bin/iconsets/<set>.json` — sets added with `ezqt-app icons add`;
3. the sets bundled with ezqt_app (Lucide).

!!! note "watch-assets"
    `watch-assets` does not watch `app.config.yaml`. Run `build-assets` after
    changing `icons.embed`.

## ⚖️ Licenses

Each set keeps its own license, written by `icons add` in
`bin/iconsets/<set>.info.json`. Lucide is under the ISC license (with some
icons under MIT, from Feather); its text ships in
`ezqt_app/resources/iconsets/LICENSE.lucide.txt`. Material Symbols and
Material Design Icons are under Apache-2.0. These licenses allow commercial
use, and ask you to keep the license notice with the icons you distribute.

## ➡️ See also

- [Qt resources pipeline](resources.md) — `build-assets` and `bin/`
- [CLI](../cli/index.md#ezqt-icons-add) — `icons add` and `icons list`
