import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
try:
    from backend.core.models import db, Universe, Story, UniverseMembership, User, Notification
    from backend.core.notifications import create_notification
except ImportError:
    from core.models import db, Universe, Story, UniverseMembership, User, Notification
    from core.notifications import create_notification

bp = Blueprint('universes', __name__)

@bp.route('/universes')
def universes():
    """Show all universes"""
    universe_query = Universe.query.order_by(Universe.created_at.desc())
    if not current_user.is_authenticated:
        universe_query = universe_query.filter_by(is_public=True)
    all_universes = universe_query.all()
    return render_template('universes.html', universes=all_universes)

@bp.route('/my_universes')
@login_required
def my_universes():
    """Show user's own universes and universes they are member of"""
    # Universes created by user
    created_universes = Universe.query.filter_by(creator_id=current_user.id).order_by(Universe.created_at.desc()).all()
    
    # Universes where user is a member (but not creator)
    member_universes = []
    for membership in current_user.universe_memberships:
        if membership.universe.creator_id != current_user.id:
            member_universes.append(membership.universe)
    
    return render_template('my_universes.html', created_universes=created_universes, member_universes=member_universes)

@bp.route('/universe/<int:universe_id>')
def universe_detail(universe_id):
    """Show universe details and stories"""
    universe = Universe.query.get_or_404(universe_id)
    stories = Story.query.filter_by(universe_id=universe_id).order_by(Story.created_at.desc()).all()
    is_member = False
    has_pending_request = False
    if current_user.is_authenticated:
        membership = UniverseMembership.query.filter_by(universe_id=universe_id, user_id=current_user.id).first()
        is_member = membership is not None
        has_pending_request = Notification.query.filter_by(
            user_id=universe.creator_id,
            type='universe_join_request',
            read=False
        ).filter(
            Notification.message.contains(current_user.username)
        ).filter(
            (Notification.related_universe_id == universe.id) |
            (Notification.related_story_id == universe.id)
        ).filter(
            (Notification.requester_user_id == current_user.id) |
            Notification.message.contains(current_user.username)
        ).first() is not None

    if not universe.is_public and not (
        current_user.is_authenticated and (
            current_user.id == universe.creator_id or is_member
        )
    ):
        return render_template(
            'private_universe_access.html',
            universe=universe,
            has_pending_request=has_pending_request
        )

    return render_template('universe_detail.html', universe=universe, stories=stories, is_member=is_member)

@bp.route('/create_universe', methods=['GET', 'POST'])
@login_required
def create_universe():
    """Create a new universe"""
    if request.method == 'POST':
        from flask import current_app
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        lore = request.form.get('lore', '').strip()
        rules = request.form.get('rules', '').strip()
        is_public = 'is_public' in request.form

        current_app.logger.info(
            "create_universe POST: user=%s name=%r desc_len=%d is_public=%s",
            current_user.username, name, len(description), is_public
        )

        # Validation
        if not name or len(name) < 3:
            flash('Το όνομα του σύμπαντος πρέπει να έχει τουλάχιστον 3 χαρακτήρες.', 'error')
            return redirect(url_for('universes.create_universe'))

        if not description:
            flash('Παρακαλώ συμπληρώστε την περιγραφή του σύμπαντος.', 'error')
            return redirect(url_for('universes.create_universe'))

        # Check if universe name already exists
        existing = Universe.query.filter_by(name=name).first()
        if existing:
            flash('Το όνομα του σύμπαντος υπάρχει ήδη.', 'error')
            return redirect(url_for('universes.create_universe'))

        try:
            universe = Universe(
                name=name,
                description=description,
                creator_id=current_user.id,
                is_public=is_public,
                lore=lore,
                rules=rules
            )
            db.session.add(universe)
            db.session.flush()  # Get universe.id without committing

            # Add creator as admin member
            membership = UniverseMembership(
                universe_id=universe.id,
                user_id=current_user.id,
                role='admin'
            )
            db.session.add(membership)
            db.session.commit()

            current_app.logger.info("Universe created: id=%d name=%r", universe.id, name)
            flash('Το σύμπαν δημιουργήθηκε με επιτυχία!', 'success')
            return redirect(url_for('universes.universe_detail', universe_id=universe.id))
        except Exception as e:
            db.session.rollback()
            current_app.logger.exception("Failed to create universe: %s", e)
            flash(f'Σφάλμα κατά τη δημιουργία: {str(e)}', 'error')
            return redirect(url_for('universes.create_universe'))

    return render_template('create_universe.html')

@bp.route('/edit_universe/<int:universe_id>', methods=['GET', 'POST'])
@login_required
def edit_universe(universe_id):
    """Edit universe details including privacy"""
    universe = Universe.query.get_or_404(universe_id)

    # Check if user is the creator
    if universe.creator_id != current_user.id:
        flash('Δεν έχετε δικαίωμα να επεξεργαστείτε αυτό το σύμπαν.')
        return redirect(url_for('universes.universe_detail', universe_id=universe_id))

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        lore = request.form.get('lore', '')
        rules = request.form.get('rules', '')
        is_public = 'is_public' in request.form

        # Check if new name already exists (if changed)
        if name != universe.name:
            existing = Universe.query.filter_by(name=name).first()
            if existing:
                flash('Το όνομα του σύμπαντος υπάρχει ήδη')
                return redirect(url_for('universes.edit_universe', universe_id=universe_id))

        universe.name = name
        universe.description = description
        universe.lore = lore
        universe.rules = rules
        universe.is_public = is_public

        db.session.commit()
        flash('Το σύμπαν ενημερώθηκε με επιτυχία!')
        return redirect(url_for('universes.universe_detail', universe_id=universe.id))

    return render_template('edit_universe.html', universe=universe)

@bp.route('/join_universe/<int:universe_id>', methods=['POST'])
@login_required
def join_universe(universe_id):
    """Join a universe"""
    try:
        universe = Universe.query.get(universe_id)
        if not universe:
            return jsonify({'success': False, 'error': 'Σύμπαν δεν βρέθηκε.'}), 404
        existing = UniverseMembership.query.filter_by(universe_id=universe_id, user_id=current_user.id).first()
        if existing:
            return jsonify({'success': False, 'error': 'Είστε ήδη μέλος αυτού του σύμπαντος.'})
        if not universe.is_public:
            # Send join request notification to creator
            existing_request = Notification.query.filter_by(
                user_id=universe.creator_id,
                type='universe_join_request',
                related_universe_id=universe.id
            ).filter(
                (Notification.requester_user_id == current_user.id) |
                Notification.message.contains(current_user.username)
            ).first()
            if existing_request and not existing_request.read:
                return jsonify({'success': False, 'error': 'Έχετε ήδη στείλει αίτημα συμμετοχής.'})
            if not existing_request or existing_request.read:
                notification = Notification(
                    user_id=universe.creator_id,
                    type='universe_join_request',
                    message=f'Ο χρήστης {current_user.username} ζήτησε πρόσβαση στο σύμπαν "{universe.name}".',
                    related_universe_id=universe.id,
                    requester_user_id=current_user.id
                )
                db.session.add(notification)
                db.session.commit()
            return jsonify({'success': True, 'message': 'Το αίτημά σας στάλθηκε στον δημιουργό του σύμπαντος.'})
        membership = UniverseMembership(
            universe_id=universe_id,
            user_id=current_user.id,
            role='member'
        )
        db.session.add(membership)
        if universe.creator_id != current_user.id:
            create_notification(
                universe.creator_id,
                'universe_member',
                f'Ο χρήστης {current_user.username} έγινε μέλος του σύμπαντός σας "{universe.name}".',
                universe_id=universe.id,
                requester_user_id=current_user.id
            )
        db.session.commit()

        return jsonify({'success': True, 'message': 'Γίνατε μέλος του σύμπαντος!'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Σφάλμα κατά την εγγραφή.'}), 500

@bp.route('/add_member/<int:universe_id>', methods=['POST'])
@login_required
def add_member(universe_id):
    """Add a member to a private universe (creator only)"""
    universe = Universe.query.get_or_404(universe_id)

    # Check if user is the creator
    if universe.creator_id != current_user.id:
        flash('Δεν έχετε δικαίωμα να προσθέσετε μέλη σε αυτό το σύμπαν.')
        return redirect(url_for('universes.universe_detail', universe_id=universe_id))

    # Check if universe is private
    if universe.is_public:
        flash('Μπορείτε να προσθέσετε μέλη μόνο σε ιδιωτικά σύμπαντα.')
        return redirect(url_for('universes.universe_detail', universe_id=universe_id))

    username = request.form.get('username', '').strip()
    if not username:
        flash('Παρακαλώ εισάγετε ένα όνομα χρήστη.')
        return redirect(url_for('universes.universe_detail', universe_id=universe_id))

    # Find the user
    user_to_add = User.query.filter_by(username=username).first()
    if not user_to_add:
        flash('Ο χρήστης δεν βρέθηκε.')
        return redirect(url_for('universes.universe_detail', universe_id=universe_id))

    # Check if already a member
    existing = UniverseMembership.query.filter_by(universe_id=universe_id, user_id=user_to_add.id).first()
    if existing:
        flash('Ο χρήστης είναι ήδη μέλος αυτού του σύμπαντος.')
        return redirect(url_for('universes.universe_detail', universe_id=universe_id))

    # Add the member
    membership = UniverseMembership(
        universe_id=universe_id,
        user_id=user_to_add.id,
        role='member'
    )
    db.session.add(membership)
    db.session.commit()

    flash(f'Ο χρήστης {username} προστέθηκε στο σύμπαν!')
    return redirect(url_for('universes.universe_detail', universe_id=universe_id))

@bp.route('/leave_universe/<int:universe_id>', methods=['POST'])
@login_required
def leave_universe(universe_id):
    """Leave a universe"""
    try:
        universe = Universe.query.get(universe_id)
        if not universe:
            return jsonify({'success': False, 'error': 'Σύμπαν δεν βρέθηκε.'}), 404

        # Check if user is the creator
        if universe.creator_id == current_user.id:
            return jsonify({'success': False, 'error': 'Ο δημιουργός δεν μπορεί να αποχωρήσει από το σύμπαν.'})

        # Check if user is a member
        membership = UniverseMembership.query.filter_by(universe_id=universe_id, user_id=current_user.id).first()
        if not membership:
            return jsonify({'success': False, 'error': 'Δεν είστε μέλος αυτού του σύμπαντος.'})

        db.session.delete(membership)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Αποχωρήσατε από το σύμπαν.'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Σφάλμα κατά την αποχώρηση.'}), 500

@bp.route('/remove_member/<int:universe_id>', methods=['POST'])
@login_required
def remove_member(universe_id):
    """Remove a member from a universe (creator only)"""
    try:
        universe = Universe.query.get_or_404(universe_id)

        # Check if user is the creator
        if universe.creator_id != current_user.id:
            return jsonify({'success': False, 'error': 'Δεν έχετε δικαίωμα να αφαιρέσετε μέλη.'}), 403

        username = request.json.get('username', '').strip()
        if not username:
            return jsonify({'success': False, 'error': 'Παρακαλώ εισάγετε ένα όνομα χρήστη.'}), 400

        # Find the user
        user_to_remove = User.query.filter_by(username=username).first()
        if not user_to_remove:
            return jsonify({'success': False, 'error': 'Ο χρήστης δεν βρέθηκε.'}), 404

        # Cannot remove creator
        if user_to_remove.id == universe.creator_id:
            return jsonify({'success': False, 'error': 'Δεν μπορείτε να αφαιρέσετε τον δημιουργό.'}), 400

        # Find and remove membership
        membership = UniverseMembership.query.filter_by(universe_id=universe_id, user_id=user_to_remove.id).first()
        if not membership:
            return jsonify({'success': False, 'error': 'Ο χρήστης δεν είναι μέλος αυτού του σύμπαντος.'}), 404

        db.session.delete(membership)
        db.session.commit()

        return jsonify({'success': True, 'message': f'Ο χρήστης {username} αφαιρέθηκε από το σύμπαν.'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Σφάλμα κατά την αφαίρεση μέλους.'}), 500

@bp.route('/approve_universe_join_request/<int:notification_id>', methods=['POST'])
@login_required
def approve_universe_join_request(notification_id):
    """Approve a universe join request from notifications."""
    try:
        notification = Notification.query.get_or_404(notification_id)
        if notification.type != 'universe_join_request':
            return jsonify({'success': False, 'error': 'Μη έγκυρο αίτημα.'}), 400
        if notification.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'Μη εξουσιοδοτημένο.'}), 403

        universe = Universe.query.get(notification.related_universe_id)
        if not universe:
            return jsonify({'success': False, 'error': 'Το σύμπαν δεν βρέθηκε.'}), 404
        if universe.creator_id != current_user.id:
            return jsonify({'success': False, 'error': 'Δεν είστε ο δημιουργός.'}), 403

        user_to_add = User.query.get(notification.requester_user_id) if notification.requester_user_id else None
        if not user_to_add:
            for token in re.findall(r'[A-Za-z0-9_]+', notification.message or ''):
                user_to_add = User.query.filter_by(username=token).first()
                if user_to_add:
                    break
        if not user_to_add:
            return jsonify({'success': False, 'error': 'User not found.'}), 404

        existing = UniverseMembership.query.filter_by(
            universe_id=universe.id,
            user_id=user_to_add.id
        ).first()
        if not existing:
            membership = UniverseMembership(
                universe_id=universe.id,
                user_id=user_to_add.id,
                role='member'
            )
            db.session.add(membership)

        # Notify requester
        notify_msg = f'Το αίτημά σας για συμμετοχή στο σύμπαν "{universe.name}" εγκρίθηκε.'
        db.session.add(Notification(
            user_id=user_to_add.id,
            type='universe_join_response',
            message=notify_msg,
            related_universe_id=universe.id
        ))

        notification.read = True
        db.session.commit()
        return jsonify({'success': True, 'message': 'Το αίτημα εγκρίθηκε.'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Σφάλμα κατά την έγκριση.'}), 500

@bp.route('/reject_universe_join_request/<int:notification_id>', methods=['POST'])
@login_required
def reject_universe_join_request(notification_id):
    """Reject a universe join request from notifications."""
    try:
        notification = Notification.query.get_or_404(notification_id)
        if notification.type != 'universe_join_request':
            return jsonify({'success': False, 'error': 'Μη έγκυρο αίτημα.'}), 400
        if notification.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'Μη εξουσιοδοτημένο.'}), 403

        # Notify requester
        user_to_notify = User.query.get(notification.requester_user_id) if notification.requester_user_id else None
        if not user_to_notify:
            for token in re.findall(r'[A-Za-z0-9_]+', notification.message or ''):
                user_to_notify = User.query.filter_by(username=token).first()
                if user_to_notify:
                    break
        if not user_to_notify:
            return jsonify({'success': False, 'error': 'User not found.'}), 404

        universe = Universe.query.get(notification.related_universe_id)
        universe_name = universe.name if universe else 'το σύμπαν'
        notify_msg = f'Το αίτημά σας για συμμετοχή στο σύμπαν "{universe_name}" απορρίφθηκε.'
        db.session.add(Notification(
            user_id=user_to_notify.id,
            type='universe_join_response',
            message=notify_msg,
            related_universe_id=notification.related_universe_id
        ))

        notification.read = True
        db.session.commit()
        return jsonify({'success': True, 'message': 'Το αίτημα απορρίφθηκε.'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Σφάλμα κατά την απόρριψη.'}), 500
