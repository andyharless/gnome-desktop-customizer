# Show Real Path (Files and desktop icons)

A right-click menu item that shows a path with every symlink resolved, the same as `realpath`, with a **Copy** button. It's useful when your desktop or folders are full of symlinks and you want to know where something actually lives.

Tested on Ubuntu 22.04.5, GNOME 42.9, Nautilus 42.6, Desktop Icons NG (DING), Wayland.

## What you get

| Where you right-click | Menu entry | Provided by |
|---|---|---|
| A single folder icon in Files | **Show Real Path** | nautilus-python extension |
| Empty space inside an open folder in Files | **Show Real Path** (for the current folder) | nautilus-python extension |
| One or more desktop icons, files or folders | **Scripts → Show Real Path** | Nautilus script |

The dialog shows the resolved path. If you reached it through a symlink, it also shows the path you used:

```
/home/you/apps

(opened as /home/you/Desktop/apps)
```

**Copy** copies only the resolved path. With several desktop icons selected, it copies one path per line.

## Why two mechanisms

- **Files** loads nautilus-python extensions. They can add top-level menu items and choose when to show them, for example only for a single folder.
- **The desktop** is drawn by the DING extension, not by Files, and it doesn't load nautilus-python extensions. Its icon menu does include a **Scripts** submenu that runs executables from `~/.local/share/nautilus/scripts`, passing the selected paths as arguments. A script can't hide itself depending on what was clicked, so it handles any item, files included.

The script also appears under **Scripts** in Files. That's harmless, but it duplicates the folder entry there.

## Files

| File | Install to |
|---|---|
| `nautilus-python/extensions/show_realpath.py` | `~/.local/share/nautilus-python/extensions/` |
| `nautilus/scripts/Show Real Path` | `~/.local/share/nautilus/scripts/` (must be executable) |

## Requirements

- `python3-nautilus`, for the Files extension. Install with `sudo apt install python3-nautilus` if `apt-cache policy python3-nautilus` shows it isn't installed.
- `zenity`, which Ubuntu installs by default.
- `wl-clipboard` (`wl-copy`) for Copy on Wayland. On Xorg, `xclip` is used instead.

## Install

From this folder:

```bash
mkdir -p ~/.local/share/nautilus-python/extensions ~/.local/share/nautilus/scripts
cp nautilus-python/extensions/show_realpath.py ~/.local/share/nautilus-python/extensions/
install -m 755 "nautilus/scripts/Show Real Path" ~/.local/share/nautilus/scripts/
nautilus -q   # closes Files windows; the extension loads next time Files opens
```

The desktop picks up the script without a restart.

## Version notes

Nautilus 42 calls `get_file_items(window, files)` and `get_background_items(window, folder)`. Nautilus 43 and newer (Ubuntu 24.04+) drop the `window` argument. The extension takes the last argument, so it works on both. If the entry doesn't appear, run `nautilus -q; nautilus` from a terminal to see any Python errors.

## Uninstall

```bash
rm ~/.local/share/nautilus-python/extensions/show_realpath.py
rm ~/.local/share/nautilus/scripts/"Show Real Path"
nautilus -q
```
