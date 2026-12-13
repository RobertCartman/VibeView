#!/bin/sh
set -eu
cd "$(dirname "$0")"
version=$(cat VERSION)
target=${1:-deb}
case "$target" in
    deb|rpm|appimage|all) ;;
    *) echo "Usage: $0 [deb|rpm|appimage|all]" >&2; exit 2 ;;
esac
work=$(mktemp -d)
root="$work/deb"
trap 'rm -rf "$work"' EXIT
app="$root/usr/share/vibeview"
install -d "$root/DEBIAN" "$root/usr/bin" "$app/Icons"
install -m644 LICENSE VERSION playback.py viewer.py canvas.py images.py metadata.py orientation.py README.md "$app/"
install -m644 Icons/appicon.png Icons/copyto.png Icons/moveto.png "$app/Icons/"
install -m755 imageviewer "$app/"
ln -s imageviewer "$app/vibeview"
mkdir -p dist
tar -C "$root/usr/share" -czf "dist/vibeview-$version.tar.gz" vibeview
if [ "$target" = rpm ] || [ "$target" = all ]; then
    mkdir -p "$work/rpm/SOURCES"
    cp "dist/vibeview-$version.tar.gz" imageviewer.desktop "$work/rpm/SOURCES/"
    rpmbuild -bb --define "_tmppath $work" --define "_dbpath $work/rpm/db" --define "_topdir $work/rpm" --define "app_version $version" packaging/vibeview.spec
    cp "$work"/rpm/RPMS/noarch/*.rpm dist/
fi
if [ "$target" = appimage ] || [ "$target" = all ]; then
    packaging/appimage.sh "$work/AppDir" "$app" "$version"
fi
if [ "$target" != deb ] && [ "$target" != all ]; then exit 0; fi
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
