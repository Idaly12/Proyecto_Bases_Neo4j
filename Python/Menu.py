import customtkinter as ctk 
from tkinter import messagebox 
import sys 

from Conexion import ConexionNeo4j, DRIVER 
from Logica import (
    gestor_usuarios, 
    gestor_categorias, 
    gestor_etiquetas, 
    gestor_articulos, 
    gestor_comentarios 
)

class AppMenuPrincipal:
    
    def __init__(self, raiz, id_usuario, nombre_usuario):
        self.raiz = raiz
        # Guardamos quién inició sesión para usarlo al crear posts
        self.id_usuario_sesion = id_usuario
        self.nombre_usuario_sesion = nombre_usuario
        
        self.raiz.title(f"Blog de Recetas - Sesión de: {nombre_usuario}")
        self.raiz.geometry("1366x768")
        # Forzar maximizado
        self.raiz.after(0, lambda: self.raiz.state('zoomed'))
        
        if DRIVER is None:
            messagebox.showerror("Error", "Sin conexión a Neo4j.")
            self.raiz.quit()
            return
            
        # Cargar datos auxiliares (Categorías, Tags)
        gestor_usuarios.cargar_mapa()
        gestor_categorias.cargar_mapa()
        gestor_etiquetas.cargar_mapa()

        # Layout: Grid de 2 columnas (Sidebar a la izquierda, Contenido a la derecha)
        self.raiz.grid_columnconfigure(1, weight=1) 
        self.raiz.grid_rowconfigure(0, weight=1) 

        # --- SIDEBAR (Menú Lateral) ---
        self.frame_sidebar = ctk.CTkFrame(self.raiz, width=200, corner_radius=0)
        self.frame_sidebar.grid(row=0, column=0, sticky="nsew")
        self.frame_sidebar.grid_rowconfigure(6, weight=1) 

        ctk.CTkLabel(self.frame_sidebar, text="Menú", font=("Arial", 20, "bold")).pack(pady=20)
        
        # Botones de Navegación
        self.btn_feed = ctk.CTkButton(self.frame_sidebar, text="Explorar Recetas", command=lambda: self.cambiar_vista("feed"))
        self.btn_feed.pack(pady=10, padx=20, fill="x")

        # Botón para ver SOLO mis recetas
        self.btn_perfil = ctk.CTkButton(self.frame_sidebar, text="Mi Perfil (Mis Posts)", command=lambda: self.cambiar_vista("perfil"), fg_color="#E38217")
        self.btn_perfil.pack(pady=10, padx=20, fill="x")
        
        # Botones Admin
        self.btn_cat = ctk.CTkButton(self.frame_sidebar, text="Categorías", command=lambda: self.cambiar_vista("categories"))
        self.btn_cat.pack(pady=10, padx=20, fill="x")
        self.btn_tags = ctk.CTkButton(self.frame_sidebar, text="Tags", command=lambda: self.cambiar_vista("tags"))
        self.btn_tags.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkButton(self.frame_sidebar, text="Salir", command=self.raiz.quit, fg_color="red").pack(side="bottom", pady=20, padx=20, fill="x")

        # --- AREA PRINCIPAL (Donde cambia el contenido) ---
        self.frame_contenido = ctk.CTkFrame(self.raiz, corner_radius=0)
        self.frame_contenido.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.frame_contenido.grid_columnconfigure(0, weight=1)
        self.frame_contenido.grid_rowconfigure(0, weight=1)
        
        self.frames = {}
        self.vista_actual = "feed" 
        
        # Iniciar mostrando el Feed
        self.cambiar_vista("feed")

    def cambiar_vista(self, nombre_vista):
        """Limpia el área principal y carga la vista solicitada."""
        # Limpiar contenido anterior
        for widget in self.frame_contenido.winfo_children():
            widget.destroy()

        self.vista_actual = nombre_vista
        
        if nombre_vista == "feed":
            self.crear_vista_articulos(modo="todos") # Todos los posts
        elif nombre_vista == "perfil":
            self.crear_vista_articulos(modo="mio")   # Solo mis posts
        elif nombre_vista == "categories":
            self.crear_vista_generica("Categorías", gestor_categorias)
        elif nombre_vista == "tags":
            self.crear_vista_generica("Tags", gestor_etiquetas)

    # --- VISTA DE ARTÍCULOS (Feed y Perfil) ---
    def crear_vista_articulos(self, modo):
        titulo = "Explorar Recetas" if modo == "todos" else f"Mis Recetas de {self.nombre_usuario_sesion}"
        ctk.CTkLabel(self.frame_contenido, text=titulo, font=("Arial", 24, "bold")).pack(pady=10)
        
        # Barra superior (Buscador y botón nuevo)
        frame_top = ctk.CTkFrame(self.frame_contenido)
        frame_top.pack(fill="x", padx=10, pady=5)
        
        if modo == "todos":
            self.entry_busqueda = ctk.CTkEntry(frame_top, placeholder_text="Buscar receta...", width=300)
            self.entry_busqueda.pack(side="left", padx=5)
            ctk.CTkButton(frame_top, text="Buscar", command=lambda: self.cargar_lista_articulos(modo)).pack(side="left", padx=5)
        
        ctk.CTkButton(frame_top, text="+ Nueva Receta", command=self.abrir_crear_receta, fg_color="green").pack(side="right", padx=5)

        # Frame con Scroll para la lista de recetas
        self.scroll_recetas = ctk.CTkScrollableFrame(self.frame_contenido)
        self.scroll_recetas.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.cargar_lista_articulos(modo)

    def cargar_lista_articulos(self, modo):
        # Limpiar lista visual
        for widget in self.scroll_recetas.winfo_children():
            widget.destroy()
            
        # Obtener datos de Logica.py
        if modo == "mio":
            recetas = gestor_articulos.obtener_por_autor(self.id_usuario_sesion) # Filtro por autor
        else:
            recetas = gestor_articulos.aggregate() # Trae todo
            # Filtro simple en memoria para la búsqueda
            if hasattr(self, 'entry_busqueda'):
                q = self.entry_busqueda.get().lower()
                if q:
                    recetas = [r for r in recetas if q in r.get('title','').lower() or q in r.get('text','').lower()]

        if not recetas:
            ctk.CTkLabel(self.scroll_recetas, text="No hay recetas para mostrar.").pack(pady=20)
            return

        for r in recetas:
            self.crear_tarjeta_receta(r)

    def crear_tarjeta_receta(self, receta):
        # Renderiza una "tarjeta" visual por cada receta
        card = ctk.CTkFrame(self.scroll_recetas, fg_color=("gray85", "gray20"))
        card.pack(fill="x", pady=5, padx=5)
        
        titulo = receta.get("title", "Sin Título")
        autor = receta.get("author_details", {}).get("name", "Anonimo")
        fecha = str(receta.get("date", ""))[:10]
        
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(header, text=titulo, font=("Arial", 16, "bold")).pack(side="left")
        ctk.CTkLabel(header, text=f"por {autor} | {fecha}", text_color="gray").pack(side="right")
        
        # Determina si el usuario actual es dueño de la receta
        es_mio = (receta.get("user_id") == self.id_usuario_sesion)
        txt_btn = "Editar / Gestionar" if es_mio else "Leer y Comentar"
        color_btn = "orange" if es_mio else "#3B82F6"
        
        ctk.CTkButton(card, text=txt_btn, fg_color=color_btn, height=25,
                      command=lambda: self.abrir_detalle_receta(receta)).pack(pady=(0, 10), padx=10, fill="x")

    # --- DETALLE / CREACIÓN (Ventana Modal) ---
    
    def abrir_crear_receta(self):
        self.abrir_ventana_detalle(es_nuevo=True)

    def abrir_detalle_receta(self, receta):
        self.abrir_ventana_detalle(es_nuevo=False, receta=receta)

    def abrir_ventana_detalle(self, es_nuevo, receta=None):
        ventana = ctk.CTkToplevel(self.raiz)
        ventana.geometry("700x800")
        
        es_propietario = False
        if es_nuevo:
            ventana.title("Nueva Receta")
            es_propietario = True
        else:
            # Verifica propiedad para saber si habilitar edición
            es_propietario = (receta.get("user_id") == self.id_usuario_sesion)
            ventana.title(f"Receta: {receta.get('title')}")

        scroll = ctk.CTkScrollableFrame(ventana)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        # Campos de formulario
        ctk.CTkLabel(scroll, text="Título:", anchor="w").pack(fill="x")
        entry_titulo = ctk.CTkEntry(scroll)
        entry_titulo.pack(fill="x", pady=5)
        
        ctk.CTkLabel(scroll, text="Contenido:", anchor="w").pack(fill="x")
        txt_contenido = ctk.CTkTextbox(scroll, height=200)
        txt_contenido.pack(fill="x", pady=5)
        
        frame_cats = ctk.CTkFrame(scroll)
        frame_tags = ctk.CTkFrame(scroll)
        
        vars_cats = []
        vars_tags = []

        if es_propietario:
            # Si es dueño, muestra checkboxes para editar categorías/tags
            frame_cats.pack(fill="x", pady=5)
            ctk.CTkLabel(frame_cats, text="Categorías:").pack(anchor="w")
            vars_cats = self._crear_checkboxes(frame_cats, gestor_categorias)
            
            frame_tags.pack(fill="x", pady=5)
            ctk.CTkLabel(frame_tags, text="Etiquetas:").pack(anchor="w")
            vars_tags = self._crear_checkboxes(frame_tags, gestor_etiquetas)
        else:
            # Si NO es dueño, solo muestra el texto (Read-only)
            cats_str = ", ".join([c['name'] for c in receta.get('category_details', [])])
            tags_str = ", ".join([t['name'] for t in receta.get('tag_details', [])])
            ctk.CTkLabel(scroll, text=f"Categorías: {cats_str}", text_color="gray").pack(pady=5, anchor="w")
            ctk.CTkLabel(scroll, text=f"Tags: {tags_str}", text_color="gray").pack(pady=5, anchor="w")

        # Llenar datos si es edición
        if not es_nuevo and receta:
            entry_titulo.insert(0, receta.get("title", ""))
            txt_contenido.insert("1.0", receta.get("text", ""))
            if es_propietario:
                self._marcar_checks(vars_cats, receta.get("categories", []))
                self._marcar_checks(vars_tags, receta.get("tags", []))
            
            # Bloquear inputs si no es dueño
            if not es_propietario:
                entry_titulo.configure(state="disabled")
                txt_contenido.configure(state="disabled")

        # --- BOTONES DE ACCIÓN (Solo Propietario) ---
        if es_propietario:
            frame_btns = ctk.CTkFrame(scroll, fg_color="transparent")
            frame_btns.pack(fill="x", pady=20)
            
            btn_guardar = ctk.CTkButton(frame_btns, text="Guardar Receta", fg_color="green",
                                        command=lambda: self.guardar(ventana, receta, entry_titulo.get(), txt_contenido.get("1.0", "end-1c"), vars_cats, vars_tags))
            btn_guardar.pack(side="right", padx=5)
            
            if not es_nuevo:
                btn_borrar = ctk.CTkButton(frame_btns, text="Eliminar Receta", fg_color="red",
                                           command=lambda: self.eliminar(ventana, receta['_id']))
                btn_borrar.pack(side="left", padx=5)

        # --- SECCIÓN DE COMENTARIOS (Para todos) ---
        if not es_nuevo:
            ctk.CTkLabel(scroll, text="--- Comentarios ---", font=("Arial", 18, "bold")).pack(pady=(30, 10), anchor="w")
            
            frame_write = ctk.CTkFrame(scroll)
            frame_write.pack(fill="x", pady=5)
            entry_comentario = ctk.CTkEntry(frame_write, placeholder_text="Escribe un comentario...")
            entry_comentario.pack(side="left", fill="x", expand=True, padx=5)
            
            btn_comentar = ctk.CTkButton(frame_write, text="Enviar", width=80,
                                         command=lambda: self.publicar_comentario(receta['_id'], entry_comentario, box_comments))
            btn_comentar.pack(side="right", padx=5)
            
            box_comments = ctk.CTkTextbox(scroll, height=200, state="disabled")
            box_comments.pack(fill="x", pady=10)
            
            self.cargar_comentarios(receta['_id'], box_comments)

    # --- LÓGICA CRUD (Conecta con Logica.py) ---
    def guardar(self, ventana, receta_obj, titulo, texto, cats, tags):
        if not titulo or not texto: return
        
        # Filtra solo los IDs de los checkboxes marcados
        ids_c = [id_ for var, id_ in cats if var.get()]
        ids_t = [id_ for var, id_ in tags if var.get()]
        
        try:
            if receta_obj: # Si hay objeto, es Editar
                gestor_articulos.actualizar_articulo_grafo(receta_obj['_id'], titulo, texto, self.id_usuario_sesion, ids_c, ids_t)
                messagebox.showinfo("Éxito", "Receta actualizada.")
            else: # Si no, es Crear
                gestor_articulos.crear_articulo_grafo(titulo, texto, self.id_usuario_sesion, ids_c, ids_t)
                messagebox.showinfo("Éxito", "Receta publicada.")
            
            ventana.destroy()
            self.cargar_lista_articulos(self.vista_actual) # Recargar pantalla
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def eliminar(self, ventana, id_receta):
        if messagebox.askyesno("Eliminar", "¿Seguro que deseas borrar tu receta?"):
            gestor_articulos.eliminar_uno(id_receta)
            ventana.destroy()
            self.cargar_lista_articulos(self.vista_actual)

    # --- LÓGICA COMENTARIOS ---
    def cargar_comentarios(self, id_receta, box):
        comentarios = gestor_comentarios.obtener_comentarios_por_articulo(id_receta)
        box.configure(state="normal")
        box.delete("1.0", "end")
        txt = ""
        for c in comentarios:
            autor = c.get('author_details', {}).get('name', 'Usuario')
            fecha = str(c.get('date', ""))[:16].replace("T", " ")
            txt += f"[{autor}]: {c.get('text')}\nOf: {fecha}\n{'-'*40}\n"
        box.insert("1.0", txt if txt else "Sé el primero en comentar.")
        box.configure(state="disabled")

    def publicar_comentario(self, id_receta, entry, box):
        texto = entry.get()
        if not texto: return
        if gestor_comentarios.crear_comentario(id_receta, self.id_usuario_sesion, texto):
            entry.delete(0, "end")
            self.cargar_comentarios(id_receta, box)
        else:
            messagebox.showerror("Error", "No se pudo comentar")

    # --- UTILIDADES PARA GUI ---
    def _crear_checkboxes(self, parent, gestor):
        # Genera checkboxes dinámicamente según lo que haya en la base de datos
        vars_list = []
        nombres = gestor.obtener_todos_los_nombres()
        frame = ctk.CTkScrollableFrame(parent, height=80)
        frame.pack(fill="x")
        for n in nombres:
            v = ctk.IntVar()
            ctk.CTkCheckBox(frame, text=n, variable=v).pack(anchor="w")
            vars_list.append((v, gestor.obtener_id_por_nombre(n)))
        return vars_list

    def _marcar_checks(self, vars_list, ids_activos):
        # Marca los checkboxes que ya tenía la receta guardados
        for v, id_ in vars_list:
            if id_ in ids_activos: v.set(1)

    def crear_vista_generica(self, titulo, gestor):
        # Reutilizamos lógica simplificada para administrar categorías/tags
        ctk.CTkLabel(self.frame_contenido, text=f"Gestionar {titulo}", font=("Arial", 20)).pack(pady=10)
        frame_add = ctk.CTkFrame(self.frame_contenido)
        frame_add.pack(pady=10)
        entry = ctk.CTkEntry(frame_add, placeholder_text="Nuevo...")
        entry.pack(side="left", padx=5)
        ctk.CTkButton(frame_add, text="Agregar", command=lambda: [gestor.crear_uno({"name": entry.get()}), self.cambiar_vista(self.vista_actual)]).pack(side="left")
        
        box = ctk.CTkTextbox(self.frame_contenido, width=600)
        box.pack(pady=10)
        gestor.cargar_mapa()
        items = gestor.obtener_todos()
        txt = "\n".join([f"- {i.get('name')}" for i in items])
        box.insert("1.0", txt)

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    
    # IMPORTANTE: Aquí recuperamos los datos enviados por Login.py
    # sys.argv[0] es el nombre del script
    # sys.argv[1] será el ID del usuario
    # sys.argv[2] será el Nombre del usuario
    if len(sys.argv) > 2:
        user_id = sys.argv[1]
        user_name = sys.argv[2]
    else:
        # Modo debug si abres Menu.py directamente sin pasar por Login
        user_id = "dev_id" 
        user_name = "Developer"
        print("Advertencia: Ejecutando sin sesión real.")

    root = ctk.CTk()
    app = AppMenuPrincipal(root, user_id, user_name)
    root.mainloop()