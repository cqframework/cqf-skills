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
  "BASE2-1.0.0|HL7/ig-template-base2|132dfeb7ba11a6e1d4f23425f01ead12a6e27f65|ig-template-base2"
  "PUB-3.0.9|HL7/fhir-ig-publisher|38ebb4747eecdc2a8d620d28a091625e1ccd7846|fhir-ig-publisher"
  "CORE-7.0.9|hapifhir/org.hl7.fhir.core|9fbe4d18dbb8e00d43c7734bcc7f29d462ede4fb|org.hl7.fhir.core"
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
