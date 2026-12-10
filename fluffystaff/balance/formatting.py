def rubles(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " ₽"
