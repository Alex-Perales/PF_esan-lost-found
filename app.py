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
app.secret_key = 'esanrecover_secret_key_2026'

# Configuración de base de datos y uploads
DATABASE = os.path.join(app.root_path, 'esanrecover.db')
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # Máximo 2MB

# Asegurar que la carpeta de subidas existe
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ==========================================================================
# TRADUCCIONES (ES / EN) — solo texto general de la app (menús, botones,
# formularios, mensajes). El contenido que escriben los usuarios (título,
# descripción y ubicación de un reporte, comentarios, nombres) nunca se
# traduce: se guarda y se muestra tal cual lo escribió cada persona.
# ==========================================================================
TRANSLATIONS = {
    'es': {
        'title.landing': 'ESANrecover - Inicio',
        'title.index': 'Reportes - ESANrecover',
        'title.login': 'Iniciar sesión - ESANrecover',
        'title.register': 'Crear cuenta - ESANrecover',
        'title.new_report': 'Publicar Nuevo Reporte - ESANrecover',
        'title.edit_report': 'Editar Reporte - ',

        'header.menu_aria': 'Menú principal',
        'header.menu_title': 'Abrir menú de navegación',
        'header.home_title': 'Ir al inicio - ESANrecover',
        'nav.home': 'Inicio',
        'nav.reports': 'Reportes',
        'drawer.close_aria': 'Cerrar menú',
        'drawer.nav_section': 'Navegación',
        'drawer.gestion_section': 'Gestión',
        'drawer.new_report': 'Publicar reporte',
        'drawer.my_reports': 'Mis reportes',
        'drawer.saved': 'Guardados',
        'drawer.lang_section': 'Idioma',
        'drawer.footer_login_sub': 'Ingresa a tu cuenta ESAN',

        'profile.title': 'Mi perfil',
        'profile.close_aria': 'Cerrar perfil',
        'profile.name_label': 'Nombre',
        'profile.email_label': 'Correo',
        'profile.theme_label': 'Tema',
        'theme.light': 'Claro',
        'theme.dark': 'Oscuro',
        'theme.system': 'Sistema',
        'profile.logout': 'Cerrar sesión',

        'auth.login': 'Iniciar sesión',
        'auth.register': 'Crear cuenta',
        'auth.back_to_reports': 'Volver a Reportes',
        'auth.login_subtitle': 'Ingresa con tu correo y contraseña para ver tus reportes y favoritos.',
        'auth.register_subtitle': 'Regístrate con tu nombre y correo para publicar reportes y guardar tus favoritos.',
        'auth.name_label': 'Nombre completo',
        'auth.name_placeholder': 'Ej. Valeria Rodríguez',
        'auth.email_label': 'Correo',
        'auth.email_placeholder': 'Ej. valeria.rodriguez@esan.edu.pe',
        'auth.password_label': 'Contraseña',
        'auth.password_placeholder': 'Tu contraseña',
        'auth.password_min_placeholder': 'Mínimo 6 caracteres',
        'auth.confirm_password_label': 'Confirmar contraseña',
        'auth.confirm_password_placeholder': 'Repite la contraseña',
        'auth.no_account': '¿No tienes cuenta?',
        'auth.create_one': 'Crea una',
        'auth.have_account': '¿Ya tienes cuenta?',
        'auth.login_link': 'Inicia sesión',
        'auth.login_to_comment': 'para comentar.',
        'auth.login_to_leave_comment': 'para dejar un comentario.',

        'footer.social_title': 'Nuestras redes sociales',
        'footer.contact_title': 'Comuníquense con nosotros',
        'footer.address_label': 'Dirección:',
        'footer.phone_label': 'Teléfono:',
        'footer.email_label': 'Correo:',
        'footer.about_title': 'Sobre la plataforma',
        'footer.brand_title': 'Universidad ESAN - ESANrecover, plataforma comunitaria de objetos perdidos y encontrados',
        'footer.brand_text': 'Servicio exclusivo para alumnos, profesores y personal administrativo del campus ESAN.',
        'alert.close_aria': 'Cerrar mensaje',

        'landing.hero_title': 'Encuentra lo que perdiste, ayuda a otros a encontrar lo suyo',
        'landing.hero_subtitle': 'La plataforma comunitaria de objetos perdidos y encontrados de la Universidad ESAN.',
        'landing.hero_btn_reports': 'Ver reportes',
        'landing.hero_btn_publish': 'Publicar reporte',
        'landing.how_title': '¿Cómo funciona?',
        'landing.step1_title': '1. Repórtalo',
        'landing.step1_text': 'Publica el objeto que perdiste o encontraste con una foto y su ubicación.',
        'landing.step2_title': '2. La comunidad lo busca',
        'landing.step2_text': 'Estudiantes y personal comentan con pistas para ayudar a encontrarlo.',
        'landing.step3_title': '3. Recupéralo',
        'landing.step3_text': 'Coordina la entrega y marca el reporte como resuelto.',
        'landing.categories_title': 'Categorías rápidas',
        'landing.categories_prev_aria': 'Ver categorías anteriores',
        'landing.categories_next_aria': 'Ver más categorías',
        'landing.mv_title': 'Misión y Visión',
        'landing.mission_title': 'Misión',
        'landing.mission_text': 'Conectar a la comunidad ESAN para que cada objeto perdido encuentre su camino de regreso, facilitando un canal rápido, transparente y confiable entre alumnos, docentes y personal administrativo.',
        'landing.vision_title': 'Visión',
        'landing.vision_text': 'Ser la plataforma de referencia del campus ESAN para la gestión de objetos perdidos y encontrados, construyendo una comunidad más colaboradora donde ningún reporte quede sin resolver.',
        'landing.cta_text': '¿Listo para encontrar lo que buscas?',
        'landing.cta_btn': 'Ir a Reportes',

        'cat.backpacks': 'Mochilas',
        'cat.electronics': 'Electrónica',
        'cat.documents': 'Documentos',
        'cat.keys': 'Llaves',
        'cat.accessories': 'Accesorios',
        'cat.misc': 'Varios / Otros',
        'cat.electronics_full': 'Electrónica / Cuerdas / Cargadores',
        'cat.backpacks_full': 'Mochilas / Bolsos / Maletines',
        'cat.documents_full': 'Documentos / Carnets / Billeteras',
        'cat.keys_full': 'Llaves / Llaveros',
        'cat.accessories_full': 'Accesorios / Tomatodos / Prendas',

        'filters.search_placeholder': 'Buscar por nombre, descripción o ubicación...',
        'filters.search_btn_title': 'Buscar',
        'filters.category_label': 'Categoría',
        'filters.category_all': 'Todas las categorías',
        'filters.date_label': 'Fecha',
        'filters.date_all': 'Todas las fechas',
        'filters.date_today': 'Hoy',
        'filters.date_week': 'Últimos 7 días',
        'filters.date_month': 'Este mes',
        'filters.order_label': 'Orden',
        'filters.order_recent': 'Más recientes',
        'filters.order_oldest': 'Más antiguos',

        'section.my_reports': 'Mis reportes',
        'section.saved_reports': 'Reportes guardados',
        'section.reports': 'Reportes',
        'tabs.all': 'Todos',
        'tabs.lost': 'Perdido',
        'tabs.found': 'Encontrado',
        'search.results_for': 'Resultados para:',
        'search.clear': 'Limpiar',

        'badge.lost': 'PERDIDO',
        'badge.found': 'ENCONTRADO',
        'badge.resolved': 'RESUELTO',
        'badge.lost_detail': '● OBJETO PERDIDO',
        'badge.found_detail': '● OBJETO ENCONTRADO',
        'badge.resolved_detail': '✓ RESUELTO',

        'card.saved_title': 'Guardado en tus favoritos (Guardados)',
        'card.save_title': 'Guardar en Guardados',
        'card.saved_label': 'Guardado',
        'card.save_label': 'Guardar',
        'card.unlike_title': "Quitar 'me interesa'",
        'card.like_title': 'Me interesa',
        'card.comments_toggle_title': 'Ver / Ocultar comentarios',
        'card.reply_btn': 'Responder',
        'card.desc_label': 'Descripción del reporte',
        'card.comments_current': 'Comentarios actuales',
        'card.no_comments': 'Aún no hay comentarios. ¡Sé el primero en responder!',
        'card.more_comments_prefix': 'Ver',
        'card.more_comments_suffix': 'comentarios más en la página de detalle →',
        'card.reply_section_title': 'Responder a este reporte',
        'card.reply_placeholder': 'Escribe tu respuesta o información sobre el objeto...',
        'card.view_full_report': 'Ver reporte completo →',
        'card.comment_btn': 'Comentar',

        'empty.saved_title': 'No tienes reportes guardados',
        'empty.my_reports_title': 'Aún no has publicado ningún reporte',
        'empty.default_title': 'No se encontraron objetos',
        'empty.saved_subtitle': 'Haz clic en el ícono de marcador (Guardar) en cualquier reporte para guardarlo aquí y tenerlo a la mano.',
        'empty.my_reports_subtitle': 'Cuando publiques un nuevo reporte sobre un objeto perdido o encontrado, aparecerá automáticamente aquí.',
        'empty.default_subtitle': 'No hay reportes que coincidan con la búsqueda o filtro seleccionado.',
        'empty.explore_btn': 'Explorar reportes en el Inicio',

        'nav.back_to_feed': 'Volver al feed principal',
        'detail.no_image': 'Este reporte no incluye imagen adjunta',
        'detail.save_title_saved': 'Guardado en Guardados',
        'detail.posted_by': 'Publicado por',
        'detail.location_label': 'Ubicación en campus',
        'detail.date_label': 'Fecha del reporte',
        'detail.description_title': 'Descripción detallada',
        'detail.your_report_title': 'Este es tu reporte',
        'detail.your_report_subtitle': 'Como autor, puedes editarlo, marcarlo como resuelto o eliminarlo.',
        'detail.edit_btn': 'Editar reporte',
        'detail.resolve_btn': 'Marcar como "Resuelto"',
        'detail.resolve_confirm': '¿Deseas marcar este objeto como RESUELTO?',
        'detail.delete_btn': 'Eliminar reporte',
        'detail.delete_confirm': '¿Estás seguro de que deseas ELIMINAR este reporte permanentemente?',
        'detail.comments_title': 'Comentarios de la comunidad',
        'detail.no_comments': 'Aún no hay comentarios en este reporte. ¡Sé el primero en responder o aportar información!',
        'detail.write_comment': 'Escribir un comentario',
        'detail.commenting_as': 'Comentando como',
        'detail.comment_field_label': 'Comentario',
        'detail.comment_placeholder': 'Escribe tu mensaje, información sobre el objeto o detalles de contacto...',

        'form.item_name_label': 'Nombre del Objeto',
        'form.item_name_placeholder': 'Ej. Mochila negra Jansport',
        'form.status_label': 'Estado del Objeto',
        'form.status_lost_option': 'PERDIDO (Busco este objeto)',
        'form.status_found_option': 'ENCONTRADO (Encontré este objeto)',
        'form.location_label': 'Ubicación en el Campus ESAN',
        'form.location_placeholder': 'Ej. Biblioteca 2do piso, Aula B-203, Cafetería...',
        'form.date_label': 'Fecha del suceso',
        'form.description_label': 'Descripción del Objeto',
        'form.description_placeholder': 'Describe las características principales: marca, color, detalles distintivos, llaveros, estado...',
        'form.photo_label': 'Fotografía del Objeto (Opcional)',
        'form.photo_formats': 'Formatos soportados: JPG, PNG, WEBP. Tamaño máximo: 2MB.',
        'form.publish_btn': 'Publicar Reporte',

        'new.title': 'Publicar Nuevo Reporte',
        'new.subtitle': 'Ayuda a la comunidad de la Universidad ESAN a encontrar u organizar objetos perdidos y encontrados en el campus.',
        'new.posting_as': 'Publicando como',

        'edit.back_to_detail': 'Volver al detalle del reporte',
        'edit.title': 'Editar Reporte',
        'edit.subtitle': 'Modifica la información de tu publicación.',
        'edit.photo_label': 'Actualizar Fotografía (Opcional)',
        'edit.current_image_label': 'Imagen actual registrada:',
        'edit.photo_replace_note': 'Si seleccionas una nueva imagen, reemplazará a la foto actual.',
        'edit.save_btn': 'Guardar Cambios',

        'flash.login_required': 'Inicia sesión para continuar.',
        'flash.fill_all_fields': 'Completa todos los campos.',
        'flash.password_min_length': 'La contraseña debe tener al menos 6 caracteres.',
        'flash.passwords_no_match': 'Las contraseñas no coinciden.',
        'flash.email_taken': 'Ya existe una cuenta registrada con ese correo.',
        'flash.welcome_new': '¡Bienvenido, {name}! Tu cuenta fue creada correctamente.',
        'flash.invalid_credentials': 'Correo o contraseña incorrectos.',
        'flash.welcome_back': '¡Bienvenido de nuevo, {name}!',
        'flash.logged_out': 'Cerraste sesión correctamente.',
        'flash.report_not_exist': 'El reporte especificado no existe.',
        'flash.write_comment': 'Por favor escribe un comentario.',
        'flash.report_not_found': 'Reporte no encontrado.',
        'flash.comment_posted': '¡Comentario publicado con éxito!',
        'flash.login_to_react': 'Inicia sesión para reaccionar a un reporte.',
        'flash.login_to_save': 'Inicia sesión para guardar reportes en tus favoritos.',
        'flash.fill_required_fields': 'Por favor completa todos los campos obligatorios.',
        'flash.report_published': '¡Reporte publicado exitosamente!',
        'flash.report_does_not_exist': 'El reporte no existe.',
        'flash.only_author_edit': 'Solo el autor original puede editar este reporte.',
        'flash.fill_required': 'Por favor completa los campos obligatorios.',
        'flash.report_updated': 'Reporte actualizado correctamente.',
        'flash.only_author_resolve': 'Solo el autor original puede marcar este reporte como resuelto.',
        'flash.report_resolved': '¡El reporte ha sido marcado como RESUELTO!',
        'flash.only_author_delete': 'Solo el autor original puede eliminar este reporte.',
        'flash.report_deleted': 'El reporte ha sido eliminado permanentemente.',
    },
    'en': {
        'title.landing': 'ESANrecover - Home',
        'title.index': 'Reports - ESANrecover',
        'title.login': 'Login - ESANrecover',
        'title.register': 'Create Account - ESANrecover',
        'title.new_report': 'Post New Report - ESANrecover',
        'title.edit_report': 'Edit Report - ',

        'header.menu_aria': 'Main menu',
        'header.menu_title': 'Open navigation menu',
        'header.home_title': 'Go to home - ESANrecover',
        'nav.home': 'Home',
        'nav.reports': 'Reports',
        'drawer.close_aria': 'Close menu',
        'drawer.nav_section': 'Navigation',
        'drawer.gestion_section': 'Management',
        'drawer.new_report': 'Post a report',
        'drawer.my_reports': 'My reports',
        'drawer.saved': 'Saved',
        'drawer.lang_section': 'Language',
        'drawer.footer_login_sub': 'Sign in to your ESAN account',

        'profile.title': 'My profile',
        'profile.close_aria': 'Close profile',
        'profile.name_label': 'Name',
        'profile.email_label': 'Email',
        'profile.theme_label': 'Theme',
        'theme.light': 'Light',
        'theme.dark': 'Dark',
        'theme.system': 'System',
        'profile.logout': 'Log out',

        'auth.login': 'Login',
        'auth.register': 'Create Account',
        'auth.back_to_reports': 'Back to Reports',
        'auth.login_subtitle': 'Sign in with your email and password to see your reports and favorites.',
        'auth.register_subtitle': 'Sign up with your name and email to post reports and save your favorites.',
        'auth.name_label': 'Full name',
        'auth.name_placeholder': 'E.g. Valeria Rodríguez',
        'auth.email_label': 'Email',
        'auth.email_placeholder': 'E.g. valeria.rodriguez@esan.edu.pe',
        'auth.password_label': 'Password',
        'auth.password_placeholder': 'Your password',
        'auth.password_min_placeholder': 'Minimum 6 characters',
        'auth.confirm_password_label': 'Confirm password',
        'auth.confirm_password_placeholder': 'Repeat your password',
        'auth.no_account': "Don't have an account?",
        'auth.create_one': 'Create one',
        'auth.have_account': 'Already have an account?',
        'auth.login_link': 'Log in',
        'auth.login_to_comment': 'to comment.',
        'auth.login_to_leave_comment': 'to leave a comment.',

        'footer.social_title': 'Our social media',
        'footer.contact_title': 'Contact us',
        'footer.address_label': 'Address:',
        'footer.phone_label': 'Phone:',
        'footer.email_label': 'Email:',
        'footer.about_title': 'About the platform',
        'footer.brand_title': 'ESAN University - ESANrecover, the community lost & found platform',
        'footer.brand_text': 'Exclusive service for ESAN campus students, faculty and administrative staff.',
        'alert.close_aria': 'Close message',

        'landing.hero_title': 'Find what you lost, help others find theirs',
        'landing.hero_subtitle': "ESAN University's community lost & found platform.",
        'landing.hero_btn_reports': 'View reports',
        'landing.hero_btn_publish': 'Post a report',
        'landing.how_title': 'How does it work?',
        'landing.step1_title': '1. Report it',
        'landing.step1_text': 'Post the item you lost or found with a photo and its location.',
        'landing.step2_title': '2. The community searches',
        'landing.step2_text': 'Students and staff comment with clues to help find it.',
        'landing.step3_title': '3. Get it back',
        'landing.step3_text': 'Coordinate the handoff and mark the report as resolved.',
        'landing.categories_title': 'Quick categories',
        'landing.categories_prev_aria': 'View previous categories',
        'landing.categories_next_aria': 'View more categories',
        'landing.mv_title': 'Mission & Vision',
        'landing.mission_title': 'Mission',
        'landing.mission_text': 'Connect the ESAN community so every lost item finds its way back, through a fast, transparent and trustworthy channel between students, faculty and administrative staff.',
        'landing.vision_title': 'Vision',
        'landing.vision_text': 'To be the go-to platform on the ESAN campus for lost and found items, building a more collaborative community where no report goes unresolved.',
        'landing.cta_text': 'Ready to find what you\'re looking for?',
        'landing.cta_btn': 'Go to Reports',

        'cat.backpacks': 'Backpacks',
        'cat.electronics': 'Electronics',
        'cat.documents': 'Documents',
        'cat.keys': 'Keys',
        'cat.accessories': 'Accessories',
        'cat.misc': 'Misc / Other',
        'cat.electronics_full': 'Electronics / Cables / Chargers',
        'cat.backpacks_full': 'Backpacks / Bags / Briefcases',
        'cat.documents_full': 'Documents / ID Cards / Wallets',
        'cat.keys_full': 'Keys / Keychains',
        'cat.accessories_full': 'Accessories / Water Bottles / Clothing',

        'filters.search_placeholder': 'Search by name, description or location...',
        'filters.search_btn_title': 'Search',
        'filters.category_label': 'Category',
        'filters.category_all': 'All categories',
        'filters.date_label': 'Date',
        'filters.date_all': 'All dates',
        'filters.date_today': 'Today',
        'filters.date_week': 'Last 7 days',
        'filters.date_month': 'This month',
        'filters.order_label': 'Order',
        'filters.order_recent': 'Most recent',
        'filters.order_oldest': 'Oldest',

        'section.my_reports': 'My reports',
        'section.saved_reports': 'Saved reports',
        'section.reports': 'Reports',
        'tabs.all': 'All',
        'tabs.lost': 'Lost',
        'tabs.found': 'Found',
        'search.results_for': 'Results for:',
        'search.clear': 'Clear',

        'badge.lost': 'LOST',
        'badge.found': 'FOUND',
        'badge.resolved': 'RESOLVED',
        'badge.lost_detail': '● LOST ITEM',
        'badge.found_detail': '● FOUND ITEM',
        'badge.resolved_detail': '✓ RESOLVED',

        'card.saved_title': 'Saved to your favorites (Saved)',
        'card.save_title': 'Save to Saved',
        'card.saved_label': 'Saved',
        'card.save_label': 'Save',
        'card.unlike_title': "Remove 'interested'",
        'card.like_title': 'Interested',
        'card.comments_toggle_title': 'Show / Hide comments',
        'card.reply_btn': 'Reply',
        'card.desc_label': 'Report description',
        'card.comments_current': 'Current comments',
        'card.no_comments': 'No comments yet. Be the first to respond!',
        'card.more_comments_prefix': 'View',
        'card.more_comments_suffix': 'more comments on the detail page →',
        'card.reply_section_title': 'Reply to this report',
        'card.reply_placeholder': 'Write your reply or information about the item...',
        'card.view_full_report': 'View full report →',
        'card.comment_btn': 'Comment',

        'empty.saved_title': 'You have no saved reports',
        'empty.my_reports_title': "You haven't posted any report yet",
        'empty.default_title': 'No items found',
        'empty.saved_subtitle': 'Click the bookmark icon (Save) on any report to save it here for quick access.',
        'empty.my_reports_subtitle': 'When you post a new lost or found report, it will automatically appear here.',
        'empty.default_subtitle': 'No reports match the selected search or filter.',
        'empty.explore_btn': 'Explore reports on Home',

        'nav.back_to_feed': 'Back to main feed',
        'detail.no_image': 'This report has no attached image',
        'detail.save_title_saved': 'Saved',
        'detail.posted_by': 'Posted by',
        'detail.location_label': 'Campus location',
        'detail.date_label': 'Report date',
        'detail.description_title': 'Detailed description',
        'detail.your_report_title': 'This is your report',
        'detail.your_report_subtitle': 'As the author, you can edit it, mark it resolved, or delete it.',
        'detail.edit_btn': 'Edit report',
        'detail.resolve_btn': 'Mark as "Resolved"',
        'detail.resolve_confirm': 'Do you want to mark this item as RESOLVED?',
        'detail.delete_btn': 'Delete report',
        'detail.delete_confirm': 'Are you sure you want to permanently DELETE this report?',
        'detail.comments_title': 'Community comments',
        'detail.no_comments': 'No comments yet on this report. Be the first to respond or share information!',
        'detail.write_comment': 'Write a comment',
        'detail.commenting_as': 'Commenting as',
        'detail.comment_field_label': 'Comment',
        'detail.comment_placeholder': 'Write your message, information about the item, or contact details...',

        'form.item_name_label': 'Item Name',
        'form.item_name_placeholder': 'E.g. Black Jansport backpack',
        'form.status_label': 'Item Status',
        'form.status_lost_option': "LOST (I'm looking for this item)",
        'form.status_found_option': 'FOUND (I found this item)',
        'form.location_label': 'Location on ESAN Campus',
        'form.location_placeholder': 'E.g. Library 2nd floor, Room B-203, Cafeteria...',
        'form.date_label': 'Date of event',
        'form.description_label': 'Item Description',
        'form.description_placeholder': 'Describe the main features: brand, color, distinguishing details, keychains, condition...',
        'form.photo_label': 'Item Photo (Optional)',
        'form.photo_formats': 'Supported formats: JPG, PNG, WEBP. Max size: 2MB.',
        'form.publish_btn': 'Post Report',

        'new.title': 'Post New Report',
        'new.subtitle': 'Help the ESAN University community find or organize lost and found items on campus.',
        'new.posting_as': 'Posting as',

        'edit.back_to_detail': 'Back to report detail',
        'edit.title': 'Edit Report',
        'edit.subtitle': "Update your post's information.",
        'edit.photo_label': 'Update Photo (Optional)',
        'edit.current_image_label': 'Current registered image:',
        'edit.photo_replace_note': 'If you select a new image, it will replace the current photo.',
        'edit.save_btn': 'Save Changes',

        'flash.login_required': 'Please sign in to continue.',
        'flash.fill_all_fields': 'Please fill in all fields.',
        'flash.password_min_length': 'Password must be at least 6 characters long.',
        'flash.passwords_no_match': "Passwords don't match.",
        'flash.email_taken': 'An account with that email already exists.',
        'flash.welcome_new': 'Welcome, {name}! Your account was created successfully.',
        'flash.invalid_credentials': 'Incorrect email or password.',
        'flash.welcome_back': 'Welcome back, {name}!',
        'flash.logged_out': 'You have been logged out successfully.',
        'flash.report_not_exist': 'The specified report does not exist.',
        'flash.write_comment': 'Please write a comment.',
        'flash.report_not_found': 'Report not found.',
        'flash.comment_posted': 'Comment posted successfully!',
        'flash.login_to_react': 'Sign in to react to a report.',
        'flash.login_to_save': 'Sign in to save reports to your favorites.',
        'flash.fill_required_fields': 'Please fill in all required fields.',
        'flash.report_published': 'Report posted successfully!',
        'flash.report_does_not_exist': 'The report does not exist.',
        'flash.only_author_edit': 'Only the original author can edit this report.',
        'flash.fill_required': 'Please fill in the required fields.',
        'flash.report_updated': 'Report updated successfully.',
        'flash.only_author_resolve': 'Only the original author can mark this report as resolved.',
        'flash.report_resolved': 'The report has been marked as RESOLVED!',
        'flash.only_author_delete': 'Only the original author can delete this report.',
        'flash.report_deleted': 'The report has been permanently deleted.',
    },
}


def t(key, **kwargs):
    lang = session.get('lang', 'es')
    text = TRANSLATIONS.get(lang, TRANSLATIONS['es']).get(key, TRANSLATIONS['es'].get(key, key))
    return text.format(**kwargs) if kwargs else text


app.jinja_env.globals['t'] = t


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
            flash(t('flash.login_required'), 'error')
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
        liked_ids=liked_ids,
        current_lang=session.get('lang', 'es')
    )


@app.route('/idioma/<lang_code>', methods=['POST'])
def set_language(lang_code):
    if lang_code in ('es', 'en'):
        session['lang'] = lang_code
    return redirect(request.referrer or url_for('landing'))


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
            flash(t('flash.fill_all_fields'), 'error')
            return render_template('register.html', form_data=request.form)

        if len(password) < 6:
            flash(t('flash.password_min_length'), 'error')
            return render_template('register.html', form_data=request.form)

        if password != confirm_password:
            flash(t('flash.passwords_no_match'), 'error')
            return render_template('register.html', form_data=request.form)

        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            flash(t('flash.email_taken'), 'error')
            return render_template('register.html', form_data=request.form)

        cursor.execute(
            'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
            (name, email, generate_password_hash(password))
        )
        db.commit()

        session['user_id'] = cursor.lastrowid
        session['user_name'] = name

        flash(t('flash.welcome_new', name=name), 'success')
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
            flash(t('flash.invalid_credentials'), 'error')
            return render_template('login.html', form_data=request.form)

        session['user_id'] = user['id']
        session['user_name'] = user['name']

        flash(t('flash.welcome_back', name=user['name']), 'success')
        return redirect(request.args.get('next') or url_for('index'))

    return render_template('login.html', form_data={})


# RUTA: Cerrar sesión
@app.route('/salir', methods=['POST'])
def logout():
    session.clear()
    flash(t('flash.logged_out'), 'info')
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
        flash(t('flash.report_not_exist'), 'error')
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
        flash(t('flash.write_comment'), 'error')
        return redirect(request.referrer or url_for('report_detail', report_id=report_id))

    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id FROM reports WHERE id = ?', (report_id,))
    if not cursor.fetchone():
        flash(t('flash.report_not_found'), 'error')
        return redirect(url_for('index'))

    cursor.execute('''
        INSERT INTO comments (report_id, author_name, content)
        VALUES (?, ?, ?)
    ''', (report_id, author_name, content))
    db.commit()

    flash(t('flash.comment_posted'), 'success')
    return redirect(request.referrer or url_for('report_detail', report_id=report_id))


# RUTA 4: Dar "Me interesa" o quitarlo a un reporte
@app.route('/reporte/<int:report_id>/like', methods=['POST'])
def like_report(report_id):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json
    user_id = session.get('user_id')

    if not user_id:
        if is_ajax:
            return jsonify({'success': False, 'error': 'login_required'}), 401
        flash(t('flash.login_to_react'), 'error')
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
        flash(t('flash.login_to_save'), 'error')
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
            flash(t('flash.fill_required_fields'), 'error')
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

        flash(t('flash.report_published'), 'success')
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
        flash(t('flash.report_does_not_exist'), 'error')
        return redirect(url_for('index'))

    report_dict = dict(report)

    if report_dict['user_id'] != session['user_id']:
        flash(t('flash.only_author_edit'), 'error')
        return redirect(url_for('report_detail', report_id=report_id))

    if request.method == 'POST':
        item_name = request.form.get('item_name', '').strip()
        status = request.form.get('status', 'PERDIDO').upper()
        category = request.form.get('category', 'Varios').strip()
        description = request.form.get('description', '').strip()
        location = request.form.get('location', '').strip()

        if not item_name or not description or not location:
            flash(t('flash.fill_required'), 'error')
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

        flash(t('flash.report_updated'), 'success')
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
        flash(t('flash.report_not_found'), 'error')
        return redirect(url_for('index'))

    if row['user_id'] != session['user_id']:
        flash(t('flash.only_author_resolve'), 'error')
        return redirect(url_for('report_detail', report_id=report_id))

    cursor.execute('UPDATE reports SET status = "RESUELTO" WHERE id = ?', (report_id,))
    db.commit()

    flash(t('flash.report_resolved'), 'success')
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
        flash(t('flash.report_not_found'), 'error')
        return redirect(url_for('index'))

    if row['user_id'] != session['user_id']:
        flash(t('flash.only_author_delete'), 'error')
        return redirect(url_for('report_detail', report_id=report_id))

    cursor.execute('DELETE FROM comments WHERE report_id = ?', (report_id,))
    cursor.execute('DELETE FROM saved_reports WHERE report_id = ?', (report_id,))
    cursor.execute('DELETE FROM reports WHERE id = ?', (report_id,))
    db.commit()

    flash(t('flash.report_deleted'), 'info')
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
