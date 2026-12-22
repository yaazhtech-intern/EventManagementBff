# Admin API

## Project layout

- `main.py` — FastAPI application entry point.
- `controllers/controller.py` — HTTP routes and role-based access checks.
- `service/service.py` — authentication, JWT, business rules and audit logging.
- `repository/repository.py` — in-memory admin store and adapters to the main app's student/event repositories.
- `model/model.py` — request and response schemas.
- `tests/` — automated API and authentication tests.

## Install and run

Run these commands from the directory that contains the `Admin` folder (the parent of this project):

```bash
python -m pip install -r Admin/requirements.txt
uvicorn Admin.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI.

## Default development login

The service seeds a development super-admin if no admin exists:

- Email: `admin@tarang.local`
- Password: `Admin@12345`

Change these using `DEFAULT_ADMIN_EMAIL`, `DEFAULT_ADMIN_NAME`, and `DEFAULT_ADMIN_PASSWORD` before deployment. Also set a long random `AUTH_SECRET_KEY`. Never deploy with the development defaults.

## Run automated tests

From the directory containing the `Admin` folder:

```bash
python -m pytest Admin/tests -v
```

The uploaded ZIP did not include the sibling `app/` and `Executive/` packages that the Admin service imports. The test suite supplies test-only stand-ins for those dependencies, so it verifies the Admin routes and authentication in isolation. It does not certify integration with the omitted application packages or a real database. When used in the complete application, keep the existing `app/` and `Executive/` packages alongside `Admin/`.

## Important implementation notes

- Admin and audit data currently use in-memory dictionaries/lists and are lost when the process restarts.
- The student and event operations are adapters to the parent application's repositories.
- Use HTTPS and a persistent database in production.
