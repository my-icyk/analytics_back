from decimal import Decimal

from pydantic import BaseModel


class EmployeeStats(BaseModel):
    current_debt: Decimal | None
    current_purchases: Decimal | None
    working_hours: Decimal | None
    remaining_vacation_days: Decimal | None
