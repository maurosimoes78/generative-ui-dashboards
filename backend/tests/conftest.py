
import pytest

from app.data.engine import QueryEngine
from app.data.repository import InMemorySalesRepository
from app.main import vocabulary_of


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session")
def repository() -> InMemorySalesRepository:
    return InMemorySalesRepository()


@pytest.fixture(scope="session")
def engine(repository: InMemorySalesRepository) -> QueryEngine:
    return QueryEngine(repository)


@pytest.fixture(scope="session")
def vocabulary(repository: InMemorySalesRepository):
    return vocabulary_of(repository)
