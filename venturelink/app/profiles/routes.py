import os
import uuid

from flask import render_template, redirect, url_for, flash, request, current_app, abort
from flask_login import login_required, current_user

from app import db
from app.profiles import profiles_bp
from app.profiles.forms import StartupProfileForm, InvestorProfileForm
from app.models import Profile, PortfolioImage
from datetime import datetime

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB per image


def _allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _save_uploaded_images(profile_id):
    files = request.files.getlist('portfolio_images')
    errors = []
    for file in files:
        if not file or not file.filename:
            continue
        if not _allowed_file(file.filename):
            errors.append(f'"{file.filename}" is not an allowed image type.')
            continue
        file.seek(0, 2)
        size = file.tell()
        file.seek(0)
        if size > MAX_IMAGE_SIZE:
            errors.append(f'"{file.filename}" exceeds the 5 MB limit.')
            continue
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
        db.session.add(PortfolioImage(profile_id=profile_id, filename=filename))
    return errors


@profiles_bp.route('/edit', methods=['GET', 'POST'])
@login_required
def edit():
    profile = current_user.profile
    if current_user.role == 'startup':
        form = StartupProfileForm()
        if form.validate_on_submit():
            if not profile:
                profile = Profile(user_id=current_user.id)
                db.session.add(profile)
            profile.name = form.name.data
            profile.bio = form.bio.data
            profile.industry = form.industry.data
            profile.location = form.location.data
            profile.website = form.website.data
            profile.stage = form.stage.data
            profile.funding_ask = form.funding_ask.data
            profile.team_size = form.team_size.data
            profile.updated_at = datetime.utcnow()
            db.session.commit()

            errors = _save_uploaded_images(profile.id)
            db.session.commit()

            for e in errors:
                flash(e, 'danger')
            flash('Profile saved!', 'success')
            return redirect(url_for('swipe.deck'))
        elif profile:
            form.name.data = profile.name
            form.bio.data = profile.bio
            form.industry.data = profile.industry
            form.location.data = profile.location
            form.website.data = profile.website
            form.stage.data = profile.stage
            form.funding_ask.data = profile.funding_ask
            form.team_size.data = profile.team_size
    else:
        form = InvestorProfileForm()
        if form.validate_on_submit():
            if not profile:
                profile = Profile(user_id=current_user.id)
                db.session.add(profile)
            profile.name = form.name.data
            profile.bio = form.bio.data
            profile.industry = form.industry.data
            profile.location = form.location.data
            profile.website = form.website.data
            profile.check_size = form.check_size.data
            profile.thesis = form.thesis.data
            profile.portfolio = form.portfolio.data
            profile.updated_at = datetime.utcnow()
            db.session.commit()

            errors = _save_uploaded_images(profile.id)
            db.session.commit()

            for e in errors:
                flash(e, 'danger')
            flash('Profile saved!', 'success')
            return redirect(url_for('swipe.deck'))
        elif profile:
            form.name.data = profile.name
            form.bio.data = profile.bio
            form.industry.data = profile.industry
            form.location.data = profile.location
            form.website.data = profile.website
            form.check_size.data = profile.check_size
            form.thesis.data = profile.thesis
            form.portfolio.data = profile.portfolio

    images = profile.portfolio_images if profile else []
    return render_template('profiles/edit.html', form=form, role=current_user.role, images=images)


@profiles_bp.route('/portfolio/delete/<int:image_id>', methods=['POST'])
@login_required
def delete_portfolio_image(image_id):
    img = PortfolioImage.query.get_or_404(image_id)
    if img.profile.user_id != current_user.id:
        abort(403)
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    db.session.delete(img)
    db.session.commit()
    flash('Image removed.', 'success')
    return redirect(url_for('profiles.edit'))
