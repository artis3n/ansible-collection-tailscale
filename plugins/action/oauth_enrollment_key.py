# Copyright (c) artis3n.tailscale contributors
# SPDX-License-Identifier: MIT

import json
from urllib.parse import urlencode

from ansible.errors import AnsibleActionFail
from ansible.module_utils.urls import open_url
from ansible.plugins.action import ActionBase


def _post(path, body, headers, response_field, operation):
    try:
        with open_url(
            'https://api.tailscale.com/api/v2/' + path,
            method='POST',
            data=body,
            headers=headers,
            follow_redirects='none',
            use_netrc=False,
            timeout=30,
        ) as response:
            value = json.load(response).get(response_field)
            if isinstance(value, str) and value:
                return value
    except (OSError, ValueError, AttributeError):
        pass
    # Request and response details can contain credentials.
    raise AnsibleActionFail(f'Tailscale API failed to {operation}.')


class ActionModule(ActionBase):
    _requires_connection = False

    def run(self, tmp=None, task_vars=None):
        self._task.no_log = True
        result = super().run(tmp, task_vars)
        if self._task.check_mode:
            result.update(skipped=True, changed=False)
            return result

        args = self._task.args
        token = _post(
            'oauth/token',
            urlencode({
                'grant_type': 'client_credentials',
                'client_id': args['client_id'],
                'client_secret': args['client_secret'],
            }),
            {'Content-Type': 'application/x-www-form-urlencoded'},
            'access_token',
            'exchange the OAuth credentials',
        )
        auth_key = _post(
            'tailnet/-/keys',
            json.dumps({
                'capabilities': {
                    'devices': {
                        'create': {
                            'reusable': False,
                            'ephemeral': args['ephemeral'],
                            'preauthorized': args['preauthorized'],
                            'tags': args['tags'],
                        },
                    },
                },
                'expirySeconds': args['expiry_seconds'],
            }),
            {'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
            'key',
            'create an enrollment key',
        )
        if not auth_key.startswith('tskey-auth-') or any(char.isspace() for char in auth_key):
            raise AnsibleActionFail('Tailscale API returned an invalid enrollment key.')
        result.update(changed=True, key=auth_key)
        return result
