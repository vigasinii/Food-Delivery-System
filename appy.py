import streamlit as st
from authentication import main as auth_main, init_session_state
from admin import admin_dashboard

# Page configuration - Must be first Streamlit command
st.set_page_config(
    page_title="Food Delivery System",
    page_icon="🍔",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for the entire application
st.markdown("""
<style>
/* Main content area */
.main {
    padding: 1rem;
}

/* Metrics styling */
.stMetric {
    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    padding: 1rem;
    border-radius: 10px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

/* Button styling */
.stButton > button {
    transition: all 0.3s ease;
    border-radius: 8px;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}

/* Sidebar styling */
.css-1d391kg {
    background-color: #f8f9fa;
}

/* Expander styling */
.streamlit-expanderHeader {
    background-color: #f8f9fa;
    border-radius: 8px;
}

/* Card styling for content */
.user-info-card {
    background: white;
    padding: 1.5rem;
    border-radius: 10px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    margin: 1rem 0;
}

/* Success/Error messages */
.stSuccess {
    background-color: #d4edda;
    border-left: 4px solid #28a745;
    border-radius: 8px;
}

.stError {
    background-color: #f8d7da;
    border-left: 4px solid #dc3545;
    border-radius: 8px;
}

.stWarning {
    background-color: #fff3cd;
    border-left: 4px solid #ffc107;
    border-radius: 8px;
}

.stInfo {
    background-color: #d1ecf1;
    border-left: 4px solid #17a2b8;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
init_session_state()


def customer_dashboard():
    """Customer dashboard - Browse and order food"""
    from qdrant_manager import get_qdrant_manager
    from datetime import datetime
    import time
    
    st.title("🍔 Customer Dashboard")
    st.write(f"**Welcome back, {st.session_state.user_email}!**")
    
    db = get_qdrant_manager()
    
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox("Go to", [
        "🏪 Browse Restaurants",
        "🛒 My Cart", 
        "📦 My Orders",
        "👤 My Profile"
    ])
    
    if page == "🏪 Browse Restaurants":
        st.subheader("🏪 Available Restaurants")
        
        restaurants = db.get_data_by_filter('restaurants', {'status': 'active'})
        
        if not restaurants:
            st.info("📭 No restaurants available right now. Check back soon!")
            return
        
        # Search and filter
        col1, col2 = st.columns([2, 1])
        with col1:
            search = st.text_input("🔍 Search", placeholder="Search by name or cuisine")
        with col2:
            cuisines = ["All"] + list(set([r.get('cuisine_type', 'All') for r in restaurants]))
            cuisine_filter = st.selectbox("🍽️ Filter by Cuisine", cuisines)
        
        # Apply filters
        filtered = restaurants
        if search:
            filtered = [r for r in filtered if search.lower() in r.get('name', '').lower() 
                       or search.lower() in r.get('cuisine_type', '').lower()]
        if cuisine_filter != "All":
            filtered = [r for r in filtered if r.get('cuisine_type') == cuisine_filter]
        
        st.write(f"📊 Showing {len(filtered)} restaurants")
        
        # Display restaurants
        for restaurant in filtered:
            with st.expander(f"🏪 {restaurant['name']} - ⭐ {restaurant.get('rating', 0):.1f}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**🍽️ Cuisine:** {restaurant.get('cuisine_type', 'N/A')}")
                    st.write(f"**📍 Address:** {restaurant.get('address', 'N/A')}")
                    st.write(f"**📱 Phone:** {restaurant.get('phone', 'N/A')}")
                with col2:
                    st.write(f"**⭐ Rating:** {restaurant.get('rating', 0):.1f}")
                    st.write(f"**📦 Orders:** {restaurant.get('total_orders', 0)}")
                    if restaurant.get('is_active'):
                        st.success("🟢 Open Now")
                    else:
                        st.error("🔴 Closed")
                
                st.info("💡 Menu items feature coming soon! Contact restaurant directly to order.")
    
    elif page == "🛒 My Cart":
        st.subheader("🛒 My Shopping Cart")
        st.info("🔨 Cart feature under development!")
    
    elif page == "📦 My Orders":
        st.subheader("📦 My Orders")
        customer_id = st.session_state.current_user
        orders = db.get_data_by_filter('orders', {'customer_id': customer_id})
        
        if not orders:
            st.info("📭 No orders yet. Start ordering from our restaurants!")
        else:
            for order in sorted(orders, key=lambda x: x.get('created_at', ''), reverse=True):
                status_emoji = {"placed": "🔵", "confirmed": "🟡", "preparing": "🟠",
                              "out_for_delivery": "🚚", "delivered": "✅", "cancelled": "❌"}
                status = order.get('status', 'unknown')
                
                with st.expander(f"{status_emoji.get(status, '⚪')} Order #{order['id'][:8]} - ₹{order.get('restaurant_total', 0)}"):
                    st.write(f"**🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}")
                    st.write(f"**📊 Status:** {status.replace('_', ' ').title()}")
                    st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
                    st.write(f"**📅 Date:** {order.get('created_at', '')[:16]}")
    
    elif page == "👤 My Profile":
        st.subheader("👤 My Profile")
        customer = db.get_data_by_id('users', st.session_state.current_user)
        
        if customer:
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**👤 Name:** {customer.get('name', 'N/A')}")
                st.write(f"**📧 Email:** {customer.get('email', 'N/A')}")
                st.write(f"**📱 Phone:** {customer.get('phone', 'N/A')}")
            with col2:
                st.write(f"**🏠 Address:** {customer.get('address', 'N/A')}")
                st.write(f"**📦 Total Orders:** {customer.get('total_orders', 0)}")
                st.write(f"**🎁 Loyalty Points:** {customer.get('loyalty_points', 0)}")


def restaurant_dashboard():
    """Restaurant dashboard - Manage restaurant and orders"""
    from qdrant_manager import get_qdrant_manager
    
    st.title("🏪 Restaurant Dashboard")
    st.write(f"**Welcome, {st.session_state.user_email}!**")
    
    db = get_qdrant_manager()
    restaurant = db.get_data_by_id('restaurants', st.session_state.current_user)
    
    if not restaurant:
        st.error("❌ Restaurant not found!")
        return
    
    # Check status
    if restaurant.get('status') == 'pending':
        st.warning("⏳ Your restaurant is pending admin approval. You'll be notified once approved.")
        return
    elif restaurant.get('status') == 'suspended':
        st.error("🚫 Your restaurant account has been suspended. Please contact admin.")
        return
    
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox("Go to", [
        "📊 Dashboard",
        "📦 Orders",
        "🍽️ Menu",
        "⚙️ Settings"
    ])
    
    if page == "📊 Dashboard":
        st.subheader(f"📊 {restaurant['name']} - Overview")
        
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("⭐ Rating", f"{restaurant.get('rating', 0):.1f}")
        with col2:
            st.metric("📦 Total Orders", restaurant.get('total_orders', 0))
        with col3:
            orders = db.get_data_by_filter('orders', {'restaurant_id': restaurant['id']})
            pending = len([o for o in orders if o.get('status') in ['placed', 'confirmed']])
            st.metric("⏳ Pending Orders", pending)
        with col4:
            completed = len([o for o in orders if o.get('status') == 'delivered'])
            st.metric("✅ Completed", completed)
        
        st.markdown("---")
        
        # Restaurant info
        col1, col2 = st.columns(2)
        with col1:
            st.write("### 📝 Restaurant Information")
            st.write(f"**🏪 Name:** {restaurant['name']}")
            st.write(f"**🍽️ Cuisine:** {restaurant.get('cuisine_type', 'N/A')}")
            st.write(f"**📍 Address:** {restaurant.get('address', 'N/A')}")
            st.write(f"**📱 Phone:** {restaurant.get('phone', 'N/A')}")
        
        with col2:
            st.write("### 📈 Statistics")
            st.write(f"**⭐ Rating:** {restaurant.get('rating', 0):.1f}/5.0")
            st.write(f"**📊 Total Ratings:** {restaurant.get('total_ratings', 0)}")
            st.write(f"**📦 Total Orders:** {restaurant.get('total_orders', 0)}")
            if restaurant.get('is_active'):
                st.success("🟢 Currently Open")
            else:
                st.error("🔴 Currently Closed")
    
    elif page == "📦 Orders":
        st.subheader("📦 Restaurant Orders")
        orders = db.get_data_by_filter('orders', {'restaurant_id': restaurant['id']})
        
        if not orders:
            st.info("📭 No orders yet!")
        else:
            for order in sorted(orders, key=lambda x: x.get('created_at', ''), reverse=True)[:20]:
                status = order.get('status', 'unknown')
                status_emoji = {"placed": "🔵", "confirmed": "🟡", "preparing": "🟠",
                              "out_for_delivery": "🚚", "delivered": "✅", "cancelled": "❌"}
                
                with st.expander(f"{status_emoji.get(status, '⚪')} Order #{order['id'][:8]} - {status.replace('_', ' ').title()}"):
                    st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
                    st.write(f"**📅 Date:** {order.get('created_at', '')[:16]}")
                    st.write(f"**📊 Status:** {status.replace('_', ' ').title()}")
    
    elif page == "🍽️ Menu":
        st.subheader("🍽️ Menu Management")
        st.info("💡 Menu management feature coming soon!")
    
    elif page == "⚙️ Settings":
        st.subheader("⚙️ Restaurant Settings")
        st.info("💡 Settings feature coming soon!")


def delivery_agent_dashboard():
    """Delivery agent dashboard"""
    from qdrant_manager import get_qdrant_manager
    
    st.title("🚚 Delivery Agent Dashboard")
    st.write(f"**Welcome, {st.session_state.user_email}!**")
    
    db = get_qdrant_manager()
    agent = db.get_data_by_id('delivery_agents', st.session_state.current_user)
    
    if not agent:
        st.error("❌ Agent profile not found!")
        return
    
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox("Go to", [
        "📊 Dashboard",
        "🚚 Available Deliveries",
        "📦 My Deliveries",
        "💰 Earnings",
        "👤 Profile"
    ])
    
    if page == "📊 Dashboard":
        st.subheader("📊 Agent Overview")
        
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("⭐ Rating", f"{agent.get('rating', 0):.1f}")
        with col2:
            st.metric("🚚 Deliveries", agent.get('total_deliveries', 0))
        with col3:
            st.metric("💰 Earnings", f"₹{agent.get('earnings', 0):,.0f}")
        with col4:
            status_emoji = {"available": "🟢", "busy": "🟡", "offline": "🔴"}
            status = agent.get('status', 'offline')
            st.metric("📊 Status", f"{status_emoji.get(status, '⚪')} {status.title()}")
        
        st.markdown("---")
        
        # Agent info
        col1, col2 = st.columns(2)
        with col1:
            st.write("### 👤 Agent Information")
            st.write(f"**👤 Name:** {agent['name']}")
            st.write(f"**📧 Email:** {agent['email']}")
            st.write(f"**📱 Phone:** {agent['phone']}")
        
        with col2:
            st.write("### 📈 Statistics")
            st.write(f"**⭐ Rating:** {agent.get('rating', 0):.1f}/5.0")
            st.write(f"**🚚 Total Deliveries:** {agent.get('total_deliveries', 0)}")
            st.write(f"**💰 Total Earnings:** ₹{agent.get('earnings', 0):,.0f}")
            st.write(f"**🏍️ Vehicle:** {agent.get('vehicle_type', 'N/A').title()}")
    
    elif page == "🚚 Available Deliveries":
        st.subheader("🚚 Available Deliveries")
        st.info("💡 No new deliveries available at the moment. Check back soon!")
    
    elif page == "📦 My Deliveries":
        st.subheader("📦 My Delivery History")
        orders = db.get_data_by_filter('orders', {'delivery_agent_id': agent['id']})
        
        if not orders:
            st.info("📭 No deliveries yet!")
        else:
            st.write(f"📊 Total deliveries: {len(orders)}")
            for order in sorted(orders, key=lambda x: x.get('created_at', ''), reverse=True)[:10]:
                status = order.get('status', 'unknown')
                with st.expander(f"Order #{order['id'][:8]} - {status.replace('_', ' ').title()}"):
                    st.write(f"**🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}")
                    st.write(f"**📊 Status:** {status.replace('_', ' ').title()}")
                    st.write(f"**📅 Date:** {order.get('created_at', '')[:16]}")
    
    elif page == "💰 Earnings":
        st.subheader("💰 Earnings Overview")
        st.metric("Total Earnings", f"₹{agent.get('earnings', 0):,.0f}")
        st.info("💡 Detailed earnings breakdown coming soon!")
    
    elif page == "👤 Profile":
        st.subheader("👤 My Profile")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**👤 Name:** {agent['name']}")
            st.write(f"**📧 Email:** {agent['email']}")
            st.write(f"**📱 Phone:** {agent['phone']}")
        with col2:
            st.write(f"**🏍️ Vehicle:** {agent.get('vehicle_type', 'N/A').title()}")
            st.write(f"**⭐ Rating:** {agent.get('rating', 0):.1f}")
            st.write(f"**📊 Status:** {agent.get('status', 'offline').title()}")


# Main application entry point
def main():
    """Main application router"""
    
    # Check if user is logged in
    if not st.session_state.current_user:
        # Show authentication page
        auth_main()
    else:
        # Route to appropriate dashboard
        user_type = st.session_state.user_type
        
        # Sidebar user info
        with st.sidebar:
            st.markdown("---")
            st.markdown("### 👤 Logged in as:")
            st.info(f"**{user_type.replace('_', ' ').title()}**")
            st.markdown(f"📧 {st.session_state.user_email}")
            
            if st.button("🚪 Logout", type="secondary", use_container_width=True):
                st.session_state.current_user = None
                st.session_state.user_type = None
                st.session_state.user_email = None
                st.session_state.cart = {}
                st.success("✅ Logged out successfully!")
                st.rerun()
            
            st.markdown("---")
        
        # Route to dashboard based on user type
        if user_type == 'admin':
            admin_dashboard()
        elif user_type == 'customer':
            customer_dashboard()
        elif user_type == 'restaurant':
            restaurant_dashboard()
        elif user_type == 'delivery_agent':
            delivery_agent_dashboard()
        else:
            st.error("❌ Invalid user type!")
            if st.button("Return to Login"):
                st.session_state.current_user = None
                st.session_state.user_type = None
                st.rerun()


if __name__ == "__main__":
    main()