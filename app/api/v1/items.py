from anyio.to_thread import run_sync
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.cache import cached, invalidate
from app.core.ratelimit import READ_LIMIT, WRITE_LIMIT, limiter, user_or_ip
from app.crud import item as crud_item
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemOut, ItemUpdate
from app.schemas.page import Page, PageParams
from app.schemas.response import Response

router = APIRouter(prefix="/items", tags=["items"])


def _get_or_404(db: Session, item_id: int) -> Item:
    item = crud_item.get_item(db=db, item_id=item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.get(path="", response_model=Response[Page[ItemOut]])
@limiter.limit(limit_value=READ_LIMIT, key_func=user_or_ip)
@cached(key="items:list:{params.page}:{params.size}")
async def list_items(
    request: Request,
    params: PageParams = Depends(),
    db: Session = Depends(get_db),
) -> Response[Page[ItemOut]]:
    rows, total = await run_sync(crud_item.list_items, db, params)
    return Response[Page[ItemOut]](
        data=Page[ItemOut].create(items=rows, total=total, params=params)
    )


@router.post(path="", response_model=Response[ItemOut], status_code=201)
@limiter.limit(limit_value=WRITE_LIMIT, key_func=user_or_ip)
async def create_item(
    request: Request, payload: ItemCreate, db: Session = Depends(get_db)
) -> Response[ItemOut]:
    item = await run_sync(crud_item.create_item, db, payload)
    await invalidate("items:*")
    return Response[ItemOut](data=item)


@router.get(path="/{itemId}", response_model=Response[ItemOut])
@limiter.limit(limit_value=READ_LIMIT, key_func=user_or_ip)
@cached(key="items:{itemId}")
async def get_item(
    request: Request,
    itemId: int,
    db: Session = Depends(get_db),
) -> Response[ItemOut]:
    item = await run_sync(_get_or_404, db, itemId)
    return Response[ItemOut](data=item)


@router.patch(path="/{itemId}", response_model=Response[ItemOut])
@limiter.limit(limit_value=WRITE_LIMIT, key_func=user_or_ip)
async def update_item(
    request: Request, itemId: int, payload: ItemUpdate, db: Session = Depends(get_db)
) -> Response[ItemOut]:
    item = await run_sync(_get_or_404, db, itemId)
    item = await run_sync(crud_item.update_item, db, item, payload)
    await invalidate("items:*")
    return Response[ItemOut](data=item)


@router.delete(path="/{itemId}", response_model=Response[None])
@limiter.limit(limit_value=WRITE_LIMIT, key_func=user_or_ip)
async def delete_item(
    request: Request, itemId: int, db: Session = Depends(get_db)
) -> Response[None]:
    item = await run_sync(_get_or_404, db, itemId)
    await run_sync(crud_item.delete_item, db, item)
    await invalidate("items:*")
    return Response()
