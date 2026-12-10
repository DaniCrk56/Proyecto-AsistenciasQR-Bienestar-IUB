# Sistema de Gestión de Eventos y Asistencia QR – Bienestar IUB

Sistema web desarrollado para gestionar eventos institucionales y controlar la asistencia de los participantes mediante códigos QR.

## Descripción

La aplicación permite administrar eventos, gestionar inscripciones, validar asistencias mediante códigos QR y consultar reportes y estadísticas. También cuenta con una versión móvil para facilitar el acceso al sistema.

## Tecnologías utilizadas

**Frontend**
- SvelteKit
- JavaScript
- HTML y CSS

**Backend**
- Python
- FastAPI
- Uvicorn

**Base de datos**
- PostgreSQL
- Neon

**Otras herramientas**
- Power BI
- Gmail API
- Capacitor
- Render

## Funcionalidades

- Inicio de sesión y control de acceso por roles.
- Gestión y consulta de eventos.
- Inscripción de participantes.
- Generación y lectura de códigos QR.
- Registro y consulta de asistencias.
- Generación de reportes en PDF y Excel.
- Envío de reportes por correo electrónico.
- Visualización de estadísticas mediante Power BI.
- Aplicación móvil para dispositivos Android.

## Estructura del repositorio

```text
Proyecto-AsistenciasQR-Bienestar-IUB/
│
├── app/                         # Backend FastAPI
│   ├── api/                     # Rutas y endpoints
│   ├── core/                    # Configuración y utilidades
│   ├── models/                  # Modelos
│   └── repositories/            # Acceso a datos
│
├── FrontSvelte/                 # Aplicación frontend
│
├── Proyecto-BaseDeDatosAuxiliar/
│
├── main.py                      # Punto de entrada de FastAPI
├── requirements.txt             # Dependencias del backend
├── config.txt                   # Configuración del proyecto
└── README.md
```

## Instalación y ejecución

### 1. Clonar el repositorio

```bash
git clone https://github.com/DaniCrk56/Proyecto-AsistenciasQR-Bienestar-IUB.git
cd Proyecto-AsistenciasQR-Bienestar-IUB
```

### 2. Configurar el backend

Crear y activar un entorno virtual:

```bash
python -m venv venv
```

En Windows:

```bash
venv\Scripts\activate
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Iniciar el servidor:

```bash
uvicorn main:app --reload
```

La documentación interactiva de la API estará disponible en:

http://127.0.0.1:8000/docs

### 3. Configurar el frontend

Ingresar a la carpeta:

```bash
cd FrontSvelte
```

Instalar dependencias:

```bash
npm install
```

Iniciar el entorno de desarrollo:

```bash
npm run dev
```

## Aplicación desplegada

- **Frontend:** https://bienestar-gestiondeeventos.onrender.com
- **Backend:** https://proyecto-asistenciasqr-bienestar-iub.onrender.com/docs
- **Documentación API:** https://proyecto-asistenciasqr-bienestar-iub.onrender.com/docs

## Reportes y estadísticas

El sistema incorpora herramientas para consultar información de eventos, inscripciones y asistencias. Los reportes pueden generarse en PDF y Excel, y las estadísticas se visualizan mediante Power BI.

## Aplicación móvil

El proyecto cuenta con una versión Android desarrollada mediante Capacitor, que permite acceder a las funcionalidades compatibles desde dispositivos móviles.

## Autor

**Daniel David Delgado Mariotta**

Proyecto académico desarrollado para la Institución Universitaria de Barranquilla (IUB).

