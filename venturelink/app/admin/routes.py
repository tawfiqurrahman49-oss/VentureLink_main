from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from functools import wraps
from app import db
from app.models import User, Profile, Swipe, Match

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

TABLE_MAP = {
    'user':    User,
    'profile': Profile,
    'swipe':   Swipe,
    'match':   Match,
}

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@login_required
@admin_required
def index():
    stats = {name: model.query.count() for name, model in TABLE_MAP.items()}
    colors = {
        'user':    '#6c63f6',
        'profile': '#3ecf8e',
        'swipe':   '#f4a135',
        'match':   '#e05252',
    }
    return render_template('admin/index.html', stats=stats, colors=colors)


@admin_bp.route('/<table>')
@login_required
@admin_required
def table_view(table):
    if table not in TABLE_MAP:
        abort(404)
    model = TABLE_MAP[table]
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()
    query = model.query
    if q and table == 'user':
        query = query.filter(User.email.ilike(f'%{q}%'))