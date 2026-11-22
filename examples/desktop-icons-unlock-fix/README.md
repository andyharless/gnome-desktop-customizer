# Desktop icons vanish after screen unlock (GNOME 42 / Wayland)

A worked example of diagnosing and fixing a GNOME problem with this skill. Tested on Ubuntu 22.04.5, GNOME Shell 42.9, Nautilus 42.6, Wayland, single HDMI monitor.

## Symptom

Every so often all desktop icons disappear. Logging out and back in brings them back.

## Cause

Ubuntu's desktop icons come from the **Desktop Icons NG (DING)** extension (`ding@rastersoft.com`), which draws them from a separate `gjs` process. GNOME 42 turns extensions off while the screen is locked and back on at unlock, so DING restarts on every unlock.

Sometimes it restarts before the display has finished waking. With no valid monitor available, the user journal shows a burst of:

```
DING: (gjs:NNNN): Gdk-CRITICAL **: gdk_monitor_get_scale_factor: assertion 'GDK_IS_MONITOR (monitor)' failed
DING: Not enough space to add icons
```

DING then decides there's no room for icons and doesn't recover when the monitor comes back.

On the test machine, every `Not enough space to add icons` in a 30-day window came within a second or two of a screen unlock (`gkr-pam: unlocked login keyring`). It happened on about 30% of unlocks (41 failures in 143 unlocks), which fits a timing race.

### Second form: zero-width window

The same race can end differently. DING starts without a monitor and creates its desktop window **zero pixels wide**. The icons exist but can't be seen, and the only sign in the journal is:

```
DING: (gjs:NNNN): Gdk-CRITICAL **: gdk_wayland_window_configure: assertion 'width > 0' failed
```

It doesn't log `Not enough space`. On the test machine this form became the common one after a kernel update and reboot, hitting 3 of the first 5 unlocks.

### Direct check: DING's command line

In both forms the extension launches `ding.js` without monitor geometry. A healthy DING process looks like:

```
gjs .../ding.js -E -P ... -M 0 -D 0:0:1920:1080:1:27:0:0:46:0
```

A broken one has `-M -1` and no `-D`. This doesn't depend on the exact log wording.

### Third form: icons on only one workspace

On Wayland, the DING window isn't actually pinned to all workspaces. DING's shell-side code (`emulateX11WindowType.js`) claims the window when it maps, hides it from the taskbar, and moves it to each workspace you switch to. If a restart around unlock misses that claim, DING starts normally, with full `-D` geometry and nothing in the log, but its window acts like an ordinary app window and stays on one workspace. A clean restart later fixes it.

The only outside sign found so far comes from the **smart-auto-move** extension. It records ordinary windows and skips DING's managed window, so an unclaimed DING window shows up there as a live entry:

```bash
dconf read /org/gnome/shell/extensions/smart-auto-move/saved-windows   # look for "gjs": [{"title":"@!0,0;BDHF", ..., "occupied":true}]
```

`occupied: true` means unclaimed. A properly managed DING window keeps that entry at `occupied: false`. Without smart-auto-move installed, the watcher can't detect this form, but the manual shortcut still fixes it.

To check whether you have the problem:

```bash
journalctl --no-pager -o short-iso --since "-30 days" | grep -E "gkr-pam: unlocked login keyring|DING: Not enough space|DING: .*width > 0"
pgrep -af ding.js   # broken right now if it shows "-M -1" and no "-D"
```

If DING failure lines keep appearing right after `unlocked` lines, this fix applies.

## The fix

Restarting the extension brings the icons back without logging out. This folder automates that.

| File | Install to | Purpose |
|---|---|---|
| `bin/restart-desktop-icons` | `~/.local/bin/` | Turns DING off and back on. Run it by hand or from a keyboard shortcut. |
| `bin/desktop-icons-unlock-watcher` | `~/.local/bin/` | Listens for `org.gnome.ScreenSaver.ActiveChanged(false)` (unlock), waits 6 s (so smart-auto-move can start and save), then checks whether DING failed in any of three ways: `ding.js` is running without `-D` monitor geometry (or isn't running while the extension is enabled); smart-auto-move shows an unclaimed DING window; or the journal shows one of the two failure messages since the unlock. Only then does it run the restart script, up to 3 times. Normal unlocks are left alone, so there's no icon flicker. Each restart is logged with the tag `desktop-icons-watcher`. |
| `autostart/desktop-icons-unlock-watcher.desktop` | `~/.config/autostart/` | Starts the watcher at login. |

## Install

```bash
install -m 755 bin/restart-desktop-icons bin/desktop-icons-unlock-watcher ~/.local/bin/
mkdir -p ~/.config/autostart
cp autostart/desktop-icons-unlock-watcher.desktop ~/.config/autostart/
```

Start the watcher now, without logging out:

```bash
setsid -f ~/.local/bin/desktop-icons-unlock-watcher >/dev/null 2>&1 </dev/null
```

Optional manual shortcut (Super+Alt+D). This **overwrites** your custom keybinding list, so if you already have custom shortcuts, append the path to the existing array and use the next free `customN`:

```bash
P=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/
S=org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$P
gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings "['$P']"
gsettings set $S name 'Restart desktop icons'
gsettings set $S command "$HOME/.local/bin/restart-desktop-icons"
gsettings set $S binding '<Super><Alt>d'
```

## Checking it worked

```bash
journalctl -t desktop-icons-watcher --since today
```

## Uninstall

```bash
pkill -f desktop-icons-unlock-watcher
rm ~/.local/bin/desktop-icons-unlock-watcher ~/.local/bin/restart-desktop-icons
rm ~/.config/autostart/desktop-icons-unlock-watcher.desktop
```

Remove the shortcut under Settings → Keyboard → Custom Shortcuts.

## Notes

- This is a workaround, not a fix for DING itself. Newer DING releases (on Ubuntu 24.04+) may not have the race.
- The command-line check depends on how GNOME 42's DING launches `ding.js` (`-D` for each monitor). The log check depends on DING's exact messages. If a DING update changes both, the watcher stops finding failures, but the manual shortcut still works.
- If you turn the desktop icons extension off yourself, the watcher leaves it off. It only treats a missing `ding.js` as a failure while the extension is enabled.
