from datetime import datetime, date, timezone
from decimal import Decimal
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(60), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    permissions_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    users = relationship("User", back_populates="role")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    department_code = Column(String(30), unique=True, nullable=False, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    location = Column(String(150), nullable=True)
    manager_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL", use_alter=True, name="fk_departments_manager_user"),
        nullable=True,
    )
    contact_email = Column(String(150), nullable=True)
    contact_phone = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    manager = relationship(
        "User", foreign_keys=[manager_user_id], post_update=True
    )
    users = relationship(
        "User",
        back_populates="department",
        foreign_keys="User.department_id",
    )
    current_assets = relationship(
        "Asset",
        back_populates="current_department",
        foreign_keys="Asset.current_department_id",
    )
    allocations = relationship("AssetAllocation", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role_id = Column(
        Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    department_id = Column(
        Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    phone = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    must_change_password = Column(Boolean, default=False, nullable=False)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    role = relationship("Role", back_populates="users")
    department = relationship(
        "Department", back_populates="users", foreign_keys=[department_id]
    )


class AssetCategory(Base):
    __tablename__ = "asset_categories"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    annual_depreciation_rate = Column(
        Numeric(5, 4), nullable=False
    )  # e.g., 0.2500 = 25%
    useful_life_years = Column(Integer, nullable=False, default=4)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "annual_depreciation_rate >= 0 AND annual_depreciation_rate <= 1",
            name="ck_category_dep_rate_range",
        ),
    )

    assets = relationship("Asset", back_populates="category")


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    category_id = Column(
        Integer,
        ForeignKey("asset_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    description = Column(Text, nullable=True)
    purchase_value = Column(Numeric(15, 2), nullable=False)
    purchase_date = Column(Date, nullable=False, default=date.today)
    purchase_year = Column(Integer, nullable=False, index=True)
    condition = Column(String(30), nullable=False, default="Good", index=True)
    status = Column(String(30), nullable=False, default="Available", index=True)
    current_department_id = Column(
        Integer,
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    serial_number = Column(String(100), nullable=True, index=True)
    manufacturer = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    location = Column(String(150), nullable=True)
    registered_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_archived = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("purchase_value >= 0", name="ck_asset_purchase_value_nonneg"),
        CheckConstraint(
            "condition IN ('Excellent', 'Good', 'Fair', 'Poor', 'Damaged')",
            name="ck_asset_condition",
        ),
        CheckConstraint(
            "status IN ('Available', 'Allocated', 'Under Maintenance', 'Retired', 'Disposed')",
            name="ck_asset_status",
        ),
        Index("ix_assets_cat_status", "category_id", "status"),
        Index("ix_assets_dept_status", "current_department_id", "status"),
    )

    category = relationship("AssetCategory", back_populates="assets")
    current_department = relationship(
        "Department",
        back_populates="current_assets",
        foreign_keys=[current_department_id],
    )
    registered_by = relationship("User", foreign_keys=[registered_by_id])
    allocations = relationship(
        "AssetAllocation",
        back_populates="asset",
        order_by="AssetAllocation.created_at.desc()",
    )
    transfers = relationship(
        "AssetTransfer",
        back_populates="asset",
        order_by="AssetTransfer.created_at.desc()",
    )
    depreciation_records = relationship(
        "DepreciationRecord",
        back_populates="asset",
        order_by="DepreciationRecord.reporting_year.desc()",
    )
    maintenance_records = relationship(
        "MaintenanceRecord",
        back_populates="asset",
        order_by="MaintenanceRecord.maintenance_date.desc()",
    )
    disposal_record = relationship(
        "DisposalRecord", back_populates="asset", uselist=False
    )


class AssetAllocation(Base):
    __tablename__ = "asset_allocations"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(
        Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    department_id = Column(
        Integer,
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    allocated_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    allocation_date = Column(Date, nullable=False, default=date.today)
    released_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    # Cross-DB unique guard (MySQL + SQLite): equals asset_id when active, NULL when released.
    active_asset_id = Column(Integer, unique=True, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    asset = relationship("Asset", back_populates="allocations")
    department = relationship("Department", back_populates="allocations")
    allocated_by = relationship("User", foreign_keys=[allocated_by_id])


class AssetTransfer(Base):
    __tablename__ = "asset_transfers"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(
        Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_department_id = Column(
        Integer,
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    to_department_id = Column(
        Integer,
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    transferred_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    transfer_date = Column(Date, nullable=False, default=date.today, index=True)
    status = Column(String(30), nullable=False, default="Completed", index=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status IN ('Completed', 'Requested', 'Approved', 'Rejected')",
            name="ck_transfer_status",
        ),
    )

    asset = relationship("Asset", back_populates="transfers")
    from_department = relationship("Department", foreign_keys=[from_department_id])
    to_department = relationship("Department", foreign_keys=[to_department_id])
    transferred_by = relationship("User", foreign_keys=[transferred_by_id])


class DepreciationRecord(Base):
    __tablename__ = "depreciation_records"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(
        Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reporting_year = Column(Integer, nullable=False, index=True)
    annual_rate = Column(Numeric(5, 4), nullable=False)
    years_elapsed = Column(Integer, nullable=False)
    annual_depreciation = Column(Numeric(15, 2), nullable=False)
    accumulated_depreciation = Column(Numeric(15, 2), nullable=False)
    book_value = Column(Numeric(15, 2), nullable=False)
    calculated_at = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "asset_id", "reporting_year", name="uq_depreciation_asset_year"
        ),
        CheckConstraint(
            "accumulated_depreciation >= 0", name="ck_dep_accum_nonneg"
        ),
        CheckConstraint("book_value >= 0", name="ck_dep_book_nonneg"),
    )

    asset = relationship("Asset", back_populates="depreciation_records")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(
        Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    maintenance_type = Column(String(80), nullable=False)
    description = Column(Text, nullable=False)
    maintenance_date = Column(Date, nullable=False, default=date.today, index=True)
    completion_date = Column(Date, nullable=True)
    cost = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    performed_by = Column(String(120), nullable=True)
    status = Column(String(30), nullable=False, default="Pending", index=True)
    recorded_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("cost >= 0", name="ck_maintenance_cost_nonneg"),
        CheckConstraint(
            "status IN ('Pending', 'In Progress', 'Completed', 'Cancelled')",
            name="ck_maintenance_status",
        ),
    )

    asset = relationship("Asset", back_populates="maintenance_records")
    recorded_by = relationship("User", foreign_keys=[recorded_by_id])


class DisposalRecord(Base):
    __tablename__ = "disposal_records"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(
        Integer, ForeignKey("assets.id", ondelete="RESTRICT"), unique=True, nullable=False, index=True
    )
    disposal_date = Column(Date, nullable=False, default=date.today, index=True)
    disposal_reason = Column(Text, nullable=False)
    disposal_method = Column(String(80), nullable=False)
    disposal_value = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    approved_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    recorded_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("disposal_value >= 0", name="ck_disposal_value_nonneg"),
    )

    asset = relationship("Asset", back_populates="disposal_record")
    approved_by = relationship("User", foreign_keys=[approved_by_id])
    recorded_by = relationship("User", foreign_keys=[recorded_by_id])


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    username = Column(String(60), nullable=True)
    action = Column(String(80), nullable=False, index=True)
    entity_type = Column(String(60), nullable=False, index=True)
    entity_id = Column(String(60), nullable=True, index=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(60), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    user = relationship("User", foreign_keys=[user_id])


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(80), unique=True, nullable=False, index=True)
    setting_value = Column(Text, nullable=True)
    description = Column(String(255), nullable=True)
    updated_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    updated_by = relationship("User", foreign_keys=[updated_by_id])
