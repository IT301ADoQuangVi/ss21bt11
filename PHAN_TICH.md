# Phân tích và thiết kế: cước theo vùng và khối lượng GHN

## 1. Phân tích Input / Output

| Hàm | Đầu vào | Đầu ra khi hợp lệ | Đầu ra khi gặp bẫy |
|---|---|---|---|
| `table_error(limits, fees)` | `limits`: list số nguyên gam; `fees`: list số nguyên tiền | `None` khi `len(fees) == len(limits) + 1`, mọi ngưỡng dương và tăng ngặt | Sai số mức cước: `số mức cước phải nhiều hơn số ngưỡng một`; ngưỡng bằng 0/âm/trùng/giảm: `ngưỡng phải dương và tăng dần`. Kiểm tra số mức cước trước, kiểm tra ngưỡng sau. |
| `quote(zone, weight, tables)` | `zone`: chuỗi tên vùng; `weight`: số nguyên gam; `tables`: dict tên vùng → tuple `(limits, fees)` | Số nguyên là cước của một kiện | Vùng lạ: `Vùng không hợp lệ: <vùng đã normalize>`; khối lượng không dương: `Khối lượng không hợp lệ: <gam>`; bảng sai: `Bảng cước lỗi (<vùng>): <lý do từ table_error>`. Thứ tự kiểm tra là vùng, khối lượng, bảng. |
| `quote_many(orders, tables)` | `orders`: list tuple `(mã đơn: str, vùng: str, gam: int)`; `tables`: dict bảng cước | List chuỗi, mỗi đơn một dòng và dòng tổng cuối cùng | Đơn lỗi có dạng `<mã> | lỗi: <thông báo của quote>` và không cộng vào tổng. List rỗng trả đúng `["Tổng cước: 0"]`. Không thay đổi `tables`. |

## 2. Chọn `bisect_left` hay `bisect_right`

Từ “đến” nghĩa là bao gồm ngưỡng. Vì vậy phải dùng `bisect_left`: hàm trả về vị trí đầu tiên có ngưỡng **lớn hơn hoặc bằng** khối lượng. Vị trí đó cũng chính là chỉ số cước cần lấy. Nếu khối lượng bằng ngưỡng, nó chọn mức của ngưỡng đó; chỉ khi khối lượng lớn hơn ngưỡng thì mới chuyển sang mức tiếp theo.

Bảng liên tỉnh:

- `limits = [500, 1000, 2000, 3000, 5000]`
- `fees = [32000, 37000, 45000, 52000, 68000, 90000]`

| Khối lượng | `bisect_left` | `bisect_right` | Cước đúng (`fees[bisect_left]`) |
|---:|---:|---:|---:|
| 500 g | 0 | 1 | 32.000 |
| 501 g | 1 | 1 | 37.000 |
| 3000 g | 3 | 4 | 52.000 |
| 3001 g | 4 | 4 | 68.000 |

`bisect_right` đặt vị trí sau các ngưỡng bằng giá trị tìm kiếm. Do đó, đúng 500 g sẽ lấy chỉ số 1, tức mức 37.000, sai quy tắc “đến 500 g” tính 32.000.

## 3. Tra bảng lỗi `[500, 500, 2000]` bằng `bisect_left`

Giả sử cước tương ứng là `[22000, 27000, 33000, 45000]`.

| Khối lượng | `bisect_left([500, 500, 2000], weight)` | Cước được tra | Vấn đề |
|---:|---:|---:|---|
| 500 g | 0 | 22.000 | Trả ra số có vẻ hợp lệ, nhưng bảng có hai ngưỡng 500 nên không còn ánh xạ một-một rõ ràng giữa ngưỡng và mức cước. |
| 700 g | 2 | 33.000 | Hai ngưỡng 500 đều bị bỏ qua; chỉ số 2 trỏ đến mức thứ ba, trong khi bảng sai nên không thể xác định mức hợp lệ theo quy tắc nghiệp vụ. |

`bisect_left` chỉ tìm vị trí trong dãy đã sắp xếp, không xác thực dữ liệu. Dãy có phần tử trùng vẫn có thể cho ra chỉ số và một con số, nhưng con số đó không chứng minh bảng cước hợp lệ. Vì vậy phải gọi `table_error` trước khi tra.

## 4. Thiết kế `quote` theo từng bước

- **B1.** Chuẩn hóa tên vùng bằng `normalize(zone)`.
- **B2.** Nếu vùng không có trong `tables`, trả `Vùng không hợp lệ: <vùng chuẩn hóa>`.
- **B3.** Nếu `weight <= 0`, trả `Khối lượng không hợp lệ: <gam>`.
- **B4.** Lấy `limits, fees` của vùng và gọi `table_error(limits, fees)`. Nếu có lỗi, trả `Bảng cước lỗi (<vùng>): <lý do>`.
- **B5.** Dùng `bisect_left(limits, weight)` để tìm chỉ số mức cước.
- **B6.** Trả `fees[index]`. Nếu cân nặng vượt ngưỡng lớn nhất, `bisect_left` trả `len(limits)`, đúng bằng chỉ số mức cước cuối cùng.

Lưu đồ:

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Chuẩn hóa vùng]
    B --> C{Vùng có trong tables?}
    C -- Không --> D[Trả lỗi vùng]
    C -- Có --> E{weight > 0?}
    E -- Không --> F[Trả lỗi khối lượng]
    E -- Có --> G[Kiểm tra table_error]
    G --> H{Bảng hợp lệ?}
    H -- Không --> I[Trả lỗi bảng cước]
    H -- Có --> J[index = bisect_left limits, weight]
    J --> K[Trả fees index]
    D --> L([Kết thúc])
    F --> L
    I --> L
    K --> L
```

## 5. Bộ dữ liệu thử và kết quả

| Đầu vào | Kết quả mong đợi tính tay | Kết quả chạy thật |
|---|---|---|
| `quote("nội thành", 500, TABLES)` | `22000` vì đúng ngưỡng 500 g | `22000` |
| `quote(" ngoại thành ", 3001, TABLES)` | `65000` vì vượt ngưỡng 3000 g, lấy mức cuối | `65000` |
| `quote("LIÊN TỈNH", 3000, TABLES)` | `52000` vì đúng ngưỡng 3000 g | `52000` |
| `quote("hải đảo", 800, TABLES)` | `Vùng không hợp lệ: hải đảo` | `Vùng không hợp lệ: hải đảo` |
| `quote("nội thành", 0, TABLES)` | `Khối lượng không hợp lệ: 0` | `Khối lượng không hợp lệ: 0` |
| `quote("nội thành", 700, {"nội thành": ([500, 500, 2000], [1, 2, 3, 4])})` | `Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần` | `Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần` |
| `quote("nội thành", 700, {"nội thành": ([500, 1000], [1, 2])})` | `Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một` | `Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một` |
| `quote_many([], TABLES)` | `["Tổng cước: 0"]` | `["Tổng cước: 0"]` |

Kịch bản chạy thử của đề:

```text
GH101 | nội thành | 500 g | 22000
GH102 | ngoại thành | 3000 g | 42000
GH103 | liên tỉnh | 3001 g | 68000
GH104 | liên tỉnh | 120 g | 32000
GH105 | lỗi: Vùng không hợp lệ: hải đảo
GH106 | lỗi: Khối lượng không hợp lệ: 0
Tổng cước: 164000
Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần
Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một
```

Kết quả chạy thật khớp toàn bộ kết quả yêu cầu. Bộ test còn kiểm tra mọi ngưỡng của cả ba vùng, các trường hợp bảng lỗi, bảng rỗng, không sửa `tables` và 100.000 đơn.

## 6. Độ phức tạp và kiểm tra bảng một lần

Gọi `k` là số ngưỡng của bảng và `m` là số đơn:

- `table_error`: thời gian `O(k)` để duyệt ngưỡng, bộ nhớ phụ `O(1)`.
- Một lần `quote`: kiểm tra bảng `O(k)` và tra `bisect_left` `O(log k)`, tổng `O(k + log k) = O(k)`; bộ nhớ phụ `O(1)`.
- `quote_many` nếu gọi `quote` độc lập cho từng đơn sẽ kiểm tra lặp lại cùng một bảng, tốn `O(mk + m log k)`.
- Bản triển khai dùng `checked_tables` để lưu kết quả kiểm tra theo vùng. Mỗi bảng được kiểm tra tối đa một lần, sau đó mỗi đơn chỉ chuẩn hóa/tra cứu dict và `bisect_left`. Tổng thời gian `O(rk + m log k)` với `r` là số vùng khác nhau xuất hiện (ở bài này tối đa 3), bộ nhớ phụ `O(r)` ngoài danh sách kết quả.

Với 100.000 đơn và ba vùng, chỉ có tối đa ba lần kiểm tra bảng. Phần tra cứu mỗi đơn là `O(log k)`, phù hợp yêu cầu hiệu năng. Cache chỉ lưu kết quả kiểm tra, không sửa `tables` hay các list ngưỡng/cước bên trong.
