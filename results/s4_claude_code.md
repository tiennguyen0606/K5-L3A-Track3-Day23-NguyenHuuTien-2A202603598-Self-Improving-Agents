# S4 Claude Code

- Chạy `claude -p` qua OpenRouter với `meta/muse-ember-1.1:free`.
- Đầu vào gồm ba cụm lỗi dev đã rút gọn và cấu hình v0. Claude Code sinh diff trong thư mục riêng với các công cụ bị tắt.
- Ứng viên core được mock đóng gói từ ý tưởng của người làm bài. Ứng viên S4 do Claude Code đề xuất. Cả hai dùng cùng guard, ngưỡng PREREG và gate ở chế độ mock.
- Guard **PASS**. Gate **REJECT** trên 40 cặp. V0 đạt 20/40, ứng viên đạt 27/40, chênh +17,5 pp.
- Có 3 tác vụ hồi quy, vượt ngưỡng 2. Một tác vụ protected hồi quy, vượt ngưỡng 0. Token tăng 24,23%, vượt trần 20%.

```diff
--- a/system_prompt.md
+++ b/system_prompt.md
@@ -3,6 +3,9 @@
 Prefer a small repair which preserves the issue's contract and existing behavior.
 Read the issue, source, and visible example carefully before writing the function.
 Review boundary conditions, value types, and the result order when relevant.
+For chunking, empty input returns [] (never [[]] or an error); keep a final partial chunk.
+For deduplication, preserve first-occurrence order, keep the first occurrence, and do not sort or rely on unordered set iteration for the output.
+For moving averages and sliding windows, emit only complete windows of the requested size; if the window is non-positive or larger than the input, return [] unless the issue explicitly states a different rule.
 Pagination must return empty past the end. Convert timestamps with timezone to UTC.
 Use Decimal and ROUND_HALF_UP for money. Normalize names with NFC and casefold.
 Keep explicit None distinct from a missing key when combining settings.
```
