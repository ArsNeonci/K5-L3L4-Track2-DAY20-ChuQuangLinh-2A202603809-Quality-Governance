import argparse
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.contracts import load_contract
from lib.io import canonical, read_json, read_jsonl, write_json, write_text
from lib.llm import draft
from lib.paths import CONTRACTS, DATA, FIXTURES, RESULTS, SCHEMAS
from stretch.draft_review import review


def run(out):
    """Nhận thư mục results cần ghi bản nháp, đối chiếu và usage.
    Trả danh sách vấn đề từ bản nháp so với hợp đồng chuẩn.
    Xử lý YAML sai hoặc YAML bọc trong code fence. Mặc định mock.
    Mẫu tối đa 50 lần nhận cho bản nháp mock có 4 sai lệch.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và B-M1 s97.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fields = ("status", "amount_vnd", "currency", "event_at")
    samples = [{key: row.get("after", {}).get(key) for key in fields}
               for row in read_jsonl(DATA / "integration/order_events.jsonl")[:50]]
    messages = [
        {"role": "system", "content": "Soạn bản nháp ODCS 3.2.0 YAML từ mẫu tổng hợp, không tự phê duyệt. "
         "Dùng apiVersion v3.2.0, kind DataContract, id, version và schema là danh sách object có name, "
         "properties; mỗi property có name, logicalType, required; enum là danh sách {value: ...}; "
         "khóa dùng primaryKey, primaryKeyPosition; nhãn dùng classification. Chỉ trả YAML."},
        {"role": "user", "content": "Dữ liệu đã lọc trường (tối đa 50 lần nhận): " + canonical(samples)},
    ]
    reply = draft(messages, out)
    text = reply.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            text = "\n".join(lines[1:-1])
    write_text(out / "stretch/draft.odcs.yaml", text + "\n")
    try:
        document = yaml.safe_load(text)
        validator = Draft202012Validator(read_json(SCHEMAS / "odcs-subset-3.2.0.json"))
        if not validator.is_valid(document):
            raise ValueError("Dự thảo không qua schema ODCS subset của lab")
        if (not isinstance(document, dict) or document.get("apiVersion") != "v3.2.0"
                or document.get("kind") != "DataContract" or not isinstance(document.get("id"), str)
                or not isinstance(document.get("version"), str)):
            raise ValueError("Không phải tài liệu ODCS dự thảo")
        schema = document.get("schema")
        if not isinstance(schema, list) or not schema:
            raise ValueError("Thiếu schema")
        for table in schema:
            if (not isinstance(table, dict) or not isinstance(table.get("name"), str)
                    or not isinstance(table.get("properties"), list) or not table["properties"]):
                raise ValueError("Schema không có danh sách property")
            names = set()
            for column in table["properties"]:
                if (not isinstance(column, dict) or not isinstance(column.get("name"), str)
                        or not isinstance(column.get("logicalType"), str) or column["name"] in names):
                    raise ValueError("Property sai cấu trúc hoặc trùng tên")
                names.add(column["name"])
        issues = review(document, load_contract(CONTRACTS / "orders.odcs.yaml"),
                        load_contract(CONTRACTS / "customers.odcs.yaml"))
    except (yaml.YAMLError, ValueError, TypeError, KeyError, AttributeError):
        issues = ["INVALID_DRAFT"]
    write_json(out / "stretch/draft_review.json", {"issues": issues, "sample_count": len(samples),
                                                 "sample_fields": list(fields)})
    return issues


def write_bonus_evidence(out):
    from stretch.erasure import erasure_plan
    from stretch.escalation import escalation_decision, validate_raci
    from stretch.quality_metrics import render_metrics
    from stretch.training_gate import check_training
    from stretch.unit_drift import classify_unit_change, unit_drift_check
    from stretch.volume import baseline_band, distribution_check, freshness_check, slo_check, volume_check

    out = Path(out)
    issues = run(out)
    signals = read_json(FIXTURES / "s6/signals.json")
    fresh, volume, distribution, slo = (signals[key] for key in ("freshness", "volume", "distribution", "slo"))
    write_json(out / "stretch/observability.json", {
        "volume": volume_check(1000, volume["observed"]),
        "freshness": freshness_check(**fresh),
        "baseline_band": baseline_band(volume["history"], volume["observed"]),
        "distribution": distribution_check(distribution["history"], distribution["observed"]),
        "slo": slo_check(**slo),
    })
    # Dữ liệu tổng hợp giống tình huống công khai S7, lưu input để kiểm lại kết luận.
    cutoff = "2026-12-03T02:00:00Z"
    rows = [dict(order_id="O-1", split="train", feature_id="late", prediction_at=cutoff,
                 available_at="2026-12-03T02:00:01Z"),
            dict(order_id="O-1", split="test", feature_id="ok", prediction_at=cutoff,
                 available_at=cutoff)]
    write_json(out / "stretch/training_gate.json", {"input": rows, "result": check_training(rows)})
    graph = read_json(FIXTURES / "s8/asset_graph.json")
    write_json(out / "stretch/erasure_plan.json", erasure_plan(
        graph["assets"], graph["source"], effective_date=graph["effective_date"]))
    units = read_json(FIXTURES / "s9/contracts.json")
    write_json(out / "stretch/unit_drift.json", {
        "changes": classify_unit_change(units["base"], units["candidate"]),
        "runtime": unit_drift_check(units["baseline_values"], units["observed_values"]),
    })
    charter = read_json(FIXTURES / "s10/charter.json")
    write_json(out / "stretch/escalation.json", {
        "raci": validate_raci(charter["change_raci"]),
        "incident": escalation_decision(charter["incident"], charter),
    })
    metrics = read_json(FIXTURES / "s13/quality.json")
    for action in ("WARN", "HOLD"):
        write_text(out / f"stretch/quality_{action.lower()}.prom",
                   render_metrics(metrics["rules"], action, metrics["finished_at"]))
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="So bản nháp ODCS với hợp đồng chuẩn")
    parser.add_argument("--out", type=Path, default=RESULTS)
    parser.add_argument("--bonus-evidence", action="store_true", help="Sinh bằng chứng S5–S10 và S13")
    args = parser.parse_args()
    print("\n".join(write_bonus_evidence(args.out) if args.bonus_evidence else run(args.out)))
