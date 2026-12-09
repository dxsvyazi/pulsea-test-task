from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager


class IUnitOfWork(ABC):
  @abstractmethod
  def begin(self, *, write: bool = False) -> AbstractAsyncContextManager[None]:
    """Commit on success, roll back on failure, and serialize writes before any reads when requested."""
    ...
