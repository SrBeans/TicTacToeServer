<div align="center">

# 🟡 TicTacToe 3D 4×4×4 · Servidor de salas

**Servidor WebSocket para el juego multijugador estilo Pac-Man.**
Crea una sala, comparte un código de 4 caracteres y juega contra alguien en otra red.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![WebSockets](https://img.shields.io/badge/WebSockets-13%2B-F2B705)
![Tablero](https://img.shields.io/badge/Tablero-4%C3%974%C3%974-00B7C2)
![L%C3%ADneas](https://img.shields.io/badge/L%C3%ADneas%20ganadoras-76-C0392B)
![Hosting](https://img.shields.io/badge/Deploy-Render-46E3B7?logo=render&logoColor=white)

</div>

---

## 📖 Qué es esto

Este repositorio contiene **solo el servidor** del juego *TicTacToe 3D 4×4×4* (proyecto semestral, Universidad Tecnológica de Panamá). La aplicación del juego (`TicTacToe.exe`) se conecta a este servidor para emparejar a dos jugadores.

Sin servidor, los jugadores tendrían que conocer la IP del otro, abrir puertos del router o usar una VPN. Con él, **los dos se conectan al servidor** y se unen con un código:

```mermaid
sequenceDiagram
    participant A as Jugador A (Pac-Man)
    participant S as Servidor
    participant B as Jugador B (Fantasma)
    A->>S: create
    S-->>A: room { code: "K7P2" }
    B->>S: join { code: "K7P2" }
    S-->>A: start { side: 1 }
    S-->>B: start { side: 2 }
    A->>S: move { i: 21 }
    S-->>B: move { i: 21 }
    B->>S: move { i: 5 }
    S-->>A: move { i: 5 }
```

## ✨ Características

- 🔑 **Salas por código** de 4 caracteres (alfabeto sin `0/O/1/I` para evitar confusiones).
- ♟️ **El servidor es la autoridad:** valida turno, rango (0–63) y casilla libre antes de reenviar cada jugada.
- 🏆 **Detecta victoria y empate** con las 76 líneas ganadoras del tablero 4×4×4.
- 🔁 **Rondas sincronizadas:** al terminar, cualquiera pide la siguiente y empieza el otro jugador.
- 🔌 **Aviso de desconexión** al rival y limpieza automática de salas.
- 🌐 **Sin VPN ni puertos abiertos** en el router: los jugadores solo salen a Internet.
- 🛡️ Mensajes mal formados o de más de 2 KB se descartan; cada sala admite solo 2 jugadores.

## 📁 Archivos

| Archivo | Para qué sirve |
|---|---|
| `server.py` | Servidor de salas (WebSocket) |
| `requirements_servidor.txt` | Dependencias (`websockets>=13`) |
| `render.yaml` | Configuración de despliegue en Render |
| `README.md` | Este documento |

## 🚀 Ejecutar en tu computadora

```bash
pip install -r requirements_servidor.txt
python server.py
```

Debe mostrar: `Servidor TicTacToe 4x4x4 escuchando en el puerto 8765`.
El puerto se toma de la variable `PORT` (si no existe, usa `8765`).

Para probar el juego contra tu servidor local, escribe en `servidor.txt` (junto a `TicTacToe.exe`):

```
ws://127.0.0.1:8765
```

## ☁️ Desplegar en Render (plan gratuito)

1. Sube este repositorio a GitHub (archivos en la **raíz**).
2. En [render.com](https://render.com) crea una cuenta con **Sign in with GitHub**.
3. **New → Web Service** y selecciona este repositorio.
4. Configura:

   | Campo | Valor |
   |---|---|
   | Runtime | Python |
   | Plan | Free |
   | Build command | `pip install -r requirements_servidor.txt` |
   | Start command | `python server.py` |

   *(Si usas `render.yaml`, Render toma estos valores solo.)*
5. Espera el estado **Live** y copia la dirección `https://NOMBRE.onrender.com`.
6. En el juego, escribe en `servidor.txt` la misma dirección con `wss://`:

   ```
   wss://NOMBRE.onrender.com
   ```

> [!NOTE]
> En el plan gratuito el servidor se **duerme tras ~15 minutos sin uso**; la primera conexión puede tardar cerca de 1 minuto. El juego espera hasta 70 segundos y muestra «Conectando con el servidor…». Las condiciones de los planes cambian: confírmalas en la página del hosting.

> [!TIP]
> Abrir la dirección en el navegador no muestra el juego: es un servidor de WebSocket. La prueba real es crear una sala desde la aplicación.

## 🔌 Protocolo

Mensajes JSON, uno por frame de WebSocket.

| Mensaje | Sentido | Función |
|---|---|---|
| `{"t":"create"}` | cliente → servidor | Crear una sala |
| `{"t":"room","code":"K7P2"}` | servidor → cliente | Código de la sala creada |
| `{"t":"join","code":"K7P2"}` | cliente → servidor | Unirse a una sala |
| `{"t":"start","side":1\|2}` | servidor → ambos | Inicia la partida (1 = Pac-Man, 2 = Fantasma) |
| `{"t":"move","i":21}` | cliente ↔ servidor | Jugada; casilla `i = z·16 + y·4 + x` (0–63) |
| `{"t":"new","r":1}` | cliente ↔ servidor | Nueva ronda tras ganar o empatar |
| `{"t":"left"}` | servidor → cliente | El oponente se desconectó |
| `{"t":"error","msg":"…"}` | servidor → cliente | Código inexistente o sala llena |

## 🧪 Probar con un cliente mínimo

```python
import json
from websockets.sync.client import connect

a = connect("ws://127.0.0.1:8765")
a.send(json.dumps({"t": "create"}))
code = json.loads(a.recv())["code"]

b = connect("ws://127.0.0.1:8765")
b.send(json.dumps({"t": "join", "code": code}))
print(json.loads(a.recv()), json.loads(b.recv()))   # start side 1 / side 2
```

## 🔒 Seguridad

- No hay credenciales ni claves en el código.
- Con `wss://` el tráfico va cifrado por TLS (lo provee el hosting).
- **Limitación conocida:** un código de 4 caracteres podría adivinarse por fuerza bruta con intentos repetidos. Para producción: límite de intentos y códigos más largos.

## 🗺️ Siguientes pasos

- [ ] Versión web del juego usando este mismo servidor.
- [ ] Límite de intentos y códigos más largos.
- [ ] Reconexión tras una caída breve.

---

<div align="center">

Proyecto semestral · Organización y Arquitectura de Computadoras I · Universidad Tecnológica de Panamá
**Autor:** Luis Alvarado

</div>
