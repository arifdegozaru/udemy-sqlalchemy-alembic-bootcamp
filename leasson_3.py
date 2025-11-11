from environs import Env
from sqlalchemy import insert, URL, create_engine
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
        stmt = insert(Users).values(
            telegram_id=telegram_id,
            full_name=full_name,
            user_name=user_name,
            language_code=language_code,
        )
        print(stmt)
        self.session.execute(stmt)
        self.session.commit()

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