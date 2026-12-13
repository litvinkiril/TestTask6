from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse as R


class Account:
    def __init__(self, login: str):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data

    @staticmethod
    def _result(response: R, withdrawal: bool = False) -> R:
        errors = {
            R.CONNECTION_ERROR: R.CONNECTION_ERROR_RESPONSE,
            R.NOT_LOGGED: R.NOT_LOGGED_RESPONSE,
            R.INCORRECT_SESSION: R.INCORRECT_SESSION_RESPONSE,
            R.UNDEFINED_ERROR: response,
        }
        if response.code in errors:
            return errors[response.code]
        allowed = (R.SUCCEED, R.NO_MONEY) if withdrawal else (R.SUCCEED,)
        if response.code in allowed and isinstance(response.body, float):
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> R:
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        result = self.storage.withdraw(self.login, self.active_session, amount)
        return self._result(result, withdrawal=True)

    def deposit(self, amount: float) -> R:
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        result = self.storage.deposit(self.login, self.active_session, amount)
        if result.code == R.INCORRECT_SESSION:
            return R(R.INCORRECT_RESPONSE, result)
        return self._result(result)

    def get_balance(self) -> R:
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        return self._result(self.storage.get_balance(self.login, self.active_session))
