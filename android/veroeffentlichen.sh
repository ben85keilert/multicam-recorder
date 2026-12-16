#!/bin/sh
# Neues Release der App auf GitHub, das die Handys von selbst holen (README.md, „Aktualisieren“).
#   ./veroeffentlichen.sh 0.2.0
# Baut aus dem gepushten Stand von main, signiert mit dem eigenen Schlüssel
# (~/.android/multicam-agent.properties), legt Tag v<version> und das Release mit
# multicam-agent.apk und aktualisierung.json an.
set -eu
version=${1:?"Version angeben, z. B. ./veroeffentlichen.sh 0.2.0"}
cd "$(dirname "$0")"

echo "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || { echo "Version im Muster 0.2.0" >&2; exit 1; }
test -f "$HOME/.android/multicam-agent.properties" || {
  echo "Schlüssel fehlt: ~/.android/multicam-agent.properties (README „Aktualisieren“)" >&2; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || {
  echo "Ungespeicherte Änderungen: erst committen und pushen" >&2; exit 1; }
git fetch -q origin
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" || {
  echo "Der Stand ist nicht origin/main: erst pushen (oder auf main wechseln)" >&2; exit 1; }
if git rev-parse -q --verify "refs/tags/v$version" >/dev/null; then
  echo "Tag v$version gibt es schon" >&2; exit 1
fi

./gradlew -q clean testDebugUnitTest assembleRelease -PagentVersion="$version"

code=$(git rev-list --count HEAD)
ziel=build/release
mkdir -p "$ziel"
cp app/build/outputs/apk/release/app-release.apk "$ziel/multicam-agent.apk"
sha=$(sha256sum "$ziel/multicam-agent.apk" | cut -d' ' -f1)
printf '{"version_code": %s, "version_name": "%s", "sha256": "%s"}\n' "$code" "$version" "$sha" \
  > "$ziel/aktualisierung.json"
cat "$ziel/aktualisierung.json"

vorher=$(git describe --tags --abbrev=0 2>/dev/null || true)
if [ -n "$vorher" ]; then bereich="$vorher..HEAD"; else bereich=HEAD; fi
git log --format='- %s' "$bereich" -- . ../protokoll > "$ziel/notizen.md"

git tag -a "v$version" -m "Multicam-Agent $version"
git push -q origin "v$version"
gh release create "v$version" "$ziel/multicam-agent.apk" "$ziel/aktualisierung.json" \
  --title "Multicam-Agent $version" --notes-file "$ziel/notizen.md"
echo "Release v$version (version_code $code) angelegt. Die Handys holen es beim nächsten Suchen."
