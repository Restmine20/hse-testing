from secrets import token_hex

import pytest

from ru.hse.client.Client import Client
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class TestServerClientSystem:
    @pytest.fixture(autouse=True)
    def setup_client(self, server_url):
        self.client = Client(server_url, None)

    def test_client_register_success(self):
        login = f"loginRegisterCorrect_{token_hex(8)}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert isinstance(account.active_session, int)
        self.client.logout(account)

    def test_client_login_success(self):
        login = f"loginCorrectForRelogin_{token_hex(8)}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)
        account = self.client.login(login, "somePassword")
        assert account is not None
        assert isinstance(account.active_session, int)
        self.client.logout(account)

    def test_balance_deposit_withdraw_and_insufficient_funds(self):
        account = self.client.register(f"balance_{token_hex(8)}", "somePassword")
        assert self.client.get_balance(account) == 0.0
        assert self.client.deposit(account, 100.0) == 100.0
        assert self.client.withdraw(account, 25.0) == 75.0

        with pytest.raises(OperationException) as error:
            self.client.withdraw(account, 100.0)
        assert error.value.response.code == OperationResponse.NO_MONEY
        assert error.value.response.body == 75.0
        assert self.client.get_balance(account) == 75.0
        assert self.client.logout(account)
        assert account.active_session is None
        with pytest.raises(OperationException) as error:
            self.client.get_balance(account)
        assert error.value.response.code == OperationResponse.NOT_LOGGED

    def test_incorrect_password_does_not_authorise(self):

        login = f"password_{token_hex(8)}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)
        with pytest.raises(OperationException) as error:
            self.client.login(login, "differentPassword")
        assert error.value.response.code == OperationResponse.NO_USER_INCORRECT_PASSWORD
