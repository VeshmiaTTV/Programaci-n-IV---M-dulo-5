import json
import os
from datetime import datetime, timezone

import redis
from dotenv import load_dotenv
from redis.exceptions import RedisError, ConnectionError, TimeoutError

load_dotenv()

KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
KEYDB_PORT = int(os.getenv("KEYDB_PORT", "6379"))
KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None
KEYDB_DB = int(os.getenv("KEYDB_DB", "0"))
KEY_PREFIX = "libro:"
INDEX_KEY = "libros:ids"
COUNTER_KEY = "libros:contador"


def conectar():
    """Establece y verifica la conexión con KeyDB."""
    cliente = redis.Redis(
        host=KEYDB_HOST,
        port=KEYDB_PORT,
        password=KEYDB_PASSWORD,
        db=KEYDB_DB,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )
    try:
        cliente.ping()
        print("Conexión con KeyDB establecida correctamente.")
        return cliente
    except (ConnectionError, TimeoutError, RedisError) as error:
        print(f"No fue posible conectar con KeyDB: {error}")
        print("Verifica el servicio y los datos de conexión del archivo .env.")
        raise SystemExit(1)


def pedir_texto(mensaje):
    while True:
        valor = input(mensaje).strip()
        if valor:
            return valor
        print("Este campo no puede quedar vacío.")


def pedir_estado():
    opciones = {"1": "Pendiente", "2": "En progreso", "3": "Leído"}
    while True:
        print("Estado: 1. Pendiente  2. En progreso  3. Leído")
        opcion = input("Selecciona una opción: ").strip()
        if opcion in opciones:
            return opciones[opcion]
        print("Opción inválida. Intenta nuevamente.")


def clave_libro(libro_id):
    return f"{KEY_PREFIX}{libro_id}"


def guardar_libro(cliente, libro):
    """Serializa el libro como JSON y lo guarda con SET."""
    cliente.set(clave_libro(libro["id"]), json.dumps(libro, ensure_ascii=False))


def obtener_libro(cliente, libro_id):
    contenido = cliente.get(clave_libro(libro_id))
    if contenido is None:
        return None
    try:
        libro = json.loads(contenido)
        if not isinstance(libro, dict) or "id" not in libro:
            print("El registro almacenado tiene una estructura JSON inválida.")
            return None
        return libro
    except json.JSONDecodeError:
        print("No se pudo interpretar el JSON almacenado para este libro.")
        return None


def mostrar_libro(libro):
    print("-" * 45)
    print(f"ID:      {libro.get('id', 'N/D')}")
    print(f"Título:  {libro.get('titulo', 'Sin título')}")
    print(f"Autor:   {libro.get('autor', 'Sin autor')}")
    print(f"Género:  {libro.get('genero', 'Sin género')}")
    print(f"Estado:  {libro.get('estado_lectura', 'Sin estado')}")


def agregar_libro(cliente):
    libro_id = str(cliente.incr(COUNTER_KEY))
    libro = {
        "id": libro_id,
        "titulo": pedir_texto("Título: "),
        "autor": pedir_texto("Autor: "),
        "genero": pedir_texto("Género: "),
        "estado_lectura": pedir_estado(),
        "fecha_registro": datetime.now(timezone.utc).isoformat(),
    }
    try:
        guardar_libro(cliente, libro)
        cliente.sadd(INDEX_KEY, libro_id)
        print(f"Libro agregado correctamente. ID: {libro_id}")
    except RedisError as error:
        print(f"No se pudo agregar el libro: {error}")


def actualizar_libro(cliente):
    libro_id = pedir_texto("Ingresa el ID del libro que deseas actualizar: ")
    try:
        libro = obtener_libro(cliente, libro_id)
        if not libro:
            print("No se encontró el libro o su documento no es válido.")
            return

        campos = {
            "1": ("titulo", "Título"),
            "2": ("autor", "Autor"),
            "3": ("genero", "Género"),
            "4": ("estado_lectura", "Estado de lectura"),
        }
        print("¿Qué campo deseas modificar?")
        for opcion, (_, etiqueta) in campos.items():
            print(f"{opcion}. {etiqueta}")
        opcion = input("Opción: ").strip()

        if opcion not in campos:
            print("Opción inválida.")
            return

        campo, etiqueta = campos[opcion]
        nuevo_valor = pedir_estado() if campo == "estado_lectura" else pedir_texto(
            f"Nuevo {etiqueta.lower()}: "
        )
        libro[campo] = nuevo_valor
        guardar_libro(cliente, libro)
        print("Libro actualizado correctamente.")
    except RedisError as error:
        print(f"No se pudo actualizar el libro: {error}")


def eliminar_libro(cliente):
    libro_id = pedir_texto("Ingresa el ID del libro que deseas eliminar: ")
    try:
        libro = obtener_libro(cliente, libro_id)
        if not libro:
            print("No se encontró el libro.")
            return

        confirmar = input(
            f"¿Eliminar '{libro.get('titulo', 'este libro')}'? (s/n): "
        ).strip().lower()
        if confirmar == "s":
            cliente.delete(clave_libro(libro_id))
            cliente.srem(INDEX_KEY, libro_id)
            print("Libro eliminado correctamente.")
        else:
            print("Operación cancelada.")
    except RedisError as error:
        print(f"No se pudo eliminar el libro: {error}")


def obtener_todos(cliente):
    """Recupera los IDs del índice y obtiene cada documento con GET."""
    ids = cliente.smembers(INDEX_KEY)
    libros = []
    for libro_id in ids:
        libro = obtener_libro(cliente, libro_id)
        if libro:
            libros.append(libro)
    return sorted(libros, key=lambda item: item.get("titulo", "").lower())


def listar_libros(cliente):
    try:
        libros = obtener_todos(cliente)
        if not libros:
            print("Todavía no hay libros registrados.")
            return
        print(f"\nSe encontraron {len(libros)} libro(s):")
        for libro in libros:
            mostrar_libro(libro)
    except RedisError as error:
        print(f"No se pudo consultar el listado: {error}")


def buscar_libros(cliente):
    print("Buscar por: 1. Título  2. Autor  3. Género")
    opcion = input("Opción: ").strip()
    campos = {"1": "titulo", "2": "autor", "3": "genero"}
    if opcion not in campos:
        print("Opción inválida.")
        return

    termino = pedir_texto("Escribe el texto que deseas buscar: ").casefold()
    try:
        resultados = [
            libro for libro in obtener_todos(cliente)
            if termino in str(libro.get(campos[opcion], "")).casefold()
        ]
        if not resultados:
            print("No se encontraron libros que coincidan con la búsqueda.")
            return
        print(f"\nResultados: {len(resultados)}")
        for libro in resultados:
            mostrar_libro(libro)
    except RedisError as error:
        print(f"Error durante la búsqueda: {error}")


def menu():
    cliente = conectar()
    try:
        while True:
            print("\n========== BIBLIOTECA PERSONAL ==========")
            print("1. Agregar nuevo libro")
            print("2. Actualizar información de un libro")
            print("3. Eliminar libro")
            print("4. Ver listado de libros")
            print("5. Buscar libros")
            print("6. Salir")
            opcion = input("Selecciona una opción: ").strip()

            try:
                if opcion == "1":
                    agregar_libro(cliente)
                elif opcion == "2":
                    actualizar_libro(cliente)
                elif opcion == "3":
                    eliminar_libro(cliente)
                elif opcion == "4":
                    listar_libros(cliente)
                elif opcion == "5":
                    buscar_libros(cliente)
                elif opcion == "6":
                    print("Programa finalizado. ¡Hasta pronto!")
                    break
                else:
                    print("Opción inválida. Selecciona un número del 1 al 6.")
            except RedisError as error:
                print(f"Error de comunicación con KeyDB: {error}")
    except KeyboardInterrupt:
        print("\nPrograma finalizado por el usuario.")
    finally:
        cliente.close()


if __name__ == "__main__":
    menu()
