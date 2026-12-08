import getpass

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal

email = input("Email: ").strip().lower()
password = getpass.getpass("Password (10+ characters): ")
if len(password) < 10:
    raise SystemExit("Password too short.")

with SessionLocal() as session:
    session.add(User(email=email, password_hash=hash_password(password)))
    session.commit()
print("User created.")