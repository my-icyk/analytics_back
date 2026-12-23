from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.api.schemas.hr import PurchaseLimitUpdate
from app.db.models.hr import Employee
from app.exceptions.exceptions import NotFoundError
from app.repositories.base import LookupResponse
from app.repositories.employees import CreditRepository, EmployeeRepository
from app.schemas.employee import EmployeeStats
from app.services.common import WriteService
from app.utils import month_end


class EmployeeService(WriteService):
    def __init__(
        self,
        session: Session,
        *,
        employee_repo: EmployeeRepository,
        credit_repo: CreditRepository,
    ):
        super().__init__(session)
        self._employees = employee_repo
        self._credits = credit_repo

    def get(self, employee_id: int) -> Employee:
        employee = self._employees.get_by_id(employee_id)
        if employee is None:
            raise NotFoundError(entity="Employee", field="id", value=str(employee_id))
        return employee

    def get_by_employee_ref(self, employee_ref: str) -> Employee:
        employee = self._employees.get_by_employee_ref(employee_ref)
        if employee is None:
            raise NotFoundError(
                entity="Employee", field="employee_ref", value=employee_ref
            )
        return employee

    def get_page(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
    ) -> tuple[list[Employee], int]:
        return self._employees.get_page(limit=limit, offset=offset, search=search)

    def update_purchase_limit(
        self,
        employee_id: int,
        data: PurchaseLimitUpdate,
    ) -> Employee:
        with self._write():
            if not self._employees.set_purchase_limit(employee_id, data.purchase_limit):
                raise NotFoundError(
                    entity="Employee", field="id", value=str(employee_id)
                )
        return self.get(employee_id)

    def get_debt(self, employee_id: int, month: date) -> tuple[date, Decimal]:
        self.get(employee_id)
        end = month_end(month)
        return end, self._credits.employee_debt(employee_id, end)

    def lookup(self, search: str | None = None) -> list[LookupResponse]:
        return [
            LookupResponse(value=e.id, label=self._label(e))
            for e in self._employees.search(search)
        ]

    @staticmethod
    def _label(employee: Employee) -> str:
        if employee.department_name:
            return f"{employee.name} ({employee.department_name})"
        return employee.name

    def get_details_by_employee_id(
        self, employee_id: int
    ) -> tuple[Employee, EmployeeStats | None]:
        employee = self.get(employee_id)
        return employee, self._employees.get_stats(employee.employee_ref)

    def get_details_by_employee_ref(
        self, employee_ref: str
    ) -> tuple[Employee, EmployeeStats | None]:
        employee = self.get_by_employee_ref(employee_ref)
        return employee, self._employees.get_stats(employee.employee_ref)
