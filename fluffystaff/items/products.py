import json
from pathlib import Path
from random import Random

from fluffystaff.config import PROJECT_ROOT

PRODUCTS_FILE = PROJECT_ROOT / "demo_products.json"
VARIANTS_FILE = PROJECT_ROOT / "demo_variants.json"
PRODUCTS_PER_DISTRICT = 8


def load_demo_products(path: Path) -> dict[str, str]:
    products = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(products, dict) or len(products) < PRODUCTS_PER_DISTRICT:
        raise ValueError(f"{path.name}: нужен объект с названиями хотя бы восьми демотоваров.")
    if any(not isinstance(title, str) or not title.strip() for title in products.values()):
        raise ValueError(f"{path.name}: название каждого демотовара должно быть непустым текстом.")
    return products


DEMO_PRODUCTS = load_demo_products(PRODUCTS_FILE)


def parse_variants(variants: dict[str, int]) -> dict[int, int]:
    if not isinstance(variants, dict) or not 1 <= len(variants) <= 12:
        raise ValueError(f"{VARIANTS_FILE.name}: укажите от 1 до 12 вариантов.")
    if any(
        not quantity.isascii() or not quantity.isdecimal() or not 1 <= int(quantity) <= 999
        or type(price) is not int or not 1 <= price <= 999_999_999
        for quantity, price in variants.items()
    ):
        raise ValueError(f"{VARIANTS_FILE.name}: укажите целые количества и цены в рублях.")
    return {int(quantity): price for quantity, price in variants.items()}


variant_config = json.loads(VARIANTS_FILE.read_text(encoding="utf-8-sig"))
DEFAULT_VARIANTS = parse_variants(variant_config["default"])
PRODUCT_VARIANTS = {
    product_id: parse_variants(variants)
    for product_id, variants in variant_config.get("products", {}).items()
}


def product_variants(product_id: str) -> dict[int, int]:
    return PRODUCT_VARIANTS.get(product_id, DEFAULT_VARIANTS)


def district_products(city_id: str, district_id: str) -> list[str]:
    return Random(f"{city_id}:{district_id}").sample(tuple(DEMO_PRODUCTS), k=PRODUCTS_PER_DISTRICT)
