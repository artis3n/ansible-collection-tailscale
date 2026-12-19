# AGENTS.md

`artis3n.tailscale` is an Ansible collection published to Galaxy. Its one role, `artis3n.tailscale.machine` (`roles/machine/`), installs Tailscale on Linux hosts and joins them to a tailnet with `tailscale up`.

## Conventions

- **Variable names**: role variables use the `tailscale_` prefix, internal ones included; lint skips `var-naming[no-role-prefix]`, so nothing else checks this. A few user-facing variables, such as `state`, `verbose` and `release_stability`, have no prefix.
- **Fact access**: dot notation (`ansible_facts.distribution`), not brackets.
- **Check mode**: every role must work under `ansible-playbook --check --diff` and under `check_mode: true`, and report no changes on a host that is already configured. Conditions use `tailscale_check_mode`, which `tasks/main.yml` sets, because `ansible_check_mode` is only true for `--check`. Tasks that run read-only commands set `check_mode: false`. Tasks that need a result check mode can't produce are skipped, and a `changed` debug task reports what would happen.
- **Public interface**: users set the variables in `roles/machine/defaults/main.yml` in their playbooks, so renaming one or changing what its default does breaks those playbooks.

## Role invariants

- **Re-authentication**: `tailscale up` reruns only when the node is offline or the state file changes. That file (`$XDG_STATE_HOME/artis3n-tailscale/state`, rendered from `tasks/templates/state.j2`) holds a SHA-256 of the final `tailscale up` arguments, plus the auth key when `auth_key_in_state` is true. Changing how `tailscale_args_string` is assembled in `tasks/install.yml` changes that hash, so every existing node re-authenticates on its first run after users upgrade. Say so in the PR when a change does this.
- **Auth key secrecy**: every task whose arguments or output contain the auth key sets `no_log: "{{ not (insecurely_log_authkey | bool) }}"`, and error output is shown only after `replace(tailscale_authkey, 'REDACTED')`. New tasks that touch the key follow the same pattern.

## Change checklists

A change is done when every item on its list is done.

- **New user-facing variable**: a default with a comment in `defaults/main.yml`; a `### <name>` section under `## Variables` in `roles/machine/README.md`; a validation task in `tasks/main.yml` when only some values are legal.
- **New distribution**: add it to a family's match in `tasks/determine_distro_family.yml` (for the Debian, CentOS and openSUSE families, that match is a list in `vars/main.yml`), or add a new family: a branch there plus `tasks/<family>/install.yml` and `uninstall.yml`; a test image in the matrix in `.github/workflows/pull_request_target.yml`; an entry in the supported-OS lists in both `README.md` and `roles/machine/README.md`.
- **New Molecule scenario**: `extensions/molecule/role-machine-<name>/molecule.yml` holding `scenario.name` plus only the overrides it needs (most reuse `role-machine-default`'s `prepare.yml`, `verify.yml` and `cleanup.yml`); playbooks that target `hosts: instances`; if it defines its own `platforms`, `${MOLECULE_SUFFIX}` on every container and network name, and test containers in the `instances` group; a job in `pull_request_target.yml`.

## Verifying

- **Lint**: run `make install` once, then `make lint`. It is the same pre-commit run as CI's lint job, including `ansible-lint --profile=production`, and every change must pass it.
- **Molecule**: scenarios live in `extensions/molecule/`, with shared config in `.config/molecule/config.yml`. Run one with `make molecule SCENARIO=role-machine-<name> RUN=<run>`, where `<run>` is a name no other run on the machine is using. Other sessions may share this Docker host, and this keeps your containers, temp files and role separate from theirs. A test that ends removes its own containers, unless it was interrupted or couldn't log out of Tailscale; then use `make molecule-destroy` with the same two values. Never use `molecule reset`, which removes every Molecule container on the machine. Plain `uv run molecule test --scenario-name role-machine-<name>` from `extensions/`, as CI does, uses fixed names, so only one can run at a time. A fresh clone lacks three things Molecule needs:
  - **Path** (plain `molecule` only; `make molecule` works from any path, including a git worktree): the checkout must sit at `…/collections/ansible_collections/artis3n/tailscale`, because Molecule finds the collection by walking four directories up from `extensions/`. In a plain clone, `artis3n.tailscale.machine` fails to resolve. A symlink at that path works only if `MOLECULE_PROJECT_DIRECTORY` is also set to its `extensions` directory, because Molecule resolves the symlink.
  - **Docker** that can run privileged systemd containers. In a Claude cloud session, start it yourself (`dockerd > /tmp/dockerd.log 2>&1 &`), since setup scripts can't leave it running.
  - **A tailnet**: either `TAILSCALE_CI_KEY`, an ephemeral auth key (the `role-machine-oauth` scenario reads `TAILSCALE_OAUTH_CLIENT_SECRET` instead), or `USE_HEADSCALE=true`, which joins a local Headscale container and needs no key. The Headscale image comes from ghcr.io (`HEADSCALE_IMAGE` overrides it). Headscale's CLI changes between releases, so when this path breaks, look at the Headscale steps in `role-machine-default/prepare.yml` first.
- **Test container network**: test containers get the network they would have in CI or on a real host, so results reflect production: direct connections, no proxy settings. The one addition is a CA certificate for networks that re-sign TLS, as Claude cloud sessions do: set `MOLECULE_EXTRA_CA_CERT` to that CA's file (this repo's cloud environment sets it) and `role-machine-default/prepare_extra_ca.yml` adds it to each test container's trust store.
- **When Molecule can't run**: when a test container still can't reach a package mirror or Tailscale, say so in your report and leave the end-to-end check to CI. On `pull_request_target`, once a maintainer approves the `E2E` environment, CI runs the default and check-mode scenarios on every distro image and most other scenarios on one image each. Four scenarios run against Headscale on `pull_request`, with no approval, using the PR's own copy of the workflow.

## Agent skills

Work in this repo uses [Matt Pocock's skills](https://github.com/mattpocock/skills). In Claude Code they come from the `mattpocock-skills` plugin, which `.claude/settings.json` enables; install it once per clone with `claude plugin install mattpocock-skills@claude-plugins-official --scope project`. The sections below configure the skills for this repo.

### Issue tracker

Issues and specs live in this repo's GitHub Issues (`artis3n/ansible-collection-tailscale`), managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The default triage vocabulary, except that `needs-info` maps to the existing `bug:needs-reproduction` label. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root, both created when first needed. See `docs/agents/domain.md`.
