from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import Session
from contextlib import contextmanager
import os

# Безопасное получение URL базы данных
def get_database_url():
    return os.getenv("DATABASE_URL", "postgresql://postgres:@localhost:5432/Housing")

# Создание движка
engine = create_engine(
    get_database_url(),
    pool_pre_ping=True,
    echo=False  # Установите True для отладки SQL запросов
)

class Base(DeclarativeBase):
    pass

class Payment(Base):
    __tablename__ = "Payments"

    id_payment = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_house = Column(Integer, nullable=False)
    apartment_number = Column(Integer, nullable=False)
    residents_count = Column(Integer, nullable=False)
    area = Column(Float, nullable=False)
    payment_amount = Column(Float, nullable=False)
    payment_month = Column(Integer, nullable=False)
    payment_year = Column(Integer, nullable=False)

    def to_dict(self):
        return {
            "id_payment": self.id_payment,
            "id_house": self.id_house,
            "apartment_number": self.apartment_number,
            "residents_count": self.residents_count,
            "area": self.area,
            "payment_amount": self.payment_amount,
            "payment_month": self.payment_month,
            "payment_year": self.payment_year
        }

# Создаем таблицы
def create_tables():
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Таблицы успешно созданы/проверены")
    except Exception as e:
        print(f"❌ Ошибка при создании таблиц: {e}")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Функция для получения сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Контекстный менеджер для сессий
@contextmanager
def get_db_session():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# Проверка подключения
def test_connection():
    try:
        with engine.connect() as connection:
            print("✅ Подключение к PostgreSQL успешно")
            return True
    except Exception as e:
        print(f"❌ Ошибка подключения к PostgreSQL: {e}")
        return False

# Инициализация базы данных
def init_db():
    test_connection()
    create_tables()

# Инициализация при импорте
init_db()