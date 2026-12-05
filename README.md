# Catálogo de documentos – Proyecto DevOps (Semana 6)

![CI](https://github.com/jnjimmy/s6-proyecto-devops/actions/workflows/ci-pipeline.yml/badge.svg)

Solución web local para una unidad administrativa que hoy maneja sus documentos de consulta en carpetas compartidas y correos, con versiones distintas en cada equipo. El proyecto publica **un catálogo único** con la versión vigente de cada documento, permite **filtrar por categoría** y muestra **el estado del servicio**. Todo se levanta con un solo comando y se valida automáticamente en cada cambio mediante GitHub Actions.

## Arquitectura

```
Navegador ──► frontend (Nginx:alpine) ──► api (Python Flask)
 localhost:8080     puerto 80 del contenedor      puerto interno 5000
                    └──────── red interna "red-documentos" ────────┘
```

| Servicio | Tecnología | Función | Puerto |
|---|---|---|---|
| `frontend` | Nginx:alpine | Sirve la interfaz y reenvía `/api/*` y `/health` al servicio `api` | `8080:80` (publicado) |
| `api` | Python 3.12 + Flask + Gunicorn | Entrega el catálogo simulado y su estado | `5000` (solo interno, sin publicar) |

**Endpoints de la API**

| Ruta | Descripción |
|---|---|
| `GET /health` | Estado del servicio, versión y cantidad de documentos cargados |
| `GET /api/documentos` | Catálogo completo |
| `GET /api/documentos?categoria=Normativa` | Catálogo filtrado por categoría |
| `GET /api/documentos/DOC-003` | Un documento por su código |
| `GET /api/categorias` | Categorías y cantidad de documentos en cada una |

## Estructura del repositorio

```
s6-proyecto-devops/
├── frontend/
│   ├── src/                 # index.html, styles.css, app.js
│   └── Dockerfile
├── api/
│   ├── src/                 # app.py y data/documentos.json (datos simulados)
│   ├── tests/               # pruebas pytest de la API
│   ├── requirements.txt
│   └── Dockerfile
├── config/
│   └── nginx.conf           # proxy del frontend hacia http://api:5000
├── .github/workflows/
│   └── ci-pipeline.yml      # build, test, validación y deploy simulado
├── compose.yaml             # definición declarativa de los servicios
├── .env.example             # variables de ejemplo con valores ficticios
├── .gitignore
├── README.md
└── evidencias/              # capturas de la ejecución local
```

## Requisitos

- Docker Desktop (incluye Docker Compose v2) en ejecución
- Git
- Opcional, para correr las pruebas sin Docker: Python 3.12

## Instalación y ejecución

```bash
# 1. Clonar el repositorio
git clone https://github.com/jnjimmy/s6-proyecto-devops.git
cd s6-proyecto-devops

# 2. Crear el archivo de variables a partir del ejemplo
cp .env.example .env          # En PowerShell: Copy-Item .env.example .env

# 3. Validar la configuración
docker compose config --quiet

# 4. Construir y levantar los servicios en segundo plano
docker compose up -d --build

# 5. Revisar que ambos servicios estén "healthy"
docker compose ps
```

Luego abra **http://localhost:8080** en el navegador.

## Configuración (variables de entorno)

| Variable | Uso | Valor de ejemplo |
|---|---|---|
| `FRONTEND_PORT` | Puerto del computador para el frontend | `8080` |
| `APP_ENV` | Entorno informado por `/health` | `desarrollo` |
| `API_VERSION` | Versión informada por la API | `1.0.0` |
| `NOMBRE_UNIDAD` | Nombre mostrado en el catálogo | `Unidad Administrativa de Documentación` |
| `API_SECRET_KEY` | Valor sensible **obligatorio** | ficticio en `.env.example` |

Si `API_SECRET_KEY` no está definida, `docker compose` se detiene con un mensaje que indica cómo corregirlo.

## Pruebas y verificación

```bash
# Estado de la API pasando por el proxy de Nginx
curl http://localhost:8080/health

# Catálogo de documentos
curl http://localhost:8080/api/documentos

# Comunicación interna: el frontend llega a la API por su nombre de servicio
docker compose exec frontend wget -qO- http://api:5000/health

# La API NO está publicada en el anfitrión (debe fallar)
curl --max-time 3 http://localhost:5000/health

# Logs de cada servicio
docker compose logs api
docker compose logs frontend

# Pruebas unitarias sin Docker (opcional)
pip install -r api/requirements-dev.txt
pytest api/tests -v
```

## Detener el entorno

```bash
docker compose down        # detiene y elimina contenedores y red (conserva el volumen)
docker compose down -v     # además elimina el volumen api-registros
```

## Pipeline de GitHub Actions

El archivo `.github/workflows/ci-pipeline.yml` se ejecuta con cada `push` y `pull_request` hacia `main`:

1. **Validar compose.yaml**: crea `.env` desde el ejemplo y ejecuta `docker compose config`.
2. **Build y pruebas**: pruebas unitarias con pytest, build de ambas imágenes, levantamiento con espera de healthchecks, pruebas de `/health` y `/api/documentos`, prueba de comunicación interna y verificación de que el puerto 5000 no está expuesto.
3. **Escaneo de imágenes (Trivy)**: práctica complementaria e informativa de DevSecOps.
4. **Deploy simulado**: solo con `push` a `main`. Muestra los comandos de despliegue y de rollback, sin publicar en servidores externos.

## Seguridad

- El archivo `.env` real está excluido en `.gitignore`. El repositorio solo contiene `.env.example`, con valores ficticios.
- La API no publica su puerto: solo es accesible dentro de la red `red-documentos`.
- La imagen de la API se ejecuta con un usuario sin privilegios (`appuser`).
- La configuración de Nginx se monta en modo solo lectura, oculta la versión del servidor y agrega cabeceras de seguridad.
- El workflow usa permisos mínimos (`contents: read`) e incluye un escaneo de vulnerabilidades de las imágenes.

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `required variable API_SECRET_KEY is missing a value` | No existe el archivo `.env` | `cp .env.example .env` |
| `port is already allocated` | El puerto 8080 está ocupado | Cambiar `FRONTEND_PORT` en `.env` |
| El frontend queda en estado `waiting` | La API todavía no está `healthy` | Revisar `docker compose logs api` |
| La interfaz dice "Servicio no disponible" | La API está detenida | `docker compose up -d` |
