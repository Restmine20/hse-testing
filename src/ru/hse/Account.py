from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str) -> None:
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    @staticmethod
    def _normalise_response(
        response: OperationResponse, monetary_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code in (
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        ):
            return OperationResponse(response.code)
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code in monetary_codes and isinstance(response.body, float):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._normalise_response(
            response, (OperationResponse.SUCCEED, OperationResponse.NO_MONEY)
        )

    def deposit(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._normalise_response(response, (OperationResponse.SUCCEED,))

    def get_balance(self) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.storage.get_balance(self.login, self.active_session)
        return self._normalise_response(response, (OperationResponse.SUCCEED,))

    def init_data_storage(self, accounts_data: IAccountDataSource | None) -> None:
        self.storage = accounts_data
