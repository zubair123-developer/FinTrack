import hashlib, hmac, os, secrets, time, re
import jwt

def hash_password(password):
    salt=secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),310000).hex()
    return salt+":"+digest

def verify_password(password, stored):
    salt, digest=stored.split(":")
    actual=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),310000).hex()
    return hmac.compare_digest(actual,digest)

class Auth:
    def __init__(self, db, secret):
        self.db=db
        self.secret=secret
    def register(self, username, password):
        username=username.strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{3,40}",username) or len(password)<8:
            raise ValueError("Username: 3–40 letters, numbers or underscores. Password: at least 8 characters.")
        if self.db.rows("SELECT id FROM users WHERE username=?",(username,)):
            raise ValueError("Username already exists.")
        import sqlite3
        try: uid,_=self.db.write("INSERT INTO users(username,password) VALUES (?,?)",(username,hash_password(password)))
        except sqlite3.IntegrityError: raise ValueError("Username already exists.")
        for name in ["Salary","Food","Transport","Housing","Shopping","Other"]:
            self.db.write("INSERT INTO categories(user_id,name) VALUES (?,?)",(uid,name))
        return uid
    def login(self, username,password):
        rows=self.db.rows("SELECT * FROM users WHERE username=?",(username.strip().lower(),))
        if not rows or not verify_password(password,rows[0]["password"]):
            raise ValueError("Invalid credentials.")
        now=int(time.time())
        return jwt.encode({"sub":str(rows[0]["id"]),"iat":now,"exp":now+3600},self.secret,algorithm="HS256")
    def user(self, token):
        try:
            payload=jwt.decode(token,self.secret,algorithms=["HS256"],options={"require":["sub","iat","exp"]})
            uid=int(payload["sub"])
            if not self.db.rows("SELECT id FROM users WHERE id=?",(uid,)): raise ValueError()
            return uid
        except (jwt.InvalidTokenError,ValueError,TypeError): raise PermissionError("Invalid or expired session.")
