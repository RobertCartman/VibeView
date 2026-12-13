#!/bin/sh
set -eu
cd "$(dirname "$0")"
version=$(cat VERSION)
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
app="$root/usr/share/vibeview"
install -d "$root/DEBIAN" "$root/usr/bin" "$app/Icons"
install -m644 LICENSE VERSION playback.py viewer.py canvas.py images.py metadata.py orientation.py README.md "$app/"
install -m644 Icons/appicon.png Icons/copyto.png Icons/moveto.png "$app/Icons/"
install -m755 imageviewer "$app/"
ln -s imageviewer "$app/vibeview"
mkdir -p dist
tar -C "$root/usr/share" -czf "dist/vibeview-$version.tar.gz" vibeview
install -Dm644 imageviewer.desktop "$root/usr/share/applications/plasma-imageviewer.desktop"
install -Dm644 Icons/appicon.png "$root/usr/share/pixmaps/vibeview.png"
ln -s imageviewer "$root/usr/bin/vibeview"
cat > "$root/usr/bin/imageviewer" <<'LAUNCH'
#!/bin/sh
exec /usr/share/vibeview/imageviewer "$@"
LAUNCH
chmod 755 "$root/usr/bin/imageviewer"
cat > "$root/DEBIAN/control" <<CONTROL
Package: plasma-imageviewer
Version: $version
Section: graphics
Priority: optional
Architecture: all
Maintainer: Local build <local@localhost.invalid>
Depends: python3, python3-pyqt6 (>= 6.4), python3-pil (>= 10), python3-pyqt6.qtmultimedia, qt6-wayland, qt6-image-formats-plugins
Recommends: kimageformat6-plugins
Description: VibeView image editor and video player for Plasma
 Browse local images and videos, annotate, transform and export them.
CONTROL
dpkg-deb --root-owner-group --build "$root" "dist/vibeview_${version}_all.deb"
