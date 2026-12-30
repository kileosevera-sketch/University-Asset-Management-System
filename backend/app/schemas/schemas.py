from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Generic / Pagination
# ---------------------------------------------------------------------------
class MessageResponse(BaseModel):
    message: str


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------------------------------------------------------------------------
# Roles & Users & Auth
# ---------------------------------------------------------------------------
class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    permissions_json: Optional[str] = None
    created_at: datetime


class DepartmentBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    department_code: str
    name: str


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    email: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    full_name: str
    role_id: int
    role: Optional[RoleOut] = None
    department_id: Optional[int] = None
    department: Optional[DepartmentBrief] = None
    phone: Optional[str] = None
    is_active: bool
    must_change_password: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    role_id: int
    department_id: Optional[int] = None
    phone: Optional[str] = Field(default=None, max_length=50)
    is_active: bool = True

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        return v.strip().lower()


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role_id: Optional[int] = None
    department_id: Optional[int] = None
    phone: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None


class ProfileUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=50)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: Optional[str] = None
    annual_depreciation_rate: Decimal
    useful_life_years: int
    created_at: datetime


class CategoryCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    annual_depreciation_rate: Decimal = Field(..., ge=0, le=1)
    useful_life_years: int = Field(default=5, ge=1, le=100)


# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------
class DepartmentBase(BaseModel):
    department_code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = None
    location: Optional[str] = Field(default=None, max_length=150)
    manager_user_id: Optional[int] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = Field(default=None, max_length=50)

    @field_validator("department_code")
    @classmethod
    def clean_code(cls, v: str) -> str:
        return v.strip().upper()


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    department_code: Optional[str] = Field(default=None, min_length=2, max_length=30)
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = None
    location: Optional[str] = Field(default=None, max_length=150)
    manager_user_id: Optional[int] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = Field(default=None, max_length=50)

    @field_validator("department_code")
    @classmethod
    def clean_code(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().upper() if v is not None else None


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    department_code: str
    name: str
    description: Optional[str] = None
    location: Optional[str] = None
    manager_user_id: Optional[int] = None
    manager: Optional[UserBrief] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    asset_count: int = 0
    total_purchase_value: Decimal = Decimal("0.00")
    total_accumulated_depreciation: Decimal = Decimal("0.00")
    total_book_value: Decimal = Decimal("0.00")
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------
VALID_CONDITIONS = {"Excellent", "Good", "Fair", "Poor", "Damaged"}
VALID_STATUSES = {
    "Available",
    "Allocated",
    "Under Maintenance",
    "Retired",
    "Disposed",
}


class AssetCreate(BaseModel):
    asset_id: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=150)
    category_id: int
    description: Optional[str] = None
    purchase_value: Decimal = Field(..., gt=0)
    purchase_date: date
    purchase_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    condition: str = Field(default="Good")
    department_id: Optional[int] = None
    serial_number: Optional[str] = Field(default=None, max_length=100)
    manufacturer: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    location: Optional[str] = Field(default=None, max_length=150)

    @field_validator("asset_id")
    @classmethod
    def clean_asset_id(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("condition")
    @classmethod
    def check_condition(cls, v: str) -> str:
        if v not in VALID_CONDITIONS:
            raise ValueError(f"Condition must be one of {sorted(VALID_CONDITIONS)}")
        return v


class AssetUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    category_id: Optional[int] = None
    description: Optional[str] = None
    purchase_value: Optional[Decimal] = Field(default=None, gt=0)
    purchase_date: Optional[date] = None
    purchase_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    condition: Optional[str] = None
    status: Optional[str] = None
    serial_number: Optional[str] = Field(default=None, max_length=100)
    manufacturer: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    location: Optional[str] = Field(default=None, max_length=150)
    is_archived: Optional[bool] = None

    @field_validator("condition")
    @classmethod
    def check_condition(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_CONDITIONS:
            raise ValueError(f"Condition must be one of {sorted(VALID_CONDITIONS)}")
        return v

    @field_validator("status")
    @classmethod
    def check_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {sorted(VALID_STATUSES)}")
        return v


class DepreciationSummaryOut(BaseModel):
    reporting_year: int
    annual_rate: Decimal
    annual_rate_percent: float
    years_elapsed: int
    annual_depreciation: Decimal
    accumulated_depreciation: Decimal
    book_value: Decimal
    is_fully_depreciated: bool


class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: str
    name: str
    category_id: int
    category: Optional[CategoryOut] = None
    description: Optional[str] = None
    purchase_value: Decimal
    purchase_date: date
    purchase_year: int
    condition: str
    status: str
    current_department_id: Optional[int] = None
    current_department: Optional[DepartmentBrief] = None
    serial_number: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    location: Optional[str] = None
    registered_by_id: Optional[int] = None
    registered_by: Optional[UserBrief] = None
    is_archived: bool
    depreciation: Optional[DepreciationSummaryOut] = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Allocations & Transfers
# ---------------------------------------------------------------------------
class AllocationCreate(BaseModel):
    asset_id: int
    department_id: int
    allocation_date: Optional[date] = None
    notes: Optional[str] = None


class AllocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: int
    asset_code: Optional[str] = None
    asset_name: Optional[str] = None
    category_name: Optional[str] = None
    department_id: int
    department: Optional[DepartmentBrief] = None
    allocated_by: Optional[UserBrief] = None
    allocation_date: date
    released_date: Optional[date] = None
    is_active: bool
    notes: Optional[str] = None
    created_at: datetime


class TransferCreate(BaseModel):
    asset_id: int
    to_department_id: int
    transfer_date: Optional[date] = None
    notes: Optional[str] = None
    status: Optional[str] = "Completed"


class TransferStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        allowed = {"Approved", "Rejected", "Completed"}
        if v not in allowed:
            raise ValueError(f"Status must be one of {sorted(allowed)}")
        return v


class TransferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: int
    asset_code: Optional[str] = None
    asset_name: Optional[str] = None
    from_department_id: Optional[int] = None
    from_department: Optional[DepartmentBrief] = None
    to_department_id: int
    to_department: Optional[DepartmentBrief] = None
    transferred_by: Optional[UserBrief] = None
    transfer_date: date
    status: str
    notes: Optional[str] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Depreciation
# ---------------------------------------------------------------------------
class DepreciationRowOut(BaseModel):
    asset_db_id: int
    asset_id: str
    asset_name: str
    category_id: int
    category_name: str
    department_id: Optional[int] = None
    department_name: str
    purchase_year: int
    purchase_value: Decimal
    reporting_year: int
    annual_rate: Decimal
    annual_rate_percent: float
    years_elapsed: int
    annual_depreciation: Decimal
    accumulated_depreciation: Decimal
    book_value: Decimal
    is_fully_depreciated: bool
    status: str


class DepreciationReportOut(BaseModel):
    reporting_year: int
    total_assets: int
    total_purchase_value: Decimal
    total_annual_depreciation: Decimal
    total_accumulated_depreciation: Decimal
    total_book_value: Decimal
    rows: List[DepreciationRowOut]
    by_category: List[Dict[str, Any]]
    by_department: List[Dict[str, Any]]


# ---------------------------------------------------------------------------
# Maintenance
# ---------------------------------------------------------------------------
VALID_MAINTENANCE_STATUSES = {"Pending", "In Progress", "Completed", "Cancelled"}


class MaintenanceCreate(BaseModel):
    asset_id: int
    maintenance_type: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=3)
    maintenance_date: Optional[date] = None
    completion_date: Optional[date] = None
    cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    performed_by: Optional[str] = Field(default=None, max_length=120)
    status: str = Field(default="Pending")
    notes: Optional[str] = None

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        if v not in VALID_MAINTENANCE_STATUSES:
            raise ValueError(
                f"Status must be one of {sorted(VALID_MAINTENANCE_STATUSES)}"
            )
        return v


class MaintenanceUpdate(BaseModel):
    maintenance_type: Optional[str] = Field(default=None, min_length=2, max_length=80)
    description: Optional[str] = None
    maintenance_date: Optional[date] = None
    completion_date: Optional[date] = None
    cost: Optional[Decimal] = Field(default=None, ge=0)
    performed_by: Optional[str] = Field(default=None, max_length=120)
    status: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("status")
    @classmethod
    def check_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_MAINTENANCE_STATUSES:
            raise ValueError(
                f"Status must be one of {sorted(VALID_MAINTENANCE_STATUSES)}"
            )
        return v


class MaintenanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: int
    asset_code: Optional[str] = None
    asset_name: Optional[str] = None
    department_name: Optional[str] = None
    maintenance_type: str
    description: str
    maintenance_date: date
    completion_date: Optional[date] = None
    cost: Decimal
    performed_by: Optional[str] = None
    status: str
    recorded_by: Optional[UserBrief] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Disposal
# ---------------------------------------------------------------------------
class DisposalCreate(BaseModel):
    asset_id: int
    disposal_date: Optional[date] = None
    disposal_reason: str = Field(..., min_length=3)
    disposal_method: str = Field(..., min_length=2, max_length=80)
    disposal_value: Decimal = Field(default=Decimal("0.00"), ge=0)
    notes: Optional[str] = None


class DisposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: int
    asset_code: Optional[str] = None
    asset_name: Optional[str] = None
    category_name: Optional[str] = None
    purchase_value: Optional[Decimal] = None
    disposal_date: date
    disposal_reason: str
    disposal_method: str
    disposal_value: Decimal
    approved_by: Optional[UserBrief] = None
    recorded_by: Optional[UserBrief] = None
    notes: Optional[str] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Audit Logs & Settings
# ---------------------------------------------------------------------------
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime


class SystemSettingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    setting_key: str
    setting_value: Optional[str] = None
    description: Optional[str] = None
    updated_at: datetime


class SystemSettingUpdate(BaseModel):
    setting_value: str
    description: Optional[str] = None


class AssetDetailOut(AssetOut):
    allocations: List[AllocationOut] = []
    transfers: List[TransferOut] = []
    maintenance_records: List[MaintenanceOut] = []
    disposal_record: Optional[DisposalOut] = None
    depreciation_schedule: List[DepreciationSummaryOut] = []
