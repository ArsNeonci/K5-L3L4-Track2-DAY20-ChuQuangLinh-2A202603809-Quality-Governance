# Phần mở rộng

Từ thư mục repo, trong môi trường `.venv` đã kích hoạt, chạy PowerShell:

```powershell
$env:PYTHONUTF8 = "1"
$env:LLM_MODE = "mock"
python -m pip install prometheus-client==0.26.0
python -m stretch.draft_contract --bonus-evidence
python -m pytest tests/stretch/test_s5_draft.py tests/stretch/test_s6_s8.py tests/stretch/test_s9_s10.py tests/stretch/test_s11_s14.py -q -k 's5 or s6 or s7 or s8 or s9 or s10 or s13' --junitxml=results/stretch/bonus_tests.xml
```

Kỳ vọng gói đã chọn có 15 test đạt và không skip. Tham số `-k` chỉ chọn các phần bonus đã triển khai, không thay đổi test; `python run.py test` vẫn chạy toàn bộ bộ kiểm mặc định.

| Phần hoàn thành | Điểm tối đa | Bằng chứng do chương trình sinh |
|---|---:|---|
| S5 | +2 | `results/stretch/draft.odcs.yaml`, `draft_review.json`, `results/llm_usage.jsonl` |
| S6 | +2 | `results/stretch/observability.json` |
| S7 | +1 | `results/stretch/training_gate.json` (có input tổng hợp và kết quả) |
| S8 | +2 | `results/stretch/erasure_plan.json` (actions và audit) |
| S9 | +1 | `results/stretch/unit_drift.json` |
| S10 | +1 | `results/stretch/escalation.json` |
| S13 | +1 | `results/stretch/quality_warn.prom`, `quality_hold.prom` |

JUnit của gói là `results/stretch/bonus_tests.xml`. Chạy lại S5 sẽ nối thêm một lượt mock chi phí 0 vào usage log, không xóa lịch sử. S8 chỉ lập kế hoạch, chưa thực thi xóa. S13 đã có hàm PUT loopback nhưng không cần và chưa chạy Pushgateway. Chưa cài lịch retention hoặc chạy workflow GitHub.

Cách kiểm và tính điểm đầy đủ ở [STRETCH](../docs/STRETCH.md).

| Mã | Lệnh hoặc điểm vào | Bằng chứng |
|---|---|---|
| S1 | `uv sync --locked --extra gx`, sau đó `python -m pytest tests/stretch/test_s1_gx.py` | GX Checkpoint so với Q03–Q05 |
| S2 | `python stretch/dcc_parity.py` | `results/stretch/dcc_parity.json` và ba tệp JUnit |
| S3 | `opa test policy/`, sau đó `python -m pytest tests/stretch/test_s3_opa_parity.py` | Quyết định Rego khớp PDP Python |
| S4 | `python run.py up`, `python stretch/replay_lineage.py`, `python run.py down` | `results/stretch/marquez_jobs.json` |
| S5 | `python stretch/draft_contract.py` | Báo cáo bốn lỗi và log chi phí chế độ mock |
| S6 | `volume.volume_check`, `freshness_check`, `baseline_band`, `distribution_check`, `slo_check` | Năm tín hiệu quan sát Ch5: volume, freshness, dải nền, phân phối và SLO |
| S7 | `training_gate.check_training` | ID feature đến sau giờ dự báo và đơn trùng split |
| S8 | `python stretch/erasure.py` | Kế hoạch xoá theo tài sản dẫn xuất |
| S9 | `unit_drift.classify_unit_change`, `unit_drift.unit_drift_check` | Đổi đơn vị major và tỷ lệ trung vị |
| S10 | `escalation.validate_raci`, `escalation.escalation_decision` | Một A, người quyết định và hạn phản hồi |
| S11 | `orchestrated_lineage.dag_run_events`, `derive_task_graph` | Sự kiện DAG/task có ParentRunFacet và đồ thị task |
| S12 | `training_lineage.training_run_record`, `training_event`, `log_to_mlflow` | Tag `lineage.*`, dataset input và facet `mlflow` |
| S13 | `quality_metrics.render_metrics`, `push_metrics` | Text exposition Prometheus, tùy chọn Pushgateway |
| S14 | `retention.contract_retention_days`, `retention_plan`, `dsar_deadlines` | Kế hoạch retention và hạn DSAR |

`ol_facets.py` là helper có sẵn để kiểm facet parent và jobType theo schema đã vendor.
