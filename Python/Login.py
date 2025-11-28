import customtkinter as ctk 
from tkinter import messagebox 
import subprocess 
import sys 
import os 
from Conexion import ConexionNeo4j 
from Logica import gestor_usuarios 

class AppLogin:
    def __init__(self, raiz):
        self.raiz = raiz 
        self.raiz.title("Acceso - Blog Recetas") 
        self.raiz.geometry("400x450")
        
        # Truco para que la ventana se maximice (zoomed) apenas inicie
        self.raiz.after(0, lambda: self.raiz.state('zoomed'))
        self.raiz.resizable(True, True) 
        
        # Inicializamos conexión. Si falla aquí, la app se cierra.
        self.conn_db = ConexionNeo4j(raiz=self.raiz) 
        gestor_usuarios.cargar_mapa() # Precarga usuarios para verificar duplicados rápido
        self.es_registro = False # Bandera para saber si estamos logueando o registrando
        
        # Configuración visual (Tema oscuro)
        ctk.set_appearance_mode("dark") 
        ctk.set_default_color_theme("blue") 
        
        # Frame contenedor central
        self.frame_principal = ctk.CTkFrame(master=self.raiz, corner_radius=10)
        self.frame_principal.pack(pady=20, padx=40, fill="both", expand=True)

        # Widgets (Etiquetas y Entradas de texto)
        self.label_titulo = ctk.CTkLabel(master=self.frame_principal, text="Iniciar Sesión", font=("Arial", 22, "bold"))
        self.label_titulo.pack(pady=20)

        ctk.CTkLabel(master=self.frame_principal, text="Correo Electrónico:").pack(padx=10, anchor="w")
        self.entrada_email = ctk.CTkEntry(master=self.frame_principal, placeholder_text="ejemplo@correo.com", width=300)
        self.entrada_email.pack(pady=5, padx=10)

        ctk.CTkLabel(master=self.frame_principal, text="Contraseña:").pack(padx=10, anchor="w")
        self.entrada_contrasena = ctk.CTkEntry(master=self.frame_principal, placeholder_text="********", show="*", width=300)
        self.entrada_contrasena.pack(pady=5, padx=10)
        
        # Campo nombre (oculto por defecto, solo para registro)
        self.label_nombre = ctk.CTkLabel(master=self.frame_principal, text="Nombre de Usuario:")
        self.entrada_nombre = ctk.CTkEntry(master=self.frame_principal, placeholder_text="Tu Nombre", width=300)
        
        # Botón principal (Entrar o Registrarse)
        self.boton_accion = ctk.CTkButton(master=self.frame_principal, text="Entrar", command=self.ejecutar_accion, fg_color="#3B82F6")
        self.boton_accion.pack(pady=20, padx=10)

        # Botón para cambiar entre Login y Registro
        self.boton_cambio_modo = ctk.CTkButton(master=self.frame_principal, text="¿No tienes cuenta? Regístrate", command=self.alternar_modo, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.boton_cambio_modo.pack(pady=10, padx=10)

    def alternar_modo(self):
        """Cambia la interfaz visualmente entre Login y Registro."""
        self.es_registro = not self.es_registro
        if self.es_registro:
            # Configuración MODO REGISTRO
            self.label_titulo.configure(text="Crear Cuenta")
            self.boton_accion.configure(text="Registrarse", fg_color="green")
            self.boton_cambio_modo.configure(text="¿Ya tienes cuenta? Inicia Sesión")
            # Mostramos el campo nombre
            self.label_nombre.pack(pady=(5,0), padx=10, anchor="w", before=self.boton_accion)
            self.entrada_nombre.pack(pady=5, padx=10, before=self.boton_accion)
        else:
            # Configuración MODO LOGIN
            self.label_titulo.configure(text="Iniciar Sesión")
            self.boton_accion.configure(text="Entrar", fg_color="#3B82F6")
            self.boton_cambio_modo.configure(text="¿No tienes cuenta? Regístrate")
            # Ocultamos el campo nombre
            self.label_nombre.pack_forget()
            self.entrada_nombre.pack_forget()

    def ejecutar_accion(self):
        # Decide qué función lógica llamar
        if self.es_registro: self.intentar_registro()
        else: self.intentar_login()

    def intentar_registro(self):
        email = self.entrada_email.get()
        password = self.entrada_contrasena.get()
        nombre = self.entrada_nombre.get()
        
        # Validaciones básicas
        if not email or not password or not nombre:
            messagebox.showwarning("Error", "Llena todos los campos.")
            return
        
        # Validación en Neo4j: ¿Existe el email?
        gestor_usuarios.cargar_mapa()
        if gestor_usuarios.obtener_id_por_nombre(email):
            messagebox.showerror("Error", "Correo ya registrado.")
            return
        
        # Creación en Neo4j
        if gestor_usuarios.crear_uno({"email": email, "password": password, "name": nombre}):
            messagebox.showinfo("Éxito", "Cuenta creada.")
            self.alternar_modo() # Volver al login
        else: messagebox.showerror("Error", "Fallo al crear.")

    def intentar_login(self):
        email = self.entrada_email.get()
        password = self.entrada_contrasena.get()
        # Consulta a Neo4j si las credenciales coinciden
        usuario = gestor_usuarios.autenticar(email, password)
        if usuario:
            # CAMBIO IMPORTANTE: Si es correcto, lanzamos el menú pasando ID y Nombre
            self.lanzar_aplicacion_principal(usuario['_id'], usuario['name'])
        else:
            messagebox.showerror("Error", "Credenciales incorrectas.")

    def lanzar_aplicacion_principal(self, user_id, user_name):
        self.raiz.destroy() # Cerramos ventana de login
        try:
            # Buscamos la ruta de Menu.py
            ruta_menu = os.path.join(os.path.dirname(__file__), "Menu.py")
            # Ejecutamos Menu.py como un proceso nuevo, enviando ID y Nombre como argumentos (sys.argv)
            subprocess.Popen([sys.executable, ruta_menu, str(user_id), str(user_name)])
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")

if __name__ == "__main__":
    raiz_login = ctk.CTk()
    app = AppLogin(raiz_login) 
    raiz_login.mainloop()