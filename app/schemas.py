from typing import List, Optional
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

# Создание пользоватея
class AdminRegisterUserRequest(BaseModel):
    mail: EmailStr = Field(..., description="Почта пользователя (будет логином)")
    password: str = Field(..., min_length=8, description="Пароль (минимум 8 символов)")
    status: str = Field(..., pattern=r"^(operator|executor)$", description="Статус: operator или executor")

    # Персональные данные (то, что собрали с сотрудников заранее)
    name: str = Field(..., min_length=1)
    surname: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=5)
    address: str = Field(..., min_length=1)

class LoginRequest(BaseModel):
    mail: str
    password: str

class UserData(BaseModel):
    uuid: str
    status: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    data: Optional[UserData] = None

class UuidRequest(BaseModel):
    uuid: str

# Элемент списка исполнителей
class ExecutorListItem(BaseModel):
    id: int
    surname: str
    name: str

# Список исполнителей
class ExecutorsListResponse(BaseModel):
    executors: List[ExecutorListItem]

class PrivateDataResponse(BaseModel):
    name: str
    surname: str
    phone: str
    email: str
    address: str

# Типы работ
class TypeWorkResponse(BaseModel):
    id: int
    name: str

# Список типов работ
class TypesWorkListResponse(BaseModel):
    types: List[TypeWorkResponse]

# Статусы заявки: новая заявка, пауза, отмена и т.д.
class OrderStatusId(BaseModel):
    id: int
    name: str

# Список статусов заявок
class OrderStatusIdListResponse(BaseModel):
    statuses: List[OrderStatusId]

class OrderCreateUpdate(BaseModel):
    customer_name: str
    customer_phone: str
    customer_address: str
    agent: str
    description: Optional[str] = None

    type_work_id: int
    executor_id: Optional[int] = None
    order_status_id: int = 1  # По умолчанию "новая"

    price: float
    costs: float

    due_date: datetime

class OrderStatusResponse(BaseModel):
    message: str
    order_id: int

# Для оператора: можно править всё
class OrderUpdateOperator(BaseModel):
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_address: Optional[str] = None
    agent: Optional[str] = None
    description: Optional[str] = None

    type_work_id: Optional[int] = None
    executor_id: Optional[int] = None
    order_status_id: Optional[int] = None

    price: Optional[float] = None
    costs: Optional[float] = None
    due_date: Optional[datetime] = None

# Модель для обновления заявки оператором
class OrderUpdateOperatorRequest(BaseModel):
    uuid: str                               # UUID оператора (для проверки прав)

    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_address: Optional[str] = None
    agent: Optional[str] = None
    description: Optional[str] = None

    type_work_id: Optional[int] = None
    executor_id: Optional[int] = None
    order_status_id: Optional[int] = None

    price: Optional[float] = None
    costs: Optional[float] = None
    due_date: Optional[datetime] = None

# Модель для обновления заявки исполнителем
class OrderUpdateExecutorRequest(BaseModel):
    uuid: str
    order_status_id: Optional[int] = None

# Краткая строка заявки для оператора: id, исполнитель (ФИО), тип работ
class OrderListItemOperator(BaseModel):
    id: int
    creator_name: str
    creator_surname: str
    customer_name: str
    customer_address: str
    customer_phone: str
    agent_name: str
    executor_name: Optional[str] = None      # Фамилия + Имя из private_data
    executor_surname: Optional[str] = None
    type_work_name: str
    order_status_name: str
    due_date: datetime
    price: float
    costs: float
    description: Optional[str] = None


class OrdersListOperatorResponse(BaseModel):
    orders: List[OrderListItemOperator]

class OrderListItemExecutor(BaseModel):
    id: int
    creator_name: str
    creator_surname: str
    customer_name: str
    customer_address: str
    customer_phone: str
    type_work_name: str
    order_status_name: str
    due_date: datetime
    description: Optional[str] = None

class OrdersListExecutorResponse(BaseModel):
    orders: List[OrderListItemExecutor]