from decimal import Decimal
from app.services.depreciation_service import calculate_straight_line_depreciation


def test_depreciation_before_purchase_year():
    result = calculate_straight_line_depreciation(Decimal("1000000"), Decimal("0.25"), 2024, 2023)
    assert result["annual_depreciation"] == Decimal("0.00")
    assert result["accumulated_depreciation"] == Decimal("0.00")
    assert result["book_value"] == Decimal("1000000.00")


def test_accumulated_depreciation_is_capped():
    result = calculate_straight_line_depreciation(Decimal("1000000"), Decimal("0.25"), 2020, 2026)
    assert result["accumulated_depreciation"] == Decimal("1000000.00")
    assert result["book_value"] == Decimal("0.00")


def test_midlife_depreciation():
    result = calculate_straight_line_depreciation(Decimal("45000000"), Decimal("0.20"), 2023, 2026)
    assert result["annual_depreciation"] == Decimal("9000000.00")
    assert result["accumulated_depreciation"] == Decimal("27000000.00")
    assert result["book_value"] == Decimal("18000000.00")
