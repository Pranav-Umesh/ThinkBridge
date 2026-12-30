import os, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend import main as m

class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        m.DB=Path(self.temp.name)/"test.sqlite"
        m.init_db()
        self.coach=TestClient(m.app); self.learner=TestClient(m.app); self.other=TestClient(m.app)
        self.register(self.coach,"coach","coach")
        self.register(self.learner,"learner","learner")
        self.register(self.other,"other","learner")
    def tearDown(self):
        self.coach.close(); self.learner.close(); self.other.close(); self.temp.cleanup()
    def register(self,c,name,role):
        r=c.post("/api/register",json={"name":name,"email":name+"@example.test","password":"testing123!","role":role})
        self.assertEqual(r.status_code,200,r.text)
        self.assertIn("httponly",r.headers["set-cookie"].lower())
    def plan(self,skill="evidence"):
        r=self.coach.post("/api/plans",json={"skill":skill,"domain":"work"})
        self.assertEqual(r.status_code,200,r.text)
        return r.json()
    def joined(self):
        p=self.plan()
        r=self.learner.post("/api/join",json={"code":p["invite_code"]})
        self.assertEqual(r.status_code,200,r.text)
        return p
    def assess(self,p,phase,answers=None):
        return self.learner.post(f"/api/plans/{p['id']}/assessment/{phase}",json={"answers":answers or {k:"My private response with several individual words." for k in m.RUBRIC}})
    def test_complete_two_role_workflow(self):
        p=self.joined(); pid=p["id"]
        self.assertEqual(self.assess(p,"post").status_code,409)
        self.assertEqual(self.assess(p,"baseline").status_code,200)
        self.assertEqual(self.assess(p,"baseline").status_code,409)
        unused=set(m.SKILLS["evidence"]["questions"])
        for step in range(1,4):
            p_detail=self.learner.get(f"/api/plans/{pid}").json()
            current=p_detail["exercises"][-1]
            self.assertEqual(current["step"],step)
            self.assertIn(current["question"],unused);unused.remove(current["question"])
            r=self.learner.post(f"/api/plans/{pid}/exercise/{step}",json={"response":"PRIVATE SENTINEL " + "reason "*20})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(self.learner.post(f"/api/plans/{pid}/exercise/{step}",json={"response":"Again"}).status_code,409)
        self.assertEqual(self.assess(p,"post").status_code,200)
        coach=self.coach.get(f"/api/plans/{pid}").json()
        self.assertEqual(coach["stage"],"Complete")
        self.assertEqual(coach["completed"],3)
        self.assertEqual(sum(coach["scores"]["post"].values()),5)
        self.assertTrue(all(x["within_skill"] for x in coach["intent_checks"]))
        for field in ("answers","exercises","scenarios","learner_id"):
            self.assertNotIn(field,coach)
        self.assertNotIn("PRIVATE SENTINEL",json.dumps(coach))
        self.assertIn("PRIVATE SENTINEL",self.learner.get(f"/api/plans/{pid}").text)
    def test_access_control(self):
        p=self.joined(); pid=p["id"]
        self.assertEqual(self.other.get(f"/api/plans/{pid}").status_code,404)
        self.assertEqual(self.other.delete(f"/api/plans/{pid}").status_code,404)
        self.assertEqual(self.other.post(f"/api/plans/{pid}/assessment/baseline",json={"answers":{}}).status_code,422)
        self.assertEqual(self.other.post(f"/api/plans/{pid}/assessment/baseline",json={"answers":{k:"test" for k in m.RUBRIC}}).status_code,404)
        self.assertEqual(self.learner.post("/api/plans",json={"skill":"evidence","domain":"work"}).status_code,403)
        self.assertEqual(self.coach.post("/api/join",json={"code":p["invite_code"]}).status_code,403)
        self.assertEqual(self.coach.post(f"/api/plans/{pid}/assessment/baseline",json={"answers":{}}).status_code,403)
    def test_invitation_one_claim(self):
        p=self.joined()
        self.assertEqual(self.other.post("/api/join",json={"code":p["invite_code"]}).status_code,409)
        self.assertEqual(self.learner.post("/api/join",json={"code":p["invite_code"]}).status_code,200)
        self.assertIsNone(self.coach.get(f"/api/plans/{p['id']}").json()["invite_code"])
    def test_structured_only(self):
        self.assertEqual(self.coach.post("/api/plans",json={"skill":"evidence","domain":"work","message":"secret"}).status_code,422)
        self.assertEqual(self.coach.post("/api/plans",json={"skill":"arbitrary","domain":"work"}).status_code,400)
    def test_delete_and_cascade(self):
        p=self.joined();self.assess(p,"baseline")
        self.assertEqual(self.learner.delete(f"/api/plans/{p['id']}").status_code,200)
        with m.db() as c:
            for table in ("plans","exercises","assessments"):
                self.assertEqual(c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],0)
        self.joined()
        self.assertEqual(self.learner.delete("/api/account").status_code,200)
        self.assertEqual(self.learner.get("/api/me").status_code,401)
        self.assertEqual(self.coach.get("/api/plans").json(),[])
    def test_auth_and_csrf(self):
        self.assertEqual(TestClient(m.app).get("/api/plans").status_code,401)
        self.assertEqual(self.coach.post("/api/logout",headers={"Origin":"https://attacker.test"}).status_code,403)
        self.assertEqual(self.coach.post("/api/logout").status_code,200)
        self.assertEqual(self.coach.get("/api/me").status_code,401)
        self.assertEqual(self.coach.post("/api/login",json={"email":"coach@example.test","password":"wrong"}).status_code,401)
        self.assertEqual(self.coach.post("/api/login",json={"email":"coach@example.test","password":"testing123!"}).status_code,200)
        with m.db() as c: self.assertNotIn("testing123",c.execute("SELECT password FROM users WHERE role='coach'").fetchone()[0])
    def test_validation_and_proxy_limit(self):
        p=self.joined()
        self.assertEqual(self.assess(p,"baseline",{"problem":"only one"}).status_code,422)
        scores=m.rubric_proxy({k:"one two three four five" for k in m.RUBRIC})
        self.assertEqual(sum(scores.values()),5) # explicitly not quality
        self.assertEqual(m.rubric_proxy({})["evidence"],0)
    def test_local_adaptation(self):
        with patch.dict(os.environ,{"GEMINI_API_KEY":""}):
            self.assertEqual(m.select_question("evidence",[0,2],"brief"),(2,"Local rules"))
            self.assertEqual(m.select_question("evidence",[0,2],"detailed"),(0,"Local rules"))
    def test_gemini_selection_and_rejection(self):
        def payload(index):
            return {"candidates":[{"content":{"parts":[{"text":json.dumps({"index":index})}]}}]}
        with patch.dict(os.environ,{"GEMINI_API_KEY":"mock"}),patch("urllib.request.urlopen") as mocked:
            fp=mocked.return_value.__enter__.return_value
            fp.read.return_value=json.dumps(payload(2)).encode()
            self.assertEqual(m.select_question("evidence",[0,2],"detailed"),(2,"Gemini (validated selection)"))
            req=mocked.call_args.args[0]
            self.assertNotIn("PRIVATE",req.data.decode())
            self.assertNotIn("mock",req.full_url)
            fp.read.return_value=json.dumps(payload(99)).encode()
            self.assertEqual(m.select_question("evidence",[0,2],"detailed"),(0,"Local rules (fallback)"))
            mocked.side_effect=TimeoutError()
            self.assertEqual(m.select_question("evidence",[0,2],"brief"),(2,"Local rules (fallback)"))
if __name__=="__main__": unittest.main()
