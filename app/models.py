from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey,
    Text, Boolean, DECIMAL, Enum, Index, func, UUID
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
import uuid
import enum

class Base(DeclarativeBase):
    pass

# Enum для статуса пользователя (соответствует user_status_enum в БД)
class UserStatus(enum.Enum):
    executor = "executor"
    operator = "operator"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mail: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    uuid = mapped_column(UUID, default=uuid.uuid4, unique=True, nullable=False, index=True)
    status: Mapped[UserStatus] = mapped_column(Enum(UserStatus), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    # Связи
    private_data: Mapped[Optional["PrivateData"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False
    )
    orders_created: Mapped[List["Order"]] = relationship(
        back_populates="user",
        foreign_keys="[Order.user_id]",
        cascade="all, delete-orphan"
    )
    orders_assigned: Mapped[List["Order"]] = relationship(
        back_populates="executor",
        foreign_keys="[Order.executor_id]"
    )
    orders_updated: Mapped[List["Order"]] = relationship(
        back_populates="updated_by_user",
        foreign_keys="[Order.updated_by]"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, mail={self.mail}, status={self.status.value})>"


class PrivateData(Base):
    __tablename__ = "private_data"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    surname: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str] = mapped_column(String, nullable=False)
    address: Mapped[str] = mapped_column(String, nullable=False)

    # Связь с пользователем (один-к-одному)
    user: Mapped["User"] = relationship(back_populates="private_data")

    @property
    def full_name(self) -> str:
        return f"{self.surname} {self.name}"

    def __repr__(self) -> str:
        return f"<PrivateData(user_id={self.user_id}, full_name={self.full_name})>"


class TypeWork(Base):
    __tablename__ = "types_work"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)

    # Связь с заказами
    orders: Mapped[List["Order"]] = relationship(back_populates="type_work")

    def __repr__(self) -> str:
        return f"<TypeWork(id={self.id}, name={self.name})>"


class OrderStatus(Base):
    """Модель для статусов заявок (справочник)"""
    __tablename__ = "order_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)

    # Связь с заказами
    orders: Mapped[List["Order"]] = relationship(back_populates="status")

    def __repr__(self) -> str:
        return f"<OrderStatus(id={self.id}, name={self.name})>"


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Внешние ключи
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    executor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    type_work_id: Mapped[int] = mapped_column(
        ForeignKey("types_work.id"),
        nullable=False,
        index=True
    )
    order_status_id: Mapped[int] = mapped_column(
        ForeignKey("order_statuses.id", ondelete="RESTRICT"),
        nullable=False,
        default=1,  # По умолчанию 'new' (предполагаем, что id=1)
        index=True
    )

    # Данные заказчика
    customer_name: Mapped[str] = mapped_column(String, nullable=False)
    customer_phone: Mapped[str] = mapped_column(String, nullable=False)
    customer_address: Mapped[str] = mapped_column(String, nullable=False)

    # Дополнительные поля
    agent: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Финансы
    price: Mapped[float] = mapped_column(DECIMAL(10, 2), nullable=False, default=0)
    costs: Mapped[float] = mapped_column(DECIMAL(10, 2), nullable=False, default=0)

    # Даты
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False,
        index=True
    )
    updated_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",  # Для БД значение по умолчанию
        index=True  # Для ускорения поиска
    )

    # Связи
    user: Mapped["User"] = relationship(
        back_populates="orders_created",
        foreign_keys=[user_id]
    )
    executor: Mapped[Optional["User"]] = relationship(
        back_populates="orders_assigned",
        foreign_keys=[executor_id]
    )
    type_work: Mapped["TypeWork"] = relationship(back_populates="orders")
    status: Mapped["OrderStatus"] = relationship(back_populates="orders")  # Связь со статусом
    updated_by_user: Mapped[Optional["User"]] = relationship(
        back_populates="orders_updated",
        foreign_keys=[updated_by]
    )

    @property
    def profit(self) -> float:
        """Расчет прибыли по заказу"""
        return float(self.price) - float(self.costs)

    @property
    def status_name(self) -> str:
        """Получение названия статуса заявки"""
        return self.status.name if self.status else None

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, customer={self.customer_name}, status={self.status_name}, price={self.price})>"


# Создание составного индекса для частых фильтраций
# (это можно добавить в __table_args__ класса Order)
Order.__table_args__ = (
    Index('idx_orders_status_active', 'order_status_id', 'is_active'),
)