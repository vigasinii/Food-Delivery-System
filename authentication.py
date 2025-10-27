import streamlit as st
import hashlib
import time
import uuid
from datetime import datetime
from typing import Dict, Any, Tuple, Optional
from qdrant_manager import get_qdrant_manager

def hash_password(password: str) -> str:
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return hash_password(password) == hashed

def validate_email(email: str) -> bool:
    """Basic email validation"""
    return '@' in email and '.' in email.split('@')[1]

def validate_phone(phone: str) -> bool:
    """Basic phone validation"""
    # Remove spaces, hyphens, and plus signs
    clean_phone = phone.replace(' ', '').replace('-', '').replace('+', '')
    return len(clean_phone) >= 10 and clean_phone.isdigit()

def authenticate_user(email: str, password: str, user_type: str) -> Tuple[bool, Optional[str]]:
    """Authenticate user against Qdrant database"""
    try:
        db = get_qdrant_manager()
        
        # Clean inputs
        email = email.lower().strip()
        password = password.strip()
        
        # Handle admin login
        if user_type == 'admin':
            if email == 'admin@fooddelivery.com' and password == 'admin123':
                return True, 'admin'
            return False, None
        
        # Map user types to collections
        collection_map = {
            'customer': 'users',
            'restaurant': 'restaurants', 
            'delivery_agent': 'delivery_agents'
        }
        
        collection_name = collection_map.get(user_type)
        if not collection_name:
            return False, None
        
        # Search for user by email
        users = db.get_data_by_filter(collection_name, {'email': email})
        
        if not users:
            return False, None
        
        user = users[0]  # Should be unique by email
        stored_password = user.get('password', '')
        user_id = user.get('id')
        user_status = user.get('status', 'active')
        
        # Validate user data
        if not user_id or not stored_password:
            return False, None
        
        # Check account status
        valid_statuses = ['active', 'available'] if user_type != 'restaurant' else ['active', 'pending']
        if user_status not in valid_statuses:
            return False, None
        
        # Verify password (try both hashed and plain text for backward compatibility)
        if verify_password(password, stored_password) or password == stored_password:
            return True, user_id
        
        return False, None
        
    except Exception as e:
        st.error(f"Authentication error: {str(e)}")
        return False, None

def register_user(name: str, email: str, password: str, phone: str, user_type: str, 
                 address: str = None, cuisine: str = None, vehicle_type: str = None) -> str:
    """Register new user in Qdrant database"""
    try:
        db = get_qdrant_manager()
        
        # Input validation
        if not all([name.strip(), email.strip(), password.strip(), phone.strip()]):
            raise ValueError("All required fields must be filled")
        
        if not validate_email(email):
            raise ValueError("Please enter a valid email address")
        
        if not validate_phone(phone):
            raise ValueError("Please enter a valid phone number (min 10 digits)")
        
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters long")
        
        collection_map = {
            'customer': 'users',
            'restaurant': 'restaurants',
            'delivery_agent': 'delivery_agents'
        }
        
        collection_name = collection_map.get(user_type)
        if not collection_name:
            raise ValueError("Invalid user type")
        
        # Check if email already exists across all collections
        for coll_name in collection_map.values():
            existing = db.get_data_by_filter(coll_name, {'email': email.lower().strip()})
            if existing:
                raise ValueError("Email already registered")
        
        # Create base user data
        user_data = {
            'name': name.strip(),
            'email': email.lower().strip(),
            'password': hash_password(password),
            'phone': phone.strip(),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Add type-specific fields
        if user_type == 'customer':
            user_data.update({
                'address': address.strip() if address else '',
                'total_orders': 0,
                'status': 'active',
                'loyalty_points': 0
            })
        elif user_type == 'restaurant':
            user_data.update({
                'address': address.strip() if address else '',
                'cuisine_type': cuisine or 'Multi-Cuisine',
                'rating': 0.0,
                'total_ratings': 0,
                'status': 'pending',  # Requires admin approval
                'total_orders': 0,
                'description': '',
                'is_active': False,
                'opening_hours': {
                    'monday': {'open': '09:00', 'close': '22:00', 'is_open': True},
                    'tuesday': {'open': '09:00', 'close': '22:00', 'is_open': True},
                    'wednesday': {'open': '09:00', 'close': '22:00', 'is_open': True},
                    'thursday': {'open': '09:00', 'close': '22:00', 'is_open': True},
                    'friday': {'open': '09:00', 'close': '22:00', 'is_open': True},
                    'saturday': {'open': '09:00', 'close': '22:00', 'is_open': True},
                    'sunday': {'open': '09:00', 'close': '22:00', 'is_open': True}
                }
            })
        elif user_type == 'delivery_agent':
            user_data.update({
                'status': 'available',
                'rating': 0.0,
                'total_ratings': 0,
                'total_deliveries': 0,
                'earnings': 0.0,
                'vehicle_type': vehicle_type or 'bike',
                'is_verified': False,
                'current_location': None
            })
        
        # Insert user into database
        user_id = db.insert_data(collection_name, user_data)
        
        if not user_id:
            raise ValueError("Failed to create user account")
        
        return user_id
        
    except Exception as e:
        raise ValueError(f"Registration failed: {str(e)}")

def create_demo_data():
    """Create comprehensive demo data for testing"""
    try:
        db = get_qdrant_manager()
        
        demo_data = [
            {
                'collection': 'users',
                'email': 'john.doe@customer.com',
                'data': {
                    'name': 'John Doe',
                    'email': 'john.doe@customer.com',
                    'password': hash_password('customer123'),
                    'phone': '+91-9876543210',
                    'address': '123 Customer Street, Mumbai, Maharashtra',
                    'total_orders': 15,
                    'status': 'active',
                    'loyalty_points': 150,
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }
            },
            {
                'collection': 'restaurants',
                'email': 'pizza.palace@restaurant.com',
                'data': {
                    'name': 'Pizza Palace',
                    'email': 'pizza.palace@restaurant.com',
                    'password': hash_password('restaurant123'),
                    'phone': '+91-9876543211',
                    'address': '456 Food Court, Delhi, NCR',
                    'cuisine_type': 'Italian',
                    'rating': 4.5,
                    'total_ratings': 120,
                    'status': 'active',
                    'total_orders': 450,
                    'description': 'Authentic Italian pizzas with fresh ingredients',
                    'is_active': True,
                    'opening_hours': {
                        'monday': {'open': '11:00', 'close': '23:00', 'is_open': True},
                        'tuesday': {'open': '11:00', 'close': '23:00', 'is_open': True},
                        'wednesday': {'open': '11:00', 'close': '23:00', 'is_open': True},
                        'thursday': {'open': '11:00', 'close': '23:00', 'is_open': True},
                        'friday': {'open': '11:00', 'close': '23:00', 'is_open': True},
                        'saturday': {'open': '11:00', 'close': '23:00', 'is_open': True},
                        'sunday': {'open': '11:00', 'close': '23:00', 'is_open': True}
                    },
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }
            },
            {
                'collection': 'delivery_agents',
                'email': 'rajesh.delivery@agent.com',
                'data': {
                    'name': 'Rajesh Kumar',
                    'email': 'rajesh.delivery@agent.com',
                    'password': hash_password('delivery123'),
                    'phone': '+91-9876543212',
                    'status': 'available',
                    'rating': 4.8,
                    'total_ratings': 95,
                    'total_deliveries': 200,
                    'earnings': 15000.0,
                    'vehicle_type': 'motorcycle',
                    'is_verified': True,
                    'current_location': None,
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }
            },
            {
                'collection': 'restaurants',
                'email': 'spice.garden@restaurant.com',
                'data': {
                    'name': 'Spice Garden',
                    'email': 'spice.garden@restaurant.com',
                    'password': hash_password('restaurant123'),
                    'phone': '+91-9876543213',
                    'address': '789 Spice Street, Bangalore, Karnataka',
                    'cuisine_type': 'Indian',
                    'rating': 4.2,
                    'total_ratings': 80,
                    'status': 'active',
                    'total_orders': 320,
                    'description': 'Traditional Indian cuisine with authentic spices',
                    'is_active': True,
                    'opening_hours': {
                        'monday': {'open': '12:00', 'close': '22:30', 'is_open': True},
                        'tuesday': {'open': '12:00', 'close': '22:30', 'is_open': True},
                        'wednesday': {'open': '12:00', 'close': '22:30', 'is_open': True},
                        'thursday': {'open': '12:00', 'close': '22:30', 'is_open': True},
                        'friday': {'open': '12:00', 'close': '22:30', 'is_open': True},
                        'saturday': {'open': '12:00', 'close': '22:30', 'is_open': True},
                        'sunday': {'open': '12:00', 'close': '22:30', 'is_open': False}
                    },
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat()
                }
            }
        ]
        
        created_count = 0
        for item in demo_data:
            # Check if user already exists
            existing = db.get_data_by_filter(item['collection'], {'email': item['email']})
            if not existing:
                user_id = db.insert_data(item['collection'], item['data'])
                if user_id:
                    created_count += 1
                    st.success(f"Created demo {item['collection'][:-1]}: {item['data']['name']}")
        
        if created_count > 0:
            st.success(f"Successfully created {created_count} demo accounts!")
        else:
            st.info("Demo accounts already exist")
        
    except Exception as e:
        st.error(f"Error creating demo data: {str(e)}")

def clear_all_data():
    """Clear all data from collections"""
    try:
        db = get_qdrant_manager()
        collections = ['users', 'restaurants', 'delivery_agents', 'orders', 'menu_items', 'reviews']
        
        total_deleted = 0
        for collection in collections:
            try:
                all_records = db.get_data_by_filter(collection, {})
                for record in all_records:
                    if db.delete_data(collection, record['id']):
                        total_deleted += 1
                st.success(f"Cleared {collection}: {len(all_records)} records")
            except Exception as e:
                st.warning(f"Error clearing {collection}: {str(e)}")
        
        st.success(f"Total records deleted: {total_deleted}")
        
    except Exception as e:
        st.error(f"Error clearing data: {str(e)}")



def login():
    """Main authentication page with enhanced UI and functionality"""
    
    # Custom CSS for modern styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        color: #ff6b6b;
        font-size: 3rem;
        margin-bottom: 1rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    
    .sub-header {
        text-align: center;
        color: #666;
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    
    .demo-credentials {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        margin: 20px 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.1);
    }
    
    .demo-credentials h4 {
        margin-top: 0;
        color: #fff;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #ff6b6b 0%, #ff4757 100%);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 12px 24px;
        font-weight: bold;
        font-size: 14px;
        transition: all 0.3s ease;
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.3);
    }
    
    .status-card {
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    
    .success-card {
        background-color: #d4edda;
        border-left: 5px solid #28a745;
    }
    
    .error-card {
        background-color: #f8d7da;
        border-left: 5px solid #dc3545;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Main header
    st.markdown('<h1 class="main-header">🍕 Food Delivery System</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Your favorite meals, delivered fast</p>', unsafe_allow_html=True)
    st.markdown("---")
    
   
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🎭 Create Demo Data", help="Create sample accounts for testing"):
            with st.spinner("Creating demo accounts..."):
                create_demo_data()
    
   
    
    with col3:
        if st.button("🧹 Clear All Data", help="Delete all data (use carefully)"):
            if st.button("⚠️ Confirm Delete", key="confirm_delete"):
                with st.spinner("Clearing database..."):
                    clear_all_data()
                    st.rerun()
    
    with col4:
        if st.button("🔄 Refresh Page"):
            st.rerun()
    
  
    st.markdown("---")
    
    # Main authentication interface
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        login_interface()
    
    with tab2:
        registration_interface()
    
    # Demo credentials box
    st.markdown("""
    <div class="demo-credentials">
        <h4>💡 Demo Credentials</h4>
        <strong>Admin:</strong> admin@fooddelivery.com / admin123<br><br>
        <strong>Customer:</strong> john.doe@customer.com / customer123<br><br>
        <strong>Restaurant:</strong> pizza.palace@restaurant.com / restaurant123<br><br>
        <strong>Delivery Agent:</strong> rajesh.delivery@agent.com / delivery123
    </div>
    """, unsafe_allow_html=True)

def login_interface():
    """Login interface"""
    st.subheader("Sign In to Your Account")
    
    # User type selection
    user_type_options = {
        "👤 Customer": "customer",
        "🏪 Restaurant": "restaurant", 
        "🚚 Delivery Agent": "delivery_agent",
        "👨‍💼 Admin": "admin"
    }
    
    col1, col2 = st.columns([1, 2])
    with col1:
        selected_display = st.selectbox(
            "Login as", 
            list(user_type_options.keys()),
            key="login_user_type"
        )
        user_type = user_type_options[selected_display]
    
    # Login form
    col1, col2 = st.columns(2)
    with col1:
        email = st.text_input("📧 Email Address", placeholder="Enter your email", key="login_email")
    with col2:
        password = st.text_input("🔒 Password", type="password", placeholder="Enter your password", key="login_password")
    
    # Login button
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        login_clicked = st.button("🚀 Login", type="primary", use_container_width=True)
    with col2:
        demo_login = st.button("🎯 Demo Login", use_container_width=True)
    
    # Handle login
    if login_clicked:
        if not email or not password:
            st.error("Please enter both email and password")
        else:
            with st.spinner("Authenticating..."):
                time.sleep(0.5)  # Better UX
                success, user_id = authenticate_user(email, password, user_type)
            
            if success:
                st.session_state.current_user = user_id
                st.session_state.user_type = user_type
                st.session_state.user_email = email
                st.success("✅ Login successful! Redirecting...")
                st.balloons()
                time.sleep(1)
                st.rerun()
            else:
                st.error("❌ Invalid credentials or account not found")
    
    # Demo login with predefined credentials
    if demo_login:
        demo_credentials = {
            'customer': ('john.doe@customer.com', 'customer123'),
            'restaurant': ('pizza.palace@restaurant.com', 'restaurant123'),
            'delivery_agent': ('rajesh.delivery@agent.com', 'delivery123'),
            'admin': ('admin@fooddelivery.com', 'admin123')
        }
        
        if user_type in demo_credentials:
            demo_email, demo_password = demo_credentials[user_type]
            with st.spinner(f"Logging in as demo {user_type}..."):
                success, user_id = authenticate_user(demo_email, demo_password, user_type)
            
            if success:
                st.session_state.current_user = user_id
                st.session_state.user_type = user_type
                st.session_state.user_email = demo_email
                st.success(f"✅ Demo login successful as {user_type}!")
                st.balloons()
                time.sleep(1)
                st.rerun()
            else:
                st.error("❌ Demo account not found. Please create demo data first.")

def registration_interface():
    """Registration interface"""
    st.subheader("Create New Account")
    
    # Registration type selection
    reg_type_options = {
        "👤 Customer": "customer",
        "🏪 Restaurant": "restaurant",
        "🚚 Delivery Agent": "delivery_agent"
    }
    
    selected_reg_display = st.selectbox(
        "Register as", 
        list(reg_type_options.keys()),
        key="reg_user_type"
    )
    reg_type = reg_type_options[selected_reg_display]
    
    # Registration form
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("👤 Full Name*", placeholder="Enter your full name", key="reg_name")
        email = st.text_input("📧 Email Address*", placeholder="Enter your email", key="reg_email")
        password = st.text_input("🔒 Password*", type="password", placeholder="Min 6 characters", key="reg_password")
    
    with col2:
        phone = st.text_input("📱 Phone Number*", placeholder="+91-XXXXXXXXXX", key="reg_phone")
        confirm_password = st.text_input("🔒 Confirm Password*", type="password", placeholder="Re-enter password", key="reg_confirm_password")
        
        # Type-specific fields
        if reg_type == 'delivery_agent':
            vehicle_options = ["bike", "motorcycle", "bicycle", "scooter", "car"]
            vehicle_type = st.selectbox("🏍️ Vehicle Type", vehicle_options, key="reg_vehicle")
        else:
            vehicle_type = None
    
    # Additional fields based on user type
    if reg_type in ["customer", "restaurant"]:
        address = st.text_area("🏠 Address", placeholder="Enter your complete address", key="reg_address")
    else:
        address = None
    
    if reg_type == "restaurant":
        cuisine_options = [
            "Italian", "Chinese", "Indian", "American", "Mexican", 
            "Thai", "Japanese", "Mediterranean", "Fast Food", "Desserts",
            "Multi-Cuisine", "Continental", "Korean", "Vietnamese"
        ]
        cuisine = st.selectbox("🍽️ Cuisine Type", cuisine_options, key="reg_cuisine")
    else:
        cuisine = None
    
    # Registration button
    if st.button("✨ Create Account", type="primary", use_container_width=True):
        # Basic validation
        if not all([name, email, password, confirm_password, phone]):
            st.error("⚠️ Please fill all required fields marked with *")
        elif password != confirm_password:
            st.error("❌ Passwords do not match")
        elif len(password) < 6:
            st.error("⚠️ Password must be at least 6 characters long")
        elif not validate_email(email):
            st.error("⚠️ Please enter a valid email address")
        elif not validate_phone(phone):
            st.error("⚠️ Please enter a valid phone number")
        else:
            try:
                with st.spinner("Creating your account..."):
                    time.sleep(1)  # Better UX
                    user_id = register_user(
                        name, email, password, phone, reg_type,
                        address, cuisine, vehicle_type
                    )
                
                st.success("🎉 Registration successful!")
                
                if reg_type == 'restaurant':
                    st.info("ℹ️ Your restaurant account is pending approval. You'll receive confirmation once approved.")
                else:
                    st.info("ℹ️ You can now login with your credentials")
                
                st.balloons()
                time.sleep(2)
                st.rerun()
                
            except ValueError as e:
                st.error(f"❌ {str(e)}")
            except Exception as e:
                st.error(f"❌ Registration failed: {str(e)}")

# Initialize session state
def init_session_state():
    """Initialize session state variables"""
    if 'current_user' not in st.session_state:
        st.session_state.current_user = None
    if 'user_type' not in st.session_state:
        st.session_state.user_type = None
    if 'user_email' not in st.session_state:
        st.session_state.user_email = None
    if 'cart' not in st.session_state:
        st.session_state.cart = {}
    if 'show_db' not in st.session_state:
        st.session_state.show_db = False

# Main function to be called from your main app
def main():
    """Main function for authentication"""
    init_session_state()
    
    # If user is not logged in, show authentication page
    if not st.session_state.current_user:
        login()
        return False
    
    return True
