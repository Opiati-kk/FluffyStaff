import argparse
import asyncio

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from fluffystaff.config import DatabaseSettings
from fluffystaff.work_panel.access.models import WorkerGrant


def telegram_id(value: str) -> int:
    try:
        user_id = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Укажите числовой Telegram ID.") from exc
    if not 1 <= user_id <= 2**63 - 1:
        raise argparse.ArgumentTypeError("Telegram ID должен быть положительным целым числом.")
    return user_id


async def run(command: argparse.Namespace) -> None:
    engine = create_async_engine(DatabaseSettings().database_url)
    try:
        sessions = async_sessionmaker(engine)
        async with sessions.begin() as session:
            if command.action == "list":
                ids = await session.scalars(select(WorkerGrant.telegram_id).order_by(WorkerGrant.telegram_id))
                print("\n".join(map(str, ids)) or "Список выданных доступов пуст.")
            elif command.action == "grant":
                await session.execute(
                    insert(WorkerGrant).values(telegram_id=command.telegram_id).on_conflict_do_nothing()
                )
                print(f"Доступ выдан для {command.telegram_id}.")
            else:
                await session.execute(delete(WorkerGrant).where(WorkerGrant.telegram_id == command.telegram_id))
                print(f"Доступ отозван для {command.telegram_id}.")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Управление локальным доступом к панели воркера")
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("grant", "revoke"):
        actions.add_parser(action).add_argument("telegram_id", type=telegram_id)
    actions.add_parser("list")
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
