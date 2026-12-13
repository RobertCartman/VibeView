Name:           vibeview
Version:        %{app_version}
Release:        1
Summary:        Image viewer, editor and video player for Plasma
License:        GPL-3.0-only
URL:            https://github.com/RobertCartman/VibeView
Source0:        vibeview-%{version}.tar.gz
Source1:        imageviewer.desktop
BuildArch:      noarch
Requires:       python3
Requires:       python3-pyqt6 >= 6.4
Requires:       python3-pillow >= 10
Requires:       qt6-qtmultimedia
Requires:       qt6-qtimageformats
Recommends:     kf6-kimageformats

%description
Browse local images and videos, annotate photos and export edited images.

%prep
%setup -q -n vibeview

%install
install -d %{buildroot}%{_datadir}/vibeview
cp -a . %{buildroot}%{_datadir}/vibeview/
install -Dm644 %{SOURCE1} %{buildroot}%{_datadir}/applications/plasma-imageviewer.desktop
install -Dm644 Icons/appicon.png %{buildroot}%{_datadir}/pixmaps/vibeview.png
install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/vibeview <<'LAUNCH'
#!/bin/sh
exec %{_datadir}/vibeview/imageviewer "$@"
LAUNCH
chmod 755 %{buildroot}%{_bindir}/vibeview

%files
%{_bindir}/vibeview
%{_datadir}/vibeview
%{_datadir}/applications/plasma-imageviewer.desktop
%{_datadir}/pixmaps/vibeview.png
