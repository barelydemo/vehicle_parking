from datetime import datetime
from werkzeug.security import check_password_hash


# admin -> superuser, only one
# hardcoded email and password - no schema

def create_models(db):

    class User(db.Model):
        __tablename__ = 'user'
        id = db.Column(db.Integer, primary_key=True)
        email = db.Column(db.String(120), unique=True, nullable=False)
        password = db.Column(db.String(256), nullable=False)
        fullname = db.Column(db.String(100), nullable=False)
        address = db.Column(db.Text, nullable=False)
        pin_code = db.Column(db.String(10), nullable=False)
        is_admin = db.Column(db.Boolean, default=False)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        

        bookings = db.relationship('Booking', backref='user', lazy=True, cascade='all, delete-orphan')
        
        def check_password(self, password):
            return check_password_hash(self.password, password)
        
        def __repr__(self):
            return f'<User {self.email}>'

    class ParkingLot(db.Model):
        __tablename__ = 'parking_lot'
        id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String(100), nullable=False)
        address = db.Column(db.Text, nullable=False)
        pin_code = db.Column(db.String(10), nullable=False)
        price_per_hour = db.Column(db.Float, nullable=False)
        max_spots = db.Column(db.Integer, nullable=False)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)

        spots = db.relationship('ParkingSpot', backref='lot', lazy=True, cascade='all, delete-orphan')
        
        @property
        def occupied_spots(self):
            return len([spot for spot in self.spots if spot.is_occupied])
        
        @property
        def available_spots(self):
            return self.max_spots - self.occupied_spots
        
        def __repr__(self):
            return f'<ParkingLot {self.name}>'

    class ParkingSpot(db.Model):
        __tablename__ = 'parking_spot'
        id = db.Column(db.Integer, primary_key=True)
        lot_id = db.Column(db.Integer, db.ForeignKey('parking_lot.id'), nullable=False)
        spot_number = db.Column(db.Integer, nullable=False)
        is_occupied = db.Column(db.Boolean, default=False) # False - A - available, True - O - occupied
        
        current_booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=True)
        bookings = db.relationship('Booking', backref='spot', lazy=True, foreign_keys='Booking.spot_id')
        
        def __repr__(self):
            return f'<ParkingSpot {self.lot.name}-{self.spot_number}>'

    class Booking(db.Model):
        __tablename__ = 'booking'
        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
        spot_id = db.Column(db.Integer, db.ForeignKey('parking_spot.id'), nullable=False)
        vehicle_number = db.Column(db.String(20), nullable=False)
        start_time = db.Column(db.DateTime, default=datetime.utcnow)
        end_time = db.Column(db.DateTime, nullable=True)
        total_cost = db.Column(db.Float, nullable=True)
        status = db.Column(db.String(20), default='active')  # A - active, C - completed
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        @property
        def duration_hours(self):
            if self.end_time:
                duration = self.end_time - self.start_time
                return round(duration.total_seconds() / 3600, 2)
            return 0
        
        @property
        def estimated_cost(self):
            if self.end_time:
                return round(self.duration_hours * self.spot.lot.price_per_hour, 2)
            return 0
        
        def __repr__(self):
            return f'<Booking {self.vehicle_number} at {self.spot.lot.name}>'

    return User, ParkingLot, ParkingSpot, Booking