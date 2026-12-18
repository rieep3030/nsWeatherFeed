"""気象庁アメダスの最新観測から各地点の現在気温を取り出し、weather と同じ区切り形式で出力する。"""
import json
from datetime import datetime, timezone
from urllib.request import urlopen

from feed import LOCATIONS, ROOT, table, utc

BASE = "https://www.jma.go.jp/bosai/amedas/data"


def temperature(observation):
    """観測値の気温を文字列で返す。地点・要素・値が無ければ欠測として空欄にする。"""
    value = (observation or {}).get("temp")
    if not value or value[0] is None:
        return ""
    return str(value[0])


def generate(observed, data, now):
    rows = [[loc["office"], loc["name"], loc["station"], utc(observed),
             temperature(data.get(loc["station"]))] for loc in LOCATIONS]
    files = [table("meta", "updated contact", [[utc(now), ""]]),
             table("jma.go.jp/amedas", "officeCode name station date temp", rows)]
    return ("".join(files) + "\0").encode("utf-8")


def fetch():
    with urlopen(f"{BASE}/latest_time.txt", timeout=20) as response:
        observed = datetime.fromisoformat(response.read().decode("ascii").strip())
    with urlopen(f"{BASE}/map/{observed.strftime('%Y%m%d%H%M%S')}.json", timeout=20) as response:
        return observed, json.load(response)


def build(output, loader=fetch):
    observed, data = loader()
    payload = generate(observed, data, datetime.now(timezone.utc))
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".tmp")
    temp.write_bytes(payload)
    temp.replace(output)


if __name__ == "__main__":
    build(ROOT / "public" / "current")
