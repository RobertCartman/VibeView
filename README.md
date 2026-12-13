# VibeView

VibeView is a Qt 6 image viewer, editor and video player for Linux, developed
on Kubuntu with KDE Plasma and Wayland. Browse mixed folders, zoom into a
selection, annotate images and play videos without switching applications.

> [!NOTE]
> **100% vibe-coded. Human-tested.**
>
> Robert Cartman directed development and tested VibeView by hand.
>
> **AI contributor** — OpenAI Codex generated the code and helped test and debug it.

**Install VibeView** · [Ubuntu, Kubuntu or Debian](#ubuntu-kubuntu-and-debian) · [Fedora](#fedora) · [AppImage](#appimage) · [All releases](https://github.com/RobertCartman/VibeView/releases)

![VibeView on KDE Plasma showing a photograph of two bison, the editing toolbar and the file status bar](docs/vibeview-kde.jpeg)

## Install or transfer

Choose **one** method below. These instructions use [VibeView 1.3.2](https://github.com/RobertCartman/VibeView/releases/tag/v1.3.2).
For a different version, replace the filename in each command with the one you downloaded.

### Ubuntu, Kubuntu and Debian

1. [Download the DEB package](https://github.com/RobertCartman/VibeView/releases/download/v1.3.2/vibeview_1.3.2_all.deb).
2. Open your file manager, go to the folder containing the download, right-click an empty area and choose **Open Terminal Here**.
3. Refresh the package list and install VibeView. Keep the `./` before the filename so APT uses the local download.

   ```sh
   sudo apt update
   sudo apt install ./vibeview_1.3.2_all.deb
   ```

4. Enter your password when prompted. Review the packages APT proposes and confirm the installation.
5. Search for **VibeView** in the application menu or run `vibeview` in the terminal.

If APT cannot find the required Qt packages or Pillow 10 or later, try the [AppImage](#appimage) on x86-64.
To uninstall the DEB, run `sudo apt remove plasma-imageviewer`. The package retains its original name for upgrades.

### Fedora

1. [Download the RPM package](https://github.com/RobertCartman/VibeView/releases/download/v1.3.2/vibeview-1.3.2-1.noarch.rpm).
2. Open the download folder in your file manager. In Dolphin, right-click an empty area and choose **Open Terminal Here**.
3. Install the local RPM and its dependencies.

   ```sh
   sudo dnf install ./vibeview-1.3.2-1.noarch.rpm
   ```

4. Enter your password when prompted. Review the proposed changes and confirm the installation.
5. Open **VibeView** from the application menu or run `vibeview` in the terminal.

The RPM is unsigned. If your system requires signed RPMs, use the [AppImage](#appimage) on x86-64.
To uninstall the RPM, run `sudo dnf remove vibeview`.

### AppImage

Use this option to try VibeView without administrator privileges or a system installation.
The AppImage bundles Python, PyQt6, Qt Multimedia and Pillow. It requires an x86-64 Linux
desktop with glibc 2.34 or later and system graphics and audio libraries.

1. [Download the x86-64 AppImage](https://github.com/RobertCartman/VibeView/releases/download/v1.3.2/VibeView-1.3.2-x86_64.AppImage).
2. Move the file to a folder where you want to keep it. Open a terminal in that folder.
3. Make the file executable once.

   ```sh
   chmod +x VibeView-1.3.2-x86_64.AppImage
   ```

4. Launch it from the same folder.

   ```sh
   ./VibeView-1.3.2-x86_64.AppImage
   ```

5. On subsequent launches, double-click the file in Dolphin or repeat step 4.

**If you get a FUSE or mounting error**, run the AppImage in extraction mode.

```sh
./VibeView-1.3.2-x86_64.AppImage --appimage-extract-and-run
```

To remove the AppImage, close VibeView and delete the downloaded file.

### Portable source archive

The [source archive](https://github.com/RobertCartman/VibeView/releases/download/v1.3.2/vibeview-1.3.2.tar.gz)
uses system Python, PyQt6, Qt Multimedia, Pillow 10+ and Qt image plugins.
On Kubuntu, open a terminal in the download folder and run

```sh
sudo apt install python3-pyqt6 python3-pyqt6.qtmultimedia python3-pil qt6-wayland qt6-image-formats-plugins
tar -xzf vibeview-1.3.2.tar.gz
./vibeview/vibeview
```

Keep the extracted folder together.

## Getting started

Press **Ctrl+O** to open a file or drag an image or video onto the window.
Scroll to browse the folder and double-click to toggle fullscreen.
See **Help → About VibeView** for the version and credits.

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
