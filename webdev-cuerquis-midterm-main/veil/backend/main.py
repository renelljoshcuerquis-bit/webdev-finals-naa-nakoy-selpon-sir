"""Veil API: JWT authentication, role and owner based authorization, SQLite storage."""
import hashlib, hmac, os, secrets, sqlite3, sys, time
from pathlib import Path
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DB = os.getenv("VEIL_DB", str(ROOT / "veil.db"))
# Without VEIL_SECRET a random key is used, so a restart logs everyone out.
SECRET = os.getenv("VEIL_SECRET") or secrets.token_hex(32)
WEEK = 7 * 86400

def query(sql, *args):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            return [dict(r) for r in con.execute(sql, args).fetchall()]
    finally:
        con.close()

for table in (
    "users(username TEXT PRIMARY KEY, name TEXT, bio TEXT DEFAULT '', salt BLOB, hash BLOB, role TEXT DEFAULT 'user', joined REAL, auto_delete INTEGER DEFAULT 0)",
    "posts(id INTEGER PRIMARY KEY AUTOINCREMENT, author TEXT REFERENCES users ON DELETE CASCADE, text TEXT, created REAL)",
    "likes(post_id INTEGER REFERENCES posts ON DELETE CASCADE, username TEXT REFERENCES users ON DELETE CASCADE, PRIMARY KEY(post_id, username))",
):
    query(f"CREATE TABLE IF NOT EXISTS {table}")

app = FastAPI(title="Veil API", version="2.0",
              description="Register or log in, then press **Authorize** to try the protected routes.")
oauth2 = OAuth2PasswordBearer(tokenUrl="api/login")

class Register(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    name: str = Field("", max_length=30)
    password: str = Field(min_length=8, max_length=128)

class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=30)
    bio: str = Field("", max_length=160)
    auto_delete: bool = False

class NewPost(BaseModel):
    text: str = Field(min_length=1, max_length=280)

def hash_password(pw: str, salt: bytes) -> bytes:
    return hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)

def token_for(username: str):
    token = jwt.encode({"sub": username, "exp": int(time.time()) + 3600}, SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}

def current_user(token: str = Depends(oauth2)):
    """Authentication: who is calling?"""
    try:
        name = jwt.decode(token, SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        name = None
    rows = query("SELECT * FROM users WHERE username=?", name)
    if not rows:
        raise HTTPException(401, "Please log in again.", {"WWW-Authenticate": "Bearer"})
    return rows[0]

def admin_user(user=Depends(current_user)):
    """Authorization: is the caller an admin?"""
    if user["role"] != "admin":
        raise HTTPException(403, "Admins only.")
    return user

def public(u):
    return {k: u[k] for k in ("username", "name", "bio", "role", "joined", "auto_delete")}

@app.post("/api/register", status_code=201, tags=["Auth"])
def register(data: Register):
    name, salt = data.username.lower(), secrets.token_bytes(16)
    try:
        query("INSERT INTO users(username,name,salt,hash,joined) VALUES(?,?,?,?,?)",
              name, data.name.strip() or name, salt, hash_password(data.password, salt), time.time())
    except sqlite3.IntegrityError:
        raise HTTPException(409, "That username is taken.")
    return token_for(name)

@app.post("/api/login", tags=["Auth"])
def login(form: OAuth2PasswordRequestForm = Depends()):
    rows = query("SELECT * FROM users WHERE username=?", form.username.strip().lower())
    if not rows or not hmac.compare_digest(rows[0]["hash"], hash_password(form.password, rows[0]["salt"])):
        raise HTTPException(401, "Wrong username or password.")
    return token_for(rows[0]["username"])

@app.get("/api/me", tags=["Profile"])
def get_me(user=Depends(current_user)):
    count = query("SELECT COUNT(*) n FROM posts WHERE author=?", user["username"])[0]["n"]
    return {**public(user), "post_count": count}

@app.put("/api/me", tags=["Profile"])
def update_me(data: Profile, user=Depends(current_user)):
    query("UPDATE users SET name=?, bio=?, auto_delete=? WHERE username=?",
          data.name, data.bio, data.auto_delete, user["username"])
    return {"ok": True}

@app.get("/api/me/export", tags=["Profile"])
def export_me(user=Depends(current_user)):
    return {"profile": public(user),
            "posts": query("SELECT * FROM posts WHERE author=?", user["username"])}

@app.delete("/api/me", status_code=204, tags=["Profile"])
def delete_me(user=Depends(current_user)):
    query("DELETE FROM users WHERE username=?", user["username"])

@app.get("/api/posts", tags=["Posts"])
def list_posts(user=Depends(current_user)):
    query("DELETE FROM posts WHERE created<? AND author IN (SELECT username FROM users WHERE auto_delete=1)",
          time.time() - WEEK)
    return query("""SELECT p.id, p.author, u.name, p.text, p.created,
        (SELECT COUNT(*) FROM likes WHERE post_id=p.id) likes,
        EXISTS(SELECT 1 FROM likes WHERE post_id=p.id AND username=?) liked,
        (p.author=? OR ?='admin') can_delete
        FROM posts p JOIN users u ON u.username=p.author ORDER BY p.id DESC""",
        user["username"], user["username"], user["role"])

@app.post("/api/posts", status_code=201, tags=["Posts"])
def create_post(data: NewPost, user=Depends(current_user)):
    if not data.text.strip():
        raise HTTPException(422, "Post is empty.")
    query("INSERT INTO posts(author,text,created) VALUES(?,?,?)", user["username"], data.text.strip(), time.time())
    return {"ok": True}

def find_post(post_id: int):
    rows = query("SELECT * FROM posts WHERE id=?", post_id)
    if not rows:
        raise HTTPException(404, "Post not found.")
    return rows[0]

@app.post("/api/posts/{post_id}/like", tags=["Posts"])
def toggle_like(post_id: int, user=Depends(current_user)):
    find_post(post_id)
    key = (post_id, user["username"])
    if query("SELECT 1 FROM likes WHERE post_id=? AND username=?", *key):
        query("DELETE FROM likes WHERE post_id=? AND username=?", *key)
    else:
        query("INSERT INTO likes VALUES(?,?)", *key)
    return {"ok": True}

@app.delete("/api/posts/{post_id}", status_code=204, tags=["Posts"])
def delete_post(post_id: int, user=Depends(current_user)):
    if find_post(post_id)["author"] != user["username"] and user["role"] != "admin":
        raise HTTPException(403, "You can only delete your own posts.")
    query("DELETE FROM posts WHERE id=?", post_id)

@app.get("/api/admin/users", tags=["Admin"])
def all_users(_=Depends(admin_user)):
    return [public(u) for u in query("SELECT * FROM users")]

# Only the frontend folders are served, never the database or backend code.
for folder in ("pages", "src", "assets"):
    app.mount(f"/{folder}", StaticFiles(directory=ROOT / folder), name=folder)

@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
def home():
    return FileResponse(ROOT / "index.html")

if __name__ == "__main__":  # python -m backend.main <username>  -> make that user an admin
    done = query("UPDATE users SET role='admin' WHERE username=? RETURNING username", sys.argv[1].lower())
    print("Now an admin." if done else "No such user.")
