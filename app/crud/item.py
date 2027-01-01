from sqlalchemy import select
from sqlalchemy.orm import Session

from app.crud.base import paginate
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemUpdate
from app.schemas.page import PageParams


def list_items(db: Session, params: PageParams) -> tuple[list[Item], int]:
    return paginate(db=db, stmt=select(Item).order_by(Item.id), params=params)


def get_item(db: Session, item_id: int) -> Item | None:
    return db.get(entity=Item, ident=item_id)


def create_item(db: Session, payload: ItemCreate) -> Item:
    item = Item(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(db: Session, item: Item, payload: ItemUpdate) -> Item:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, item: Item) -> None:
    db.delete(item)
    db.commit()
