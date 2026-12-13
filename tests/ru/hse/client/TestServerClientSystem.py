import os
import time
from pathlib import Path
from random import randint
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from tempfile import TemporaryDirectory

import pytest

from ru.hse.client.Client import Client


def _wait_ready(process, log, timeout_s=15):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and process.poll() is None:
        if "Server is running on http://localhost:7000" in log.read_text(errors="replace"):
            return
        time.sleep(0.1)
    raise RuntimeError(f"Java server failed to start. Log:\n{log.read_text(errors='replace')}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        if os.getenv("SERVER_URL"):
            yield "external-server"
            return

        server_dir = Path(__file__).resolve().parents[4] / "server"
        with TemporaryDirectory() as tmp:
            log = Path(tmp) / "server.log"
            with log.open("wb") as output, Popen(
                ["java", "-jar", "HomeTask04Java.jar"],
                cwd=server_dir,
                stdin=PIPE,
                stdout=output,
                stderr=STDOUT,
                text=True,
            ) as process:
                try:
                    _wait_ready(process, log)
                    yield "local-server"
                finally:
                    try:
                        process.communicate("stop\n", timeout=5)
                    except TimeoutExpired:
                        process.kill()
                        process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        #act
        account = self.client.register(login, "somePassword")

        #assert
        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0

        assert self.client.logout(account)

    def test_client_login_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert self.client.logout(account)

        #act
        account = self.client.login(login, "somePassword")

        #assert
        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0

        assert self.client.logout(account)
