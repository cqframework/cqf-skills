#!/usr/bin/env bash
# Cache the source repositories this skill cites, at their pinned commits, for
# scripts/lint_skill_trusted_ig_template.py and scripts/check_release.py. Blobless clones:
# file contents are fetched only when a citation is checked.
#
# The skill itself doesn't need them: every citation can be read on GitHub
# (see resources/SOURCES.md). This is for maintainers.
#
# Usage: scripts/fetch-sources.sh
# To re-pin, change the commit below, in resources/SOURCES.md and in scripts/lint_skill_trusted_ig_template.py.
set -euo pipefail

CACHE_DIR="${TRUSTED_IG_TEMPLATE_SKILL_CACHE:-$HOME/.cache/trusted-ig-template-skill}"

# id | owner/repo | commit | cache name
REPOS=(
  "BASE2-1.1.1|HL7/ig-template-base2|7d3008570cb5800a8031b9ad07dd2dfbffa3694b|ig-template-base2"
  "PUB-3.0.11|HL7/fhir-ig-publisher|faaea65c941abc676b68465bc5db342baadbfffd|fhir-ig-publisher"
  "CORE-7.0.10|hapifhir/org.hl7.fhir.core|a483447cc40ff9885e59bd722821929f173ecec9|org.hl7.fhir.core"
)

mkdir -p "$CACHE_DIR"
for entry in "${REPOS[@]}"; do
  IFS='|' read -r id repo ref name <<<"$entry"
  dir="$CACHE_DIR/$name.git"
  echo "Caching $repo@$ref ($id) in $dir"
  if [[ ! -d "$dir" ]]; then
    git init -q --bare "$dir"
    git -C "$dir" remote add origin "https://github.com/$repo.git"
  fi
  git -C "$dir" fetch -q --filter=blob:none origin "$ref"
  git -C "$dir" tag -f "pinned" "$ref" >/dev/null
done
echo "Done."
