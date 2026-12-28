"""Cloudflare Container entry point. Polling remains local-development only."""
import asyncio
import os
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Request
from telegram import Update

from bot import build_application

application = None
update_lock = asyncio.Lock()


@asynccontextmanager
async def lifespan(_app):
    global application
    if not os.environ.get('TELEGRAM_WEBHOOK_SECRET'):
        raise RuntimeError('TELEGRAM_WEBHOOK_SECRET is required')
    application = build_application()
    await application.initialize()
    try:
        yield
    finally:
        await application.shutdown()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get('/ready')
async def ready():
    return {'status': 'ready'}


@app.post('/telegram')
async def telegram(request: Request,
                   x_telegram_bot_api_secret_token: str = Header(default='')):
    expected = os.environ.get('TELEGRAM_WEBHOOK_SECRET', '')
    if not expected or not secrets.compare_digest(
        expected.encode(), x_telegram_bot_api_secret_token.encode()
    ):
        raise HTTPException(status_code=403, detail='Forbidden')
    update = Update.de_json(await request.json(), application.bot)
    # Sequential handling matches local PTB polling; no concurrent user_data
    # mutations. Keep disabled until backend idempotency/linking are implemented.
    async with update_lock:
        await application.process_update(update)
    return {'ok': True}
