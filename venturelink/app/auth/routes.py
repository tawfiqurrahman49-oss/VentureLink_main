import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from flask import render_template, redirect, url_for, flash, current_app, request
from flask_login import login_user, logout_user, login_required, current_user
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from app import db, bcrypt
from app.auth import auth_bp
from app.auth.forms import RegistrationForm, LoginForm, ForgotPasswordForm, ResetPasswordForm
from app.models import User


def _generate_token(email, salt='email-verify'):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return s.dumps(email, salt=salt)


def _confirm_token(token, salt='email-verify', expiration=86400):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt=salt, max_age=expiration)
    except (BadSignature, SignatureExpired):
        return None
    return email


def _send_verification_email(user_email, verify_url):
    cfg = current_app.config
    mail_server = cfg.get('MAIL_SERVER')
    mail_port = cfg.get('MAIL_PORT', 587)
    mail_user = cfg.get('MAIL_USERNAME')
    mail_pass = cfg.get('MAIL_PASSWORD')
    use_tls = cfg.get('MAIL_USE_TLS', True)

    if not (mail_server and mail_user and mail_pass):
        return False

    msg = MIMEMultipart('alternative')
    msg['Subject'] = 'Verify your VentureLink email'
    msg['From'] = mail_user
    msg['To'] = user_email

    text = f"Verify your email by visiting: {verify_url}\n\nThis link expires in 24 hours."
    html = f"""
    <div style="font-family:sans-serif;max-width:480px;margin:0 auto;padding:2rem;">
      <h2 style="font-size:1.5rem;margin-bottom:1rem;">Welcome to VentureLink</h2>
      <p style="color:#555;margin-bottom:1.5rem;">
        Click the button below to verify your email address and activate your account.
      </p>
      <a href="{verify_url}"
         style="display:inline-block;padding:0.75rem 1.5rem;background:#0e0e0e;color:#fff;
                text-decoration:none;font-size:0.85rem;letter-spacing:0.08em;text-transform:uppercase;">
        Verify Email
      </a>
      <p style="color:#999;font-size:0.8rem;margin-top:1.5rem;">
        Link expires in 24 hours. If you didn't create an account, ignore this email.
      </p>
    </div>
    """

    msg.attach(MIMEText(text, 'plain'))
    msg.attach(MIMEText(html, 'html'))

    try:
        with smtplib.SMTP(mail_server, mail_port) as server:
            if use_tls:
                server.starttls()
            server.login(mail_user, mail_pass)
            server.sendmail(mail_user, user_email, msg.as_string())
        return True
    except Exception:
        return False


def _send_reset_email(user_email, reset_url):
    cfg = current_app.config
    mail_server = cfg.get('MAIL_SERVER')
    mail_port = cfg.get('MAIL_PORT', 587)
    mail_user = cfg.get('MAIL_USERNAME')
    mail_pass = cfg.get('MAIL_PASSWORD')
    use_tls = cfg.get('MAIL_USE_TLS', True)

    if not (mail_server and mail_user and mail_pass):
        return False

    msg = MIMEMultipart('alternative')
    msg['Subject'] = 'Reset your VentureLink password'
    msg['From'] = mail_user
    msg['To'] = user_email

    text = f"Reset your password: {reset_url}\n\nThis link expires in 1 hour."
    html = f"""
    <div style="font-family:sans-serif;max-width:480px;margin:0 auto;padding:2rem;">
      <h2 style="font-size:1.5rem;margin-bottom:1rem;">Reset your password</h2>
      <p style="color:#555;margin-bottom:1.5rem;">
        Click the button below to choose a new password. This link expires in 1 hour.
      </p>
      <a href="{reset_url}"
         style="display:inline-block;padding:0.75rem 1.5rem;background:#0e0e0e;color:#fff;
                text-decoration:none;font-size:0.85rem;letter-spacing:0.08em;text-transform:uppercase;">
        Reset Password
      </a>
      <p style="color:#999;font-size:0.8rem;margin-top:1.5rem;">
        If you didn't request this, you can safely ignore this email.
      </p>
    </div>
    """

    msg.attach(MIMEText(text, 'plain'))
    msg.attach(MIMEText(html, 'html'))

    try:
        with smtplib.SMTP(mail_server, mail_port) as server:
            if use_tls:
                server.starttls()
            server.login(mail_user, mail_pass)
            server.sendmail(mail_user, user_email, msg.as_string())
        return True
    except Exception:
        return False


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('swipe.deck'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_pw = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(
            email=form.email.data,
            password=hashed_pw,
            role=form.role.data,
            email_verified=False,
        )
        db.session.add(user)
        db.session.commit()

        token = _generate_token(user.email)
        verify_url = url_for('auth.verify_email', token=token, _external=True)
        sent = _send_verification_email(user.email, verify_url)

        if not sent:
            # Mail not configured — grant instant access (dev/local mode)
            user.email_verified = True
            db.session.commit()
            login_user(user)
            flash('Account created! Complete your profile to start swiping.', 'success')
            return redirect(url_for('profiles.edit'))

        return redirect(url_for('auth.check_email', email=user.email))

    return render_template('auth/register.html', form=form)


@auth_bp.route('/check-email')
def check_email():
    email = request.args.get('email', '')
    return render_template('auth/check_email.html', email=email)


@auth_bp.route('/verify/<token>')
def verify_email(token):
    email = _confirm_token(token)
    if not email:
        flash('The verification link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.login'))

    user = User.query.filter_by(email=email).first_or_404()
    if user.email_verified:
        flash('Email already verified. Please sign in.', 'info')
        return redirect(url_for('auth.login'))

    user.email_verified = True
    db.session.commit()
    flash('Email verified! You can now sign in.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/resend-verification', methods=['POST'])
def resend_verification():
    email = request.form.get('email', '').strip()
    user = User.query.filter_by(email=email).first()
    if user and user.email_verified is False:
        token = _generate_token(user.email)
        verify_url = url_for('auth.verify_email', token=token, _external=True)
        _send_verification_email(user.email, verify_url)
    # Always show the same message to prevent email enumeration
    flash('If that address is registered and unverified, a new link has been sent.', 'info')
    return redirect(url_for('auth.check_email', email=email))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('swipe.deck'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            if user.email_verified is False:
                flash('Please verify your email before signing in.', 'warning')
                return redirect(url_for('auth.check_email', email=user.email))
            login_user(user)
            return redirect(url_for('swipe.deck'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html', form=form)


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('swipe.deck'))
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            token = _generate_token(user.email, salt='password-reset')
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            _send_reset_email(user.email, reset_url)
        # Always show the same message to prevent email enumeration
        flash('If that email is registered, a reset link has been sent.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/forgot_password.html', form=form)


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('swipe.deck'))
    email = _confirm_token(token, salt='password-reset', expiration=3600)  # 1-hour window
    if not email:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.forgot_password'))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=email).first_or_404()
        user.password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        db.session.commit()
        flash('Password updated. You can now sign in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/reset_password.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))


@auth_bp.route('/home')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('swipe.deck'))
    return redirect(url_for('auth.login'))
