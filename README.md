# ESANrecover 🌲

**ESANrecover** es una aplicación web comunitaria para alumnos, docentes y personal administrativo de la **Universidad ESAN**. Permite reportar, buscar y comentar sobre objetos perdidos o encontrados en las instalaciones del campus de manera rápida, transparente e intuitiva.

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

## 💡 Funcionalidades Principales

- **Cuentas de usuario reales:** registro e inicio de sesión con correo y contraseña (hasheada). Publicar reportes, comentar, dar "Me interesa" y guardar favoritos requiere haber iniciado sesión.
- **Dueño real por reporte:** solo la cuenta que publicó un reporte puede editarlo, marcarlo como "RESUELTO" o eliminarlo — verificado por usuario en la base de datos, no por un nombre escrito a mano.
- **Landing page (Inicio):** hero de bienvenida, sección "¿Cómo funciona?", categorías rápidas, "Misión y Visión" y una llamada a la acción hacia Reportes.
- **Feed de Reportes:** búsqueda de texto libre, filtros por categoría/fecha/orden, pestañas Todos/Perdido/Encontrado, y layout tipo *masonry* en 2 columnas en pantallas anchas (las tarjetas se reacomodan solas al abrir/cerrar comentarios).
- **Publicación de reportes:** objetos perdidos o encontrados con foto opcional, categoría, ubicación y descripción.
- **Comentarios y "Me interesa":** por cuenta real; los "me interesa" quedan registrados por usuario (no un contador global sin control).
- **Mis reportes / Guardados:** cada cuenta ve únicamente sus propias publicaciones y sus propios favoritos.
- **Mensajes flash:** notificaciones flotantes que se autocierran, sin empujar el contenido de la página.

---

## 📁 Estructura del Proyecto

```text
PF_VibeCoding_ESANrecover/
├── app.py                  # Aplicación Flask: rutas, autenticación, base de datos SQLite y lógica
├── esanrecover.db          # Base de datos SQLite (se genera y siembra sola al arrancar)
├── requirements.txt        # Dependencias de Python (Flask, Werkzeug)
├── README.md               # Documentación e instrucciones
├── static/
│   ├── style.css           # Estilos CSS con diseño ESAN responsive
│   ├── hero-bg.jpg          # Imagen de fondo del hero de Inicio
│   ├── step-*.jpg           # Fotos de la sección "¿Cómo funciona?"
│   ├── mv-mision.avif / mv-vision.jpg  # Fotos de "Misión y Visión"
│   └── uploads/             # Fotografías subidas por los usuarios al publicar reportes
└── templates/
    ├── base.html            # Plantilla base (header, menú lateral, footer, alertas, scripts)
    ├── landing.html         # Landing page de Inicio
    ├── index.html           # Feed de Reportes (búsqueda, filtros, tarjetas)
    ├── detail.html          # Vista detallada de un reporte, comentarios y acciones de autor
    ├── new.html             # Formulario para publicar nuevo reporte
    ├── edit.html            # Formulario para editar un reporte propio
    ├── login.html           # Iniciar sesión
    └── register.html        # Crear cuenta
```

### Tablas de la base de datos
`users`, `reports`, `comments`, `saved_reports` (favoritos por usuario) y `report_likes` ("me interesa" por usuario). Se crean y migran automáticamente al arrancar la app — no requiere ningún paso manual.

---

## ⚡ Ejecución Local

### Prerrequisitos
- Python 3.10 o superior instalado en tu equipo (probado también con 3.13).

### Pasos
1. Clonar este repositorio:
   ```bash
   git clone https://github.com/Alex-Perales/PF_VibeCoding_ESANrecover.git
   cd PF_VibeCoding_ESANrecover
   ```
2. Crear e iniciar un entorno virtual (opcional pero recomendado):
   ```bash
   python -m venv venv
   source venv/bin/activate   # En Linux/macOS
   # o bien:
   venv\Scripts\activate      # En Windows
   ```
3. Instalar dependencias necesarias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecutar la aplicación:
   ```bash
   python app.py
   ```
5. Abrir en el navegador web:
   ```text
   http://localhost:3000   (o http://127.0.0.1:3000)
   ```
6. Crear una cuenta desde **Crear cuenta** en el menú lateral para poder publicar reportes, comentar y guardar favoritos.

---

## 🚀 Despliegue en PythonAnywhere

Sigue estos pasos para publicar la aplicación de manera gratuita en [PythonAnywhere](https://www.pythonanywhere.com/). Reemplaza `tuusuario` por tu usuario real de PythonAnywhere en **todas** las rutas.

1. **Crear una cuenta** en PythonAnywhere (plan gratuito "Beginner").

2. **Clonar el repositorio:**
   Abre una consola **Bash** desde el Dashboard y ejecuta:
   ```bash
   git clone https://github.com/Alex-Perales/PF_VibeCoding_ESANrecover.git
   ```

3. **Crear el entorno virtual e instalar dependencias:**
   ```bash
   mkvirtualenv --python=/usr/bin/python3.10 esanrecover-env
   pip install -r PF_VibeCoding_ESANrecover/requirements.txt
   ```
   (Puedes usar `/usr/bin/python3.13` si esa versión está disponible en tu cuenta; ambas funcionan.)

4. **Crear la Web App:**
   - Ve a la pestaña **Web** → **Add a new web app**.
   - Elige **Manual configuration** (no la plantilla de Flask predeterminada).
   - Selecciona la misma versión de Python que usaste en el paso 3.

5. **Configurar la ruta del proyecto y el virtualenv:**
   En la página de configuración de la Web App, haz clic sobre cada valor para editarlo:
   - **Source code:** `/home/tuusuario/PF_VibeCoding_ESANrecover`
   - **Virtualenv:** `/home/tuusuario/.virtualenvs/esanrecover-env`

   > ⚠️ Es fácil dejar el texto literal "tuusuario" sin reemplazar — si ves "This directory does not exist" o "No virtualenv detected", revisa que hayas puesto tu usuario real ahí.

6. **Editar el archivo WSGI:**
   En la sección **Code**, abre el **WSGI configuration file** y reemplaza todo su contenido por:
   ```python
   import sys

   project_home = '/home/tuusuario/PF_VibeCoding_ESANrecover'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   from app import app as application
   ```

7. **(Opcional) Servir archivos estáticos directo:**
   En la sección **Static files**, agrega:
   - URL: `/static/`
   - Directory: `/home/tuusuario/PF_VibeCoding_ESANrecover/static/`

8. **Recargar:**
   Presiona el botón verde **Reload** arriba de la página Web.

9. **Probar:** abre `https://tuusuario.pythonanywhere.com`.

### Actualizar la app después de hacer cambios
```bash
cd PF_VibeCoding_ESANrecover
git pull
```
y luego el botón **Reload** en la pestaña Web.

---

## 🔒 Notas de seguridad

Este proyecto es de práctica/aprendizaje. Antes de usarlo con datos reales sensibles, considera:
- Mover `app.secret_key` (en `app.py`) a una variable de entorno en vez de dejarlo escrito en el código.
- Agregar protección CSRF a los formularios.
- Poner `debug=False` explícitamente si alguna vez se ejecuta `app.run()` en un entorno expuesto a internet (bajo WSGI de PythonAnywhere esto no aplica, ya que esa línea no se ejecuta).
