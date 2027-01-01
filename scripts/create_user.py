"""创建用户（管理脚本，无注册接口）。

用法：uv run python -m scripts.create_user <username> <password>
"""

import sys

from app.crud import user as crud_user
from app.db.session import SessionLocal
from app.schemas.user import UserCreate


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(1)
    username, password = sys.argv[1], sys.argv[2]
    with SessionLocal() as db:
        if crud_user.get_by_username(db=db, username=username) is not None:
            print(f"用户 {username} 已存在")
            raise SystemExit(1)
        user = crud_user.create_user(
            db=db, payload=UserCreate(username=username, password=password)
        )
        print(f"用户创建成功: id={user.id} username={user.username}")


if __name__ == "__main__":
    main()
