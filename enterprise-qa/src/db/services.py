from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..models import Citation
from .client import SQLiteClient
from . import queries


@dataclass(slots=True)
class LookupResult:
    found: bool
    row: dict[str, Any] | None


class DBService:
    def __init__(self, client: SQLiteClient) -> None:
        self.client = client

    def employee_names(self) -> list[str]:
        return [row["name"] for row in self.client.fetch_all(queries.EMPLOYEE_NAMES)]

    def departments(self) -> list[str]:
        return [row["department"] for row in self.client.fetch_all(queries.DEPARTMENTS)]

    def project_names(self) -> list[str]:
        return [row["name"] for row in self.client.fetch_all(queries.PROJECT_NAMES)]

    def lookup_employee(self, identifier: str) -> LookupResult:
        sql = queries.EMPLOYEE_BY_ID if identifier.upper().startswith("EMP-") else queries.EMPLOYEE_BY_NAME
        row = self.client.fetch_one(sql, (identifier,))
        return LookupResult(found=row is not None, row=dict(row) if row else None)

    def get_employee_department(self, identifier: str) -> tuple[dict[str, Any] | None, Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return None, None
        return lookup.row, Citation("db", "employees", f"employee_id={lookup.row['employee_id']}", "department")

    def get_employee_manager(self, identifier: str) -> tuple[dict[str, Any] | None, Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return None, None
        row = self.client.fetch_one(queries.EMPLOYEE_MANAGER, (lookup.row["employee_id"],))
        if row is None:
            return None, None
        data = dict(row)
        return data, Citation("db", "employees", f"employee_id={data['employee_id']}", "manager")

    def get_employee_email(self, identifier: str) -> tuple[dict[str, Any] | None, Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return None, None
        row = self.client.fetch_one(queries.EMPLOYEE_EMAIL, (lookup.row["employee_id"],))
        if row is None:
            return None, None
        data = dict(row)
        return data, Citation("db", "employees", f"employee_id={data['employee_id']}", "email")

    def get_employee_level(self, identifier: str) -> tuple[dict[str, Any] | None, Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return None, None
        row = self.client.fetch_one(queries.EMPLOYEE_LEVEL, (lookup.row["employee_id"],))
        if row is None:
            return None, None
        data = dict(row)
        return data, Citation("db", "employees", f"employee_id={data['employee_id']}", "level")

    def count_active_employees_by_department(self, department: str) -> tuple[dict[str, Any] | None, Citation]:
        row = self.client.fetch_one(queries.ACTIVE_EMPLOYEE_COUNT_BY_DEPARTMENT, (department,))
        data = dict(row) if row else {"department": department, "employee_count": 0}
        return data, Citation("db", "employees", f"department={department}", "active count")

    def count_employee_lates(self, identifier: str, start_date: str, end_date: str) -> tuple[dict[str, Any] | None, Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return None, None
        row = self.client.fetch_one(
            queries.EMPLOYEE_LATE_COUNT_BY_RANGE,
            (lookup.row["employee_id"], start_date, end_date),
        )
        data = {
            "employee_id": lookup.row["employee_id"],
            "name": lookup.row["name"],
            "late_count": int(row["late_count"]) if row else 0,
            "start_date": start_date,
            "end_date": end_date,
        }
        citation = Citation("db", "attendance", f"employee_id={lookup.row['employee_id']};date={start_date}..{end_date}", "late count")
        return data, citation

    def list_projects_by_employee(self, identifier: str) -> tuple[list[dict[str, Any]], Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return [], None
        rows = self.client.fetch_all(queries.LIST_PROJECTS_BY_EMPLOYEE, (lookup.row["employee_id"],))
        return [dict(row) for row in rows], Citation("db", "project_members+projects", f"employee_id={lookup.row['employee_id']}", "project list")

    def get_performance_reviews(self, identifier: str) -> tuple[list[dict[str, Any]], Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return [], None
        rows = self.client.fetch_all(queries.PERFORMANCE_BY_EMPLOYEE, (lookup.row["employee_id"],))
        return [dict(row) for row in rows], Citation("db", "performance_reviews", f"employee_id={lookup.row['employee_id']}", "performance")

    def get_employee_performance_by_year(self, identifier: str, year: int | None = None) -> tuple[dict[str, Any] | None, Citation | None]:
        lookup = self.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return None, None

        rows = self.client.fetch_all(queries.PERFORMANCE_BY_EMPLOYEE, (lookup.row["employee_id"],))
        reviews = [dict(row) for row in rows]
        if year is not None:
            reviews = [review for review in reviews if int(review["year"]) == year]

        if not reviews:
            return {
                "employee_id": lookup.row["employee_id"],
                "name": lookup.row["name"],
                "year": year,
                "reviews": [],
                "average_kpi": None,
            }, Citation("db", "performance_reviews", f"employee_id={lookup.row['employee_id']};year={year if year is not None else 'all'}", "performance")

        selected_year = year if year is not None else int(reviews[-1]["year"])
        if year is None:
            reviews = [review for review in reviews if int(review["year"]) == selected_year]

        average_kpi = round(sum(float(review["kpi_score"]) for review in reviews) / len(reviews), 2)
        return {
            "employee_id": lookup.row["employee_id"],
            "name": lookup.row["name"],
            "year": selected_year,
            "reviews": reviews,
            "average_kpi": average_kpi,
        }, Citation("db", "performance_reviews", f"employee_id={lookup.row['employee_id']};year={selected_year}", "performance")

    def list_all_projects(self) -> tuple[list[dict[str, Any]], Citation]:
        rows = self.client.fetch_all(queries.LIST_PROJECTS)
        return [dict(row) for row in rows], Citation("db", "projects", "all", "status snapshot")
