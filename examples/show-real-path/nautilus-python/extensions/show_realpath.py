# Nautilus extension: adds "Show Real Path" to the right-click menu for a
# folder, both on a folder's icon and on empty space inside an open folder.
# Shows the fully resolved path (symlinks followed, like `realpath`) with a
# button to copy it to the clipboard.
#
# Install to: ~/.local/share/nautilus-python/extensions/show_realpath.py
# Requires:   python3-nautilus, zenity, wl-clipboard (for Copy on Wayland)

import os
import subprocess

from gi.repository import GObject, Nautilus

# Runs outside Nautilus so the dialog never freezes the file manager.
# $1 is the resolved path and $2 the path as Nautilus showed it, passed as
# arguments (never interpolated). "Copy" is a zenity extra button: clicking it
# prints its label and exits non-zero.
SCRIPT = r'''
real=$1 shown=$2
if [ "$real" = "$shown" ]; then
    text="$real"
else
    text="$real

(opened as $shown)"
fi
choice=$(zenity --info --no-markup --title="Real Path" --width=500 \
                --text="$text" --ok-label="Close" --extra-button="Copy")
if [ "$choice" = "Copy" ]; then
    printf '%s' "$real" | wl-copy 2>/dev/null ||
        printf '%s' "$real" | xclip -selection clipboard 2>/dev/null
fi
'''


def _local_path(file_info):
    location = file_info.get_location()
    return location.get_path() if location else None


class ShowRealPathExtension(GObject.GObject, Nautilus.MenuProvider):
    # Nautilus 42 (Ubuntu 22.04) passes (window, files) / (window, folder);
    # Nautilus 43+ drops `window`. Taking the last argument works on both.
    def get_file_items(self, *args):
        files = args[-1]
        if len(files) != 1:
            return []
        path = _local_path(files[0])
        if not path or not os.path.isdir(path):  # isdir follows symlinks
            return []
        return [self._item("file", path)]

    def get_background_items(self, *args):
        path = _local_path(args[-1])
        if not path or not os.path.isdir(path):
            return []
        return [self._item("background", path)]

    def _item(self, where, path):
        item = Nautilus.MenuItem(
            name=f"ShowRealPathExtension::{where}",
            label="Show Real Path",
            tip="Show this folder's path with symlinks resolved",
        )
        item.connect("activate", self._on_activate, path)
        return item

    def _on_activate(self, _item, path):
        subprocess.Popen(
            ["sh", "-c", SCRIPT, "show-realpath", os.path.realpath(path), path],
            start_new_session=True,
        )
