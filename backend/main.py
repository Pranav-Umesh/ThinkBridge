"""ThinkBridge: private structured coaching, not therapy."""
import os, sqlite3, secrets, hashlib, hmac, json, time, urllib.request
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict

DB = Path(os.environ.get("THINKBRIDGE_DB", Path(__file__).parent / "thinkbridge.sqlite3"))
ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="ThinkBridge", version="1.0.0")
SKILLS = {
    "assumptions": {"label": "Challenge assumptions", "questions": [
        "What are you treating as true without checking?", "What other explanation might fit the same facts?", "What evidence would change your mind?"]},
    "alternatives": {"label": "Explore alternatives", "questions": [
        "What options exist beyond your first instinct?", "What trade-off comes with each option?", "What option would you choose if your main constraint changed?"]},
    "evidence": {"label": "Reason with evidence", "questions": [
        "Which facts support your initial conclusion?", "What evidence could contradict your preferred option?", "How could you test your conclusion before committing?"]},
    "reflection": {"label": "Reflect and revise", "questions": [
        "What is your initial decision and why?", "What uncertainty remains after considering your decision?", "What new information would cause you to revise it?"]}
}
SCENARIOS = {
    "work": {"label":"Work decisions", "baseline":"A team has two weeks to deliver a new feature. A colleague suggests releasing immediately; another suggests a small pilot first. The outcome is uncertain.",
             "post":"A team has two weeks to improve an onboarding process. One colleague suggests replacing it; another suggests testing a small change first. The outcome is uncertain.",
             "practice":"You have limited time to improve a team process. There is pressure to choose the first proposal, but several options may exist."},
    "study": {"label":"Learning decisions", "baseline":"You have two weeks to prepare for an exam. A friend recommends only solving past papers; another suggests mixing practice and review.",
              "post":"You have two weeks to prepare for a presentation. A friend recommends memorising a script; another suggests rehearsing and requesting feedback.",
              "practice":"You must choose a study strategy for an unfamiliar subject with limited time."},
    "everyday": {"label":"Everyday decisions","baseline":"You need to choose between two commuting options. One is cheaper but less predictable; the other costs more and may save time.",
                 "post":"You need to choose between two ways to complete an errand. One is cheaper but less predictable; the other costs more and may save time.",
                 "practice":"You have a limited budget and need to decide whether to replace or repair a frequently used item."}
}
RUBRIC = {"problem":"Describe the problem and your goal.", "assumptions":"Identify at least one uncertain assumption.", "alternatives":"Describe at least two possible options and their trade-offs.", "evidence":"What evidence would you gather, and how would it affect your decision?", "reflection":"What would make you reconsider your decision?"}
# This deliberately measures completeness, not reasoning quality or clinical outcome.
def rubric_proxy(answers):
    return {k: int(len(answers.get(k, "").strip().split()) >= 5) for k in RUBRIC}

@contextmanager
def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, role TEXT CHECK(role IN ('coach','learner')), password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY, coach_id INTEGER REFERENCES users(id) ON DELETE CASCADE, learner_id INTEGER REFERENCES users(id) ON DELETE CASCADE, domain TEXT NOT NULL, skill TEXT NOT NULL, code TEXT UNIQUE NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS assessments(plan_id INTEGER REFERENCES plans(id) ON DELETE CASCADE,phase TEXT CHECK(phase IN ('baseline','post')),answers TEXT NOT NULL,scores TEXT NOT NULL,PRIMARY KEY(plan_id,phase));
        CREATE TABLE IF NOT EXISTS exercises(plan_id INTEGER REFERENCES plans(id) ON DELETE CASCADE,step INTEGER,question_id INTEGER NOT NULL,source TEXT NOT NULL,response TEXT,PRIMARY KEY(plan_id,step));
        """)
init_db()

def fail(status,message): raise HTTPException(status,message)
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def hash_password(password,salt=None):
    salt = salt or secrets.token_hex(16)
    return salt+":"+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def user(request:Request):
    raw=request.cookies.get("tb_session")
    if not raw: fail(401,"Sign in first.")
    with db() as c:
        row=c.execute("SELECT u.id,u.name,u.email,u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires>?",(digest(raw),int(time.time()))).fetchone()
        if not row: fail(401,"Session expired.")
        return dict(row)

# Same-origin cookie auth + origin verification for state-changing browser requests.
@app.middleware("http")
async def protect(request:Request,call_next):
    if request.method in {"POST","PUT","PATCH","DELETE"}:
        origin=request.headers.get("origin")
        expected=os.getenv("THINKBRIDGE_ORIGIN",str(request.base_url).rstrip("/"))
        if origin and origin != expected:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail":"Cross-origin request blocked."},status_code=403)
        if request.headers.get("sec-fetch-site") == "cross-site":
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail":"Cross-site request blocked."},status_code=403)
    response=await call_next(request)
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["X-Frame-Options"]="DENY"
    return response

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid")
class Signup(Strict):
    name:str=Field(min_length=1,max_length=60)
    email:str=Field(min_length=3,max_length=150,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password:str=Field(min_length=8,max_length=128)
    role:str
class Login(Strict):
    email:str=Field(max_length=150)
    password:str=Field(max_length=128)
class Plan(Strict):
    skill:str
    domain:str
class Join(Strict):
    code:str=Field(min_length=1,max_length=30)
class Assessment(Strict):
    answers:dict[str,str]
class Exercise(Strict):
    response:str=Field(min_length=1,max_length=2000)

def session(response,uid):
    token=secrets.token_urlsafe(32)
    with db() as c:
        c.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),))
        c.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(token),uid,int(time.time())+86400))
    response.set_cookie("tb_session",token,max_age=86400,httponly=True,samesite="strict",secure=os.getenv("THINKBRIDGE_SECURE_COOKIE")=="1",path="/")

@app.post("/api/register")
def register(data:Signup,response:Response):
    if data.role not in {"coach","learner"}: fail(400,"Invalid role.")
    if not data.name.strip(): fail(400,"Name is required.")
    try:
        with db() as c:
            uid=c.execute("INSERT INTO users(name,email,role,password) VALUES(?,?,?,?)",(data.name.strip(),data.email.lower().strip(),data.role,hash_password(data.password))).lastrowid
    except sqlite3.IntegrityError: fail(409,"Unable to create account with that email.")
    session(response,uid)
    return {"id":uid,"name":data.name.strip(),"role":data.role}

@app.post("/api/login")
def login(data:Login,response:Response):
    with db() as c:
        row=c.execute("SELECT * FROM users WHERE email=?",(data.email.lower().strip(),)).fetchone()
    stored=row["password"] if row else hash_password("invalid-account")
    valid=hmac.compare_digest(stored,hash_password(data.password,stored.split(":")[0]))
    if not row or not valid: fail(401,"Invalid email or password.")
    session(response,row["id"])
    return {"id":row["id"],"name":row["name"],"role":row["role"]}

@app.post("/api/logout")
def logout(request:Request,response:Response):
    raw=request.cookies.get("tb_session")
    if raw:
        with db() as c: c.execute("DELETE FROM sessions WHERE token=?",(digest(raw),))
    response.delete_cookie("tb_session")
    return {"ok":True}

@app.get("/api/me")
def me(u=Depends(user)): return u

@app.get("/api/catalog")
def catalog(u=Depends(user)):
    return {"skills":{k:v["label"] for k,v in SKILLS.items()},"domains":{k:v["label"] for k,v in SCENARIOS.items()},"rubric":RUBRIC}

def require_role(u,role):
    if u["role"]!=role: fail(403,"This action is unavailable for your role.")

def owned(c,pid,u):
    p=c.execute("SELECT * FROM plans WHERE id=?",(pid,)).fetchone()
    if not p or u["id"] not in (p["coach_id"],p["learner_id"]): fail(404,"Coaching plan not found.")
    return p

def serialize(c,p,u):
    scores={r["phase"]:json.loads(r["scores"]) for r in c.execute("SELECT phase,scores FROM assessments WHERE plan_id=?",(p["id"],))}
    ex=c.execute("SELECT step,question_id,source,response FROM exercises WHERE plan_id=? ORDER BY step",(p["id"],)).fetchall()
    completed=sum(r["response"] is not None for r in ex)
    out={"id":p["id"],"skill":p["skill"],"domain":p["domain"],"skill_label":SKILLS[p["skill"]]["label"],"domain_label":SCENARIOS[p["domain"]]["label"],"joined":p["learner_id"] is not None,"scores":scores,"completed":completed,"total":3,"intent":{"skill":p["skill"],"domain":p["domain"],"rule":"Only approved questions for the selected skill; no answer generation."}}
    if u["role"]=="coach":
        out["invite_code"]=p["code"] if not out["joined"] else None
        out["stage"]="Complete" if "post" in scores else "Practising" if "baseline" in scores else "Awaiting baseline" if out["joined"] else "Awaiting learner"
        out["intent_checks"]=[{"step":r["step"],"source":r["source"],"within_skill":0<=r["question_id"]<len(SKILLS[p["skill"]]["questions"])} for r in ex]
    else:
        out["scenarios"]={k:SCENARIOS[p["domain"]][k] for k in ("baseline","post","practice")}
        out["rubric"]=RUBRIC
        out["exercises"]=[{"step":r["step"],"question":SKILLS[p["skill"]]["questions"][r["question_id"]],"source":r["source"],"response":r["response"]} for r in ex]
        out["answers"]={r["phase"]:json.loads(r["answers"]) for r in c.execute("SELECT phase,answers FROM assessments WHERE plan_id=?",(p["id"],))}
    return out

@app.post("/api/plans")
def create_plan(data:Plan,u=Depends(user)):
    require_role(u,"coach")
    if data.skill not in SKILLS or data.domain not in SCENARIOS: fail(400,"Select a valid skill and domain.")
    with db() as c:
        pid=c.execute("INSERT INTO plans(coach_id,domain,skill,code,created) VALUES(?,?,?,?,?)",(u["id"],data.domain,data.skill,secrets.token_urlsafe(9),int(time.time()))).lastrowid
        return serialize(c,owned(c,pid,u),u)

@app.post("/api/join")
def join(data:Join,u=Depends(user)):
    require_role(u,"learner")
    with db() as c:
        p=c.execute("SELECT * FROM plans WHERE code=?",(data.code.strip(),)).fetchone()
        if not p: fail(404,"Invalid or unavailable invitation.")
        if p["learner_id"]==u["id"]: return serialize(c,p,u)
        if p["learner_id"] is not None: fail(409,"Invitation already used.")
        n=c.execute("UPDATE plans SET learner_id=? WHERE id=? AND learner_id IS NULL",(u["id"],p["id"])).rowcount
        if not n: fail(409,"Invitation already used.")
        return serialize(c,owned(c,p["id"],u),u)

@app.get("/api/plans")
def plans(u=Depends(user)):
    with db() as c:
        return [serialize(c,p,u) for p in c.execute("SELECT * FROM plans WHERE coach_id=? OR learner_id=? ORDER BY id DESC",(u["id"],u["id"]))]

@app.get("/api/plans/{pid}")
def detail(pid:int,u=Depends(user)):
    with db() as c: return serialize(c,owned(c,pid,u),u)

def select_question(skill, remaining, signal):
    """AI can order an allowlisted question bank but cannot author messages.
    Only categorical skills & response-length signal leave the server."""
    key=os.getenv("GEMINI_API_KEY")
    default=remaining[0] if signal!="brief" else remaining[-1]
    if key:
        try:
            model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
            prompt=f"Select exactly one question index from {remaining} for skill {skill}. Previous answer length signal: {signal}. Questions: {SKILLS[skill]['questions']}. Return only JSON {{\"index\": integer}}. Choose a question that scaffolds independent thought."
            body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0}}
            req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","x-goog-api-key":key})
            with urllib.request.urlopen(req,timeout=8) as res: payload=json.load(res)
            value=json.loads(payload["candidates"][0]["content"]["parts"][0]["text"])["index"]
            if type(value) is int and value in remaining: return value,"Gemini (validated selection)"
        except Exception: pass
    return default,"Local rules (fallback)" if key else "Local rules"

def next_exercise(c,p,signal):
    existing=c.execute("SELECT question_id FROM exercises WHERE plan_id=? ORDER BY step",(p["id"],)).fetchall()
    remaining=[i for i in range(3) if i not in {r["question_id"] for r in existing}]
    if remaining:
        q,source=select_question(p["skill"],remaining,signal)
        c.execute("INSERT INTO exercises(plan_id,step,question_id,source) VALUES(?,?,?,?)",(p["id"],len(existing)+1,q,source))

@app.post("/api/plans/{pid}/assessment/{phase}")
def assessment(pid:int,phase:str,data:Assessment,u=Depends(user)):
    require_role(u,"learner")
    if phase not in {"baseline","post"}: fail(400,"Invalid phase.")
    if set(data.answers)!=set(RUBRIC) or any(not v.strip() or len(v)>2000 for v in data.answers.values()): fail(422,"Complete each field using 1–2000 characters.")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        p=owned(c,pid,u)
        if c.execute("SELECT 1 FROM assessments WHERE plan_id=? AND phase=?",(pid,phase)).fetchone(): fail(409,"Assessment already submitted.")
        if phase=="post" and c.execute("SELECT COUNT(*) FROM exercises WHERE plan_id=? AND response IS NOT NULL",(pid,)).fetchone()[0]!=3: fail(409,"Finish the three exercises first.")
        scores=rubric_proxy(data.answers)
        c.execute("INSERT INTO assessments VALUES(?,?,?,?)",(pid,phase,json.dumps(data.answers),json.dumps(scores)))
        if phase=="baseline": next_exercise(c,p,"brief" if sum(scores.values())<3 else "detailed")
        return serialize(c,p,u)

@app.post("/api/plans/{pid}/exercise/{step}")
def exercise(pid:int,step:int,data:Exercise,u=Depends(user)):
    require_role(u,"learner")
    if not data.response.strip(): fail(422,"Enter a reflection.")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        p=owned(c,pid,u)
        r=c.execute("SELECT * FROM exercises WHERE plan_id=? AND step=?",(pid,step)).fetchone()
        if not r or r["response"] is not None: fail(409,"Exercise unavailable or already submitted.")
        c.execute("UPDATE exercises SET response=? WHERE plan_id=? AND step=?",(data.response,pid,step))
        next_exercise(c,p,"brief" if len(data.response.split())<15 else "detailed")
        return serialize(c,p,u)

@app.delete("/api/plans/{pid}")
def delete_plan(pid:int,u=Depends(user)):
    with db() as c:
        owned(c,pid,u)
        c.execute("DELETE FROM plans WHERE id=?",(pid,))
    return {"ok":True}

@app.delete("/api/account")
def delete_account(response:Response,u=Depends(user)):
    with db() as c: c.execute("DELETE FROM users WHERE id=?",(u["id"],))
    response.delete_cookie("tb_session")
    return {"ok":True}

if (ROOT/"frontend"/"dist").exists():
    app.mount("/",StaticFiles(directory=ROOT/"frontend"/"dist",html=True),name="frontend")
