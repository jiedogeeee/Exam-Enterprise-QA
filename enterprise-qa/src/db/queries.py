from __future__ import annotations

EMPLOYEE_BY_ID = """
SELECT employee_id, name, department, level, hire_date, manager_id, email, status
FROM employees
WHERE employee_id = ?
"""

EMPLOYEE_BY_NAME = """
SELECT employee_id, name, department, level, hire_date, manager_id, email, status
FROM employees
WHERE name = ?
"""

EMPLOYEE_DEPARTMENT = """
SELECT employee_id, name, department
FROM employees
WHERE employee_id = ?
"""

EMPLOYEE_MANAGER = """
SELECT e.employee_id, e.name, m.employee_id AS manager_id, m.name AS manager_name
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.employee_id
WHERE e.employee_id = ?
"""

EMPLOYEE_EMAIL = """
SELECT employee_id, name, email
FROM employees
WHERE employee_id = ?
"""

EMPLOYEE_LEVEL = """
SELECT employee_id, name, level
FROM employees
WHERE employee_id = ?
"""

ACTIVE_EMPLOYEE_COUNT_BY_DEPARTMENT = """
SELECT department, COUNT(*) AS employee_count
FROM employees
WHERE department = ? AND status = 'active'
GROUP BY department
"""

EMPLOYEE_LATE_COUNT_BY_RANGE = """
SELECT employee_id, COUNT(*) AS late_count
FROM attendance
WHERE employee_id = ? AND status = 'late' AND date BETWEEN ? AND ?
GROUP BY employee_id
"""

EMPLOYEE_NAMES = """
SELECT name
FROM employees
"""

DEPARTMENTS = """
SELECT DISTINCT department
FROM employees
WHERE department IS NOT NULL
"""

PROJECT_NAMES = """
SELECT name
FROM projects
"""

LIST_PROJECTS_BY_EMPLOYEE = """
SELECT p.project_id, p.name, p.status, pm.role
FROM project_members pm
JOIN projects p ON pm.project_id = p.project_id
WHERE pm.employee_id = ?
ORDER BY p.project_id
"""

PERFORMANCE_BY_EMPLOYEE = """
SELECT employee_id, year, quarter, kpi_score, grade
FROM performance_reviews
WHERE employee_id = ?
ORDER BY year, quarter
"""

LIST_PROJECTS = """
SELECT project_id, name, status, start_date, end_date
FROM projects
ORDER BY project_id
"""
