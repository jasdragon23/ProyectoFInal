# Despliegue, GitHub y copia en USB

Guía corta, paso a paso. El proyecto ya quedó como repositorio local (Git), listo para subir.

## 1. Subirlo a GitHub

El repositorio ya está iniciado y con un primer commit. Solo falta ligarlo a tu cuenta:

1. Crea un repositorio vacío en GitHub llamado **ProyectoFInal** (sin README, sin .gitignore).
2. En esta PC, dentro de `E:\ProyectoFInal`, ejecuta:

```bat
git remote add origin https://github.com/TU_USUARIO/ProyectoFInal.git
git push -u origin main
```

Si el comando `git` no existe, instala Git desde <https://git-scm.com> o usa **GitHub Desktop**: `File > Add local repository` y elige `E:\ProyectoFInal`, luego **Publish repository**.

No se suben el `.venv`, la base demo ni las claves locales: ya están en `.gitignore`.

## 2. Que el profesor lo vea

Hay tres formas, de más simple a más formal:

### A. En la misma red (rápido)

1. En `E:\ProyectoFInal\.env` deja `JASS_HOST=0.0.0.0`.
2. Ejecuta `iniciar.bat`.
3. En la PC del profesor (conectado al mismo Wi-Fi) abre `http://IP-DE-ESTA-PC:5000`.
   La IP sale con `ipconfig` (IPv4, por ejemplo `192.168.1.20`).

### B. Por internet desde esta PC

1. En el router, reenvía el puerto **5000 TCP** hacia la IP local de esta PC.
2. Permitirlo en el firewall de Windows (PowerShell **como administrador**, una sola vez):

```powershell
New-NetFirewallRule -DisplayName "ProyectoFInal 5000" -Direction Inbound -LocalPort 5000 -Protocol TCP -Action Allow
```

3. Comparte la IP pública actual con el puerto: `http://LA-IP-PUBLICA:5000`.
   Al momento de redactar esta guía se detectó la IP pública `201.141.19.199`, pero puede cambiar si se reinicia el módem.

### C. Publicado desde GitHub (recomendado para entrega)

1. Sube el repo a GitHub (paso 1).
2. En Render.com: **New Web Service** desde ese repositorio.
3. Build: `pip install -r requirements.txt`
4. Start: `waitress-serve --host=0.0.0.0 --port=$PORT app:app`
5. Variables: `JASS_BACKEND=sqlite` y `JASS_HOST=0.0.0.0`.

Render te da una URL pública tipo `https://proyectofinal-jass.onrender.com`. Es la demo con SQLite: los datos se reinician si el servicio se redespliega.

## 3. Cuentas para mostrar

| Perfil | Usuario | Clave |
|---|---|---|
| Administrador | `admin@industriasjass.mx` | `Admin123*` |
| Supervisor | `supervisor@industriasjass.mx` | `Super123*` |
| Técnico | `TEC-001` | `Tecnico123*` |

Cuentas de la base para conectarse con **SSMS**:

| Uso | Login | Clave |
|---|---|---|
| Administrador de la base | `sa` | `Jass2026!Sa` |
| Aplicación web | `jass_app` | `JassApp2026!` |

Servidor en SSMS desde otra PC: `192.168.1.100,1433` (puerto TCP fijo).

## 4. Copia para USB (otra PC, con .venv)

Hay una copia lista en `E:\ProyectoFInal_USB` con el proyecto, su `.venv` y un `.env` que apunta al SQL Server de esta PC por IP (`192.168.1.100,1433`).

1. Copia la carpeta `ProyectoFInal_USB` a tu USB (o cópiala tal cual a la otra PC).
2. En la otra PC instala el **ODBC Driver 18 for SQL Server** si no lo tiene.
3. Ajusta `.env` con la IP correcta de la PC donde corre SQL Server.
4. Abre la carpeta y haz doble clic en **`iniciar.bat`**.
5. Si abre en `http://127.0.0.1:5000`, listo. También puedes conectar **SSMS** a la misma IP para ver la base en vivo.

Notas:

- El `.venv` copiado funciona mejor si la carpeta queda en la **misma ruta** `E:\ProyectoFInal`. Si la USB tiene otra letra (por ejemplo `F:`), puede fallar.
- Si falla al iniciar, borra la carpeta `.venv` de la copia y vuelve a ejecutar `iniciar.bat`: crea el entorno de nuevo (necesita internet solo esa primera vez) e instala lo de `requirements.txt`.
- Si no hay SQL Server disponible en la red, cambia en `.env` a `JASS_BACKEND=sqlite` y usa la base demo incluida (`data\jass_demo.db`).

## 5. Diagramas en draw.io

Están en `docs\drawio\` y se abren en <https://app.diagrams.net> (Archivo > Abrir desde > Dispositivo):

- `01_casos_uso.drawio`
- `02_modelo_datos.drawio`
- `03_estados_orden.drawio`
- `04_secuencia_stock.drawio`
- `05_arquitectura.drawio`

Son versiones simples y editables de los diagramas UML que también están en `docs\uml\` (PNG/SVG).
