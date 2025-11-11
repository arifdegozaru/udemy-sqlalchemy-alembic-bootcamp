from typing import List

from environs import Env
from sqlalchemy import URL, create_engine, select, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from leason import Users

"""
INSERT INTO users
    (telegram_id, full_name, user_name, language_code, created_at)
VALUES (1, 'John Doe', 'johnny', 'en', '2020-01-01')
"""

env = Env()
env.read_env('.env')

url = URL.create(
    drivername="postgresql+psycopg2",
    username=env.str('POSTGRES_USER'),
    password=env.str('POSTGRES_PASSWORD'),
    host=env.str('POSTGRES_HOST'),
    port=5432,
    database=env.str('POSTGRES_DB'),
).render_as_string(hide_password=False)

engine = create_engine(url, echo=True)
session_pool = sessionmaker(bind=engine)

class Repo:
    def __init__(self, session: Session):
        self.session = session

    def add_user(
        self,
        telegram_id: int,
        full_name: str,
        user_name: str,
        language_code: str = None
    ):
        # stmt = insert(Users).values(
        #     telegram_id=telegram_id,
        #     full_name=full_name,
        #     user_name=user_name,
        #     language_code=language_code,
        # )
        # print(stmt)
        # self.session.execute(stmt)
        # self.session.commit()

        stmt = select(Users).from_statement(
            insert(Users)
            .values(
                telegram_id=telegram_id,
                full_name=full_name,
                user_name=user_name,
                language_code=language_code
            )
            .returning(Users)
            .on_conflict_do_update(
                index_elements=[Users.telegram_id],
                set_=dict(
                    user_name=user_name,
                    full_name=full_name,
                    language_code=language_code
                )
            )
        )
        result = self.session.scalars(stmt).first()
        self.session.commit()
        return result

    def get_user_by_id(self, telegram_id: int) -> Users:
        stmt = select(Users).where(Users.telegram_id == telegram_id)
        result = self.session.execute(stmt)
        return result.scalars().first()

    def get_all_users_simple(self) -> List[Users]:
        stmt = select(Users)
        result = self.session.execute(stmt)
        return result.scalars().all()

    def get_all_users_advanced(self) -> List[Users]:
        stmt = select(
            Users,
        ).where(
            or_(
                Users.language_code == 'en',
                Users.language_code == 'uk',
            ),
            Users.user_name.ilike('%john%'),
        ).order_by(
            Users.created_at.desc(),
        ).limit(
            10,
        ).having(
            Users.telegram_id > 0,
        ).group_by(
            Users.telegram_id,
        )
        result = self.session.execute(stmt)
        return result.scalars().all()

    def get_user_language(self, telegram_id: int) -> str:
        stmt = select(Users.language_code).where(Users.telegram_id == telegram_id)
        result = self.session.execute(stmt)
        return result.scalar()

if __name__ == '__main__':
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=env.str('POSTGRES_USER'),
        password=env.str('POSTGRES_PASSWORD'),
        host=env.str('POSTGRES_HOST'),
        port=5432,
        database=env.str('POSTGRES_DB'),
    ).render_as_string(hide_password=False)

    engine = create_engine(url, echo=True)
    session_pool = sessionmaker(bind=engine)

    with session_pool() as session:
        repo = Repo(session)

        repo.add_user(
            telegram_id=1,
            full_name='John Doe',
            user_name='johnny',
            language_code='en',
        )

        user = repo.get_user_by_id(1)
        print(
            f'User: {user.telegram_id} '
            f'Full name: {user.full_name} '
            f'Username: {user.user_name} '
            f'Language code: {user.language_code}'
        )
        all_users = repo.get_all_users_simple()
        print(all_users)
        users = repo.get_all_users_advanced()
        print(users)
        user_language = repo.get_user_language(1)
        print(user_language)