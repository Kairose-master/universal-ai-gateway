#!/usr/bin/env bash
# Reviewer reproduction path: official S1-S3 /demo/run (in-process gateway.demo.run), seed=42, 10x.
# Works offline from a source tree or an archive you already have. No GitHub access is needed.
#
# Usage (from the package root, or from a parent directory that contains gateway/pyproject.toml):
#   DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=/path/to/tokens.json scripts/repro_10x.sh
#   DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN='{"owner-A":"...",...}' GATEWAY_REPRO_REPO=./gateway.tar.gz scripts/repro_10x.sh
#
# Required env:
#   DEMO_MODE=1                 official demo path (any other value is rejected).
#   GATEWAY_CONNECTION_TOKEN    token table: a JSON object, or a path to a JSON file. Never printed.
#
# Optional env:
#   GATEWAY_REPRO_REPO  source to reproduce (default: the current directory). One of:
#                         - a local directory: the package root, or a parent with gateway/pyproject.toml
#                         - a local archive: .tar, .tar.gz, .tgz or .zip (extracted into the temp dir)
#                         - an explicit git URL (http://, https://, git@, ssh://): cloned with git
#   GATEWAY_REPRO_REF   branch, tag or commit to check out (git URL, or a local directory with .git).
#   PYTHON              interpreter used to create the venv (default: python3, needs >= 3.11).
#   GATEWAY_REPRO_KEEP=1  keep the temp copy for inspection.
#
# What it does: copies (or extracts / clones) the source into a fresh temp dir; the source itself is
# only read. A local directory is copied as a working tree without .git, .venv, caches and .env
# files. Then: venv -> `pip install -e ".[dev]"` in the copied package directory ->
# for each of S1, S2, S3 runs `gateway.demo.run(scenario, 42)` ten times in fresh processes and
# requires: identical response JSON across all 10 runs, pass=true, and the recorded v3 values:
#
#   S1 audit_root sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996  steps_auto=7 steps_held=1
#   S2 audit_root sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177  steps_auto=2 steps_held=0
#   S3 audit_root sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0  steps_auto=1 steps_held=2
#
# GATEWAY_SERVER_SECRET and GATEWAY_SQLITE_PATH are removed from the environment of the runs:
# the official path needs neither. Exits non-zero on the first mismatch (expected vs actual).

set -euo pipefail

usage() {
  sed -n '2,21p' "$0" | sed 's/^# \{0,1\}//' >&2
}

die() {
  echo "repro_10x: $*" >&2
  exit 1
}

if [ "${DEMO_MODE:-}" != "1" ]; then
  echo "repro_10x: DEMO_MODE=1 is required" >&2
  usage
  exit 1
fi
if [ -z "${GATEWAY_CONNECTION_TOKEN:-}" ]; then
  echo "repro_10x: GATEWAY_CONNECTION_TOKEN (token table JSON or path) is required" >&2
  usage
  exit 1
fi

# A relative token-table path must survive the cd into the clone.
token_table="$GATEWAY_CONNECTION_TOKEN"
case "$token_table" in
  \{*) ;;
  /*) [ -f "$token_table" ] || die "GATEWAY_CONNECTION_TOKEN path does not exist" ;;
  *)
    [ -f "$token_table" ] || die "GATEWAY_CONNECTION_TOKEN is neither a JSON object nor an existing file"
    token_table="$(cd "$(dirname "$token_table")" && pwd)/$(basename "$token_table")"
    ;;
esac

REF="${GATEWAY_REPRO_REF:-}"
PY="${PYTHON:-python3}"
RUNS=10
SEED=42

command -v "$PY" >/dev/null 2>&1 || die "python not found: $PY"
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || die "$PY must be Python >= 3.11"

# Package directory inside a tree: the tree itself, its gateway/ subdirectory, or (for archives that
# wrap everything in one top-level directory) the same check one level down.
find_pkg() {  # find_pkg <dir> -> prints the package dir, or nothing
  local d="$1" sub
  if [ -f "$d/pyproject.toml" ] && [ -d "$d/gateway" ] && [ ! -f "$d/gateway/pyproject.toml" ]; then
    echo "$d"; return
  fi
  if [ -f "$d/gateway/pyproject.toml" ] && [ -d "$d/gateway/gateway" ]; then
    echo "$d/gateway"; return
  fi
  set -- "$d"/*/
  if [ "$#" -eq 1 ] && [ -d "$1" ]; then
    sub="${1%/}"
    if [ -f "$sub/pyproject.toml" ] && [ -d "$sub/gateway" ] && [ ! -f "$sub/gateway/pyproject.toml" ]; then
      echo "$sub"; return
    fi
    if [ -f "$sub/gateway/pyproject.toml" ] && [ -d "$sub/gateway/gateway" ]; then
      echo "$sub/gateway"; return
    fi
  fi
}

SRC="${GATEWAY_REPRO_REPO:-$PWD}"
case "$SRC" in
  http://*|https://*|git@*|ssh://*) kind=git-url ;;
  *.tar|*.tar.gz|*.tgz|*.zip)
    [ -f "$SRC" ] || die "archive not found: $SRC"
    kind=archive ;;
  *)
    [ -d "$SRC" ] || die "GATEWAY_REPRO_REPO is not a directory, a .tar/.tar.gz/.tgz/.zip archive or a git URL: $SRC"
    kind=dir ;;
esac
case "$kind" in
  dir) SRC="$(cd "$SRC" && pwd)" ;;
  archive) src_dir="$(cd "$(dirname "$SRC")" && pwd)"; SRC="${src_dir%/}/$(basename "$SRC")" ;;
esac

work="$(mktemp -d "${TMPDIR:-/tmp}/gw-repro-10x.XXXXXX")"
cleanup() {
  if [ "${GATEWAY_REPRO_KEEP:-0}" = "1" ]; then
    echo "repro_10x: kept $work" >&2
  else
    rm -rf "$work"
  fi
}
trap cleanup EXIT

clone="$work/src"
mkdir -p "$clone"
case "$kind" in
  git-url)
    command -v git >/dev/null 2>&1 || die "git not found (needed for a git URL source)"
    echo "== clone $SRC${REF:+ @ $REF}"
    rmdir "$clone"
    git clone --quiet "$SRC" "$clone"
    ;;
  archive)
    [ -z "$REF" ] || die "GATEWAY_REPRO_REF needs a git source"
    echo "== extract $(basename "$SRC")"
    # Python extraction: tarfile's "data" filter and zipfile both refuse paths outside the target.
    "$PY" -I - "$SRC" "$clone" <<'PY' || die "cannot extract archive"
import sys, tarfile, zipfile
src, dest = sys.argv[1], sys.argv[2]
if src.endswith(".zip"):
    with zipfile.ZipFile(src) as z:
        z.extractall(dest)
else:
    if not hasattr(tarfile, "data_filter"):
        sys.exit("this Python lacks tarfile extraction filters; use Python >= 3.11.4")
    with tarfile.open(src) as t:
        t.extractall(dest, filter="data")
PY
    ;;
  dir)
    pkg_src="$(find_pkg "$SRC")"
    [ -n "$pkg_src" ] || die "no package in $SRC (expected pyproject.toml + gateway/ or gateway/pyproject.toml)"
    if [ -n "$REF" ]; then
      command -v git >/dev/null 2>&1 || die "git not found (needed for GATEWAY_REPRO_REF)"
      top="$(git -C "$pkg_src" rev-parse --show-toplevel 2>/dev/null)" \
        || die "GATEWAY_REPRO_REF needs a git source"
      echo "== clone $top @ $REF"
      rmdir "$clone"
      git clone --quiet --no-local --no-hardlinks "$top" "$clone"
    else
      echo "== copy $pkg_src"
      if command -v git >/dev/null 2>&1 && git -C "$pkg_src" rev-parse HEAD >/dev/null 2>&1; then
        dirty=""
        [ -z "$(git --no-optional-locks -C "$pkg_src" status --porcelain 2>/dev/null)" ] \
          || dirty=" (working tree has uncommitted changes; copied as is)"
        echo "   source commit $(git -C "$pkg_src" rev-parse HEAD)$dirty"
      fi
      (cd "$pkg_src" && tar -cf - \
          --exclude=./.git --exclude=.venv --exclude=venv --exclude=__pycache__ \
          --exclude='*.py[cod]' --exclude=.pytest_cache --exclude=.mypy_cache \
          --exclude=.ruff_cache --exclude='*.egg-info' --exclude=.env --exclude='.env.*' .) \
        | (cd "$clone" && tar -xf -)
    fi
    ;;
esac
if [ -n "$REF" ]; then
  git -C "$clone" -c advice.detachedHead=false checkout --quiet "$REF" \
    || die "cannot check out ref $REF"
fi
if [ -e "$clone/.git" ]; then
  echo "   commit $(git -C "$clone" rev-parse HEAD)"
fi

pkg="$(find_pkg "$clone")"
[ -n "$pkg" ] || die "no package found (expected gateway/pyproject.toml or pyproject.toml + gateway/ in the source)"

echo "== venv + pip install -e .[dev]"
"$PY" -m venv "$work/venv"
vpy="$work/venv/bin/python"
"$vpy" -m pip install --quiet --upgrade pip >/dev/null
(cd "$pkg" && "$vpy" -m pip install --quiet -e ".[dev]")

# Runner kept outside the clone. Prints one JSON line: the full response plus a canonical digest.
runner="$work/run_once.py"
cat >"$runner" <<'PY'
import hashlib
import json
import sys

from gateway.demo import run

scenario, seed = sys.argv[1], int(sys.argv[2])
response, _ = run(scenario, seed)
canonical = json.dumps(response, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
print(json.dumps({
    "pass": response["pass"],
    "audit_root": response["audit_root"],
    "steps_auto": response["steps_auto"],
    "steps_held": response["steps_held"],
    "response_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
    "failed_steps": [v["step"] for v in response["verdicts"] if v["expected"] != v["actual"]],
}, sort_keys=True))
PY

expected_for() {
  case "$1" in
    S1) echo "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 7 1" ;;
    S2) echo "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 2 0" ;;
    S3) echo "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 1 2" ;;
  esac
}

field() {  # field <json-line> <key>
  "$vpy" -I -c 'import json, sys; print(json.loads(sys.argv[1])[sys.argv[2]])' "$1" "$2"
}

for sc in S1 S2 S3; do
  read -r want_root want_auto want_held <<<"$(expected_for "$sc")"
  want_line="pass=True audit_root=$want_root steps_auto=$want_auto steps_held=$want_held"
  first=""
  for i in $(seq 1 "$RUNS"); do
    out="$(cd "$work" && env -u GATEWAY_SERVER_SECRET -u GATEWAY_SQLITE_PATH \
             DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN="$token_table" \
             "$vpy" -I "$runner" "$sc" "$SEED")" \
      || die "$sc run $i: gateway.demo.run failed"
    got_line="pass=$(field "$out" pass) audit_root=$(field "$out" audit_root)"
    got_line="$got_line steps_auto=$(field "$out" steps_auto) steps_held=$(field "$out" steps_held)"
    if [ "$got_line" != "$want_line" ]; then
      echo "MISMATCH $sc run $i/$RUNS" >&2
      echo "  expected: $want_line" >&2
      echo "  actual:   $got_line" >&2
      echo "  failed steps: $(field "$out" failed_steps)" >&2
      exit 1
    fi
    digest="$(field "$out" response_sha256)"
    if [ -z "$first" ]; then
      first="$digest"
    elif [ "$digest" != "$first" ]; then
      echo "MISMATCH $sc run $i/$RUNS: response JSON differs from run 1" >&2
      echo "  expected response sha256: $first" >&2
      echo "  actual response sha256:   $digest" >&2
      exit 1
    fi
  done
  echo "$sc: $RUNS/$RUNS identical, pass=true, audit_root=$want_root steps_auto=$want_auto steps_held=$want_held"
done

echo "REPRO PASS: S1, S2, S3 seed=$SEED reproduced $RUNS times with the recorded v3 audit_root values"
