import random
from typing import List, Optional

from environs import Env
from faker import Faker
from sqlalchemy import URL, create_engine, select, or_, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker, aliased

from leason import Users, Orders, Products, OrderProducts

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
        language_code: str = None,
        referrer_id: Optional[int] = None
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
                language_code=language_code,
                referrer_id=referrer_id
            )
            .returning(Users)
            .on_conflict_do_update(
                index_elements=[Users.telegram_id],
                set_=dict(
                    user_name=user_name,
                    full_name=full_name,
                    language_code=language_code,
                    referrer_id=referrer_id
                )
            )
        )
        result = self.session.scalars(stmt).first()
        self.session.commit()
        return result

    def add_order(self, user_id: int) -> Orders:
        stmt = select(Orders).from_statement(
            insert(Orders).values(user_id=user_id).returning(Orders),
        )
        result = self.session.scalars(stmt)
        self.session.commit()
        return result.first()

    def add_product(self, title: str, description: str, price: int) -> Products:
        stmt = select(Products).from_statement(
            insert(Products)
            .values(title=title, description=description, price=price)
            .returning(Products),
        )
        result = self.session.scalars(stmt)
        self.session.commit()
        return result.first()

    def add_order_product(self, order_id: int, product_id: int, quantity: int):
        stmt = (
            insert(OrderProducts)
            .values(order_id=order_id, product_id=product_id, quantity=quantity)
        )
        self.session.execute(stmt)
        self.session.commit()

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

    def select_all_invited_users(self):
        ParentUser = aliased(Users)
        ReferralUser = aliased(Users)

        stmt = select(
            ParentUser.full_name.label("parent_name"),
            ReferralUser.full_name.label("referral_name"),
        ).join(
            ReferralUser, ReferralUser.referrer_id == ParentUser.telegram_id
        )

        result = self.session.execute(stmt)
        return result.all()

    def get_all_user_orders_user_full(self, telegram_id: int):
        stmt = (
            select(Orders, Users).join(Users.orders).where(Users.telegram_id == telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_all_user_orders_user_only_user_name(self, telegram_id: int):
        stmt = (
            select(Orders, Users.user_name).join(Users.orders).where(Users.telegram_id == telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_all_user_orders_relationships(self, telegram_id: int):
        stmt = (
            select(Products, Orders, Users.user_name, OrderProducts.quantity)
            .join(Users.orders)
            .join(Orders.products)
            .join(Products)
            .where(Users.telegram_id == telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_all_user_orders_no_relationships(self, telegram_id: int):
        stmt = (
            select(Products, Orders, Users.user_name, OrderProducts.quantity)
            .join(OrderProducts)
            .join(Orders)
            .join(Users)
            .select_from(Products)
            .where(Users.telegram_id == telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_user_total_number_of_orders(self, telegram_id: int):
        stmt = (
            # All SQL aggregation functions are accessible with `sqlalchemy.func` module
            select(func.count(Orders.order_id)).where(Orders.user_id == telegram_id)
        )
        # As you can see, if we want to get only one value with our query,
        # we can just use `.scalar(stmt)` method of our Session.
        result = self.session.scalar(stmt)
        return result

    def get_total_number_of_orders_by_user(self):
        stmt = (
            select(func.count(Orders.order_id), Users.telegram_id)
            .join(Users)
            .group_by(Users.telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_total_number_of_orders_by_user_with_labels(self):
        stmt = (
            select(func.count(Orders.order_id).label('quantity'), Users.full_name.label('name'))
            .join(Users)
            .group_by(Users.telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_count_of_products_by_user(self):
        stmt = (
            select(func.sum(OrderProducts.quantity).label('quantity'), Users.full_name.label('name'))
            .join(Orders, Orders.order_id == OrderProducts.order_id)
            .join(Users)
            .group_by(Users.telegram_id)
        )
        result = self.session.execute(stmt)
        return result.all()

    def get_count_of_products_greater_than_x_by_user(self, greater_than: int):
        stmt = (
            select(func.sum(OrderProducts.quantity).label('quantity'), Users.full_name.label('name'))
            .join(Orders, Orders.order_id == OrderProducts.order_id)
            .join(Users)
            .group_by(Users.telegram_id)
            .having(func.sum(OrderProducts.quantity) > greater_than)
        )
        result = self.session.execute(stmt)
        return result.all()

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
        for row in repo.select_all_invited_users():
            print(f'Parent: {row.parent_name}, Referral: {row.referral_name}')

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


def seed_fake_data(repo):
    Faker.seed(0)
    fake = Faker()

    users = []
    orders = []
    products = []

    for _ in range(10):
        referrer_id = None if not users else users[-1].telegram_id
        user = repo.add_user(
            telegram_id=fake.pyint(),
            full_name=fake.name(),
            language_code=fake.language_code(),
            user_name=fake.user_name(),
            referrer_id=referrer_id,
        )
        users.append(user)

    for _ in range(10):
        order = repo.add_order(
            user_id=random.choice(users).telegram_id,
        )
        orders.append(order)

    for _ in range(10):
        product = repo.add_product(
            title=fake.word(),
            description=fake.sentence(),
            price=fake.pyint(),
        )
        products.append(product)

    for order in orders:
        for product in random.sample(products, 3):
            repo.add_order_product(
                order_id=order.order_id,
                product_id=product.product_id,
                quantity=fake.pyint(),
            )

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
        seed_fake_data(repo)