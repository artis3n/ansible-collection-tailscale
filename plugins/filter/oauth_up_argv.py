# Copyright (c) artis3n.tailscale contributors
# SPDX-License-Identifier: MIT

import shlex

from ansible.errors import AnsibleFilterError


def oauth_up_argv(arguments):
    try:
        argv = shlex.split(arguments)
    except ValueError:
        raise AnsibleFilterError('Could not parse tailscale_args for controller OAuth.') from None

    reserved = {'authkey', 'auth-key', 'client-secret', 'client-id', 'id-token', 'login-server'}
    for argument in argv:
        if argument.startswith('-') and argument.split('=', 1)[0].lstrip('-') in reserved:
            raise AnsibleFilterError('Controller OAuth manages authentication and requires the default Tailscale login server.')
    return argv


class FilterModule:
    def filters(self):
        return {'oauth_up_argv': oauth_up_argv}
