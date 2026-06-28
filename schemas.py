from sqlalchemy import Column, Integer, String, ForeignKey, Enum, DateTime, func, Numeric, Boolean
from sqlalchemy.orm import relationship, declarative_base

from enum import Enum as PyEnum

Base = declarative_base()

class UserStatus(PyEnum):
    executor = "executor"
    operator = "operator"

# USERS
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    mail = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    uuid = Column(String, unique=True, nullable=False, index=True)
    status = Column(Enum(UserStatus), nullable=False)  # executor или operator
    is_active = Column(Boolean, default=True, nullable=False)

    private_data = relationship("PrivateData", uselist=False, back_populates="user")
    created_orders = relationship("Order", foreign_keys="Order.user_id", back_populates="creator")
    executed_orders = relationship("Order", foreign_keys="Order.executor_id", back_populates="executor")

# PRIVATE DATA
class PrivateData(Base):
    __tablename__ = "private_data"

    # user_id — одновременно PK и FK на users.id
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    name = Column(String, nullable=False)
    surname = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    address = Column(String, nullable=False)

    user = relationship("User", back_populates="private")

# TYPES WORK
class TypeWork(Base):
    __tablename__ = "types_work"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)  # Название типа работы

    # Обратная связь: все заявки этого типа
    requests = relationship("Request", back_populates="type_work")

# Заявка
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    executor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    type_work_id = Column(Integer, ForeignKey("types_work.id"), nullable=False)

    customer_name = Column(String, nullable=False)
    customer_phone = Column(String, nullable=False)
    customer_address = Column(String, nullable=False)
    agent = Column(String, nullable=False)
    description = Column(String)

    price = Column(Numeric(10, 2), nullable=False, default=0)
    costs = Column(Numeric(10, 2), nullable=False, default=0)

    due_date = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # связи
    customer = relationship("User", foreign_keys=[user_id], back_populates="created_orders")
    executor = relationship("User", foreign_keys=[executor_id], back_populates="executed_orders")
    type_work = relationship("TypeWork")
