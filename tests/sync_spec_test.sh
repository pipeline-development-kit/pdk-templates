#!/bin/sh
# Acceptance tests for scripts/sync-spec.sh (spec.lock / sync-spec contract, pdk-spec ADR 015).
#
# No network: a fake curl that records its arguments and fails is first on PATH.
# Cases run at top level, never inside `if`, and capture exit status explicitly.
set -u

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(dirname -- "$here")
fixture="$here/fixtures/spec-release"

scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT INT TERM

# The fake curl appends each argument on its own line to $scratch/curl-args, then fails.
curl_log="$scratch/curl-args"
FAKE_CURL_LOG=$curl_log
export FAKE_CURL_LOG
mkdir -p "$scratch/bin"
cat > "$scratch/bin/curl" <<'STUB'
#!/bin/sh
for arg in "$@"; do printf '%s\n' "$arg" >> "$FAKE_CURL_LOG"; done
echo "fake curl: no network in tests" >&2
exit 97
STUB
chmod +x "$scratch/bin/curl"
PATH="$scratch/bin:$PATH"
export PATH
unset PDK_SPEC_TARBALL

failures=0
passes=0

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

# tree_listing DIR: every path under DIR, with a checksum for each file.
tree_listing() {
  (cd "$1" && find . | LC_ALL=C sort | while IFS= read -r p; do
    if [ -f "$p" ]; then printf '%s %s\n' "$p" "$(cksum < "$p")"; else printf '%s/\n' "$p"; fi
  done)
}

# Build the release tarball at test time: schema/ and conformance/ at the root.
tarball="$scratch/pdk-spec-0.1.0.tar.gz"
(cd "$fixture" && COPYFILE_DISABLE=1 tar -cf - schema conformance) | gzip -c > "$tarball"
good_sha=$(sha256_of "$tarball")
wrong_sha=0000000000000000000000000000000000000000000000000000000000000000

# new_project NAME LOCK_JSON: a throwaway repo with the script, a lock and a stale vendor/spec/.
new_project() {
  case=$1
  proj="$scratch/$1"
  mkdir -p "$proj/scripts" "$proj/vendor/spec/old"
  cp "$repo/scripts/sync-spec.sh" "$proj/scripts/sync-spec.sh" 2>/dev/null || true
  printf '%s\n' "$2" > "$proj/spec.lock"
  printf 'stale\n' > "$proj/vendor/spec/old/stale.json"
  before=$(tree_listing "$proj/vendor/spec")
  rm -f "$curl_log"
  out=""
  err=""
  case_failed=0
}

# sync_with_tarball PATH / sync_downloading: run the script, capturing stdout, stderr and status.
sync_with_tarball() {
  out=$(PDK_SPEC_TARBALL="$1" sh "$proj/scripts/sync-spec.sh" 2> "$proj.err"); status=$?
  err=$(cat "$proj.err")
}
sync_downloading() {
  out=$(sh "$proj/scripts/sync-spec.sh" 2> "$proj.err"); status=$?
  err=$(cat "$proj.err")
}

# Each case reports only its first failed check; finish counts the case once.
finish() {
  if [ "$case_failed" -eq 0 ]; then passes=$((passes + 1)); echo "ok   $case"; fi
}
fail() {
  failures=$((failures + 1))
  case_failed=1
  echo "FAIL $case: $*"
  echo "  stdout: $out"
  echo "  stderr: $err"
}

# check STATUS MESSAGE: records a failure when STATUS (of the preceding test) is non-zero,
# unless this case has already failed.
check() { [ "$case_failed" -eq 0 ] && [ "$1" -ne 0 ] && fail "$2"; return 0; }

vendor_untouched() { [ "$(tree_listing "$proj/vendor/spec")" = "$before" ]; }
curl_not_called() { [ ! -e "$curl_log" ]; }

# --- unpinned lock is a no-op -------------------------------------------------
new_project unpinned_lock_is_a_noop '{"version": null, "sha256": null}'
sync_downloading
[ "$status" -eq 0 ]; check $? "expected exit 0, got $status"
[ "$out" = "spec.lock is unpinned; nothing to sync" ]; check $? "unexpected stdout"
vendor_untouched; check $? "vendor/spec/ changed"
curl_not_called; check $? "curl was called"
finish

# --- half-pinned lock fails, vendor untouched ---------------------------------
new_project half_pinned_lock_with_only_version_fails_vendor_untouched \
  '{"version": "0.1.0", "sha256": null}'
sync_with_tarball "$tarball"
[ "$status" -ne 0 ]; check $? "expected non-zero exit"
[ "$err" = 'sync-spec: spec.lock: "sha256" must be 64 lowercase hex characters when pinned (got: null)' ]; check $? "unexpected stderr"
vendor_untouched; check $? "vendor/spec/ changed"
curl_not_called; check $? "curl was called"
finish

new_project half_pinned_lock_with_only_sha256_fails_vendor_untouched \
  "{\"version\": null, \"sha256\": \"$good_sha\"}"
sync_with_tarball "$tarball"
[ "$status" -ne 0 ]; check $? "expected non-zero exit"
[ "$err" = 'sync-spec: spec.lock: "version" must be a semver string when pinned (got: null)' ]; check $? "unexpected stderr"
vendor_untouched; check $? "vendor/spec/ changed"
curl_not_called; check $? "curl was called"
finish

# --- an uppercase sha256 is rejected, not normalised --------------------------
upper_sha=$(printf '%s' "$good_sha" | tr 'a-f' 'A-F')
new_project uppercase_sha256_is_rejected_vendor_untouched \
  "{\"version\": \"0.1.0\", \"sha256\": \"$upper_sha\"}"
sync_with_tarball "$tarball"
[ "$status" -ne 0 ]; check $? "expected non-zero exit"
[ "$err" = "sync-spec: spec.lock: \"sha256\" must be 64 lowercase hex characters when pinned (got: $upper_sha)" ]; check $? "unexpected stderr"
vendor_untouched; check $? "vendor/spec/ changed"
curl_not_called; check $? "curl was called"
finish

# --- missing tarball fails, vendor untouched ----------------------------------
new_project missing_tarball_fails_vendor_untouched \
  "{\"version\": \"0.1.0\", \"sha256\": \"$good_sha\"}"
sync_with_tarball "$scratch/does-not-exist.tar.gz"
[ "$status" -ne 0 ]; check $? "expected non-zero exit"
[ "$err" = "sync-spec: PDK_SPEC_TARBALL does not exist: $scratch/does-not-exist.tar.gz" ]; check $? "unexpected stderr"
vendor_untouched; check $? "vendor/spec/ changed"
curl_not_called; check $? "curl was called"
finish

# --- checksum mismatch fails, vendor untouched --------------------------------
new_project checksum_mismatch_fails_vendor_untouched \
  "{\"version\": \"0.1.0\", \"sha256\": \"$wrong_sha\"}"
sync_with_tarball "$tarball"
[ "$status" -ne 0 ]; check $? "expected non-zero exit"
[ "$err" = "sync-spec: checksum mismatch for pdk-spec 0.1.0: spec.lock expects $wrong_sha, tarball is $good_sha" ]; check $? "unexpected stderr"
vendor_untouched; check $? "vendor/spec/ changed"
curl_not_called; check $? "curl was called"
finish

# --- without PDK_SPEC_TARBALL it downloads the release asset ------------------
expected_url="https://github.com/pipeline-development-kit/pdk-spec/releases/download/v0.1.0/pdk-spec-0.1.0.tar.gz"
new_project download_failure_requests_release_asset_url_and_leaves_vendor_untouched \
  "{\"version\": \"0.1.0\", \"sha256\": \"$good_sha\"}"
sync_downloading
[ "$status" -ne 0 ]; check $? "expected non-zero exit"
[ -e "$curl_log" ]; check $? "curl was not called"
[ "$(grep -c '://' "$curl_log" 2>/dev/null)" = 1 ]; check $? "expected exactly one URL argument to curl"
[ "$(grep '://' "$curl_log" 2>/dev/null)" = "$expected_url" ]; check $? "curl got URL '$(grep '://' "$curl_log" 2>/dev/null)'"
printf '%s\n' "$err" | grep -Fqx "sync-spec: download failed: $expected_url"; check $? "unexpected stderr"
vendor_untouched; check $? "vendor/spec/ changed"
finish

# --- matching checksum vendors exactly the fixture and removes stale files ----
new_project matching_checksum_vendors_exactly_fixture_contents_and_removes_stale_files \
  "{\"version\": \"0.1.0\", \"sha256\": \"$good_sha\"}"
sync_with_tarball "$tarball"
[ "$status" -eq 0 ]; check $? "expected exit 0, got $status"
[ "$out" = "vendored pdk-spec 0.1.0 into vendor/spec/" ]; check $? "unexpected stdout"
[ ! -e "$proj/vendor/spec/old/stale.json" ]; check $? "stale file survived"
[ "$(tree_listing "$proj/vendor/spec")" = "$(tree_listing "$fixture")" ]; check $? "vendor/spec/ differs from the fixture"
[ "$(find "$proj/vendor" -name '.sync-spec.*' | wc -l | tr -d ' ')" = 0 ]; check $? "staging directory left behind"
curl_not_called; check $? "curl was called"
finish

# --- cross-check from outside the Python suite: the `test` recipe is exact ----
# The Python suite pins every recipe body, but `python3 -m unittest ... || true`
# would swallow that very check. This suite runs on its own line, so it checks
# the unittest line cannot ignore failures.
case=test_recipe_body_is_exact_so_the_python_suite_cannot_be_swallowed
case_failed=0
out=""
err=""
expected_body='python3 -m unittest discover -s tests -t .
sh tests/sync_spec_test.sh'
actual_body=$(cd "$repo" && just --dump --dump-format json | python3 -I -c '
import json, sys
recipe = json.load(sys.stdin)["recipes"]["test"]
lines = ["".join(f if isinstance(f, str) else "{{...}}" for f in line) for line in recipe["body"]]
deps = [d["recipe"] for d in recipe["dependencies"]]
print("\n".join(lines + ["deps: %s" % deps]))
' 2>&1)
[ "$actual_body" = "$expected_body
deps: []" ]; check $? "test recipe body is not exact: $actual_body"
finish

echo "sync-spec tests: $passes passed, $failures failed"
[ "$failures" -eq 0 ]
