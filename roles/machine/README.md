# artis3n.tailscale.machine  <!-- omit in toc -->

[![Ansible Role](https://img.shields.io/ansible/role/d/artis3n/tailscale)](https://galaxy.ansible.com/ui/standalone/roles/artis3n/tailscale/)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/artis3n)](https://github.com/sponsors/artis3n)
[![GitHub followers](https://img.shields.io/github/followers/artis3n?style=social)](https://github.com/artis3n/)

This role installs and configures [Tailscale][] on a Linux target.

Supported operating systems:
- Debian / Ubuntu / Linux Mint
- CentOS / RedHat
- Rocky Linux / AlmaLinux
- Amazon Linux 2023
- Fedora
- Arch Linux
- OpenSUSE
- Oracle Linux
- Raspbian

See the [CI worfklow](https://github.com/artis3n/ansible-role-tailscale/blob/main/.github/workflows/pull_request_target.yml) for the list of distribution versions actively tested in each pull request.

<div align="center">
  <a href="https://asciinema.org/a/g8P2DT45oedUaxXSKGBKpU2Dl"><img src="docs/demo.gif" width=650 height=450></a>
</div>

- [Variables](#variables)
  - [tailscale\_authkey](#tailscale_authkey)
  - [tailscale\_oauth\_client\_id](#tailscale_oauth_client_id)
  - [tailscale\_oauth\_client\_secret](#tailscale_oauth_client_secret)
  - [tailscale\_oauth\_authkey\_expiry\_seconds](#tailscale_oauth_authkey_expiry_seconds)
  - [state](#state)
  - [tailscale\_tags](#tailscale_tags)
  - [tailscale\_manage\_binaries\_skip](#tailscale_manage_binaries_skip)
  - [tailscale\_up\_skip](#tailscale_up_skip)
  - [tailscale\_logout\_skip](#tailscale_logout_skip)
  - [tailscale\_args](#tailscale_args)
  - [tailscale\_oauth\_ephemeral](#tailscale_oauth_ephemeral)
  - [tailscale\_oauth\_preauthorized](#tailscale_oauth_preauthorized)
  - [insecurely\_log\_authkey](#insecurely_log_authkey)
  - [release\_stability](#release_stability)
  - [tailscale\_up\_timeout](#tailscale_up_timeout)
  - [verbose](#verbose)
- [Outputs](#outputs)
- [Check mode](#check-mode)
- [Errors during execution](#errors-during-execution)
- [Example Playbooks](#example-playbooks)
- [Dependencies](#dependencies)
  - [Collections](#collections)

## Variables

Enrollment uses either `tailscale_authkey` or the controller OAuth credential pair.
Set `tailscale_up_skip: true` to install without enrollment.

If you are uninstalling Tailscale (`state: absent`),
neither `tailscale_authkey` nor `tailscale_up_skip` is required.

Set `tailscale_tags` for either OAuth workflow.

### tailscale_authkey

A Tailscale Node Authorization auth key.

A Node Authorization key can be generated under your Tailscale account. The role supports two type of keys:

- Auth key (`tskey-auth-XXX-YYYYY`) <https://login.tailscale.com/admin/authkeys>
- OAuth key (`tskey-client-XXX-YYYY`) <https://login.tailscale.com/admin/settings/oauth>

> [!IMPORTANT]
> Entering an OAuth key additionally leverages the following role variables:
>
> `tailscale_tags` (required),
>
> `tailscale_oauth_ephemeral` (defaults to `true`),
>
> and `tailscale_oauth_preauthorized` (defaults to `false`).

Note that Auth keys expire up to a maximum of 90 days after they are generated. OAuth keys (OAuth client secret) do not expire unless revoked, and the OAuth access token generated during playbook execution expires after 1 hour.

For more information, see Tailscale's [OAuth clients](https://tailscale.com/docs/features/oauth-clients) page, especially [Generating long-lived auth keys](https://tailscale.com/docs/features/oauth-clients#generating-long-lived-auth-keys).

If an OAuth key is used, be sure to grant the `auth_keys` scope to the OAuth client.

<img width="45%" height="45%" alt="OAuth scopes screen" src="https://github.com/user-attachments/assets/fe01ad69-a9b9-424b-9d1f-4bdd5d1a0fba" />

This value should be treated as a sensitive secret.

### tailscale_oauth_client_id

**Default**: `""`

OAuth client ID for the Tailscale-hosted tailnet. Set it together with
[`tailscale_oauth_client_secret`](#tailscale_oauth_client_secret) to opt in to controller-side enrollment.
Grant the client **Auth Keys: Write** and permission for the device tags in
[`tailscale_tags`](#tailscale_tags). The controller needs HTTPS access to `api.tailscale.com`.

### tailscale_oauth_client_secret

**Default**: `""`

OAuth client secret for controller-side enrollment. Provide it through an Ansible credential source
and leave `tailscale_authkey` empty. The OAuth client secret and bearer token stay on the controller.
When the role needs to enroll the node or run an explicit reauthentication, it generates a single-use
auth key and passes it to Tailscale through a temporary file readable only by root. The target needs
Tailscale's `file:` auth-key support. The role deletes the file after normal completion or failure;
a connection loss can interrupt cleanup, so the key also expires. Secret-bearing tasks in this
workflow suppress output, even with `insecurely_log_authkey: true`.

Controller OAuth uses the default Tailscale login server. Use the existing `tailscale_authkey` path
for Headscale. Changing the generated key never affects role state. For explicit reauthentication,
set `--force-reauth` in `tailscale_args` for the run that needs it.

### tailscale_oauth_authkey_expiry_seconds

**Default**: `3600`

Requested lifetime of a controller-generated auth key in seconds, from 1 to 3600. The key also
expires when used successfully.

### state

**Default**: `latest`

Whether to install or uninstall Tailscale on a Linux machine.

If defined, `state` must be either `latest`, `present`, or `absent`.

This role uses `latest` by default to help ensure your software remains up-to-date and incorporates the latest security and product features. For users who desire more control over configuration drift, `present` will not update Tailscale if it is already installed.

Changes to [`tailscale_args`](#tailscale_args) will be applied under both `latest` and `present`; this parameter only impacts the version of Tailscale installed to the target system.

If set to `absent`, this role will log the node out of your tailnet (if already authenticated), stop and disable the Tailscale service, and remove all Tailscale artifacts added to the system. If [`tailscale_manage_binaries_skip`](#tailscale_manage_binaries_skip) is `true`, the Tailscale package, its configuration, and `/var/lib/tailscale` are kept.

Logging out requires the Tailscale daemon to be running. If it is not running on a node that this role set up and has not uninstalled yet, the role fails before changing anything; see [`tailscale_logout_skip`](#tailscale_logout_skip). On any other node, the role continues and prints that the node was not logged out.

Unless the node is [ephemeral](https://tailscale.com/kb/1111/ephemeral-nodes), it stays listed in the Tailscale admin console until you remove it there.

Note that neither `tailscale_authkey` nor `tailscale_up_skip` is required if `state` is set to `absent`.

### tailscale_tags

**Default**: `[]`

Apply supplied tags to the Tailscale nodes configured by this role (via the `--advertise-tags` flag to `tailscale up`).  For more information, see [What are tags?](https://tailscale.com/kb/1068/acl-tags?q=acl%20tag#what-are-acl-tags)

> [!NOTE]
> Tags are required for direct OAuth and controller-side OAuth.

Entries should not include `tag:`. For example, `tailscale_tags: ['worker']` translates to `--advertise-tags=tag:worker`.

### tailscale_manage_binaries_skip

**Default**: `false`

Whether to skip installing and uninstalling the Tailscale package. Helpful on immutable systems, where the package is part of the image.

### tailscale_up_skip

**Default**: `false`

Whether to install and configure Tailscale as a service but skip running `tailscale up`. Helpful when packaging up a Tailscale installation into a build process, such as AMI creation, when the server should not yet authenticate to your Tailscale network.

### tailscale_logout_skip

**Default**: `false`

Whether to skip `tailscale logout` when `state` is `absent`. Use this when the Tailscale daemon is not running and you don't want to start it, or when it can't start.

> [!CAUTION]
> Remove the device in the Tailscale admin console as well. Otherwise the node stays in your tailnet, and if you also set `tailscale_manage_binaries_skip`, starting the service reconnects it.

### tailscale_args

Pass command-line arguments to `tailscale up`.

Note that the [command][ansible.builtin.command] module is used, which does not support subshell expressions (`$()`) or bash operations like `;` and `&`. Only `tailscale up` arguments can be passed in.

> [!CAUTION]
> **Do not use this for `--authkey`.**
> Use the `tailscale_authkey` variable instead.
>
> **Do not use this for `--advertise-tags`.**
> Use the `tailscale_tags` variable instead.
>
> **Do not use this for `--timeout`.**
> Use the `tailscale_up_timeout` variable instead.

Any stdout/stderr output from the `tailscale` binary will be printed. Since the tasks move quickly in this section, a 5 second pause is introduced to grant more time for users to realize a message was printed.

![printed stdout](docs/images/printed_stdout.png)

Stderrs will continue to fail the role's execution. The sensitive `--authkey` value will be redacted by default. If you need to view the unredacted value, see [`insecurely_log_authkey`](#insecurely_log_authkey).

Note that:

> Flags are not persisted between runs; you must specify all flags each time.
>
> ...
>
> In Tailscale v1.8 or later, if you forget to specify a flag you added before,
> the CLI will warn you and provide a copyable command that includes all existing flags.

<small>

\- [docs: tailscale up][tailscale up docs]

</small>

### tailscale_oauth_ephemeral

> [!NOTE]
> Used for direct OAuth and controller-side OAuth.

**Default**: `true`

Register as an [ephemeral node](https://tailscale.com/kb/1111/ephemeral-nodes), if `true`.

### tailscale_oauth_preauthorized

> [!NOTE]
> Used for direct OAuth and controller-side OAuth.

**Default**: `false`

Skip [manual device approval](https://tailscale.com/kb/1099/device-approval), if `true`.

### insecurely_log_authkey

**Default**: `false`

If set to `true`, the "Bring Tailscale Up" command will include the raw value of the Tailscale authkey when logging any errors encountered during `tailscale up`. By default, the authkey is not logged in successful task completions and is redacted in the `stderr` output by this role if an error occurs.

![redacted authkey](docs/images/redacted_authkey.png)

If you are encountering an error bringing Tailscale up and want the "Bring Tailscale Up" task to _not_ redact the value of the authkey, set this variable to `true`.

Regardless of this variable's setting, the role will still relay Tailscale's error message on that fact if the authkey is invalid:

![invalid authkey](docs/images/invalid_authkey.png)

### release_stability

**Default**: `stable`

Whether to use the Tailscale stable or unstable track.

`stable`:

> Stable releases. If you're not sure which track to use, pick this one.

`unstable`:

> The bleeding edge. Pushed early and often. Expect rough edges!

### tailscale_up_timeout

**Default**: `120`

Defines the timeout duration for the `tailscale up` command in seconds.

>   --timeout duration
>
>    	maximum amount of time to wait for tailscaled to enter a Running state

### verbose

**Default**: `false`

Whether to output additional information during role execution. Helpful for debugging and collecting information to submit in a GitHub issue on this repository.

## Outputs

This role provides the IP v4 and v6 addresses of the Tailscale node as well as the output of `tailscale whois` against the node as facts.
Several key pieces of `whois` information are provided directly, with the rest of the whois output stored as a JSON fact for your convenience.

Outputted facts:

```
tailscale_node_ipv4           (string): The IPv4 address of the Tailscale node.
tailscale_node_ipv6           (string): The IPv6 address of the Tailscale node.
tailscale_node_hostname_full  (string): The full hostname (node.domain.ts.net) of the Tailscale node.
tailscale_node_hostname_short (string): The short hostname (node) of the Tailscale node.
tailscale_node_created_at     (string): The ISO-8601 timestamp the Tailscale node was created.
tailscale_node_tags           (list):   The tags assigned to the Tailscale node.
tailscale_node_services       (list):   The discovered services running on the Tailscale node.
tailscale_node_whois          (dict):   The full output of `tailscale whois` against the Tailscale node.
```

## Check mode

This role supports check mode, through either `ansible-playbook --check --diff` or `check_mode: true`. A host that already matches your configuration reports no changes.

Some results can only be known by making the change, so check mode reports these as a single change each:

- If Tailscale is not installed, the role reports that it would be installed. It does not list the package repository and dependency changes.
- If the configuration differs from the last run or the node is offline, the role reports that `tailscale up` would run.

The [output facts](#outputs) are only set in check mode when the node is online. If later tasks in your play use them, give them a default value.

With `include_role`, `check_mode` has to go under `apply`:

```yaml
- name: Check Tailscale
  ansible.builtin.include_role:
    name: artis3n.tailscale.machine
    apply:
      check_mode: true
```

## Errors during execution

This role will bubble up any stderr messages from the Tailscale binary  to resolve any end-user configuration errors with `tailscale up` arguments.
The `--authkey=` value will be redacted unless [`insecurely_log_authkey`](#insecurely_log_authkey) is set to `true`.

![logged stderr](docs/images/printed_stderr.png)

## Example Playbooks

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        # Example pulling the API key from the env vars on the host running Ansible
        tailscale_authkey: "{{ lookup('env', 'TAILSCALE_KEY') }}"
```

Enable Tailscale SSH:

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        tailscale_authkey: "{{ lookup('env', 'TAILSCALE_KEY') }}"
        tailscale_args: "--ssh"
```

Pass arbitrary command-line arguments:

```yaml
- name: Servers
  hosts: all
  tasks:
    - name: Use Headscale
      include_role:
        name: artis3n.tailscale.machine
      vars:
        tailscale_args: "--login-server='http://localhost:8080'"
        tailscale_authkey: "{{ lookup('env', 'HEADSCALE_KEY') }}"
```

Get verbose output:

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        verbose: true
        tailscale_authkey: "{{ lookup('env', 'TAILSCALE_KEY') }}"
```

Connect using an OAuth client secret:

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        verbose: true
        tailscale_authkey: "{{ lookup('env', 'TAILSCALE_OAUTH_CLIENT_SECRET') }}"
        tailscale_tags:
          - "oauth"
        # Optionally, also include:
        tailscale_oauth_ephemeral: true
        tailscale_oauth_preauthorized: false
```

Enroll using controller-side OAuth:

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        tailscale_oauth_client_id: "{{ lookup('ansible.builtin.env', 'TAILSCALE_OAUTH_CLIENT_ID') }}"
        tailscale_oauth_client_secret: "{{ lookup('ansible.builtin.env', 'TAILSCALE_OAUTH_CLIENT_SECRET') }}"
        tailscale_tags: ["worker"]
        tailscale_oauth_ephemeral: false
```

Install Tailscale, but don't authenticate to the network:

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        tailscale_up_skip: true
```

De-register and uninstall a Tailscale node:

```yaml
- name: Servers
  hosts: all
  roles:
    - role: artis3n.tailscale.machine
      vars:
        state: absent
```

## Dependencies

### Collections

- [`community.general`](https://docs.ansible.com/ansible/latest/collections/community/general/index.html)


[ansible.builtin.command]: https://docs.ansible.com/ansible/latest/collections/ansible/builtin/command_module.html
[tailscale]: https://tailscale.com/
[tailscale up docs]: https://tailscale.com/kb/1080/cli/#up
