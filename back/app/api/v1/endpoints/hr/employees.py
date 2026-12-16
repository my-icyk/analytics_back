from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_employee_service
from app.api.schemas.hr import EmployeeRead, Page
from app.repositories.base import LookupResponse
from app.services.employees.employee_service import EmployeeService

router = APIRouter()


@router.get("", response_model=Page[EmployeeRead])
def list_employees(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0, le=2147483647),
    search: str | None = Query(None, max_length=255),
    service: EmployeeService = Depends(get_employee_service),
):
    items, total = service.get_page(limit=limit, offset=offset, search=search)
    return Page[EmployeeRead](
        items=[EmployeeRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/lookup", response_model=list[LookupResponse])
def lookup_employees(
    service: Annotated[EmployeeService, Depends(get_employee_service)],
    search: Annotated[str | None, Query(max_length=100)] = None,
):
    return service.lookup(search)


@router.get("/{employee_id}", response_model=EmployeeRead)
def get_employee(
    employee_id: int,
    service: EmployeeService = Depends(get_employee_service),
):
    return service.get(employee_id)
