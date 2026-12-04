"""S13: xuất kết quả chất lượng thành metric Prometheus (Track 5 / Module 6: Prometheus + Grafana).

Job batch không sống đủ lâu để Prometheus scrape, nên mẫu chuẩn là đẩy lên Pushgateway
rồi Prometheus scrape Pushgateway với honor_labels: true. Bài này viết định dạng text exposition
bằng tay để hiểu nó; khi làm thật có thể dùng prometheus-client (CollectorRegistry + push_to_gateway).
"""
from math import isfinite
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from lib.clock import parse_utc

ACTION_LEVEL = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}


def _escape(value):
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def render_metrics(rules: list, batch_action: str, finished_at: str) -> str:
    """Nhận kết quả luật [{"rule_id", "dimension", "pass_rate" (0–100 hoặc None), "eligible_count"}],
    hành động của batch (PASS/WARN/QUARANTINE/HOLD) và mốc kết thúc UTC "...Z".
    Trả văn bản text exposition 0.0.4, mỗi họ metric có dòng # HELP và # TYPE gauge:
    - n20_quality_rule_pass_ratio{dimension,rule_id}: pass_rate / 100, làm tròn 4 chữ số.
      Luật có pass_rate None (không có hàng đủ điều kiện) thì bỏ qua, không phát NaN.
    - n20_quality_rule_eligible_rows{dimension,rule_id}: eligible_count (mọi luật).
    - n20_quality_batch_action_level: theo ACTION_LEVEL.
    - n20_quality_last_success_timestamp_seconds: epoch giây của finished_at, chỉ khi batch PASS hoặc WARN.
    Nhãn sắp theo tên; giá trị nhãn thoát \\ thành \\\\, " thành \\" và xuống dòng thành \\n.
    Mẫu trong cùng họ sắp theo rule_id. Văn bản kết thúc bằng một ký tự xuống dòng.
    """
    if batch_action not in ACTION_LEVEL:
        raise ValueError("Action không hợp lệ")
    epoch = parse_utc(finished_at).timestamp()
    rules = sorted(rules, key=lambda row: row["rule_id"])
    ratios, counts = [], []
    for rule in rules:
        labels = '{dimension="' + _escape(rule["dimension"]) + '",rule_id="' + _escape(rule["rule_id"]) + '"}'
        count = rule["eligible_count"]
        if type(count) is not int or count < 0:
            raise ValueError("Số đơn vị đủ điều kiện phải là số nguyên không âm")
        counts.append((labels, count))
        rate = rule["pass_rate"]
        if rate is not None:
            if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not isfinite(rate) or not 0 <= rate <= 100:
                raise ValueError("Pass rate phải nằm trong [0,100] hoặc None")
            ratios.append((labels, round(rate / 100, 4)))
    families = [
        ("n20_quality_rule_pass_ratio", "Fraction of eligible units passing the rule.", ratios),
        ("n20_quality_rule_eligible_rows", "Number of eligible units for each rule.", counts),
        ("n20_quality_batch_action_level", "Batch action severity from zero to three.", [("", ACTION_LEVEL[batch_action])]),
    ]
    if batch_action in {"PASS", "WARN"}:
        families.append(("n20_quality_last_success_timestamp_seconds", "Unix time of the successful batch.", [("", epoch)]))
    lines = []
    for name, help_text, samples in families:
        lines.extend([f"# HELP {name} {help_text}", f"# TYPE {name} gauge"])
        lines.extend(f"{name}{labels} {value}" for labels, value in samples)
    return "\n".join(lines) + "\n"


def push_metrics(text: str, gateway_url: str, job: str = "n20_quality") -> int:
    """Tùy chọn, cần Pushgateway (compose profile obs). Gửi PUT {gateway_url}/metrics/job/{job}
    với Content-Type "text/plain; version=0.0.4". Trả mã HTTP. Chỉ chạy với địa chỉ 127.0.0.1.
    """
    parts = urlsplit(gateway_url)
    if (parts.scheme != "http" or parts.hostname != "127.0.0.1" or parts.username
            or parts.password or parts.query or parts.fragment):
        raise ValueError("Pushgateway phải là HTTP 127.0.0.1 không có thông tin đăng nhập")

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    request = Request(gateway_url.rstrip("/") + "/metrics/job/" + quote(job, safe=""),
                      data=text.encode("utf-8"), method="PUT",
                      headers={"Content-Type": "text/plain; version=0.0.4"})
    with build_opener(NoRedirect()).open(request, timeout=10) as response:
        return response.status
