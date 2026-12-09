.PHONY: setup-env
setup-env:
	@test -d ../lithos-dev-tools || git clone https://github.com/Ascot-Software/lithos-dev-tools.git ../lithos-dev-tools
	@../lithos-dev-tools/setup-env.sh --bump-hook .

.PHONY: lint
lint:
	@for f in vocabulary/*.yaml; do uv run linkml lint --config .linkmllint.yaml "$$f" || exit 1; done
	uv run python scripts/lint.py

.PHONY: test
test:
	uv run pytest -q

.PHONY: build
build:
	uv run python scripts/build.py dist

.PHONY: release-script
release-script:
	@test -f scripts/release.mjs || { echo "scripts/release.mjs is missing: run make setup-env" >&2; exit 1; }

node_modules: package-lock.json
	npm ci
	@touch node_modules

.PHONY: release-dry-run
release-dry-run: release-script node_modules
	@node scripts/release.mjs --dry-run $(ARGS)

.PHONY: r
r: release-script node_modules ## Push main, wait for CI, then version, tag, push the tag and watch the release workflow
	@node scripts/release.mjs $(ARGS)

.PHONY: site
site:
	uv run python scripts/spec_site.py site

.PHONY: conformance
conformance:
	@test -n "$(ADAPTER)" || { echo 'usage: make conformance ADAPTER="<command>"' >&2; exit 2; }
	python3 conformance/run.py --adapter "$(ADAPTER)"
