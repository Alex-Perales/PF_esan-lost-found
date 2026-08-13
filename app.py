import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for, flash, jsonify, g, session
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'esan_lost_found_secret_key_2026'

# Configuración de base de datos y uploads
DATABASE = os.path.join(app.root_path, 'esan_lost_found.db')
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # Máximo 2MB

# Asegurar que la carpeta de subidas existe
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'):
            flash('Inicia sesión para continuar.', 'error')
            return redirect(url_for('login', next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    user_id = session.get('user_id')
    current_user = None
    saved_ids = []
    saved_count = 0
    my_count = 0
    liked_ids = []

    if user_id:
        db = get_db()
        cursor = db.cursor()

        cursor.execute('SELECT id, name, email FROM users WHERE id = ?', (user_id,))
        row = cursor.fetchone()
        if row:
            current_user = dict(row)

            cursor.execute('SELECT report_id FROM saved_reports WHERE user_id = ?', (user_id,))
            saved_ids = [r['report_id'] for r in cursor.fetchall()]
            saved_count = len(saved_ids)

            cursor.execute('SELECT COUNT(*) FROM reports WHERE user_id = ?', (user_id,))
            my_count = cursor.fetchone()[0]

            cursor.execute('SELECT report_id FROM report_likes WHERE user_id = ?', (user_id,))
            liked_ids = [r['report_id'] for r in cursor.fetchall()]
        else:
            # El usuario de la sesión ya no existe en la base de datos
            session.clear()

    return dict(
        current_user=current_user,
        saved_ids=saved_ids,
        saved_count=saved_count,
        my_count=my_count,
        liked_ids=liked_ids
    )


def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()

        # Tabla de usuarios
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Tabla de reportes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                author_name TEXT NOT NULL,
                item_name TEXT NOT NULL,
                status TEXT NOT NULL,
                category TEXT DEFAULT 'Varios',
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                date_reported TEXT NOT NULL,
                image_filename TEXT,
                likes_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Tabla de comentarios
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id INTEGER NOT NULL,
                author_name TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (report_id) REFERENCES reports (id) ON DELETE CASCADE
            )
        ''')

        # Tabla de reportes guardados (favoritos) por usuario
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS saved_reports (
                user_id INTEGER NOT NULL,
                report_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, report_id),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (report_id) REFERENCES reports (id) ON DELETE CASCADE
            )
        ''')

        # Tabla de "me interesa" (likes) por usuario
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS report_likes (
                user_id INTEGER NOT NULL,
                report_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, report_id),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (report_id) REFERENCES reports (id) ON DELETE CASCADE
            )
        ''')
        db.commit()

        # Migración: agregar user_id a bases de datos creadas antes de este cambio
        cursor.execute("PRAGMA table_info(reports)")
        report_columns = [col[1] for col in cursor.fetchall()]
        if 'user_id' not in report_columns:
            cursor.execute('ALTER TABLE reports ADD COLUMN user_id INTEGER REFERENCES users(id)')
            db.commit()

        # Sembrar datos iniciales si la tabla está vacía
        cursor.execute('SELECT COUNT(*) FROM reports')
        count = cursor.fetchone()[0]

        # Sembrar datos iniciales si hay menos de 12 reportes
        cursor.execute('SELECT COUNT(*) FROM reports')
        count = cursor.fetchone()[0]

        if count < 12:
            # Limpiar tablas para volver a sembrar los 12 reportes completos
            cursor.execute('DELETE FROM comments')
            cursor.execute('DELETE FROM reports')
            cursor.execute('DELETE FROM sqlite_sequence WHERE name IN ("reports", "comments")')
            db.commit()

            sample_reports = [
                (
                    "Valeria R.",
                    "Mochila negra Jansport",
                    "PERDIDO",
                    "Mochilas",
                    "Mochila negra de la marca Jansport con parche frontal. Tiene un llavero de peluche color marrón en el cierre.",
                    "Biblioteca, 2do piso",
                    "10 ago 2026, 10:30 a. m.",
                    "sample_mochila.jpg",
                    24
                ),
                (
                    "Carlos M.",
                    "Cargador de laptop Apple",
                    "ENCONTRADO",
                    "Electrónica",
                    "Cargador blanco de MacBook con cable Magsafe. Lo dejé en el escritorio del profesor del aula B-203.",
                    "Aula B-203, Pabellón B",
                    "10 ago 2026, 11:15 a. m.",
                    "sample_cargador.jpg",
                    18
                ),
                (
                    "Valeria R.",
                    "Carnet universitario ESAN",
                    "PERDIDO",
                    "Documentos",
                    "Carnet universitario ESAN a nombre de Valeria R. Se me cayó cerca de la caja de la cafetería central.",
                    "Cafetería Central",
                    "9 ago 2026, 12:00 p. m.",
                    "sample_carnet.jpg",
                    15
                ),
                (
                    "Juan P.",
                    "Tomatodo Hydro Flask negro",
                    "ENCONTRADO",
                    "Accesorios",
                    "Tomatodo de acero inoxidable Hydro Flask de 32oz color negro con un sticker de la universidad.",
                    "Frontis del Pabellón A",
                    "8 ago 2026, 11:45 a. m.",
                    "sample_tomatodo.jpg",
                    12
                ),
                (
                    "Mateo G.",
                    "Llaves con llavero rojo",
                    "PERDIDO",
                    "Llaves",
                    "Juego de 3 llaves metálicas con un llavero rojo de goma en forma de aro.",
                    "Estacionamiento de bicicletas",
                    "8 ago 2026, 09:10 a. m.",
                    "sample_llaves.jpg",
                    8
                ),
                (
                    "Frayder M.",
                    "Audífonos Apple AirPods Max",
                    "PERDIDO",
                    "Electrónica",
                    "Audífonos color blanco con estuche gris claro. Tienen un pequeño raspón en el auricular derecho.",
                    "Aula B-203, Pabellón B",
                    "7 ago 2026, 04:15 p. m.",
                    "sample_airpods.jpg",
                    31
                ),
                (
                    "Andrea C.",
                    "Lentes de medida Ray-Ban",
                    "PERDIDO",
                    "Accesorios",
                    "Lentes con marco negro Ray-Ban en su funda de cuero marrón. Olvidados en el escritorio del laboratorio.",
                    "Laboratorio de Cómputo 3, Pabellón C",
                    "11 ago 2026, 03:20 p. m.",
                    "sample_lentes.jpg",
                    14
                ),
                (
                    "Renzo T.",
                    "Cuaderno universitario ESAN",
                    "ENCONTRADO",
                    "Varios",
                    "Cuaderno anillado con logo ESAN y cartuchera azul con lapiceros. Dejados en la tercera fila del anfiteatro.",
                    "Anfiteatro del Pabellón A",
                    "11 ago 2026, 05:00 p. m.",
                    "sample_cuaderno.jpg",
                    9
                ),
                (
                    "Gabriel K.",
                    "Calculadora científica Casio",
                    "PERDIDO",
                    "Electrónica",
                    "Calculadora Casio ClassWiz negra con tapa. Tiene un sticker pequeño en la parte trasera con las iniciales G.K.",
                    "Aula B-102, Pabellón B",
                    "10 ago 2026, 02:45 p. m.",
                    "sample_calculadora.jpg",
                    21
                ),
                (
                    "Lucía M.",
                    "Polera con capucha gris ESAN",
                    "ENCONTRADO",
                    "Varios",
                    "Polera gris de algodón con el estampado ESAN en el pecho, talla M. Entregada al personal de seguridad.",
                    "Gimnasio / Cancha de Futsal",
                    "10 ago 2026, 06:30 p. m.",
                    "sample_polera.jpg",
                    11
                ),
                (
                    "Sebastian V.",
                    "Mouse inalámbrico Logitech",
                    "PERDIDO",
                    "Electrónica",
                    "Mouse ergónomico Logitech MX Master 3S color grafito. Olvidado mientras estudiaba en cubículos.",
                    "Biblioteca, 3er piso",
                    "9 ago 2026, 04:10 p. m.",
                    "sample_mouse.jpg",
                    16
                ),
                (
                    "Guardia Seguridad",
                    "Billetera de cuero marrón",
                    "ENCONTRADO",
                    "Documentos",
                    "Billetera de cuero marrón encontrada en las bancas del jardín. Guardada en la caseta de seguridad.",
                    "Caseta de Seguridad Puerta Principal",
                    "9 ago 2026, 08:15 a. m.",
                    "sample_billetera.jpg",
                    28
                )
            ]

            cursor.executemany('''
                INSERT INTO reports 
                (author_name, item_name, status, category, description, location, date_reported, image_filename, likes_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', sample_reports)
            db.commit()

            # Comentarios de ejemplo
            sample_comments = [
                (1, "Valeria R.", "Creo que la vi cerca del área de computadoras el viernes."),
                (1, "Andrés M.", "Yo también la vi, estaba sobre una mesa cerca del ventanal."),
                (1, "Sofía L.", "Revisa en la recepción de la biblioteca, suelen guardar ahí objetos dejados."),
                (2, "Diego P.", "¿Sigue disponible? Voy a ir a buscarlo ahora mismo."),
                (2, "Carlos M.", "Sí, lo dejé en el módulo de vigilancia del Pabellón B."),
                (3, "María F.", "¿Aún lo tienes? Soy la amiga de Valeria, le avisaré."),
                (3, "Diego M.", "Lo entregué en informes de la cafetería."),
                (4, "José L.", "Creo que es el mío, ¿dónde lo puedo recoger?"),
                (5, "Carlos P.", "Creo que son de mi compañero. Le avisaré inmediatamente."),
                (5, "María G.", "Gracias por avisar."),
                (6, "José L.", "¿Siguen disponibles? ¿Alguien los devolvió?"),
                (6, "Frayder M.", "Sí, aún los tengo perdidos. Por favor avísenme si los ven."),
                (7, "Andrea C.", "Agradeceré mucho si alguien los entrega a seguridad."),
                (8, "Rodrigo N.", "Excelente, le diré a mi amigo que los estaba buscando."),
                (9, "Gabriel K.", "Ofrezco recompensa a quien la encuentre."),
                (10, "Camila P.", "Gracias por subir el reporte."),
                (11, "Sebastian V.", "Si alguien lo vio avísenme por favor."),
                (12, "Guardia Seguridad", "Sigue en custodia en la caseta de la puerta 1.")
            ]

            cursor.executemany('''
                INSERT INTO comments (report_id, author_name, content)
                VALUES (?, ?, ?)
            ''', sample_comments)
            db.commit()



# RUTA 1: Landing / Inicio
@app.route('/')
def landing():
    return render_template('landing.html')


# RUTA: Crear cuenta
@app.route('/registro', methods=['GET', 'POST'])
def register():
    if session.get('user_id'):
        return redirect(url_for('index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email or not password:
            flash('Completa todos los campos.', 'error')
            return render_template('register.html', form_data=request.form)

        if len(password) < 6:
            flash('La contraseña debe tener al menos 6 caracteres.', 'error')
            return render_template('register.html', form_data=request.form)

        if password != confirm_password:
            flash('Las contraseñas no coinciden.', 'error')
            return render_template('register.html', form_data=request.form)

        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            flash('Ya existe una cuenta registrada con ese correo.', 'error')
            return render_template('register.html', form_data=request.form)

        cursor.execute(
            'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
            (name, email, generate_password_hash(password))
        )
        db.commit()

        session['user_id'] = cursor.lastrowid
        session['user_name'] = name

        flash(f'¡Bienvenido, {name}! Tu cuenta fue creada correctamente.', 'success')
        return redirect(url_for('index'))

    return render_template('register.html', form_data={})


# RUTA: Iniciar sesión
@app.route('/ingresar', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()

        if not user or not check_password_hash(user['password_hash'], password):
            flash('Correo o contraseña incorrectos.', 'error')
            return render_template('login.html', form_data=request.form)

        session['user_id'] = user['id']
        session['user_name'] = user['name']

        flash(f'¡Bienvenido de nuevo, {user["name"]}!', 'success')
        return redirect(request.args.get('next') or url_for('index'))

    return render_template('login.html', form_data={})


# RUTA: Cerrar sesión
@app.route('/salir', methods=['POST'])
def logout():
    session.clear()
    flash('Cerraste sesión correctamente.', 'info')
    return redirect(url_for('landing'))


# RUTA 1.5: Feed de Reportes
@app.route('/reportes')
def index():
    db = get_db()
    cursor = db.cursor()
    
    category = request.args.get('category', 'todas').strip()
    fecha = request.args.get('fecha', 'todas').strip()
    orden = request.args.get('orden', 'recientes').strip()
    search_query = request.args.get('q', '').strip()
    tab = request.args.get('tab', 'todos').lower()
    ver_resueltos = request.args.get('ver_resueltos', '0')

    # Construir consulta SQL para el feed
    sql = '''
        SELECT r.*, 
               (SELECT COUNT(*) FROM comments WHERE report_id = r.id) as comments_count
        FROM reports r
        WHERE 1=1
    '''
    params = []

    # Filtro por Categoría
    if category and category != 'todas':
        sql += ' AND r.category LIKE ?'
        params.append(f'%{category}%')

    # Filtro por Fecha
    if fecha == 'hoy':
        sql += ' AND (DATE(r.created_at) = DATE("now") OR r.date_reported LIKE "%12 ago%" OR r.date_reported LIKE "%hoy%")'
    elif fecha == 'semana':
        sql += ' AND (r.created_at >= DATE("now", "-7 days") OR r.date_reported LIKE "%ago 2026%")'
    elif fecha == 'mes':
        sql += ' AND (r.created_at >= DATE("now", "-30 days") OR r.date_reported LIKE "%ago 2026%")'

    # Filtro por estado (Pestañas)
    if tab == 'perdidos':
        sql += ' AND r.status = "PERDIDO"'
    elif tab == 'encontrados':
        sql += ' AND r.status = "ENCONTRADO"'
    
    # Mostrar/ocultar resueltos
    if ver_resueltos != '1':
        sql += ' AND r.status != "RESUELTO"'

    # Filtro por búsqueda
    if search_query:
        sql += ' AND (r.item_name LIKE ? OR r.description LIKE ? OR r.location LIKE ? OR r.author_name LIKE ? OR r.category LIKE ?)'
        q_param = f'%{search_query}%'
        params.extend([q_param, q_param, q_param, q_param, q_param])

    # Orden
    if orden == 'antiguos':
        sql += ' ORDER BY r.id ASC'
    else:
        sql += ' ORDER BY r.id DESC'

    cursor.execute(sql, params)
    reports_rows = cursor.fetchall()

    reports = []
    for row in reports_rows:
        report = dict(row)
        # Obtener los últimos 2 comentarios para cada reporte
        cursor.execute('''
            SELECT author_name, content, created_at 
            FROM comments 
            WHERE report_id = ? 
            ORDER BY id DESC 
            LIMIT 2
        ''', (report['id'],))
        recent_comments = [dict(c) for c in cursor.fetchall()]
        recent_comments.reverse()
        report['recent_comments'] = recent_comments
        reports.append(report)

    # Conteos para badges de tabs
    cursor.execute('SELECT COUNT(*) FROM reports WHERE status = "PERDIDO"')
    count_perdidos = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM reports WHERE status = "ENCONTRADO"')
    count_encontrados = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM reports WHERE status != "RESUELTO"')
    count_activos = cursor.fetchone()[0]

    return render_template(
        'index.html',
        reports=reports,
        current_tab=tab,
        current_category=category,
        current_fecha=fecha,
        current_orden=orden,
        search_query=search_query,
        ver_resueltos=ver_resueltos,
        count_perdidos=count_perdidos,
        count_encontrados=count_encontrados,
        count_activos=count_activos
    )


# RUTA 2: Detalle del Reporte
@app.route('/reporte/<int:report_id>')
def report_detail(report_id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute('''
        SELECT r.*, 
               (SELECT COUNT(*) FROM comments WHERE report_id = r.id) as comments_count
        FROM reports r 
        WHERE r.id = ?
    ''', (report_id,))
    report = cursor.fetchone()

    if not report:
        flash('El reporte especificado no existe.', 'error')
        return redirect(url_for('index'))

    report_dict = dict(report)

    # Obtener todos los comentarios
    cursor.execute('''
        SELECT * FROM comments 
        WHERE report_id = ? 
        ORDER BY created_at ASC
    ''', (report_id,))
    comments = [dict(c) for c in cursor.fetchall()]

    return render_template('detail.html', report=report_dict, comments=comments)


# RUTA 3: Agregar Comentario
@app.route('/reporte/<int:report_id>/comentar', methods=['POST'])
@login_required
def add_comment(report_id):
    author_name = session['user_name']
    content = request.form.get('content', '').strip()

    if not content:
        flash('Por favor escribe un comentario.', 'error')
        return redirect(request.referrer or url_for('report_detail', report_id=report_id))

    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id FROM reports WHERE id = ?', (report_id,))
    if not cursor.fetchone():
        flash('Reporte no encontrado.', 'error')
        return redirect(url_for('index'))

    cursor.execute('''
        INSERT INTO comments (report_id, author_name, content)
        VALUES (?, ?, ?)
    ''', (report_id, author_name, content))
    db.commit()

    flash('¡Comentario publicado con éxito!', 'success')
    return redirect(request.referrer or url_for('report_detail', report_id=report_id))


# RUTA 4: Dar "Me interesa" o quitarlo a un reporte
@app.route('/reporte/<int:report_id>/like', methods=['POST'])
def like_report(report_id):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json
    user_id = session.get('user_id')

    if not user_id:
        if is_ajax:
            return jsonify({'success': False, 'error': 'login_required'}), 401
        flash('Inicia sesión para reaccionar a un reporte.', 'error')
        return redirect(url_for('login', next=request.referrer or url_for('index')))

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        'SELECT 1 FROM report_likes WHERE user_id = ? AND report_id = ?',
        (user_id, report_id)
    )
    already_liked = cursor.fetchone() is not None

    if already_liked:
        cursor.execute(
            'DELETE FROM report_likes WHERE user_id = ? AND report_id = ?',
            (user_id, report_id)
        )
        cursor.execute('UPDATE reports SET likes_count = MAX(0, likes_count - 1) WHERE id = ?', (report_id,))
        is_liked = False
    else:
        cursor.execute(
            'INSERT INTO report_likes (user_id, report_id) VALUES (?, ?)',
            (user_id, report_id)
        )
        cursor.execute('UPDATE reports SET likes_count = likes_count + 1 WHERE id = ?', (report_id,))
        is_liked = True

    db.commit()

    cursor.execute('SELECT likes_count FROM reports WHERE id = ?', (report_id,))
    row = cursor.fetchone()
    new_likes = row[0] if row else 0

    if is_ajax:
        return jsonify({'success': True, 'likes': new_likes, 'liked': is_liked})

    return redirect(request.referrer or url_for('index'))


# RUTA 4.5: Guardar o Desguardar un reporte
@app.route('/reporte/<int:report_id>/guardar', methods=['POST'])
def toggle_save_report(report_id):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json
    user_id = session.get('user_id')

    if not user_id:
        if is_ajax:
            return jsonify({'success': False, 'error': 'login_required'}), 401
        flash('Inicia sesión para guardar reportes en tus favoritos.', 'error')
        return redirect(url_for('login', next=request.referrer or url_for('index')))

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        'SELECT 1 FROM saved_reports WHERE user_id = ? AND report_id = ?',
        (user_id, report_id)
    )
    already_saved = cursor.fetchone() is not None

    if already_saved:
        cursor.execute(
            'DELETE FROM saved_reports WHERE user_id = ? AND report_id = ?',
            (user_id, report_id)
        )
        is_saved = False
    else:
        cursor.execute(
            'INSERT INTO saved_reports (user_id, report_id) VALUES (?, ?)',
            (user_id, report_id)
        )
        is_saved = True
    db.commit()

    cursor.execute('SELECT COUNT(*) FROM saved_reports WHERE user_id = ?', (user_id,))
    count = cursor.fetchone()[0]

    if is_ajax:
        return jsonify({'success': True, 'saved': is_saved, 'count': count})

    return redirect(request.referrer or url_for('index'))


# RUTA 5: Publicar Nuevo Reporte (GET y POST)
@app.route('/nuevo', methods=['GET', 'POST'])
@login_required
def new_report():
    if request.method == 'POST':
        author_name = session['user_name']
        item_name = request.form.get('item_name', '').strip()
        status = request.form.get('status', 'PERDIDO').upper()
        category = request.form.get('category', 'Varios').strip()
        description = request.form.get('description', '').strip()
        location = request.form.get('location', '').strip()
        date_reported_input = request.form.get('date_reported', '').strip()

        if not item_name or not description or not location:
            flash('Por favor completa todos los campos obligatorios.', 'error')
            return render_template('new.html', form_data=request.form)

        # Formatear fecha actual si no viene dada
        if date_reported_input:
            try:
                # Intentar parsear fecha html (YYYY-MM-DD)
                dt = datetime.strptime(date_reported_input, '%Y-%m-%d')
                date_str = dt.strftime('%d %b %Y').lower()
            except ValueError:
                date_str = date_reported_input
        else:
            now = datetime.now()
            date_str = now.strftime('%d %b %Y, %I:%M %p').lower()

        # Procesar archivo de imagen opcional
        filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                sec_filename = secure_filename(file.filename)
                timestamp_prefix = datetime.now().strftime('%Y%m%d%H%M%S_')
                filename = timestamp_prefix + sec_filename
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
            INSERT INTO reports
            (user_id, author_name, item_name, status, category, description, location, date_reported, image_filename)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], author_name, item_name, status, category, description, location, date_str, filename))
        db.commit()

        new_id = cursor.lastrowid

        flash('¡Reporte publicado exitosamente!', 'success')
        return redirect(url_for('report_detail', report_id=new_id))

    # GET request
    today_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('new.html', today_date=today_date, form_data={})


# RUTA 6: Editar Reporte (GET y POST)
@app.route('/reporte/<int:report_id>/editar', methods=['GET', 'POST'])
@login_required
def edit_report(report_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM reports WHERE id = ?', (report_id,))
    report = cursor.fetchone()

    if not report:
        flash('El reporte no existe.', 'error')
        return redirect(url_for('index'))

    report_dict = dict(report)

    if report_dict['user_id'] != session['user_id']:
        flash('Solo el autor original puede editar este reporte.', 'error')
        return redirect(url_for('report_detail', report_id=report_id))

    if request.method == 'POST':
        item_name = request.form.get('item_name', '').strip()
        status = request.form.get('status', 'PERDIDO').upper()
        category = request.form.get('category', 'Varios').strip()
        description = request.form.get('description', '').strip()
        location = request.form.get('location', '').strip()

        if not item_name or not description or not location:
            flash('Por favor completa los campos obligatorios.', 'error')
            return render_template('edit.html', report=report_dict)

        # Manejar imagen si se sube una nueva
        filename = report_dict['image_filename']
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                sec_filename = secure_filename(file.filename)
                timestamp_prefix = datetime.now().strftime('%Y%m%d%H%M%S_')
                filename = timestamp_prefix + sec_filename
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        cursor.execute('''
            UPDATE reports
            SET item_name = ?, status = ?, category = ?, description = ?, location = ?, image_filename = ?
            WHERE id = ?
        ''', (item_name, status, category, description, location, filename, report_id))
        db.commit()

        flash('Reporte actualizado correctamente.', 'success')
        return redirect(url_for('report_detail', report_id=report_id))

    return render_template('edit.html', report=report_dict)


# RUTA 7: Marcar Reporte como Resuelto
@app.route('/reporte/<int:report_id>/resuelto', methods=['POST'])
@login_required
def resolve_report(report_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT user_id FROM reports WHERE id = ?', (report_id,))
    row = cursor.fetchone()

    if not row:
        flash('Reporte no encontrado.', 'error')
        return redirect(url_for('index'))

    if row['user_id'] != session['user_id']:
        flash('Solo el autor original puede marcar este reporte como resuelto.', 'error')
        return redirect(url_for('report_detail', report_id=report_id))

    cursor.execute('UPDATE reports SET status = "RESUELTO" WHERE id = ?', (report_id,))
    db.commit()

    flash('¡El reporte ha sido marcado como RESUELTO!', 'success')
    return redirect(url_for('report_detail', report_id=report_id))


# RUTA 8: Eliminar Reporte
@app.route('/reporte/<int:report_id>/eliminar', methods=['POST'])
@login_required
def delete_report(report_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT user_id FROM reports WHERE id = ?', (report_id,))
    row = cursor.fetchone()

    if not row:
        flash('Reporte no encontrado.', 'error')
        return redirect(url_for('index'))

    if row['user_id'] != session['user_id']:
        flash('Solo el autor original puede eliminar este reporte.', 'error')
        return redirect(url_for('report_detail', report_id=report_id))

    cursor.execute('DELETE FROM comments WHERE report_id = ?', (report_id,))
    cursor.execute('DELETE FROM saved_reports WHERE report_id = ?', (report_id,))
    cursor.execute('DELETE FROM reports WHERE id = ?', (report_id,))
    db.commit()

    flash('El reporte ha sido eliminado permanentemente.', 'info')
    return redirect(url_for('index'))


# RUTA 9: Mis Reportes
@app.route('/mis-reportes')
@login_required
def my_reports():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT r.*,
               (SELECT COUNT(*) FROM comments WHERE report_id = r.id) as comments_count
        FROM reports r
        WHERE r.user_id = ?
        ORDER BY r.id DESC
    ''', (session['user_id'],))
    reports_rows = cursor.fetchall()
    reports = []
    for row in reports_rows:
        report = dict(row)
        cursor.execute('''
            SELECT author_name, content, created_at
            FROM comments
            WHERE report_id = ?
            ORDER BY id DESC
            LIMIT 2
        ''', (report['id'],))
        recent_comments = [dict(c) for c in cursor.fetchall()]
        recent_comments.reverse()
        report['recent_comments'] = recent_comments
        reports.append(report)

    return render_template(
        'index.html',
        reports=reports,
        current_tab='mis_reportes',
        search_query='',
        ver_resueltos='1',
        count_perdidos=0,
        count_encontrados=0,
        count_activos=len(reports)
    )


# RUTA 10: Guardados
@app.route('/guardados')
@login_required
def saved_reports():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT r.*,
               (SELECT COUNT(*) FROM comments WHERE report_id = r.id) as comments_count
        FROM reports r
        JOIN saved_reports sr ON sr.report_id = r.id
        WHERE sr.user_id = ?
        ORDER BY sr.created_at DESC
    ''', (session['user_id'],))
    reports_rows = cursor.fetchall()
    reports = []
    for row in reports_rows:
        report = dict(row)
        cursor.execute('''
            SELECT author_name, content, created_at
            FROM comments
            WHERE report_id = ?
            ORDER BY id DESC
            LIMIT 2
        ''', (report['id'],))
        recent_comments = [dict(c) for c in cursor.fetchall()]
        recent_comments.reverse()
        report['recent_comments'] = recent_comments
        reports.append(report)

    return render_template(
        'index.html',
        reports=reports,
        current_tab='guardados',
        search_query='',
        ver_resueltos='1',
        count_perdidos=0,
        count_encontrados=0,
        count_activos=len(reports)
    )


# Inicialización al arrancar
init_db()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3000, debug=True)
