from fastapi import FastAPI, HTTPException, Depends, Request, Form
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, validator
from typing import List, Optional
from sqlalchemy.orm import Session
import os
import sys
import uuid
from Database import get_db, Payment, SessionLocal

app = FastAPI(title="Housing Payments API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Добавляем текущую директорию в путь для импорта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Монтирование статических файлов
app.mount("/static", StaticFiles(directory="."), name="static")

# Добавляем шаблоны
templates = Jinja2Templates(directory=".")


class PaymentCreate(BaseModel):
    id_house: int
    apartment_number: int
    residents_count: int
    area: float
    payment_amount: float
    payment_month: int
    payment_year: int

    @validator('payment_month')
    def validate_month(cls, v):
        if v < 1 or v > 12:
            raise ValueError('Месяц должен быть от 1 до 12')
        return v

    @validator('payment_year')
    def validate_year(cls, v):
        if v < 2000 or v > 2100:
            raise ValueError('Год должен быть между 2000 и 2100')
        return v

    @validator('id_house', 'apartment_number', 'residents_count')
    def validate_positive_numbers(cls, v):
        if v <= 0:
            raise ValueError('Значение должно быть положительным')
        return v


class PaymentUpdate(BaseModel):
    id_house: Optional[int] = None
    apartment_number: Optional[int] = None
    residents_count: Optional[int] = None
    area: Optional[float] = None
    payment_amount: Optional[float] = None
    payment_month: Optional[int] = None
    payment_year: Optional[int] = None

    @validator('payment_month')
    def validate_month(cls, v):
        if v is not None and (v < 1 or v > 12):
            raise ValueError('Месяц должен быть от 1 до 12')
        return v

    @validator('payment_year')
    def validate_year(cls, v):
        if v is not None and (v < 2000 or v > 2100):
            raise ValueError('Год должен быть между 2000 и 2100')
        return v


class PaymentResponse(BaseModel):
    id_payment: int
    id_house: int
    apartment_number: int
    residents_count: int
    area: float
    payment_amount: float
    payment_month: int
    payment_year: int

    class Config:
        from_attributes = True


@app.on_event("startup")
async def startup_event():
    """Проверка подключения к БД при запуске"""
    try:
        # Создаем директорию для документов если не существует
        os.makedirs("generated_documents", exist_ok=True)
        print("✅ Директория для документов создана/проверена")
    except Exception as e:
        print(f"❌ Ошибка при создании директории: {e}")


# Главная страница - управление платежами
@app.get("/", response_class=HTMLResponse)
async def main(request: Request):
    return templates.TemplateResponse("interface.html", {"request": request})


# Страница генерации документов
@app.get("/document", response_class=HTMLResponse)
async def document_page(request: Request):
    return templates.TemplateResponse("document_generator.html", {"request": request})


# API endpoints для платежей
@app.get("/api/payments", response_model=List[PaymentResponse])
def get_payments(db: Session = Depends(get_db)):
    try:
        payments = db.query(Payment).order_by(Payment.id_payment.desc()).all()
        return payments
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении платежей: {str(e)}")


@app.get("/api/payments/{payment_id}", response_model=PaymentResponse)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    try:
        payment = db.query(Payment).filter(Payment.id_payment == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Платеж не найден")
        return payment
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении платежа: {str(e)}")


@app.post("/api/payments", response_model=PaymentResponse)
def create_payment(payment_data: PaymentCreate, db: Session = Depends(get_db)):
    try:
        # Проверяем, существует ли уже такой платеж
        existing_payment = db.query(Payment).filter(
            Payment.id_house == payment_data.id_house,
            Payment.apartment_number == payment_data.apartment_number,
            Payment.payment_month == payment_data.payment_month,
            Payment.payment_year == payment_data.payment_year
        ).first()

        if existing_payment:
            raise HTTPException(
                status_code=400,
                detail="Платеж для этой квартиры за указанный период уже существует"
            )

        # Создаем экземпляр SQLAlchemy модели
        payment = Payment(
            id_house=payment_data.id_house,
            apartment_number=payment_data.apartment_number,
            residents_count=payment_data.residents_count,
            area=payment_data.area,
            payment_amount=payment_data.payment_amount,
            payment_month=payment_data.payment_month,
            payment_year=payment_data.payment_year
        )

        db.add(payment)
        db.commit()
        db.refresh(payment)
        return payment

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при создании платежа: {str(e)}")


@app.put("/api/payments/{payment_id}", response_model=PaymentResponse)
def update_payment(payment_id: int, payment_data: PaymentCreate, db: Session = Depends(get_db)):
    try:
        payment = db.query(Payment).filter(Payment.id_payment == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Платеж не найден")

        # Проверяем уникальность (исключая текущую запись)
        existing_payment = db.query(Payment).filter(
            Payment.id_house == payment_data.id_house,
            Payment.apartment_number == payment_data.apartment_number,
            Payment.payment_month == payment_data.payment_month,
            Payment.payment_year == payment_data.payment_year,
            Payment.id_payment != payment_id
        ).first()

        if existing_payment:
            raise HTTPException(
                status_code=400,
                detail="Платеж для этой квартиры за указанный период уже существует"
            )

        # Обновляем поля
        payment.id_house = payment_data.id_house
        payment.apartment_number = payment_data.apartment_number
        payment.residents_count = payment_data.residents_count
        payment.area = payment_data.area
        payment.payment_amount = payment_data.payment_amount
        payment.payment_month = payment_data.payment_month
        payment.payment_year = payment_data.payment_year

        db.commit()
        db.refresh(payment)
        return payment

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении платежа: {str(e)}")


@app.patch("/api/payments/{payment_id}", response_model=PaymentResponse)
def patch_payment(payment_id: int, payment_data: PaymentUpdate, db: Session = Depends(get_db)):
    try:
        payment = db.query(Payment).filter(Payment.id_payment == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Платеж не найден")

        # Обновляем только переданные поля
        update_data = payment_data.dict(exclude_unset=True)

        # Если обновляются поля, которые могут создать дубликат
        if any(field in update_data for field in ['id_house', 'apartment_number', 'payment_month', 'payment_year']):
            id_house = update_data.get('id_house', payment.id_house)
            apartment_number = update_data.get('apartment_number', payment.apartment_number)
            payment_month = update_data.get('payment_month', payment.payment_month)
            payment_year = update_data.get('payment_year', payment.payment_year)

            existing_payment = db.query(Payment).filter(
                Payment.id_house == id_house,
                Payment.apartment_number == apartment_number,
                Payment.payment_month == payment_month,
                Payment.payment_year == payment_year,
                Payment.id_payment != payment_id
            ).first()

            if existing_payment:
                raise HTTPException(
                    status_code=400,
                    detail="Платеж для этой квартиры за указанный период уже существует"
                )

        for field, value in update_data.items():
            setattr(payment, field, value)

        db.commit()
        db.refresh(payment)
        return payment

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении платежа: {str(e)}")


@app.delete("/api/payments/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    try:
        payment = db.query(Payment).filter(Payment.id_payment == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Платеж не найден")

        db.delete(payment)
        db.commit()
        return {"message": "Платеж успешно удален"}

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении платежа: {str(e)}")


@app.post("/api/generate-document")
async def generate_document(
        payer_name: str = Form(...),
        address: str = Form(...),
        period: str = Form(...),
        # Данные по услугам
        heating_current: float = Form(0),
        heating_last_year: float = Form(0),
        heating_installment_rub: float = Form(0),
        heating_installment_percent: float = Form(0),
        heating_interest_rate: float = Form(0),
        heating_total: float = Form(0),

        hot_water_current: float = Form(0),
        hot_water_last_year: float = Form(0),
        hot_water_installment_rub: float = Form(0),
        hot_water_installment_percent: float = Form(0),
        hot_water_interest_rate: float = Form(0),
        hot_water_total: float = Form(0),

        cold_water_current: float = Form(0),
        cold_water_last_year: float = Form(0),
        cold_water_installment_rub: float = Form(0),
        cold_water_installment_percent: float = Form(0),
        cold_water_interest_rate: float = Form(0),
        cold_water_total: float = Form(0),

        water_disposal_current: float = Form(0),
        water_disposal_last_year: float = Form(0),
        water_disposal_installment_rub: float = Form(0),
        water_disposal_installment_percent: float = Form(0),
        water_disposal_interest_rate: float = Form(0),
        water_disposal_total: float = Form(0),

        electricity_current: float = Form(0),
        electricity_last_year: float = Form(0),
        electricity_installment_rub: float = Form(0),
        electricity_installment_percent: float = Form(0),
        electricity_interest_rate: float = Form(0),
        electricity_total: float = Form(0),

        gas_current: float = Form(0),
        gas_last_year: float = Form(0),
        gas_installment_rub: float = Form(0),
        gas_installment_percent: float = Form(0),
        gas_interest_rate: float = Form(0),
        gas_total: float = Form(0)
):
    try:
        from word_housing import create_payment_documents

        # Формируем данные для документа
        data = {
            'payer_name': payer_name,
            'address': address,
            'period': period,
            'services': {
                'Отопление': {
                    'current_period': f"{heating_current:.2f}" if heating_current else '',
                    'last_year_period': f"{heating_last_year:.2f}" if heating_last_year else '',
                    'installment_fee_rub': f"{heating_installment_rub:.2f}" if heating_installment_rub else '',
                    'installment_fee_percent': f"{heating_installment_percent:.2f}" if heating_installment_percent else '',
                    'interest_rate': f"{heating_interest_rate:.2f}" if heating_interest_rate else '',
                    'total_with_installment': f"{heating_total:.2f}" if heating_total else ''
                },
                'Горячее водоснабжение': {
                    'current_period': f"{hot_water_current:.2f}" if hot_water_current else '',
                    'last_year_period': f"{hot_water_last_year:.2f}" if hot_water_last_year else '',
                    'installment_fee_rub': f"{hot_water_installment_rub:.2f}" if hot_water_installment_rub else '',
                    'installment_fee_percent': f"{hot_water_installment_percent:.2f}" if hot_water_installment_percent else '',
                    'interest_rate': f"{hot_water_interest_rate:.2f}" if hot_water_interest_rate else '',
                    'total_with_installment': f"{hot_water_total:.2f}" if hot_water_total else ''
                },
                'Холодное водоснабжение': {
                    'current_period': f"{cold_water_current:.2f}" if cold_water_current else '',
                    'last_year_period': f"{cold_water_last_year:.2f}" if cold_water_last_year else '',
                    'installment_fee_rub': f"{cold_water_installment_rub:.2f}" if cold_water_installment_rub else '',
                    'installment_fee_percent': f"{cold_water_installment_percent:.2f}" if cold_water_installment_percent else '',
                    'interest_rate': f"{cold_water_interest_rate:.2f}" if cold_water_interest_rate else '',
                    'total_with_installment': f"{cold_water_total:.2f}" if cold_water_total else ''
                },
                'Водоотведение': {
                    'current_period': f"{water_disposal_current:.2f}" if water_disposal_current else '',
                    'last_year_period': f"{water_disposal_last_year:.2f}" if water_disposal_last_year else '',
                    'installment_fee_rub': f"{water_disposal_installment_rub:.2f}" if water_disposal_installment_rub else '',
                    'installment_fee_percent': f"{water_disposal_installment_percent:.2f}" if water_disposal_installment_percent else '',
                    'interest_rate': f"{water_disposal_interest_rate:.2f}" if water_disposal_interest_rate else '',
                    'total_with_installment': f"{water_disposal_total:.2f}" if water_disposal_total else ''
                },
                'Электроснабжение': {
                    'current_period': f"{electricity_current:.2f}" if electricity_current else '',
                    'last_year_period': f"{electricity_last_year:.2f}" if electricity_last_year else '',
                    'installment_fee_rub': f"{electricity_installment_rub:.2f}" if electricity_installment_rub else '',
                    'installment_fee_percent': f"{electricity_installment_percent:.2f}" if electricity_installment_percent else '',
                    'interest_rate': f"{electricity_interest_rate:.2f}" if electricity_interest_rate else '',
                    'total_with_installment': f"{electricity_total:.2f}" if electricity_total else ''
                },
                'Газоснабжение': {
                    'current_period': f"{gas_current:.2f}" if gas_current else '',
                    'last_year_period': f"{gas_last_year:.2f}" if gas_last_year else '',
                    'installment_fee_rub': f"{gas_installment_rub:.2f}" if gas_installment_rub else '',
                    'installment_fee_percent': f"{gas_installment_percent:.2f}" if gas_installment_percent else '',
                    'interest_rate': f"{gas_interest_rate:.2f}" if gas_interest_rate else '',
                    'total_with_installment': f"{gas_total:.2f}" if gas_total else ''
                }
            }
        }

        # Создаем уникальное имя файла
        filename_base = f"payment_document_{uuid.uuid4().hex[:8]}"

        # Создаем директорию если не существует
        os.makedirs("generated_documents", exist_ok=True)

        # Генерируем все три документа
        filepath = os.path.join("generated_documents", f"{filename_base}.docx")
        result = create_payment_documents(filepath, data)

        print(f"✅ Результат генерации документов: {result}")

        return JSONResponse({
            "message": "Документы успешно созданы",
            "files": {
                "word": {
                    "filename": f"{filename_base}.docx",
                    "download_url": f"/api/download-document/{filename_base}.docx"
                },
                "excel": {
                    "filename": f"{filename_base}.xlsx",
                    "download_url": f"/api/download-document/{filename_base}.xlsx"
                },
                "pdf": {
                    "filename": f"{filename_base}.pdf",
                    "download_url": f"/api/download-document/{filename_base}.pdf"
                }
            }
        })

    except Exception as e:
        print(f"❌ Ошибка при создании документов: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании документов: {str(e)}")


# API для скачивания документа
@app.get("/api/download-document/{filename}")
async def download_document(filename: str):
    filepath = os.path.join("generated_documents", filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Файл не найден")

    # Определяем тип контента в зависимости от расширения файла
    content_types = {
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.pdf': 'application/pdf'
    }

    file_ext = os.path.splitext(filename)[1].lower()
    media_type = content_types.get(file_ext, 'application/octet-stream')

    return FileResponse(
        filepath,
        media_type=media_type,
        filename=f"Платежный_документ_{filename}"
    )


# Статистика
@app.get("/api/statistics")
def get_statistics(db: Session = Depends(get_db)):
    try:
        total_payments = db.query(Payment).count()

        total_amount_result = db.query(db.func.sum(Payment.payment_amount)).scalar()
        total_amount = float(total_amount_result) if total_amount_result else 0.0

        houses_count = db.query(Payment.id_house).distinct().count()

        return {
            "total_payments": total_payments,
            "total_amount": round(total_amount, 2),
            "houses_count": houses_count,
            "average_payment": round(total_amount / total_payments, 2) if total_payments > 0 else 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении статистики: {str(e)}")


# Health check
@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    try:
        # Проверяем подключение к БД
        db.execute("SELECT 1")
        return {
            "status": "healthy",
            "database": "connected",
            "service": "Housing Payments API"
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database connection failed: {str(e)}")


# Поиск платежей
@app.get("/api/payments/search/{query}")
def search_payments(query: str, db: Session = Depends(get_db)):
    try:
        if query.isdigit():
            # Если запрос - число, ищем по номеру дома или квартиры
            payments = db.query(Payment).filter(
                (Payment.id_house == int(query)) |
                (Payment.apartment_number == int(query))
            ).all()
        else:
            # Иначе возвращаем все платежи
            payments = db.query(Payment).all()

        return payments
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при поиске платежей: {str(e)}")


# Получение всех документов (для администрирования)
@app.get("/api/documents")
def get_documents():
    try:
        documents_dir = "generated_documents"
        if not os.path.exists(documents_dir):
            return []

        documents = []
        for filename in os.listdir(documents_dir):
            if filename.endswith(('.docx', '.xlsx', '.pdf')):
                filepath = os.path.join(documents_dir, filename)
                file_stats = os.stat(filepath)

                # Определяем тип документа
                if filename.endswith('.docx'):
                    doc_type = 'Word'
                elif filename.endswith('.xlsx'):
                    doc_type = 'Excel'
                elif filename.endswith('.pdf'):
                    doc_type = 'PDF'
                else:
                    doc_type = 'Unknown'

                documents.append({
                    'filename': filename,
                    'type': doc_type,
                    'created_time': file_stats.st_ctime,
                    'size': file_stats.st_size,
                    'download_url': f'/api/download-document/{filename}'
                })

        # Сортируем по дате создания (новые сначала)
        documents.sort(key=lambda x: x['created_time'], reverse=True)
        return documents
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении списка документов: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )