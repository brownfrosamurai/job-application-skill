#!/usr/bin/env bash
# Build the skill zip for a release and (without --dry-run) publish it as a GitHub Release.
#   scripts/release.sh [--dry-run]
# Checks: clean git tree, tests pass, CHANGELOG top heading is "## <version> - YYYY-MM-DD",
# every version mention in SKILL.md matches metadata.version, zip under 8 MB.
set -euo pipefail
cd "$(dirname "$0")/.."

DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1
fail() { echo "RELEASE FAILED: $*"; exit 1; }

[ -z "$(git status --porcelain)" ] || fail "uncommitted changes; commit or stash first"

VERSION=$(sed -n 's/^  version: "\([0-9][0-9.]*\)"$/\1/p' skill/SKILL.md | head -1)
[ -n "$VERSION" ] || fail "no metadata.version in skill/SKILL.md"
for mention in $(grep -oE '(Version|Skill version) [0-9]+\.[0-9]+\.[0-9]+' skill/SKILL.md | grep -oE '[0-9]+\.[0-9]+\.[0-9]+'); do
  [ "$mention" = "$VERSION" ] || fail "SKILL.md mentions version $mention but metadata.version is $VERSION"
done

TOP=$(grep -m1 '^## ' CHANGELOG.md || true)
echo "$TOP" | grep -qE "^## ${VERSION//./\\.} - [0-9]{4}-[0-9]{2}-[0-9]{2}$" \
  || fail "CHANGELOG top heading is '$TOP'; expected '## $VERSION - YYYY-MM-DD'"

if [ "${JAS_RELEASE_SKIP_TESTS:-0}" != "1" ]; then
  PYTEST=${PYTEST:-.venv/bin/pytest}
  "$PYTEST" -q || fail "tests failed"
fi

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p dist
ZIP="dist/job-application-assistant-$VERSION.zip"
rm -f "$ZIP"
# Only committed files ship: git-ignored files in skill/ (a .privacy-denylist, scratch notes) never do.
mkdir -p "$STAGE/job-application-assistant"
git archive --format=tar HEAD:skill | tar -x -C "$STAGE/job-application-assistant"
find "$STAGE" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$STAGE" -name '.DS_Store' -delete
(cd "$STAGE" && zip -rqX "$OLDPWD/$ZIP" job-application-assistant)
SIZE=$(wc -c < "$ZIP" | tr -d ' ')
[ "$SIZE" -lt 8388608 ] || fail "$ZIP is $SIZE bytes (limit 8 MB)"
echo "Built $ZIP ($SIZE bytes)"
# The README links to download/job-application-assistant.zip on main: keep it in step with the release.
mkdir -p download
cp "$ZIP" download/job-application-assistant.zip
SHA=$(shasum -a 256 "$ZIP" | cut -d' ' -f1)
# Users download releases/latest/download/job-application-assistant.zip, so every release carries
# that stable name as well as the versioned one.
echo "Assets: $ZIP, download/job-application-assistant.zip"
echo "SHA-256: $SHA"
echo "Refreshed download/job-application-assistant.zip (commit and push it to keep the repo copy in step)"

if [ "$DRY" = 1 ]; then
  echo "Dry run: not tagging or publishing."
  exit 0
fi

NOTES=$(mktemp)
awk -v v="## $VERSION" 'index($0, v)==1 {on=1; next} /^## / && on {exit} on' CHANGELOG.md > "$NOTES"
printf '\nSHA-256 of the zip: `%s`\n' "$SHA" >> "$NOTES"
git tag "v$VERSION"
git push origin "v$VERSION"
gh release create "v$VERSION" "$ZIP" download/job-application-assistant.zip --title "v$VERSION" --notes-file "$NOTES"
rm -f "$NOTES"
