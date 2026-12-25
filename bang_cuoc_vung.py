"""Tính cước theo vùng và khối lượng cho GHN: mỗi vùng một bảng ngưỡng, tra mức bằng bisect."""
from bisect import bisect_left

TABLES = {
    "nội thành": ([500, 1000, 2000, 5000], [22000, 27000, 33000, 45000, 60000]),
    "ngoại thành": ([500, 1000, 3000], [30000, 35000, 42000, 65000]),
    "liên tỉnh": ([500, 1000, 2000, 3000, 5000], [32000, 37000, 45000, 52000, 68000, 90000]),
}


def normalize(text):
    """Có sẵn. Bỏ khoảng trắng hai đầu, đổi sang chữ thường."""
    return text.strip().lower()


def table_error(limits, fees):
    """None nếu bảng hợp lệ; ngược lại trả lý do lỗi theo thứ tự nghiệp vụ."""
    if len(fees) != len(limits) + 1:
        return "số mức cước phải nhiều hơn số ngưỡng một"

    # Kiểm tra từng ngưỡng trước khi dùng bisect, vì bisect cần list tăng dần.
    previous = 0
    for limit in limits:
        if limit <= 0 or limit <= previous:
            return "ngưỡng phải dương và tăng dần"
        previous = limit

    return None


def _quote_with_cache(zone, weight, tables, checked_tables):
    normalized_zone = normalize(zone)
    if normalized_zone not in tables:
        return f"Vùng không hợp lệ: {normalized_zone}"

    if weight <= 0:
        return f"Khối lượng không hợp lệ: {weight}"

    if normalized_zone not in checked_tables:
        limits, fees = tables[normalized_zone]
        checked_tables[normalized_zone] = (limits, fees, table_error(limits, fees))

    limits, fees, error = checked_tables[normalized_zone]
    if error is not None:
        return f"Bảng cước lỗi ({normalized_zone}): {error}"

    # bisect_left giữ kiện đúng ngưỡng ở mức của chính ngưỡng đó.
    fee_index = bisect_left(limits, weight)
    return fees[fee_index]


def quote(zone, weight, tables):
    """Cước (đồng) của một kiện theo vùng và khối lượng (gam); dữ liệu sai trả chuỗi thông báo."""
    return _quote_with_cache(zone, weight, tables, {})


def quote_many(orders, tables):
    """Dòng cước của từng đơn và dòng tổng; bảng mỗi vùng chỉ được kiểm tra một lần."""
    lines = []
    total = 0
    checked_tables = {}

    for order_id, zone, weight in orders:
        normalized_zone = normalize(zone)
        result = _quote_with_cache(zone, weight, tables, checked_tables)

        if isinstance(result, str):
            lines.append(f"{order_id} | lỗi: {result}")
        else:
            lines.append(f"{order_id} | {normalized_zone} | {weight} g | {result}")
            total += result

    lines.append(f"Tổng cước: {total}")
    return lines


if __name__ == "__main__":
    orders = [("GH101", "Nội thành", 500), ("GH102", " ngoại thành ", 3000), ("GH103", "liên tỉnh", 3001),
              ("GH104", "LIÊN TỈNH", 120), ("GH105", "hải đảo", 800), ("GH106", "nội thành", 0)]
    for line in quote_many(orders, TABLES):
        print(line)
    broken = {"nội thành": ([500, 500, 2000], [22000, 27000, 33000, 45000])}
    print(quote("nội thành", 700, broken))
    print(quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])}))
