from Conexion import DRIVER 
import uuid      
import datetime  

# --- FUNCIÓN AUXILIAR ---
def nodo_a_dict(nodo):
    """
    Neo4j devuelve objetos 'Node'. Esta función los convierte 
    a diccionarios de Python simples {} para que la interfaz los entienda.
    """
    if not nodo: return None
    datos = dict(nodo) 
    # Truco: La GUI espera '_id', pero Neo4j usa 'id'. Aquí lo mapeamos.
    datos['_id'] = datos.get('id') 
    return datos

class GestorEntidad:
    """Clase PADRE. Contiene las funciones CRUD básicas que sirven para 
    Usuarios, Categorías y Tags por igual (para no repetir código)."""
    
    def __init__(self, label, clave_nombre="name"):
        if DRIVER is None:
            raise ConnectionError("No hay conexión a Neo4j.")
        self.driver = DRIVER
        self.label = label # Etiqueta del nodo en Neo4j (ej: "User", "Category")
        self.clave_nombre = clave_nombre # El campo principal (ej: "email" o "name")
        self.mapa_nombre_a_id = {} # Un diccionario caché para búsquedas rápidas en memoria

    def cargar_mapa(self):
        """Descarga todos los nodos de este tipo y guarda {Nombre: ID} en memoria."""
        self.mapa_nombre_a_id.clear()
        # Query Cypher: Busca todos los nodos con la etiqueta self.label
        query = f"MATCH (n:{self.label}) RETURN n.id AS id, n.{self.clave_nombre} AS clave"
        try:
            with self.driver.session() as session:
                resultados = session.run(query)
                for record in resultados:
                    if record["clave"]:
                        self.mapa_nombre_a_id[record["clave"]] = record["id"]
            print(f"Cargados {len(self.mapa_nombre_a_id)} elementos de {self.label}.")
        except Exception as e:
            print(f"Error cargando mapa {self.label}: {e}")

    # Funciones de ayuda para los menús desplegables
    def obtener_todos_los_nombres(self):
        return list(self.mapa_nombre_a_id.keys())
    
    def obtener_id_por_nombre(self, nombre):
        return self.mapa_nombre_a_id.get(nombre)

    # --- CRUD Genérico (Create, Read, Update, Delete) ---

    def obtener_todos(self):
        # Query: Traeme todos los nodos de este tipo
        query = f"MATCH (n:{self.label}) RETURN n"
        lista = []
        with self.driver.session() as session:
            result = session.run(query)
            for record in result:
                lista.append(nodo_a_dict(record["n"])) # Convertimos a diccionario
        return lista

    def crear_uno(self, datos):
        # 1. Generamos ID manual 
        nuevo_id = str(uuid.uuid4())
        datos['id'] = nuevo_id
        
        # 2. Construimos la query dinámicamente según los datos que lleguen
        props = ", ".join([f"{k}: ${k}" for k in datos.keys()])
        # Query: CREATE (n:User {email: $email, ...})
        query = f"CREATE (n:{self.label} {{{props}}}) RETURN n.id"
        
        try:
            with self.driver.session() as session:
                session.run(query, **datos) # Ejecutamos enviando los datos como parámetros
                self.cargar_mapa() # Actualizamos el caché
                return nuevo_id
        except Exception as e:
            print(f"Error creando en {self.label}: {e}")
            return None

    def actualizar_uno(self, id_objeto, nuevos_datos):
        # Query: Busca por ID y actualiza propiedades (SET n += ...)
        query = f"MATCH (n:{self.label} {{id: $id}}) SET n += $props RETURN count(n) as total"
        try:
            with self.driver.session() as session:
                result = session.run(query, id=id_objeto, props=nuevos_datos)
                record = result.single()
                self.cargar_mapa()
                return record["total"] if record else 0
        except Exception as e:
            print(f"Error actualizando: {e}")
            return 0

    def eliminar_uno(self, id_objeto):
        # DETACH DELETE es vital en grafos: Borra el nodo Y sus relaciones.
        # Si no usas DETACH, Neo4j daría error si el nodo tiene flechas conectadas.
        query = f"MATCH (n:{self.label} {{id: $id}}) DETACH DELETE n"
        try:
            with self.driver.session() as session:
                session.run(query, id=id_objeto)
                self.cargar_mapa()
                return 1 
        except Exception as e:
            print(f"Error eliminando: {e}")
            return 0

# --- GESTORES ESPECÍFICOS (Heredan de GestorEntidad) ---

class GestorUsuario(GestorEntidad):
    def __init__(self):
        super().__init__("User", clave_nombre="email") # Configura para manejar Nodos :User
        
    def autenticar(self, email, password):
        # Busca un usuario que coincida EXACTAMENTE con email y contraseña
        query = "MATCH (u:User {email: $email, password: $password}) RETURN u"
        with self.driver.session() as session:
            result = session.run(query, email=email, password=password)
            record = result.single()
            if record:
                return nodo_a_dict(record["u"]) # Retorna el usuario si existe
            return None # Retorna None si falló el login

class GestorCategoria(GestorEntidad):
    def __init__(self):
        super().__init__("Category", clave_nombre="name")

class GestorEtiqueta(GestorEntidad):
    def __init__(self):
        super().__init__("Tag", clave_nombre="name")

# --- GESTOR DE ARTÍCULOS (RECETAS) ---
# Este es especial, no hereda de GestorEntidad porque maneja RELACIONES complejas.
class GestorArticulo:
    def __init__(self):
        self.driver = DRIVER
        
    def obtener_coleccion(self):
        return self # Hack de compatibilidad

    # 1. Obtener TODOS los artículos (Feed General)
    def aggregate(self):
        # Query: Busca artículos y Opcionalmente sus relaciones (Autor, Categoría, Tags)
        # collect(DISTINCT c) agrupa todas las categorías de una receta en una lista
        query = """
        MATCH (a:Article)
        OPTIONAL MATCH (u:User)-[:WROTE]->(a)
        OPTIONAL MATCH (a)-[:BELONGS_TO]->(c:Category)
        OPTIONAL MATCH (a)-[:TAGGED_WITH]->(t:Tag)
        RETURN a, u, collect(DISTINCT c) as categories, collect(DISTINCT t) as tags
        ORDER BY a.date DESC
        """
        return self._procesar_resultados(query)

    # 2. Obtener SOLO artículos de un usuario (Mi Perfil)
    def obtener_por_autor(self, id_usuario):
        # Query: Similar a la anterior, pero empieza filtrando por el usuario específico (u:User {id: $uid})
        query = """
        MATCH (u:User {id: $uid})-[:WROTE]->(a:Article)
        OPTIONAL MATCH (a)-[:BELONGS_TO]->(c:Category)
        OPTIONAL MATCH (a)-[:TAGGED_WITH]->(t:Tag)
        RETURN a, u, collect(DISTINCT c) as categories, collect(DISTINCT t) as tags
        ORDER BY a.date DESC
        """
        return self._procesar_resultados(query, uid=id_usuario)

    def _procesar_resultados(self, query, **kwargs):
        """Función interna para limpiar y ordenar los datos que vienen de Neo4j."""
        lista_articulos = []
        try:
            with self.driver.session() as session:
                result = session.run(query, **kwargs)
                for record in result:
                    # Convertimos nodos a diccionarios
                    art_dict = nodo_a_dict(record["a"])
                    user_dict = nodo_a_dict(record["u"])
                    
                    # Armamos una estructura bonita para la interfaz
                    art_dict["author_details"] = user_dict if user_dict else {"name": "Desconocido", "email": "N/A"}
                    art_dict["category_details"] = [nodo_a_dict(c) for c in record["categories"]]
                    art_dict["tag_details"] = [nodo_a_dict(t) for t in record["tags"]]
                    
                    # Extraemos solo los IDs para cuando queramos editar (saber qué checkbox marcar)
                    art_dict["categories"] = [c["id"] for c in art_dict["category_details"]]
                    art_dict["tags"] = [t["id"] for t in art_dict["tag_details"]]
                    
                    if user_dict:
                        art_dict["user_id"] = user_dict["_id"]

                    lista_articulos.append(art_dict)
        except Exception as e:
            print(f"Error consultando artículos: {e}")
        return lista_articulos

    # 3. Crear Artículo con Relaciones
    def crear_articulo_grafo(self, titulo, texto, id_usuario, ids_categorias, ids_tags):
        nuevo_id = str(uuid.uuid4())
        fecha = datetime.datetime.now().isoformat()
        
        # Query Compleja:
        # 1. Encuentra al Usuario.
        # 2. Crea el Artículo.
        # 3. Crea la relación [:WROTE] (Escribió).
        # 4. Usa UNWIND (bucle) para crear relaciones [:BELONGS_TO] con cada categoría seleccionada.
        # 5. Usa UNWIND para crear relaciones [:TAGGED_WITH] con cada tag.
        query = """
        MATCH (u:User {id: $uid})
        CREATE (a:Article {id: $aid, title: $title, text: $text, date: $date})
        CREATE (u)-[:WROTE]->(a)
        WITH a
        UNWIND $cat_ids as cid
        MATCH (c:Category {id: cid})
        CREATE (a)-[:BELONGS_TO]->(c)
        WITH a
        UNWIND $tag_ids as tid
        MATCH (t:Tag {id: tid})
        CREATE (a)-[:TAGGED_WITH]->(t)
        """
        with self.driver.session() as session:
            session.run(query, uid=id_usuario, aid=nuevo_id, title=titulo, text=texto, date=fecha, 
                        cat_ids=ids_categorias, tag_ids=ids_tags)
            return nuevo_id

    # 4. Actualizar Artículo
    def actualizar_articulo_grafo(self, id_articulo, titulo, texto, id_usuario, ids_categorias, ids_tags):
        # Query de Actualización:
        # Actualiza título y texto.
        # BORRA las relaciones viejas de categorías y tags.
        # CREA las nuevas relaciones según lo que el usuario seleccionó.
        # (Nota: No borramos al autor, porque el autor no cambia).
        query = """
        MATCH (a:Article {id: $aid})
        SET a.title = $title, a.text = $text, a.last_modified = $date
        
        // 1. Borrar relaciones viejas
        WITH a
        OPTIONAL MATCH (a)-[r1:BELONGS_TO]->() DELETE r1
        WITH a
        OPTIONAL MATCH (a)-[r2:TAGGED_WITH]->() DELETE r2
        
        // 2. Crear nuevas relaciones de Categoría y Tag
        WITH a
        UNWIND $cat_ids as cid
        MATCH (c:Category {id: cid})
        CREATE (a)-[:BELONGS_TO]->(c)
        WITH a
        UNWIND $tag_ids as tid
        MATCH (t:Tag {id: tid})
        CREATE (a)-[:TAGGED_WITH]->(t)
        """
        with self.driver.session() as session:
            session.run(query, aid=id_articulo, title=titulo, text=texto, date=datetime.datetime.now().isoformat(),
                        cat_ids=ids_categorias, tag_ids=ids_tags)

    def eliminar_uno(self, id_articulo):
        # Borra el artículo y todo lo que esté conectado a él
        query = "MATCH (a:Article {id: $id}) DETACH DELETE a"
        with self.driver.session() as session:
            session.run(query, id=id_articulo)
            return 1 

    def buscar_por_id(self, id_articulo):
        # Busca un solo artículo y sus detalles para mostrar en el formulario de edición
        query = """
        MATCH (a:Article {id: $id})
        OPTIONAL MATCH (a)-[:BELONGS_TO]->(c:Category)
        OPTIONAL MATCH (a)-[:TAGGED_WITH]->(t:Tag)
        OPTIONAL MATCH (u:User)-[:WROTE]->(a)
        RETURN a, u, collect(c) as cats, collect(t) as tags
        """
        with self.driver.session() as session:
            res = session.run(query, id=id_articulo).single()
            if res:
                art = nodo_a_dict(res['a'])
                art['category_details'] = [nodo_a_dict(c) for c in res['cats']]
                art['tag_details'] = [nodo_a_dict(t) for t in res['tags']]
                art['categories'] = [n['id'] for n in res['cats']]
                art['tags'] = [n['id'] for n in res['tags']]
                if res['u']: 
                    art['user_id'] = res['u']['id']
                    art['author_details'] = nodo_a_dict(res['u'])
                return art
        return None

# --- GESTOR DE COMENTARIOS ---
class GestorComentario(GestorEntidad):
    def __init__(self):
        super().__init__("Comment", clave_nombre="text")

    def crear_comentario(self, id_articulo, id_usuario, texto):
        # Crea nodo Comentario y dos relaciones:
        # (Usuario)-[:WROTE]->(Comentario)
        # (Comentario)-[:ABOUT]->(Articulo)
        nuevo_id = str(uuid.uuid4())
        fecha = datetime.datetime.now().isoformat()
        query = """
        MATCH (a:Article {id: $aid}), (u:User {id: $uid})
        CREATE (c:Comment {id: $cid, text: $text, date: $date})
        CREATE (u)-[:WROTE]->(c)
        CREATE (c)-[:ABOUT]->(a)
        """
        try:
            with self.driver.session() as session:
                session.run(query, aid=id_articulo, uid=id_usuario, cid=nuevo_id, text=texto, date=fecha)
                return nuevo_id
        except Exception as e:
            print(f"Error comentario: {e}")
            return None

    def obtener_comentarios_por_articulo(self, id_articulo):
        # Busca comentarios relacionados al artículo via [:ABOUT]
        query = """
        MATCH (c:Comment)-[:ABOUT]->(a:Article {id: $aid})
        MATCH (u:User)-[:WROTE]->(c)
        RETURN c, u
        ORDER BY c.date DESC
        """
        comentarios = []
        with self.driver.session() as session:
            for record in session.run(query, aid=id_articulo):
                c_dict = nodo_a_dict(record['c'])
                c_dict['author_details'] = nodo_a_dict(record['u'])
                comentarios.append(c_dict)
        return comentarios

# --- INSTANCIAS GLOBALES (Para importar en otros archivos) ---
# Al crear estas variables aquí, aseguramos que Login y Menu usen los mismos gestores
gestor_usuarios = GestorUsuario()
gestor_categorias = GestorCategoria()
gestor_etiquetas = GestorEtiqueta()
gestor_articulos = GestorArticulo()
gestor_comentarios = GestorComentario()