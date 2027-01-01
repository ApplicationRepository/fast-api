from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.crud.base import paginate
from app.models.user import User
from app.schemas.page import PageParams
from app.schemas.user import UserCreate, UserUpdate


def list_users(db: Session, params: PageParams) -> tuple[list[User], int]:
    return paginate(db=db, stmt=select(User).order_by(User.id), params=params)


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(entity=User, ident=user_id)


def get_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def create_user(db: Session, payload: UserCreate) -> User:
    user = User(username=payload.username, hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, username: str, password: str) -> User | None:
    user = get_by_username(db=db, username=username)
    if user is None or not verify_password(plain=password, hashed=user.hashed_password):
        return None
    return user


def update_user(db: Session, user: User, payload: UserUpdate) -> User:
    data = payload.model_dump(exclude_unset=True)
    if "password" in data:
        user.hashed_password = hash_password(data.pop("password"))
    for field, value in data.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user: User) -> None:
    db.delete(user)
    db.commit()
