-- 1. Працівники з окладом більшим за 2000 грн, прізвища за алфавітом
SELECT
    e.employee_id AS "код",
    e.last_name AS "прізвище",
    e.first_name AS "імя",
    p.position_name AS "посада",
    p.salary AS "оклад"
FROM employees e
JOIN positions p ON p.position_id = e.position_id
WHERE p.salary > 2000
ORDER BY e.last_name;

-- 2. Середня зарплатня в кожному відділі
SELECT
    d.department_name AS "відділ",
    ROUND(AVG(p.salary), 2) AS "середня зарплатня"
FROM departments d
JOIN employees e ON e.department_id = d.department_id
JOIN positions p ON p.position_id = e.position_id
GROUP BY d.department_id, d.department_name
ORDER BY d.department_name;

-- 3. Проекти, які виконуються в обраному відділі
SELECT
    pr.project_id AS "номер проекту",
    pr.project_name AS "назва проекту",
    pr.deadline AS "термін виконання",
    pr.funding AS "фінансування",
    pe.start_date AS "дата початку"
FROM projects pr
JOIN project_executions pe ON pe.project_id = pr.project_id
JOIN departments d ON d.department_id = pe.department_id
WHERE d.department_name = 'програмування'
ORDER BY pr.deadline;

-- 4. Кількість працівників у кожному відділі
SELECT
    d.department_name AS "відділ",
    COUNT(e.employee_id) AS "кількість працівників"
FROM departments d
LEFT JOIN employees e ON e.department_id = d.department_id
GROUP BY d.department_id, d.department_name
ORDER BY d.department_name;

-- 5. Розмір премії для кожного співробітника
SELECT
    e.last_name AS "прізвище",
    e.first_name AS "імя",
    p.position_name AS "посада",
    p.salary AS "оклад",
    p.bonus_percent AS "премія, %",
    ROUND(p.salary * p.bonus_percent / 100, 2) AS "розмір премії"
FROM employees e
JOIN positions p ON p.position_id = e.position_id
ORDER BY e.last_name;

-- 6. Кількість працівників за освітою у кожному відділі
SELECT
    d.department_name AS "відділ",
    COUNT(*) FILTER (WHERE e.education = 'спеціальна') AS "спеціальна",
    COUNT(*) FILTER (WHERE e.education = 'середня') AS "середня",
    COUNT(*) FILTER (WHERE e.education = 'вища') AS "вища"
FROM departments d
LEFT JOIN employees e ON e.department_id = d.department_id
GROUP BY d.department_id, d.department_name
ORDER BY d.department_name;