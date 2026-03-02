# Leave Pass Management System (Final Year Project Starter)

A simple Flask-based starter project with 3 portals:
- **Student login**: Submit leave requests and download generated Out/Entry QR passes.
- **Faculty (HOD) login**: Approve leave requests.
- **Security login**: Verify QR values and display student photo/details.

## Setup

```bash
cd leave-pass-system
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open: `http://localhost:5000`

## Demo credentials
- Student: `student1 / student123`
- Faculty (HOD): `hod1 / hod123`
- Security: `security1 / security123`

## Workflow
1. Student logs in and applies for leave.
2. HOD logs in and approves request.
3. System generates 2 QR codes: Out pass + Entry pass.
4. Security verifies a QR token (`out:<token>` or `in:<token>`) and sees student details/photo.

## Notes for production
- Use hashed passwords (`werkzeug.security`) and proper auth.
- Integrate real QR scanner input (camera) on security portal.
- Add audit logs and status transitions (OUT scanned, IN scanned).
- Deploy using Gunicorn + PostgreSQL.
