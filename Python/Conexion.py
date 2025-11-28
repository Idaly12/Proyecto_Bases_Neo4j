from neo4j import GraphDatabase
from tkinter import messagebox
import sys

# --- Configuración de la Conexión Neo4j ---
URI = "bolt://localhost:7687"
AUTH = ("neo4j", "blogrecetas") # <--- CAMBIA ESTO POR TU PASS DE NEO4J

class ConexionNeo4j:
    """Gestiona la conexión al driver de Neo4j."""
    
    def __init__(self, raiz=None):
        self.driver = None
        try:
            self.driver = GraphDatabase.driver(URI, auth=AUTH)
            self.driver.verify_connectivity()
            print("¡Conexión a Neo4j exitosa!")
        except Exception as e:
            error_msg = f"Error al conectar a Neo4j: {e}"
            print(error_msg)
            if raiz:
                messagebox.showerror("Error de Conexión", error_msg)
                raiz.quit()
            else:
                sys.exit(1)

    def obtener_driver(self):
        return self.driver

    def cerrar(self):
        if self.driver:
            self.driver.close()

# --- Instancia Global ---
try:
    gestor_db = ConexionNeo4j()
    DRIVER = gestor_db.obtener_driver()
except:
    DRIVER = None