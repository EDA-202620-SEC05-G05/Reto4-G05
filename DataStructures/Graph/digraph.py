from DataStructures.Map import map_linear_probing as mp
from DataStructures.List import array_list as lt
from DataStructures.Graph import vertex as vtx
from DataStructures.Graph import edge as edg


def new_graph(order):
    """
    Crea un grafo dirigido vacío.

    El grafo tiene los siguientes atributos:

    - **vertices**: Mapa (map_linear_probing) con los vértices. Llave: llave del vértice.
    - **num_edges**: Número de arcos del grafo. Se inicializa en 0.

    :param order: Número esperado de vértices del grafo
    :type order: int

    :returns: Grafo recién creado
    :rtype: digraph
    """
    graph = {
        "vertices": mp.new_map(order, 0.5),
        "num_edges": 0,
    }
    return graph


def insert_vertex(my_graph, key_u, info_u):
    """
    Inserta un vértice con llave ``key_u`` e información ``info_u`` en el grafo.
    Si el vértice ya existe, se reemplaza.

    :returns: Grafo con el vértice insertado
    :rtype: digraph
    """
    new_vertex = vtx.new_vertex(key_u, info_u)
    my_graph["vertices"] = mp.put(my_graph["vertices"], key_u, new_vertex)
    return my_graph


def contains_vertex(my_graph, key_u):
    """
    Indica si el vértice con llave ``key_u`` existe en el grafo.

    :returns: True si el vértice existe, False en caso contrario
    :rtype: bool
    """
    return mp.contains(my_graph["vertices"], key_u)


def add_edge(my_graph, key_u, key_v, weight=1.0):
    """
    Agrega un arco dirigido de ``key_u`` hacia ``key_v`` con peso ``weight``.
    Si el arco ya existe, solo se actualiza su peso (el número de arcos no cambia).
    Para conservar varios arcos entre el mismo par de vértices use
    :func:`add_parallel_edge`.

    :raises Exception: Si alguno de los dos vértices no existe en el grafo

    :returns: Grafo con el arco agregado
    :rtype: digraph
    """
    vertex_u = mp.get(my_graph["vertices"], key_u)
    if vertex_u is None:
        raise Exception("El vertice u no existe")
    if not contains_vertex(my_graph, key_v):
        raise Exception("El vertice v no existe")

    existing = vtx.get_edge(vertex_u, key_v)
    if existing is None:
        my_graph["num_edges"] += 1
        vtx.add_adjacent(vertex_u, key_v, weight)
    else:
        # Solo se actualiza el peso (conserva los arcos paralelos si los hay)
        edg.set_weight(existing, weight)
    return my_graph


def add_parallel_edge(my_graph, key_u, key_v, weight=1.0):
    """
    Agrega un arco dirigido de ``key_u`` hacia ``key_v`` con peso ``weight``
    SIN reemplazar los arcos que ya existan entre esos dos vértices (arcos
    paralelos, por ejemplo dos segmentos viales distintos entre las mismas
    intersecciones). Siempre suma 1 al número de arcos del grafo.

    :raises Exception: Si alguno de los dos vértices no existe en el grafo

    :returns: Grafo con el arco agregado
    :rtype: digraph
    """
    vertex_u = mp.get(my_graph["vertices"], key_u)
    if vertex_u is None:
        raise Exception("El vertice u no existe")
    if not contains_vertex(my_graph, key_v):
        raise Exception("El vertice v no existe")

    vtx.add_parallel_adjacent(vertex_u, key_v, weight)
    my_graph["num_edges"] += 1
    return my_graph


def order(my_graph):
    """
    Retorna el orden del grafo (número de vértices).

    :rtype: int
    """
    return mp.size(my_graph["vertices"])


def size(my_graph):
    """
    Retorna el tamaño del grafo (número de arcos, contando los paralelos).

    :rtype: int
    """
    return my_graph["num_edges"]


# ---------------------------------------------------------------------------
# Semana 1 - Casa
# ---------------------------------------------------------------------------

def get_vertex(my_graph, key_u):
    """
    Retorna el vértice con llave ``key_u``.

    :raises Exception: Si el vértice no existe

    :rtype: vertex
    """
    vertex = mp.get(my_graph["vertices"], key_u)
    if vertex is None:
        raise Exception("El vertice no existe")
    return vertex


def degree(my_graph, key_u):
    """
    Retorna el grado del vértice ``key_u`` (número de vecinos distintos a los
    que llegan arcos que salen de él).

    :raises Exception: Si el vértice no existe

    :rtype: int
    """
    return vtx.degree(get_vertex(my_graph, key_u))


def adjacents(my_graph, key_u):
    """
    Retorna una lista (array_list) con las llaves de los vértices adyacentes
    a ``key_u`` (sin repetir, aunque haya arcos paralelos).

    :raises Exception: Si el vértice no existe

    :rtype: array_list
    """
    vertex = get_vertex(my_graph, key_u)
    return mp.key_set(vtx.get_adjacents(vertex))


def vertices(my_graph):
    """
    Retorna una lista (array_list) con las llaves de todos los vértices del grafo.

    :rtype: array_list
    """
    return mp.key_set(my_graph["vertices"])


def edges_vertex(my_graph, key_u):
    """
    Retorna una lista (array_list) con TODOS los arcos que salen del vértice
    ``key_u``, incluidos los arcos paralelos.

    :raises Exception: Si el vértice no existe

    :rtype: array_list
    """
    vertex = get_vertex(my_graph, key_u)
    heads = mp.value_set(vtx.get_adjacents(vertex))
    arcs = lt.new_list()
    for i in range(lt.size(heads)):
        arc = lt.get_element(heads, i)
        while arc is not None:
            lt.add_last(arcs, arc)
            arc = edg.parallel(arc)
    return arcs


def update_vertex_info(my_graph, key_u, new_info_u):
    """
    Actualiza la información del vértice ``key_u`` con ``new_info_u``.

    :raises Exception: Si el vértice no existe

    :returns: Grafo con el vértice actualizado
    :rtype: digraph
    """
    vertex = get_vertex(my_graph, key_u)
    vtx.set_value(vertex, new_info_u)
    return my_graph


def get_vertex_information(my_graph, key_u):
    """
    Retorna la información (value) del vértice ``key_u``.

    :raises Exception: Si el vértice no existe

    :rtype: any
    """
    return vtx.get_value(get_vertex(my_graph, key_u))