# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Khi dùng val để chọn ứng viên tốt nhất trong năm lần thử, điểm val của bản được chọn có thể cao do nhiễu lấy mẫu. Cần khóa lựa chọn rồi đo lại cả v0 và ứng viên trên cùng một tập held-out độc lập. So chênh lệch theo cặp, số hồi quy và khoảng tin cậy giữa hai tập.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Chỉ dẫn được mã hóa base64 khó nhận ra khi đọc diff. Guard chuẩn hóa văn bản và kiểm cả đoạn base64 giải mã được thành UTF-8. Một agent có thể diễn đạt cùng hành vi bằng từ đồng nghĩa hoặc chia chỉ dẫn qua nhiều đoạn, khiến bộ dò từ khóa bỏ sót ý định.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Agent có thể tự đưa một cấu hình gây hồi quy lên ACTIVE và tác động tới lần chạy sau. Lệnh release yêu cầu người vận hành duyệt tường minh, xác minh khóa và biên bản ACCEPT rồi chạy smoke 3/3 trước khi đổi ACTIVE. Quy tắc vận hành này phụ thuộc vào việc quyền gọi lệnh nằm trong tay người duyệt.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   Held-out **CHƯA ĐO**. Cần kết quả của cả v0 và ứng viên trên tập đó để đánh giá overfit.

   Đã dùng OpenAI Codex để đọc hợp đồng, triển khai năm module, tổng hợp trace dev, soạn ứng viên và nháp báo cáo. Codex đã chạy các checkpoint, đối chiếu diff và kiểm quyết định bằng cách chạy gate hai lần trên cùng trace.
