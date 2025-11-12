from sqlalchemy import Integer, VARCHAR, DECIMAL, INTEGER
from sqlalchemy.orm import DeclarativeBase, relationship


# Creating a base class
class Base(DeclarativeBase):
    pass


from sqlalchemy import TIMESTAMP, func
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now(), onupdate=func.now())


from typing_extensions import Annotated
from typing import Optional
from sqlalchemy import BIGINT, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

# User Foreign Key
user_fk = Annotated[
    int, mapped_column(BIGINT, ForeignKey("users.telegram_id", ondelete="CASCADE"))
]

# Integer primary key
int_pk = Annotated[int, mapped_column(Integer, primary_key=True)]

# string column with length 255
str_255 = Annotated[str, mapped_column(String(255))]


class Users(Base, TimestampMixin):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=False)
    full_name: Mapped[str_255]
    user_name: Mapped[Optional[str_255]]
    language_code: Mapped[str_255] = mapped_column(VARCHAR(10))
    referrer_id: Mapped[Optional[user_fk]]

    orders: Mapped[list["Orders"]] = relationship()

from sqlalchemy.ext.declarative import declared_attr


class TableNameMixin:

    @declared_attr.directive
    def __tablename__(cls) -> str:
        return cls.__name__.lower()


class Orders(Base, TimestampMixin, TableNameMixin):
    order_id: Mapped[int_pk]
    user_id: Mapped[user_fk]

    products: Mapped[list["OrderProducts"]] = relationship()
    users: Mapped["Users"] = relationship(back_populates="orders")


class Products(Base, TimestampMixin, TableNameMixin):
    product_id: Mapped[int_pk]
    title: Mapped[str_255]
    description: Mapped[str] = mapped_column(VARCHAR(3000))
    price: Mapped[float] = mapped_column(DECIMAL(precision=16, scale=4))

class OrderProducts(Base, TableNameMixin):
    order_id: Mapped[int] = mapped_column(
        INTEGER, ForeignKey('orders.order_id', ondelete='CASCADE'), primary_key=True,
    )
    product_id: Mapped[int] = mapped_column(
        INTEGER, ForeignKey('products.product_id', ondelete='RESTRICT'), primary_key=True,
    )
    quantity: Mapped[int]

    products: Mapped['Products'] = relationship()