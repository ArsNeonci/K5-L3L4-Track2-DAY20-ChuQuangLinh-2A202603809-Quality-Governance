# Phản tư kỹ thuật

- Họ và tên: Chu Quang Linh
- MSSV: 2A202603809
- Lớp/Track: K5 – L3L4 – Track 2
- Bài thực hành: Day 20 – Quality Governance

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Khi chạy các test CP1–CP5, 45 test đạt nhưng 14 test lỗi setup vì PermissionError tại thư mục tạm pytest trên Windows. AI đổi cách chạy kiểm tra sang ngoài sandbox, giữ nguyên test và mã kiểm; sau đó `python run.py test` đạt 88 test, 26 skip và 2 deselected. Đây là thay đổi cách xác minh môi trường, không phải trải nghiệm sửa thuật toán của người học. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Detector chỉ hỗ trợ các định dạng EMAIL/PHONE/NATIONAL_ID trong POLICY; số điện thoại viết bằng chữ hoặc PII khác trong ghi chú có thể bị bỏ sót dù corpus công khai đạt 1,00. Đã hoàn thiện gói bonus offline S5–S10 và S13; S8 chỉ lập kế hoạch xóa, chưa cài lịch xóa quarantine. Chưa chạy workflow trên GitHub hoặc Pushgateway; các phần stretch còn lại chưa hoàn thiện. Các đề xuất thời gian giữ hai cột và retention trong REPORT cần được người học đánh giá lại. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Dùng Codex/ChatGPT để đọc tài liệu, lập kế hoạch, thiết lập môi trường, sinh phần bổ sung core CP1–CP5, workflow, nhãn khách hàng, văn bản mẫu và gói bonus S5–S10/S13 theo yêu cầu. AI chạy test công khai, `run.py all` và `evaluate.py`, đối chiếu bằng chứng; điểm D công khai là 85/85, không bao gồm J hoặc bonus. Lượt kiểm mới sau bonus đạt 103 test, 11 skip và 2 deselected; riêng gói bonus có 15 test đạt, không skip, lưu JUnit tại `results/stretch/bonus_tests.xml`. |

## Bổ sung bonus — bằng chứng và cách chạy lại

Gói đã chọn có mức bonus tối đa +10 theo `docs/STRETCH.md`: S5(+2), S6(+2), S7(+1), S8(+2), S9(+1), S10(+1), S13(+1); điểm chính thức cần giảng viên chạy lại xác nhận.

S5 dùng mock, lọc tối đa 50 lần nhận chỉ giữ status, amount_vnd, currency và event_at; phát hiện bốn sai lệch ở `results/stretch/draft_review.json`, usage tại `results/llm_usage.jsonl` có chi phí 0 USD. S6 ghi năm tín hiệu tại `observability.json`, S7 ghi cả input và kết quả HOLD tại `training_gate.json`, S8 ghi bốn quyết định và bốn audit tại `erasure_plan.json`. S9 ghi thay đổi đơn vị major và tỷ lệ trung vị 1000 tại `unit_drift.json`; S10 ghi RACI và hạn phản hồi tại `escalation.json`; S13 xuất `quality_warn.prom` và `quality_hold.prom`, được parser Prometheus đọc lại trong test. Các tệp vừa nêu đều nằm trong `results/stretch/`.

Chạy lại từ thư mục repo, sau khi kích hoạt `.venv`: đặt `LLM_MODE=mock`, chạy `python -m stretch.draft_contract --bonus-evidence`, rồi lệnh test trong `stretch/README.md`. Bộ kiểm toàn bộ vẫn là `python run.py test`; không sửa test hoặc fixture để lấy điểm.
