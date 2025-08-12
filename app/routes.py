from flask import render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import Post, Usuario, Comentario, Categoria
from app import db

def init_routes(app):

    @app.context_processor
    def inject_categorias():
        categorias = Categoria.query.order_by(Categoria.nombre).all()
        return dict(categorias=categorias)

    @app.route('/')
    def index():
        posts = Post.query.order_by(Post.fecha_creacion.desc()).all()
        return render_template('index.html', posts=posts)

    @app.route('/post/<int:post_id>')
    def post_detail(post_id):
        post = Post.query.get_or_404(post_id)
        return render_template('post.html', post=post)

    @app.route('/crear-post', methods=['GET', 'POST'])
    def crear_post():
        #usuario 
        current_user = None
        if 'user_id' in session:
            current_user = Usuario.query.get(session['user_id'])

        if request.method == 'POST':
            titulo = request.form.get('titulo', '').strip()
            contenido = request.form.get('contenido', '').strip()
            categoria_id = request.form.get('categoria_id') 
            if not titulo or not contenido:
                flash('Complete título y contenido', 'error')
                return redirect(url_for('crear_post'))

            if not current_user:
                current_user = Usuario.query.first()
                if not current_user:
                    flash('No hay usuarios en la base. Crear un usuario primero.', 'error')
                    return redirect(url_for('index'))

            nuevo_post = Post(
                titulo=titulo,
                contenido=contenido,
                usuario_id=current_user.id,
                categoria_id=(int(categoria_id) if categoria_id else None)
            )
            db.session.add(nuevo_post)
            db.session.commit()
            flash('Post creado', 'success')
            return redirect(url_for('index'))

        #GET
        return render_template('crear_post.html')

    @app.route('/post/<int:post_id>/comentar', methods=['POST'])
    def comentar(post_id):
        post = Post.query.get_or_404(post_id)
        texto = request.form.get('texto', '').strip()
        if not texto:
            flash('El comentario está vacío', 'error')
            return redirect(url_for('post_detail', post_id=post_id))

        autor = None
        if 'user_id' in session:
            autor = Usuario.query.get(session['user_id'])
        if not autor:
            autor = Usuario.query.first()
            if not autor:
                flash('No hay usuarios para asignar comentario', 'error')
                return redirect(url_for('index'))

        comentario = Comentario(texto=texto, autor_id=autor.id, post_id=post.id)
        db.session.add(comentario)
        db.session.commit()
        flash('Comentario agregado', 'success')
        return redirect(url_for('post_detail', post_id=post_id))

    #login
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            nombre = request.form.get('nombre', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')

            if not nombre or not email or not password:
                flash('Complete todos los campos', 'error')
                return redirect(url_for('register'))

            if Usuario.query.filter_by(email=email).first():
                flash('El email ya está en uso', 'error')
                return redirect(url_for('register'))

            hashed = generate_password_hash(password)
            u = Usuario(nombre=nombre, email=email, password=hashed)
            db.session.add(u)
            db.session.commit()
            flash('Usuario creado. Iniciá sesión.', 'success')
            return redirect(url_for('login'))

        return render_template('register.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')

            user = Usuario.query.filter_by(email=email).first()
            if not user or not check_password_hash(user.password, password):
                flash('Email o contraseña incorrectos', 'error')
                return redirect(url_for('login'))

            session['user_id'] = user.id
            flash(f'Bienvenida/o {user.nombre}', 'success')
            return redirect(url_for('index'))

        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.pop('user_id', None)
        flash('Sesión cerrada', 'info')
        return redirect(url_for('index'))

