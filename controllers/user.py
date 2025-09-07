from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime


user_bp = Blueprint('user', __name__)



def getAppmodels():
    from app import User, ParkingLot, ParkingSpot, Booking, db
    return User, ParkingLot, ParkingSpot, Booking, db

def is_user_logged_in():
    try:
        if 'user_id' not in session:
            return False
        
        user_model, lot_model, spot_model, booking_model, db_obj = getAppmodels()
        current_user_obj = user_model.query.get(session['user_id'])
        
        if current_user_obj:
            if not current_user_obj.is_admin:
                return True
            else:
                return False
        else:
            return False
    except Exception as e:
        print(f"Error checking user: {e}")
        return False

@user_bp.route('/register', methods=['POST'])
def register():
    print("Registration started")
    

    Email_Value = request.form.get('email', '')
    Password_Value = request.form.get('password', '')
    Name_Value = request.form.get('fullname', '')
    Address_Value = request.form.get('address', '')
    Pincode_Value = request.form.get('pin_code', '')
    
    print(f"Registration attempt for: {Email_Value}")
    
    try:
        user_model, lot_model, spot_model, booking_model, db_instance = getAppmodels()
        
        user_exists = user_model.query.filter_by(email=Email_Value).first()
        if user_exists:
            print("User already exists")
            flash('Email already registered!', 'error')  # flsh message here
            return redirect(url_for('register'))
        
        # password hashing - encryption ke liye
        try:
            hashed_password = generate_password_hash(Password_Value)
        except:
            hashed_password = generate_password_hash(Password_Value)
        print("Password encrypted successfully")
        


        user_object = user_model(
            email=Email_Value,
            password=hashed_password,
            fullname=Name_Value,
            address=Address_Value,
            pin_code=Pincode_Value,
            is_admin=False
        )
        
        db_instance.session.add(user_object)
        db_instance.session.commit()
        print("User created successfully")
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('index'))
        
    except Exception as registration_error:
        print(f"Registration failed: {registration_error}")
        flash('Registration failed. Please try again.', 'error')
        return redirect(url_for('index'))

@user_bp.route('/login', methods=['POST'])
def login():
    print("User login attempt")
    
    User_Email = request.form.get('email', '')
    User_Pass = request.form.get('password', '')
    
    try:
        user_model, lot_model, spot_model, booking_model, db_obj = getAppmodels()
        found_user = user_model.query.filter_by(email=User_Email, is_admin=False).first()
        
        if found_user and found_user.check_password(User_Pass):
            session['user_id'] = found_user.id
            session['user_type'] = 'user'
            print("Login successful")
            flash('Login successful!', 'success')
            return redirect(url_for('user.dashboard'))
        else:
            print("Invalid login credentials")
            flash('Invalid credentials!', 'error')
            return redirect(url_for('index'))
    except Exception as login_error:
        print(f"Login error: {login_error}")
        flash('Login failed. Please try again.', 'error')
        return redirect(url_for('index'))

@user_bp.route('/dashboard')
def dashboard():
    print("User dashboard accessed")
    
    if not is_user_logged_in():
        print("User not logged in")
        flash('Please login to access dashboard!', 'error')
        return redirect(url_for('index'))
    
    try:
        User, _, _, Booking, _ = getAppmodels()
        user = User.query.get(session['user_id'])
        bookings = Booking.query.filter_by(user_id=user.id).order_by(Booking.created_at.desc()).all()
        
        return render_template('user_dashboard.html', user=user, bookings=bookings)
    except Exception as dashboard_error:
        print(f"Dashboard error: {dashboard_error}")
        flash('Error loading dashboard', 'error')
        return redirect(url_for('index'))

@user_bp.route('/search')
def search():
    print("User search accessed")
    
    if not is_user_logged_in():
        flash('Please login to search parking!', 'error')
        return redirect(url_for('index'))
    
    _, ParkingLot, _, _, _ = getAppmodels()
    query = request.args.get('q', '')
    search_by = request.args.get('search_by', 'location')
    
    lots = []
    if query:
        if search_by == 'location':
            lots = ParkingLot.query.filter(ParkingLot.address.contains(query)).all()
        elif search_by == 'pin_code':
            lots = ParkingLot.query.filter(ParkingLot.pin_code.contains(query)).all()
        elif search_by == 'name':
            lots = ParkingLot.query.filter(ParkingLot.name.contains(query)).all()
    

    available_lots = []
    for lot in lots:
        if lot.available_spots > 0:
            available_lots.append(lot)
    
    return render_template('user_search.html', lots=available_lots, query=query, search_by=search_by)

@user_bp.route('/summary')
def summary():
    print("User summary accessed")
    
    if not is_user_logged_in():
        flash('Please login to view summary!', 'error')
        return redirect(url_for('index'))
    
    User, _, _, Booking, _ = getAppmodels()
    user = User.query.get(session['user_id'])
    
    total_bookings = Booking.query.filter_by(user_id=user.id).count()
    active_bookings = Booking.query.filter_by(user_id=user.id, status='active').count()
    completed_bookings = Booking.query.filter_by(user_id=user.id, status='completed').count()
    

    completed_booking_records = Booking.query.filter_by(user_id=user.id, status='completed').all()
    total_spent = sum(booking.total_cost or 0 for booking in completed_booking_records)
    
    stats = {
        'total_bookings': total_bookings,
        'active_bookings': active_bookings,
        'completed_bookings': completed_bookings,
        'total_spent': round(total_spent, 2)
    }
    
    return render_template('user_summary.html', stats=stats)

@user_bp.route('/book/<int:lot_id>')
def book_spot_form(lot_id):
    print(f"Booking form for lot {lot_id}")
    
    if not is_user_logged_in():
        flash('Please login to book parking!', 'error')
        return redirect(url_for('index'))
    
    _, ParkingLot, ParkingSpot, _, _ = getAppmodels()
    lot = ParkingLot.query.get_or_404(lot_id)
    available_spots = ParkingSpot.query.filter_by(lot_id=lot_id, is_occupied=False).all()
    
    if not available_spots:
        flash('No available spots in this parking lot!', 'error')
        return redirect(url_for('user.search'))
    
    return render_template('book_spot.html', lot=lot, available_spots=available_spots)

@user_bp.route('/book', methods=['POST'])
def book_spot():
    print("Processing booking")
    
    if not is_user_logged_in():
        flash('Please login to book parking!', 'error')
        return redirect(url_for('index'))
    
    _, _, ParkingSpot, Booking, db = getAppmodels()
    spot_id = int(request.form['spot_id'])
    vehicle_number = request.form['vehicle_number']
    
    spot = ParkingSpot.query.get_or_404(spot_id)
    
    if spot.is_occupied:
        flash('Parking spot is already occupied!', 'error')
        return redirect(url_for('user.search'))
    
    booking = Booking(
        user_id=session['user_id'],
        spot_id=spot_id,
        vehicle_number=vehicle_number,
        status='active'
    )
    
    db.session.add(booking)
    db.session.commit()
    

    spot.is_occupied = True
    spot.current_booking_id = booking.id
    db.session.commit()
    
    flash('Parking spot booked successfully!', 'success')
    return redirect(url_for('user.dashboard'))

@user_bp.route('/release/<int:booking_id>')
def release_form(booking_id):
    print(f"Release form for booking {booking_id}")
    
    if not is_user_logged_in():
        flash('Please login!', 'error')
        return redirect(url_for('index'))
    
    _, _, _, Booking, _ = getAppmodels()
    booking = Booking.query.get_or_404(booking_id)
    

    if booking.user_id != session['user_id']:
        flash('Unauthorized access!', 'error')
        return redirect(url_for('user.dashboard'))
    
    return render_template('release_spot.html', booking=booking)

@user_bp.route('/release', methods=['POST'])
def release_spot():
    print("Processing spot release")
    
    if not is_user_logged_in():
        flash('Please login!', 'error')
        return redirect(url_for('index'))
    
    _, _, _, Booking, db = getAppmodels()
    booking_id = int(request.form['booking_id'])
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.user_id != session['user_id']:
        flash('Unauthorized access!', 'error')
        return redirect(url_for('user.dashboard'))
    

    booking.end_time = datetime.utcnow()
    duration_hours = max(1, booking.duration_hours)  # Minimum 1 hour charge
    booking.total_cost = round(duration_hours * booking.spot.lot.price_per_hour, 2)
    booking.status = 'completed'
    

    spot = booking.spot
    spot.is_occupied = False
    spot.current_booking_id = None
    
    db.session.commit()
    
    flash(f'Parking spot released! Total cost: ₹{booking.total_cost}', 'success')
    return redirect(url_for('user.dashboard'))

@user_bp.route('/profile', methods=['GET', 'POST'])
def edit_profile():
    print("User profile accessed")
    
    if not is_user_logged_in():
        flash('Please login!', 'error')
        return redirect(url_for('index'))
    
    User, _, _, _, db = getAppmodels()
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.fullname = request.form['fullname']
        user.email = request.form['email']
        user.address = request.form['address']
        user.pin_code = request.form['pin_code']
        
        new_password = request.form.get('new_password')
        if new_password:
            user.password = generate_password_hash(new_password)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user.dashboard'))
    
    return render_template('user_profile.html', user=user)