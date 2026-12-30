import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from question_bank.models import Chapter, Question, Subtopic

from .models import Attempt, Enquiry, GrandTest, Promo

URL = "/api/mobile/v1/"


class StudentZoneTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        n = 0
        cls.chapters = {}
        for subject in ("physics", "chemistry", "biology"):
            for c in range(2):
                ch = Chapter.objects.create(subject=subject, level=11, name=f"{subject} chapter {c}")
                cls.chapters.setdefault(subject, []).append(ch)
                for t in range(2):
                    top = Subtopic.objects.create(chapter=ch, name=f"topic {c}{t}")
                    for i in range(30):
                        n += 1
                        Question.objects.create(subtopic=top, difficulty=("easy", "moderate", "hard")[i % 3], correct_option=1 + i % 4,
                                                question_kind="assertion-reason" if i % 5 == 0 else "mcq", fingerprint=f"s{n}",
                                                structured={"type": "mcq", "stem": f"Question {n}", "options": ["A", "B", "C", "D"], "hint": "Because", "diagrams": []})
        # A level-bank chapter must never appear in student tests.
        lvl = Chapter.objects.create(subject="physics", level=11, name="physics chapter 0", track="neet")
        Question.objects.create(subtopic=Subtopic.objects.create(chapter=lvl, name="x"), difficulty="easy", correct_option=1,
                                fingerprint="lvl", structured={"type": "mcq", "stem": "Level", "options": ["A", "B", "C", "D"], "hint": "", "diagrams": []})

    def post(self, action, data, token=None):
        h = {"HTTP_AUTHORIZATION": "Bearer " + token} if token else {}
        return self.client.post(URL + action + "/", json.dumps(data), content_type="application/json", **h)

    def get(self, action, token, **query):
        return self.client.get(URL + action + "/", query, HTTP_AUTHORIZATION="Bearer " + token)

    def student(self, username="ravi"):
        r = self.post("student-register", {"name": "Ravi Kumar", "username": username, "password": "Strong-pass-123",
                                           "email": username + "@example.com", "exam": "neet", "phone": "98765 43210"})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["role"], "student")
        return r.json()["token"]

    def test_register_login_and_role(self):
        token = self.student()
        self.assertEqual(self.get("me", token).json()["role"], "student")
        r = self.client.post(URL + "login/", json.dumps({"username": "ravi", "password": "Strong-pass-123"}), content_type="application/json")
        self.assertEqual(r.json()["role"], "student")
        self.assertEqual(self.post("student-register", {"name": "X Y", "username": "other", "password": "Strong-pass-123",
                                                        "email": "RAVI@example.com", "exam": "neet"}).status_code, 400)

    def test_teacher_tools_closed_to_students_and_student_tools_to_teachers(self):
        token = self.student()
        self.assertEqual(self.get("history", token).status_code, 403)
        self.assertEqual(self.get("studio-dashboard", token).status_code, 403)
        self.assertEqual(self.get("catalog", token).status_code, 200)
        teacher = get_user_model().objects.create_user("teach", password="Strong-pass-123")
        r = self.client.post(URL + "login/", json.dumps({"username": "teach", "password": "Strong-pass-123"}), content_type="application/json")
        self.assertEqual(r.json()["role"], "teacher")
        self.assertEqual(self.get("student-home", r.json()["token"]).status_code, 403)

    def test_custom_test_flow_hides_answers_and_scores(self):
        token = self.student()
        ch = self.chapters["physics"][0]
        r = self.post("student-start", {"mode": "custom", "subject": "physics", "chapters": [ch.pk], "count": 12,
                                        "levels": ["easy", "moderate"], "kinds": ["mcq"]}, token)
        self.assertEqual(r.status_code, 201, r.content)
        attempt = Attempt.objects.get(pk=r.json()["id"])
        self.assertEqual(len(attempt.question_ids), 12)
        rows = Question.objects.filter(pk__in=attempt.question_ids)
        self.assertTrue(all(q.subtopic.chapter_id == ch.pk and q.difficulty != "hard" and q.question_kind == "mcq" for q in rows))
        # Spread over both topics of the chapter.
        self.assertEqual(rows.values("subtopic").distinct().count(), 2)
        page = self.get("student-questions", token, id=str(attempt.pk), start="0").json()
        self.assertEqual(len(page["questions"]), 10)
        self.assertNotIn("answer", page["questions"][0])
        self.assertNotIn("hint_blocks", page["questions"][0])
        self.assertEqual(self.get("student-questions", token, id=str(attempt.pk), review="1").status_code, 400)
        key = attempt.answer_key
        ids = [str(x) for x in attempt.question_ids]
        answers = {ids[0]: key[ids[0]], ids[1]: key[ids[1]] % 4 + 1, ids[2]: 9}
        res = self.post("student-submit", {"id": str(attempt.pk), "answers": answers, "times": {ids[0]: 30}, "seconds": 100}, token).json()
        self.assertEqual((res["correct"], res["wrong"], res["skipped"], res["score"]), (1, 1, 10, 3))
        self.assertEqual(res["max_score"], 48)
        again = self.post("student-submit", {"id": str(attempt.pk), "answers": {}, "seconds": 5}, token).json()
        self.assertEqual(again["score"], 3)
        review = self.get("student-questions", token, id=str(attempt.pk), review="1").json()["questions"][0]
        self.assertEqual(review["answer"], key[ids[0]])
        self.assertIn("hint_blocks", review)
        # The wrong one comes back in Mistake replay only when there are 3+ mistakes.
        self.assertEqual(self.post("student-start", {"mode": "replay"}, token).status_code, 400)

    def test_mock_daily_weak_and_home(self):
        token = self.student()
        r = self.post("student-start", {"mode": "mock"}, token)
        self.assertEqual(r.status_code, 201, r.content)
        attempt = Attempt.objects.get(pk=r.json()["id"])
        self.assertEqual(len(attempt.question_ids), 180)
        self.assertFalse(Question.objects.filter(pk__in=attempt.question_ids, subtopic__chapter__track="neet").exists())
        self.assertEqual(attempt.time_limit, 200 * 60)
        d1 = self.post("student-start", {"mode": "daily"}, token).json()
        d2 = self.post("student-start", {"mode": "daily"}, token).json()
        self.assertEqual(d1["id"], d2["id"])
        self.assertEqual(d1["count"], 10)
        wrong = {str(pk): attempt.answer_key[str(pk)] % 4 + 1 for pk in attempt.question_ids[:40]}
        self.post("student-submit", {"id": str(attempt.pk), "answers": wrong, "seconds": 600}, token)
        home = self.get("student-home", token).json()
        self.assertEqual(home["totals"]["tests"], 1)
        self.assertTrue(home["weak"])
        self.assertEqual(home["streak"]["days"], 1)
        self.assertEqual(home["mistakes"], 40)
        self.assertEqual(len(home["promos"]), Promo.objects.filter(active=True).count())
        self.assertEqual(self.post("student-start", {"mode": "weak"}, token).status_code, 201)
        self.assertEqual(self.post("student-start", {"mode": "replay"}, token).status_code, 201)

    def test_grand_test_window_rank_and_enquiry(self):
        token = self.student()
        other = self.student("sita")
        now = timezone.now()
        test = GrandTest.objects.create(title="NEET Grand Test 1", exam="neet", starts_at=now - timedelta(minutes=5),
                                        ends_at=now + timedelta(hours=4), duration_minutes=200, published=True)
        from . import engine
        test.question_ids = engine.mock_ids("neet")
        test.save()
        lists = self.get("student-grand", token).json()
        self.assertEqual(len(lists["live"]), 1)
        a = self.post("student-grand-start", {"id": test.pk}, token).json()
        self.assertEqual(self.post("student-grand-start", {"id": test.pk}, token).json()["id"], a["id"])
        b = self.post("student-grand-start", {"id": test.pk}, other).json()
        key = Attempt.objects.get(pk=a["id"]).answer_key
        res = self.post("student-submit", {"id": a["id"], "answers": {k: v for k, v in list(key.items())[:10]}}, token).json()
        self.post("student-submit", {"id": b["id"], "answers": {}}, other)
        self.assertEqual(res["grand"]["rank"], 1)
        self.assertEqual(self.get("student-questions", token, id=a["id"], review="1").status_code, 400)
        self.assertEqual(self.get("student-leaders", token, id=str(test.pk)).status_code, 400)
        r = self.post("student-enquire", {"promo": Promo.objects.first().pk, "phone": "98765-43210"}, token)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Enquiry.objects.count(), 1)

    def test_ready_made_series(self):
        from django.core.cache import cache
        from . import series
        cache.delete("student-series-version")
        series._loaded.clear()
        r = self.client.post(URL + "student-register/", json.dumps({"name": "No Exam", "username": "noexam", "password": "Strong-pass-123",
                                                                    "email": "noexam@example.com"}), content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        token = r.json()["token"]
        body = self.get("student-series", token).json()
        cat = body["catalogue"]
        self.assertEqual(cat["exam"], "neet")
        self.assertNotIn("questions", cat)  # question-bank sizes are never sent to students
        self.assertEqual(cat["mocks"][0]["tests"], 1)  # 120 biology questions give one 90-question mock
        physics = next(s for s in cat["subjects"] if s["key"] == "physics")
        self.assertNotIn("questions", physics)
        self.assertFalse(any("questions" in c or any("questions" in t for t in c["topics"]) for c in physics["chapters"]))
        self.assertEqual(sum(x["tests"] for x in physics["series"] if x["key"] == "subject:physics"), 4)  # 120 physics questions, 30 a test
        self.assertGreater(cat["total"], 40)
        # Same version: the catalogue is not sent again.
        again = self.get("student-series", token, v=body["version"] + ":neet").json()
        self.assertNotIn("catalogue", again)
        ch = physics["chapters"][0]
        self.assertEqual(ch["tests"], {"mix": 3, "easy": 1, "moderate": 1, "hard": 1})
        # Tests of one series never share questions, and a chapter test spreads over its topics.
        t1, t2 = series.test_ids("neet", "subject:physics", 1), series.test_ids("neet", "subject:physics", 2)
        self.assertEqual((len(t1), len(set(t1) & set(t2))), (30, 0))
        self.assertEqual(series.test_ids("neet", "subject:physics", 1), t1)  # fixed address, same questions
        # What each test covers: subject tests by chapter, chapter tests by topic, with the level mix.
        out = self.get("student-outline", token, exam="neet", key="subject:physics").json()
        self.assertEqual(out["version"], body["version"])
        self.assertEqual([t["n"] for t in out["tests"]], list(range(1, physics["series"][0]["tests"] + 1)))
        first = out["tests"][0]
        self.assertEqual((first["questions"], sum(first["levels"]), sum(c for _, c in first["groups"])), (30, 30, 30))
        self.assertTrue({g for g, _ in first["groups"]} <= {c["name"] for c in physics["chapters"]})
        topic_names = {t["name"] for t in ch["topics"]}
        mix = self.get("student-outline", token, exam="neet", key="chapter:%d" % ch["id"], **{"from": "2"}).json()["tests"]
        self.assertEqual(mix[0]["n"], 2)
        self.assertTrue({g for g, _ in mix[0]["groups"]} <= topic_names)
        mock = self.get("student-outline", token, exam="neet", key="mock").json()["tests"]
        self.assertEqual(sum(c for _, c in mock[0]["subjects"]), cat["mocks"][0]["size"])
        self.assertEqual(self.get("student-outline", token, exam="neet", key="nonsense").json()["tests"], [])
        # One question type inside a chapter or a topic: every question is of that type.
        # (Saving re-classifies questions from their text, so the type is set directly here.)
        mine_q = Question.objects.filter(subtopic__chapter_id=ch["id"]).order_by("pk")
        Question.objects.filter(pk__in=[q.pk for k, q in enumerate(mine_q) if k % 4 == 0]).update(question_kind="assertion-reason")
        series.build_index()
        cat = self.get("student-series", token).json()["catalogue"]
        ch = next(c for s in cat["subjects"] if s["key"] == "physics" for c in s["chapters"] if c["id"] == ch["id"])
        self.assertEqual(ch["types"], {"assertion-reason": 2})  # 15 A-R questions: one test of 10 and a last one of 5
        self.assertNotIn("mcq", ch["types"])
        ar = series.test_ids("neet", "ctype:%d:assertion-reason" % ch["id"], 1)
        self.assertEqual(len(ar), 10)
        self.assertFalse(Question.objects.filter(pk__in=ar).exclude(question_kind="assertion-reason").exists())
        self.assertTrue(series.build("neet", "ctype:%d:assertion-reason" % ch["id"], 1)["title"].startswith(ch["name"] + " · Assertion"))
        typed = [t for t in ch["topics"] if t.get("types")]
        if typed:
            tid, kind = typed[0]["id"], next(iter(typed[0]["types"]))
            ids = series.test_ids("neet", "ttype:%d:%s" % (tid, kind), 1)
            self.assertFalse(Question.objects.filter(pk__in=ids).exclude(subtopic_id=tid).exists())
        with self.assertRaises(ValueError):
            series.parse("ctype:%d:mcq" % ch["id"], "neet")
        topics_out = self.get("student-outline", token, exam="neet", key="ctype:%d:assertion-reason" % ch["id"]).json()["tests"]
        self.assertTrue({g for g, _ in topics_out[0]["groups"]} <= topic_names)
        key = "chapter:%d:hard" % ch["id"]
        r = self.post("student-start", {"mode": "series", "key": key, "n": 1}, token)
        self.assertEqual(r.status_code, 201, r.content)
        a = Attempt.objects.get(pk=r.json()["id"])
        self.assertEqual(a.kind, "series")
        self.assertTrue(Question.objects.filter(pk__in=a.question_ids).exclude(difficulty="hard").count() == 0)
        self.assertEqual(Question.objects.filter(pk__in=a.question_ids).values("subtopic").distinct().count(), 2)
        self.assertEqual(self.post("student-start", {"mode": "series", "key": key, "n": 1}, token).json()["id"], str(a.pk))  # resume
        self.post("student-submit", {"id": str(a.pk), "answers": {}}, token)
        prog = self.get("student-series", token).json()["progress"]
        self.assertEqual(prog[key]["1"][:2], [str(a.pk), True])
        self.assertEqual(self.post("student-start", {"mode": "series", "key": key, "n": 1}, token).json()["id"], str(a.pk))
        retake = self.post("student-start", {"mode": "series", "key": key, "n": 1, "retake": True}, token)
        self.assertEqual(retake.status_code, 201)
        self.assertNotEqual(retake.json()["id"], str(a.pk))
        mock = self.post("student-start", {"mode": "series", "key": "mock", "n": 1}, token).json()
        self.assertEqual(mock["count"], 180)
        speed = self.post("student-start", {"mode": "series", "key": "speed:biology", "n": 1}, token).json()
        self.assertEqual((speed["count"], speed["time_limit"]), (10, round(10 * 67 * .6)))
        for bad in ({"key": "subject:mathematics", "n": 1}, {"key": key, "n": 99}, {"key": "nope", "n": 1}, {"key": "topic:x", "n": 1},
                    {"key": "type:physics:mcq", "n": 1}, {"key": key, "n": "1"}, {"key": "mock", "n": 2}):
            self.assertEqual(self.post("student-start", {"mode": "series", **bad}, token).status_code, 400, bad)
