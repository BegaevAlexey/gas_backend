from datetime import datetime, timezone
import uvicorn

from fastapi import FastAPI, Depends, HTTPException, status, Path
from sqlalchemy.orm import Session
from sqlalchemy.orm import aliased
from passlib.context import CryptContext

from database import get_db, SessionLocal
from models import User, PrivateData, TypeWork, Order, OrderStatus
from schemas import AdminRegisterUserRequest, LoginRequest, LoginResponse, UuidRequest, PrivateDataResponse, \
    TypeWorkResponse, TypesWorkListResponse, ExecutorsListResponse, ExecutorListItem, OrderCreateUpdate, \
    OrderUpdateOperator, OrderUpdateOperatorRequest, OrderUpdateExecutorRequest, UserData, OrderStatusResponse, \
    OrderListItemOperator, OrdersListOperatorResponse, OrderListItemExecutor, OrdersListExecutorResponse, \
    OrderStatusIdListResponse, OrderStatusId

from utils.password import hash_password

app = FastAPI()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Запрос на создание нового пользователя
# Запрос: почта и пароль
# Ответ: uuid и статус
@app.post("/api/admin/register-user")
def admin_register_user(
        data: AdminRegisterUserRequest,
        db: Session = Depends(get_db)
):
    # 1. Проверка: пользователь с такой почтой уже есть?
    existing = db.query(User).filter(User.mail == data.mail).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с такой почтой уже существует"
        )

    # 2. Хэшируем пароль
    password_hash = hash_password(data.password)

    # 3. Создаём пользователя (uuid сгенерируется в БД)
    new_user = User(
        mail=data.mail,
        password_hash=password_hash,
        status=data.status  # operator / executor
    )

    db.add(new_user)
    db.flush()  # чтобы получить new_user.id до commit

    # 4. Сразу добавляем персональные данные (те самые ФИО, телефон и т.д.)
    private = PrivateData(
        user_id=new_user.id,
        name=data.name,
        surname=data.surname,
        phone=data.phone,
        address=data.address
    )
    db.add(private)

    # 5. Commit в одной транзакции: либо всё, либо ничего
    try:
        db.commit()
        db.refresh(new_user)  # теперь у new_user точно есть id и uuid
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при регистрации пользователя"
        )

    # Возвращаем только статус и подтверждение
    return {
        "status": "success",
        "message": "Пользователь успешно зарегистрирован",
        "user_id": new_user.id,
        "uuid": str(new_user.uuid)
    }

# Запрос на деактивацию пользователя
# Запрос: uuid
# Ответ: статус запроса
@app.post("/api/admin/deactivate-user")
def deactivate_user(
    payload: UuidRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.uuid == payload.uuid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    user.is_active = False
    db.commit()
    return {"status": "success", "message": "Пользователь деактивирован"}


# Запрос на авторизацию
# Запрос: почта и пароль
# Ответ: uuid и статус
@app.post("/api/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.mail == request.mail).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учетные данные"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    if not pwd_context.verify(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учетные данные"
        )

    return LoginResponse(
        success=True,
        message="Login successful",
        data=UserData(
            uuid=str(user.uuid),
            status=user.status.value)
        )


# Запрос персональных данных
@app.post("/api/private_data", response_model=PrivateDataResponse)
def get_private_data(request: UuidRequest, db: Session = Depends(get_db)):
    # 1. Ищем пользователя по uuid
    user = db.query(User).filter(User.uuid == request.uuid).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # 2. Получаем связанные private_data
    # благодаря relationship можно взять user.private_data
    private = user.private_data
    if not private:
        # если записи в private_data нет — тоже ошибка или пустой объект, зависит от требований
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Личные данные не найдены"
        )

    # 3. Формируем ответ
    return PrivateDataResponse(
        name=private.name,
        surname=private.surname,
        phone=private.phone,
        email=user.mail,  # берём почту из users
        address=private.address,
    )


# Запрос списка типов работ
# Запрос: uuid
# Ответ: список[id, стровокое написание работ]
@app.post("/api/types_work", response_model=TypesWorkListResponse)
def get_types_work(request: UuidRequest, db: Session = Depends(get_db)):
    # 1. Проверяем, что пользователь с таким uuid существует
    user = db.query(User).filter(User.uuid == request.uuid).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # 2. Получаем все типы работ
    # В реальном проекте можно добавить фильтрацию по статусу пользователя,
    # если исполнителям и операторам нужны разные списки.
    types = db.query(TypeWork).all()

    if not types:
        # Если справочник пустой — можно вернуть пустой список, а не ошибку.
        return TypesWorkListResponse(types=[])

    return TypesWorkListResponse(
        types=[TypeWorkResponse(id=t.id, name=t.name) for t in types]
    )

# Запрос списка статусов заявок
# Запрос: uuid
# Ответ: список[id, стровокое написание работ]
@app.post("/api/order_statuses", response_model=OrderStatusIdListResponse)
def get_types_work(request: UuidRequest, db: Session = Depends(get_db)):
    # 1. Проверяем, что пользователь с таким uuid существует
    user = db.query(User).filter(User.uuid == request.uuid).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # 2. Получаем все статусы заявок
    # В реальном проекте можно добавить фильтрацию по статусу пользователя,
    # если исполнителям и операторам нужны разные списки.
    statuses = db.query(OrderStatus).all()

    if not statuses:
        # Если справочник пустой — можно вернуть пустой список, а не ошибку.
        return OrderStatusIdListResponse(statuses=[])

    return OrderStatusIdListResponse(
        statuses=[OrderStatusId(id=t.id, name=t.name) for t in statuses]
    )

# Запрос списка иполнителей
# Запрос: uuid
# Ответ: список[id пользователя, имя пользователя, фамилия пользователя]
@app.post("/api/executor/list", response_model=ExecutorsListResponse)
def get_executors_list(request: UuidRequest, db: Session = Depends(get_db)):
    # 1. Проверяем существование пользователя по uuid (любой роли)
    caller = db.query(User).filter(User.uuid == request.uuid).first()
    if not caller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    if not caller.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # 2. Получаем всех исполнителей (status = executor) вместе с их name/surname
    executors = (
        db.query(User.id, PrivateData.surname, PrivateData.name)
        .join(PrivateData, User.id == PrivateData.user_id)
        .filter(User.status == "executor")
        .all()
    )

    return ExecutorsListResponse(
        executors=[ExecutorListItem(id=e.id, surname=e.surname, name=e.name)  for e in executors]
    )

# Созадание заявки
# Запрос: uuid и данные по заявке
# Ответ: статус и номер заявки
@app.post("/api/order/create", response_model=OrderStatusResponse)
def create_order(request: UuidRequest, order_data: OrderCreateUpdate, db: Session = Depends(get_db)):
    # 1. Проверяем оператора
    operator = db.query(User).filter(User.uuid == request.uuid).first()
    if not operator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Оператор не найден"
        )

    if not operator.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # 2. Создаём заказ
    new_order = Order(
        user_id=operator.id,
        executor_id=order_data.executor_id,
        type_work_id=order_data.type_work_id,
        order_status_id=order_data.order_status_id,

        customer_name=order_data.customer_name,
        customer_phone=order_data.customer_phone,
        customer_address=order_data.customer_address,
        agent=order_data.agent,
        description=order_data.description,

        price=order_data.price,
        costs=order_data.costs,

        due_date=order_data.due_date,

        updated_by=operator.id
    )

    db.add(new_order)
    db.commit()
    # db.refresh(new_order)  # не нужен, если не возвращаем объект
    # 3. Возвращаем простой JSON
    return OrderStatusResponse(
        message="Create order",
        order_id=new_order.id
    )

# Запрос на редактирование заявки от оператора
# --- Оператор: полное редактирование ---
@app.post("/api/order/update/operator/{order_id}", response_model=OrderStatusResponse)
def update_order_operator(
    payload: OrderUpdateOperatorRequest,
    order_id: int = Path(..., ge=1),
    db: Session = Depends(get_db)
):
    # 1. Находим пользователя по uuid
    operator = db.query(User).filter(User.uuid == payload.uuid).first()
    if not operator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Оператор не найден"
        )

    if not operator.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # 2. Находим заявку
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заявка не найдена"
        )

    if not order.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Заявка неактивна"
        )

    # 3. Проверка прав: оператор может обновлять любую заявку (или можно добавить проверку по user_id, если нужно)
    # Если требуется, чтобы обновлять мог только тот, кто создал:
    # if order.user_id != operator.id:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нет прав на обновление этой заявки")

    # 4. Применяем обновления только для переданных полей (частичное обновление)
    # Внешние ключи
    if payload.executor_id is not None:
        order.executor_id = payload.executor_id
    if payload.type_work_id is not None:
        order.type_work_id = payload.type_work_id
    if payload.order_status_id is not None:
        order.order_status_id = payload.order_status_id

    # Данные заказчика
    if payload.customer_name is not None:
        order.customer_name = payload.customer_name
    if payload.customer_phone is not None:
        order.customer_phone = payload.customer_phone
    if payload.customer_address is not None:
        order.customer_address = payload.customer_address

    # Дополнительные поля
    if payload.agent is not None:
        order.agent = payload.agent
    if payload.description is not None:
        order.description = payload.description

    # Финансы
    if payload.price is not None:
        order.price = payload.price
    if payload.costs is not None:
        order.costs = payload.costs

    # Даты
    if payload.due_date is not None:
        order.due_date = payload.due_date

    # Обновляем метаданные аудита
    order.updated_by = operator.id
    order.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(order)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при обновлении заявки"
        )

    return OrderStatusResponse(
        message="Update order",
        order_id=order_id
    )

# Запрос на удаление заявки
# --- Оператор: полное редактирование ---
@app.post("/api/order/remove/operator/{order_id}", response_model=OrderStatusResponse)
def update_order_operator(request: UuidRequest, order_id: int = Path(..., ge=1), db: Session = Depends(get_db)):
    # Находим пользователя по uuid
    operator = db.query(User).filter(User.uuid == request.uuid).first()
    if not operator:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Оператор не найден"
        )

    if not operator.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    # Находим заявку
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заявка не найдена"
        )

    if not order.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Заявка уже удалена"
        )

    # Выполняем мягкое удаление
    order.is_active = False
    order.updated_by = operator.id
    order.updated_at = datetime.now(timezone.utc)

    # Сохраняем изменения
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при удалении заявки: {str(e)}"
        )

    return OrderStatusResponse(
        message="Remove order",
        order_id=order_id
    )

# Запрос на редактирование заявки от исполнителя
# --- Исполнитель: только статус работ ---
@app.post("/api/order/update/executor/{order_id}")
def update_order_executor(
    request: OrderUpdateExecutorRequest,
    order_id: int = Path(..., ge=1),
    db: Session = Depends(get_db)
):
    executor = db.query(User).filter(User.uuid == request.uuid).first()
    if not executor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Исполнитель не найден")

    if not executor.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован"
        )

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Заявка не найдена")

    # Дополнительная проверка: это действительно его заявка?
    # Если хочешь, чтобы исполнитель мог править только свои заявки — раскомментируй:
    # if order.executor_id != executor.id:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нельзя править чужую заявку")

    # Меняем только type_work_id
    order.order_status_id = request.order_status_id

    # Фиксируем изменения
    order.updated_at = datetime.now()
    order.updated_by = executor.id

    db.commit()

    return {
        "status": "success",
        "message": "Статус заявки успешно обновлён исполнителем",
        "order_id": order.id
    }

# Запрос на список заявок от оператора
@app.post("/api/order/list/operator", response_model=OrdersListOperatorResponse)
def list_orders_operator(request: UuidRequest, db: Session = Depends(get_db)):
    # 1. Проверяем, что пользователь существует
    operator = db.query(User).filter(User.uuid == request.uuid).first()
    if not operator:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Оператор не найден")

    # 2. Формируем список: заказы + исполнитель (если есть) + тип работ
    CreatorUser = aliased(User)
    CreatorPrivateData = aliased(PrivateData)

    # Запрос
    query = (
        db.query(
            Order.id,
            Order.customer_name,
            Order.customer_address,
            Order.customer_phone,
            Order.agent,
            # Информация об исполнителе
            PrivateData.name.label("executor_name"),
            PrivateData.surname.label("executor_surname"),
            # Информация о создателе (операторе)
            CreatorPrivateData.name.label("creator_name"),
            CreatorPrivateData.surname.label("creator_surname"),
            TypeWork.name.label("type_work_name"),
            OrderStatus.name.label("order_status_name"),
            Order.due_date,
            Order.price,
            Order.costs,
            Order.description,
            Order.is_active
        )
        .outerjoin(User, Order.executor_id == User.id)  # исполнитель
        .outerjoin(PrivateData, User.id == PrivateData.user_id)  # личные данные исполнителя
        .outerjoin(CreatorUser, Order.user_id == CreatorUser.id)  # создатель (оператор)
        .outerjoin(CreatorPrivateData, CreatorUser.id == CreatorPrivateData.user_id)  # личные данные создателя
        .join(TypeWork, Order.type_work_id == TypeWork.id)  # тип работ
        .join(OrderStatus, Order.order_status_id == OrderStatus.id)  # статус заявки
        .filter(Order.is_active == True)
        .all()
    )

    items = [
        OrderListItemOperator(
            id=row.id,
            creator_name=row.creator_name,
            creator_surname=row.creator_surname,
            customer_name=row.customer_name,
            customer_address=row.customer_address,
            customer_phone=row.customer_phone,
            agent_name=row.agent,
            executor_name=row.executor_name,
            executor_surname=row.executor_surname,
            type_work_name=row.type_work_name,
            order_status_id=row.order_status_name,
            due_date=row.due_date,
            price=row.price,
            costs=row.costs,
            description=row.description
        )
        for row in query
    ]

    return OrdersListOperatorResponse(orders=items)

# Запрос на список заявок от исполнителя
@app.post("/api/order/list/executor", response_model=OrdersListExecutorResponse)
def list_orders_operator(request: UuidRequest, db: Session = Depends(get_db)):
    # 1. Проверяем, что пользователь существует
    executor = db.query(User).filter(User.uuid == request.uuid).first()
    if not executor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Оператор не найден")

    # 2. Формируем список: заказы + исполнитель (если есть) + тип работ
    CreatorUser = aliased(User)
    CreatorPrivateData = aliased(PrivateData)

    # Запрос - теперь используем INNER JOIN для исполнителя
    query = (
        db.query(
            Order.id,
            Order.customer_name,
            Order.customer_address,
            Order.customer_phone,
            Order.agent,
            # Информация об исполнителе
            PrivateData.name.label("executor_name"),
            PrivateData.surname.label("executor_surname"),
            # Информация о создателе (операторе)
            CreatorPrivateData.name.label("creator_name"),
            CreatorPrivateData.surname.label("creator_surname"),
            TypeWork.name.label("type_work_name"),
            OrderStatus.name.label("order_status_name"),
            Order.due_date,
            Order.price,
            Order.costs,
            Order.description,
            Order.is_active
        )
        .join(User, Order.executor_id == User.id)  # INNER JOIN - только заявки с исполнителем
        .join(PrivateData, User.id == PrivateData.user_id)  # INNER JOIN - данные исполнителя
        .outerjoin(CreatorUser, Order.user_id == CreatorUser.id)  # создатель (оператор)
        .outerjoin(CreatorPrivateData, CreatorUser.id == CreatorPrivateData.user_id)  # личные данные создателя
        .join(TypeWork, Order.type_work_id == TypeWork.id)  # тип работ
        .join(OrderStatus, Order.order_status_id == OrderStatus.id)  # статус заявки
        .filter(Order.is_active == True)
        .filter(Order.executor_id == executor.id)
        .all()
    )

    items = [
        OrderListItemExecutor(
            id=row.id,
            creator_name=row.creator_name,
            creator_surname=row.creator_surname,
            customer_name=row.customer_name,
            customer_address=row.customer_address,
            customer_phone=row.customer_phone,
            type_work_name=row.type_work_name,
            order_status_name=row.order_status_name,
            due_date=row.due_date,
            description=row.description
        )
        for row in query
    ]

    return OrdersListExecutorResponse(orders=items)

if __name__ == "__main__":
    log_config = uvicorn.config.LOGGING_CONFIG

    log_config["formatters"]["access"]["fmt"] = "%(asctime)s - %(levelname)s - %(message)s"
    log_config["formatters"]["access"]["datefmt"] = "%Y-%m-%d %H:%M:%S"

    log_config["formatters"]["default"]["fmt"] = "%(asctime)s - %(levelname)s - %(message)s"
    log_config["formatters"]["default"]["datefmt"] = "%Y-%m-%d %H:%M:%S"

    print("🚀 Запуск сервера...")

    print("\n🔗 http://localhost:8000")
    print("📚 Документация: http://localhost:8000/docs")

    # Исправленный запуск
    uvicorn.run(
        app,  # Передаем объект app напрямую
        host="0.0.0.0",
        port=8000,
        log_config=log_config
    )