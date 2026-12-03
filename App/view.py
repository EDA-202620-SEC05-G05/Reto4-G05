import os
import sys

from tabulate import tabulate

try:
    from App import logic as lg
except ImportError:
    import logic as lg

from DataStructures.List import array_list as lt

# Aumenta el límite de recursión (recomendado por el enunciado)
default_limit = 1000
sys.setrecursionlimit(default_limit * 10)

# Carpeta con los archivos nodes-XX.csv y edges-XX.csv. Se asume la carpeta
# "data" en la raíz del repositorio (un nivel arriba de la carpeta de view.py);
# si no existe, se usa la carpeta "data" junto a view.py. Ajústela si es necesario.
VIEW_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = None
for _base in (os.path.dirname(VIEW_DIR), VIEW_DIR):
    for _name in ("Data", "data"):
        if DATA_DIR is None and os.path.isdir(os.path.join(_base, _name)):
            DATA_DIR = os.path.join(_base, _name)
if DATA_DIR is None:
    DATA_DIR = os.path.join(os.path.dirname(VIEW_DIR), "Data")

# Formato de las tablas de tabulate (ej: "grid", "fancy_grid", "simple", "psql")
TABLE_FMT = "grid"

data_loaded = False


def new_logic():
    """
        Se crea una instancia del controlador
    """
    return lg.new_logic()


def print_menu():
    print("Bienvenido")
    print("0- Cargar información")
    print("1- Ejecutar Requerimiento 1")
    print("2- Ejecutar Requerimiento 2")
    print("3- Ejecutar Requerimiento 3")
    print("4- Ejecutar Requerimiento 4")
    print("5- Ejecutar Requerimiento 5")
    print("6- Ejecutar Requerimiento 6")
    print("7- Salir")


# ---------------------------------------------------------------------------
# Utilidades de impresión (tabulate)
# ---------------------------------------------------------------------------

def print_table(rows, headers):
    """
    Imprime una lista de filas (listas de Python) como tabla.
    """
    print(tabulate(rows, headers=headers, tablefmt=TABLE_FMT, disable_numparse=True))


def print_summary(pairs):
    """
    Imprime una tabla de dos columnas (Dato | Valor) a partir de una lista
    de tuplas (nombre, valor).
    """
    print_table([[name, value] for name, value in pairs], ["Dato", "Valor"])


def limited_rows(my_list, max_items, shown, row_fn):
    """
    Convierte una lista del TAD en filas para tabulate. Si tiene más de
    ``max_items`` elementos, deja solo los ``shown`` primeros y los ``shown``
    últimos, separados por una fila con "...".
    """
    total = lt.size(my_list)
    rows = []
    if total > max_items:
        for i in range(shown):
            rows.append(row_fn(lt.get_element(my_list, i)))
        rows.append(["..."] * len(row_fn(lt.get_element(my_list, 0))))
        for i in range(total - shown, total):
            rows.append(row_fn(lt.get_element(my_list, i)))
    else:
        for i in range(total):
            rows.append(row_fn(lt.get_element(my_list, i)))
    return rows


def print_limited(my_list, max_items, shown, row_fn, headers):
    """
    Imprime como tabla todos los elementos de la lista; si tiene más de
    ``max_items`` imprime solo los ``shown`` primeros y los ``shown`` últimos.
    """
    print_table(limited_rows(my_list, max_items, shown, row_fn), headers)


# --- Constructores de filas (uno por tipo de registro) ---------------------

def node_row(record):
    return [lg.node_id(record), f"{lg.node_lat(record):.6f}",
            f"{lg.node_lon(record):.6f}", lg.node_has_signal(record)]


NODE_HEADERS = ["Id", "Latitud", "Longitud", "Semáforo"]


def node_short_row(record):
    return [lg.node_id(record), f"{lg.node_lat(record):.6f}",
            f"{lg.node_lon(record):.6f}"]


NODE_SHORT_HEADERS = ["Id", "Latitud", "Longitud"]


def edge_full_row(record):
    return [lg.edge_id(record), lg.edge_source(record), lg.edge_target(record),
            f"{lg.edge_dist(record):.2f}", f"{lg.edge_speed(record):.2f}",
            f"{lg.edge_time(record):.2f}", lg.edge_highway(record)]


EDGE_FULL_HEADERS = ["Id", "Origen", "Destino", "Distancia (m)",
                     "Velocidad (km/h)", "Tiempo (s)", "Vía"]


def edge_speed_row(record):
    return [lg.edge_id(record), lg.edge_name(record),
            f"{lg.edge_speed(record):.2f}"]


EDGE_SPEED_HEADERS = ["Id arco", "Vía", "Velocidad (km/h)"]

def edge_time_row(record):
    return [lg.edge_id(record), lg.edge_name(record),
            f"{lg.edge_time(record):.2f}"]


EDGE_TIME_HEADERS = ["Id arco", "Vía", "Tiempo (s)"]


def edge_time_length_row(record):
    return [lg.edge_id(record), lg.edge_name(record),
            f"{lg.edge_time(record):.2f}", f"{lg.edge_dist(record):.2f}"]


EDGE_TIME_LENGTH_HEADERS = ["Id arco", "Vía", "Tiempo (s)", "Longitud (m)"]


def connection_row(record):
    return [lg.edge_id(record), lg.edge_source(record), lg.edge_target(record),
            lg.edge_name(record), f"{lg.edge_dist(record):.2f}"]


CONNECTION_HEADERS = ["Id arco", "Origen", "Destino", "Vía", "Distancia (m)"]


def reach_row(row):
    return [lg.row_field(row, lg.ROW_ID),
            lg.row_field(row, lg.ROW_TIME_NODES),
            f"{lg.row_field(row, lg.ROW_TIME):.2f}",
            lg.row_field(row, lg.ROW_DIST_NODES),
            f"{lg.row_field(row, lg.ROW_DIST):.2f}"]


REACH_HEADERS = ["Id", "Nodos ruta tiempo mín", "Tiempo mín (s)",
                 "Nodos ruta distancia mín", "Distancia mín (m)"]


def read_id(message):
    return lg.parse_id(input(message))


def check_loaded():
    if not data_loaded:
        print("Primero debe cargar la información (opción 0).\n")
    return data_loaded


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------

def load_data(control):
    """
    Carga los datos
    """
    global data_loaded
    size = input("Porcentaje del dataset a cargar (5, 25, 50, 75, 100): ").strip()
    if size.isdigit():
        size = size.zfill(2)  # los archivos se llaman nodes-05.csv, nodes-25.csv, ...
    nodes_path = os.path.join(DATA_DIR, f"nodes-{size}.csv")
    edges_path = os.path.join(DATA_DIR, f"edges-{size}.csv")
    if not (os.path.isfile(nodes_path) and os.path.isfile(edges_path)):
        print(f"No se encontraron los archivos:\n  {nodes_path}\n  {edges_path}\n")
        return None

    report = lg.load_data(control, nodes_path, edges_path)
    data_loaded = True

    print("\n===== Resultado de la carga de datos =====")
    print_summary([
        ("Tiempo de carga (ms)", f"{lg.result_get(report, 'time_ms'):.2f}"),
        ("Total de nodos cargados", lg.result_get(report, 'nodes')),
        ("Total de arcos (grafo dirigido)", lg.result_get(report, 'directed_arcs')),
        ("Total de arcos (grafo no dirigido)", lg.result_get(report, 'undirected_arcs')),
        ("Arco con mayor tiempo estimado",
         f"{lg.result_get(report, 'max_time_id')} ({lg.result_get(report, 'max_time'):.2f} s)"),
        ("Arco con mayor distancia",
         f"{lg.result_get(report, 'max_dist_id')} ({lg.result_get(report, 'max_dist'):.2f} m)"),
        ("Nodos con semáforo", lg.result_get(report, 'signals')),
        ("Arcos de un solo sentido", lg.result_get(report, 'oneway')),
    ])
    print("\nCinco primeros nodos (por node_id):")
    print_limited(lg.result_get(report, "first_nodes"), 10, 5, node_row, NODE_HEADERS)
    print("\nCinco últimos nodos (por node_id):")
    print_limited(lg.result_get(report, "last_nodes"), 10, 5, node_row, NODE_HEADERS)
    print("\nCinco primeros arcos (por edge_id):")
    print_limited(lg.result_get(report, "first_edges"), 10, 5, edge_full_row, EDGE_FULL_HEADERS)
    print("\nCinco últimos arcos (por edge_id):")
    print_limited(lg.result_get(report, "last_edges"), 10, 5, edge_full_row, EDGE_FULL_HEADERS)
    print()
    return report


def print_data(control, id):
    """
        Función que imprime un dato dado su ID
    """
    #TODO: Realizar la función para imprimir un elemento
    pass


# ---------------------------------------------------------------------------
# Requerimientos
# ---------------------------------------------------------------------------

def print_req_1(control):
    """
        Función que imprime la solución del Requerimiento 1 en consola
    """
    if not check_loaded():
        return
    source = read_id("Id del nodo de origen: ")
    target = read_id("Id del nodo de destino: ")
    result = lg.req_1(control, source, target)

    status = lg.result_get(result, "status")
    print("\n===== Requerimiento 1 =====")
    print(f"Tiempo de ejecución: {lg.result_get(result, 'elapsed'):.2f} ms")
    if status == "invalid_node":
        print("El nodo de origen o el de destino no existe en el grafo.\n")
    elif status == "no_path":
        print("No existe una ruta entre los dos nodos.\n")
    else:
        nodes = lg.result_get(result, "nodes")
        arcs = lg.result_get(result, "arcs")
        print_summary([
            ("Número total de nodos de la ruta", lt.size(nodes)),
            ("Número total de arcos de la ruta", lt.size(arcs)),
            ("Distancia total (m)", f"{lg.result_get(result, 'distance'):.2f}"),
            ("Tiempo estimado total (s)", f"{lg.result_get(result, 'time'):.2f}"),
        ])
        print("\nNodos de la ruta:")
        print_limited(nodes, 10, 5, node_short_row, NODE_SHORT_HEADERS)
        print("\nSegmentos de la ruta:")
        print_limited(arcs, 10, 5, edge_speed_row, EDGE_SPEED_HEADERS)
        print()

def print_req_2(control):
    """
        Función que imprime la solución del Requerimiento 2 en consola
    """
    if not check_loaded():
        return
    source = read_id("Id del nodo de origen: ")
    target = read_id("Id del nodo de destino: ")
    max_time = float(input("Tiempo máximo permitido (s): ").strip().replace(",", "."))
    result = lg.req_2(control, source, target, max_time)

    status = lg.result_get(result, "status")
    print("\n===== Requerimiento 2 =====")
    print(f"Tiempo de ejecución: {lg.result_get(result, 'elapsed'):.2f} ms")
    if status == "invalid_node":
        print("El nodo de origen o el de destino no existe en el grafo.\n")
    elif status == "no_path":
        print("No existe una ruta entre los dos nodos.\n")
    else:
        nodes = lg.result_get(result, "nodes")
        arcs = lg.result_get(result, "arcs")
        if lg.result_get(result, "within"):
            reachable = "Sí"
        else:
            reachable = "No"
        print_summary([
            ("¿Se alcanza dentro del límite?", reachable),
            ("Tiempo máximo permitido (s)", f"{max_time:.2f}"),
            ("Tiempo total de la ruta mínima (s)", f"{lg.result_get(result, 'time'):.2f}"),
            ("Distancia total de la ruta (m)", f"{lg.result_get(result, 'distance'):.2f}"),
            ("Número de nodos de la ruta", lt.size(nodes)),
            ("Número de arcos de la ruta", lt.size(arcs)),
        ])
        print("\nNodos de la ruta:")
        print_limited(nodes, 10, 5, node_short_row, NODE_SHORT_HEADERS)
        print("\nArcos de la ruta:")
        print_limited(arcs, 20, 10, edge_time_row, EDGE_TIME_HEADERS)
        print()


def print_req_3(control):
    """
        Función que imprime la solución del Requerimiento 3 en consola
    """
    # TODO: Imprimir el resultado del requerimiento 3
    pass


def print_req_4(control):
    """
        Función que imprime la solución del Requerimiento 4 en consola
    """
    if not check_loaded():
        return
    source = read_id("Id del nodo inicial: ")
    result = lg.req_4(control, source)

    status = lg.result_get(result, "status")
    print("\n===== Requerimiento 4 =====")
    print(f"Tiempo de ejecución: {lg.result_get(result, 'elapsed'):.2f} ms")
    if status == "invalid_node":
        print("El nodo inicial no existe en el grafo.\n")
    else:
        print_summary([
            ("Nodos alcanzables (incluye el inicial)", lg.result_get(result, 'reachable')),
            ("Nodos NO alcanzables", lg.result_get(result, 'unreachable')),
            ("Nodo más lejano en tiempo",
             f"{lg.result_get(result, 'far_time_id')} ({lg.result_get(result, 'far_time'):.2f} s)"),
            ("Nodo más lejano en distancia",
             f"{lg.result_get(result, 'far_dist_id')} ({lg.result_get(result, 'far_dist'):.2f} m)"),
        ])
        print("\nNodos alcanzables (ordenados por Id):")
        print_limited(lg.result_get(result, "rows"), 20, 10, reach_row, REACH_HEADERS)
        print()


def print_req_5(control):
    """
        Función que imprime la solución del Requerimiento 5 en consola
    """
    if not check_loaded():
        return
    source = read_id("Id del nodo inicial: ")
    radius = float(input("Radio de la zona circular (km): ").strip().replace(",", "."))
    result = lg.req_5(control, source, radius)

    status = lg.result_get(result, "status")
    print("\n===== Requerimiento 5 =====")
    print(f"Tiempo de ejecución: {lg.result_get(result, 'elapsed'):.2f} ms")
    if status == "invalid_node":
        print("El nodo inicial no existe en el grafo.\n")
    else:
        print_summary([
            ("Número total de nodos de la red", lg.result_get(result, 'nodes')),
            ("Número total de arcos de la red", lg.result_get(result, 'arcs')),
            ("Costo total (distancia, m)", f"{lg.result_get(result, 'cost'):.2f}"),
            ("Semáforos en los nodos de la red", lg.result_get(result, 'signals')),
        ])
        print("\nConexiones de la red:")
        print_limited(lg.result_get(result, "edges"), 20, 10, connection_row, CONNECTION_HEADERS)
        print()


def print_route_with_signals(title, route):
    arcs = lg.result_get(route, "arcs")
    print(f"\n{title}")
    print_summary([
        ("Distancia total (m)", f"{lg.result_get(route, 'distance'):.2f}"),
        ("Tiempo total con semáforos (s)", f"{lg.result_get(route, 'time'):.2f}"),
        ("Tiempo detenido en semáforos (s)", f"{lg.result_get(route, 'stopped'):.2f}"),
        ("Número de arcos", lt.size(arcs)),
    ])
    print()
    print_limited(arcs, 20, 10, edge_time_length_row, EDGE_TIME_LENGTH_HEADERS)


def print_req_6(control):
    """
        Función que imprime la solución del Requerimiento 6 en consola
    """
    if not check_loaded():
        return
    origin = read_id("Id del nodo de origen: ")
    destination = read_id("Id del nodo de destino: ")
    result = lg.req_6(control, origin, destination)

    status = lg.result_get(result, "status")
    print("\n===== Requerimiento 6 =====")
    print(f"Tiempo de ejecución: {lg.result_get(result, 'elapsed'):.2f} ms")
    if status == "invalid_node":
        print("El nodo de origen o el de destino no existe en el grafo.\n")
    elif status == "no_go_path":
        print("No existe una ruta de ida entre el origen y el destino.\n")
    elif status == "no_back_path":
        print("Existe ruta de ida, pero no hay ruta de regreso al origen.\n")
    else:
        print_route_with_signals("--- Ruta de ida (menor tiempo) ---", lg.result_get(result, "go"))
        print_route_with_signals("--- Ruta de regreso (menor número de arcos) ---", lg.result_get(result, "back"))
        print()


# Se crea la lógica asociado a la vista
control = new_logic()


# main del ejercicio
def main():
    """
    Menu principal
    """
    working = True
    #ciclo del menu
    while working:
        print_menu()
        inputs = input('Seleccione una opción para continuar\n')
        if not inputs.strip().isdigit():
            print("Opción errónea, vuelva a elegir.\n")
        elif int(inputs) == 0:
            print("Cargando información de los archivos ....\n")
            load_data(control)
        elif int(inputs) == 1:
            print_req_1(control)

        elif int(inputs) == 2:
            print_req_2(control)

        elif int(inputs) == 3:
            print_req_3(control)

        elif int(inputs) == 4:
            print_req_4(control)

        elif int(inputs) == 5:
            print_req_5(control)

        elif int(inputs) == 6:
            print_req_6(control)

        elif int(inputs) == 7:
            working = False
            print("\nGracias por utilizar el programa")
        else:
            print("Opción errónea, vuelva a elegir.\n")
    sys.exit(0)


if __name__ == "__main__":
    main()