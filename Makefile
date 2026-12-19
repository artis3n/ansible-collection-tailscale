#!/usr/bin/env make

# Install uv via your preferred method: https://docs.astral.sh/uv/getting-started/installation/
.PHONY: install
install:
	uv sync
	uv run pre-commit install --install-hooks
	uv run ansible-galaxy install -r requirements.yml

.PHONY: clean
clean:
	rm -rf ./.ansible-dependencies
	uv cache clean
	rm -rf .venv

.PHONY: update
update:
	uv sync --upgrade
	uv run pre-commit autoupdate

.PHONY: lint
lint:
	#uv run ansible-lint --profile=production
	uv run pre-commit run -a

# Gives a run its own container names, network and temp directory
molecule_run = case "$$RUN" in \
	  ""|[!a-z]*|*[!a-z0-9-]*|*-) \
	    echo "RUN must be lowercase letters, digits and hyphens, starting with a letter" >&2; exit 1 ;; \
	esac; \
	unset MOLECULE_PROJECT_DIRECTORY; \
	export MOLECULE_SUFFIX="-$$RUN" MOLECULE_EPHEMERAL_DIRECTORY="$$HOME/.ansible/tmp/molecule.$$RUN"; \
	cd extensions

# Example: make molecule SCENARIO=role-machine-default RUN=a-label
.PHONY: molecule
molecule:
	@$(molecule_run); \
	mkdir -p "$$HOME/.ansible/tmp"; \
	mkdir "$$MOLECULE_EPHEMERAL_DIRECTORY" 2>/dev/null || \
	  { echo "RUN=$$RUN is in use. Choose another label, or run make molecule-destroy to remove it." >&2; exit 1; }; \
	trap 'rm -rf "$$MOLECULE_EPHEMERAL_DIRECTORY"' EXIT INT TERM; \
	uv run molecule test --scenario-name "$$SCENARIO"

# Like `make molecule`, but these keep the containers until molecule-destroy
.PHONY: molecule-converge molecule-verify
molecule-converge molecule-verify: molecule-%:
	@$(molecule_run); uv run molecule $* --scenario-name "$$SCENARIO"

.PHONY: molecule-destroy
molecule-destroy:
	@$(molecule_run); uv run molecule destroy --scenario-name "$$SCENARIO" && rm -rf "$$MOLECULE_EPHEMERAL_DIRECTORY"

.PHONY: test
test: testd
	cd roles/machine && make test-absent

.PHONY: testd
testd:
	cd roles/machine && make test-default
