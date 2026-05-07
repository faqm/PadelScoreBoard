from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from pydantic import BaseModel
import database
from padel_logic import PadelMatch
import json
import uuid

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

class ConnectionManager:
    def __init__(self):
        # match_id -> list of websockets
        self.active_connections: dict[str, list[WebSocket]] = {}
        # match_id -> PadelMatch object
        self.matches: dict[str, PadelMatch] = {}

    async def connect(self, match_id: str, websocket: WebSocket):
        await websocket.accept()
        if match_id not in self.active_connections:
            self.active_connections[match_id] = []
        self.active_connections[match_id].append(websocket)

    def disconnect(self, match_id: str, websocket: WebSocket):
        if match_id in self.active_connections:
            self.active_connections[match_id].remove(websocket)

    async def broadcast_state(self, match_id: str):
        if match_id in self.active_connections and match_id in self.matches:
            state = self.matches[match_id].get_state()
            for connection in self.active_connections[match_id]:
                try:
                    await connection.send_text(json.dumps({"type": "state", "data": state}))
                except Exception as e:
                    print(f"Error sending state: {e}")

manager = ConnectionManager()

class UserCreate(BaseModel):
    username: str
    password: str

@app.post("/api/register")
def register(user: UserCreate):
    if database.create_user(user.username, user.password):
        return {"success": True}
    raise HTTPException(status_code=400, detail="Username already exists")

@app.post("/api/login")
def login(user: UserCreate):
    if database.verify_user(user.username, user.password):
        return {"success": True, "username": user.username}
    raise HTTPException(status_code=401, detail="Invalid credentials")

class MatchCreate(BaseModel):
    num_sets: int = 3

@app.post("/api/matches")
def create_match(match_data: MatchCreate = MatchCreate()):
    match_id = str(uuid.uuid4())[:8] # Simple 8 char code
    manager.matches[match_id] = PadelMatch(match_id, num_sets=match_data.num_sets)
    return {"match_id": match_id}

@app.websocket("/ws/{match_id}")
async def websocket_endpoint(websocket: WebSocket, match_id: str):
    if match_id not in manager.matches:
        await websocket.close(reason="Match not found")
        return

    await manager.connect(match_id, websocket)
    # Send initial state
    await websocket.send_text(json.dumps({"type": "state", "data": manager.matches[match_id].get_state()}))
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "add_point":
                team = message.get("team")
                match = manager.matches[match_id]
                match.add_point(team)
                await manager.broadcast_state(match_id)
                
    except WebSocketDisconnect:
        manager.disconnect(match_id, websocket)


@app.get("/")
def get_home():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
