from pathlib import Path
import pytest

from mcp_server import sources


def _write_csv_bytes(tmp_path: Path, name: str, payload: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(payload)
    return path


def test_local_csv_non_utf8_cp1252_raises_value_error_with_guidance(tmp_path: Path):
    # Contains Windows-1252 smart quotes (0x93 / 0x94), which are invalid UTF-8 bytes.
    raw = (
        b"sku,name,category,stock,price_inr\n"
        b'SKU-1,\x93Classic Mug\x94,Drinkware,10,499\n'
    )
    csv_path = _write_csv_bytes(tmp_path, "cp1252_products.csv", raw)

    with pytest.raises(ValueError) as exc_info:
        sources.local(csv_path)

    message = str(exc_info.value)
    assert "UTF-8" in message
    assert "CSV UTF-8" in message
    assert isinstance(exc_info.value.__cause__, UnicodeDecodeError)


def test_local_csv_utf8_without_bom_imports_products(tmp_path: Path):
    content = (
        "sku,name,category,stock,price_inr\n"
        "SKU-10,Copper Bottle,Drinkware,5,799\n"
    )
    csv_path = _write_csv_bytes(tmp_path, "utf8_no_bom.csv", content.encode("utf-8"))

    products = sources.local(csv_path)

    assert "SKU-10" in products
    assert products["SKU-10"]["name"] == "Copper Bottle"
    assert products["SKU-10"]["stock"] == 5
    assert products["SKU-10"]["price_paise"] == 79900


def test_local_csv_utf8_with_bom_and_rupee_symbol_imports_products(tmp_path: Path):
    content = (
        "sku,name,category,stock,price_inr\n"
        'SKU-20,Handloom Shawl,Apparel,3,"\u20b91,299.50"\n'
    )
    csv_path = _write_csv_bytes(tmp_path, "utf8_bom.csv", content.encode("utf-8-sig"))

    products = sources.local(csv_path)

    assert "SKU-20" in products
    assert products["SKU-20"]["name"] == "Handloom Shawl"
    assert products["SKU-20"]["stock"] == 3
    assert products["SKU-20"]["price_paise"] == 129950