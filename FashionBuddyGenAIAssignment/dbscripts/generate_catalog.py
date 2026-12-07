# scripts/generate_catalog.py

import csv
import random
from pathlib import Path

MATERIALS_BY_CATEGORY = {
    "dress": ["cotton", "linen", "silk", "polyester", "knit"],
    "shirt": ["cotton", "linen", "silk"],
    "blouse": ["silk", "cotton", "linen", "polyester"],
    "t-shirt": ["cotton"],
    "jacket": ["denim", "leather", "wool", "suede", "cotton"],
    "coat": ["wool"],
    "jeans": ["denim"],
    "skirt": ["cotton", "denim", "silk", "linen", "leather"],
    "shorts": ["denim", "cotton", "linen"],
    "trousers": ["cotton", "linen", "wool"],
    "sweater": ["wool", "knit", "cotton"],
    "hoodie": ["cotton", "knit"],
    "shoes": ["leather", "suede", "knit"],
}

COLORS = [
    "black", "white", "red", "blue", "green",
    "yellow", "pink", "purple", "orange",
    "brown", "beige", "grey", "navy",
    "olive", "cream"
]

STYLES = [
    "casual",
    "formal",
    "sporty",
    "vintage",
    "bohemian",
    "slim-fit",
    "oversized",
    "streetwear",
    "elegant"
]

BRANDS = [
    "Urbanline",
    "Maple & Co",
    "Northwind",
    "Verde",
    "Atelier Nine",
    "Kestrel",
    "Lumen",
    "Odeon"
]

BASE_PRICE = {
    "coat": 120,
    "jacket": 90,
    "dress": 60,
    "shoes": 80,
    "jeans": 55,
    "sweater": 50,
    "trousers": 45,
    "skirt": 40,
    "blouse": 38,
    "shirt": 35,
    "hoodie": 42,
    "shorts": 28,
    "t-shirt": 18
}

SUMMER_MATERIALS = {"cotton", "linen"}

PRODUCT_HEADERS = [
    "product_id",
    "name",
    "category",
    "brand",
    "description",
    "price",
    "image_url",
    "product_url"
]


def generate_price(category):
    base = BASE_PRICE[category]

    multiplier = random.uniform(0.85, 1.35)

    price = round(base * multiplier, 2)

    return price


def generate_description(color, material, style, category):
    description = (
        f"{color} {material} {style} {category} "
        f"for everyday wear."
    )

    if material in SUMMER_MATERIALS:
        description += (
            " Lightweight and breathable, perfect for summer."
        )

    return description


def generate_product_name(brand, color, material, style, category):
    return (
        f"{brand} "
        f"{color.title()} "
        f"{material.title()} "
        f"{style.title()} "
        f"{category.title()}"
    )


def create_product(product_number):
    category = random.choice(list(MATERIALS_BY_CATEGORY.keys()))
    material = random.choice(MATERIALS_BY_CATEGORY[category])

    color = random.choice(COLORS)
    style = random.choice(STYLES)
    brand = random.choice(BRANDS)

    product_id = f"P{product_number:05d}"

    name = generate_product_name(
        brand,
        color,
        material,
        style,
        category
    )

    description = generate_description(
        color,
        material,
        style,
        category
    )

    price = generate_price(category)

    image_url = (
        f"https://images.tasklance.com/{product_id}.jpg"
    )

    product_url = (
        f"https://shop.tasklance.com/p/{product_id}"
    )

    return {
        "product_id": product_id,
        "name": name,
        "category": category,
        "brand": brand,
        "description": description,
        "price": price,
        "image_url": image_url,
        "product_url": product_url
    }


def generate_catalog(num_products=1000):
    rows = []

    for i in range(1, num_products + 1):
        rows.append(create_product(i))

    return rows


def write_catalog(rows, output_file):
    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=PRODUCT_HEADERS
        )

        writer.writeheader()

        for row in rows:
            writer.writerow(row)


def main():
    num_products = 1000

    output_file = "data/product_catalog.csv"

    rows = generate_catalog(num_products)

    write_catalog(rows, output_file)

    print(
        f"Wrote {num_products} products "
        f"to {output_file}"
    )


if __name__ == "__main__":
    main()