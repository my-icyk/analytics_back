from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_employee_service, require_permission
from app.api.schemas.hr import EmployeeDetails, EmployeeRead, Page, PurchaseLimitUpdate
from app.core.permisions import PermissionEnum
from app.repositories.base import LookupResponse
from app.services.employees.employee_service import EmployeeService

router = APIRouter()

EmployeeServiceDep = Annotated[EmployeeService, Depends(get_employee_service)]
can_read = [Depends(require_permission(PermissionEnum.HR_EMPLOYEE_READ))]
can_update = [Depends(require_permission(PermissionEnum.HR_EMPLOYEE_UPDATE))]


@router.get("", response_model=Page[EmployeeRead], dependencies=can_read)
def list_employees(
    service: EmployeeServiceDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
    search: Annotated[str | None, Query(max_length=255)] = None,
):
    items, total = service.get_page(limit=limit, offset=offset, search=search)
    return Page[EmployeeRead](
        items=[EmployeeRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/lookup", response_model=list[LookupResponse], dependencies=can_read)
def lookup_employees(
    service: EmployeeServiceDep,
    search: Annotated[str | None, Query(max_length=100)] = None,
):
    return service.lookup(search)


@router.get("/{employee_id}", response_model=EmployeeDetails, dependencies=can_read)
def get_employee(employee_id: int, service: EmployeeServiceDep):
    employee, stats = service.get_details_by_employee_id(employee_id)
    details = EmployeeDetails.model_validate(employee)
    details.stats = stats
    return details


@router.patch(
    "/{employee_id}/purchase-limit",
    response_model=EmployeeRead,
    dependencies=can_update,
)
def update_purchase_limit(
    employee_id: int,
    data: PurchaseLimitUpdate,
    service: EmployeeServiceDep,
):
    return service.update_purchase_limit(employee_id, data)
