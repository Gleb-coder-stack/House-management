from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from datetime import datetime
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import io

print("✅ Все модули установлены правильно!")


def create_payment_documents(output_path, data):
    """Создает Word, Excel и PDF документы"""

    # Создаем базовое имя файла без расширения
    base_path = output_path.replace('.docx', '')

    try:
        # Создаем все три документа
        word_path = create_word_document(f"{base_path}.docx", data)
        excel_path = create_excel_document(f"{base_path}.xlsx", data)
        pdf_path = create_pdf_document(f"{base_path}.pdf", data)

        print(f"✅ Документы созданы: Word={word_path}, Excel={excel_path}, PDF={pdf_path}")

        # Возвращаем пути ко всем файлам
        return {
            'word': word_path,
            'excel': excel_path,
            'pdf': pdf_path
        }
    except Exception as e:
        print(f"❌ Ошибка при создании документов: {e}")
        raise


def create_word_document(output_path, data):
    """Создает Word документ"""
    try:
        doc = Document()

        # Настройка стилей
        style = doc.styles['Normal']
        style.font.name = 'Times New Roman'
        style.font.size = Pt(10)

        # Заголовок документа
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.add_run("Расчет платы за жилищно-коммунальные услуги")
        title_run.font.size = Pt(12)
        title_run.font.bold = True

        # Информация о плательщике
        info_paragraph = doc.add_paragraph()
        info_paragraph.add_run(f"Плательщик: {data.get('payer_name', '')}\n")
        info_paragraph.add_run(f"Адрес: {data.get('address', '')}\n")
        info_paragraph.add_run(f"Период: {data.get('period', '')}\n")
        info_paragraph.add_run(f"Дата формирования: {datetime.now().strftime('%d.%m.%Y')}")

        doc.add_paragraph()  # Пустая строка

        # Создание основной таблицы
        table = doc.add_table(rows=9, cols=7)
        table.style = 'Table Grid'

        # Заголовок таблицы
        table.cell(0, 0).merge(table.cell(1, 0))
        table.cell(0, 0).text = "Виды услуг"
        table.cell(0, 0).vertical_alignment = WD_ALIGN_PARAGRAPH.CENTER

        table.cell(0, 1).merge(table.cell(0, 2))
        table.cell(0, 1).text = "Сумма платы с учетом рассрочки платежа"

        table.cell(0, 3).merge(table.cell(0, 4))
        table.cell(0, 3).text = "Проценты за рассрочку"

        table.cell(0, 5).text = "Процентная ставка"
        table.cell(0, 6).text = "К оплате с учетом рассрочки платежа и процентов за рассрочку, руб."

        # Вторая строка заголовка
        table.cell(1, 1).text = "от платы за расчетный период"
        table.cell(1, 2).text = "от платы за аналогичный период прошлого года"
        table.cell(1, 3).text = "руб."
        table.cell(1, 4).text = "%"
        table.cell(1, 5).text = ""
        table.cell(1, 6).text = ""

        # Номера колонок
        table.cell(2, 0).text = "1"
        table.cell(2, 1).text = "2"
        table.cell(2, 2).text = "3"
        table.cell(2, 3).text = "4"
        table.cell(2, 4).text = "5"
        table.cell(2, 5).text = "6"
        table.cell(2, 6).text = "7"

        # Заполнение данных
        services = [
            "Отопление",
            "Горячее водоснабжение",
            "Холодное водоснабжение",
            "Водоотведение",
            "Электроснабжение",
            "Газоснабжение"
        ]

        service_data_map = {
            "Отопление": "Отопление",
            "Горячее водоснабжение": "Горячее водоснабжение",
            "Холодное водоснабжение": "Холодное водоснабжение",
            "Водоотведение": "Водоотведение",
            "Электроснабжение": "Электроснабжение",
            "Газоснабжение": "Газоснабжение"
        }

        # Переменная для подсчета общей суммы
        total_sum = 0

        for i, service in enumerate(services):
            row_idx = i + 3
            table.cell(row_idx, 0).text = service

            mapped_service = service_data_map.get(service)
            if mapped_service in data.get('services', {}):
                service_data = data['services'][mapped_service]
                table.cell(row_idx, 1).text = str(service_data.get('current_period', ''))
                table.cell(row_idx, 2).text = str(service_data.get('last_year_period', ''))
                table.cell(row_idx, 3).text = str(service_data.get('installment_fee_rub', ''))
                table.cell(row_idx, 4).text = str(service_data.get('installment_fee_percent', ''))
                table.cell(row_idx, 5).text = str(service_data.get('interest_rate', ''))

                total_with_installment = service_data.get('total_with_installment', '')
                table.cell(row_idx, 6).text = str(total_with_installment)

                # Суммируем для итоговой строки
                try:
                    if total_with_installment:
                        total_sum += float(total_with_installment)
                except (ValueError, TypeError):
                    pass

        # Добавляем итоговую строку
        table.cell(8, 0).text = "Итого к оплате за расчетный период с учетом рассрочки:"
        table.cell(8, 6).text = f"{total_sum:.2f}"

        # Настройка выравнивания
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for i in range(3, 9):
            table.cell(i, 0).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT

        # Добавляем подпись плательщика
        doc.add_paragraph()  # Пустая строка
        doc.add_paragraph()  # Пустая строка

        signature_paragraph = doc.add_paragraph()
        signature_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        signature_paragraph.add_run("Подпись плательщика: _________________")
        signature_paragraph.runs[0].font.bold = True

        # Добавляем место для подписи
        doc.add_paragraph()  # Пустая строка
        doc.add_paragraph()  # Пустая строка
        doc.add_paragraph()  # Пустая строка

        date_paragraph = doc.add_paragraph()
        date_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        date_paragraph.add_run("Дата: _________________")

        # Сохранение документа
        doc.save(output_path)
        print(f"✅ Word документ создан: {output_path}")
        return output_path
    except Exception as e:
        print(f"❌ Ошибка при создании Word документа: {e}")
        raise


def create_excel_document(output_path, data):
    """Создает Excel документ"""
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Платежный документ"

        # Настройка стилей
        header_font = Font(name='Times New Roman', size=12, bold=True)
        normal_font = Font(name='Times New Roman', size=10)
        bold_font = Font(name='Times New Roman', size=10, bold=True)

        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        left_align = Alignment(horizontal='left', vertical='center')

        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'),
                             top=Side(style='thin'), bottom=Side(style='thin'))

        header_fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")

        # Заголовок документа
        ws.merge_cells('A1:G1')
        ws['A1'] = "Расчет платы за жилищно-коммунальные услуги"
        ws['A1'].font = header_font
        ws['A1'].alignment = center_align

        # Информация о плательщике
        ws['A3'] = f"Плательщик: {data.get('payer_name', '')}"
        ws['A4'] = f"Адрес: {data.get('address', '')}"
        ws['A5'] = f"Период: {data.get('period', '')}"
        ws['A6'] = f"Дата формирования: {datetime.now().strftime('%d.%m.%Y')}"

        # Создание таблицы
        # Заголовки таблицы
        headers = [
            ("A8:A9", "Виды услуг"),
            ("B8:C8", "Сумма платы с учетом рассрочки платежа"),
            ("D8:E8", "Проценты за рассрочку"),
            ("F8:F9", "Процентная ставка"),
            ("G8:G9", "К оплате с учетом рассрочки платежа и процентов за рассрочку, руб.")
        ]

        for cell_range, text in headers:
            ws.merge_cells(cell_range)
            cell = ws[cell_range.split(':')[0]]
            cell.value = text
            cell.alignment = center_align
            cell.font = bold_font
            cell.border = thin_border
            cell.fill = header_fill

        # Подзаголовки
        sub_headers = {
            'B9': 'от платы за расчетный период',
            'C9': 'от платы за аналогичный период прошлого года',
            'D9': 'руб.',
            'E9': '%'
        }

        for cell_ref, text in sub_headers.items():
            cell = ws[cell_ref]
            cell.value = text
            cell.alignment = center_align
            cell.font = bold_font
            cell.border = thin_border
            cell.fill = header_fill

        # Номера колонок
        col_numbers = ['1', '2', '3', '4', '5', '6', '7']
        for i, num in enumerate(col_numbers, 1):
            cell = ws.cell(row=10, column=i)
            cell.value = num
            cell.alignment = center_align
            cell.font = bold_font
            cell.border = thin_border
            cell.fill = header_fill

        # Данные услуг
        services = [
            "Отопление",
            "Горячее водоснабжение",
            "Холодное водоснабжение",
            "Водоотведение",
            "Электроснабжение",
            "Газоснабжение"
        ]

        service_data_map = {
            "Отопление": "Отопление",
            "Горячее водоснабжение": "Горячее водоснабжение",
            "Холодное водоснабжение": "Холодное водоснабжение",
            "Водоотведение": "Водоотведение",
            "Электроснабжение": "Электроснабжение",
            "Газоснабжение": "Газоснабжение"
        }

        # Переменная для подсчета общей суммы
        total_sum = 0

        for i, service in enumerate(services):
            row = 11 + i
            ws.cell(row=row, column=1).value = service
            ws.cell(row=row, column=1).alignment = left_align
            ws.cell(row=row, column=1).font = normal_font
            ws.cell(row=row, column=1).border = thin_border

            mapped_service = service_data_map.get(service)
            if mapped_service in data.get('services', {}):
                service_data = data['services'][mapped_service]
                columns_data = [
                    service_data.get('current_period', ''),
                    service_data.get('last_year_period', ''),
                    service_data.get('installment_fee_rub', ''),
                    service_data.get('installment_fee_percent', ''),
                    service_data.get('interest_rate', ''),
                    service_data.get('total_with_installment', '')
                ]

                for col, value in enumerate(columns_data, 2):
                    cell = ws.cell(row=row, column=col)
                    cell.value = value
                    cell.alignment = center_align
                    cell.font = normal_font
                    cell.border = thin_border

                # Суммируем для итоговой строки
                total_with_installment = service_data.get('total_with_installment', '')
                if total_with_installment:
                    try:
                        total_sum += float(total_with_installment)
                    except (ValueError, TypeError):
                        pass

        # Добавляем итоговую строку
        ws.cell(row=18, column=1).value = "Итого к оплате за расчетный период с учетом рассрочки:"
        ws.cell(row=18, column=1).font = bold_font
        ws.cell(row=18, column=1).alignment = left_align
        ws.cell(row=18, column=1).border = thin_border

        ws.cell(row=18, column=7).value = total_sum
        ws.cell(row=18, column=7).font = bold_font
        ws.cell(row=18, column=7).alignment = center_align
        ws.cell(row=18, column=7).border = thin_border

        # Добавляем подпись плательщика
        ws.merge_cells(f'A20:G20')
        ws['A20'] = "Подпись плательщика: _________________"
        ws['A20'].alignment = Alignment(horizontal='right')
        ws['A20'].font = bold_font

        ws.merge_cells(f'A21:G21')
        ws['A21'] = "Дата: _________________"
        ws['A21'].alignment = Alignment(horizontal='right')

        # Настройка ширины колонок
        column_widths = [35, 15, 15, 10, 10, 15, 20]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[chr(64 + i)].width = width

        # Сохранение
        wb.save(output_path)
        print(f"✅ Excel документ создан: {output_path}")
        return output_path
    except Exception as e:
        print(f"❌ Ошибка при создании Excel документа: {e}")
        raise


def create_pdf_document(output_path, data):
    """Создает PDF документ"""
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from datetime import datetime

        c = canvas.Canvas(output_path, pagesize=A4)
        width, height = A4

        # Регистрируем шрифты
        try:
            # Пробуем разные варианты шрифтов
            pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
            pdfmetrics.registerFont(TTFont('Arial-Bold', 'arialbd.ttf'))
            main_font = "Arial"
            bold_font = "Arial-Bold"
        except:
            try:
                # Альтернативные шрифты
                pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
                pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', 'DejaVuSans-Bold.ttf'))
                main_font = "DejaVuSans"
                bold_font = "DejaVuSans-Bold"
            except:
                # Используем стандартные шрифты
                main_font = "Helvetica"
                bold_font = "Helvetica-Bold"
                print("⚠️  Используются стандартные шрифты")

        # Заголовок - используем обычный шрифт вместо жирного
        c.setFont(main_font, 14)
        c.drawCentredString(width / 2, height - 40, "Расчет платы за жилищно-коммунальные услуги")

        # Информация о плательщике
        c.setFont(main_font, 10)
        y_position = height - 80
        c.drawString(50, y_position, f"Плательщик: {data.get('payer_name', '')}")
        y_position -= 20
        c.drawString(50, y_position, f"Адрес: {data.get('address', '')}")
        y_position -= 20
        c.drawString(50, y_position, f"Период: {data.get('period', '')}")
        y_position -= 20
        c.drawString(50, y_position, f"Дата формирования: {datetime.now().strftime('%d.%m.%Y')}")

        y_position -= 40

        # Создание таблицы
        col_widths = [120, 80, 80, 50, 50, 60, 70]
        row_height = 25

        # Заголовок таблицы - используем полные названия
        headers = ["Виды услуг", "Текущий период", "Прошлый год", "Руб.", "%", "Ставка", "Итого"]

        # Рисуем заголовки таблицы
        x_position = 20
        y_position -= row_height

        # Для заголовков используем обычный шрифт
        c.setFont(main_font, 9)

        for i, header in enumerate(headers):
            c.drawString(x_position + 5, y_position + 10, header)
            x_position += col_widths[i]

        # Линия под заголовком
        c.line(20, y_position, width - 20, y_position)

        # Данные услуг
        services = [
            "Отопление",
            "Горячее водоснабжение",
            "Холодное водоснабжение",
            "Водоотведение",
            "Электроснабжение",
            "Газоснабжение"
        ]

        service_data_map = {
            "Отопление": "Отопление",
            "Горячее водоснабжение": "Горячее водоснабжение",
            "Холодное водоснабжение": "Холодное водоснабжение",
            "Водоотведение": "Водоотведение",
            "Электроснабжение": "Электроснабжение",
            "Газоснабжение": "Газоснабжение"
        }

        total_sum = 0

        for i, service in enumerate(services):
            y_position -= row_height
            x_position = 20

            # Название услуги
            c.setFont(main_font, 9)
            c.drawString(x_position + 5, y_position + 10, service)
            x_position += col_widths[0]

            mapped_service = service_data_map.get(service)
            if mapped_service in data.get('services', {}):
                service_data = data['services'][mapped_service]

                # Данные по колонкам
                columns_data = [
                    service_data.get('current_period', '0'),
                    service_data.get('last_year_period', '0'),
                    service_data.get('installment_fee_rub', '0'),
                    service_data.get('installment_fee_percent', '0'),
                    service_data.get('interest_rate', '0'),
                    service_data.get('total_with_installment', '0')
                ]

                for j, value in enumerate(columns_data):
                    # Форматируем числа
                    try:
                        if value and float(value) != 0:
                            display_value = f"{float(value):.2f}"
                        else:
                            display_value = "0.00"
                    except:
                        display_value = str(value)

                    c.drawString(x_position + 5, y_position + 10, display_value)
                    x_position += col_widths[j + 1]

                # Суммируем для итоговой строки
                total_with_installment = service_data.get('total_with_installment', '0')
                if total_with_installment:
                    try:
                        total_sum += float(total_with_installment)
                    except (ValueError, TypeError):
                        pass

            # Горизонтальная линия между строками
            c.line(20, y_position, width - 20, y_position)

        # Добавляем строку "Итого к оплате" С суммой
        y_position -= row_height
        c.setFont(main_font, 10)
        c.drawString(20 + 5, y_position + 10, "Итого к оплате за расчетный период с учетом рассрочки:")

        # Добавляем итоговую сумму в последнюю колонку
        x_position_total = 20 + sum(col_widths[:-1])
        c.drawString(x_position_total + 5, y_position + 10, f"{total_sum:.2f}")

        # Горизонтальная линия под итоговой строкой
        c.line(20, y_position, width - 20, y_position)

        # Добавляем подпись плательщика
        y_position -= 50
        c.setFont(main_font, 10)
        c.drawString(width - 250, y_position, "Подпись плательщика: _________________")

        y_position -= 25
        c.drawString(width - 150, y_position, "Дата: _________________")

        # Рамка вокруг всего документа
        c.rect(10, 50, width - 20, height - 100)

        # Сохранение PDF
        c.save()
        print(f"✅ PDF документ создан: {output_path}")
        return output_path

    except Exception as e:
        print(f"❌ Ошибка при создании PDF документа: {e}")
        # Создаем простый PDF с текстом ошибки
        try:
            c = canvas.Canvas(output_path, pagesize=A4)
            c.setFont("Helvetica", 12)
            c.drawString(100, 500, "Ошибка при создании PDF документа")
            c.drawString(100, 480, f"Ошибка: {str(e)}")
            c.save()
        except:
            pass
        raise