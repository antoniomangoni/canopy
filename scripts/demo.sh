#!/usr/bin/env bash
# Build the Canopy demo from nothing on the local stack (docs/specs/B12-demo-script.md):
# reset, load the simulated week, classify, link, flag, verify; optionally judge links and tamper.
set -euo pipefail

BUSINESS="harbour-sim"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${CANOPY_ENV_FILE:-$ROOT/.env}"

usage() {
  cat <<EOF
Usage: scripts/demo.sh [--no-reset] [--judge] [--tamper] [--help]

Builds the demo on the local Supabase stack (start it first with: supabase start).

  --no-reset   keep the current database; re-run the pipeline on it (every step is safe to re-run)
  --judge      also propose judged links with Claude (canopy link $BUSINESS --judge);
               needs ANTHROPIC_API_KEY or ant auth login, and costs money on the first run (then cached)
  --tamper     finish with the tamper demo (canopy tamper $BUSINESS --yes); leaves the log rewritten
  --help       show this

Reads SUPABASE_URL and SUPABASE_SERVICE_KEY from \$CANOPY_ENV_FILE, else .env at the repo root.
EOF
}

fail() { echo "demo.sh: $*" >&2; exit 2; }

RESET=1
TAMPER=0
JUDGE=0
for arg in "$@"; do
  case "$arg" in
    --no-reset) RESET=0 ;;
    --tamper) TAMPER=1 ;;
    --judge) JUDGE=1 ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; fail "unknown option: $arg" ;;
  esac
done

# --- Preflight: nothing changes until all of this holds -----------------------------

for tool in supabase uv; do
  command -v "$tool" >/dev/null 2>&1 || fail "$tool is not on PATH"
done
[ -f "$ENV_FILE" ] || fail "no env file at $ENV_FILE (copy .env.example to .env and fill it in)"

# Read a KEY=value line without sourcing the file; strips surrounding quotes.
env_value() {
  local line
  line="$(grep -E "^[[:space:]]*$1=" "$ENV_FILE" | tail -n 1 || true)"
  line="${line#*=}"
  line="${line%\"}"; line="${line#\"}"; line="${line%\'}"; line="${line#\'}"
  printf '%s' "$line"
}

URL="$(env_value SUPABASE_URL)"
[ -n "$URL" ] || fail "SUPABASE_URL is not set in $ENV_FILE"
[ -n "$(env_value SUPABASE_SERVICE_KEY)" ] || fail "SUPABASE_SERVICE_KEY is not set in $ENV_FILE (see: supabase status)"
HOST="${URL#*://}"; HOST="${HOST%%/*}"; HOST="${HOST%:*}"
case "$HOST" in
  127.0.0.1|localhost) ;;
  *) fail "SUPABASE_URL points at $HOST; demo.sh only runs against the local stack (it resets the database)" ;;
esac

# --- Steps ------------------------------------------------------------------------

step() {
  local name="$1"; shift
  echo
  echo "==> $name"
  local code=0
  "$@" || code=$?
  if [ "$code" -ne 0 ]; then
    echo "demo.sh: $name failed (exit $code)" >&2
    exit "$code"
  fi
}

in_dir() { local dir="$1"; shift; (cd "$dir" && "$@"); }
canopy() { in_dir "$ROOT/pipeline" uv run --env-file "$ENV_FILE" canopy "$@"; }

if [ "$RESET" -eq 1 ]; then
  step "Reset the local database (migrations and seed)" in_dir "$ROOT" supabase db reset
fi
step "Load the simulated week" in_dir "$ROOT/sim" uv run --env-file "$ENV_FILE" harbour-sim
step "Classify actions and commitments" canopy classify "$BUSINESS"
step "Derive links" canopy link "$BUSINESS"
if [ "$JUDGE" -eq 1 ]; then
  step "Propose judged links with Claude" canopy link "$BUSINESS" --judge
fi
step "Run the flag rules" canopy flag "$BUSINESS"
step "Verify the record" canopy verify --business "$BUSINESS"

if [ "$TAMPER" -eq 1 ]; then
  if canopy tamper --help >/dev/null 2>&1; then
    step "Tamper with the record (local only)" canopy tamper "$BUSINESS" --yes
  else
    echo
    echo "==> Tamper demo skipped: canopy tamper is not on this branch yet (B11)."
  fi
fi

cat <<EOF

Done. Expected flags on $BUSINESS:
  disclosure             incident C: Sam's pay rate posted to #staff
  unfollowed_commitment  incident B: Wren's late-arrival policy met, no warning
  unsourced_action       incident A: a 3,100 SEK payment no input asked for

To see it in the app, put these in app/.env.local and run: npm --prefix app run dev
  VITE_SUPABASE_URL=http://127.0.0.1:54321
  VITE_SUPABASE_ANON_KEY=<anon key from: supabase status>
  VITE_BUSINESS_ID=$BUSINESS
EOF
