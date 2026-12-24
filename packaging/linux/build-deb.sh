#!/bin/sh
# Builds the Linux installer: out/sayitplayit_<version>_all.deb. Run from the project folder.
set -e
V=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" app/main.py)
D=build/deb; rm -rf "$D"; mkdir -p "$D/DEBIAN" "$D/usr/bin" "$D/usr/lib/sayitplayit" "$D/usr/share/applications" "$D/usr/share/icons/hicolor/512x512/apps" "$D/usr/share/doc/sayitplayit"
cp app/core.py app/games.py app/main.py app/online.py app/updates.py app/words.py "$D/usr/lib/sayitplayit/"
cp -r app/assets "$D/usr/lib/sayitplayit/"
cp app/assets/sayitplayit.png "$D/usr/share/icons/hicolor/512x512/apps/"
cp CREDITS.txt "$D/usr/share/doc/sayitplayit/copyright"
cat > "$D/usr/bin/sayitplayit" <<'S'
#!/bin/sh
# Runs the game, then always gives the desktop its shortcuts back, even after a crash.
APP=/usr/lib/sayitplayit/main.py
case "$1" in --unlock|--reset-pin|--version) exec /usr/bin/python3 "$APP" "$@";; esac
trap 'kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; /usr/bin/python3 "$APP" --unlock; exit 143' INT TERM HUP
/usr/bin/python3 "$APP" "$@" & PID=$!
wait "$PID"; CODE=$?
/usr/bin/python3 "$APP" --unlock
exit $CODE
S
cat > "$D/usr/share/applications/sayitplayit.desktop" <<'S'
[Desktop Entry]
Type=Application
Name=Say It Play It
Comment=Talking games where any try counts
Exec=sayitplayit
Icon=sayitplayit
Terminal=false
Categories=Education;Game;KidsGame;
StartupWMClass=sayitplayit
S
cat > "$D/DEBIAN/control" <<S
Package: sayitplayit
Version: $V
Section: education
Priority: optional
Architecture: all
Depends: python3 (>= 3.8), python3-pyqt5, pulseaudio-utils | alsa-utils, ca-certificates
Recommends: pulseaudio-utils
Replaces: tux-talk
Breaks: tux-talk
Provides: tux-talk
Installed-Size: $(du -sk "$D/usr" | cut -f1)
Maintainer: Shawn M. Clarady <tuxsync@outlook.com>
Homepage: https://sclarady.github.io/sayitplayit/
Description: Talking games for children who are learning to speak
 Seven games for letters, numbers, colors and VC, CV, CVC and CVCV words.
 Any sound the child makes on their turn makes something happen.
 Stays on one monitor until a grown-up types a PIN. Works offline.
S
find "$D" -type d -exec chmod 755 {} +; find "$D" -type f -exec chmod 644 {} +; chmod 755 "$D/usr/bin/sayitplayit"
mkdir -p out; dpkg-deb --root-owner-group -Zxz -b "$D" "out/sayitplayit_${V}_all.deb"
