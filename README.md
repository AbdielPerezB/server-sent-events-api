# AI Agent SSE — Producción con FastAPI + Redis Pub/Sub

Agente de IA con streaming token a token usando **Server-Sent Events (SSE)**, **FastAPI**, y **Redis Pub/Sub** como bus de eventos. Diseñado para escalar horizontalmente sin Celery.

## Estructura del proyecto

```
ai-agent-sse/
├── app/
│   ├── main.py                  # FastAPI app + lifespan
│   ├── api/
│   │   └── routes.py            # POST /chat  y  GET /chat/{id}/stream
│   ├── core/
│   │   ├── config.py            # Configuración via variables de entorno
│   │   ├── events.py            # Modelos de eventos SSE (AgentEvent)
│   │   └── redis.py             # Connection pool de Redis
│   ├── agents/
│   │   └── agent.py             # Lógica del agente — reemplaza con el tuyo
│   └── services/
│       ├── publisher.py         # El agente usa esto para emitir eventos
│       └── stream.py            # Documentación del flujo SSE
├── tests/
│   └── test_stream.py           # Tests de integración
├── nginx/
│   └── nginx.conf               # Config crítica para SSE (proxy_buffering off)
├── scripts/
│   └── test_sse.py              # Prueba el stream desde la terminal
├── Dockerfile                   # Multi-stage, usuario no-root
├── docker-compose.yml           # App + Redis + Nginx
├── requirements.txt
└── .env.example
```

## Flujo de datos

```
POST /chat
  └─► asyncio.create_task(run_agent)
        └─► agente publica eventos → Redis canal "run:{id}"

GET /chat/{id}/stream
  └─► SSE stream se suscribe al canal Redis
        └─► reenvía cada evento al cliente en tiempo real
```


## Configuración de producción

| Variable | Default | Descripción |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379` | URL de Redis |
| `REDIS_MAX_CONNECTIONS` | `100` | Pool de conexiones Redis |
| `SSE_HEARTBEAT_INTERVAL` | `15` | Segundos entre heartbeats |
| `SSE_MAX_QUEUE_SIZE` | `100` | Buffer de eventos por conexión |
| `RUN_TTL_SECONDS` | `3600` | TTL de canales Redis |
| `ANTHROPIC_API_KEY` | — | API key de Anthropic |

## Eventos SSE

El cliente recibe eventos JSON en este formato:

```javascript
// Progreso del agente
{ "type": "progress", "content": "Buscando información...", "metadata": {} }

// Token del LLM (llegan uno a uno)
{ "type": "token", "content": "Hola", "metadata": {} }

// El agente llamó a una herramienta
{ "type": "tool_call", "content": "web_search", "metadata": { "query": "..." } }

// Error recuperable
{ "type": "error", "content": "...", "metadata": {} }

// Fin del stream
{ "type": "done", "content": "", "metadata": {} }
```

## Despliegue
**Primera vez:**
```
#Despliegue
docker compose up -d

# Ver cuántas instancias hay corriendo
docker compose ps
```

**Para versionamiento**
1. Paso 1. Agrega el tag de la nueva versión en `docker-compose.yml`:
```
app:
    build: .
    image: corrector-textos-legales-con-ia:v1
```
2. Ejecuta:
```
docker compose up -d app
```

**Volver a la versión anterior:**
1. Modifica  el tag de `corrector-textos-legales-con-ia:v1`
2. Ejecuta:
```
docker compose up -d app
```
El punto clave es que `docker compose up -d app` solo reinicia el servicio `app`. Redis y Nginx siguen corriendo sin interrupción

**Para escalamiento horizontal**
```
# Levantar 3 instancias de app (Nginx distribuye entre ellas)
docker compose up --scale app=3

# Ver cuántas instancias hay corriendo
docker compose ps
```
