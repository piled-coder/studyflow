import tempfile
import unittest
from pathlib import Path
from studyflow.db import StudyFlowDB

class StudyFlowDBTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=StudyFlowDB(Path(self.temp.name)/"test.db")
    def tearDown(self):
        self.temp.cleanup()
    def test_subject_task_and_dashboard(self):
        sid=self.db.add_subject("Physics","#112233")
        tid=self.db.add_task("Revise optics",sid,"2027-01-10","high")
        data=self.db.dashboard()
        self.assertEqual(data["subjects"][0]["name"],"Physics")
        self.assertEqual(data["tasks"][0]["id"],tid)
        self.assertEqual(data["tasks"][0]["subject_name"],"Physics")
        self.assertEqual(data["task_totals"]["pending"],1)
    def test_complete_and_delete(self):
        tid=self.db.add_task("Read chapter")
        self.assertTrue(self.db.complete_task(tid))
        self.assertEqual(self.db.dashboard()["task_totals"]["completed"],1)
        self.assertTrue(self.db.delete_task(tid))
        self.assertFalse(self.db.delete_task(tid))
    def test_exam_and_study_session(self):
        sid=self.db.add_subject("Mathematics")
        self.db.add_exam("Internal exam","2027-01-15",sid)
        self.db.add_session(45,sid,"Calculus practice","2026-12-29")
        data=self.db.dashboard()
        self.assertEqual(data["exams"][0]["title"],"Internal exam")
        self.assertEqual(data["study_minutes"],45)
        self.assertEqual(data["sessions"][0]["note"],"Calculus practice")
    def test_invalid_values(self):
        for action in (
            lambda:self.db.add_subject(" "),
            lambda:self.db.add_task("Task",due_date="not-a-date"),
            lambda:self.db.add_exam("Exam",""),
            lambda:self.db.add_session(0),
        ):
            with self.assertRaises(ValueError): action()
    def test_duplicate_subject_rejected(self):
        self.db.add_subject("Chemistry")
        with self.assertRaises(Exception): self.db.add_subject("Chemistry")

if __name__=="__main__":
    unittest.main()
