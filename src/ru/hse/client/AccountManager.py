from collections import deque
from collections.abc import Callable
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ) -> None:
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        # Keep the existing server protocol. This prefix is not a password hash.
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(
                OperationResponse(OperationResponse.ALREADY_INITIATED)
            )
        if auth_source is None or data_source is None:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def _record_error(self, code: int, body: object = None) -> None:
        self.register_exception(OperationException(OperationResponse(code, body)))

    def _authenticate(
        self,
        login: str | None,
        password: str | None,
        operation: Callable[[str, str], OperationResponse],
        duplicate_code: int,
    ) -> Account | None:
        if not login or not password:
            self._record_error(OperationResponse.NULL_ARGUMENT)
            return None
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self._record_error(duplicate_code, active_account.active_session)
                return None
            response = operation(login, self.get_encoded_password(password) or "")
            if response.code != OperationResponse.SUCCEED:
                self.register_exception(OperationException(response))
                return None
            return self._cache_account(login, response)

    def _cache_account(self, login: str, response: OperationResponse) -> Account | None:
        account = response.body
        if not isinstance(account, Account):
            self._record_error(OperationResponse.INCORRECT_RESPONSE, response)
            return None
        self.active_accounts[login] = account
        return account

    def register(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(
            login, password, self.call_register, OperationResponse.ALREADY_INITIATED
        )

    def login(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(
            login, password, self.call_login, OperationResponse.ALREADY_LOGGED
        )

    def _auth_source(self) -> IAuthorizationSource:
        source = self.server_auth_data
        if source is None:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        return source

    def _account_response(
        self, login: str, response: OperationResponse, accepted_errors: tuple[int, ...]
    ) -> OperationResponse:
        if response.code != OperationResponse.SUCCEED:
            return self._checked_response(response, accepted_errors)
        session = response.body
        if not isinstance(session, int) or isinstance(session, bool):
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    @staticmethod
    def _checked_response(
        response: OperationResponse, accepted_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code in accepted_codes:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self._auth_source().register(login, password)
        return self._account_response(
            login,
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.ALREADY_INITIATED,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self._auth_source().login(login, password)
        return self._account_response(
            login,
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse(OperationResponse.NOT_LOGGED)
        response = self._auth_source().logout(account.get_login(), session)
        return self._checked_response(
            response,
            (
                OperationResponse.SUCCEED,
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NOT_LOGGED,
                OperationResponse.INCORRECT_SESSION,
            ),
        )

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self._record_error(OperationResponse.NULL_ARGUMENT)
            return False
        with self.accounts_lock:
            active_account = self.active_accounts.get(account.get_login())
            if active_account is None:
                self._record_error(OperationResponse.NOT_LOGGED)
                return False
            response = self.call_logout(active_account)
            if response.code == OperationResponse.SUCCEED:
                del self.active_accounts[account.get_login()]
                active_account.active_session = None
                return True
            self.register_exception(OperationException(response))
            return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
