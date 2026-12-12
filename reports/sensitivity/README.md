# ChargeCast | Đánh giá quy tắc xác định ngày có 0 phiên

Bản gốc 22a8e33. Giữ nguyên mô hình và cách chia thời gian. Dữ liệu tháng 9/2026 chỉ dùng để phân tích hồi cứu. Số ngày trong tên kịch bản là cửa sổ xác định hoạt động của thiết bị, không phải độ dài huấn luyện.

**Khuyến nghị** dùng 30 ngày làm quy tắc chính để tiếp tục kiểm tra vì chỉ dựa vào quá khứ. Giữ đối chứng theo tháng. Chưa có cơ sở kết luận mô hình dự báo tốt hơn trên dữ liệu mới.

## 1. Dữ liệu và phạm vi dự báo

Trong 662.810 dòng, số nhãn hợp lệ giảm từ 550.274 xuống 548.256, số 0 suy diễn giảm từ 247.818 xuống 245.800. Riêng tháng 9, 772 số 0 cũ trở thành chưa biết và 999 ngày chưa biết trở thành số 0. Cả hai phương pháp ghi nhận cùng 21.051 ngày có phiên sạc. Quy tắc mới không dùng thông tin cuối tháng để điền ngược các ngày trước.

Trong 50.340 dòng tháng 9, quy tắc 30 ngày có 39.791 nhãn hợp lệ. Chỉ 39.712 dòng thuộc phạm vi đánh giá vì 79 ngày có phiên thực nhưng thiếu hoạt động gần đây. Trong đó có 3 lần đầu quan sát thấy thiết bị và 76 lần hoạt động trở lại. Tổng số phiên ngoài phạm vi là 107 trên 48.103, gồm một ngày đạt ngưỡng cao điểm. Cần theo dõi riêng các thiết bị này.

## 2. Đánh giá chính trên cùng 35.620 cặp thiết bị và ngày

Cùng 1.402 thiết bị, 26 ngày và 3.274 trường hợp từ 4 phiên trở lên. Dòng có đủ cả năm dự báo tăng từ 36.483 lên 36.509 nhưng mất 863 dòng cũ và thêm 889 dòng mới. Do đó hai điểm MAE 0,77854 và 0,77267 trên mẫu riêng không thể hiện riêng tác động lên độ chính xác.

| Phương pháp | MAE cũ | MAE 30 ngày | RMSE cũ | RMSE 30 ngày | RMSE cao điểm cũ | RMSE cao điểm mới |
|---|---:|---:|---:|---:|---:|---:|
| LightGBM | 0,78928 | 0,78695 | 1,13979 | 1,13990 | 2,52659 | 2,53154 |
| Ridge | 0,80486 | 0,80273 | 1,16757 | 1,16775 | 2,58434 | 2,59106 |
| Poisson | 0,81612 | 0,81603 | 1,18805 | 1,18811 | 2,65627 | 2,65714 |
| Mean 7 | 0,81428 | 0,81431 | 1,21322 | 1,21322 | 2,63701 | 2,63701 |
| Lag 7 | 0,95528 | 0,95528 | 1,56670 | 1,56670 | 3,18322 | 3,18322 |

LightGBM có MAE thấp hơn ở 805 thiết bị và cao hơn ở 597 thiết bị. MAE giảm trong 25/26 ngày. Khi cho mỗi thiết bị trọng số bằng nhau, MAE giảm từ 0,77998 xuống 0,77675. Sai lệch trung bình giảm từ +0,01375 xuống +0,00820. Phân vị 95% của sai số tuyệt đối tăng từ 2,33721 lên 2,34350.

- **16.260 ngày có nhãn 0** có MAE giảm từ 0,57923 xuống 0,57229. Độ chính xác của nhãn 0 chưa được xác minh bằng nhật ký vận hành.
- **19.360 ngày có phiên ghi nhận** có MAE tăng từ 0,96570 lên 0,96724.
- **Nhóm ít lịch sử** gồm 1.891 dòng có dưới 60 nhãn hợp lệ trong 90 ngày trước theo đối chứng. MAE giảm từ 0,53199 xuống 0,52387 nhưng RMSE tăng từ 0,90397 lên 0,90500. Ở 33.729 dòng còn lại, MAE giảm từ 0,80371 xuống 0,80170.
- **Cao điểm** có sai lệch trung bình từ −1,61033 thành −1,61812 và tỷ lệ dự báo thiếu từ 82,71% lên 82,83%. Dùng ngưỡng dự báo ≥4, số phát hiện đúng tăng từ 1.324 lên 1.327, precision từ 79,90% lên 79,99%, recall từ 40,44% lên 40,53%. Đây là phép kiểm tra với dự báo số lượng.

## 3. Phân tích độ nhạy của LightGBM

| Quy tắc | Dòng đủ điều kiện | Thiết bị | Phiên thực ngoài phạm vi | MAE mẫu riêng đủ 5 dự báo | MAE chung | RMSE chung |
|---|---:|---:|---:|---:|---:|---:|
| Tháng | 39.564 | 1.413 | 0 | 0,77854 | 0,86324 | 1,20962 |
| 7 ngày | 34.798 | 1.416 | 782 | 0,86403 | 0,86414 | 1,20924 |
| 14 ngày | 37.516 | 1.438 | 279 | 0,81224 | 0,86305 | 1,20983 |
| 30 ngày | 39.712 | 1.478 | 107 | 0,77267 | 0,86350 | 1,20996 |
| 60 ngày | 41.881 | 1.525 | 61 | 0,73667 | 0,86379 | 1,21006 |
| 90 ngày | 43.234 | 1.569 | 36 | 0,71542 | 0,86430 | 1,21054 |

Cột chung dùng đúng 30.484 dòng có đủ tất cả dự báo trong cả sáu kịch bản. LightGBM dẫn đầu MAE cả sáu lần. Trên mẫu chung, chênh lệch MAE giữa các quy tắc chỉ 0,00125. Mẫu chung thiên về thiết bị đang hoạt động. Cửa sổ dài thêm nhiều số 0 suy diễn, nên điểm trên mẫu riêng có thể thấp hơn dù chất lượng trên cùng mẫu không tăng.

## 4. Giới hạn

Bắt đầu từ daily panel hiện có, giữ nguyên danh sách thiết bị, mặt nạ ngày bất thường và giả định dữ liệu có sẵn cuối ngày. Chưa có dữ liệu uptime hoặc thời điểm hệ thống nhận bản ghi. Chưa thực hiện kiểm định thống kê, đổi test set, chọn lại cấu hình hay thay dashboard. Quy tắc mới giải quyết việc nhìn trước hoạt động cuối tháng trong bước gán zero, không cho phép kết luận toàn bộ chuỗi thu thập dữ liệu đã hết mọi nguy cơ rò rỉ.

[Xem cách chạy và định nghĩa các cột](../../docs/coverage_sensitivity.md) · [Chỉ số chi tiết](metrics.csv) · [Độ phủ](coverage.csv) · [Dịch chuyển mẫu](changes.csv) · [Phiên ngoài phạm vi](scope.csv)
