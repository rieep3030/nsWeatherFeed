import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import current
import feed

NOW = datetime.fromisoformat("2026-12-18T10:45:00+09:00")
OBSERVED = datetime.fromisoformat("2026-12-18T10:40:00+09:00")


def parse(raw):
    files = {}
    for part in raw.decode().split("\x1c")[:-1]:
        header, body = part.split("\x1d")
        name, count, keys, end = header.split("\x1e")
        rows = [row.split("\x1f") for row in body.split("\x1e")[:-1]]
        assert end == "" and len(rows) == int(count)
        files[name] = [dict(zip(keys.split("\x1f"), row, strict=True)) for row in rows]
    return files


class CurrentTests(unittest.TestCase):
    def test_wire_format(self):
        data = {loc["station"]: {"temp": [10.5, 0]} for loc in feed.LOCATIONS}
        data["44132"] = {"temp": [-0.3, 0]}
        data["88837"] = {"temp": [None, 5]}
        del data["14163"]
        data["91197"] = {"humidity": [60, 0]}
        raw = current.generate(OBSERVED, data, NOW)
        self.assertTrue(raw.endswith(b"\x1e\x1c\0"))
        files = parse(raw)
        self.assertEqual(files["meta"][0]["updated"], "2026-12-18T01:45:00.000Z")
        rows = files["jma.go.jp/amedas"]
        self.assertEqual([r["officeCode"] for r in rows], [loc["office"] for loc in feed.LOCATIONS])
        by_station = {r["station"]: r for r in rows}
        self.assertEqual(by_station["44132"], {
            "officeCode": "130000", "name": "東京", "station": "44132",
            "date": "2026-12-18T01:40:00.000Z", "temp": "-0.3"})
        self.assertEqual(by_station["19432"]["temp"], "10.5")
        for missing in ("88837", "14163", "91197"):
            self.assertEqual(by_station[missing]["temp"], "")

    def test_failed_build_keeps_previous_file(self):
        def failing():
            raise OSError("network down")

        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "current"
            output.write_bytes(b"previous")
            with self.assertRaises(OSError):
                current.build(output, failing)
            self.assertEqual(output.read_bytes(), b"previous")


if __name__ == "__main__":
    unittest.main()
