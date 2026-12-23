from decimal import Decimal

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from app.db.models.hr import Employee
from app.schemas.employee import EmployeeStats


class EmployeeRepository:
    def __init__(self, session: Session):
        self._session = session

    @staticmethod
    def _search_predicate(term: str):
        fields = (
            Employee.name,
            Employee.employee_ref,
            Employee.fiscal_code,
            Employee.department_name,
            Employee.user_name,
            Employee.user_principal_name,
        )
        return or_(
            *(
                field.collate("Latin1_General_100_CI_AI").contains(
                    term, autoescape=True
                )
                for field in fields
            )
        )

    def get_by_id(self, employee_id: int) -> Employee | None:
        return self._session.get(Employee, employee_id)

    def get_by_employee_ref(self, employee_ref: str) -> Employee | None:
        return self._session.scalar(
            select(Employee).where(Employee.employee_ref == employee_ref)
        )

    def get_stats(self, employee_ref: str) -> EmployeeStats | None:
        # Replace the table and column names with your real ones
        query = text("""
            select top 1
                current_debt,
                current_purchases,
                working_hours,
                remaining_vacation_days
            from Adaugari.dbo.DirectoryEmployees
            WHERE
                ref = :employee_ref
        """)
        row = (
            self._session.execute(query, {"employee_ref": employee_ref})
            .mappings()
            .first()
        )
        return EmployeeStats.model_validate(row) if row else None

    def get_page(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
    ) -> tuple[list[Employee], int]:
        predicates = []
        if search and (term := search.strip()):
            predicates.append(self._search_predicate(term))
        total = (
            self._session.scalar(
                select(func.count()).select_from(Employee).where(*predicates),
            )
            or 0
        )
        rows = self._session.scalars(
            select(Employee)
            .where(*predicates)
            .order_by(Employee.name, Employee.id)
            .offset(offset)
            .limit(limit),
        ).all()
        return list(rows), total

    def set_purchase_limit(self, employee_id: int, amount: Decimal) -> bool:
        employee = self._session.scalar(
            select(Employee)
            .where(Employee.id == employee_id)
            .with_hint(Employee, "WITH (UPDLOCK)", dialect_name="mssql")
            .execution_options(populate_existing=True),
        )
        if employee is None:
            return False
        # SQLAlchemy updates only this changed attribute. Avoid OUTPUT/RETURNING
        # rowcount assumptions, including with SQL Server pyodbc drivers.
        employee.purchase_limit = amount
        return True

    def search(self, search: str | None = None, limit: int = 10) -> list[Employee]:
        stmt = select(Employee)

        if search and (term := search.strip()):
            stmt = stmt.where(self._search_predicate(term))

        stmt = stmt.order_by(Employee.name, Employee.id).limit(limit)
        return list(self._session.scalars(stmt))
