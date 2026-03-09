import secrets
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Link
from ..schemas import ShortenRequest, ShortenResponse, LinkStats
from ..auth_utils import get_current_user_id
from ..cache import cache_get, cache_set, cache_delete

router = APIRouter(prefix='/links', tags=['links'])
CODE_LENGTH = 6

def generate_short_code() -> str:
    return secrets.token_urlsafe(CODE_LENGTH)[:CODE_LENGTH]

def get_base_url(request: Request) -> str:
    return str(request.base_url).rstrip('/')

def _link_expired(link: Link) -> bool:
    if link.expires_at is None:
        return False
    return datetime.utcnow() >= link.expires_at

def _can_edit(link: Link, user_id: int | None) -> bool:
    if user_id is None:
        return False
    return link.user_id == user_id

@router.post('/shorten', response_model=ShortenResponse)
def shorten(
    data: ShortenRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: int | None = Depends(get_current_user_id)
):
    short_code = data.custom_alias or generate_short_code()
    if data.custom_alias:
        if db.query(Link).filter(Link.short_code == short_code).first():
            raise HTTPException(status_code=400, detail='Alias already taken')
    else:
        while db.query(Link).filter(Link.short_code == short_code).first():
            short_code = generate_short_code()

    link = Link(
        short_code=short_code,
        original_url=data.original_url,
        expires_at=data.expires_at,
        user_id=user_id
    )
    db.add(link)
    db.commit()
    base = get_base_url(request)
    return ShortenResponse(
        short_code=short_code,
        original_url=data.original_url,
        short_link=f'{base}/links/{short_code}'
    )

@router.get('/search', response_model=list[ShortenResponse])
def search_by_original(
    request: Request,
    original_url: str,
    db: Session = Depends(get_db)
):
    links = db.query(Link).filter(Link.original_url == original_url).all()
    base = get_base_url(request)
    return [
        ShortenResponse(
            short_code=l.short_code,
            original_url=l.original_url,
            short_link=f'{base}/links/{l.short_code}'
        )
        for l in links if not _link_expired(l)
    ]

@router.get('/{short_code}')
def redirect_to_original(
    short_code: str,
    db: Session = Depends(get_db)
):
    cache_key = f'redirect:{short_code}'
    cached = cache_get(cache_key)
    if cached:
        url = cached.get('url')
        if url:
            return RedirectResponse(url=url, status_code=302)

    link = db.query(Link).filter(Link.short_code == short_code).first()
    if not link:
        raise HTTPException(status_code=404, detail='Link not found')
    if _link_expired(link):
        db.delete(link)
        db.commit()
        cache_delete(cache_key)
        raise HTTPException(status_code=404, detail='Link not found')

    link.clicks += 1
    link.last_used_at = datetime.utcnow()
    db.commit()

    cache_set(cache_key, {'url': link.original_url})
    return RedirectResponse(url=link.original_url, status_code=302)

@router.delete('/{short_code}')
def delete_link(
    short_code: str,
    db: Session = Depends(get_db),
    user_id: int | None = Depends(get_current_user_id)
):
    if user_id is None:
        raise HTTPException(status_code=401, detail='Registration required')
    link = db.query(Link).filter(Link.short_code == short_code).first()
    if not link or _link_expired(link):
        raise HTTPException(status_code=404, detail='Link not found')
    if not _can_edit(link, user_id):
        raise HTTPException(status_code=403, detail='Not allowed')
    db.delete(link)
    db.commit()
    cache_delete(f'redirect:{short_code}')
    cache_delete(f'stats:{short_code}')
    return {'status': 'deleted'}

@router.put('/{short_code}')
def update_link(
    short_code: str,
    data: ShortenRequest,
    db: Session = Depends(get_db),
    user_id: int | None = Depends(get_current_user_id)
):
    if user_id is None:
        raise HTTPException(status_code=401, detail='Registration required')
    link = db.query(Link).filter(Link.short_code == short_code).first()
    if not link or _link_expired(link):
        raise HTTPException(status_code=404, detail='Link not found')
    if not _can_edit(link, user_id):
        raise HTTPException(status_code=403, detail='Not allowed')
    link.original_url = data.original_url
    if data.expires_at is not None:
        link.expires_at = data.expires_at
    db.commit()
    cache_delete(f'redirect:{short_code}')
    cache_delete(f'stats:{short_code}')
    return {'status': 'updated'}

@router.get('/{short_code}/stats', response_model=LinkStats)
def link_stats(
    short_code: str,
    db: Session = Depends(get_db)
):
    cache_key = f'stats:{short_code}'
    cached = cache_get(cache_key)
    if cached:
        return LinkStats(**cached)

    link = db.query(Link).filter(Link.short_code == short_code).first()
    if not link or _link_expired(link):
        raise HTTPException(status_code=404, detail='Link not found')

    result = LinkStats(
        original_url=link.original_url,
        created_at=link.created_at,
        clicks=link.clicks,
        last_used_at=link.last_used_at
    )
    cache_set(cache_key, result.model_dump(mode='json'))
    return result