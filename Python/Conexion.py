from neo4j import GraphDatabase  
from tkinter import messagebox   
import sys

# --- Configuración de la Conexión Neo4j ---
# La dirección local de la base de datos (puerto estándar 7687)
URI = "bolt://localhost:7687"
# Usuario (neo4j) y contraseña (blogrecetas)
AUTH = ("neo4j", "blogrecetas") 

class ConexionNeo4j:
    """Gestiona la conexión al driver de Neo4j."""
    
    def __init__(self, raiz=None):
        self.driver = None
        try:
            # Intentamos crear el objeto driver con las credenciales
            self.driver = GraphDatabase.driver(URI, auth=AUTH)
            # Verificamos si realmente hay conexión (lanza error si falla)
            self.driver.verify_connectivity()
            print("¡Conexión a Neo4j exitosa!")
        except Exception as e:
            # Si algo falla (base detenida, clave mal), se captura el error
            error_msg = f"Error al conectar a Neo4j: {e}"
            print(error_msg)
            # Si tenemos ventana gráfica (raiz), mostramos alerta visual
            if raiz:
                messagebox.showerror("Error de Conexión", error_msg)
                raiz.quit() # Cerramos la app
            else:
                sys.exit(1) # Cerramos el script en consola

    def obtener_driver(self):
        # Retorna el objeto que permite ejecutar consultas Cypher
        return self.driver

    def cerrar(self):
        # Cerrar la conexión al salir
        if self.driver:
            self.driver.close()

# --- Instancia Global ---
# Esto se ejecuta al importar el archivo. Intenta conectar inmediatamente.
try:
    gestor_db = ConexionNeo4j()
    DRIVER = gestor_db.obtener_driver() # Variable global que usarán los otros archivos
except:
    DRIVER = None