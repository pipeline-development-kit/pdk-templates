# pdk-templates task runner. `just ci` runs exactly what CI runs, in the same order.
# CI installs tools first (`just bootstrap`); `ci` deliberately does not depend on it.

set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Install pinned development tools (PyYAML for the YAML lint gate).
bootstrap:
    python3 -m pip install -r requirements-dev.txt

# Run every unit and repository test, including the sync-spec shell tests.
test:
    python3 -m unittest discover -s tests -t .
    sh tests/sync_spec_test.sh

# Run everything, ignoring the affected-only filter (same as `test` here).
test-all: test

# Re-record snapshots. pdk-templates has none yet (templates arrive with WP22).
golden:
    @echo "golden: nothing to do in pdk-templates yet"

# Template smoke tests and the nightly cross-repository suite arrive later.
e2e:
    @echo "e2e: nothing to do in pdk-templates yet"

# Mutation testing applies to the Rust crates in pdk-cli and pdk-synth-github.
mutants:
    @echo "mutants: nothing to do in pdk-templates yet"

# JSON and YAML well-formedness. clippy, rustfmt and eslint have nothing to check yet.
lint:
    python3 scripts/check_json.py .
    python3 scripts/check_yaml.py .

# Vendor the pdk-spec release pinned in spec.lock into vendor/spec/.
sync-spec:
    sh scripts/sync-spec.sh

# Exactly what CI runs, in the same order.
ci: lint test
