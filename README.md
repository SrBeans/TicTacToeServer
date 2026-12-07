<div align="center">

# 🟡 TicTacToe 3D 4×4×4

**Tres en línea en un cubo de 4×4×4, estilo arcade, con modo local, CPU y online (LAN y WAN).**
Una aplicación de escritorio (`.exe`) y una versión web (`index.html`) que juegan entre sí mediante el mismo servidor de salas.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-exe-2E7D32)
![WebSockets](https://img.shields.io/badge/WebSockets-13%2B-F2B705)
![HTML](https://img.shields.io/badge/Web-HTML%20%2B%20JS-E34F26?logo=html5&logoColor=white)
![Tablero](https://img.shields.io/badge/Tablero-4%C3%974%C3%974%C3%974-00B7C2)
![L%C3%ADneas](https://img.shields.io/badge/L%C3%ADneas%20ganadoras-76-C0392B)

*Luis Alvarado · UTP Panamá · Grupo 1GS123 · GitHub: SrBeans*

</div>

---

## Contenido

1. [El juego](#1-el-juego)
2. [Estructura del proyecto](#2-estructura-del-proyecto)
3. [Cómo encajan las piezas](#3-cómo-encajan-las-piezas)
4. [La aplicación de escritorio (exe)](#4-la-aplicación-de-escritorio-exe) — `main.py`
5. [El modo online del exe](#5-el-modo-online-del-exe) — `netplay.py` y `server.py`
6. [La versión web](#6-la-versión-web) — `index.html`
7. [Protocolo de mensajes](#7-protocolo-de-mensajes)
8. [Instalación, ejecución y despliegue](#8-instalación-ejecución-y-despliegue)
9. [Problemas frecuentes](#9-problemas-frecuentes)

---

## 1. El juego

- Tablero **4×4×4 = 64 casillas**, mostradas como 4 niveles.
- Gana quien alinea **4 fichas** en cualquier dirección: fila, columna, pilar vertical y diagonales planas o espaciales.
- Existen exactamente **76 líneas ganadoras**: 48 rectas (16 filas + 16 columnas + 16 pilares), 24 diagonales planas (4 niveles × 2 diagonales × 3 orientaciones) y 4 diagonales del cubo.
- La casilla `(x, y, z)` se guarda como un índice único: **`i = z*16 + y*4 + x`** (0 a 63). Todo el código, el exe, la web y el servidor, usa esta misma convención, y por eso los tres se entienden.
- Modos: **1 jugador (vs CPU, fácil o difícil)**, **2 jugadores** en el mismo equipo y **Online** (LAN o WAN con código de sala).
- En online, el que empieza se alterna cada ronda: turno inicial `1 + ronda % 2`.

---

## 2. Estructura del proyecto

```
TTT_Servidor/
├── main.py                  # El juego de escritorio (pygame): lógica, gráficos, menús, pantallas online
├── netplay.py               # Cliente de red del exe (WebSocket + modo compatible HTTP) y descubrimiento LAN
├── server.py                # Servidor de salas (WebSocket + HTTP). Sirve para el exe y para la web
├── servidor.txt             # Dirección del servidor de Internet (se cambia sin recompilar)
├── requirements.txt         # pygame, websockets, pyinstaller (para compilar el exe)
├── requirements_servidor.txt# websockets (lo único que necesita el hosting)
├── render.yaml              # Configuración del despliegue en Render
├── build_exe.bat            # Compila el .exe con PyInstaller
├── assets/                  # Sonidos generados
├── tools/
│   ├── gen_sounds.py        # Genera los efectos de sonido
│   └── prueba_red_local.py  # Prueba automática de red (12 comprobaciones)
└── index.html               # Versión web (un solo archivo, sin dependencias)
```

---

## 3. Cómo encajan las piezas

```
                      ┌──────────────────────────┐
   exe (pygame)  ──►  │                          │  ◄──  web (index.html)
   netplay.Net        │   server.py  (Render)    │       WebSocket o HTTP
   WebSocket o HTTP   │   salas + reglas         │
                      └──────────────────────────┘
                                  ▲
        LAN: el anfitrión arranca este mismo server.py dentro del juego (puerto 8765)
```

- **WAN:** ambos jugadores se conectan a un servidor en Internet. Solo comparten un **código de 4 caracteres**. No hace falta abrir puertos ni conocer IPs.
- **LAN:** el anfitrión arranca el mismo servidor dentro del exe (`server.Background`). El invitado lo encuentra por un aviso UDP o escribe `CÓDIGO@IP`.
- **Cliente que se une:** `exe` y `web` son intercambiables. Uno puede crear la sala y el otro unirse.
- **Redes restringidas:** si una red bloquea WebSocket (colegios, universidades, empresas), ambos clientes cambian solos a **HTTP long-polling**, que atraviesa casi cualquier firewall.

---

## 4. La aplicación de escritorio (exe)

Archivo: **`main.py`**. Usa `pygame`. Se divide en tres bloques: lógica del juego, gráficos y la clase `Game`.

### 4.1 Lógica del juego (independiente de los gráficos)

| Función / constante | Qué hace |
|---|---|
| `build_lines()` | Genera las **76 líneas ganadoras**. Recorre cada casilla en las 26 direcciones del espacio 3D, toma 4 puntos seguidos y los guarda si caen dentro del cubo. Elimina duplicados quedándose con la menor orientación (`min(line, line[::-1])`). |
| `LINES` | Resultado de `build_lines()`: lista de 76 tuplas de 4 índices. |
| `CELL_LINES` | Para cada una de las 64 casillas, las líneas que pasan por ella. Acelera la IA. |
| `winner_of(board)` | Revisa las 76 líneas. Devuelve `(jugador, línea)` o `(0, None)`. |
| `cpu_move(board, me, hard)` | **IA de la CPU.** En fácil, el 50 % de las veces juega al azar. Si no, puntúa cada casilla libre sumando por cada línea que la cruza: líneas propias abiertas con pesos `{0:1, 1:10, 2:100, 3:5000}` y bloqueos de líneas rivales con los mismos pesos. Una línea con fichas de ambos no puntúa. Elige al azar entre las casillas de mayor puntaje. Con 3 fichas propias gana; con 3 rivales bloquea. |

### 4.2 Gráficos y efectos

| Función | Qué hace |
|---|---|
| `resource_path()` | Encuentra archivos (sonidos) tanto en modo script como dentro del `.exe` de PyInstaller. |
| `lerp`, `blur`, `add_glow` | Utilidades para mezclar colores y crear el **brillo neón**. |
| `neon_rect_surf`, `neon_rect` | Dibujan rectángulos con borde luminoso (paredes del laberinto, botones). |
| `shade_sheet`, `finish` | Dan volumen y suavizado (supersampling ×4) a los sprites. |
| `pac_sprite`, `ghost_sprite`, `pellet_sprite` | Construyen los sprites del jugador 1, del jugador 2 y de los puntos. |
| `draw_pacman`, `draw_ghost`, `draw_pellet` | Dibujan esos sprites en pantalla con animación (boca, ondas, mirada). |

### 4.3 La clase `Game`

**Estados (`self.state`):** `menu`, `controls`, `online`, `host`, `join`, `play`, `notice`. Cada uno tiene su bloque en `handle()` (eventos), `update()` (lógica por cuadro) y `draw()` (dibujo).

**Modos (`self.mode`):** `cpu`, `two` (dos jugadores) y `net` (online).

| Método | Qué hace |
|---|---|
| `__init__` | Inicia pygame, ventana, fuentes, sonidos y el estado inicial. |
| `build_static` | Pre-renderiza el fondo (laberinto neón y niveles) para no recalcularlo cada cuadro. |
| `font`, `text`, `load_sounds`, `play` | Texto con sombra y brillo, carga y reproducción de sonidos. |
| `new_round` | Vacía el tablero y reinicia turno y temporizadores. En online, el turno inicial se alterna con `1 + round_no % 2`. |
| `board_origin(z)`, `cell_at(pos)`, `cell_center(i)` | Geometría: los 4 niveles se dibujan **en escalera** (nivel 1 abajo-izquierda, nivel 4 arriba-derecha). Convierten entre píxeles e índice de casilla. |
| `place(i)` | **Pone una ficha.** Marca la casilla, reproduce el sonido, evalúa victoria o empate, actualiza el marcador y pasa el turno. Es la única función que cambia el tablero. |
| `is_cpu_turn()` | Verdadero si juega la CPU. `update()` espera un instante y llama a `cpu_move`. |
| `is_waiting()` | Online: verdadero si es el turno del rival (bloquea los clics). |
| `request_new_round()` | Siguiente ronda (Espacio, Enter o R). En online **solo se permite al terminar la partida**, y envía `{"t":"new","r":n}` para sincronizar a ambos. |
| `handle(ev)` | Eventos de teclado y ratón en menú y partida. Un clic en una casilla libre llama a `place()` (y en online también envía la jugada). |
| `update(dt)` | Avanza animaciones, el turno de la CPU y `poll_net()`. |
| `menu_buttons`, `draw_menu`, `draw_controls` | Menú principal y pantalla de controles. |
| `draw_pieces`, `draw_hud`, `draw`, `run` | Dibujo de la partida (tablero, fichas, línea ganadora, marcador) y el **bucle principal a 60 FPS**. |

---

## 5. El modo online del exe

### 5.1 Pantallas y funciones online en `main.py`

| Método | Qué hace |
|---|---|
| `online_buttons`, `handle_online`, `draw_online` | Menú online: **Crear sala por Internet (WAN)**, **Crear sala en mi red (LAN)**, **Unirse** y lista de partidas LAN encontradas. |
| `lan_rows`, `go_back_online` | Lista de partidas LAN descubiertas y navegación atrás. |
| `start_host(lan)` | Crea una sala. Con `lan=False` se conecta al servidor de Internet. Con `lan=True` arranca `server.Background` en el puerto 8765 y se conecta a `127.0.0.1`. |
| `start_connect(url, code)` | Se une a una sala existente. |
| `try_join()` | Lee lo escrito. Si trae `CÓDIGO@IP`, usa la LAN de esa IP; si solo trae el código, usa el servidor de Internet. |
| `poll_net()` | Cada cuadro **vacía la cola de eventos** de `netplay.Net` y reacciona: `room` (muestra el código y, en LAN, empieza el aviso UDP), `connected` (empieza la partida), `msg` (jugada del rival), `closed` y `error`. |
| `begin_online_game(side)` | Empieza la partida con tu lado (1 o 2), marcador a cero y ronda 0. |
| `on_net_msg(m)` | Procesa jugadas del rival (`move`, validadas: rango, casilla libre y que sea su turno), rondas nuevas (`new`) y desconexión (`left`). |
| `leave_net()`, `stop_discovery()` | Cierran la conexión, detienen el servidor local y los avisos UDP. |

### 5.2 `netplay.py` — el cliente de red

| Elemento | Qué hace |
|---|---|
| `server_url()` | Dirección del servidor, con esta prioridad: variable `TTT_SERVER` → archivo `servidor.txt` → constante `SERVER_URL`. Así se cambia el servidor **sin recompilar**. |
| `lan_url(ip)`, `local_ips()` | Construyen la dirección LAN y obtienen las IPs del equipo. |
| `class Net` | Conexión con el servidor. **Corre en un hilo aparte** y entrega eventos por una cola (`self.q`) para no congelar el juego. |
| `Net.create()` / `Net.join(code)` | Piden crear una sala o unirse a una. |
| `Net._run()` | Secuencia de conexión: (1) `_wake()` despierta el hosting gratis por HTTPS; (2) intenta **WebSocket** (8 s); (3) si falla, cambia a `_run_lp()`. |
| `Net._wake()` | Consulta `/health` hasta ~80 s (Render gratis tarda ~1 min en despertar). |
| `Net._run_lp()` | **Modo compatible:** abre sesión (`/lp/open`) y consulta mensajes sin parar (`/lp/poll`). |
| `Net._dispatch(m)` | Traduce mensajes del servidor a eventos de la cola: `room`, `connected`, `msg`, `error`. |
| `Net.send(obj)`, `Net.close()` | Envían una jugada por WebSocket o por `/lp/send` (en orden), y cierran. |
| `class Beacon` | El anfitrión LAN envía por **UDP broadcast** (puerto 5556) cada segundo: `TTT4D2\|nombre\|puerto\|código`. |
| `class Finder` | El invitado escucha esos avisos. `get()` devuelve `[(ip, nombre, puerto, código)]`. |

### 5.3 `server.py` — el servidor de salas

El servidor **es la autoridad**: valida cada jugada, así que ni un cliente modificado puede hacer trampa.

| Elemento | Qué hace |
|---|---|
| `build_lines()`, `check_result(board)` | Mismas 76 líneas; calcula victoria (1 o 2) o empate (3). |
| `class Room` | Una sala: tablero, turno, ronda, resultado y los dos jugadores. `reset(rnd)`, `side_of(ws)`, `other(ws)`. |
| `Server.new_code()` | Código de 4 caracteres del alfabeto `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (sin letras confusas como I, O, 0, 1). |
| `Server.handler(ws)` | Recibe los mensajes de una conexión WebSocket (máx. 2048 bytes). |
| `Server.on_msg(ws, m)` | **Corazón del servidor.** `create` → nueva sala; `join` → une al segundo jugador y envía `start` a ambos; `move` → valida (turno, rango 0–63, casilla libre), actualiza el tablero, calcula el resultado y reenvía al rival; `new` → solo se acepta tras un resultado y con `r == ronda + 1`. |
| `Server.on_close(ws)` | Si alguien se va, avisa al otro con `left` y borra la sala. |
| `Server.process_request()` | Atiende peticiones **HTTP** en el mismo puerto: `/` y `/health` → `ok`; `/lp/open`, `/lp/send`, `/lp/poll`, `/lp/close` → modo compatible. Deja pasar los WebSocket normales. |
| `class LPConn` | Hace que una sesión HTTP se comporte como una conexión WebSocket (cola de mensajes), así `on_msg` funciona igual para ambas. |
| `Server.reaper()` | Cierra sesiones HTTP inactivas más de 45 s. |
| `serve_forever()` | Arranca el servidor en el puerto de la variable `PORT` (Render usa 10000). |
| `class Background` | Ejecuta el servidor en un hilo dentro del juego (modo LAN, puerto 8765). |

---

## 6. La versión web

Archivo: **`index.html`**. Es una sola página: HTML + CSS + JavaScript, sin librerías ni instalación. Se puede abrir desde GitHub Pages en computador o celular y **replica el diseño, los menús y las animaciones del exe**.

### 6.1 Pantallas

`menu` · `controls` · `online` · `diag` (probar conexión) · `lobby` (esperando rival) · `join` · `game`. La función `show(id)` activa una y oculta el resto (con animación de aparición).

### 6.2 Funciones por bloque

**Configuración y estado**

| Elemento | Qué hace |
|---|---|
| `DEFAULT_SERVER`, `SERVER`, `HTTP` | Dirección del servidor (`wss://…`) y su equivalente `https://…`. Se puede cambiar con `?server=` en la URL. |
| `?c=CODIGO` | Abre la página directamente en "Unirse" con el código escrito (útil para compartir un enlace). |
| `G` | Objeto con el estado de la partida: tablero, turno, lado, modo, marcador, ronda, transporte de red. |

**Reglas (igual que el exe)**

| Función | Qué hace |
|---|---|
| `LINES` | Las mismas 76 líneas, generadas al cargar. |
| `resultOf(board)` | Devuelve el ganador y su línea, o empate. |
| `cpuMove(board, me, hard)` | **Misma IA que el exe** (misma puntuación y pesos). |

**Sonido (WebAudio, sin archivos)**

| Función | Qué hace |
|---|---|
| `ac()` | Crea el contexto de audio al primer clic (los navegadores lo exigen). |
| `tone(f0, f1, dur, type, vol, delay)` | Sintetiza un tono con barrido de frecuencia. |
| `sfx` | Efectos: colocar ficha, victoria, empate, error, inicio. |
| `syncSnd()` | Botón 🔊/🔇 (se recuerda en `localStorage`). |

**Red (con respaldo automático)**

| Función | Qué hace |
|---|---|
| `fetchT(url, ms)` | `fetch` con tiempo límite. |
| `wakeServer()` | Consulta `/health` hasta 80 s para despertar Render. |
| `openWS()` | Abre un WebSocket con límite de 7 s. |
| `openLP()` | **Modo compatible:** abre `/lp/open` y encadena `/lp/poll`. Las jugadas salen por `/lp/send` en orden. |
| `connect(first, setMsg)` | **Orquesta todo:** despierta el servidor → intenta WebSocket → si falla, muestra "Tu red bloquea WebSocket; usando el modo compatible…" y usa HTTP. |
| `onNet(m)` | Procesa `room`, `start`, `move`, `new`, `left` y `error`. |
| `connLost()`, `endOnline()`, `closeTransport()`, `wsSend()` | Pérdida de conexión, fin de la partida online y envío por el transporte activo. |
| `runDiag()` | **Probar conexión:** comprueba HTTPS, WebSocket y modo compatible, y explica qué hacer según el resultado. |

**Partida**

| Función | Qué hace |
|---|---|
| `startLocal(mode)`, `beginOnline(side)` | Empiezan una partida local/CPU u online. |
| `newRound()`, `nextRound()`, `resetScores()` | Nueva ronda y marcador. |
| `canPlay()`, `isMine(w)` | Decide si puedes jugar ahora (turno, modo, partida activa). |
| `humanMove(i)` | Tu jugada: en online la envía al servidor y la aplica. |
| `place(i)` | Aplica una ficha, evalúa resultado, sonido, vibración y cartel final. |
| `cpuMaybe()` | Programa la jugada de la CPU con una pequeña pausa. |
| `render()` | Actualiza marcadores, turno, resaltados y la vista activa. |

**Vistas**

| Función | Qué hace |
|---|---|
| `build2d()`, `render2d()` | **Vista 2D:** 4 tarjetas, una por nivel; en pantallas anchas se colocan **en escalera**, como en el exe. Marca casillas jugables, la última jugada y la línea ganadora. |
| `size3d()`, `P3()`, `draw3d()` | **Vista 3D:** dibujo en `<canvas>` con **proyección en perspectiva propia**. Se rota arrastrando, se acerca con la rueda o con dos dedos. |
| `pick3d(px, py)` | Convierte un clic o toque en la casilla 3D más cercana. |
| `setView(v)` | Cambia entre 2D y 3D (se recuerda). |

**Animaciones:** puntos flotantes de fondo, título que late, botones que entran escalonados, orbe que "come" puntos perseguido por el diamante, "¡LISTO!" parpadeante, pulso en el turno y destello de la línea ganadora.

**Teclado:** `Esc` salir · `Espacio` o `Enter` siguiente ronda · `R` reiniciar (solo sin online).

> Los personajes de la web son originales (un **orbe** amarillo y un **diamante** rosa). Si quieres usar tus propias imágenes, coloca `p1.png` y `p2.png` junto al `index.html`; se usan automáticamente.

---

## 7. Protocolo de mensajes

JSON de una línea. Funciona igual por WebSocket y por HTTP.

| Dirección | Mensaje | Significado |
|---|---|---|
| cliente → servidor | `{"t":"create"}` | Crear una sala |
| servidor → cliente | `{"t":"room","code":"AB3K"}` | Sala creada; comparte este código |
| cliente → servidor | `{"t":"join","code":"AB3K"}` | Unirse |
| servidor → ambos | `{"t":"start","side":1\|2}` | Ya hay dos jugadores; tu lado |
| cliente → servidor | `{"t":"move","i":37}` | Mi jugada en la casilla 37 |
| servidor → rival | `{"t":"move","i":37}` | Jugada validada |
| cliente → servidor | `{"t":"new","r":2}` | Siguiente ronda (solo tras un resultado) |
| servidor → rival | `{"t":"new","r":2}` | Reinicia el tablero |
| servidor → cliente | `{"t":"left"}` | El rival se desconectó |
| servidor → cliente | `{"t":"error","msg":"…"}` | Código inexistente, sala llena, etc. |

**Rutas HTTP (modo compatible):**

| Ruta | Función |
|---|---|
| `GET /health` | Devuelve `ok`. Sirve para despertar el hosting y probar la red. |
| `GET /lp/open?m=<json>` | Crea una sesión con el primer mensaje; devuelve `{"sid":"…"}`. |
| `GET /lp/send?sid=…&m=<json>` | Envía un mensaje. |
| `GET /lp/poll?sid=…` | Espera hasta 25 s y devuelve `{"m":[…],"closed":false}`. |
| `GET /lp/close?sid=…` | Cierra la sesión. |

---

## 8. Instalación, ejecución y despliegue

**Jugar en local (sin compilar)**
```bash
pip install -r requirements.txt
python main.py
```

**Compilar el exe (Windows)**
```bat
build_exe.bat
```
El `.exe` queda en `dist/`. Copia junto a él `servidor.txt` y la carpeta `_CommonRedist` si la usas.

**Servidor en Render (gratis)**

| Campo | Valor |
|---|---|
| Build Command | `pip install -r requirements_servidor.txt` |
| Start Command | `python server.py` |
| Variables | `PYTHON_VERSION=3.12.3`, `PYTHONUNBUFFERED=1` |

El log debe mostrar `Servidor TicTacToe 4x4x4 escuchando en el puerto 10000`. Para comprobarlo, abre `https://TU-SERVICIO.onrender.com/health`: debe responder `ok`.

**Dirección del servidor en el exe:** escríbela en `servidor.txt`, por ejemplo `wss://tictactoeserver-6ocy.onrender.com`.

**Web en GitHub Pages:** sube `index.html` a la raíz → Settings → Pages → rama `main`, `/ (root)`. Queda en `https://TU-USUARIO.github.io/TU-REPO/`.

**Probar la red automáticamente**
```bash
python tools/prueba_red_local.py
```
Ejecuta 12 comprobaciones: crear sala, código inexistente, turnos, tableros iguales, jugadas inválidas, victoria, reinicio, desconexión, LAN y servidor caído.

---

## 9. Problemas frecuentes

| Problema | Causa y solución |
|---|---|
| La primera conexión tarda ~1 minuto | Render gratis duerme tras 15 min sin uso. Es normal; el juego espera y reintenta. |
| No aparece el mensaje "escuchando en el puerto" en el log | Falta `PYTHONUNBUFFERED=1` en Render. |
| Build en Render: `requirements.txt not found` | El Build Command debe ser `pip install -r requirements_servidor.txt`. |
| El exe no conecta | Revisa `servidor.txt`: debe empezar por `wss://` y no tener espacios. |
| Funciona con datos móviles pero no con el Wi-Fi de la universidad | La red bloquea WebSocket o el dominio. El modo compatible HTTP lo resuelve en el primer caso. Usa **Online → Probar conexión** para ver cuál es. Si bloquean el dominio completo, usa datos móviles u otra red. |
| Con VPN sigue sin conectar | Algunas VPN no cambian el filtro del dominio de la red. Prueba sin VPN o con datos móviles. |
| Pulsar R online | Está deshabilitado a mitad de partida para no desincronizar a los jugadores. |
| La web no se actualiza en Pages | Espera 1–2 minutos y recarga con `Ctrl+F5`. |

---

<div align="center">

**Tecnologías:** Python · pygame · websockets · asyncio · HTML5 Canvas · WebAudio · Render · GitHub Pages

</div>
