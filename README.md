# ESAN Perdidos y Encontrados 🌲

**ESAN Perdidos y Encontrados** es una aplicación web comunitaria para alumnos, docentes y personal administrativo de la **Universidad ESAN**. Permite reportar, buscar y comentar sobre objetos perdidos o encontrados en las instalaciones del campus de manera rápida, transparente e intuitiva.

---

## 🎨 Identidad Visual

- **Paleta de Colores Institucional ESAN:** Rojo Cardenal (`#C8102E` y `#8B0000`) y Blanco.
- **Logotipo:** Tipografía ESAN acompañada por el ícono representativo del árbol de pino ESAN.
- **Badges de Estado:**
  - 🔴 **PERDIDO:** Fondo rojo claro con texto rojo oscuro.
  - 🟢 **ENCONTRADO:** Fondo verde esmeralda con texto verde oscuro.
  - ⚪ **RESUELTO:** Fondo gris con texto plomo.
- **Diseño Responsive:** Optimizado para pantallas de teléfonos móviles (375px+), tabletas y computadoras de escritorio.

---

## 📁 Estructura del Proyecto

```text
esan-lost-found/
├── app.py                  # Aplicación principal Flask (rutas, base de datos SQLite y lógica)
├── esan_lost_found.db      # Base de datos SQLite (se genera automáticamente)
├── requirements.txt        # Dependencias de Python (Flask, Pillow, Werkzeug)
├── README.md               # Documentación e instrucciones
├── static/
│   ├── style.css           # Estilos CSS con diseño ESAN responsive
│   └── uploads/            # Carpeta para almacenar fotografías subidas por usuarios
└── templates/
    ├── base.html           # Plantilla base (header, navbar, footer, alertas, scripts)
    ├── index.html          # Feed principal (búsqueda, pestañas, tarjetas, 2 comentarios visibles)
    ├── detail.html         # Vista detallada, todos los comentarios, formulario y acciones de autor
    ├── new.html            # Formulario para publicar nuevo reporte
    └── edit.html           # Formulario para editar reporte existente
```

---

## ⚡ Ejecución Local

### Prerrequisitos
- Python 3.8 o superior instalado en tu equipo.

### Pasos
1. Clonar o descargar este repositorio.
2. Navegar a la carpeta raíz del proyecto en la terminal.
3. Crear e iniciar un entorno virtual (opcional pero recomendado):
   ```bash
   python -m venv venv
   source venv/bin/activate   # En Linux/macOS
   # o bien:
   venv\Scripts\activate      # En Windows
   ```
4. Instalar dependencias necesarias:
   ```bash
   pip install -r requirements.txt
   ```
5. Ejecutar la aplicación:
   ```bash
   python app.py
   ```
6. Abrir en el navegador web la dirección:
   ```text
   http://localhost:3000   (o http://127.0.0.1:3000)
   ```

---

## 🚀 Despliegue en PythonAnywhere

Sigue estos pasos para publicar la aplicación de manera gratuita en [PythonAnywhere](https://www.pythonanywhere.com/):

1. **Crear una cuenta:**
   Registrarse en PythonAnywhere.

2. **Subir los archivos:**
   - Abre una consola Bash en PythonAnywhere y clona tu repositorio GitHub o sube el archivo ZIP desde la pestaña **Files**.

3. **Crear Entorno Virtual e Instalar Dependencias:**
   En la consola Bash de PythonAnywhere:
   ```bash
   mkvirtualenv --python=/usr/bin/python3.10 esan-env
   pip install -r requirements.txt
   ```

4. **Configurar la Web App:**
   - Ve a la pestaña **Web** en PythonAnywhere.
   - Haz clic en **Add a new web app**.
   - Selecciona **Manual configuration** (no elijas el template de Flask predeterminado).
   - Selecciona la versión de **Python 3.10**.

5. **Configurar el entorno virtual y la ruta del proyecto:**
   - En **Virtualenv**, establece la ruta de tu entorno creado: `/home/tuusuario/.virtualenvs/esan-env`.
   - En **Source code**, coloca la ruta absoluta a tu carpeta: `/home/tuusuario/esan-lost-found`.

6. **Editar el archivo WSGI:**
   En la sección **Code** de la pestaña Web, haz clic en el enlace del archivo `WSGI configuration file` (ej: `/var/www/tuusuario_pythonanywhere_com_wsgi.py`) y reemplaza todo su contenido por:

   ```python
   import sys
   import os

   # Ruta completa al proyecto
   project_home = '/home/tuusuario/esan-lost-found'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   from app import app as application
   ```

7. **Reiniciar la aplicación:**
   Haz clic en el botón verde **Reload tuusuario.pythonanywhere.com** en la parte superior de la página Web. ¡Listo! Tu aplicación estará en línea.

---

## 💡 Funcionalidades Principales

- **Publicación:** Crear reportes de objetos perdidos o encontrados adjuntando fotos opcionales.
- **Búsqueda e Interacción:** Filtrar por tipo (Perdidos / Encontrados / Todos), buscar texto libre y dar "Me interesa" a los reportes.
- **Comentarios:** Responder a publicaciones aportando pistas sobre el paradero del objeto.
- **Visualización de últimos 2 comentarios:** Vista rápida de respuestas recientes directamente en las tarjetas del feed.
- **Acciones de Autor:** Editar, eliminar o marcar como "RESUELTO" confirmando el nombre de autor original.
