import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from . import db, mail
from .models import User, Override

main = Blueprint('main', __name__)

@main.route('/')
def home():
    return render_template('home.html')

@main.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or len(username) > 80 or len(password) < 8:
            flash('Enter a username and a password of at least eight characters.', 'danger')
        else:
            db.session.add(User(username=username, password_hash=generate_password_hash(password)))
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash('Username already exists.', 'danger')
            else:
                flash('Account created. Please sign in.', 'success')
                return redirect(url_for('main.signin'))
    return render_template('auth.html', heading='Register')

@main.route('/login', methods=['GET', 'POST'])
def signin():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username', '').strip()).first()
        if user and check_password_hash(user.password_hash, request.form.get('password', '')):
            login_user(user)
            return redirect(url_for('main.submit'))
        flash('Invalid username or password.', 'danger')
    return render_template('auth.html', heading='Sign in')

@main.post('/logout')
@login_required
def signout():
    logout_user()
    return redirect(url_for('main.home'))

@main.route('/override', methods=['GET', 'POST'])
@login_required
def submit():
    if request.method == 'POST':
        values = {key: request.form.get(key, '').strip() for key in ('student_name', 'student_id', 'course_name', 'course_number', 'justification')}
        valid = (0 < len(values['student_name']) <= 100 and re.fullmatch(r'V?\d{8}', values['student_id'], re.I) and 0 < len(values['course_name']) <= 100 and re.fullmatch(r'[A-Za-z]{2,5}\s*\d{3}[A-Za-z]?', values['course_number']) and len(values['justification']) <= 2000)
        if not valid:
            flash('Complete all required fields. Use an eight-digit student ID (optional V prefix) and a course number such as CMSC 426.', 'danger')
            return render_template('override.html'), 400
        item = Override(user_id=current_user.id, **values)
        db.session.add(item)
        db.session.commit()
        try:
            mail.send(Message(subject='Course override submitted', recipients=[current_app.config['OVERRIDE_RECIPIENT']], body=f'Override request #{item.id} for {item.course_number}. Sign in to the application to review your request.'))
        except Exception:
            current_app.logger.exception('Email delivery failed')
            flash('Request saved, but notification could not be sent.', 'warning')
        flash('The course override has been submitted.', 'success')
        return redirect(url_for('main.history'))
    return render_template('override.html')

@main.get('/history')
@login_required
def history():
    return render_template('history.html', items=Override.query.filter_by(user_id=current_user.id).order_by(Override.id.desc()).all())

@main.get('/request/<int:item_id>')
@login_required
def detail(item_id):
    item = db.get_or_404(Override, item_id)
    if item.user_id != current_user.id:
        abort(403)
    return render_template('detail.html', item=item)
