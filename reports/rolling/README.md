# ChargeCast | Đối chiếu trên tháng 10/2026

**Nên giữ quy tắc 30 ngày để xây dựng lịch sử và dùng ngưỡng 3,1 phiên nếu ưu tiên phát hiện cao điểm.** Cấu hình hồi quy LightGBM cũ thắng vòng chọn theo RMSE. Hiệu quả cảnh báo tăng chủ yếu vì hạ ngưỡng. Thêm mô hình phân loại riêng giúp giảm báo nhầm nhưng làm giảm số lần phát hiện so với ngưỡng 3,1.

## Thiết kế

Dùng 1.678 thiết bị cũ. Mỗi tháng từ tháng 6 đến tháng 9, huấn luyện LightGBM với dữ liệu từ tháng 2 đến cuối tháng trước, dự báo từng ngày với lịch sử đến ngày trước đó. Quy tắc 30 ngày chỉ dùng phiên hợp lệ trong 30 ngày trước để xác định thiết bị thuộc phạm vi dự báo. Giữ nguyên các phiên dương cho lịch sử sau đó. Các cửa sổ đối chứng 7–90 ngày đã chạy ở [thí nghiệm độ nhạy](../sensitivity/README.md).

Chọn theo RMSE trung bình 4 tháng trên cùng phạm vi cho bốn cấu hình LightGBM. Ridge và Poisson là đối chứng giữ tham số cũ. Không dùng điểm tháng 10 để chỉnh cấu hình. RMSE trung bình của cấu hình gốc là 1,14556, bản 15 lá 1,14974, mục tiêu Poisson 1,15268 và bản tăng trọng số ngày đông 1,15345. Bản tăng trọng số giảm RMSE cao điểm cả bốn tháng nhưng tăng RMSE chung. Các ứng viên khác nhau cả tốc độ học và số cây nên không thể quy toàn bộ chênh lệch cho một tham số.

Chọn ngưỡng tối đa F2 trên các dự báo validation gộp, yêu cầu precision ≥65%. F2 cho recall trọng số cao hơn precision. Khóa trước khi đọc kết quả tháng 10. Cả hai bản hồi quy đều được huấn luyện lại từ tháng 2 đến tháng 9 với 304 cây, cùng đặc trưng, cùng seed. Bản cũ dùng tình trạng hoạt động cả tháng để gán 0, nên vẫn có lợi thế thông tin hồi cứu. Đây là so sánh hai quy trình trên tháng mới, không chứng minh bản cũ có thể vận hành trực tiếp.

[Nguồn tháng 10](https://chargeplacescotland.org/monthly-charge-point-performance/) có 57.403 dòng ở trang tính phiên đầu tiên. Loại 797 phiên ngoài nhóm thiết bị và 4.896 phiên vào ngày 1, 25, 31 theo quy tắc biên tháng và đổi giờ. Còn 51.710 phiên. Dữ liệu không ghi nhận thời điểm báo cáo thực sự đến hệ thống, nên đánh giá giả định lịch sử có sẵn vào cuối mỗi ngày.

## Sai số trên 38.566 cặp thiết bị và ngày

| Chỉ số | Cũ | Mới |
|---|---:|---:|
| MAE | 0,81172 | 0,80922 |
| RMSE | 1,19251 | 1,19268 |
| MAE trọng số đều mỗi thiết bị | 0,80480 | 0,80295 |
| Sai lệch trung bình | −0,05542 | −0,05896 |
| P95 sai số tuyệt đối | 2,45005 | 2,44528 |
| MAE nhãn 0 | 0,56897 | 0,56278 |
| MAE ngày có phiên | 1,00996 | 1,01048 |
| RMSE ngày ≥4 phiên | 2,66643 | 2,66901 |
| Tỷ lệ dự báo thiếu trên ngày ≥4 | 85,21% | 85,11% |
| Tổng dự báo trên 51.580 phiên thực | 49.443 | 49.306 |

MAE mới thấp hơn ở 826/1.414 thiết bị và 27/28 ngày. Nhóm ít lịch sử theo quy tắc cũ (dưới 60 nhãn hợp lệ trong 90 ngày trước, 2.096 dòng) có MAE tăng từ 0,53354 lên 0,53501. Nhóm còn lại giảm từ 0,82770 xuống 0,82498. Chưa chứng minh được lợi ích riêng cho thiết bị ít lịch sử.

Trên mẫu riêng, cũ có 39.704 dòng và 1.418 thiết bị, mới có 39.389 dòng và 1.469 thiết bị. MAE mẫu riêng lần lượt 0,79533 và 0,79754. Chỉ bản cũ có 1.138 dòng, chỉ bản mới có 823 dòng. Bản mới bỏ qua 82 ngày có hoạt động, 130 phiên và 5 trường hợp cao điểm. Những ngày này nằm ngoài phép đo recall ghép cặp.

## Đối chứng chung 35.467 dòng có đủ mọi dự báo

| Mô hình | MAE | RMSE | RMSE cao điểm |
|---|---:|---:|---:|
| LightGBM cũ | 0,81401 | 1,19542 | 2,66726 |
| LightGBM mới | 0,81107 | 1,19573 | 2,67115 |
| Ridge | 0,82125 | 1,21396 | 2,67865 |
| Poisson cục bộ | 0,83957 | 1,23440 | 2,67769 |
| Trung bình 7 ngày | 0,83222 | 1,25076 | 2,65413 |
| Cùng thứ tuần trước | 0,99509 | 1,62514 | 3,23648 |

## Cảnh báo trên 4.051 trường hợp từ 4 phiên trong mẫu ghép cặp

| Phương pháp | Đúng | Nhầm | Bỏ sót | Precision | Recall | F1 | F2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cũ ≥4 | 1.663 | 320 | 2.388 | 83,86% | 41,05% | 0,5512 | 0,4572 |
| Mới ≥4 | 1.676 | 325 | 2.375 | 83,76% | 41,37% | 0,5539 | 0,4603 |
| Cũ ≥3,1 (kiểm tra bổ sung) | 2.359 | 981 | 1.692 | 70,63% | 58,23% | 0,6383 | 0,6035 |
| Mới ≥3,1 | 2.357 | 967 | 1.694 | 70,91% | 58,18% | 0,6392 | 0,6035 |
| Phân loại ≥40% | 2.281 | 858 | 1.770 | 72,67% | 56,31% | 0,6345 | 0,5896 |

Chưa đạt mục tiêu recall 60%. PR-AUC của hồi quy mới là 0,7201 và phân loại là 0,7193. Xác suất trung bình 9,58% thấp hơn tỷ lệ thực 10,50%. Brier score 0,05077 chỉ áp dụng cho đầu ra xác suất. Huấn luyện và dự đoán mất khoảng 3,36 giây cho hồi quy cũ, 3,74 giây cho hồi quy mới và thêm 4,64 giây cho phân loại trong một lần chạy, chưa gồm tạo đặc trưng.

## Độ bất định

Bootstrap ghép cặp 10.000 lần, lấy nguyên khối ngày lịch liên tiếp và giữ tất cả thiết bị trong ngày. Khoảng percentile 95% với khối 7 ngày, chênh lệch mới trừ cũ trên cùng mẫu.

| Chỉ số | Chênh lệch | Khoảng 95% |
|---|---:|---:|
| MAE | −0,00250 | [−0,00313, −0,00159] |
| RMSE | +0,00017 | [−0,00085, +0,00074] |
| RMSE cao điểm | +0,00258 | [−0,00079, +0,00498] |
| Recall ngưỡng 3,1 so với 4 cũ | +17,13 điểm % | [+16,33, +18,00] |
| Precision tương ứng | −12,95 điểm % | [−15,21, −11,81] |

MAE giảm với cả khối 3, 7 và 14 ngày. RMSE cao điểm có khoảng chứa 0 ở khối 3 và 7 ngày nhưng cao hơn 0 ở khối 14 ngày. Một tháng chỉ có ít khối dài độc lập, nên kết luận về cao điểm chưa ổn định. Các khoảng mô tả biến động trong tháng, không bao gồm huấn luyện lại trong từng mẫu, không hiệu chỉnh nhiều phép so sánh và không đại diện cho mùa khác. Không có dữ liệu xác nhận uptime từng ngày. Không dùng tháng 10 để tối ưu tiếp rồi công bố lại như tập độc lập.

## Tái lập

Đặt [workbook gốc](https://chargeplacescotland.org/wp-content/uploads/2026/11/October-Network-Performance-Sessions_Oct-26a.xlsx) tại data/raw/oct26.xlsx. Từ thư mục repo, dùng môi trường Python đầy đủ.

```sh
python -m src.rolling_trial
python -m src.october_holdout
python -m src.trial_metrics
python -m unittest discover -s tests -v
```

[Khóa cấu hình](locked_models.json) · [Validation](validation.csv) · [Sai số](regression.csv) · [Cảnh báo](alerts.csv) · [Bootstrap](bootstrap.csv) · [Nguồn và SHA-256](ingestion.json)

Trong regression.csv, old là bản cũ theo tháng, original là cấu hình hồi quy gốc với lịch sử 30 ngày, new là cấu hình được chọn với lịch sử 30 ngày. Hai cột dự báo sau trùng nhau vì cấu hình gốc thắng. Các đối chứng ở mẫu paired có thể thiếu dự báo, dùng all_models để so đồng thời. Mỗi cặp trong bootstrap.csv dùng giao riêng của hai phương pháp.
