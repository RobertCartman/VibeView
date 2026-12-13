#!/bin/sh
set -eu
dir=$1
app=$2
version=$3
[ "$(uname -m)" = x86_64 ] || { echo "AppImage requires an x86-64 build host" >&2; exit 1; }
cache=${VIBEVIEW_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/vibeview-build}
mkdir -p "$cache" "$dir/usr/share"
fetch() {
    if [ ! -f "$cache/$1" ]; then
        curl -fLsS --retry 3 "$2" -o "$cache/$1.part"
        mv "$cache/$1.part" "$cache/$1"
    fi
    echo "$3  $cache/$1" | sha256sum -c -
}
fetch runtime https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 \
    617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46
fetch python.tar.gz https://github.com/astral-sh/python-build-standalone/releases/download/20261211/cpython-3.13.18%2B20261211-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz \
    611aa9224aa2888f72cb561e68938a16fd6fdfef92a2bbdaee439adf54b61dca
tar -xzf "$cache/python.tar.gz" -C "$dir"
"$dir/python/bin/python3" -EsB -m pip install --disable-pip-version-check --no-compile \
    --only-binary=:all: --require-hashes -r packaging/wheels.txt
cp -a "$app" "$dir/usr/share/"
install -m755 packaging/AppRun "$dir/"
install -m644 imageviewer.desktop "$dir/plasma-imageviewer.desktop"
install -m644 Icons/appicon.png "$dir/vibeview.png"
ln -s vibeview.png "$dir/.DirIcon"
out="dist/VibeView-$version-x86_64.AppImage"
cp "$cache/runtime" "$dir.runtime"
mksquashfs "$dir" "$dir.runtime" -offset "$(stat -c %s "$cache/runtime")" \
    -noappend -all-root -no-progress -comp zstd -processors 4
dd if="$cache/runtime" of="$dir.runtime" conv=notrunc status=none
chmod 755 "$dir.runtime"
mv "$dir.runtime" "$out"
