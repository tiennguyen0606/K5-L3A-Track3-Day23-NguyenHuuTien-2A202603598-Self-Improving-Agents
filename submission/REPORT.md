# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | Mock, định danh model `qwen/qwen3-coder-30b-a3b-instruct` trong ledger. Chi phí 0 USD. |
| Lý do chọn ngưỡng trước val | Giữ ngưỡng mẫu: cần tăng ròng ít nhất 4/40 tác vụ, tối đa 2 hồi quy, 0 hồi quy protected, 0 lỗi nghiêm trọng, tối đa 20% token tăng thêm và smoke 3/3. Với 40 cặp, ghi p và CI để diễn giải độ bất định, dùng cải thiện thực dụng làm tiêu chí gate. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Ứng viên được CLI sinh từ `submission/idea.json` và chỉ thêm một dòng vào `system_prompt.md`. Metadata ghi `used_example=false` và `edited_by_human=false`. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | f667155c925028c8d9e60876468820e57c3445e30b8b9a27cf48920cd19c2186 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 5 pp |
| Dự đoán Δtoken | 3 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 15 / 10 / 5 / 10 |
| Hồi quy protected | 4 |
| Δpass | 12,50 pp |
| McNemar exact p | 0,3018 |
| Khoảng tin cậy 90 % | -2,63 đến 27,50 pp |
| Δtoken | 7,20 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | `dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0` và `dev-chunk-f227677edf` đều qua test công khai rồi trượt `edge_empty`. Issue của cả ba yêu cầu từ chối đầu vào rỗng và kích thước lô không dương, là căn cứ cho câu đầu. Các issue cũng yêu cầu giữ lô cuối chưa đầy, là căn cứ cho câu thứ hai. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | **REJECT**. Có 5 hồi quy so với tối đa 2, trong đó 4 protected so với tối đa 0. Tăng ròng 5 cặp đạt ngưỡng 4. Token tăng 7,20% dưới trần 20% và số lỗi nghiêm trọng là 0. PREREG ghi `require_significance=false`. |
| Δpass và Δtoken: dự đoán so với đo thật | Δpass đo được +12,50 pp so với dự đoán +5 pp. Δtoken +7,20% so với dự đoán +3%. Hai mức tăng cao hơn dự đoán lần lượt 7,50 pp và 4,20 điểm phần trăm. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | Trong 10 cải thiện có 5 từ `chunk`, 5 còn lại rải qua `merge_config`, `normalize_name`, `paginate`, `parse_ts` và `round_money`. Cả 5 hồi quy ở nhóm ngoài `chunk`: 2 `parse_ts` và 1 mỗi nhóm `merge_config`, `paginate`, `round_money`. Ví dụ `val-parse-ts-72cdfc2e4b` là protected và chuyển từ đạt sang trượt. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Với 40 cặp và chỉ 8 bài protected, một vài cặp đã có thể làm thay đổi quyết định. CI 90% từ −2,63 đến +27,50 pp vẫn chứa 0. Nếu dùng lại val để chọn hoặc chỉnh ứng viên, ước lượng của bản được chọn dễ thiên lệch lên. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | **CHƯA ĐO**. Cần đo cả v0 và ứng viên đã khóa trên cùng tập held-out mới có thể đối chiếu. |
| Bước tiếp theo và cách kiểm chứng | Giữ v0 sau REJECT. Trong một vòng mới, thử đưa chỉ dẫn riêng cho nhóm tác vụ chunk và chốt tiêu chí trước khi đánh giá. Dùng tập đánh giá độc lập để kiểm xem cải thiện trên chunk có lặp lại và hồi quy protected có về 0 hay không. |
