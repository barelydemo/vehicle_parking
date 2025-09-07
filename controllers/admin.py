from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from datetime import datetime


admin_bp = Blueprint('admin', __name__)   

def getModels():
    from app import User, ParkingLot, ParkingSpot, Booking, db
    return User, ParkingLot, ParkingSpot, Booking, db

def is_admin():
    try:
        if 'user_id' not in session:
            return False
    except:
        return False
    UserModel, lot_model, spot_model, booking_model, database = getModels()
    logged_in_user = UserModel.query.get(session['user_id'])
    if logged_in_user:
        return logged_in_user.is_admin
    else:
        return False

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_from_form = request.form['email']
        password_from_form = request.form['password']
        

        UserModel, parking_lot_model, parking_spot_model, booking_model, db_instance = getModels()
        
        admin_user_found = UserModel.query.filter_by(email=email_from_form, is_admin=True).first()
        
        if admin_user_found:
            password_is_correct = admin_user_found.check_password(password_from_form)
            if password_is_correct:
                session['user_id'] = admin_user_found.id
                session['user_type'] = 'admin'
                flash('Admin login successful!', 'success')
                return redirect(url_for('admin.dashboard'))
            else:
                flash('Invalid admin credentials!', 'error')
        else:
            flash('Invalid admin credentials!', 'error')
    
    return render_template('login.html', admin_login=True)

@admin_bp.route('/dashboard')  
def dashboard():
    print("Welcome to admin dashboard") 
    
    if not is_admin():
        print("Admin access denied")
        flash('Admin access denied!', 'error')
        return redirect(url_for('admin.login'))
    
    try:
        user_model, lot_model, spot_model, booking_model, db_obj = getModels()
        parking_lots_list = lot_model.query.all()
        print(f"Found {len(parking_lots_list)} parking lots")
        
        # duplicate
        for current_lot in parking_lots_list:
            spots_count = len(current_lot.spots)
            max_spots = current_lot.max_spots
            print(f"Lot {current_lot.id}: {spots_count}/{max_spots} spots")
            
            if spots_count < max_spots:
                # duplicate issue
                existing_spots = [spot.spot_number for spot in current_lot.spots]
                for spot_number in range(spots_count + 1, max_spots + 1):
                    if spot_number not in existing_spots: 
                        print(f"Creating spot {spot_number}")
                        spot_obj = spot_model(lot_id=current_lot.id, spot_number=spot_number)
                        db_obj.session.add(spot_obj)
                try:
                    db_obj.session.commit()
                except Exception as e:
                    print(f"Error creating spots: {e}")
                    db_obj.session.rollback()
        
        return render_template('admin_dashboard.html', lots=parking_lots_list)
    except Exception as error:
        print(f"Dashboard error: {error}")
        flash('Error loading dashboard', 'error')
        return redirect(url_for('admin.login'))

@admin_bp.route('/users')
def users():
    print("Loading users page")
    
    if not is_admin():
        print("Not admin user")
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    try:
        user_model, lot_model, spot_model, booking_model, db_obj = getModels()
        all_users = user_model.query.filter_by(is_admin=False).all()
        print(f"Found {len(all_users)} regular users")
        return render_template('admin_users.html', users=all_users)
    except Exception as e:
        print(f"Error loading users: {e}")
        flash('Error loading users', 'error')
        return redirect(url_for('admin.dashboard'))

@admin_bp.route('/search')
def search():

    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    UserModel, ParkingLotModel, _, _, _ = getModels()
    what_to_search = request.args.get('q', '') 
    how_to_search = request.args.get('search_by', 'location')
    what_type = request.args.get('search_type', 'parking_lots')
    
    found_lots = []
    found_users = []
    
    if what_to_search:
        if what_type == 'parking_lots':

            if how_to_search == 'location':
                found_lots = ParkingLotModel.query.filter(ParkingLotModel.address.ilike(f'%{what_to_search}%')).all()
            elif how_to_search == 'pin_code':
                found_lots = ParkingLotModel.query.filter(ParkingLotModel.pin_code.startswith(what_to_search)).all()
            elif how_to_search == 'facility_name':
                found_lots = ParkingLotModel.query.filter(ParkingLotModel.name.ilike(f'%{what_to_search}%')).all()
            elif how_to_search == 'price_threshold':
                try:
                    max_price = float(what_to_search)   # convert to number
                    found_lots = ParkingLotModel.query.filter(ParkingLotModel.price_per_hour <= max_price).all()
                except ValueError:
                    found_lots = []   # if conversion fails, empty results
        
        elif what_type == 'customers':
            # searching users/customers
            if how_to_search == 'customer_name':
                found_users = UserModel.query.filter(
                    UserModel.fullname.ilike(f'%{what_to_search}%'),
                    UserModel.is_admin == False    # only regular users not admins
                ).all()
            elif how_to_search == 'email_address':
                found_users = UserModel.query.filter(
                    UserModel.email.ilike(f'%{what_to_search}%'),
                    UserModel.is_admin == False
                ).all()
            elif how_to_search == 'postal_code':
                found_users = UserModel.query.filter(
                    UserModel.pin_code.startswith(what_to_search),
                    UserModel.is_admin == False
                ).all()
            elif how_to_search == 'residential_address':
                found_users = UserModel.query.filter(
                    UserModel.address.ilike(f'%{what_to_search}%'),
                    UserModel.is_admin == False
                ).all()
    
    # send results to template
    return render_template('admin_search.html', 
                         lots=found_lots, 
                         users=found_users,
                         query=what_to_search, 
                         search_by=how_to_search,
                         search_type=what_type)

@admin_bp.route('/summary')
def summary():
    print("Admin summary accessed")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    User, ParkingLot, ParkingSpot, Booking, _ = getModels()
    
    total_lots = ParkingLot.query.count()
    total_spots = ParkingSpot.query.count()
    occupied_spots = ParkingSpot.query.filter_by(is_occupied=True).count()
    available_spots = total_spots - occupied_spots
    total_users = User.query.filter_by(is_admin=False).count()
    active_bookings = Booking.query.filter_by(status='active').count()
    

    # revenue
    completed_bookings = Booking.query.filter_by(status='completed').all()
    total_revenue = sum(booking.total_cost or 0 for booking in completed_bookings)
    
    lot_revenue = {}
    for booking in completed_bookings:
        lot_name = booking.spot.lot.name
        if lot_name not in lot_revenue:
            lot_revenue[lot_name] = 0
        lot_revenue[lot_name] += booking.total_cost or 0
    
    stats = {
        'total_lots': total_lots,
        'total_spots': total_spots,
        'occupied_spots': occupied_spots,
        'available_spots': available_spots,
        'total_users': total_users,
        'active_bookings': active_bookings,
        'total_revenue': round(total_revenue, 2),
        'lot_revenue': lot_revenue
    }
    
    return render_template('admin_summary.html', stats=stats)

@admin_bp.route('/lot/add', methods=['GET', 'POST'])
def add_lot():
    print("Adding new parking lot")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    if request.method == 'POST':
        _, ParkingLot, ParkingSpot, _, db = getModels()
        
        name = request.form['name']
        address = request.form['address']
        pin_code = request.form['pin_code']
        price_per_hour = float(request.form['price_per_hour'])
        max_spots = int(request.form['max_spots'])
        
        lot = ParkingLot(
            name=name,
            address=address,
            pin_code=pin_code,
            price_per_hour=price_per_hour,
            max_spots=max_spots
        )
        
        db.session.add(lot)
        db.session.commit()
        
        # Create parking spots
        for i in range(1, max_spots + 1):
            spot = ParkingSpot(lot_id=lot.id, spot_number=i)
            db.session.add(spot)
        
        db.session.commit()
        flash('Parking lot added successfully!', 'success')
        return redirect(url_for('admin.dashboard'))
    
    return render_template('parking_lot_form.html', mode='add')


# edit krna h
@admin_bp.route('/lot/<int:lot_id>/edit', methods=['GET', 'POST'])
def edit_lot(lot_id):
    print(f"Editing lot {lot_id}")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    _, ParkingLot, ParkingSpot, _, db = getModels()
    lot = ParkingLot.query.get_or_404(lot_id)
    
    if request.method == 'POST':
        lot.name = request.form['name']
        lot.address = request.form['address']
        lot.pin_code = request.form['pin_code']
        lot.price_per_hour = float(request.form['price_per_hour'])
        
        new_max_spots = int(request.form['max_spots'])
        old_max_spots = lot.max_spots
        
        lot.max_spots = new_max_spots
        
        if new_max_spots > old_max_spots:

            for i in range(old_max_spots + 1, new_max_spots + 1):
                spot = ParkingSpot(lot_id=lot.id, spot_number=i)
                db.session.add(spot)
        elif new_max_spots < old_max_spots:

            excess_spots = ParkingSpot.query.filter(
                ParkingSpot.lot_id == lot_id,
                ParkingSpot.spot_number > new_max_spots,
                ParkingSpot.is_occupied == False
            ).all()
            for spot in excess_spots:
                db.session.delete(spot)
        
        db.session.commit()
        flash('Parking lot updated successfully!', 'success')
        return redirect(url_for('admin.dashboard'))
    
    return render_template('parking_lot_form.html', lot=lot, mode='edit')


# delete krna h (incomplete)
@admin_bp.route('/lot/<int:lot_id>/delete')
def delete_lot(lot_id):

    print(f"Deleting lot {lot_id}")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    _, ParkingLot, ParkingSpot, _, db = getModels()
    lot = ParkingLot.query.get_or_404(lot_id)
    

    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot_id, is_occupied=True).count()
    if occupied_spots > 0:
        flash('Cannot delete parking lot with occupied spots!', 'error')
        return redirect(url_for('admin.dashboard'))
    
    db.session.delete(lot)
    db.session.commit()
    flash('Parking lot deleted successfully!', 'success')
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/spot/<int:spot_id>')
def spot_details(spot_id):
    print(f"Viewing spot {spot_id}")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    _, _, ParkingSpot, Booking, _ = getModels()
    spot = ParkingSpot.query.get_or_404(spot_id)
    current_booking = None
    
    if spot.is_occupied and spot.current_booking_id:
        current_booking = Booking.query.get(spot.current_booking_id)
    
    return render_template('spot_details.html', spot=spot, current_booking=current_booking)

# particular spot delete (bug - occupied spot bhi delete ho rhe h)
@admin_bp.route('/spot/<int:spot_id>/delete')
def delete_spot(spot_id):
    print(f"Deleting spot {spot_id}")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    try:
        user_model, lot_model, spot_model, booking_model, db_obj = getModels()
        target_spot = spot_model.query.get_or_404(spot_id) 
        
        # occupied spot - fix
        if target_spot.is_occupied:
            print("Cannot delete occupied spot")
            flash('Cannot delete occupied parking spot!', 'error')
            return redirect(url_for('admin.dashboard'))
        
        original_lot_id = target_spot.lot_id
        print(f"Deleting spot from lot {original_lot_id}")
        

        db_obj.session.delete(target_spot)
        db_obj.session.commit()
        print("Spot deleted successfully")
        
        flash('Parking spot deleted successfully!', 'success')
        return redirect(url_for('admin.dashboard'))
    except Exception as e:
        print(f"Error deleting spot: {e}")
        flash('Error deleting spot', 'error')
        return redirect(url_for('admin.dashboard'))

@admin_bp.route('/profile', methods=['GET', 'POST'])
def edit_profile():

    print("Admin profile accessed")
    
    if not is_admin():
        flash('Admin access required!', 'error')
        return redirect(url_for('admin.login'))
    
    User, _, _, _, db = getModels()
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.fullname = request.form['fullname']
        user.email = request.form['email']
        user.address = request.form['address']
        user.pin_code = request.form['pin_code']
        
        # password update
        new_password = request.form.get('new_password')
        if new_password:
            from werkzeug.security import generate_password_hash
            user.password = generate_password_hash(new_password)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('admin.dashboard'))
    
    return render_template('admin_profile.html', user=user)