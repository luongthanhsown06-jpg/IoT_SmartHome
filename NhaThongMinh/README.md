# Nhà Thông Minh (PyQt5)

Dashboard desktop mô phỏng nhà thông minh (Python + PyQt5), nạp giao diện từ `mainwindow.ui`.

## Chạy

```bash
pip install -r requirements.txt
python app.py
```

## Tính năng
- 4 thiết bị: đèn phòng khách, quạt trần, điều hòa, TV (bật/tắt, chỉnh mức).
- Chế độ nhanh: Buổi tối, Xem phim, Đi ngủ, Tất cả tắt.
- Lọc theo phòng, đồng hồ thời gian thực, KPI nhiệt độ/độ ẩm/công suất.
- Biểu đồ công suất (QPainter) + biểu đồ phân bổ theo phòng.
- Giao diện tối, có hiệu ứng chuyển động nhẹ.

## Chỉnh giao diện bằng Qt Designer
- Mở `mainwindow.ui` trong Qt Designer để chỉnh bố cục/text/stylesheet.
- Widget tùy biến (`BrandMark`, `Backdrop`, `LiveDot`, `IconTile`, `DeviceCard`, `PowerChart`, `DonutChart`) là **promoted widget** (header `widgets.h`) — khi chạy sẽ load đúng từ `app.py`.
- Sửa xong lưu `.ui` rồi chạy lại `python app.py`.

## Cấu trúc
- `app.py` — logic + model + widget tùy biến, load `mainwindow.ui`.
- `mainwindow.ui` — giao diện Qt Designer.
- `requirements.txt` — phụ thuộc.
