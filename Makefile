.PHONY: setup-env
setup-env:
	@test -d ../lithos-dev-tools || git clone https://github.com/Ascot-Software/lithos-dev-tools.git ../lithos-dev-tools
	@../lithos-dev-tools/setup-env.sh --bump-hook .
