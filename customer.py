import streamlit as st
import pandas as pd
import time
from datetime import datetime, timedelta
from qdrant_manager import get_qdrant_manager
from helper_function import add_to_cart

def customer_dashboard():
    """Customer dashboard interface"""
    db = get_qdrant_manager()
    user_data = db.get_data_by_id('users', st.session_state.current_user)
    
    if not user_data:
        st.error("User data not found!")
        return
    
    st.title(f"Welcome back, {user_data.get('name', 'Customer')}! 🍔")
    
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox("Go to", [
        "🍴 Browse Restaurants", 
        "🛒 My Cart", 
        "📦 Order Tracking", 
        "📋 Order History", 
        "👤 Profile"
    ])
    
    cart_count = sum(item['quantity'] for item in st.session_state.cart.values())
    if cart_count > 0:
        st.sidebar.success(f"🛒 Cart: {cart_count} items")
    
    if st.sidebar.button("🚪 Logout", type="secondary"):
        st.session_state.current_user = None
        st.session_state.user_type = None
        st.session_state.cart = {}
        st.rerun()
    
    if page == "🍴 Browse Restaurants":
        browse_restaurants(db)
    elif page == "🛒 My Cart":
        display_cart(db)
    elif page == "📦 Order Tracking":
        track_orders(db)
    elif page == "📋 Order History":
        order_history(db)
    elif page == "👤 Profile":
        customer_profile(db, user_data)

def browse_restaurants(db):
    """Display restaurants and menu items"""
    st.subheader("🍴 Browse Restaurants & Dishes")
    
    search_query = st.text_input("🔍 Search restaurants, dishes, or cuisines...", 
                                placeholder="Try 'pizza', 'italian', 'burger'...")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        cuisine_filter = st.selectbox("🌍 Cuisine", 
                                    ["All", "Italian", "Chinese", "Indian", "American", "Mexican", "Thai", "Japanese"])
    with col2:
        rating_filter = st.selectbox("⭐ Min Rating", ["All", "4.5+", "4+", "3.5+", "3+"])
    with col3:
        sort_by = st.selectbox("📊 Sort by", ["Rating", "Name", "Newest"])
    
    restaurants = db.get_data_by_filter('restaurants', {'status': 'active'})
    
    # Apply filters
    if cuisine_filter != "All":
        restaurants = [r for r in restaurants if r.get('cuisine') == cuisine_filter]
    
    if rating_filter != "All":
        min_rating = float(rating_filter.replace('+', ''))
        restaurants = [r for r in restaurants if r.get('rating', 0) >= min_rating]
    
    # Search functionality
    if search_query:
        filtered_restaurants = []
        for restaurant in restaurants:
            if search_query.lower() in restaurant.get('name', '').lower():
                filtered_restaurants.append(restaurant)
            elif search_query.lower() in restaurant.get('cuisine', '').lower():
                filtered_restaurants.append(restaurant)
            else:
                menu_items = db.get_data_by_filter('menu_items', {'restaurant_id': restaurant['id']})
                for item in menu_items:
                    if (search_query.lower() in item.get('name', '').lower() or 
                        search_query.lower() in item.get('description', '').lower() or
                        search_query.lower() in item.get('category', '').lower()):
                        filtered_restaurants.append(restaurant)
                        break
        restaurants = list({r['id']: r for r in filtered_restaurants}.values())
    
    # Sort restaurants
    if sort_by == "Rating":
        restaurants.sort(key=lambda x: x.get('rating', 0), reverse=True)
    elif sort_by == "Name":
        restaurants.sort(key=lambda x: x.get('name', ''))
    elif sort_by == "Newest":
        restaurants.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    st.write(f"Found **{len(restaurants)}** restaurants")
    
    if not restaurants:
        st.info("🔍 No restaurants found matching your criteria. Try adjusting your filters!")
        return
    
    for restaurant in restaurants:
        with st.expander(f"🏪 **{restaurant['name']}** - ⭐ {restaurant.get('rating', 0):.1f} ({restaurant.get('cuisine', 'N/A')})"):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.write(f"📍 **Address:** {restaurant.get('address', 'N/A')}")
                st.write(f"📞 **Phone:** {restaurant.get('phone', 'N/A')}")
                st.write(f"🍽️ **Cuisine:** {restaurant.get('cuisine', 'N/A')}")
            
            with col2:
                st.metric("Rating", f"⭐ {restaurant.get('rating', 0):.1f}")
                status_color = "🟢" if restaurant.get('status') == 'active' else "🔴"
                st.write(f"**Status:** {status_color} {'Open' if restaurant.get('status') == 'active' else 'Closed'}")
            
            st.markdown("---")
            
            st.subheader("🍽️ Menu Items")
            menu_items = db.get_data_by_filter('menu_items', {
                'restaurant_id': restaurant['id'], 
                'available': True
            })
            
            if not menu_items:
                st.info("📋 No menu items available at the moment.")
                continue
            
            # Group by category
            categories = {}
            for item in menu_items:
                category = item.get('category', 'Others')
                if category not in categories:
                    categories[category] = []
                categories[category].append(item)
            
            for category, items in categories.items():
                st.write(f"**🏷️ {category}**")
                
                for item in items:
                    item_col1, item_col2, item_col3, item_col4 = st.columns([3, 1, 1, 1])
                    
                    with item_col1:
                        st.write(f"**{item['name']}**")
                        st.write(f"📝 {item.get('description', 'No description available')}")
                        st.write(f"⏱️ {item.get('preparation_time', 0)} mins prep time")
                    
                    with item_col2:
                        st.write(f"**💰 ₹{item['price']}**")
                    
                    with item_col3:
                        quantity = st.number_input(
                            "Qty", 
                            min_value=0, 
                            max_value=10, 
                            value=0,
                            key=f"qty_{item['id']}"
                        )
                    
                    with item_col4:
                        if st.button(f"➕ Add", key=f"add_{item['id']}", use_container_width=True):
                            if quantity > 0:
                                add_to_cart(item, quantity, restaurant)
                                st.success(f"✅ Added {quantity} x {item['name']} to cart!")
                                st.rerun()
                            else:
                                st.warning("⚠️ Please select quantity first!")
                
                st.markdown("---")

def display_cart(db):
    """Display shopping cart"""
    st.subheader("🛒 My Shopping Cart")
    
    if not st.session_state.cart:
        st.info("🛒 Your cart is empty! Browse restaurants to add items.")
        if st.button("🍴 Browse Restaurants", type="primary"):
            st.session_state.browse_page = True
            st.rerun()
        return
    
    total_amount = 0
    restaurant_groups = {}
    
    # Group cart items by restaurant
    for item_key, cart_item in st.session_state.cart.items():
        restaurant_id = cart_item['restaurant']['id']
        restaurant_name = cart_item['restaurant']['name']
        
        if restaurant_id not in restaurant_groups:
            restaurant_groups[restaurant_id] = {
                'name': restaurant_name,
                'items': [],
                'total': 0
            }
        
        item_total = cart_item['item']['price'] * cart_item['quantity']
        total_amount += item_total
        restaurant_groups[restaurant_id]['total'] += item_total
        restaurant_groups[restaurant_id]['items'].append({
            'key': item_key,
            'name': cart_item['item']['name'],
            'price': cart_item['item']['price'],
            'quantity': cart_item['quantity'],
            'total': item_total
        })
    
    # Display cart by restaurant
    for restaurant_id, group in restaurant_groups.items():
        st.subheader(f"🏪 {group['name']}")
        
        for item in group['items']:
            col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
            
            with col1:
                st.write(f"**{item['name']}**")
            with col2:
                st.write(f"₹{item['price']}")
            with col3:
                new_quantity = st.number_input(
                    "Qty", 
                    min_value=0, 
                    value=item['quantity'], 
                    key=f"cart_qty_{item['key']}"
                )
                
                if new_quantity != item['quantity']:
                    if new_quantity == 0:
                        del st.session_state.cart[item['key']]
                    else:
                        st.session_state.cart[item['key']]['quantity'] = new_quantity
                    st.rerun()
            
            with col4:
                if st.button("🗑️ Remove", key=f"remove_{item['key']}"):
                    del st.session_state.cart[item['key']]
                    st.rerun()
        
        st.write(f"**Restaurant Total: ₹{group['total']}**")
        st.markdown("---")
    
    # Order summary
    st.subheader(f"💰 Order Summary")
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Total Items", sum(item['quantity'] for group in restaurant_groups.values() for item in group['items']))
    with col2:
        st.metric("Total Amount", f"₹{total_amount}")
    
    if st.button("🚀 Place Order", type="primary", use_container_width=True):
        place_order(db, total_amount)

def place_order(db, total_amount: float):
    """Place order from cart"""
    if not st.session_state.cart:
        st.error("Cart is empty!")
        return
    
    order_data = {
        'customer_id': st.session_state.current_user,
        'items': [],
        'total_amount': total_amount,
        'status': 'placed',
        'created_at': datetime.now().isoformat(),
        'delivery_address': '',
        'payment_method': 'COD',
        'estimated_delivery': (datetime.now() + timedelta(minutes=45)).isoformat()
    }
    
    restaurant_orders = {}
    for item_key, cart_item in st.session_state.cart.items():
        restaurant_id = cart_item['restaurant']['id']
        if restaurant_id not in restaurant_orders:
            restaurant_orders[restaurant_id] = {
                'restaurant': cart_item['restaurant'],
                'items': []
            }
        
        restaurant_orders[restaurant_id]['items'].append({
            'item_id': cart_item['item']['id'],
            'name': cart_item['item']['name'],
            'price': cart_item['item']['price'],
            'quantity': cart_item['quantity'],
            'total': cart_item['item']['price'] * cart_item['quantity']
        })

    order_ids = []
    for restaurant_id, restaurant_order in restaurant_orders.items():
        restaurant_order_data = order_data.copy()
        restaurant_order_data['restaurant_id'] = restaurant_id
        restaurant_order_data['restaurant_name'] = restaurant_order['restaurant']['name']
        restaurant_order_data['items'] = restaurant_order['items']
        restaurant_order_data['restaurant_total'] = sum(item['total'] for item in restaurant_order['items'])
        
        order_id = db.insert_data('orders', restaurant_order_data)
        if order_id:
            order_ids.append(order_id)

    # Handle order completion
    if order_ids:
        st.success(f"🎉 Order placed successfully! Order IDs: {', '.join(order_ids)}")
        
        # Clear the cart
        st.session_state.cart = {}
        
        # Create customer notification
        customer_notification = {
            'user_id': st.session_state.current_user,
            'message': f"Order placed successfully! Total: ₹{total_amount}. Order IDs: {', '.join(order_ids)}",
            'type': 'success',
            'created_at': datetime.now().isoformat(),
            'read': False
        }
        db.insert_data('notifications', customer_notification)
        
        # Create restaurant notifications for each order
        for restaurant_id, restaurant_order in restaurant_orders.items():
            restaurant_total = sum(item['total'] for item in restaurant_order['items'])
            restaurant_notification = {
                'user_id': restaurant_id,
                'message': f"New order received! Items: {len(restaurant_order['items'])}, Total: ₹{restaurant_total}",
                'type': 'new_order',
                'created_at': datetime.now().isoformat(),
                'read': False
            }
            db.insert_data('notifications', restaurant_notification)
        
        # Show success animation
        st.balloons()
        
        # Display order summary
        st.subheader("📋 Order Summary")
        for restaurant_id, restaurant_order in restaurant_orders.items():
            restaurant_total = sum(item['total'] for item in restaurant_order['items'])
            st.write(f"**🏪 {restaurant_order['restaurant']['name']}** - ₹{restaurant_total}")
            for item in restaurant_order['items']:
                st.write(f"   • {item['name']} x{item['quantity']} = ₹{item['total']}")
        
        st.info("🔔 You will receive notifications about your order status updates!")
        
        # Auto-refresh after showing summary
        time.sleep(3)
        st.rerun()
        
    else:
        st.error("❌ Failed to place order. Please try again.")
        st.error("🔧 If the problem persists, please contact customer support.")
        
        # Log the error for debugging
        error_log = {
            'user_id': st.session_state.current_user,
            'action': 'place_order_failed',
            'cart_items': len(st.session_state.cart),
            'total_amount': total_amount,
            'timestamp': datetime.now().isoformat(),
            'error': 'Failed to insert order data'
        }
        db.insert_data('admin_logs', error_log)

def track_orders(db):
    """Track customer orders"""
    st.subheader("📦 Order Tracking")
    
    orders = db.get_data_by_filter('orders', {'customer_id': st.session_state.current_user})
    orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    if not orders:
        st.info("📦 No orders found! Place your first order now.")
        if st.button("🍴 Browse Restaurants"):
            st.rerun()
        return
    
    active_orders = [o for o in orders if o.get('status') not in ['delivered', 'cancelled']]
    
    if active_orders:
        st.subheader("🔥 Active Orders")
        for order in active_orders:
            with st.expander(f"🍽️ Order #{order['id'][:8]} - {order.get('restaurant_name', 'N/A')}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    status = order.get('status', 'unknown').replace('_', ' ').title()
                    st.write(f"**📋 Status:** {status}")
                    st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
                    st.write(f"**🕐 Ordered:** {order.get('created_at', '')[:16]}")
                
                with col2:
                    st.write(f"**🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}")
                    st.write(f"**💳 Payment:** {order.get('payment_method', 'COD')}")
                    est_delivery = order.get('estimated_delivery', '')
                    if est_delivery:
                        st.write(f"**🚚 Est. Delivery:** {est_delivery[:16]}")
                
                # Progress bar
                status_map = {
                    'placed': 20,
                    'confirmed': 40,
                    'preparing': 60,
                    'out_for_delivery': 80,
                    'delivered': 100
                }
                
                progress = status_map.get(order.get('status'), 0)
                st.progress(progress / 100)
                
                # Order items
                if order.get('items'):
                    st.write("**🍽️ Items Ordered:**")
                    for item in order['items']:
                        st.write(f"• {item['name']} x{item['quantity']} - ₹{item['total']}")

def order_history(db):
    """Display order history"""
    st.subheader("📋 Order History")
    
    orders = db.get_data_by_filter('orders', {'customer_id': st.session_state.current_user})
    orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    if not orders:
        st.info("📋 No order history found!")
        return
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox("📊 Filter by Status", 
                                   ["All", "delivered", "cancelled", "placed", "confirmed", "preparing"])
    with col2:
        date_range = st.selectbox("📅 Date Range", 
                                ["All Time", "Last 7 days", "Last 30 days", "Last 3 months"])
    with col3:
        sort_order = st.selectbox("🔄 Sort by", ["Newest First", "Oldest First"])
    
    # Apply filters
    filtered_orders = orders
    
    if status_filter != "All":
        filtered_orders = [o for o in filtered_orders if o.get('status') == status_filter]
    
    if date_range != "All Time":
        days_map = {"Last 7 days": 7, "Last 30 days": 30, "Last 3 months": 90}
        if date_range == "Last 7 days":
            cutoff_date = datetime.now() - timedelta(days=7)
        elif date_range == "Last 30 days":
            cutoff_date = datetime.now() - timedelta(days=30)
        else:
            cutoff_date = datetime.now() - timedelta(days=90)
        filtered_orders = [o for o in filtered_orders 
                          if datetime.fromisoformat(o.get('created_at', '')) > cutoff_date]
    
    if sort_order == "Oldest First":
        filtered_orders.reverse()
    
    st.write(f"📊 Showing {len(filtered_orders)} orders")
    
    # Display orders
    for order in filtered_orders:
        status_emoji = {"delivered": "✅", "cancelled": "❌", "placed": "🔵", "confirmed": "🟡", "preparing": "🟠"}.get(order.get('status'), "⚪")
        
        with st.expander(f"{status_emoji} Order #{order['id'][:8]} - {order.get('created_at', '')[:10]} - ₹{order.get('restaurant_total', 0)}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write(f"**🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}")
                st.write(f"**📋 Status:** {order.get('status', 'unknown').replace('_', ' ').title()}")
            
            with col2:
                st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
                st.write(f"**💳 Payment:** {order.get('payment_method', 'COD')}")
            
            with col3:
                st.write(f"**📅 Date:** {order.get('created_at', '')[:16]}")
            
            # Order items
            if order.get('items'):
                st.write("**🍽️ Items:**")
                for item in order['items']:
                    st.write(f"• {item['name']} x{item['quantity']} - ₹{item['total']}")

def customer_profile(db, user_data: dict):
    """Customer profile management"""
    st.subheader("👤 My Profile")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.info(f"**👤 Name:** {user_data.get('name', 'N/A')}")
        st.info(f"**📧 Email:** {user_data.get('email', 'N/A')}")
        st.info(f"**📱 Phone:** {user_data.get('phone', 'N/A')}")
    
    with col2:
        st.info(f"**🏠 Address:** {user_data.get('address', 'N/A')}")
        st.info(f"**📅 Member Since:** {user_data.get('created_at', '')[:10]}")
        
        # Calculate user stats
        orders = db.get_data_by_filter('orders', {'customer_id': st.session_state.current_user})
        total_orders = len(orders)
        total_spent = sum(o.get('restaurant_total', 0) for o in orders if o.get('status') == 'delivered')
        
        st.metric("🛍️ Total Orders", total_orders)
        st.metric("💰 Total Spent", f"₹{total_spent:,.0f}")
    
    st.markdown("---")
    
    # Edit profile
    st.subheader("✏️ Edit Profile")
    
    with st.form("profile_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            new_name = st.text_input("👤 Name", value=user_data.get('name', ''))
            new_phone = st.text_input("📱 Phone", value=user_data.get('phone', ''))
        
        with col2:
            new_address = st.text_area("🏠 Address", value=user_data.get('address', ''))
        
        submitted = st.form_submit_button("💾 Update Profile", type="primary", use_container_width=True)
        
        if submitted:
            if new_name and new_phone:
                updates = {
                    'name': new_name,
                    'phone': new_phone,
                    'address': new_address
                }
                
                if db.update_data('users', st.session_state.current_user, updates):
                    st.success("✅ Profile updated successfully!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Failed to update profile!")
            else:
                st.error("⚠️ Name and phone are required fields!")