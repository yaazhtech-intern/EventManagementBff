from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field

from auth_utils import (
    create_access_token,
    get_current_user,
    get_db,
    issue_otp,
    verify_otp,
    verify_password,
)

router = APIRouter(tags=["Sign In"])


class SignInRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class SignInOtpRequest(BaseModel):
    email: EmailStr


class SignInOtpVerify(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/signin", response_model=TokenResponse)
def signin(data: SignInRequest):
    """Authenticate an existing user with password and issue a JWT access token."""
    email = data.email.lower().strip()

    with get_db() as conn:
        user = conn.execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(user["id"], user["email"])
    return TokenResponse(access_token=token)


@router.post("/signin/otp/request")
def signin_request_otp(data: SignInOtpRequest):
    """Send a 6-digit OTP to an existing user's email for passwordless sign-in."""
    email = data.email.lower().strip()
    with get_db() as conn:
        user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email",
        )
    return issue_otp(email, "signin")


@router.post("/signin/otp/verify", response_model=TokenResponse)
def signin_verify_otp(data: SignInOtpVerify):
    """Verify the sign-in OTP and issue a JWT access token."""
    email = data.email.lower().strip()
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, email FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    if not user or not verify_otp(email, "signin", data.otp):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OTP",
        )

    token = create_access_token(user["id"], user["email"])
    return TokenResponse(access_token=token)


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    """Return profile details for the authenticated user."""
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, email, full_name, created_at FROM users WHERE id = ?",
            (current_user["id"],),
        ).fetchone()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return dict(user)


@router.get("/signin", response_class=HTMLResponse)
def signin_page():
    """Serve a minimal HTML sign-in page supporting password and OTP authentication."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head><meta charset="UTF-8" /><title>Sign In</title></head>
    <body style="font-family: system-ui, sans-serif; max-width: 360px; margin: 40px auto;">
      <h2>Sign In</h2>
      <div style="display:flex;gap:8px;margin-bottom:12px;">
        <button type="button" onclick="setMode('pw')" style="flex:1;padding:8px;">Password</button>
        <button type="button" onclick="setMode('otp')" style="flex:1;padding:8px;">OTP</button>
      </div>

      <form id="signin-form">
        <input name="email" type="email" placeholder="Email" required style="width:100%;padding:8px;margin:6px 0;" />
        <input name="password" type="password" placeholder="Password" required style="width:100%;padding:8px;margin:6px 0;" />
        <button type="submit" style="width:100%;padding:10px;margin-top:8px;">Sign In</button>
      </form>

      <form id="signin-otp-form" style="display:none;">
        <input id="si-otp-email" name="email" type="email" placeholder="Email" required style="width:100%;padding:8px;margin:6px 0;" />
        <button type="button" onclick="sendOtp()" style="width:100%;padding:8px;margin:6px 0;">Send OTP</button>
        <input name="otp" type="text" placeholder="6-digit OTP" required pattern="\\d{6}" style="width:100%;padding:8px;margin:6px 0;" />
        <button type="submit" style="width:100%;padding:10px;margin-top:8px;">Verify OTP &amp; Sign In</button>
      </form>

      <p>Need an account? <a href="/signup">Sign Up</a></p>
      <pre id="out"></pre>
      <script>
        function setMode(mode) {
          document.getElementById('signin-form').style.display = mode === 'pw' ? 'block' : 'none';
          document.getElementById('signin-otp-form').style.display = mode === 'otp' ? 'block' : 'none';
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
          const email = document.getElementById('si-otp-email').value;
          await postJson('/signin/otp/request', { email });
        }
        document.getElementById('signin-form').onsubmit = (e) => {
          e.preventDefault();
          postJson('/signin', Object.fromEntries(new FormData(e.target).entries()));
        };
        document.getElementById('signin-otp-form').onsubmit = (e) => {
          e.preventDefault();
          postJson('/signin/otp/verify', Object.fromEntries(new FormData(e.target).entries()));
        };
      </script>
    </body>
    </html>
    """
