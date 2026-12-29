This GitHub repository uses a dedicated "test" Tailscale account to authenticate Tailscale during CI runs. Each Docker container creates a new authorized machine in that test account. The machines are authorized with [ephemeral auth keys][] and are automatically cleaned up.

This authkey is stored in a [GitHub Action secret][] with the name `TAILSCALE_CI_KEY`. To test OAuth authkey compatibility, a Tailscale OAuth client secret is stored as `TAILSCALE_OAUTH_CLIENT_SECRET`. If you are a Collaborator on this repository, you can open a GitHub CodeSpace and these secrets will be pre-populated for you in the environment.

To test this role locally, store the Tailscale ephemeral auth key in a `TAILSCALE_CI_KEY` env var and, if running the `oauth` Molecule scenario, add an OAuth client secret in a `TAILSCALE_OAUTH_CLIENT_SECRET` env var.

For the live `role-machine-controller-oauth` Molecule scenario, set `TAILSCALE_CONTROLLER_OAUTH_CLIENT_ID` and `TAILSCALE_CONTROLLER_OAUTH_CLIENT_SECRET` to credentials for a test tailnet with the **Auth Keys: Write** scope and permission to issue `tag:ci-worker`. For local testing, `TAILSCALE_CONTROLLER_OAUTH_TAG` can select another tag the client is allowed to issue.

Recommended: install `direnv` and configure a `.envrc` file using `.envrc.example` as an example. `direnv` will automatically prepare your local environment when working inside this project.

Alternatively for [Molecule][] testing, you can use a [Headscale][] container that is spun up as part of the create/prepare steps. To do this, set a `USE_HEADSCALE` env variable.

For example:

```bash
USE_HEADSCALE=true molecule test
```

## Running several tests at once

Plain `molecule` commands all use the same container names and temp directory, so two at once break each other. To run scenarios side by side, from one checkout or several git worktrees, give each run a name:

```bash
make molecule SCENARIO=role-machine-default RUN=a-label
MOLECULE_DISTRO=geerlingguy/docker-debian13-ansible:latest make molecule SCENARIO=role-machine-default RUN=different-label
```

The run name is added to the container and network names (`instance-a-label`, `headscale-different-label`). Each run also gets its own Molecule temp directory, which is deleted when the test ends. The role always comes from the checkout you run `make` in. A run name can only be used by one run at a time on a machine.

Molecule removes the containers when a test ends, even if it failed. Two cases leave them behind: you interrupt the run, or it can't log out of Tailscale. Remove them with the same scenario and run name:

```bash
make molecule-destroy SCENARIO=role-machine-default RUN=a-label
```

To keep the containers while you work on a scenario, use `make molecule-converge` and `make molecule-verify` with the same two values, then `make molecule-destroy` when you're done.

Don't use `molecule reset` while other runs are in progress. It removes every Molecule container on the machine, not just yours.

## TLS-inspecting networks

If your network re-signs TLS traffic with its own CA (a TLS-inspecting corporate proxy, or a Claude cloud session), the test containers won't trust it. Set `MOLECULE_EXTRA_CA_CERT` to that CA's certificate file, and the prepare step adds it to each test container's trust store.

```bash
MOLECULE_EXTRA_CA_CERT=/path/to/inspecting-ca.crt USE_HEADSCALE=true molecule test
```

[ephemeral auth keys]: https://tailscale.com/kb/1111/ephemeral-nodes/
[github action secret]: https://docs.github.com/en/actions/reference/encrypted-secrets
[molecule]: https://ansible.readthedocs.io/projects/molecule/
[headscale]: https://github.com/juanfont/headscale/
