"""Static input for Vulture; public API and dynamically called test hooks.

This file is not executed. Each retained name is justified in reports/analysis.md.
No patterns, confidence thresholds or whole directories are excluded.
"""

from unittest.mock import Mock

from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client
from tests.ru.hse.client.TestServerClientSystem import TestServerClientSystem

# Public methods invoked by applications, rather than from within src itself.
ApiClient.ping
IAuthorizationSource.ping
Client.get_account_manager

# Predefined responses form part of the original public API.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.INCORRECT_SESSION_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION

# unittest.mock consumes this descriptor; pytest invokes the autouse fixture.
Mock.side_effect
TestServerClientSystem.setup_client
