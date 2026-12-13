from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R


class AccountManager:
    def __init__(self, serv: IAuthorizationSource, server_accounts_data: IAccountDataSource):
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.server_auth_data: IAuthorizationSource
        self.server_accounts_data: IAccountDataSource
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(self, auth_source: IAuthorizationSource, data_source: IAccountDataSource):
        if hasattr(self, "server_auth_data"):
            raise OperationException(R(R.ALREADY_INITIATED))
        if not auth_source or not data_source:
            raise OperationException(R(R.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Account | None:
        return self._authenticate(login, password, registering=True)

    def login(self, login: str, password: str) -> Account | None:
        return self._authenticate(login, password, registering=False)

    def _authenticate(self, login: str, password: str, registering: bool) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self.register_exception(OperationException(R(R.NULL_ARGUMENT)))
            return None

        with self.accounts_lock:
            active = self.active_accounts.get(login)
            if active is not None:
                error = (
                    R(R.ALREADY_INITIATED)
                    if registering
                    else R(R.ALREADY_LOGGED, active.active_session)
                )
                self.register_exception(OperationException(error))
                return None

            action = self.call_register if registering else self.call_login
            response = action(login, encoded)
            if response.code != R.SUCCEED:
                self.register_exception(OperationException(response))
                return None
            account: Account = response.body
            self.active_accounts[login] = account
            return account

    def _session(self, login: str, response: R, errors: tuple[int, ...]) -> R:
        if response.code in errors:
            return response
        if response.code != R.SUCCEED or not isinstance(response.body, int):
            return R(R.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = response.body
        account.init_data_storage(self.server_accounts_data)
        return R(R.SUCCEED, account)

    def call_register(self, login: str, password: str) -> R:
        response = self.server_auth_data.register(login, password)
        if response.code == R.SUCCEED and not response.body:
            return R(R.INCORRECT_RESPONSE, response)
        errors = (R.CONNECTION_ERROR, R.UNDEFINED_ERROR, R.ALREADY_INITIATED)
        return self._session(login, response, errors)

    def call_login(self, login: str, password: str) -> R:
        response = self.server_auth_data.login(login, password)
        errors = (
            R.CONNECTION_ERROR,
            R.UNDEFINED_ERROR,
            R.NO_USER_INCORRECT_PASSWORD,
            R.ALREADY_LOGGED,
        )
        return self._session(login, response, errors)

    def call_logout(self, account: Account) -> R:
        session = account.get_active_session()
        if not session:
            return R(R.NOT_LOGGED)
        response = self.server_auth_data.logout(account.get_login(), session)
        if response.code in (
            R.SUCCEED,
            R.CONNECTION_ERROR,
            R.UNDEFINED_ERROR,
            R.NOT_LOGGED,
            R.INCORRECT_SESSION,
        ):
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if not account or not account.get_login():
            self.register_exception(OperationException(R(R.NULL_ARGUMENT)))
            return False
        with self.accounts_lock:
            login = account.get_login()
            active = self.active_accounts.get(login)
            if active is None:
                self.register_exception(OperationException(R(R.NOT_LOGGED)))
                return False
            response = self.call_logout(active)
            if response.code != R.SUCCEED:
                self.register_exception(OperationException(response))
                return False
            del self.active_accounts[login]
            return True

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
