#!/usr/bin/env bash
# Cache the source repositories this skill cites, at their pinned commits, for
# scripts/lint_skill_madie.py and scripts/check_release.py. Blobless clones:
# file contents are fetched only when a citation is checked.
#
# The skill itself doesn't need these: every citation can be read on GitHub
# (see resources/SOURCES.md). This is for maintainers.
#
# Usage: scripts/fetch-sources.sh
# To re-pin, change the commits below and in resources/SOURCES.md.
set -euo pipefail

CACHE_DIR="${MADIE_SKILL_CACHE:-$HOME/.cache/madie-skill}"

# id | owner/repo | commit | cache name
REPOS=(
  "MEASURE-18c8d4d|MeasureAuthoringTool/madie-measure|18c8d4db1cfe94730474daa425b11cd551cfecd9|madie-measure"
  "MSVC-251a73d|MeasureAuthoringTool/measure-service|251a73d9197a48dc1608acb418d4419cf9e548ac|measure-service"
  "FHIRSVC-51b9b37|MeasureAuthoringTool/madie-fhir-service|51b9b37ab5543ace25f0aae10211da966f18c456|madie-fhir-service"
  "PKGUTIL-dd71537|MeasureAuthoringTool/packaging-utility|dd71537d6eea7253fcd77444f86f2eec4970ebd1|packaging-utility"
  "JMODELS-49ffdec|MeasureAuthoringTool/madie-java-models|49ffdec50b29635bbe2e88a6a4fbbdd3c75f4af2|madie-java-models"
  "TSMODELS-960ea63|MeasureAuthoringTool/madie-models|960ea6339f0e00178d32c14684fa9e65bd26f589|madie-models"
  "EDITOR-e2635c7|MeasureAuthoringTool/madie-editor|e2635c76318164a282fcad7e8c204b4bbc7a822d|madie-editor"
  "VSCQL-8053226|cqframework/vscode-cql|80532266a41faa18e5b8cebf0b3db046e851df91|vscode-cql"
  "CQLLS-b8f4b05|cqframework/cql-language-server|b8f4b058ce38f63702921b7312875986aaaa1db5|cql-language-server"
  "FQM-8f1038a|projecttacoma/fqm-execution|8f1038add3658f720b1b851100b50454e40a431d|fqm-execution"
  "CQLMCP-5998b20|cqframework/cql-mcp|5998b20c32ef42b39c764999506fb5bdd23d8c4e|cql-mcp"
  "CQLTESTS-5747d2b|cqframework/cql-tests|5747d2b72f29d733fbc114383c4a15a30999ffaf|cql-tests"
  "DQMCMS-757d7c6|cqframework/dqm-content-cms-2026|757d7c6fd01998287d622d03fb02e133c700e22a|dqm-content-cms-2026"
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
