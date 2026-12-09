from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from auth_utils import init_db
from signin import router as signin_router
from signup import router as signup_router

app = FastAPI(title="Auth API")
init_db()

app.include_router(signup_router)
app.include_router(signin_router)


@app.get("/", response_class=HTMLResponse)
def root():
    """Health and quick-navigation page returning 200 OK."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head><meta charset="UTF-8" /><title>Auth API</title></head>
    <body style="font-family: system-ui, sans-serif; max-width: 420px; margin: 40px auto;">
      <h2>FastAPI Auth Server is Running (200 OK)</h2>
      <ul>
        <li><a href="/signin">Sign In (Password &amp; OTP)</a></li>
        <li><a href="/signup">Sign Up (Password &amp; OTP)</a></li>
        <li><a href="/docs">Swagger API Docs (/docs)</a></li>
      </ul>
    </body>
    </html>
    """
