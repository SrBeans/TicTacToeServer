"""
Servidor de salas para TicTacToe 3D 4x4x4 (WebSocket).

Dos jugadores se conectan al servidor: uno crea una sala (recibe un código de 4
caracteres) y el otro se une con ese código. El servidor valida las jugadas y las
reenvía al rival.

Uso:   python server.py            (puerto 8765, o el de la variable PORT del hosting)
LAN:   el juego puede arrancar este mismo servidor dentro de la aplicación.

Mensajes (JSON, un mensaje por frame):
  cliente -> servidor: {"t":"create"} | {"t":"join","code":"K7P2"} | {"t":"move","i":21} | {"t":"new","r":1}
  servidor -> cliente: {"t":"room","code":"K7P2"} | {"t":"start","side":1|2} | {"t":"move","i":21}
                       | {"t":"new","r":1} | {"t":"left"} | {"t":"error","msg":"..."}
"""
import asyncio
import json
import os
import random
import threading

from websockets.asyncio.server import serve

PORT_DEFAULT = 8765
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"      # sin 0/O/1/I para evitar confusiones


def build_lines():
    L = set()
    r = range(4)
    for a in r:
        for b in r:
            L.add(tuple(a * 16 + b * 4 + c for c in r))        # x
            L.add(tuple(a * 16 + c * 4 + b for c in r))        # y
            L.add(tuple(c * 16 + a * 4 + b for c in r))        # z
    for a in r:
        L.add(tuple(a * 16 + c * 4 + c for c in r)); L.add(tuple(a * 16 + c * 4 + 3 - c for c in r))
        L.add(tuple(c * 16 + a * 4 + c for c in r)); L.add(tuple(c * 16 + a * 4 + 3 - c for c in r))
        L.add(tuple(c * 16 + c * 4 + a for c in r)); L.add(tuple(c * 16 + (3 - c) * 4 + a for c in r))
    L.add(tuple(c * 16 + c * 4 + c for c in r)); L.add(tuple(c * 16 + c * 4 + 3 - c for c in r))
    L.add(tuple(c * 16 + (3 - c) * 4 + c for c in r)); L.add(tuple(c * 16 + (3 - c) * 4 + 3 - c for c in r))
    return sorted(L)


LINES = build_lines()          # 76 líneas


def check_result(board):
    for ln in LINES:
        v = board[ln[0]]
        if v and all(board[i] == v for i in ln):
            return v
    return "draw" if all(board) else None


class Room:
    def __init__(self, code, host_ws):
        self.code = code
        self.players = {1: host_ws, 2: None}
        self.reset(0)

    def reset(self, rnd):
        self.board = [0] * 64
        self.round = rnd
        self.turn = 1 + rnd % 2
        self.result = None

    def side_of(self, ws):
        for s, w in self.players.items():
            if w is ws:
                return s
        return 0

    def other(self, ws):
        return self.players[3 - self.side_of(ws)]


class Server:
    def __init__(self):
        self.rooms = {}
        self.where = {}          # ws -> Room

    def new_code(self):
        while True:
            c = "".join(random.choice(ALPHABET) for _ in range(4))
            if c not in self.rooms:
                return c

    async def send(self, ws, obj):
        if ws is None:
            return
        try:
            await ws.send(json.dumps(obj))
        except Exception:
            pass

    async def handler(self, ws):
        try:
            async for raw in ws:
                if len(raw) > 2048:
                    break
                try:
                    m = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(m, dict):
                    await self.on_msg(ws, m)
        except Exception:
            pass
        finally:
            await self.on_close(ws)

    async def on_msg(self, ws, m):
        t = m.get("t")
        room = self.where.get(ws)
        if t == "create" and room is None:
            code = self.new_code()
            room = Room(code, ws)
            self.rooms[code] = room
            self.where[ws] = room
            await self.send(ws, {"t": "room", "code": code})
        elif t == "join" and room is None:
            code = str(m.get("code", "")).strip().upper()[:4]
            r = self.rooms.get(code)
            if r is None:
                await self.send(ws, {"t": "error", "msg": "No existe una sala con ese código."})
            elif r.players[2] is not None:
                await self.send(ws, {"t": "error", "msg": "La sala ya está llena."})
            else:
                r.players[2] = ws
                self.where[ws] = r
                await self.send(r.players[1], {"t": "start", "side": 1})
                await self.send(ws, {"t": "start", "side": 2})
        elif room is not None and room.players[2] is not None:
            side = room.side_of(ws)
            if t == "move":
                i = m.get("i")
                if (isinstance(i, int) and not isinstance(i, bool) and 0 <= i < 64 and not room.result
                        and side == room.turn and not room.board[i]):
                    room.board[i] = side
                    room.result = check_result(room.board)
                    room.turn = 3 - side
                    await self.send(room.other(ws), {"t": "move", "i": i})
            elif t == "new":
                r = m.get("r")
                if room.result and isinstance(r, int) and not isinstance(r, bool) and r == room.round + 1:
                    room.reset(r)
                    await self.send(room.other(ws), {"t": "new", "r": r})

    async def on_close(self, ws):
        room = self.where.pop(ws, None)
        if room is None:
            return
        other = room.other(ws)
        if other is not None:
            await self.send(other, {"t": "left"})
            self.where.pop(other, None)
            try:
                await other.close()
            except Exception:
                pass
        self.rooms.pop(room.code, None)


async def serve_forever(host, port, stop_event=None):
    srv = Server()
    async with serve(srv.handler, host, port, max_size=4096, ping_interval=20, ping_timeout=30):
        if stop_event is None:
            await asyncio.Future()
        else:
            await stop_event.wait()


class Background:
    """Servidor dentro de la aplicación (modo LAN). start() devuelve '' si todo va bien, o el error."""

    def __init__(self, port=PORT_DEFAULT):
        self.port = port
        self.loop = None
        self.stop_event = None
        self.err = ""
        self.ready = threading.Event()

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()
        self.ready.wait(5)
        return self.err

    def _run(self):
        async def main():
            self.stop_event = asyncio.Event()
            self.loop = asyncio.get_running_loop()
            try:
                srv = Server()
                async with serve(srv.handler, "0.0.0.0", self.port, max_size=4096):
                    self.ready.set()
                    await self.stop_event.wait()
            except OSError as e:
                self.err = f"No se pudo abrir el puerto {self.port}: {e}"
                self.ready.set()
        asyncio.run(main())

    def stop(self):
        if self.loop and self.stop_event:
            self.loop.call_soon_threadsafe(self.stop_event.set)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", PORT_DEFAULT))
    print(f"Servidor TicTacToe 4x4x4 escuchando en el puerto {port}")
    asyncio.run(serve_forever("0.0.0.0", port))
