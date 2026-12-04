# Báo cáo công bố orders

- Họ và tên: Chu Quang Linh
- MSSV: 2A202603809
- Lớp/Track: K5 – L3L4 – Track 2
- Bài thực hành: Day 20 – Quality Governance

## R1 · Chất lượng và đối soát

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Q01–Q06 lần lượt có số đơn vị lỗi/mẫu số là 32/4.054 (HOLD), 8/2.000 (HOLD), 9/4.252 (QUARANTINE), 27/4.252 (QUARANTINE), 162/4.090 (WARN) và 60/4.252 (PASS). Q05 có action lỗi WARN; Q06 cũng chỉ WARN khi tỷ lệ đạt dưới 95%, còn lượt này đạt ngưỡng và harness ghi thông báo nhận trễ riêng là WARN. Đổi các cảnh báo này thành HOLD sẽ chặn cả lô vì replay hoặc độ trễ dù dữ liệu sau xử lý có thể đối soát đúng. Gold so số hàng và tổng VND theo cutoff, ngày UTC, vùng và tiền tệ để chênh lệch trái dấu giữa nhóm không triệt tiêu nhau. Trong ca hold, O-1042 có 240.000 VND ở Silver nhưng 480.000 VND ở candidate, nên giữ `gold-prev`; sau phục hồi trên dữ liệu tích hợp, Gold PUBLISH 1.630 đơn paid, 358.429.000 VND ở 42 nhóm.

## R2 · Nguồn đối chứng

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Dòng Q01 có `ingest_id=orders:0:816`, `raw_ref=order_events.jsonl#L817` dẫn tới O-00141/source_seq=2 với amount 261.500 VND và status paid. Giá trị là số nguyên không âm và trạng thái thuộc miền hợp lệ nên qua Q04, nhưng ledger cùng khóa ghi 261.000 VND nên Q01 bắt chênh lệch 500 VND. Validity xác nhận hình dạng và miền giá trị; accuracy cần đối chiếu sự thật nghiệp vụ theo đúng phiên bản nguồn. Hệ thật cần sổ thanh toán đáng tin cậy, khóa đối soát và cutoff thống nhất, cùng quy trình xử lý khi đối chứng thiếu hoặc đến trễ.

## R3 · Hợp đồng và RACI

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

JUnit ghi `minor_rename` BLOCK vì `BREAKING_REQUIRES_MAJOR`, `major_unapproved` BLOCK vì `MISSING_CONSUMER_APPROVAL`, và `major_approved` PASS với `MIGRATION_VERIFIED`; chỉ ca cuối chạy fixture và đạt. Đổi tên được biểu diễn bằng mất cột cũ và thêm cột bắt buộc, nên đề xuất mẫu là 2.0.0 cho lần loại bỏ `status`, với alias và mapping giá trị được kiểm chứng. Đề xuất giữ hai cột song song ít nhất hai chu kỳ phát hành của consumer, chỉ bỏ cột cũ sau khi cả ba consumer xác nhận chuyển đổi; đây là lựa chọn vận hành cần owner chốt, không phải thời hạn đã triển khai trong lab. Theo ownership, RACI là orders_owner=A, orders_steward=R, platform_custodian=R, privacy_officer=C; các consumer revenue_dashboard, cancel_training_set và orders_agent=C và đều bắt buộc duyệt. Registry từ base phải có đủ phê duyệt gắn version và SHA-256 của đúng candidate, vì chỉnh candidate sau phê duyệt phải được duyệt lại; bản mẫu core chưa làm S2.

## R4 · Lineage và độ phủ

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Run ID của `normalize_orders` trong deck là `7924f02e-8cad-5692-bb04-7b3993fccb16`, cũng là giá trị `_ol_run_id` gắn lên hàng Silver. Đường cột kỳ vọng là `source.orders/status → bronze.order_events/after.status → silver.orders/status → serving.orders_agent/order_status`. Deck chỉ quan sát hai cạnh cuối, coverage 2/3, nên tác động từ source tới view là POSSIBLE_IMPACT, còn từ Bronze tới view là CONFIRMED_IMPACT. Cần sự kiện ingest hoàn thành có column lineage nối source với Bronze; ca full bổ sung bằng chứng đó, đạt 3/3 và xác nhận đường từ source. Chỉ run thuộc batch có đúng START rồi COMPLETE cùng job mới đóng góp cạnh, vì vậy publish_gold FAIL trong ca hold không tạo output Gold thành công.

## R5 · Quyền đọc và lưu giữ

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` ALLOW_REGION trả một hàng NORTH qua một truy vấn, còn `req-03` REGION_DENIED do agent NORTH yêu cầu SOUTH, trả rỗng và không chạy SQL; toàn bộ ma trận có 2 allow, 6 deny và 8 audit. Corpus công khai có TP=78, FP=0, FN=0, precision=recall=1,00 và errors rỗng, nhưng chưa chứng minh detector nhận mọi cách viết PII ngoài corpus. Nhãn hợp đồng và projection vẫn loại các cột định danh trực tiếp khi detector bỏ sót; view che email, thay span trong ghi chú và PEP bind vùng tin cậy, nhưng mã đơn hoặc email đã che vẫn có khả năng liên kết. Họ tên, email, điện thoại, national_id và customer_id liên kết được cần được bảo vệ theo phạm vi nhận diện của Luật 91/2025/QH15 Điều 2 khoản 1, 11 và danh mục Nghị định 356/2025/NĐ-CP Điều 3 được dẫn trong [LEGAL_NOTES](../docs/LEGAL_NOTES.md). Đề xuất mẫu là quarantine tối đa 30 ngày phục vụ đối soát/phát lại, xóa sớm khi hết mục đích và hỏi Legal về ngoại lệ hoặc legal hold; 30 ngày là đề xuất vận hành, không phải hạn pháp luật chung hay cơ chế đã cài trong core. Căn cứ giới hạn mục đích và thời gian phù hợp là [Luật 91, Điều 3 khoản 2–3](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf), cùng [Nghị định 356](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf) theo hướng dẫn lab; việc che dữ liệu chưa đủ để khẳng định đã khử nhận dạng hoàn toàn.
