import sqlite3
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field

from auth_utils import create_access_token, get_db, hash_password, issue_otp, verify_otp

router = APIRouter(tags=["Sign Up"])


class SignUpRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class SignUpOtpRequest(BaseModel):
    email: EmailStr


class SignUpOtpVerify(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")
    password: str | None = Field(default=None, min_length=8, max_length=72)


def _register_user(full_name: str, email: str, password_hash: str) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO users (email, full_name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (email, full_name, password_hash, created_at),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    token = create_access_token(user_id, email)
    return {
        "message": "Account created",
        "user": {"id": user_id, "email": email, "full_name": full_name},
        "access_token": token,
        "token_type": "bearer",
    }


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(data: SignUpRequest):
    """Register a new user account with a password and return an access token."""
    return _register_user(
        data.full_name.strip(),
        data.email.lower().strip(),
        hash_password(data.password),
    )


@router.post("/signup/otp/request")
def signup_request_otp(data: SignUpOtpRequest):
    """Send a 6-digit OTP to verify an email address before creating an account."""
    email = data.email.lower().strip()
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    return issue_otp(email, "signup")


@router.post("/signup/otp/verify", status_code=status.HTTP_201_CREATED)
def signup_verify_otp(data: SignUpOtpVerify):
    """Verify the signup OTP, create the user account, and return an access token."""
    email = data.email.lower().strip()
    if not verify_otp(email, "signup", data.otp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )

    pw_hash = hash_password(data.password) if data.password else "!otp-only!"
    return _register_user(data.full_name.strip(), email, pw_hash)


@router.get("/signup", response_class=HTMLResponse)
def signup_page():
    """Serve a minimal HTML sign-up page supporting password and OTP registration."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head><meta charset="UTF-8" /><title>Sign Up</title></head>
    <body style="font-family: system-ui, sans-serif; max-width: 360px; margin: 40px auto;">
      <h2>Create Account</h2>
      <div style="display:flex;gap:8px;margin-bottom:12px;">
        <button type="button" onclick="setMode('pw')" style="flex:1;padding:8px;">Password</button>
        <button type="button" onclick="setMode('otp')" style="flex:1;padding:8px;">OTP</button>
      </div>

      <form id="signup-form">
        <input name="full_name" type="text" placeholder="Full Name" required minlength="2" style="width:100%;padding:8px;margin:6px 0;" />
        <input name="email" type="email" placeholder="Email" required style="width:100%;padding:8px;margin:6px 0;" />
        <input name="password" type="password" placeholder="Password (min 8 chars)" required minlength="8" style="width:100%;padding:8px;margin:6px 0;" />
        <button type="submit" style="width:100%;padding:10px;margin-top:8px;">Sign Up</button>
      </form>

      <form id="signup-otp-form" style="display:none;">
        <input name="full_name" type="text" placeholder="Full Name" required minlength="2" style="width:100%;padding:8px;margin:6px 0;" />
        <input id="su-otp-email" name="email" type="email" placeholder="Email" required style="width:100%;padding:8px;margin:6px 0;" />
        <button type="button" onclick="sendOtp()" style="width:100%;padding:8px;margin:6px 0;">Send OTP</button>
        <input name="otp" type="text" placeholder="6-digit OTP" required pattern="\\d{6}" style="width:100%;padding:8px;margin:6px 0;" />
        <button type="submit" style="width:100%;padding:10px;margin-top:8px;">Verify OTP &amp; Sign Up</button>
      </form>

      <p>Already have an account? <a href="/signin">Sign In</a></p>
      <pre id="out"></pre>
      <script>
        function setMode(mode) {
          document.getElementById('signup-form').style.display = mode === 'pw' ? 'block' : 'none';
          document.getElementById('signup-otp-form').style.display = mode === 'otp' ? 'block' : 'none';
        }
        async function postJson(url, body) {
          const res = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
          });
          const data = await res.json();
          if (data.access_token) localStorage.setItem('token', data.access_token);
          document.getElementById('out').textContent = JSON.stringify(data, null, 2);
        }
        async function sendOtp() {
          const email = document.getElementById('su-otp-email').value;
          await postJson('/signup/otp/request', { email });
        }
        document.getElementById('signup-form').onsubmit = (e) => {
          e.preventDefault();
          postJson('/signup', Object.fromEntries(new FormData(e.target).entries()));
        };
        document.getElementById('signup-otp-form').onsubmit = (e) => {
          e.preventDefault();
          postJson('/signup/otp/verify', Object.fromEntries(new FormData(e.target).entries()));
        };
      </script>
    </body>
    </html>
    """
