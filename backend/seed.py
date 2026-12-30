import os
from datetime import date
from decimal import Decimal

from dotenv import load_dotenv

load_dotenv()

from app.database import Base, engine, SessionLocal
from app.core.security import hash_password
from app.models.entities import (
    Asset,
    AssetCategory,
    Department,
    Role,
    SystemSetting,
    User,
)


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        role_names = {
            "Super Administrator": "Full system access",
            "Asset Manager": "Asset and operational management",
            "Department Manager": "Department-scoped asset access",
            "Viewer": "Read-only access",
        }
        roles = {}
        for name, description in role_names.items():
            role = db.query(Role).filter(Role.name == name).first()
            if not role:
                role = Role(name=name, description=description)
                db.add(role)
                db.flush()
            roles[name] = role

        categories = {
            "ICT": ("ICT Equipment", Decimal("0.2500"), 4),
            "FURN": ("Furniture", Decimal("0.1000"), 10),
            "VEH": ("Vehicles", Decimal("0.2000"), 5),
        }
        for code, (name, rate, life) in categories.items():
            if not db.query(AssetCategory).filter(AssetCategory.code == code).first():
                db.add(AssetCategory(code=code, name=name, annual_depreciation_rate=rate, useful_life_years=life))

        db.flush()

        admin_email = os.getenv("INITIAL_ADMIN_EMAIL", "admin@university.edu")
        admin = db.query(User).filter((User.username == "admin") | (User.email == admin_email)).first()
        if not admin:
            admin_password = os.getenv("INITIAL_ADMIN_PASSWORD", "ChangeMe@2026!")
            admin = User(
                username=os.getenv("INITIAL_ADMIN_USERNAME", "admin"),
                email=admin_email,
                full_name=os.getenv("INITIAL_ADMIN_FULL_NAME", "System Administrator"),
                password_hash=hash_password(admin_password),
                role_id=roles["Super Administrator"].id,
                is_active=True,
                must_change_password=True,
            )
            db.add(admin)
            db.flush()

        for code, name, location in (
            ("ICT", "ICT Department", "Administration Block"),
            ("FIN", "Finance Department", "Central Administration"),
            ("LIB", "University Library", "Library Complex"),
        ):
            if not db.query(Department).filter(Department.department_code == code).first():
                db.add(Department(department_code=code, name=name, location=location))

        db.flush()

        ict = db.query(AssetCategory).filter(AssetCategory.code == "ICT").first()
        furn = db.query(AssetCategory).filter(AssetCategory.code == "FURN").first()
        veh = db.query(AssetCategory).filter(AssetCategory.code == "VEH").first()
        ict_dept = db.query(Department).filter(Department.department_code == "ICT").first()

        demo_assets = (
            ("ICT-001", "Dell Latitude 5440", ict, Decimal("1800000.00"), date(2024, 3, 15), 2024, "Good"),
            ("FURN-001", "Executive Office Desk", furn, Decimal("250000.00"), date(2022, 8, 10), 2022, "Excellent"),
            ("VEH-001", "Toyota Hiace 14-Seater", veh, Decimal("45000000.00"), date(2023, 1, 20), 2023, "Good"),
        )
        if os.getenv("SEED_DEMO_DATA", "true").lower() in ("true", "1", "yes"):
            for asset_id, name, category, value, purchase_date, year, condition in demo_assets:
                if not db.query(Asset).filter(Asset.asset_id == asset_id).first():
                    db.add(Asset(
                        asset_id=asset_id,
                        name=name,
                        category_id=category.id,
                        purchase_value=value,
                        purchase_date=purchase_date,
                        purchase_year=year,
                        condition=condition,
                        status="Allocated" if asset_id == "ICT-001" else "Available",
                        current_department_id=ict_dept.id if asset_id == "ICT-001" else None,
                        registered_by_id=admin.id,
                    ))

        defaults = (
            ("institution_name", "University Asset Management System", "Institution display name"),
            ("default_currency", os.getenv("DEFAULT_CURRENCY", "UGX"), "Default report currency"),
            ("reporting_year", str(date.today().year), "Default depreciation reporting year"),
        )
        for key, value, description in defaults:
            if not db.query(SystemSetting).filter(SystemSetting.setting_key == key).first():
                db.add(SystemSetting(setting_key=key, setting_value=value, description=description, updated_by_id=admin.id))

        db.commit()
        print("Database initialization complete.")
        print("Initial administrator:", os.getenv("INITIAL_ADMIN_USERNAME", "admin"))
    finally:
        db.close()


if __name__ == "__main__":
    seed()
