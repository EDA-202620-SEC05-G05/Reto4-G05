import csv
import math
import time

from DataStructures.Graph import digraph as G
from DataStructures.Graph import vertex as vtx
from DataStructures.Graph import edge
from DataStructures.Graph import bfs
from DataStructures.Graph import dijkstra
from DataStructures.Graph import prim
from DataStructures.Map import map_linear_probing as mp
from DataStructures.List import array_list as lt
from DataStructures.Stack import stack

# Tamaño máximo de campo del módulo csv (recomendado por el enunciado)
csv.field_size_limit(2147483647)

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

EXTREME_COUNT = 5            # cuántos primeros/últimos nodos y arcos se reportan
SIGNAL_PENALTY = 30          # segundos extra por semáforo (Req 6)
EARTH_RADIUS_KM = 6371.0     # radio de la Tierra para Haversine
NO_NAME = "Vía sin nombre"

# Posiciones dentro de un registro de nodo (array_list)
NODE_ID = 0
NODE_LAT = 1
NODE_LON = 2
NODE_SIGNAL = 3

# Posiciones dentro de un registro de arco (array_list)
EDGE_ID = 0
EDGE_SOURCE = 1
EDGE_TARGET = 2
EDGE_DIST = 3
EDGE_SPEED = 4
EDGE_TIME = 5
EDGE_HIGHWAY = 6
EDGE_NAME = 7

# Posiciones dentro de una fila del Req 4 (array_list)
ROW_ID = 0
ROW_TIME_NODES = 1
ROW_TIME = 2
ROW_DIST_NODES = 3
ROW_DIST = 4


# ---------------------------------------------------------------------------
# Registros (todo se maneja con array_list y map, sin listas/dicts de Python)
# ---------------------------------------------------------------------------

def new_result():
    """
    Crea un mapa (map_linear_probing) para devolver resultados con llaves de texto.
    """
    return mp.new_map(16, 0.5)


def result_get(result, key):
    """
    Retorna el valor asociado a ``key`` en un resultado (None si no existe).
    """
    return mp.get(result, key)


def new_node_record(node_id, lat, lon, signal):
    record = lt.new_list()
    lt.add_last(record, node_id)
    lt.add_last(record, lat)
    lt.add_last(record, lon)
    lt.add_last(record, signal)
    return record


def new_edge_record(edge_id, source, target, dist, speed, travel_time,
                    highway, name):
    record = lt.new_list()
    lt.add_last(record, edge_id)
    lt.add_last(record, source)
    lt.add_last(record, target)
    lt.add_last(record, dist)
    lt.add_last(record, speed)
    lt.add_last(record, travel_time)
    lt.add_last(record, highway)
    lt.add_last(record, name)
    return record


def node_id(record):
    return lt.get_element(record, NODE_ID)


def node_lat(record):
    return lt.get_element(record, NODE_LAT)


def node_lon(record):
    return lt.get_element(record, NODE_LON)


def node_has_signal(record):
    return lt.get_element(record, NODE_SIGNAL)


def edge_id(record):
    return lt.get_element(record, EDGE_ID)


def edge_source(record):
    return lt.get_element(record, EDGE_SOURCE)


def edge_target(record):
    return lt.get_element(record, EDGE_TARGET)


def edge_dist(record):
    return lt.get_element(record, EDGE_DIST)


def edge_speed(record):
    return lt.get_element(record, EDGE_SPEED)


def edge_time(record):
    return lt.get_element(record, EDGE_TIME)


def edge_highway(record):
    return lt.get_element(record, EDGE_HIGHWAY)


def edge_name(record):
    """
    Nombre de la vía; si no tiene, retorna "Vía sin nombre".
    """
    name = lt.get_element(record, EDGE_NAME)
    if name is None or name.strip() == "":
        return NO_NAME
    return name


def row_field(row, pos):
    """
    Retorna un campo de una fila del Req 4 (ver constantes ROW_*).
    """
    return lt.get_element(row, pos)


def parse_id(text):
    """
    Convierte un identificador a entero; si no es posible lo deja como texto.
    """
    text = text.strip()
    try:
        return int(text)
    except ValueError:
        return text


def parse_bool(text):
    return text.strip().lower() == "true"


def new_logic():
    """
    Crea el catalogo para almacenar las estructuras de datos.

    El catálogo es un mapa con dos grafos (digraph):
    - "directed": grafo dirigido (un arco por cada registro de edges.csv)
    - "undirected": grafo no dirigido (cada conexión como dos arcos)
    """
    catalog = mp.new_map(4, 0.5)
    mp.put(catalog, "directed", G.new_graph(1000))
    mp.put(catalog, "undirected", G.new_graph(1000))
    return catalog


# ---------------------------------------------------------------------------
# Funciones para la carga de datos
# ---------------------------------------------------------------------------

def insert_bounded(my_list, record, id_pos, keep_smallest):
    """
    Mantiene en ``my_list`` (ordenada ascendentemente por id) solo los
    EXTREME_COUNT registros más pequeños (keep_smallest=True) o más grandes
    (keep_smallest=False) vistos hasta el momento.

    Complejidad: O(1), porque la lista nunca supera EXTREME_COUNT = 5 elementos.
    """
    key = lt.get_element(record, id_pos)
    n = lt.size(my_list)
    if n == EXTREME_COUNT:
        if keep_smallest:
            if key >= lt.get_element(lt.last_element(my_list), id_pos):
                return
        else:
            if key <= lt.get_element(lt.first_element(my_list), id_pos):
                return
    pos = 0
    while pos < n and lt.get_element(lt.get_element(my_list, pos), id_pos) < key:
        pos += 1
    lt.insert_element(my_list, record, pos)
    if lt.size(my_list) > EXTREME_COUNT:
        if keep_smallest:
            lt.remove_last(my_list)
        else:
            lt.remove_first(my_list)


def load_nodes(directed, undirected, nodes_path):
    """
    Lee UNA vez nodes-XX.csv, inserta cada nodo en ambos grafos (el registro
    del nodo se comparte como información del vértice) y lleva el conteo de
    semáforos y los 5 primeros / 5 últimos nodos por node_id. O(N).
    """
    first_nodes = lt.new_list()
    last_nodes = lt.new_list()
    signals = 0
    with open(nodes_path, encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            key = parse_id(row["node_id"])
            signal = parse_bool(row["traffic_signal"])
            record = new_node_record(key, float(row["latitude"]),
                                     float(row["longitude"]), signal)
            G.insert_vertex(directed, key, record)
            G.insert_vertex(undirected, key, record)
            if signal:
                signals += 1
            insert_bounded(first_nodes, record, NODE_ID, True)
            insert_bounded(last_nodes, record, NODE_ID, False)

    result = new_result()
    mp.put(result, "signals", signals)
    mp.put(result, "first", first_nodes)
    mp.put(result, "last", last_nodes)
    return result


def load_edges(directed, undirected, edges_path):
    """
    Lee UNA vez edges-XX.csv y agrega cada registro al grafo dirigido; en el
    no dirigido se agrega el registro y, si es oneway=True, también el arco
    de vuelta con el mismo registro (mismo edge_id). Los arcos se agregan con
    ``add_parallel_edge``, de modo que dos registros distintos entre los
    mismos nodos NO se reemplazan entre sí. Lleva el arco de mayor tiempo
    (empate: menor id), el de mayor distancia (empate: mayor id), el conteo
    de vías de un solo sentido y los 5 primeros / 5 últimos arcos por
    edge_id. O(M).
    """
    first_edges = lt.new_list()
    last_edges = lt.new_list()
    oneway_count = 0
    max_time_id = None
    max_time = 0
    max_dist_id = None
    max_dist = 0
    with open(edges_path, encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            key = parse_id(row["edge_id"])
            source = parse_id(row["source"])
            target = parse_id(row["target"])
            dist = float(row["distance_m"])
            speed = float(row["speed_kph"])
            travel_time = float(row["travel_time_s"])
            oneway = parse_bool(row["oneway"])
            record = new_edge_record(key, source, target, dist, speed,
                                     travel_time, row["highway"], row["name"])

            if (max_time_id is None or travel_time > max_time
                    or (travel_time == max_time and key < max_time_id)):
                max_time_id = key
                max_time = travel_time
            if (max_dist_id is None or dist > max_dist
                    or (dist == max_dist and key > max_dist_id)):
                max_dist_id = key
                max_dist = dist
            if oneway:
                oneway_count += 1
            insert_bounded(first_edges, record, EDGE_ID, True)
            insert_bounded(last_edges, record, EDGE_ID, False)

            if G.contains_vertex(directed, source) and G.contains_vertex(directed, target):
                G.add_parallel_edge(directed, source, target, record)
                G.add_parallel_edge(undirected, source, target, record)
                if oneway:
                    G.add_parallel_edge(undirected, target, source, record)

    result = new_result()
    mp.put(result, "oneway", oneway_count)
    mp.put(result, "max_time_id", max_time_id)
    mp.put(result, "max_time", max_time)
    mp.put(result, "max_dist_id", max_dist_id)
    mp.put(result, "max_dist", max_dist)
    mp.put(result, "first", first_edges)
    mp.put(result, "last", last_edges)
    return result


def load_data(catalog, nodes_path, edges_path):
    """
    Carga los datos del reto (nodes-XX.csv y edges-XX.csv, cada archivo se
    lee una sola vez) y retorna un mapa con el reporte de carga.

    Complejidad: O(N + M)
        - N: número de filas (nodos) de nodes-XX.csv.
        - M: número de filas (arcos) de edges-XX.csv.
        Cada fila se procesa con un número constante de operaciones: put/get
        en mapas (O(1) promedio con linear probing y factor de carga 0.5;
        los rehash se amortizan), agregar arcos a los dos grafos, comparar
        contra los máximos y actualizar las listas de 5 primeros/últimos
        (tamaño fijo, O(1)). No se ordena nada: los extremos se mantienen
        mientras se lee el archivo.
    """
    start = get_time()
    directed = G.new_graph(1000)
    undirected = G.new_graph(1000)
    mp.put(catalog, "directed", directed)
    mp.put(catalog, "undirected", undirected)

    node_info = load_nodes(directed, undirected, nodes_path)
    edge_info = load_edges(directed, undirected, edges_path)

    report = new_result()
    mp.put(report, "time_ms", delta_time(start, get_time()))
    mp.put(report, "nodes", G.order(directed))
    mp.put(report, "directed_arcs", G.size(directed))
    mp.put(report, "undirected_arcs", G.size(undirected))
    mp.put(report, "max_time_id", result_get(edge_info, "max_time_id"))
    mp.put(report, "max_time", result_get(edge_info, "max_time"))
    mp.put(report, "max_dist_id", result_get(edge_info, "max_dist_id"))
    mp.put(report, "max_dist", result_get(edge_info, "max_dist"))
    mp.put(report, "signals", result_get(node_info, "signals"))
    mp.put(report, "oneway", result_get(edge_info, "oneway"))
    mp.put(report, "first_nodes", result_get(node_info, "first"))
    mp.put(report, "last_nodes", result_get(node_info, "last"))
    mp.put(report, "first_edges", result_get(edge_info, "first"))
    mp.put(report, "last_edges", result_get(edge_info, "last"))
    return report


# ---------------------------------------------------------------------------
# Funciones auxiliares de grafos y rutas
# ---------------------------------------------------------------------------

def id_less(id_1, id_2):
    """
    Criterio de ordenamiento ascendente por id.
    """
    return id_1 < id_2


def arc_time(arc):
    """
    Costo de un arco por tiempo: travel_time_s del registro guardado. O(1).
    Se usa como ``weight_of`` en Dijkstra.
    """
    return edge_time(edge.weight(arc))


def arc_distance(arc):
    """
    Costo de un arco por distancia: distance_m del registro guardado. O(1).
    Se usa como ``weight_of`` en Dijkstra y en Prim.
    """
    return edge_dist(edge.weight(arc))


def has_signal(graph, key_v):
    """
    True si el vértice ``key_v`` tiene semáforo. O(1) promedio.
    """
    return node_has_signal(G.get_vertex_information(graph, key_v))


def arc_record(graph, key_u, key_v):
    """
    Retorna el registro del arco key_u -> key_v (el primero agregado si hay
    arcos paralelos). O(1) promedio.
    """
    arc = vtx.get_edge(G.get_vertex(graph, key_u), key_v)
    return edge.weight(arc)


def stack_to_list(path):
    """
    Vacía una pila de camino (el tope es el origen) en una lista ordenada
    origen -> destino. O(L), con L = tamaño del camino.
    """
    result = lt.new_list()
    while not stack.is_empty(path):
        lt.add_last(result, stack.pop(path))
    return result


def arcs_to_records(arcs):
    """
    Convierte una lista de arcos del grafo en la lista de sus registros. O(L).
    """
    records = lt.new_list()
    for i in range(lt.size(arcs)):
        lt.add_last(records, edge.weight(lt.get_element(arcs, i)))
    return records


def path_arcs(graph, ids):
    """
    Dada la lista de ids de nodos de una ruta (origen -> destino) retorna la
    lista de registros de los arcos de la ruta. O(L).
    """
    arcs = lt.new_list()
    for i in range(lt.size(ids) - 1):
        lt.add_last(arcs, arc_record(graph, lt.get_element(ids, i),
                                     lt.get_element(ids, i + 1)))
    return arcs


def path_nodes(graph, ids):
    """
    Dada la lista de ids de una ruta retorna la lista de registros de nodo
    (id, latitud, longitud, semáforo) en el mismo orden. O(L).
    """
    nodes = lt.new_list()
    for i in range(lt.size(ids)):
        lt.add_last(nodes, G.get_vertex_information(graph, lt.get_element(ids, i)))
    return nodes


def sum_field(records, pos):
    """
    Suma el campo ``pos`` de todos los registros de la lista. O(L).
    """
    total = 0
    for i in range(lt.size(records)):
        total += lt.get_element(lt.get_element(records, i), pos)
    return total


def fill_route(result, graph, ids):
    """
    Agrega a ``result`` los nodos, arcos, distancia y tiempo de una ruta. O(L).
    """
    arcs = path_arcs(graph, ids)
    mp.put(result, "nodes", path_nodes(graph, ids))
    mp.put(result, "arcs", arcs)
    mp.put(result, "distance", sum_field(arcs, EDGE_DIST))
    mp.put(result, "time", sum_field(arcs, EDGE_TIME))
    return result


# ---------------------------------------------------------------------------
# Funciones de consulta sobre el catálogo
# ---------------------------------------------------------------------------

def req_1(catalog, source, target):
    """
    Req 1: ruta con el menor número de segmentos entre dos intersecciones.
    Grafo dirigido + BFS (el BFS garantiza el menor número de arcos porque
    todos los arcos cuentan igual).

    Complejidad: O(V + E)
        - V: número de vértices del grafo dirigido.
        - E: número de arcos del grafo dirigido.
        El BFS visita cada vértice alcanzable una sola vez (marcado en un
        mapa, O(1) promedio) y recorre cada arco una sola vez. Reconstruir
        la ruta cuesta O(L), con L = número de nodos de la ruta (L <= V).

    :returns: Mapa con "status" ("ok", "invalid_node" o "no_path"), "elapsed"
              y, si hay ruta, "nodes", "arcs", "distance" y "time".
    """
    start = get_time()
    graph = mp.get(catalog, "directed")
    result = new_result()

    if not (G.contains_vertex(graph, source) and G.contains_vertex(graph, target)):
        mp.put(result, "status", "invalid_node")
    else:
        search = bfs.bfs(graph, source)
        path = bfs.path_to(target, search)
        if path is None:
            mp.put(result, "status", "no_path")
        else:
            fill_route(result, graph, stack_to_list(path))
            mp.put(result, "status", "ok")

    mp.put(result, "elapsed", delta_time(start, get_time()))
    return result


def req_2(catalog, source, target, max_time):
    """
    Req 2: ruta de tiempo mínimo entre dos intersecciones y verificación de
    si se alcanza dentro de un tiempo máximo. Grafo dirigido + Dijkstra por
    travel_time_s (pesos no negativos), detenido cuando el tiempo del
    destino ya es definitivo. No se corta la búsqueda al superar el límite
    porque igual se debe reportar la ruta mínima encontrada.

    Complejidad: O(E log V + L)
        - V: número de vértices del grafo dirigido.
        - E: número de arcos del grafo dirigido.
        - L: número de nodos de la ruta (L <= V).
        Dijkstra con cola de prioridad (heap) cuesta O(E log V): cada
        vértice se finaliza una vez y cada arco se relaja una vez (inserción
        en el heap O(log V)); consultar mapas es O(1) promedio. Reconstruir
        la ruta y sumar distancia y tiempo cuesta O(L).

    :param max_time: Tiempo máximo permitido en segundos

    :returns: Mapa con "status" ("ok", "invalid_node" o "no_path"), "elapsed"
              y, si hay ruta, "within" (True si time <= max_time), "time",
              "distance", "nodes" y "arcs".
    """
    start = get_time()
    graph = mp.get(catalog, "directed")
    result = new_result()

    if not (G.contains_vertex(graph, source) and G.contains_vertex(graph, target)):
        mp.put(result, "status", "invalid_node")
    else:
        search = dijkstra.dijkstra(graph, source, arc_time, target=target)
        path = dijkstra.path_to(target, search)
        if path is None:
            mp.put(result, "status", "no_path")
        else:
            ids = stack_to_list(path)
            arcs = arcs_to_records(stack_to_list(dijkstra.arcs_to(target, search)))
            total_time = sum_field(arcs, EDGE_TIME)
            mp.put(result, "nodes", path_nodes(graph, ids))
            mp.put(result, "arcs", arcs)
            mp.put(result, "distance", sum_field(arcs, EDGE_DIST))
            mp.put(result, "time", total_time)
            mp.put(result, "within", total_time <= max_time)
            mp.put(result, "status", "ok")

    mp.put(result, "elapsed", delta_time(start, get_time()))
    return result


def req_3(catalog):
    """
    Retorna el resultado del requerimiento 3
    """
    # TODO: Modificar el requerimiento 3
    pass


def req_4(catalog, source):
    """
    Req 4: compara tiempos mínimos y distancias mínimas hacia todos los nodos
    alcanzables desde ``source``. Grafo dirigido + dos Dijkstra completos
    (uno con travel_time_s y otro con distance_m): las dos métricas pueden
    tener caminos óptimos distintos, por eso se necesitan los dos.

    Complejidad: O((V + E) log V)
        - V: número de vértices del grafo dirigido (alcanzables desde source).
        - E: número de arcos del grafo dirigido (que salen de esos vértices).
        - R: número de nodos alcanzables (R <= V).
        Dos Dijkstra cuestan O(E log V) cada uno. Ordenar los R alcanzables
        por id con merge sort cuesta O(R log R). El resto (buscar el más
        lejano y armar las filas) es un recorrido O(R); el número de nodos
        de cada ruta lo guarda Dijkstra (``nodes_to``, O(1)), así que no se
        reconstruye cada ruta (eso costaría O(R * L)).

    :returns: Mapa con "status", "elapsed", "reachable", "unreachable",
              "far_time_id", "far_time", "far_dist_id", "far_dist" y "rows"
              (lista de filas ordenadas por id, ver ROW_* y row_field).
    """
    start = get_time()
    graph = mp.get(catalog, "directed")
    result = new_result()

    if not G.contains_vertex(graph, source):
        mp.put(result, "status", "invalid_node")
    else:
        by_time = dijkstra.dijkstra(graph, source, arc_time)
        by_dist = dijkstra.dijkstra(graph, source, arc_distance)

        ids = lt.merge_sort(mp.key_set(by_time["visited"]), id_less)
        rows = lt.new_list()
        far_time_id = None
        far_time = 0
        far_dist_id = None
        far_dist = 0
        for i in range(lt.size(ids)):
            key = lt.get_element(ids, i)
            time_value = dijkstra.dist_to(key, by_time)
            dist_value = dijkstra.dist_to(key, by_dist)

            # ids ascendentes + comparación estricta: en empate gana el menor id
            if far_time_id is None or time_value > far_time:
                far_time_id = key
                far_time = time_value
            if far_dist_id is None or dist_value > far_dist:
                far_dist_id = key
                far_dist = dist_value

            row = lt.new_list()
            lt.add_last(row, key)
            lt.add_last(row, dijkstra.nodes_to(key, by_time))
            lt.add_last(row, time_value)
            lt.add_last(row, dijkstra.nodes_to(key, by_dist))
            lt.add_last(row, dist_value)
            lt.add_last(rows, row)

        mp.put(result, "reachable", lt.size(ids))
        mp.put(result, "unreachable", G.order(graph) - lt.size(ids))
        mp.put(result, "far_time_id", far_time_id)
        mp.put(result, "far_time", far_time)
        mp.put(result, "far_dist_id", far_dist_id)
        mp.put(result, "far_dist", far_dist)
        mp.put(result, "rows", rows)
        mp.put(result, "status", "ok")

    mp.put(result, "elapsed", delta_time(start, get_time()))
    return result


def haversine_km(lat_1, lon_1, lat_2, lon_2):
    """
    Distancia "directa" en km entre dos coordenadas (fórmula de Haversine). O(1).
    """
    phi_1 = math.radians(lat_1)
    phi_2 = math.radians(lat_2)
    d_phi = math.radians(lat_2 - lat_1)
    d_lambda = math.radians(lon_2 - lon_1)
    a = (math.sin(d_phi / 2) ** 2
         + math.cos(phi_1) * math.cos(phi_2) * math.sin(d_lambda / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, a)))


def connection_less(record_1, record_2):
    """
    Orden de conexiones: primero por el vértice de menor id y, en empate,
    por el vértice de mayor id.
    """
    low_1 = min(edge_source(record_1), edge_target(record_1))
    high_1 = max(edge_source(record_1), edge_target(record_1))
    low_2 = min(edge_source(record_2), edge_target(record_2))
    high_2 = max(edge_source(record_2), edge_target(record_2))
    if low_1 != low_2:
        return low_1 < low_2
    return high_1 < high_2


def zone_nodes(graph, source, radius_km):
    """
    Retorna un mapa con las llaves de la zona circular: los nodos alcanzables
    desde ``source`` por cualquier camino del grafo (BFS) cuya distancia
    Haversine a ``source`` es <= ``radius_km``.

    Complejidad: O(V + E) por el BFS y O(R) por los Haversine, con V y E el
    número de vértices y arcos del grafo y R el número de nodos alcanzables.
    """
    origin = G.get_vertex_information(graph, source)
    lat_0 = node_lat(origin)
    lon_0 = node_lon(origin)

    reachable = mp.key_set(bfs.bfs(graph, source)["marked"])
    zone = mp.new_map(lt.size(reachable), 0.5)
    for i in range(lt.size(reachable)):
        key = lt.get_element(reachable, i)
        record = G.get_vertex_information(graph, key)
        if haversine_km(lat_0, lon_0, node_lat(record), node_lon(record)) <= radius_km:
            mp.put(zone, key, True)
    return zone


def req_5(catalog, source, radius_km):
    """
    Req 5: red vial mínima que conecta las intersecciones de la zona circular
    de radio ``radius_km`` alrededor de ``source``. Grafo NO dirigido.

    La zona son los nodos alcanzables desde ``source`` (por un camino del
    grafo no dirigido, sin exigir que el camino quede dentro del círculo)
    cuya distancia Haversine a ``source`` es <= radio. Sobre esos nodos se
    ejecuta Prim (por distance_m): árbol de expansión mínima desde ``source``
    y, si algún nodo de la zona queda desconectado de los demás usando solo
    nodos de la zona, se continúa Prim desde él (bosque de expansión mínima)
    para que todos los nodos de la zona estén en la red.

    Complejidad: O(V + E + E_z log V_z)
        - V: número de vértices del grafo no dirigido.
        - E: número de arcos del grafo no dirigido.
        - V_z: número de nodos de la zona (= nodos de la red resultante).
        - E_z: número de arcos que salen de los nodos de la zona (los que
          apuntan fuera de la zona se descartan en O(1) con un mapa).
        El BFS que halla los alcanzables cuesta O(V + E) y los Haversine
        O(V). Prim con heap cuesta O(E_z log V_z) en total (todas las
        ejecuciones juntas visitan cada nodo y arco de la zona una sola vez).
        Armar las conexiones, sumar costos y contar semáforos es O(V_z), y
        ordenar las conexiones con merge sort cuesta O(V_z log V_z), que
        queda dominado por Prim.

    :returns: Mapa con "status", "elapsed", "nodes", "arcs", "cost",
              "signals" y "edges" (registros de arco ordenados por
              (menor id, mayor id)).
    """
    start = get_time()
    graph = mp.get(catalog, "undirected")
    result = new_result()

    if not G.contains_vertex(graph, source):
        mp.put(result, "status", "invalid_node")
    else:
        zone = zone_nodes(graph, source, radius_km)

        def in_zone(key_v):
            return mp.contains(zone, key_v)

        search = prim.prim(graph, source, arc_distance, in_zone)
        zone_keys = mp.key_set(zone)
        for i in range(lt.size(zone_keys)):
            key = lt.get_element(zone_keys, i)
            if not mp.contains(search["marked"], key):
                prim.prim(graph, key, arc_distance, in_zone, search)

        members = prim.vertices_mst(search)
        connections = lt.new_list()
        cost = 0
        signals = 0
        for i in range(lt.size(members)):
            key = lt.get_element(members, i)
            if has_signal(graph, key):
                signals += 1
            arc = prim.arc_of(key, search)
            if arc is not None:
                record = edge.weight(arc)
                lt.add_last(connections, record)
                cost += edge_dist(record)
        lt.merge_sort(connections, connection_less)

        mp.put(result, "nodes", lt.size(members))
        mp.put(result, "arcs", lt.size(connections))
        mp.put(result, "cost", cost)
        mp.put(result, "signals", signals)
        mp.put(result, "edges", connections)
        mp.put(result, "status", "ok")

    mp.put(result, "elapsed", delta_time(start, get_time()))
    return result


def route_with_signals(graph, ids, arcs):
    """
    Resumen de una ruta (ids de nodos origen -> destino y registros de sus
    arcos) con 30 s extra por cada semáforo en los nodos intermedios (se
    excluyen origen y destino). O(L).
    """
    route = new_result()
    stopped = 0
    for i in range(1, lt.size(ids) - 1):
        if has_signal(graph, lt.get_element(ids, i)):
            stopped += SIGNAL_PENALTY
    mp.put(route, "arcs", arcs)
    mp.put(route, "distance", sum_field(arcs, EDGE_DIST))
    mp.put(route, "stopped", stopped)
    mp.put(route, "time", sum_field(arcs, EDGE_TIME) + stopped)
    return route


def req_6(catalog, origin, destination):
    """
    Req 6: ruta circular. Grafo dirigido.
    - Ida: Dijkstra por tiempo (travel_time_s + 30 s por semáforo
      intermedio), detenido al finalizar el destino.
    - Vuelta: BFS desde el destino (menor número de arcos) hasta el origen;
      el tiempo se calcula después con el recargo de semáforos.

    Complejidad: O(E log V + V)
        - V: número de vértices del grafo dirigido.
        - E: número de arcos del grafo dirigido.
        - L: número de nodos de cada ruta (L <= V).
        Dijkstra para la ida cuesta O(E log V); el BFS de la vuelta cuesta
        O(V + E); reconstruir cada ruta y calcular sus totales (distancia,
        tiempo y semáforos) cuesta O(L).

    :returns: Mapa con "status" ("ok", "invalid_node", "no_go_path" o
              "no_back_path"), "elapsed" y, si hay rutas, "go" y "back"
              (cada una con "arcs", "distance", "stopped" y "time").
    """
    start = get_time()
    graph = mp.get(catalog, "directed")
    result = new_result()

    if not (G.contains_vertex(graph, origin) and G.contains_vertex(graph, destination)):
        mp.put(result, "status", "invalid_node")
    else:
        def signal_cost(key_v):
            if has_signal(graph, key_v):
                return SIGNAL_PENALTY
            return 0

        go_search = dijkstra.dijkstra(graph, origin, arc_time, signal_cost,
                                      destination)
        go_path = dijkstra.path_to(destination, go_search)
        if go_path is None:
            mp.put(result, "status", "no_go_path")
        else:
            back_search = bfs.bfs(graph, destination)
            back_path = bfs.path_to(origin, back_search)
            if back_path is None:
                mp.put(result, "status", "no_back_path")
            else:
                go_ids = stack_to_list(go_path)
                go_arcs = arcs_to_records(
                    stack_to_list(dijkstra.arcs_to(destination, go_search)))
                back_ids = stack_to_list(back_path)
                mp.put(result, "go", route_with_signals(graph, go_ids, go_arcs))
                mp.put(result, "back", route_with_signals(
                    graph, back_ids, path_arcs(graph, back_ids)))
                mp.put(result, "status", "ok")

    mp.put(result, "elapsed", delta_time(start, get_time()))
    return result


# ---------------------------------------------------------------------------
# Funciones para medir tiempos de ejecucion
# ---------------------------------------------------------------------------

def get_time():
    """
    devuelve el instante tiempo de procesamiento en milisegundos
    """
    return float(time.perf_counter()*1000)


def delta_time(start, end):
    """
    devuelve la diferencia entre tiempos de procesamiento muestreados
    """
    elapsed = float(end - start)
    return elapsed