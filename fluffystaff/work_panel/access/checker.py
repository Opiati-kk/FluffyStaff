import asyncio
import logging

from aiohttp import ClientError, ClientSession, ClientTimeout
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.work_panel.access.models import WorkerGrant

logger = logging.getLogger(__name__)


class WorkerAccess:
    def __init__(
        self,
        local_ids: frozenset[int],
        *,
        api_url: str = "",
        api_token: str = "",
        session: ClientSession | None = None,
        sessions: async_sessionmaker | None = None,
    ) -> None:
        if api_url and (not api_token or session is None):
            raise ValueError("Для API доступа воркеров нужны ключ и HTTP-сессия.")
        self._local_ids = local_ids
        self._session = session
        self._api_url = api_url
        self._api_token = api_token
        self._sessions = sessions

    async def is_worker(self, telegram_id: int) -> bool:
        if self._session is None or not self._api_url:
            if telegram_id in self._local_ids:
                return True
            if self._sessions is None:
                return False
            try:
                async with self._sessions() as session:
                    return await session.get(WorkerGrant, telegram_id) is not None
            except SQLAlchemyError:
                logger.warning("Local worker access could not be checked.")
                return False

        try:
            async with self._session.get(
                self._api_url,
                params={"telegram_id": telegram_id},
                headers={"Authorization": f"Bearer {self._api_token}"},
                timeout=ClientTimeout(total=3),
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    logger.warning("Worker membership API returned HTTP %s", response.status)
                    return False
                result = await response.json()
        except (ClientError, asyncio.TimeoutError, ValueError):
            logger.warning("Worker membership API is unavailable or returned invalid JSON.")
            return False

        return isinstance(result, dict) and result.get("is_member") is True
