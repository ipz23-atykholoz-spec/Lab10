import os
import sys
import time
from contextlib import contextmanager
from decimal import Decimal

import pg8000.dbapi


DB_NAME = os.getenv("APP_DATABASE", "hr_department")
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5433")
ADMIN_DB = os.getenv("POSTGRES_DB", "postgres")


def connect(database):
    last_error = None
    for _ in range(20):
        try:
            return pg8000.dbapi.connect(
                database=database,
                user=DB_USER,
                password=DB_PASSWORD,
                host=DB_HOST,
                port=int(DB_PORT),
            )
        except pg8000.dbapi.Error as error:
            last_error = error
            time.sleep(1)
    raise last_error


def quote_identifier(identifier):
    return '"' + identifier.replace('"', '""') + '"'


@contextmanager
def db_cursor(conn):
    cur = conn.cursor()
    try:
        yield cur
    finally:
        cur.close()


def create_database():
    with connect(ADMIN_DB) as conn:
        conn.autocommit = True
        with db_cursor(conn) as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
            exists = cur.fetchone()
            if not exists:
                cur.execute(f"CREATE DATABASE {quote_identifier(DB_NAME)}")


def setup_schema():
    schema_sql = """
    DROP TABLE IF EXISTS project_executions CASCADE;
    DROP TABLE IF EXISTS employees CASCADE;
    DROP TABLE IF EXISTS projects CASCADE;
    DROP TABLE IF EXISTS positions CASCADE;
    DROP TABLE IF EXISTS departments CASCADE;

    CREATE TABLE departments (
        department_id SERIAL PRIMARY KEY,
        department_name VARCHAR(80) NOT NULL UNIQUE,
        phone VARCHAR(17) NOT NULL UNIQUE,
        room_number INTEGER NOT NULL,
        CONSTRAINT chk_departments_phone_mask
            CHECK (phone ~ '^\\+380\\([0-9]{2}\\)[0-9]{3}-[0-9]{2}-[0-9]{2}$'),
        CONSTRAINT chk_departments_room_701_710
            CHECK (room_number BETWEEN 701 AND 710)
    );

    COMMENT ON CONSTRAINT chk_departments_room_701_710 ON departments
        IS 'Помилка: номер кімнати відділу має бути в діапазоні 701-710.';

    CREATE TABLE positions (
        position_id SERIAL PRIMARY KEY,
        position_name VARCHAR(50) NOT NULL UNIQUE,
        salary NUMERIC(10, 2) NOT NULL,
        bonus_percent NUMERIC(5, 2) NOT NULL DEFAULT 0,
        CONSTRAINT chk_positions_salary_positive CHECK (salary > 0),
        CONSTRAINT chk_positions_bonus_range CHECK (bonus_percent BETWEEN 0 AND 100)
    );

    CREATE TABLE employees (
        employee_id SERIAL PRIMARY KEY,
        last_name VARCHAR(50) NOT NULL,
        first_name VARCHAR(50) NOT NULL,
        middle_name VARCHAR(50),
        address VARCHAR(160) NOT NULL,
        phone VARCHAR(17) NOT NULL UNIQUE,
        education VARCHAR(20) NOT NULL,
        department_id INTEGER NOT NULL,
        position_id INTEGER NOT NULL,
        CONSTRAINT chk_employees_phone_mask
            CHECK (phone ~ '^\\+380\\([0-9]{2}\\)[0-9]{3}-[0-9]{2}-[0-9]{2}$'),
        CONSTRAINT chk_employees_education
            CHECK (education IN ('спеціальна', 'середня', 'вища')),
        CONSTRAINT fk_employees_department
            FOREIGN KEY (department_id)
            REFERENCES departments(department_id)
            ON UPDATE CASCADE
            ON DELETE RESTRICT,
        CONSTRAINT fk_employees_position
            FOREIGN KEY (position_id)
            REFERENCES positions(position_id)
            ON UPDATE CASCADE
            ON DELETE RESTRICT
    );

    CREATE TABLE projects (
        project_id SERIAL PRIMARY KEY,
        project_name VARCHAR(120) NOT NULL UNIQUE,
        deadline DATE NOT NULL,
        funding NUMERIC(14, 2) NOT NULL,
        CONSTRAINT chk_projects_funding_positive CHECK (funding > 0)
    );

    CREATE TABLE project_executions (
        execution_id SERIAL PRIMARY KEY,
        project_id INTEGER NOT NULL,
        department_id INTEGER NOT NULL,
        start_date DATE NOT NULL,
        CONSTRAINT fk_executions_project
            FOREIGN KEY (project_id)
            REFERENCES projects(project_id)
            ON UPDATE CASCADE
            ON DELETE CASCADE,
        CONSTRAINT fk_executions_department
            FOREIGN KEY (department_id)
            REFERENCES departments(department_id)
            ON UPDATE CASCADE
            ON DELETE RESTRICT,
        CONSTRAINT uq_project_department UNIQUE (project_id, department_id)
    );
    """
    with connect(DB_NAME) as conn:
        with db_cursor(conn) as cur:
            cur.execute(schema_sql)
        conn.commit()


def seed_data():
    departments = [
        ("програмування", "+380(44)501-10-01", 701),
        ("дизайну", "+380(44)501-10-02", 704),
        ("інформаційних технологій", "+380(44)501-10-03", 709),
    ]
    positions = [
        ("інженер", Decimal("2300.00"), Decimal("12.00")),
        ("редактор", Decimal("1850.00"), Decimal("8.00")),
        ("програміст", Decimal("3200.00"), Decimal("15.00")),
    ]
    employees = [
        ("Андрущенко", "Олег", "Іванович", "м. Київ, вул. Хрещатик, 12", "+380(67)111-20-01", "вища", 1, 3),
        ("Бондар", "Марія", "Петрівна", "м. Київ, вул. Січових Стрільців, 18", "+380(67)111-20-02", "середня", 2, 2),
        ("Василенко", "Ірина", "Олегівна", "м. Бровари, вул. Київська, 45", "+380(67)111-20-03", "вища", 1, 3),
        ("Гнатюк", "Дмитро", "Сергійович", "м. Київ, просп. Перемоги, 74", "+380(67)111-20-04", "спеціальна", 3, 1),
        ("Даниленко", "Світлана", "Андріївна", "м. Вишневе, вул. Європейська, 9", "+380(67)111-20-05", "вища", 2, 2),
        ("Єрмоленко", "Артем", "Вікторович", "м. Київ, вул. Антоновича, 63", "+380(67)111-20-06", "спеціальна", 1, 3),
        ("Жук", "Наталія", "Миколаївна", "м. Ірпінь, вул. Університетська, 2", "+380(67)111-20-07", "середня", 3, 1),
        ("Захарченко", "Павло", "Романович", "м. Київ, вул. Драгоманова, 11", "+380(67)111-20-08", "вища", 1, 1),
        ("Ільченко", "Катерина", "Юріївна", "м. Київ, вул. Липківського, 22", "+380(67)111-20-09", "вища", 2, 2),
        ("Коваль", "Максим", "Олександрович", "м. Київ, вул. Ревуцького, 31", "+380(67)111-20-10", "середня", 3, 1),
        ("Литвин", "Оксана", "Валеріївна", "м. Київ, вул. Гончара, 5", "+380(67)111-20-11", "спеціальна", 1, 3),
        ("Мельник", "Богдан", "Ігорович", "м. Біла Церква, вул. Ярослава Мудрого, 38", "+380(67)111-20-12", "вища", 1, 3),
        ("Назаренко", "Юлія", "Степанівна", "м. Київ, вул. Велика Васильківська, 88", "+380(67)111-20-13", "спеціальна", 2, 2),
        ("Онищук", "Роман", "Павлович", "м. Бориспіль, вул. Головатого, 17", "+380(67)111-20-14", "вища", 3, 1),
        ("Петренко", "Анна", "Михайлівна", "м. Київ, вул. Оболонська, 14", "+380(67)111-20-15", "середня", 2, 2),
        ("Сидоренко", "Тарас", "Васильович", "м. Київ, вул. Саксаганського, 40", "+380(67)111-20-16", "вища", 1, 3),
        ("Шевченко", "Вікторія", "Анатоліївна", "м. Київ, вул. Солом'янська, 6", "+380(67)111-20-17", "спеціальна", 3, 1),
    ]
    projects = [
        ("CRM для відділу продажів", "2026-09-30", Decimal("450000.00")),
        ("Редизайн корпоративного порталу", "2026-08-15", Decimal("180000.00")),
        ("Міграція серверів у хмару", "2026-10-20", Decimal("620000.00")),
        ("Мобільний застосунок HR", "2026-12-01", Decimal("520000.00")),
        ("Автоматизація документообігу", "2026-11-10", Decimal("390000.00")),
        ("Система резервного копіювання", "2026-07-25", Decimal("240000.00")),
        ("UI kit для внутрішніх сервісів", "2026-06-30", Decimal("150000.00")),
        ("Аналітична панель керівника", "2026-12-20", Decimal("410000.00")),
    ]
    executions = [
        (1, 1, "2026-02-01"),
        (2, 2, "2026-02-12"),
        (3, 3, "2026-03-01"),
        (4, 1, "2026-03-18"),
        (5, 3, "2026-04-05"),
        (6, 3, "2026-01-20"),
        (7, 2, "2026-04-15"),
        (8, 1, "2026-05-01"),
    ]

    with connect(DB_NAME) as conn:
        with db_cursor(conn) as cur:
            cur.executemany(
                """
                INSERT INTO departments (department_name, phone, room_number)
                VALUES (%s, %s, %s)
                """,
                departments,
            )
            cur.executemany(
                """
                INSERT INTO positions (position_name, salary, bonus_percent)
                VALUES (%s, %s, %s)
                """,
                positions,
            )
            cur.executemany(
                """
                INSERT INTO employees
                    (last_name, first_name, middle_name, address, phone, education, department_id, position_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                employees,
            )
            cur.executemany(
                """
                INSERT INTO projects (project_name, deadline, funding)
                VALUES (%s, %s, %s)
                """,
                projects,
            )
            cur.executemany(
                """
                INSERT INTO project_executions (project_id, department_id, start_date)
                VALUES (%s, %s, %s)
                """,
                executions,
            )
        conn.commit()


def print_title(title):
    line = "=" * len(title)
    print(f"\n{title}\n{line}")


def format_value(value):
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    return str(value)


def print_table(headers, rows):
    text_rows = [[format_value(value) for value in row] for row in rows]
    widths = [
        max(len(str(header)), *(len(row[index]) for row in text_rows))
        for index, header in enumerate(headers)
    ]
    header_line = " | ".join(str(header).ljust(widths[index]) for index, header in enumerate(headers))
    separator = "-+-".join("-" * width for width in widths)
    print(header_line)
    print(separator)
    for row in text_rows:
        print(" | ".join(row[index].ljust(widths[index]) for index in range(len(headers))))
    if not rows:
        print("(немає даних)")


def fetch_all(cur, query, params=None):
    cur.execute(query, params or ())
    headers = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    return headers, rows


def show_table_structure(cur, table_name):
    headers, rows = fetch_all(
        cur,
        """
        SELECT
            ordinal_position AS "#",
            column_name AS "поле",
            data_type AS "тип",
            COALESCE(character_maximum_length::TEXT, numeric_precision::TEXT, '') AS "розмір",
            is_nullable AS "null",
            COALESCE(column_default, '') AS "за замовченням"
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
        ORDER BY ordinal_position
        """,
        (table_name,),
    )
    print_table(headers, rows)


def show_table_constraints(cur, table_name):
    headers, rows = fetch_all(
        cur,
        """
        SELECT
            tc.constraint_name AS "обмеження",
            tc.constraint_type AS "тип",
            COALESCE(kcu.column_name, '') AS "поле"
        FROM information_schema.table_constraints tc
        LEFT JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
        WHERE tc.table_schema = 'public' AND tc.table_name = %s
        ORDER BY tc.constraint_type, tc.constraint_name, kcu.ordinal_position
        """,
        (table_name,),
    )
    print_table(headers, rows)


def show_table_data(cur, table_name):
    headers, rows = fetch_all(cur, f"SELECT * FROM {quote_identifier(table_name)} ORDER BY 1")
    print_table(headers, rows)


def show_all_tables():
    table_names = ["departments", "positions", "employees", "projects", "project_executions"]
    with connect(DB_NAME) as conn:
        with db_cursor(conn) as cur:
            for table_name in table_names:
                print_title(f"Таблиця: {table_name} - структура")
                show_table_structure(cur, table_name)
                print_title(f"Таблиця: {table_name} - обмеження та ключі")
                show_table_constraints(cur, table_name)
                print_title(f"Таблиця: {table_name} - дані")
                show_table_data(cur, table_name)


def show_queries(selected_department="програмування"):
    queries = [
        (
            "Робітники з окладом більшим за 2000 грн, прізвища за алфавітом",
            """
            SELECT
                e.employee_id AS "код",
                e.last_name AS "прізвище",
                e.first_name AS "ім'я",
                p.position_name AS "посада",
                p.salary AS "оклад"
            FROM employees e
            JOIN positions p ON p.position_id = e.position_id
            WHERE p.salary > 2000
            ORDER BY e.last_name
            """,
            None,
        ),
        (
            "Середня зарплатня в кожному відділі",
            """
            SELECT
                d.department_name AS "відділ",
                ROUND(AVG(p.salary), 2) AS "середня зарплатня"
            FROM departments d
            JOIN employees e ON e.department_id = d.department_id
            JOIN positions p ON p.position_id = e.position_id
            GROUP BY d.department_id, d.department_name
            ORDER BY d.department_name
            """,
            None,
        ),
        (
            f"Проекти, які виконуються у відділі: {selected_department}",
            """
            SELECT
                pr.project_id AS "номер проекту",
                pr.project_name AS "назва проекту",
                pr.deadline AS "термін виконання",
                pr.funding AS "фінансування",
                pe.start_date AS "дата початку"
            FROM projects pr
            JOIN project_executions pe ON pe.project_id = pr.project_id
            JOIN departments d ON d.department_id = pe.department_id
            WHERE d.department_name = %s
            ORDER BY pr.deadline
            """,
            (selected_department,),
        ),
        (
            "Кількість працівників у кожному відділі",
            """
            SELECT
                d.department_name AS "відділ",
                COUNT(e.employee_id) AS "кількість працівників"
            FROM departments d
            LEFT JOIN employees e ON e.department_id = d.department_id
            GROUP BY d.department_id, d.department_name
            ORDER BY d.department_name
            """,
            None,
        ),
        (
            "Розмір премії для кожного співробітника",
            """
            SELECT
                e.last_name AS "прізвище",
                e.first_name AS "ім'я",
                p.position_name AS "посада",
                p.salary AS "оклад",
                p.bonus_percent AS "премія, %",
                ROUND(p.salary * p.bonus_percent / 100, 2) AS "розмір премії"
            FROM employees e
            JOIN positions p ON p.position_id = e.position_id
            ORDER BY e.last_name
            """,
            None,
        ),
        (
            "Кількість працівників за освітою у кожному відділі",
            """
            SELECT
                d.department_name AS "відділ",
                COUNT(*) FILTER (WHERE e.education = 'спеціальна') AS "спеціальна",
                COUNT(*) FILTER (WHERE e.education = 'середня') AS "середня",
                COUNT(*) FILTER (WHERE e.education = 'вища') AS "вища"
            FROM departments d
            LEFT JOIN employees e ON e.department_id = d.department_id
            GROUP BY d.department_id, d.department_name
            ORDER BY d.department_name
            """,
            None,
        ),
    ]

    with connect(DB_NAME) as conn:
        with db_cursor(conn) as cur:
            for title, query, params in queries:
                print_title(title)
                headers, rows = fetch_all(cur, query, params)
                print_table(headers, rows)


def main():
    selected_department = sys.argv[1] if len(sys.argv) > 1 else "програмування"

    print_title("Створення бази даних")
    create_database()
    print(f"База даних `{DB_NAME}` готова.")

    print_title("Створення таблиць та заповнення даними")
    setup_schema()
    seed_data()
    print("Створено 5 таблиць, додано 17 працівників, 3 відділи, 3 посади, 8 проектів.")

    show_all_tables()
    show_queries(selected_department=selected_department)


if __name__ == "__main__":
    main()