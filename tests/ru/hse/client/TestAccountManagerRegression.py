from unittest import mock

import pytest

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager


@pytest.mark.parametrize("operation", ["register", "login"])
def test_zero_is_a_valid_session_and_can_be_logged_out(operation):
    auth = mock.create_autospec(IAuthorizationSource)
    data = mock.create_autospec(IAccountDataSource)
    getattr(auth, operation).return_value = OperationResponse(0, 0)
    auth.logout.return_value = OperationResponse(0)
    manager = AccountManager(auth, data)

    account = getattr(manager, operation)("user", "somePassword")
    assert account is not None
    assert account.active_session == 0
    assert manager.logout(account)
    auth.logout.assert_called_once_with("user", 0)
    assert account.active_session is None


@pytest.mark.parametrize("operation", ["register", "login"])
@pytest.mark.parametrize("body", [None, "invalid", True, 1.5])
def test_malformed_success_response_is_rejected(operation, body):
    auth = mock.create_autospec(IAuthorizationSource)
    data = mock.create_autospec(IAccountDataSource)
    getattr(auth, operation).return_value = OperationResponse(0, body)
    manager = AccountManager(auth, data)

    assert getattr(manager, operation)("user", "somePassword") is None
    errors = manager.get_exceptions()
    assert len(errors) == 1
    assert errors[0].response.code == OperationResponse.INCORRECT_RESPONSE


def test_exception_list_is_an_independent_snapshot():
    auth = mock.create_autospec(IAuthorizationSource)
    data = mock.create_autospec(IAccountDataSource)
    manager = AccountManager(auth, data)
    manager.login(None, None)
    errors = manager.get_exceptions()
    errors.clear()
    assert len(manager.get_exceptions()) == 1
