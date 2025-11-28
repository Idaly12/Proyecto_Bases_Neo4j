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
        self.raiz.after(0, lambda: self.raiz.state('zoomed'))
        self.raiz.resizable(True, True) 
        self.conn_db = ConexionNeo4j(raiz=self.raiz) 
        gestor_usuarios.cargar_mapa()
        self.es_registro = False
        
        ctk.set_appearance_mode("dark") 
        ctk.set_default_color_theme("blue") 
        
        self.frame_principal = ctk.CTkFrame(master=self.raiz, corner_radius=10)
        self.frame_principal.pack(pady=20, padx=40, fill="both", expand=True)

        self.label_titulo = ctk.CTkLabel(master=self.frame_principal, text="Iniciar Sesión", font=("Arial", 22, "bold"))
        self.label_titulo.pack(pady=20)

        ctk.CTkLabel(master=self.frame_principal, text="Correo Electrónico:").pack(padx=10, anchor="w")
        self.entrada_email = ctk.CTkEntry(master=self.frame_principal, placeholder_text="ejemplo@correo.com", width=300)
        self.entrada_email.pack(pady=5, padx=10)

        ctk.CTkLabel(master=self.frame_principal, text="Contraseña:").pack(padx=10, anchor="w")
        self.entrada_contrasena = ctk.CTkEntry(master=self.frame_principal, placeholder_text="********", show="*", width=300)
        self.entrada_contrasena.pack(pady=5, padx=10)
        
        self.label_nombre = ctk.CTkLabel(master=self.frame_principal, text="Nombre de Usuario:")
        self.entrada_nombre = ctk.CTkEntry(master=self.frame_principal, placeholder_text="Tu Nombre", width=300)
        
        self.boton_accion = ctk.CTkButton(master=self.frame_principal, text="Entrar", command=self.ejecutar_accion, fg_color="#3B82F6")
        self.boton_accion.pack(pady=20, padx=10)

        self.boton_cambio_modo = ctk.CTkButton(master=self.frame_principal, text="¿No tienes cuenta? Regístrate", command=self.alternar_modo, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.boton_cambio_modo.pack(pady=10, padx=10)

    def alternar_modo(self):
        self.es_registro = not self.es_registro
        if self.es_registro:
            self.label_titulo.configure(text="Crear Cuenta")
            self.boton_accion.configure(text="Registrarse", fg_color="green")
            self.boton_cambio_modo.configure(text="¿Ya tienes cuenta? Inicia Sesión")
            self.label_nombre.pack(pady=(5,0), padx=10, anchor="w", before=self.boton_accion)
            self.entrada_nombre.pack(pady=5, padx=10, before=self.boton_accion)
        else:
            self.label_titulo.configure(text="Iniciar Sesión")
            self.boton_accion.configure(text="Entrar", fg_color="#3B82F6")
            self.boton_cambio_modo.configure(text="¿No tienes cuenta? Regístrate")
            self.label_nombre.pack_forget()
            self.entrada_nombre.pack_forget()

    def ejecutar_accion(self):
        if self.es_registro: self.intentar_registro()
        else: self.intentar_login()

    def intentar_registro(self):
        email = self.entrada_email.get()
        password = self.entrada_contrasena.get()
        nombre = self.entrada_nombre.get()
        if not email or not password or not nombre:
            messagebox.showwarning("Error", "Llena todos los campos.")
            return
        gestor_usuarios.cargar_mapa()
        if gestor_usuarios.obtener_id_por_nombre(email):
            messagebox.showerror("Error", "Correo ya registrado.")
            return
        if gestor_usuarios.crear_uno({"email": email, "password": password, "name": nombre}):
            messagebox.showinfo("Éxito", "Cuenta creada.")
            self.alternar_modo()
        else: messagebox.showerror("Error", "Fallo al crear.")

    def intentar_login(self):
        email = self.entrada_email.get()
        password = self.entrada_contrasena.get()
        usuario = gestor_usuarios.autenticar(email, password)
        if usuario:
            # CAMBIO IMPORTANTE: Pasamos ID y Nombre al siguiente script
            self.lanzar_aplicacion_principal(usuario['_id'], usuario['name'])
        else:
            messagebox.showerror("Error", "Credenciales incorrectas.")

    def lanzar_aplicacion_principal(self, user_id, user_name):
        self.raiz.destroy() 
        try:
            ruta_menu = os.path.join(os.path.dirname(__file__), "Menu.py")
            # Enviamos ID y Nombre como argumentos
            subprocess.Popen([sys.executable, ruta_menu, str(user_id), str(user_name)])
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")

if __name__ == "__main__":
    raiz_login = ctk.CTk()
    app = AppLogin(raiz_login) 
    raiz_login.mainloop()
    