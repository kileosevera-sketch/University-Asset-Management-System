from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.entities import Asset, DepreciationRecord

TWO_PLACES = Decimal("0.01")


def round_money(value: Decimal | float | int) -> Decimal:
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_straight_line_depreciation(
    purchase_value: Decimal | float,
    annual_rate: Decimal | float,
    purchase_year: int,
    reporting_year: Optional[int] = None,
) -> Dict:
    """
    Calculate annual straight-line depreciation strictly following:
      - Years Since Purchase = max(0, reporting_year - purchase_year)
      - No negative depreciation for years before purchase
      - Annual Depreciation = Purchase Value * Annual Rate (0 if reporting_year < purchase_year)
      - Accumulated Depreciation = min(Purchase Value, Purchase Value * Annual Rate * Years Since Purchase)
      - Book Value = Purchase Value - Accumulated Depreciation
    """
    if reporting_year is None:
        reporting_year = date.today().year

    pv = round_money(purchase_value)
    rate = Decimal(str(annual_rate))

    if reporting_year < purchase_year:
        years_elapsed = 0
        annual_dep = Decimal("0.00")
        accumulated_dep = Decimal("0.00")
        book_val = pv
    else:
        years_elapsed = reporting_year - purchase_year
        annual_dep = round_money(pv * rate)
        raw_accum = pv * rate * Decimal(years_elapsed)
        accumulated_dep = round_money(min(pv, raw_accum))
        book_val = round_money(max(Decimal("0.00"), pv - accumulated_dep))

    return {
        "reporting_year": reporting_year,
        "annual_rate": rate,
        "annual_rate_percent": float((rate * Decimal("100")).quantize(TWO_PLACES)),
        "years_elapsed": years_elapsed,
        "annual_depreciation": annual_dep,
        "accumulated_depreciation": accumulated_dep,
        "book_value": book_val,
        "is_fully_depreciated": accumulated_dep >= pv and pv > Decimal("0.00"),
    }


def calculate_asset_depreciation(
    asset: Asset, reporting_year: Optional[int] = None
) -> Dict:
    rate = asset.category.annual_depreciation_rate if asset.category else Decimal("0.00")
    return calculate_straight_line_depreciation(
        purchase_value=asset.purchase_value,
        annual_rate=rate,
        purchase_year=asset.purchase_year,
        reporting_year=reporting_year,
    )


def build_depreciation_schedule(asset: Asset, years_ahead: int = 5) -> List[Dict]:
    """Generate a multi-year depreciation schedule from purchase_year onward."""
    rate = asset.category.annual_depreciation_rate if asset.category else Decimal("0.00")
    if rate > 0:
        useful_years = int((Decimal("1") / rate).to_integral_value(rounding=ROUND_HALF_UP))
    else:
        useful_years = years_ahead
    end_year = max(asset.purchase_year + useful_years, date.today().year + 1)
    schedule = []
    for yr in range(asset.purchase_year, end_year + 1):
        schedule.append(
            calculate_straight_line_depreciation(
                purchase_value=asset.purchase_value,
                annual_rate=rate,
                purchase_year=asset.purchase_year,
                reporting_year=yr,
            )
        )
    return schedule


def snapshot_depreciation_records(
    db: Session, assets: List[Asset], reporting_year: int
) -> int:
    """Persist or update calculated depreciation snapshots in depreciation_records."""
    count = 0
    for asset in assets:
        calc = calculate_asset_depreciation(asset, reporting_year)
        existing = (
            db.query(DepreciationRecord)
            .filter(
                DepreciationRecord.asset_id == asset.id,
                DepreciationRecord.reporting_year == reporting_year,
            )
            .first()
        )
        if existing:
            existing.annual_rate = calc["annual_rate"]
            existing.years_elapsed = calc["years_elapsed"]
            existing.annual_depreciation = calc["annual_depreciation"]
            existing.accumulated_depreciation = calc["accumulated_depreciation"]
            existing.book_value = calc["book_value"]
        else:
            db.add(
                DepreciationRecord(
                    asset_id=asset.id,
                    reporting_year=reporting_year,
                    annual_rate=calc["annual_rate"],
                    years_elapsed=calc["years_elapsed"],
                    annual_depreciation=calc["annual_depreciation"],
                    accumulated_depreciation=calc["accumulated_depreciation"],
                    book_value=calc["book_value"],
                )
            )
        count += 1
    db.commit()
    return count
