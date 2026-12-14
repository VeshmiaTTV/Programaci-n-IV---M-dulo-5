# Biblioteca personal con KeyDB y redis-py

Aplicación de línea de comandos en Python para administrar libros usando KeyDB, un almacén en memoria compatible con el protocolo de Redis. Cada libro se guarda como un objeto JSON en una clave única (`libro:<id>`).

## 1. Requisitos

- Python 3.9 o superior.
- KeyDB instalado y en ejecución, local o en un servidor.
- `redis-py` y `python-dotenv` (se instalan desde `requirements.txt`).

## 2. Instalar y ejecutar KeyDB

KeyDB es compatible con el protocolo de Redis. Consulta la documentación oficial para elegir el método de instalación correspondiente a tu sistema operativo:

https://docs.keydb.dev/

En Linux, puedes instalarlo siguiendo la guía oficial de KeyDB para tu distribución y luego iniciar el servicio, por ejemplo:

```bash
sudo systemctl start keydb
sudo systemctl status keydb
```

En algunas distribuciones o instalaciones, el servicio puede tener el nombre `keydb-server`. Consulta el nombre utilizado por tu instalación.

Para comprobar el servidor, si tienes `keydb-cli` instalado:

```bash
keydb-cli ping
```

La respuesta esperada es:

```text
PONG
```

También puedes utilizar un servidor remoto compatible con el protocolo Redis. En ese caso, solicita al administrador el host, puerto y contraseña.

## 3. Preparar el proyecto

Abre una terminal dentro de la carpeta del proyecto:

```bash
python -m venv venv
```

Activar el entorno virtual:

**Windows (CMD):**
```cmd
venv\Scripts\activate
```

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**macOS o Linux:**
```bash
source venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## 4. Configurar el archivo .env

Copia `.env.example` y crea un archivo llamado `.env` en la misma carpeta que `app.py`. Luego ajusta los valores a tu instalación:

```env
KEYDB_HOST=localhost
KEYDB_PORT=6379
KEYDB_PASSWORD=
KEYDB_DB=0
```

- `KEYDB_HOST`: dirección del servidor.
- `KEYDB_PORT`: puerto de KeyDB (normalmente 6379).
- `KEYDB_PASSWORD`: contraseña configurada en el servidor; déjala vacía si no se requiere.
- `KEYDB_DB`: número de base lógica, normalmente 0.

No publiques el archivo `.env` ni compartas contraseñas. Para un servidor remoto, reemplaza host, puerto y contraseña por los datos proporcionados por el administrador.

## 5. Ejecutar la aplicación

Con KeyDB activo y el entorno virtual habilitado:

```bash
python app.py
```

## 6. Ejemplo de uso

Al agregar un libro, introduce:

- Título: Cien años de soledad
- Autor: Gabriel García Márquez
- Género: Realismo mágico
- Estado: 1 (Pendiente), 2 (En progreso) o 3 (Leído)

El programa genera un ID numérico único y lo utiliza para construir la clave del libro.

## 7. Estructura de almacenamiento

Clave:

```text
libro:1
```

Valor JSON almacenado en esa clave:

```json
{
  "id": "1",
  "titulo": "Cien años de soledad",
  "autor": "Gabriel García Márquez",
  "genero": "Realismo mágico",
  "estado_lectura": "Pendiente",
  "fecha_registro": "2026-12-14T00:00:00+00:00"
}
```

Además, se mantiene un conjunto de IDs llamado `libros:ids` y un contador `libros:contador`. El conjunto permite localizar los libros registrados sin depender de recorrer todas las claves de KeyDB.

## 8. Operaciones utilizadas

- `INCR libros:contador`: genera IDs numéricos únicos.
- `SET libro:<id> <JSON>`: guarda o reemplaza el documento JSON.
- `GET libro:<id>`: recupera un libro.
- `DEL libro:<id>`: elimina el documento.
- `SADD libros:ids <id>`: agrega el ID al índice.
- `SMEMBERS libros:ids`: obtiene los IDs registrados.
- `SREM libros:ids <id>`: quita el ID del índice al eliminar un libro.

La búsqueda por título, autor o género se realiza en Python después de recuperar los documentos del índice. Esto mantiene el diseño sencillo y permite búsquedas parciales sin distinguir mayúsculas y minúsculas.

## 9. Validaciones y manejo de errores

- Los campos de texto no aceptan valores vacíos.
- El estado de lectura se limita a tres opciones.
- Se verifica la conexión con `PING` al iniciar.
- Se informa cuando no existe el ID solicitado.
- Se detectan valores JSON mal formados o documentos sin la estructura mínima.
- Se muestran mensajes cuando no hay libros o una búsqueda no produce resultados.
- Los errores de comunicación y operaciones de KeyDB se manejan mediante excepciones de `redis-py`.

## 10. Estructura del proyecto

```text
biblioteca_keydb/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 11. Nota sobre persistencia

KeyDB almacena los datos en memoria, por lo que su comportamiento de persistencia depende de la configuración del servidor. Para conservar información después de reinicios, revisa y habilita las opciones de persistencia que ofrece KeyDB (por ejemplo, RDB o AOF) según las necesidades del entorno.
