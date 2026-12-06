from sqlalchemy.ext.asyncio import AsyncSession


class BaseRepository[ModelT]:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, entity: ModelT) -> ModelT:
        self._session.add(entity)
        await self._session.flush()
        return entity
