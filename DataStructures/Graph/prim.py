from DataStructures.Graph import digraph as G
from DataStructures.Graph import edge
from DataStructures.Graph import prim_structure as prim_st
from DataStructures.Map import map_linear_probing as mp
from DataStructures.List import array_list as lt
from DataStructures.Priority_queue import priority_queue as pq


def default_weight(arc):
    """
    Peso por defecto de un arco: el peso numérico guardado en el arco.
    """
    return edge.weight(arc)


def allow_all(key_v):
    """
    Filtro por defecto: se permite visitar cualquier vértice.
    """
    return True


def prim(my_graph, source, weight_of=default_weight, allow=allow_all,
         search=None):
    """
    Algoritmo de Prim (versión perezosa con cola de prioridad mínima) que
    construye el árbol de expansión mínima de la componente del vértice
    ``source``.

    Se asume que ``my_graph`` representa un grafo NO dirigido (cada conexión
    almacenada como dos arcos, uno de ida y otro de vuelta). Si hay arcos
    paralelos entre dos vértices, se elige el de menor peso.

    Si se pasa una estructura ``search`` ya creada (de una ejecución anterior),
    el algoritmo continúa sobre ella desde ``source``: sirve para cubrir
    varias componentes y obtener un bosque de expansión mínima.

    Complejidad: O(E log V)
        - V: vértices visitados por el algoritmo (los que cumplen ``allow``
          y son alcanzables desde ``source``).
        - E: arcos que salen de esos vértices.
        Cada arco se examina una vez (O(1) en promedio con los mapas) y, si
        mejora la distancia conocida de su destino, se inserta en el heap
        (O(log E) = O(log V)).

    :param my_graph: Grafo (no dirigido) sobre el que se ejecuta Prim
    :param source: Vértice inicial
    :param weight_of: Función que recibe un arco y retorna su peso numérico
    :param allow: Función que recibe la llave de un vértice y retorna True si
                  se permite incluirlo en el árbol
    :param search: Estructura de búsqueda de una ejecución anterior (opcional)

    :raises Exception: Si el vértice ``source`` no existe

    :returns: Estructura de búsqueda con ``marked`` (vértices del árbol),
              ``edge_from`` (vértice desde el que se llegó a cada vértice),
              ``arc_to`` (arco usado para llegar a cada vértice) y
              ``dist_to`` (peso del arco que conecta cada vértice al árbol)
    :rtype: prim_search
    """
    if not G.contains_vertex(my_graph, source):
        raise Exception("El vertice source no existe")

    if search is None:
        search = prim_st.new_prim_structure(source, G.order(my_graph))
        search["arc_to"] = mp.new_map(G.order(my_graph), 0.5)
    marked = search["marked"]
    edge_from = search["edge_from"]
    arc_to = search["arc_to"]
    dist_to = search["dist_to"]
    heap = search["pq"]

    mp.put(dist_to, source, 0)
    pq.insert(heap, 0, source)

    while not pq.is_empty(heap):
        v = pq.remove(heap)
        if mp.contains(marked, v):
            continue  # entrada vieja: v ya quedó en el árbol con un arco mejor
        mp.put(marked, v, True)

        arcs = G.edges_vertex(my_graph, v)
        for i in range(lt.size(arcs)):
            arc = lt.get_element(arcs, i)
            w = edge.to(arc)
            if mp.contains(marked, w) or not allow(w):
                continue
            weight = weight_of(arc)
            best = mp.get(dist_to, w)
            if best is None or weight < best:
                mp.put(dist_to, w, weight)
                mp.put(edge_from, w, v)
                mp.put(arc_to, w, arc)
                pq.insert(heap, weight, w)
    return search


def vertices_mst(search):
    """
    Retorna una lista (array_list) con las llaves de los vértices del árbol.

    :rtype: array_list
    """
    return mp.key_set(search["marked"])


def edge_from_of(key_v, search):
    """
    Retorna el vértice desde el cual se conectó ``key_v`` al árbol
    (None para el vértice inicial).
    """
    return mp.get(search["edge_from"], key_v)


def arc_of(key_v, search):
    """
    Retorna el arco con el que se conectó ``key_v`` al árbol
    (None para el vértice inicial).
    """
    return mp.get(search["arc_to"], key_v)


def weight_to(key_v, search):
    """
    Retorna el peso del arco que conecta ``key_v`` al árbol.
    """
    return mp.get(search["dist_to"], key_v)