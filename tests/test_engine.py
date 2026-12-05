import datetime as dt
import os
import tempfile
import unittest
from zoneinfo import ZoneInfo

from engine import queue
from engine.instagram import InstagramClient, InstagramError

TZ = "America/Sao_Paulo"


def at(h, m=0, day=5):
    return dt.datetime(2026, 12, day, h, m, tzinfo=ZoneInfo(TZ))


def row(**kw):
    base = {"id": "1", "data": "2026-12-05", "hora": "19:00", "imagem": "a.jpg",
            "legenda": "Texto #iphone", "status": "Aprovado", "post_id": "", "erro": ""}
    base.update(kw)
    return base


class QueueTests(unittest.TestCase):
    def test_only_approved_and_on_time(self):
        rows = [row(id="1"), row(id="2", status="Rascunho"), row(id="3", hora="21:00")]
        due, missed = queue.due_rows(rows, at(19, 10), TZ, 6)
        self.assertEqual([r["id"] for r in due], ["1"])
        self.assertEqual(missed, [])

    def test_too_late_is_missed_not_posted(self):
        due, missed = queue.due_rows([row()], at(19) + dt.timedelta(hours=7), TZ, 6)
        self.assertEqual(due, [])
        self.assertEqual(len(missed), 1)

    def test_csv_roundtrip_keeps_multiline_caption(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "posts.csv")
            r = row(legenda="Linha 1\n\nLinha 2, com vírgula e \"aspas\"")
            queue.save(p, [r])
            self.assertEqual(queue.load(p)[0]["legenda"], r["legenda"])

    def test_validation_blocks_placeholders_and_missing_image(self):
        with tempfile.TemporaryDirectory() as d:
            problems = queue.validate(row(legenda="Valor: [PREÇO]"), d)
            self.assertTrue(any("colchetes" in p for p in problems))
            self.assertTrue(any("não encontrada" in p for p in problems))
            open(os.path.join(d, "a.jpg"), "wb").write(b"x")
            self.assertEqual(queue.validate(row(), d), [])

    def test_png_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(queue.validate(row(imagem="a.png"), d))


class FakeResp:
    def __init__(self, data, status=200):
        self._d, self.status_code = data, status

    def json(self):
        return self._d


class FakeSession:
    def __init__(self, statuses):
        self.statuses, self.calls = list(statuses), []

    def post(self, url, **kw):
        self.calls.append(("POST", url))
        return FakeResp({"id": "CONT1"} if url.endswith("/media") else {"id": "MEDIA9"})

    def get(self, url, **kw):
        self.calls.append(("GET", url))
        return FakeResp({"status_code": self.statuses.pop(0)})


class ClientTests(unittest.TestCase):
    def test_full_flow_waits_then_publishes(self):
        s = FakeSession(["IN_PROGRESS", "FINISHED"])
        c = InstagramClient("123", "tok", session=s, sleep=lambda x: None)
        self.assertEqual(c.post_image("https://x/a.jpg", "oi"), "MEDIA9")
        self.assertEqual([m for m, _ in s.calls], ["POST", "GET", "GET", "POST"])

    def test_error_status_raises(self):
        c = InstagramClient("123", "tok", session=FakeSession(["ERROR"]), sleep=lambda x: None)
        with self.assertRaises(InstagramError):
            c.post_image("https://x/a.jpg", "oi")


if __name__ == "__main__":
    unittest.main()
