#!/usr/bin/env bash
# Puts a FamilyFi release's notes at the top of the app's changelog. Home Assistant shows the app's
# CHANGELOG.md with each update it offers, so this is how a household reads what a release changes
# before installing it. The App workflow runs it when it raises the app's version.
#
#   .github/app-changelog.sh <version> <release notes file> [changelog]
#
# The release's own headings move one level down, under its version. The Image line is left out: it
# names FamilyFi's image, not the app's. A version already in the changelog is left as it is.
set -euo pipefail

version="$1"
notes="$2"
changelog="${3:-familyfi/CHANGELOG.md}"

[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "$version is not a version" >&2; exit 1; }
if [ -f "$changelog" ] && grep -qxF "## $version" "$changelog"; then
  exit 0
fi

{
  printf '# Changelog\n\n## %s\n\n' "$version"
  # GitHub keeps a body edited on its website with CRLF line ends.
  tr -d '\r' < "$notes" \
    | { grep -v '^Image: ' || true; } \
    | sed 's/^#/##/' \
    | awk 'NF { while (blank-- > 0) print ""; print; blank = 0; seen = 1; next } seen { blank++ }'
  printf '\n[FamilyFi %s on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v%s)\n' "$version" "$version"
  if [ -f "$changelog" ]; then
    printf '\n'
    # The earlier versions, below the title.
    awk 'started { print; next } /^## / { started = 1; print }' "$changelog"
  fi
} > "$changelog.new"
mv "$changelog.new" "$changelog"
