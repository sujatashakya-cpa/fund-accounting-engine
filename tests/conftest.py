import pytest

from engine.loader import load_fund


@pytest.fixture(scope="session")
def fund():
    return load_fund()


@pytest.fixture(scope="session")
def ledger(fund):
    from engine.ledger import replay

    return replay(fund)
