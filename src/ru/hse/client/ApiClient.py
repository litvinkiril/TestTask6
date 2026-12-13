import socket
from urllib.parse import urlsplit

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse as R


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str):
        self.connection_uri = url.rstrip("/")

    def _post(self, path: str, **data: object) -> R:
        try:
            response = requests.post(f"{self.connection_uri}/{path}", json=data, timeout=10)
            response.raise_for_status()
            return R.from_string(response.text)
        except requests.exceptions.ConnectionError as exc:
            return R(R.CONNECTION_ERROR, str(exc))
        except requests.exceptions.RequestException as exc:
            return R(R.UNDEFINED_ERROR, str(exc))

    def withdraw(self, login: str, session: int, balance: float) -> R:
        return self._post("account/withdraw", login=login, session=session, amount=balance)

    def deposit(self, login: str, session: int, balance: float) -> R:
        return self._post("account/deposit", login=login, session=session, amount=balance)

    def get_balance(self, login: str, session: int) -> R:
        return self._post("account/balance", login=login, session=session)

    def register(self, login: str, password: str) -> R:
        return self._post("register", login=login, password=password)

    def login(self, login: str, password: str) -> R:
        return self._post("login", login=login, password=password)

    def logout(self, login: str, active_session: int) -> R:
        return self._post("account/logout", login=login, session=active_session)

    def ping(self, host: str, retry_count: int) -> bool:
        url = urlsplit(self.connection_uri)
        port = url.port or (443 if url.scheme == "https" else 80)
        for _ in range(max(1, retry_count)):
            try:
                with socket.create_connection((host, port), timeout=2):
                    return True
            except OSError:
                continue
        return False
