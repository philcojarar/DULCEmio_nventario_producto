# Dulcería - DULCEmio - SISTEMA DE INVENTARIO
# Dulces y postres tradicionales de la Argentina

# _IMPORTACION
import sqlite3  # Permite gestionar bases de datos SQLite.
import os  # Permite gestionar archivos, carpetas y rutas.
from colorama import Fore, init, Style  # Permite aplicar colores y estilos en la consola.
from datetime import datetime  # Permite obtener la fecha y hora del sistema.


# _CONFIGURACION
init(autoreset=True)  # Restablece los colores después de cada impresión.
RUTA_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dulceria.db")  # Ruta junto al programa.
CARPETA_LOGS = os.path.join(os.path.dirname(RUTA_DB), "logs")  # Carpeta de eventos.
RUTA_LOG = f"{CARPETA_LOGS}/dulceria.log"  # Ruta del archivo de registros.

os.makedirs(CARPETA_LOGS, exist_ok=True)  # Crea la carpeta si no existe.

def registrar_log(nivel, mensaje):
    """Agrega una línea al archivo de registros."""
    fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Formatea la fecha y hora.
    linea = f"{fecha_hora} | {nivel} | {mensaje}\n"  # Construye el registro del evento.
    with open(RUTA_LOG, "a", encoding="utf-8") as archivo:  # Abre el archivo en modo adición.
        archivo.write(linea)  # Escribe el registro sin eliminar los anteriores.


# LOS MENSAJES CON COLORAMA
def mostrar_exito(texto):
    print(Fore.GREEN + f" ✓ {texto}")  # Identifica operaciones exitosas.

def mostrar_error(texto):
    print(Fore.RED + f" ✕ {texto}")  # Identifica errores del sistema.

def mostrar_aviso(texto):
    print(Fore.YELLOW + f" ! {texto}")  # Identifica advertencias para el usuario.

def mostrar_titulo(texto):
    print()
    print(Fore.CYAN + Style.BRIGHT + f"=== {texto} ===")  # Destaca los títulos.


# BASE DE DATOS
def ejecutar_consulta(sql, parametros=(), traer_datos=False):  # Centraliza las consultas SQL.
    conexion = None  # Inicializa la variable de conexión.
    try:
        conexion = sqlite3.connect(RUTA_DB)  # Establece la conexión con SQLite.
        cursor = conexion.cursor()  # Crea el objeto que ejecutará las consultas.
        cursor.execute(sql, parametros)  # Ejecuta una consulta parametrizada.
        if traer_datos:  # Verifica si la operación requiere recuperar registros.
            return cursor.fetchall()  # Devuelve todos los registros encontrados.
        conexion.commit()  # Confirma los cambios realizados en la base de datos.
        return cursor.rowcount  # Devuelve la cantidad de filas afectadas.
    except sqlite3.Error as error:  # Captura excepciones relacionadas con SQLite.
        if conexion is not None:
            conexion.rollback()  # Revierte los cambios de una transacción fallida.
        mostrar_error(f"Error en la base de datos: {error}")
        registrar_log("ERROR", f"Base de datos: {error}")  # Registra el incidente.
        return None  # MEJORA 1: distingue un error SQL de una consulta vacía.
    finally:  # Se ejecuta tanto si la consulta tiene éxito como si falla.
        if conexion is not None:
            conexion.close()  # Libera los recursos de la conexión.

def crear_tabla():
    sql = """
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            descripcion TEXT,
            cantidad INTEGER NOT NULL CHECK(cantidad >= 0),
            precio REAL NOT NULL CHECK(precio >= 0),
            categoria TEXT
        )
    """  # Define la tabla, su clave primaria y las restricciones de integridad.
    resultado = ejecutar_consulta(sql)
    if resultado is not None:
        registrar_log("INFO", "Tabla de productos verificada.")
    return resultado is not None

def cargar_productos_iniciales():
    productos = [  # Lista de tuplas con los datos iniciales del catálogo.
        ("Alfajor", "Relleno de dulce de leche", 40, 2500, "Alfajores"),
        ("Chocotorta", "Galletitas y dulce de leche", 15, 5500, "Tortas"),
        ("Pastelito", "Masa hojaldrada y membrillo", 30, 1800, "Pastelería"),
        ("Flan casero", "Flan con dulce de leche", 20, 3500, "Postres"),
        ("Pastafrola", "Tarta de dulce de membrillo", 12, 3200, "Tartas"),
        ("Rogel", "Masa, dulce de leche y merengue", 10, 5800, "Tortas"),
        ("Vigilante", "Queso y dulce de membrillo", 18, 2800, "Postres"),
        ("Arroz con leche", "Arroz, leche y canela", 25, 2300, "Postres")
    ]
    sql = """
        INSERT INTO productos (nombre, descripcion, cantidad, precio, categoria)
        VALUES (?, ?, ?, ?, ?)
    """  # Utiliza parámetros para insertar los datos de forma segura.
    conexion = None
    try:
        conexion = sqlite3.connect(RUTA_DB)
        cursor = conexion.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS control_catalogo (id INTEGER PRIMARY KEY)")  # Guarda el control de carga inicial.
        cursor.execute("INSERT OR IGNORE INTO control_catalogo (id) VALUES (1)")  # Registra la inicialización una sola vez.
        if cursor.rowcount > 0:  # Verifica si es la primera inicialización del catálogo.
            cursor.execute("SELECT seq FROM sqlite_sequence WHERE name = ?", ("productos",))  # Reconoce una base de datos utilizada antes.
            if cursor.fetchone() is None:  # Evita duplicar productos incluso si el inventario anterior quedó vacío.
                cursor.executemany(sql, productos)  # Inserta los ocho productos en una operación.
                conexion.commit()  # Guarda los productos y el control de carga inicial.
                mostrar_exito("Catálogo inicial registrado.")
                registrar_log("INFO", "Se cargaron los ocho productos.")
        conexion.commit()  # Finaliza la transacción incluso si no hubo cambios.
        return True
    except sqlite3.Error as error:
        if conexion is not None:
            conexion.rollback()
        mostrar_error(f"Error al cargar el catálogo: {error}")
        registrar_log("ERROR", str(error))
        return False  # Informa que la carga inicial no pudo completarse.
    finally:
        if conexion is not None:
            conexion.close()


# _VALIDACIONES
def pedir_texto(mensaje, obligatorio=True, actual=None):
    while True:
        if actual is not None:
            texto = input(f"{mensaje} [{actual}]: ").strip()
            if texto == "":
                texto = actual  # Enter conserva el valor anterior.
        else:
            texto = input(f"{mensaje}: ").strip()

        if texto == "" and obligatorio:
            mostrar_error("Este campo no puede estar vacío.")
            continue
        return texto

def pedir_entero(mensaje, actual=None):
    while True:
        if actual is not None:
            texto = input(f"{mensaje} [{actual}]: ").strip()
            if texto == "":
                return actual
        else:
            texto = input(f"{mensaje}: ").strip()

        try:
            numero = int(texto)
            if numero < 0:
                mostrar_error("El número no puede ser negativo.")
                continue
            return numero
        except ValueError:
            mostrar_error("Ingresá un número entero válido (ej: 10).")

def pedir_decimal(mensaje, actual=None):
    while True:
        if actual is not None:
            texto = input(f"{mensaje} [{actual}]: ").strip()
            if texto == "":
                return actual
        else:
            texto = input(f"{mensaje}: ").strip()

        try:
            numero = float(texto.replace(",", "."))
            if not 0 <= numero < float("inf"):  # MEJORA 2: rechaza negativos, NaN e infinitos.
                mostrar_error("Ingresá un precio finito y no negativo.")
                continue
            return round(numero, 2)  # Redondea el precio a dos decimales.
        except ValueError:
            mostrar_error("Ingresá un precio válido (ej: 2500.50).")

def confirmar(mensaje: str) -> bool:
    while True:
        respuesta = input(f"{mensaje} (s/n): ").strip().lower()  # Normaliza la respuesta.
        if respuesta in ("s", "n"):  # Restringe las respuestas permitidas.
            return respuesta == "s"  # Devuelve True si confirma y False si rechaza.
        mostrar_error("Ingresá 's' para sí o 'n' para no.")


# LOGICA DE CRUD
# MOSTRAR PRODUCTOS (READ)
def mostrar_tabla(productos):
    if productos is None:  # Comprueba si ocurrió un error en la consulta.
        return
    if not productos:  # Comprueba si la lista de productos está vacía.
        mostrar_aviso("No hay productos para mostrar.")
        return
    encabezado = (f"{'ID':<5}{'PRODUCTO':<22}{'STOCK':<8}"
                  f"{'PRECIO':<14}{'CATEGORÍA':<16}DESCRIPCIÓN")  # Alinea columnas.
    print(Fore.CYAN + Style.BRIGHT + encabezado)
    print(Fore.CYAN + "-" * 100)  # Genera un separador horizontal.
    valor_total = 0
    for producto in productos:  # Recorre los registros recuperados.
        id_, nombre, descripcion, cantidad, precio, categoria = producto  # Desempaqueta la tupla.
        valor_total += cantidad * precio  # Acumula el valor de cada producto.
        print(
            f"{id_:<5}{nombre[:20]:<22}{cantidad:<8}"  # Alinea los datos y limita el nombre.
            f"${precio:<13.2f}{(categoria or '')[:14]:<16}{descripcion or ''}"  # Formatea el precio.
        )
    print(Fore.CYAN + "-" * 100)
    print(f"Total: {len(productos)} producto(s)")
    print(f"Valor del stock mostrado: ARS {valor_total:.2f}")  # MEJORA 3: calcula el valor sin operaciones manuales.

def obtener_producto_por_id(id_producto):
    resultado = ejecutar_consulta(
        "SELECT * FROM productos WHERE id = ?",  # Busca mediante la clave primaria.
        (id_producto,), traer_datos=True  # Envía el identificador como una tupla.
    )
    if resultado is None:
        raise RuntimeError("No se pudo consultar el producto.")  # Propaga el error.
    return resultado[0] if resultado else None  # Devuelve el registro encontrado o None.


# FUNCIONALIDADES
# CREATE - REGISTRAR PRODUCTO
def registrar_producto():
    mostrar_titulo("REGISTRAR DULCE O POSTRE")
    nombre = pedir_texto("Nombre")
    descripcion = pedir_texto("Descripción (opcional)", obligatorio=False)  # Campo opcional.
    cantidad = pedir_entero("Cantidad disponible")  # Valida las unidades disponibles.
    precio = pedir_decimal("Precio unitario en ARS")  # Valida el precio en pesos argentinos.
    categoria = pedir_texto("Categoría (opcional)", obligatorio=False)
    sql = """
        INSERT INTO productos (nombre, descripcion, cantidad, precio, categoria)
        VALUES (?, ?, ?, ?, ?)
    """  # Define la consulta de inserción de un nuevo producto.
    filas = ejecutar_consulta(sql, (nombre, descripcion, cantidad, precio, categoria))
    if filas is not None and filas > 0:  # Comprueba si se insertó algún registro.
        mostrar_exito(f"Producto '{nombre}' registrado correctamente.")
        registrar_log("INFO", f"Producto registrado: {nombre}, stock: {cantidad}, precio: {precio}")


# READ - CONSULTAR PRODUCTOS
def ver_productos():
    mostrar_titulo("CATÁLOGO DE DULCEmio")
    productos = ejecutar_consulta("SELECT * FROM productos ORDER BY id", traer_datos=True)  # Ordena por ID.
    mostrar_tabla(productos)  # Presenta los registros recuperados en la consola.
    if productos is not None:
        registrar_log("INFO", "Se consultó el catálogo de productos.")


# UPDATE - ACTUALIZAR PRODUCTO
def actualizar_producto():
    mostrar_titulo("ACTUALIZAR DULCE O POSTRE")
    id_producto = pedir_entero("ID del producto a actualizar")
    producto = obtener_producto_por_id(id_producto)  # Recupera el registro existente.
    if producto is None:  # Verifica la existencia del producto.
        mostrar_error(f"No existe un producto con ID {id_producto}.")
        return  # Finaliza la operación sin modificar la base de datos.
    _, nombre, descripcion, cantidad, precio, categoria = producto  # Recupera los valores actuales.
    mostrar_aviso("Presioná Enter para mantener el valor actual.")
    nuevo_nombre = pedir_texto("Nombre", actual=nombre)
    nueva_descripcion = pedir_texto("Descripción", obligatorio=False, actual=descripcion or "")
    nueva_cantidad = pedir_entero("Cantidad disponible", actual=cantidad)
    nuevo_precio = pedir_decimal("Precio en ARS", actual=precio)
    nueva_categoria = pedir_texto("Categoría", obligatorio=False, actual=categoria or "")
    sql = """
        UPDATE productos
        SET nombre = ?, descripcion = ?, cantidad = ?, precio = ?, categoria = ?
        WHERE id = ?
    """  # Actualiza únicamente el producto identificado por su ID.
    filas = ejecutar_consulta(sql, (
        nuevo_nombre, nueva_descripcion, nueva_cantidad,
        nuevo_precio, nueva_categoria, id_producto
    ))  # Envía los nuevos valores como parámetros de la consulta.
    if filas is not None and filas > 0:
        mostrar_exito("Producto actualizado correctamente.")
        registrar_log("INFO", f"Producto actualizado: ID {id_producto} ({nuevo_nombre})")


# DELETE - ELIMINAR PRODUCTO
def eliminar_producto():
    mostrar_titulo("ELIMINAR DULCE O POSTRE")
    id_producto = pedir_entero("ID del producto a eliminar")
    producto = obtener_producto_por_id(id_producto)
    if producto is None:
        mostrar_error(f"No existe un producto con ID {id_producto}.")
        return
    mostrar_tabla([producto])  # Muestra el producto antes de eliminarlo.
    if not confirmar("¿Seguro que querés eliminarlo?"):  # Solicita autorización al usuario.
        mostrar_aviso("Eliminación cancelada.")
        return
    filas = ejecutar_consulta("DELETE FROM productos WHERE id = ?", (id_producto,))  # Elimina por ID.
    if filas is not None and filas > 0:
        mostrar_exito("Producto eliminado correctamente.")
        registrar_log("WARNING", f"Producto eliminado: ID {id_producto} ({producto[1]})")  # Registra la baja.


# READ - BUSCAR PRODUCTO
def buscar_producto():
    mostrar_titulo("BUSCAR PRODUCTO")
    nombre = pedir_texto("Nombre o parte del nombre")
    sql = "SELECT * FROM productos WHERE nombre LIKE ? ORDER BY nombre"  # Busca coincidencias parciales.
    productos = ejecutar_consulta(sql, (f"%{nombre}%",), traer_datos=True)
    mostrar_tabla(productos)  # Reutiliza la tabla del catálogo.
    if productos is not None:
        registrar_log("INFO", f"Búsqueda de productos: {nombre}")


# READ - REPORTE DE STOCK BAJO
def reporte_stock_bajo():
    mostrar_titulo("REPORTE DE STOCK BAJO")
    limite = pedir_entero("Cantidad máxima de unidades")  # Valida que el límite no sea negativo.
    sql = "SELECT * FROM productos WHERE cantidad <= ? ORDER BY cantidad, nombre"  # Ordena del menor stock al mayor.
    productos = ejecutar_consulta(sql, (limite,), traer_datos=True)
    mostrar_tabla(productos)  # Muestra únicamente los productos que cumplen el límite.
    if productos is not None:
        registrar_log("INFO", f"Reporte de stock bajo: hasta {limite} unidades")


# MENÚ PRINCIPAL
def mostrar_menu():
    print()
    print(Fore.MAGENTA + Style.BRIGHT + "╔══════════════════════════════════╗")
    print(Fore.MAGENTA + Style.BRIGHT + "║             DULCEmio             ║")
    print(Fore.MAGENTA + Style.BRIGHT + "║    Dulces y tradición argentina  ║")
    print(Fore.MAGENTA + Style.BRIGHT + "║       SISTEMA DE INVENTARIO      ║")
    print(Fore.MAGENTA + Style.BRIGHT + "╚══════════════════════════════════╝")
    print("1. Registrar dulce o postre")
    print("2. Ver catálogo de productos")
    print("3. Actualizar producto")
    print("4. Eliminar producto")
    print("5. Buscar producto")
    print("6. Reporte de stock bajo")
    print("0. Salir")

def main():  # Función responsable del flujo principal del programa.
    if not crear_tabla() or not cargar_productos_iniciales():  # Verifica la inicialización.
        return  # Impide continuar si la base de datos no está disponible.
    registrar_log("INFO", "Sistema DULCEmio iniciado.")
    acciones = {  # Diccionario que relaciona las opciones con sus funciones.
        "1": registrar_producto, "2": ver_productos,
        "3": actualizar_producto, "4": eliminar_producto,
        "5": buscar_producto, "6": reporte_stock_bajo,
    }
    try:
        while True:  # Mantiene el menú activo hasta solicitar la salida.
            mostrar_menu()
            opcion = input("Elegí una opción: ").strip()
            if opcion == "0":
                break  # Interrumpe el ciclo y finaliza el programa.
            elif opcion in acciones:  # Comprueba si la opción está registrada.
                try:
                    acciones[opcion]()  # Ejecuta la función asociada a la opción.
                except RuntimeError as error:  # Controla errores durante las operaciones.
                    mostrar_error(str(error))
            else:
                mostrar_error("Opción inválida. Probá de nuevo.")
    except (KeyboardInterrupt, EOFError):  # Controla interrupciones desde la terminal.
        mostrar_aviso("\nEjecución interrumpida.")
    finally:  # Registra el cierre normal o por interrupción.
        registrar_log("INFO", "Sistema DULCEmio finalizado.")
        print(Fore.MAGENTA + "¡Gracias por visitar DULCEmio!")


# Condición para ejecutar el modulo principal (Para que no entre en loop)
if __name__ == "__main__":  # Verifica si el archivo se ejecuta como programa principal.
    main()  # Inicia la ejecución del sistema de inventario.
