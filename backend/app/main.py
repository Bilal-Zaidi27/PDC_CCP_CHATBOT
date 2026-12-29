"""SecureMind AI backend entry point."""
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import settings
from app.core.database import init_db
from app.rag import store
from app.rag.prompt import GENERAL_PROMPT, SYSTEM_PROMPT
from app.services import documents, llm


def warm_up_llm() -> None:
    llm.warm_up(SYSTEM_PROMPT)
    if settings.llm_provider == "ollama":
        llm.warm_up(GENERAL_PROMPT, general=True)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    documents.startup_sync()
    # Load the models early, so the first question is not slow.
    threading.Thread(target=store.embed, args=(["warm up"],), daemon=True).start()
    threading.Thread(target=warm_up_llm, daemon=True).start()
    yield


app = FastAPI(
    title="SecureMind AI API",
    description="Retrieval-Augmented Generation chatbot for Information Security.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
