import os
import re
import sqlite3
from flask import Blueprint, current_app, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__)


def _connect():
    database_path = current_app.config['AUTH_DATABASE']
    os.makedirs(os.path.dirname(database_path) or '.', exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_auth_db(database_path):
    os.makedirs(os.path.dirname(database_path) or '.', exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )"""
        )


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '')
    password = data.get('password', '')

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify(success=False, message='Username and password must be text.'), 400

    username = username.strip()
    if not re.fullmatch(r'[A-Za-z0-9_]{3,30}', username):
        return jsonify(success=False, message='Username must be 3–30 characters and contain only letters, numbers, or underscores.'), 400
    if len(password) < 8:
        return jsonify(success=False, message='Password must be at least 8 characters long.'), 400

    password_hash = generate_password_hash(password)
    try:
        with _connect() as connection:
            cursor = connection.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (username, password_hash),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return jsonify(success=False, message='That username is already registered.'), 409

    session.clear()
    session['user_id'] = user_id
    session['username'] = username
    return jsonify(success=True, user=username), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '')
    password = data.get('password', '')

    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        return jsonify(success=False, message='Enter your username and password.'), 400

    with _connect() as connection:
        user = connection.execute(
            'SELECT id, username, password_hash FROM users WHERE username = ?',
            (username.strip(),),
        ).fetchone()

    if user is None or not check_password_hash(user['password_hash'], password):
        return jsonify(success=False, message='Incorrect username or password.'), 401

    session.clear()
    session['user_id'] = user['id']
    session['username'] = user['username']
    return jsonify(success=True, user=user['username']), 200


@auth_bp.route('/me', methods=['GET'])
def current_user():
    if 'user_id' not in session:
        return jsonify(authenticated=False), 200
    return jsonify(authenticated=True, user=session.get('username')), 200


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify(success=True, message='Logged out successfully'), 200
