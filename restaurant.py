# restaurant.py

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from qdrant_manager import get_qdrant_manager


# ---------------- Restaurant Dashboard ----------------
def restaurant_dashboard():
    """Restaurant dashboard interface"""
    db = get_qdrant_manager()
    
    # Load restaurant data
    restaurant_data = db.get_data_by_id('restaurants', st.session_state.current_user)
    if not restaurant_data:
        st.error("❌ Restaurant data not found!")
        return
    
    st.title(f"🏪 {restaurant_data.get('name', 'Restaurant')} Dashboard")
    
    # Quick stats
    orders = db.get_data_by_filter('orders', {'restaurant_id': st.session_state.current_user})
    pending_orders = len([o for o in orders if o.get('status') in ['placed', 'confirmed']])
    
    if pending_orders > 0:
        st.warning(f"⚠️ You have {pending_orders} pending orders that need attention!")
    
    # Sidebar
    st.sidebar.title("🧭 Restaurant Menu")
    page = st.sidebar.selectbox("Go to", [
        "📋 Orders", 
        "🍽️ Menu Management", 
        "📊 Analytics", 
        "🏪 Profile",
        "⭐ Reviews"
    ])
    
    # Status
    current_status = restaurant_data.get('status', 'pending')
    if current_status == 'active':
        st.sidebar.success("🟢 Restaurant Status: Active")
    elif current_status == 'pending':
        st.sidebar.warning("🟡 Restaurant Status: Pending Approval")
    else:
        st.sidebar.error("🔴 Restaurant Status: Suspended")
    
    if st.sidebar.button("🚪 Logout", type="secondary"):
        st.session_state.current_user = None
        st.session_state.user_type = None
        st.rerun()
    
    # Navigation
    if page == "📋 Orders":
        restaurant_orders(db, restaurant_data)
    elif page == "🍽️ Menu Management":
        menu_management(db, restaurant_data)
    elif page == "📊 Analytics":
        restaurant_analytics(db, restaurant_data)
    elif page == "🏪 Profile":
        restaurant_profile(db, restaurant_data)
    elif page == "⭐ Reviews":
        restaurant_reviews(db, restaurant_data)


# ---------------- Orders ----------------
def restaurant_orders(db, restaurant_data: dict):
    """Restaurant order management"""
    st.subheader("📋 Order Management")
    
    orders = db.get_data_by_filter('orders', {'restaurant_id': restaurant_data['id']})
    orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    if not orders:
        st.info("📋 No orders received yet! Your delicious food is waiting to be discovered.")
        return
    
    # Stats
    col1, col2, col3, col4 = st.columns(4)
    total_orders = len(orders)
    pending = len([o for o in orders if o.get('status') in ['placed', 'confirmed']])
    preparing = len([o for o in orders if o.get('status') == 'preparing'])
    completed = len([o for o in orders if o.get('status') == 'delivered'])
    
    with col1: 
        st.metric("📊 Total Orders", total_orders)
    with col2: 
        st.metric("⏳ Pending", pending)
    with col3: 
        st.metric("👨‍🍳 Preparing", preparing)
    with col4: 
        st.metric("✅ Completed", completed)
    
    st.markdown("---")
    
    # Filter
    status_filter = st.selectbox("🔍 Filter by Status", 
                               ["All", "placed", "confirmed", "preparing", "out_for_delivery", "delivered", "cancelled"])
    
    filtered_orders = [o for o in orders if o.get('status') == status_filter] if status_filter != "All" else orders
    st.write(f"📊 Showing {len(filtered_orders)} orders")
    
    # Display
    for order in filtered_orders:
        status_emoji = {
            "placed": "🔵", "confirmed": "🟡", "preparing": "🟠",
            "out_for_delivery": "🚚", "delivered": "✅", "cancelled": "❌"
        }.get(order.get('status'), "⚪")
        
        with st.expander(f"{status_emoji} Order #{order['id'][:8]} - ₹{order.get('restaurant_total', 0)} - {order.get('status', 'unknown').replace('_', ' ').title()}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write(f"**👤 Customer ID:** {order.get('customer_id', 'N/A')[:8]}")
                st.write(f"**📋 Status:** {order.get('status', 'unknown').replace('_', ' ').title()}")
                st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
            
            with col2:
                st.write(f"**🕐 Ordered:** {order.get('created_at', '')[:16]}")
                st.write(f"**💳 Payment:** {order.get('payment_method', 'COD')}")
                if order.get('items'):
                    max_prep_time = max([20, 30, 15])  # placeholder
                    st.write(f"**⏱️ Est. Prep Time:** {max_prep_time} mins")
            
            with col3:
                current_status = order.get('status', 'placed')
                status_options = {
                    'placed': ['confirmed', 'cancelled'],
                    'confirmed': ['preparing', 'cancelled'],
                    'preparing': ['out_for_delivery'],
                    'out_for_delivery': ['delivered'],
                    'delivered': [],
                    'cancelled': []
                }
                next_statuses = status_options.get(current_status, [])
                if next_statuses:
                    new_status = st.selectbox(
                        "🔄 Update Status",
                        [current_status] + next_statuses,
                        key=f"status_{order['id']}"
                    )
                    if new_status != current_status:
                        if st.button("✅ Confirm Update", key=f"update_{order['id']}"):
                            order['status'] = new_status
                            order['updated_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            db.update_data('orders', order['id'], order)
                            st.success(f"Order {order['id'][:8]} status updated to {new_status}")
                            st.rerun()
                else:
                    st.info("✅ This order is completed or cancelled, no further actions needed.")


# ---------------- Menu Management ----------------
def menu_management(db, restaurant_data: dict):
    """Menu management interface"""
    st.subheader("🍽️ Menu Management")
    menu_items = db.get_data_by_filter('menu_items', {'restaurant_id': restaurant_data['id']})
    
    if not menu_items:
        st.info("📋 No menu items found. Add your first dish below!")
    
    # Add new menu item form
    with st.form("add_menu_item"):
        st.write("**Add New Menu Item**")
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Dish Name *")
            price = st.number_input("Price (₹) *", min_value=10, step=10, value=50)
        
        with col2:
            category = st.selectbox("Category *", [
                "Starter", "Main Course", "Dessert", "Beverages", 
                "Snacks", "Breakfast", "Lunch", "Dinner"
            ])
            prep_time = st.number_input("Preparation Time (minutes)", min_value=5, max_value=120, value=15)
        
        description = st.text_area("Description (optional)")
        vegetarian = st.checkbox("Vegetarian")
        available = st.checkbox("Available", value=True)
        
        submitted = st.form_submit_button("➕ Add Item")
        
        if submitted:
            if not name.strip():
                st.error("❌ Dish name is required!")
            elif price <= 0:
                st.error("❌ Price must be greater than 0!")
            else:
                new_item = {
                    "restaurant_id": restaurant_data['id'],
                    "name": name.strip(),
                    "price": float(price),
                    "category": category,
                    "description": description.strip() if description else "",
                    "prep_time": prep_time,
                    "vegetarian": vegetarian,
                    "available": available,
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                item_id = db.insert_data("menu_items", new_item)
                if item_id:
                    st.success(f"✅ Added '{name}' to menu successfully!")
                    st.rerun()
                else:
                    st.error("❌ Failed to add menu item. Please try again.")
    
    # Display existing menu items
    if menu_items:
        st.markdown("---")
        st.write("**Current Menu Items**")
        
        # Convert to DataFrame for better display
        df_items = []
        for item in menu_items:
            df_items.append({
                "Name": item.get("name", ""),
                "Category": item.get("category", ""),
                "Price (₹)": item.get("price", 0),
                "Prep Time (mins)": item.get("prep_time", 0),
                "Vegetarian": "🟢" if item.get("vegetarian") else "🔴",
                "Available": "✅" if item.get("available") else "❌",
                "ID": item.get("id", "")
            })
        
        if df_items:
            df = pd.DataFrame(df_items)
            st.dataframe(df.drop("ID", axis=1), use_container_width=True)
            
            # Edit/Delete options
            st.write("**Manage Items**")
            selected_item = st.selectbox(
                "Select item to edit/delete:",
                options=[f"{item['Name']} - ₹{item['Price (₹)']}" for item in df_items],
                index=0 if df_items else None
            )
            
            if selected_item:
                selected_id = df_items[[item['Name'] + f" - ₹{item['Price (₹)']}" for item in df_items].index(selected_item)]['ID']
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✏️ Edit Item", key=f"edit_{selected_id}"):
                        st.session_state[f"editing_{selected_id}"] = True
                        st.rerun()
                
                with col2:
                    if st.button("🗑️ Delete Item", key=f"delete_{selected_id}"):
                        if db.delete_data("menu_items", selected_id):
                            st.success("✅ Item deleted successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to delete item.")


# ---------------- Analytics ----------------
def restaurant_analytics(db, restaurant_data: dict):
    """Restaurant analytics dashboard"""
    st.subheader("📊 Analytics Dashboard")
    
    orders = db.get_data_by_filter('orders', {'restaurant_id': restaurant_data['id']})
    
    if not orders:
        st.info("📊 No orders available yet for analytics. Once you start receiving orders, you'll see detailed insights here!")
        return
    
    # Basic metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_orders = len(orders)
    total_revenue = sum(order.get('restaurant_total', 0) for order in orders)
    avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
    
    # Status counts
    status_counts = {}
    for order in orders:
        status = order.get('status', 'unknown')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    with col1:
        st.metric("📊 Total Orders", total_orders)
    with col2:
        st.metric("💰 Total Revenue", f"₹{total_revenue:,.0f}")
    with col3:
        st.metric("📈 Avg Order Value", f"₹{avg_order_value:.0f}")
    with col4:
        completion_rate = (status_counts.get('delivered', 0) / total_orders * 100) if total_orders > 0 else 0
        st.metric("✅ Completion Rate", f"{completion_rate:.1f}%")
    
    st.markdown("---")
    
    # Convert to DataFrame for analysis
    df = pd.DataFrame(orders)
    
    # Check if we have date data
    if 'created_at' in df.columns and not df['created_at'].isna().all():
        try:
            df['created_at'] = pd.to_datetime(df['created_at'])
            df['date'] = df['created_at'].dt.date
            
            # Daily orders chart
            col1, col2 = st.columns(2)
            
            with col1:
                daily_orders = df.groupby('date').size().reset_index(name='count')
                fig_orders = px.line(daily_orders, x='date', y='count', 
                                   title="📈 Orders per Day",
                                   labels={'date': 'Date', 'count': 'Number of Orders'})
                st.plotly_chart(fig_orders, use_container_width=True)
            
            with col2:
                # Revenue chart
                daily_revenue = df.groupby('date')['restaurant_total'].sum().reset_index()
                fig_revenue = px.bar(daily_revenue, x='date', y='restaurant_total',
                                   title="💰 Revenue per Day",
                                   labels={'date': 'Date', 'restaurant_total': 'Revenue (₹)'})
                st.plotly_chart(fig_revenue, use_container_width=True)
        
        except Exception as e:
            st.warning(f"⚠️ Could not process date data: {str(e)}")
    
    # Order status distribution
    if status_counts:
        fig_status = px.pie(values=list(status_counts.values()), 
                           names=list(status_counts.keys()),
                           title="📋 Order Status Distribution")
        st.plotly_chart(fig_status, use_container_width=True)


# ---------------- Profile ----------------
def restaurant_profile(db, restaurant_data: dict):
    """Restaurant profile management"""
    st.subheader("🏪 Restaurant Profile")
    
    # Display current profile
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.write("**Current Profile Information:**")
        st.write(f"**Name:** {restaurant_data.get('name', 'N/A')}")
        st.write(f"**Cuisine Type:** {restaurant_data.get('cuisine_type', 'N/A')}")
        st.write(f"**Address:** {restaurant_data.get('address', 'N/A')}")
        st.write(f"**Phone:** {restaurant_data.get('phone', 'N/A')}")
        st.write(f"**Email:** {restaurant_data.get('email', 'N/A')}")
        st.write(f"**Status:** {restaurant_data.get('status', 'pending').title()}")
    
    with col2:
        st.write("**Business Hours:**")
        st.write(f"**Opening Time:** {restaurant_data.get('opening_hours', {}).get('open', 'N/A')}")
        st.write(f"**Closing Time:** {restaurant_data.get('opening_hours', {}).get('close', 'N/A')}")
        st.write(f"**Days Open:** {', '.join(restaurant_data.get('opening_hours', {}).get('days', []))}")
    
    st.markdown("---")
    
    # Edit profile form
    with st.form("edit_profile"):
        st.write("**Update Profile Information**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Restaurant Name", value=restaurant_data.get('name', ''))
            cuisine_type = st.text_input("Cuisine Type", value=restaurant_data.get('cuisine_type', ''))
            phone = st.text_input("Phone Number", value=restaurant_data.get('phone', ''))
        
        with col2:
            email = st.text_input("Email", value=restaurant_data.get('email', ''))
            address = st.text_area("Address", value=restaurant_data.get('address', ''))
        
        st.write("**Business Hours**")
        col3, col4, col5 = st.columns(3)
        
        with col3:
            open_time = st.time_input("Opening Time")
        with col4:
            close_time = st.time_input("Closing Time")
        with col5:
            days_open = st.multiselect("Days Open", 
                                     ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
                                     default=restaurant_data.get('opening_hours', {}).get('days', []))
        
        description = st.text_area("Restaurant Description", value=restaurant_data.get('description', ''))
        
        if st.form_submit_button("💾 Update Profile"):
            updates = {
                'name': name,
                'cuisine_type': cuisine_type,
                'phone': phone,
                'email': email,
                'address': address,
                'description': description,
                'opening_hours': {
                    'open': str(open_time),
                    'close': str(close_time),
                    'days': days_open
                },
                'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            if db.update_data('restaurants', restaurant_data['id'], updates):
                st.success("✅ Profile updated successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to update profile. Please try again.")


# ---------------- Reviews ----------------
def restaurant_reviews(db, restaurant_data: dict):
    """Display and manage restaurant reviews"""
    st.subheader("⭐ Customer Reviews")
    
    reviews = db.get_data_by_filter("reviews", {"restaurant_id": restaurant_data["id"]})
    
    if not reviews:
        st.info("📝 No reviews yet. Great reviews will appear here once customers start rating your food!")
        return
    
    # Calculate review statistics
    ratings = [r.get('rating', 0) for r in reviews if r.get('rating')]
    if ratings:
        avg_rating = sum(ratings) / len(ratings)
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("⭐ Average Rating", f"{avg_rating:.1f}/5")
        with col2:
            st.metric("📝 Total Reviews", len(reviews))
        with col3:
            five_star = len([r for r in ratings if r >= 4.5])
            st.metric("🌟 5-Star Reviews", f"{five_star}/{len(reviews)}")
    
    st.markdown("---")
    
    # Display individual reviews
    for i, review in enumerate(reviews, 1):
        rating = review.get('rating', 0)
        stars = "⭐" * int(rating) + "☆" * (5 - int(rating))
        
        with st.expander(f"Review #{i} - {stars} ({rating}/5)"):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.write(f"**Rating:** {stars} ({rating}/5)")
                comment = review.get('comment', 'No comment provided')
                st.write(f"**Comment:** {comment}")
            
            with col2:
                customer_id = review.get('customer_id', 'Anonymous')
                st.write(f"**Customer:** {customer_id[:8]}...")
                review_date = review.get('created_at', 'Unknown date')
                st.write(f"**Date:** {review_date[:10]}")
        
        if i < len(reviews):
            st.markdown("---")