import argparse
from getpass import getpass

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.models import User, UserRole


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision an admin or recruiter account.")
    parser.add_argument("--role", choices=("admin", "recruiter"), required=True)
    role = UserRole(parser.parse_args().role)

    try:
        email = TypeAdapter(EmailStr).validate_python(input("Email: ").strip()).lower()
    except ValidationError as exc:
        raise SystemExit("Enter a valid email address.") from exc

    full_name = input("Full name: ").strip()
    if len(full_name) < 2 or len(full_name) > 150:
        raise SystemExit("Full name must be between 2 and 150 characters.")

    password = getpass("Password (8-72 UTF-8 bytes): ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")
    if len(password.encode("utf-8")) < 8 or len(password.encode("utf-8")) > 72:
        raise SystemExit("Password must be between 8 and 72 UTF-8 bytes.")

    try:
        with SessionLocal() as db:
            if db.query(User).filter(User.email == email).first():
                raise SystemExit("That email is already registered.")

            db.add(
                User(
                    email=email,
                    full_name=full_name,
                    hashed_password=hash_password(password),
                    role=role,
                )
            )
            db.commit()
    except IntegrityError as exc:
        raise SystemExit("Could not create account; the email may already be registered.") from exc

    print(f"Provisioned {role.value} account for {email}.")


if __name__ == "__main__":
    main()
