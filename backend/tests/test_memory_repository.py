from repository_contract import RepositoryContractTests

from waitless.repositories.memory import InMemoryRepository


class TestInMemoryRepository(RepositoryContractTests):
    def make_repo(self) -> InMemoryRepository:
        return InMemoryRepository()
