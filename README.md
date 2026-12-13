# VibeView

VibeView is a Qt 6 image viewer, editor and video player for Linux, developed
on Kubuntu with KDE Plasma and Wayland. Browse mixed folders, zoom into a
selection, annotate images and play videos without switching applications.

[Download the latest release](https://github.com/RobertCartman/VibeView/releases/latest)
or follow the [installation instructions](#install-or-transfer).

## Getting started

See **Help → About VibeView** for the version and credits.

Run `./vibeview` or `./vibeview /path/to/photo.jpg` from this folder.
Use Ctrl+O or drop a local image or video onto the canvas. The launcher uses system
Python 3 and PyQt6 with Qt Multimedia. Kubuntu's qt6-wayland,
qt6-image-formats-plugins and kimageformat6-plugins provide desktop and
format support. No build step is required.

| Input | Action |
| --- | --- |
| Double-click the image, Enter, keypad Enter, F | Toggle fullscreen |
| Esc | Leave zoom, then fullscreen, then close the window |
| Right-click | Leave zoom or fullscreen, otherwise reset the view |
| Middle drag | Pan |
| Left drag | Zoom to selection, or use the selected editing tool |
| Wheel over an image or video | Browse, or adjust zoom around the pointer while zoomed |
| Left / Right, Space | Previous / next, next |
| Delete | Confirm moving the current file to Trash |
| Ctrl+K | Select a crop by dragging |
| A | Toggle the drawing controls |
| Ctrl+Z | Undo an edit |
| Ctrl+S / Ctrl+Shift+S | Save / Save As |
| Alt+Enter | Properties |

The initial window requests 1960 × 1080 logical pixels. The compositor
can constrain this to the available desktop. Normal window size is saved
on exit. Browsing wraps in the selected order within the current
directory. The list is refreshed on open. The viewer decodes the first
frame of each image. It uses background Qt decoders and caches up to eight
images within a 256 MiB budget. Editing history has a separate budget.

## Editing and export

- Save As defaults to PNG. Convert lets you select another output format.
  Edits stay in memory until saved. Saving starts a new undo history.
- Save on a JPEG edited only by rotation or vertical flip updates EXIF
  orientation when possible. This preserves the compressed pixels. Readers
  ignoring orientation will show the original pixels. If existing EXIF
  cannot be safely patched, the viewer offers Save As before re-encoding.
- Raster exports can discard metadata, animation and extra frames. Resize
  resamples pixels. Use a new filename to keep your source.
- Optimize for Web exports WebP at quality 82 with a maximum long edge
  of 1920 pixels. It does not enlarge small images.
- Copy To copies the on-disk file. Move To relocates it and follows it
  into the destination folder. Neither replaces an existing destination.

## Tests

Run `python3 test_orientation.py` and
`QT_QPA_PLATFORM=offscreen python3 test_viewer.py`. Use
`QT_QPA_PLATFORM=wayland python3 test_viewer.py` for a visible test.
The GUI test uses disposable files, isolated settings and a mock Trash
call. Set PREVIEW to an existing directory to save application captures.

## File information and sizing

Right-click to leave zoom, then right-click again to exit fullscreen. In windowed mode the bottom
bar shows the file path and on-disk size. Hover for the complete path.

Resize fits the image within the selected dimensions, reversing the preset
for portrait images. Enter either dimension for a custom proportional size.

Properties uses Pillow (Kubuntu package `python3-pil`) for embedded tags.
Remove Metadata requires confirmation and replaces a saved JPEG, PNG or
WebP file in place. It removes standard descriptive fields including GPS
while keeping color profiles and necessary orientation. It does not
guarantee removal of proprietary data or external sidecar files.
Run `python3 test_metadata.py` for the metadata round-trip tests.

## Install or transfer

Download the package for your system from [GitHub Releases](https://github.com/RobertCartman/VibeView/releases/latest).
Run these commands in the directory containing the download.

### Fedora KDE

```sh
sudo dnf install ./vibeview-1.3.2-1.noarch.rpm
```

Launch VibeView from Graphics or run `vibeview`. The unsigned RPM uses
system Python, PyQt6, Qt Multimedia and Pillow. Remove with `sudo dnf remove vibeview`.

### AppImage for x86-64 Linux

```sh
chmod +x VibeView-1.3.2-x86_64.AppImage
./VibeView-1.3.2-x86_64.AppImage
```

Includes Python, PyQt6, Qt Multimedia and Pillow. Requires a modern Linux
desktop with glibc 2.34 or later and system graphics and audio libraries.
If FUSE is unavailable, run `./VibeView-1.3.2-x86_64.AppImage --appimage-extract-and-run`.
No root privileges are needed.

### Kubuntu

Install with `sudo apt install ./vibeview_1.3.2_all.deb`.
Launch VibeView from Graphics or use Dolphin's Open With menu.
Uninstall with `sudo apt remove plasma-imageviewer`.

### Portable source archive

- For a user-local copy, extract `tar -xzf vibeview-1.3.2.tar.gz`
  and run `./vibeview/vibeview`. Keep the extracted folder
  together. This archive requires system Python, PyQt6 and Pillow 10+
  plus Qt Wayland and image plugins. On Kubuntu install these with
  `sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia python3-pil qt6-wayland qt6-image-formats-plugins`.
  KDE image format plugins add extra formats where available.

## Building packages

Run these commands from a checkout. All targets also produce the portable
source archive in `dist/`.

| Command | Build requirements |
| --- | --- |
| `./package.sh` (DEB) | dpkg-deb |
| `./package.sh rpm` | rpmbuild |
| `./package.sh appimage` | x86-64 Linux, curl, tar, sha256sum, mksquashfs with zstd |
| `./package.sh all` | All of the above |

AppImage builds download a checksum-verified AppImage type 2 runtime,
standalone CPython and pinned wheels. See `packaging/appimage.sh` and
`packaging/wheels.txt`. The default download cache is
`~/.cache/vibeview-build`. If the upstream continuous runtime changes,
verify its new checksum before updating the pin.

## Video playback

Open a local video or browse to it in a mixed folder. Common containers
include MP4, MOV, WebM, AVI and MKV. Codec support depends on Qt Multimedia.
Videos autoplay. Each launch starts muted at 70% volume. Click the speaker
to unmute. The mute setting and volume persist as you browse until you quit.
Adjusting volume while muted keeps the player muted.

The video controls below the canvas work in both windowed and fullscreen
modes. Use previous file, play/pause, stop, next file, click or drag the
timeline, mute/unmute and the volume slider. Space still goes to the next
file. Switching to an image stops playback and hides these controls.

For the playback integration test, run `python3 test_playback.py` in a
graphical session with audio service access and ffmpeg installed. The
test generates temporary clips with silent audio.

## Queue order and video gestures

Options lets you sort the current folder by natural filename (A–Z or Z–A)
or file modification time (older or newer first). The current item stays
open and the order is saved for future sessions.

Click a video to pause or resume. Double-click toggles fullscreen without
changing playback. Scroll over a video to browse files. Use the volume slider
for audio. Files whose names begin with a dot are skipped, including when
opened directly.

## License

Copyright © 2026 Robert Cartman. VibeView is licensed under the
[GNU General Public License version 3](LICENSE) (GPL-3.0-only).
