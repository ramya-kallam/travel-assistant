import os
from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

from fastapi import FastAPI
from backend_app.routes import auth, planner, poi, chat, conversation, replanning, replanning_chat
from backend_app.routes import feedback
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="Travel Assistant Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, tags=["auth"])
app.include_router(planner.router,tags=["travel"])
app.include_router(planner.router, prefix="/api")
app.include_router(poi.router, prefix="/api/poi", tags=["POI"])
app.include_router(feedback.router, tags=["feedback"])
#app.include_router(orchestrator.router, tags=["orchestrator"])
#app.include_router(conversation.router, tags=["conversation"])
app.include_router(chat.router, prefix="/api")
app.include_router(conversation.router, tags=["conversation"])
app.include_router(replanning.router, tags=["replanning"])
app.include_router(replanning_chat.router, tags=["chat"])

@app.get("/")
def root():
    return {"status": "ok", "service": "travel-assistant"}
