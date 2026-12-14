def status_class(code):
    if not isinstance(code, int):
        return "other"

    first_digit = code // 100

    if 2 <= first_digit <= 5:
        return f"{first_digit}xx"

    return "other"


def count_by(records, key):
    counts = {}

    for record in records:
        value = record.get(key, "missing")
        counts[value] = counts.get(value, 0) + 1

    return counts