import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime, timedelta
from qdrant_manager import get_qdrant_manager


def admin_dashboard():
    """Admin dashboard interface"""
    db = get_qdrant_manager()
    
    st.title("🔧 Admin Dashboard")
    st.write("**System Administration & Management**")
    
    # Sidebar navigation
    st.sidebar.title("🧭 Admin Navigation")
    page = st.sidebar.selectbox("Go to", [
        "📊 Overview", 
        "👥 User Management", 
        "🏪 Restaurant Management",
        "📦 Order Monitoring",
        "📈 Analytics & Reports",
        "⚙️ System Settings"
    ])
    
    if st.sidebar.button("🚪 Logout", type="secondary"):
        st.session_state.current_user = None
        st.session_state.user_type = None
        st.rerun()
    
    if page == "📊 Overview":
        admin_overview(db)
    elif page == "👥 User Management":
        admin_user_management(db)
    elif page == "🏪 Restaurant Management":
        admin_restaurant_management(db)
    elif page == "📦 Order Monitoring":
        admin_order_monitoring(db)
    elif page == "📈 Analytics & Reports":
        admin_analytics(db)
    elif page == "⚙️ System Settings":
        admin_system_settings(db)

def admin_overview(db):
    """Admin overview dashboard"""
    st.subheader("📊 System Overview")
    
    # Get all data
    users = db.get_data_by_filter('users', {})
    restaurants = db.get_data_by_filter('restaurants', {})
    agents = db.get_data_by_filter('delivery_agents', {})
    orders = db.get_data_by_filter('orders', {})
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("👥 Total Users", len(users))
    with col2:
        st.metric("🏪 Restaurants", len(restaurants))
    with col3:
        st.metric("🛵 Delivery Agents", len(agents))
    with col4:
        st.metric("📦 Total Orders", len(orders))
    
    # Additional metrics
    col1, col2, col3, col4 = st.columns(4)
    
    active_restaurants = len([r for r in restaurants if r.get('status') == 'active'])
    available_agents = len([a for a in agents if a.get('status') == 'available'])
    pending_orders = len([o for o in orders if o.get('status') in ['placed', 'confirmed']])
    completed_orders = len([o for o in orders if o.get('status') == 'delivered'])
    
    with col1:
        st.metric("🟢 Active Restaurants", active_restaurants)
    with col2:
        st.metric("🟢 Available Agents", available_agents)
    with col3:
        st.metric("⏳ Pending Orders", pending_orders)
    with col4:
        st.metric("✅ Completed Orders", completed_orders)
    
    st.markdown("---")
    
    # Today's stats
    today = datetime.now().date().isoformat()
    today_orders = [o for o in orders if o.get('created_at', '').startswith(today)]
    today_revenue = sum(o.get('restaurant_total', 0) for o in today_orders if o.get('status') == 'delivered')
    today_users = [u for u in users if u.get('created_at', '').startswith(today)]
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📅 Today's Orders", len(today_orders))
    with col2:
        st.metric("💰 Today's Revenue", f"₹{today_revenue:,.0f}")
    with col3:
        st.metric("👤 New Users Today", len(today_users))
    
    # Recent activity and alerts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Recent Orders")
        recent_orders = sorted(orders, key=lambda x: x.get('created_at', ''), reverse=True)[:5]
        
        if recent_orders:
            for order in recent_orders:
                status_emoji = {"placed": "🔵", "confirmed": "🟡", "preparing": "🟠", 
                              "out_for_delivery": "🚚", "delivered": "✅", "cancelled": "❌"}.get(order.get('status'), "⚪")
                
                with st.expander(f"{status_emoji} Order #{order['id'][:8]}"):
                    st.write(f"**📊 Status:** {order.get('status', 'unknown').replace('_', ' ').title()}")
                    st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
                    st.write(f"**🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}")
                    st.write(f"**📅 Date:** {order.get('created_at', '')[:16]}")
        else:
            st.info("No recent orders")
    
    with col2:
        st.subheader("⚠️ System Alerts")
        
        # Pending restaurant approvals
        pending_restaurants = [r for r in restaurants if r.get('status') == 'pending']
        if pending_restaurants:
            st.warning(f"🏪 {len(pending_restaurants)} restaurants awaiting approval")
        
        # High number of pending orders
        if pending_orders > 10:
            st.warning(f"📦 {pending_orders} orders pending - check restaurant capacity")
        
        # Low agent availability
        if available_agents < 2:
            st.error(f"🛵 Only {available_agents} agents available - may affect delivery times")
        
        # System status
        st.success("✅ System operational")
        st.info(f"🗄️ Database: {'Qdrant' if db.client else 'In-Memory'}")

def admin_user_management(db):
    """Admin user management"""
    st.subheader("👥 User Management")
    
    # User type filter
    user_type = st.selectbox("👤 User Type", ["customers", "restaurants", "delivery_agents"])
    
    collection_map = {
        "customers": "users",
        "restaurants": "restaurants", 
        "delivery_agents": "delivery_agents"
    }
    
    users = db.get_data_by_filter(collection_map[user_type], {})
    
    if not users:
        st.info(f"👤 No {user_type} found!")
        return
    
    # Summary stats
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(f"Total {user_type.title()}", len(users))
    
    if user_type == "restaurants":
        active_count = len([u for u in users if u.get('status') == 'active'])
        pending_count = len([u for u in users if u.get('status') == 'pending'])
        with col2:
            st.metric("🟢 Active", active_count)
        with col3:
            st.metric("🟡 Pending Approval", pending_count)
    elif user_type == "delivery_agents":
        available_count = len([u for u in users if u.get('status') == 'available'])
        busy_count = len([u for u in users if u.get('status') == 'busy'])
        with col2:
            st.metric("🟢 Available", available_count)
        with col3:
            st.metric("🟡 Busy", busy_count)
    
    st.markdown("---")
    
    # Search and filter
    col1, col2 = st.columns(2)
    with col1:
        search_term = st.text_input("🔍 Search by name or email")
    with col2:
        if user_type == "restaurants":
            status_filter = st.selectbox("📊 Filter by Status", ["All", "active", "pending", "suspended"])
        elif user_type == "delivery_agents":
            status_filter = st.selectbox("📊 Filter by Status", ["All", "available", "busy", "offline"])
        else:
            status_filter = "All"
    
    # Apply filters
    filtered_users = users
    
    if search_term:
        filtered_users = [u for u in filtered_users 
                         if search_term.lower() in u.get('name', '').lower() 
                         or search_term.lower() in u.get('email', '').lower()]
    
    if status_filter != "All":
        filtered_users = [u for u in filtered_users if u.get('status') == status_filter]
    
    st.write(f"📊 Showing {len(filtered_users)} {user_type}")
    
    # Display users
    for user in filtered_users:
        status = user.get('status', 'N/A')
        status_emoji = {"active": "🟢", "pending": "🟡", "suspended": "🔴", 
                       "available": "🟢", "busy": "🟡", "offline": "🔴"}.get(status, "⚪")
        
        with st.expander(f"{status_emoji} {user.get('name', 'N/A')} - {user.get('email', 'N/A')}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write(f"**👤 Name:** {user.get('name', 'N/A')}")
                st.write(f"**📧 Email:** {user.get('email', 'N/A')}")
                st.write(f"**📱 Phone:** {user.get('phone', 'N/A')}")
                st.write(f"**📅 Joined:** {user.get('created_at', '')[:10]}")
            
            with col2:
                if user_type == "restaurants":
                    st.write(f"**🍽️ Cuisine:** {user.get('cuisine', 'N/A')}")
                    st.write(f"**⭐ Rating:** {user.get('rating', 0):.1f}")
                    st.write(f"**📊 Status:** {status_emoji} {status.title()}")
                    
                    # Get restaurant orders
                    restaurant_orders = db.get_data_by_filter('orders', {'restaurant_id': user['id']})
                    st.write(f"**📦 Total Orders:** {len(restaurant_orders)}")
                    
                elif user_type == "delivery_agents":
                    st.write(f"**📊 Status:** {status_emoji} {status.title()}")
                    st.write(f"**⭐ Rating:** {user.get('rating', 0):.1f}")
                    st.write(f"**🚚 Deliveries:** {user.get('total_deliveries', 0)}")
                    st.write(f"**💰 Earnings:** ₹{user.get('earnings', 0):,.0f}")
                    
                else:  # customers
                    st.write(f"**🏠 Address:** {user.get('address', 'N/A')}")
                    
                    # Get customer orders
                    customer_orders = db.get_data_by_filter('orders', {'customer_id': user['id']})
                    total_spent = sum(o.get('restaurant_total', 0) for o in customer_orders if o.get('status') == 'delivered')
                    st.write(f"**📦 Total Orders:** {len(customer_orders)}")
                    st.write(f"**💰 Total Spent:** ₹{total_spent:,.0f}")
            
            with col3:
                # Actions based on user type
                if user_type == "restaurants":
                    current_status = user.get('status', 'pending')
                    
                    if current_status == 'pending':
                        if st.button("✅ Approve", key=f"approve_{user['id']}", type="primary"):
                            db.update_data('restaurants', user['id'], {'status': 'active'})
                            st.success("Restaurant approved!")
                            time.sleep(1)
                            st.rerun()
                    elif current_status == 'active':
                        if st.button("⏸️ Suspend", key=f"suspend_{user['id']}"):
                            db.update_data('restaurants', user['id'], {'status': 'suspended'})
                            st.success("Restaurant suspended!")
                            time.sleep(1)
                            st.rerun()
                    elif current_status == 'suspended':
                        if st.button("🔄 Reactivate", key=f"reactivate_{user['id']}", type="primary"):
                            db.update_data('restaurants', user['id'], {'status': 'active'})
                            st.success("Restaurant reactivated!")
                            time.sleep(1)
                            st.rerun()
                
                # Delete user (for all types)
                st.write("")  # Spacing
                if st.button("🗑️ Delete User", key=f"delete_{user['id']}", type="secondary"):
                    if db.delete_data(collection_map[user_type], user['id']):
                       st.success("User deleted!")
                       time.sleep(1)
                       st.rerun()
                    else:
                       st.error("Delete failed!")

def admin_restaurant_management(db):
   """Admin restaurant management"""
   st.subheader("🏪 Restaurant Management")
   
   restaurants = db.get_data_by_filter('restaurants', {})
   
   if not restaurants:
       st.info("🏪 No restaurants found!")
       return
   
   # Summary metrics
   col1, col2, col3, col4 = st.columns(4)
   
   total_restaurants = len(restaurants)
   active_restaurants = len([r for r in restaurants if r.get('status') == 'active'])
   pending_restaurants = len([r for r in restaurants if r.get('status') == 'pending'])
   suspended_restaurants = len([r for r in restaurants if r.get('status') == 'suspended'])
   
   with col1:
       st.metric("🏪 Total", total_restaurants)
   with col2:
       st.metric("🟢 Active", active_restaurants)
   with col3:
       st.metric("🟡 Pending", pending_restaurants)
   with col4:
       st.metric("🔴 Suspended", suspended_restaurants)
   
   st.markdown("---")
   
   # Filters
   col1, col2, col3 = st.columns(3)
   with col1:
       status_filter = st.selectbox("📊 Filter by Status", ["All", "active", "pending", "suspended"])
   with col2:
       cuisine_filter = st.selectbox("🍽️ Filter by Cuisine", 
                                   ["All"] + list(set([r.get('cuisine', 'Unknown') for r in restaurants])))
   with col3:
       sort_by = st.selectbox("🔄 Sort by", ["Name", "Rating", "Orders", "Revenue", "Newest"])
   
   # Apply filters
   filtered_restaurants = restaurants
   
   if status_filter != "All":
       filtered_restaurants = [r for r in filtered_restaurants if r.get('status') == status_filter]
   
   if cuisine_filter != "All":
       filtered_restaurants = [r for r in filtered_restaurants if r.get('cuisine') == cuisine_filter]
   
   # Calculate performance metrics for sorting
   restaurant_performance = []
   for restaurant in filtered_restaurants:
       restaurant_orders = db.get_data_by_filter('orders', {'restaurant_id': restaurant['id']})
       completed_orders = [o for o in restaurant_orders if o.get('status') == 'delivered']
       total_revenue = sum(o.get('restaurant_total', 0) for o in completed_orders)
       
       restaurant_performance.append({
           **restaurant,
           'total_orders': len(restaurant_orders),
           'total_revenue': total_revenue
       })
   
   # Sort restaurants
   if sort_by == "Name":
       restaurant_performance.sort(key=lambda x: x.get('name', ''))
   elif sort_by == "Rating":
       restaurant_performance.sort(key=lambda x: x.get('rating', 0), reverse=True)
   elif sort_by == "Orders":
       restaurant_performance.sort(key=lambda x: x.get('total_orders', 0), reverse=True)
   elif sort_by == "Revenue":
       restaurant_performance.sort(key=lambda x: x.get('total_revenue', 0), reverse=True)
   elif sort_by == "Newest":
       restaurant_performance.sort(key=lambda x: x.get('created_at', ''), reverse=True)
   
   st.write(f"📊 Showing {len(restaurant_performance)} restaurants")
   
   # Display restaurants
   for restaurant in restaurant_performance:
       status = restaurant.get('status', 'unknown')
       status_emoji = {"active": "🟢", "pending": "🟡", "suspended": "🔴"}.get(status, "⚪")
       
       with st.expander(f"{status_emoji} {restaurant['name']} - ⭐ {restaurant.get('rating', 0):.1f} - {restaurant.get('cuisine', 'N/A')}"):
           col1, col2, col3 = st.columns(3)
           
           with col1:
               st.write(f"**🍽️ Cuisine:** {restaurant.get('cuisine', 'N/A')}")
               st.write(f"**📊 Status:** {status_emoji} {status.title()}")
               st.write(f"**📱 Phone:** {restaurant.get('phone', 'N/A')}")
               st.write(f"**🏠 Address:** {restaurant.get('address', 'N/A')}")
               st.write(f"**📅 Registered:** {restaurant.get('created_at', '')[:10]}")
           
           with col2:
               st.write(f"**📦 Total Orders:** {restaurant.get('total_orders', 0)}")
               completed = len([o for o in db.get_data_by_filter('orders', {'restaurant_id': restaurant['id']}) 
                              if o.get('status') == 'delivered'])
               st.write(f"**✅ Completed:** {completed}")
               st.write(f"**💰 Total Revenue:** ₹{restaurant.get('total_revenue', 0):,.0f}")
               
               # Menu items count
               menu_items = db.get_data_by_filter('menu_items', {'restaurant_id': restaurant['id']})
               available_items = len([item for item in menu_items if item.get('available', True)])
               st.write(f"**🍽️ Menu Items:** {available_items}/{len(menu_items)} available")
           
           with col3:
               # Status management
               current_status = restaurant.get('status', 'pending')
               new_status = st.selectbox("🔄 Change Status", 
                                       ["pending", "active", "suspended"], 
                                       index=["pending", "active", "suspended"].index(current_status),
                                       key=f"status_{restaurant['id']}")
               
               if new_status != current_status:
                   if st.button("💾 Update Status", key=f"update_status_{restaurant['id']}", type="primary"):
                       db.update_data('restaurants', restaurant['id'], {'status': new_status})
                       st.success(f"Status updated to {new_status}")
                       time.sleep(1)
                       st.rerun()
               
               # View details button
               if st.button("👁️ View Details", key=f"view_{restaurant['id']}"):
                   st.info("Detailed restaurant view would open here")

def admin_order_monitoring(db):
   """Admin order monitoring"""
   st.subheader("📦 Order Monitoring & Management")
   
   orders = db.get_data_by_filter('orders', {})
   
   if not orders:
       st.info("📦 No orders found!")
       return
   
   # Sort by date (newest first)
   orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
   
   # Summary metrics
   col1, col2, col3, col4 = st.columns(4)
   
   total_orders = len(orders)
   pending_orders = len([o for o in orders if o.get('status') in ['placed', 'confirmed']])
   active_orders = len([o for o in orders if o.get('status') in ['preparing', 'out_for_delivery']])
   completed_orders = len([o for o in orders if o.get('status') == 'delivered'])
   
   with col1:
       st.metric("📦 Total Orders", total_orders)
   with col2:
       st.metric("⏳ Pending", pending_orders)
   with col3:
       st.metric("🔥 Active", active_orders)
   with col4:
       st.metric("✅ Completed", completed_orders)
   
   # Additional metrics
   col1, col2, col3, col4 = st.columns(4)
   
   cancelled_orders = len([o for o in orders if o.get('status') == 'cancelled'])
   total_revenue = sum(o.get('restaurant_total', 0) for o in orders if o.get('status') == 'delivered')
   avg_order_value = total_revenue / completed_orders if completed_orders > 0 else 0
   
   # Today's stats
   today = datetime.now().date().isoformat()
   today_orders = [o for o in orders if o.get('created_at', '').startswith(today)]
   
   with col1:
       st.metric("❌ Cancelled", cancelled_orders)
   with col2:
       st.metric("💰 Total Revenue", f"₹{total_revenue:,.0f}")
   with col3:
       st.metric("📊 Avg Order Value", f"₹{avg_order_value:.0f}")
   with col4:
       st.metric("📅 Today's Orders", len(today_orders))
   
   st.markdown("---")
   
   # Filters
   col1, col2, col3 = st.columns(3)
   with col1:
       status_filter = st.selectbox("📊 Filter by Status", 
                                  ["All", "placed", "confirmed", "preparing", "out_for_delivery", "delivered", "cancelled"])
   with col2:
       date_filter = st.selectbox("📅 Date Range", ["All", "Today", "Last 7 days", "Last 30 days"])
   with col3:
       sort_order = st.selectbox("🔄 Sort by", ["Newest First", "Oldest First", "Highest Value", "Lowest Value"])
   
   # Apply filters
   filtered_orders = orders
   
   if status_filter != "All":
       filtered_orders = [o for o in filtered_orders if o.get('status') == status_filter]
   
   if date_filter != "All":
       if date_filter == "Today":
           filtered_orders = [o for o in filtered_orders if o.get('created_at', '').startswith(today)]
       else:
           days_map = {"Last 7 days": 7, "Last 30 days": 30}
           cutoff_date = datetime.now() - timedelta(days=days_map[date_filter])
           filtered_orders = [o for o in filtered_orders 
                             if datetime.fromisoformat(o.get('created_at', '')) > cutoff_date]
   
   # Sort orders
   if sort_order == "Oldest First":
       filtered_orders.reverse()
   elif sort_order == "Highest Value":
       filtered_orders.sort(key=lambda x: x.get('restaurant_total', 0), reverse=True)
   elif sort_order == "Lowest Value":
       filtered_orders.sort(key=lambda x: x.get('restaurant_total', 0))
   
   st.write(f"📊 Showing {len(filtered_orders)} orders")
   
   # Display orders (limit to 50 for performance)
   for order in filtered_orders[:50]:
       status = order.get('status', 'unknown')
       status_emoji = {"placed": "🔵", "confirmed": "🟡", "preparing": "🟠", 
                      "out_for_delivery": "🚚", "delivered": "✅", "cancelled": "❌"}.get(status, "⚪")
       
       with st.expander(f"{status_emoji} Order #{order['id'][:8]} - ₹{order.get('restaurant_total', 0)} - {order.get('created_at', '')[:16]}"):
           col1, col2, col3 = st.columns(3)
           
           with col1:
               st.write(f"**👤 Customer:** {order.get('customer_id', 'N/A')[:8]}")
               st.write(f"**🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}")
               st.write(f"**📊 Status:** {status_emoji} {status.replace('_', ' ').title()}")
               st.write(f"**🕐 Ordered:** {order.get('created_at', '')[:16]}")
           
           with col2:
               st.write(f"**💰 Total:** ₹{order.get('restaurant_total', 0)}")
               st.write(f"**💳 Payment:** {order.get('payment_method', 'COD')}")
               
               if order.get('delivery_agent_id'):
                   agent = db.get_data_by_id('delivery_agents', order['delivery_agent_id'])
                   agent_name = agent.get('name', 'Unknown') if agent else 'Unknown'
                   st.write(f"**🛵 Agent:** {agent_name}")
               
               if order.get('estimated_delivery'):
                   st.write(f"**⏰ Est. Delivery:** {order['estimated_delivery'][:16]}")
           
           with col3:
               # Order items
               if order.get('items'):
                   st.write("**🍽️ Items:**")
                   for item in order['items'][:3]:  # Show first 3 items
                       st.write(f"• {item['name']} x{item['quantity']}")
                   if len(order['items']) > 3:
                       st.write(f"... and {len(order['items']) - 3} more items")
               
               # Admin actions
               if order.get('status') not in ['delivered', 'cancelled']:
                   if st.button("❌ Cancel Order", key=f"cancel_{order['id']}", type="secondary"):
                       # Update order status
                       db.update_data('orders', order['id'], {
                           'status': 'cancelled',
                           'cancelled_at': datetime.now().isoformat()
                       })
                       
                       # Notify customer
                       notification = {
                           'user_id': order['customer_id'],
                           'message': f"Your order #{order['id'][:8]} has been cancelled by admin.",
                           'type': 'warning',
                           'created_at': datetime.now().isoformat(),
                           'read': False
                       }
                       db.insert_data('notifications', notification)
                       
                       st.success("Order cancelled!")
                       time.sleep(1)
                       st.rerun()

def admin_analytics(db):
   """Admin analytics and reports"""
   st.subheader("📈 Analytics & Reports")
   
   # Get all data
   users = db.get_data_by_filter('users', {})
   restaurants = db.get_data_by_filter('restaurants', {})
   agents = db.get_data_by_filter('delivery_agents', {})
   orders = db.get_data_by_filter('orders', {})
   reviews = db.get_data_by_filter('reviews', {})
   
   if not orders:
       st.info("📈 No data available for analytics!")
       return
   
   # Overall metrics
   st.subheader("📊 Key Performance Indicators")
   
   col1, col2, col3, col4 = st.columns(4)
   
   total_revenue = sum(o.get('restaurant_total', 0) for o in orders if o.get('status') == 'delivered')
   total_orders = len(orders)
   avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
   completion_rate = len([o for o in orders if o.get('status') == 'delivered']) / total_orders * 100 if total_orders > 0 else 0
   
   with col1:
       st.metric("💰 Total Revenue", f"₹{total_revenue:,.0f}")
   with col2:
       st.metric("📦 Total Orders", total_orders)
   with col3:
       st.metric("📊 Avg Order Value", f"₹{avg_order_value:.0f}")
   with col4:
       st.metric("📈 Completion Rate", f"{completion_rate:.1f}%")
   
   # Additional KPIs
   col1, col2, col3, col4 = st.columns(4)
   
   avg_rating = sum(r['rating'] for r in reviews) / len(reviews) if reviews else 0
   active_restaurants = len([r for r in restaurants if r.get('status') == 'active'])
   available_agents = len([a for a in agents if a.get('status') == 'available'])
   
   # Growth metrics
   last_month = datetime.now() - timedelta(days=30)
   recent_users = len([u for u in users if datetime.fromisoformat(u.get('created_at', '')) > last_month])
   
   with col1:
       st.metric("⭐ Avg Rating", f"{avg_rating:.1f}")
   with col2:
       st.metric("🟢 Active Restaurants", active_restaurants)
   with col3:
       st.metric("🛵 Available Agents", available_agents)
   with col4:
       st.metric("📈 New Users (30d)", recent_users)
   
   st.markdown("---")
   
   # Charts
   if orders:
       # Revenue and orders trend
       daily_data = {}
       for order in orders:
           date = order.get('created_at', '')[:10]
           if date not in daily_data:
               daily_data[date] = {'orders': 0, 'revenue': 0}
           
           daily_data[date]['orders'] += 1
           if order.get('status') == 'delivered':
               daily_data[date]['revenue'] += order.get('restaurant_total', 0)
       
       if daily_data:
           df_daily = pd.DataFrame.from_dict(daily_data, orient='index').reset_index()
           df_daily.columns = ['Date', 'Orders', 'Revenue']
           df_daily = df_daily.sort_values('Date').tail(30)  # Last 30 days
           
           # Dual axis chart
           fig_daily = make_subplots(specs=[[{"secondary_y": True}]])
           
           fig_daily.add_trace(
               go.Bar(x=df_daily['Date'], y=df_daily['Orders'], name="Orders", marker_color='lightblue'),
               secondary_y=False,
           )
           
           fig_daily.add_trace(
               go.Scatter(x=df_daily['Date'], y=df_daily['Revenue'], name="Revenue", 
                         line=dict(color='red', width=3), mode='lines+markers'),
               secondary_y=True,
           )
           
           fig_daily.update_xaxes(title_text="Date")
           fig_daily.update_yaxes(title_text="Number of Orders", secondary_y=False)
           fig_daily.update_yaxes(title_text="Revenue (₹)", secondary_y=True)
           fig_daily.update_layout(title_text="📈 Daily Orders and Revenue Trend (Last 30 Days)")
           
           st.plotly_chart(fig_daily, use_container_width=True)
       
       col1, col2 = st.columns(2)
       
       with col1:
           # Order status distribution
           status_counts = {}
           for order in orders:
               status = order.get('status', 'unknown').replace('_', ' ').title()
               status_counts[status] = status_counts.get(status, 0) + 1
           
           fig_status = px.pie(
               values=list(status_counts.values()),
               names=list(status_counts.keys()),
               title="📊 Order Status Distribution",
               color_discrete_sequence=px.colors.qualitative.Set3
           )
           st.plotly_chart(fig_status, use_container_width=True)
       
       with col2:
           # Top restaurants by revenue
           restaurant_revenue = {}
           for order in orders:
               if order.get('status') == 'delivered':
                   restaurant = order.get('restaurant_name', 'Unknown')
                   revenue = order.get('restaurant_total', 0)
                   restaurant_revenue[restaurant] = restaurant_revenue.get(restaurant, 0) + revenue
           
           if restaurant_revenue:
               top_restaurants = sorted(restaurant_revenue.items(), key=lambda x: x[1], reverse=True)[:8]
               
               fig_restaurants = px.bar(
                   x=[r[1] for r in top_restaurants],
                   y=[r[0] for r in top_restaurants],
                   orientation='h',
                   title="🏆 Top Restaurants by Revenue",
                   labels={'x': 'Revenue (₹)', 'y': 'Restaurant'},
                   color=[r[1] for r in top_restaurants],
                   color_continuous_scale='Blues'
               )
               fig_restaurants.update_layout(showlegend=False)
               st.plotly_chart(fig_restaurants, use_container_width=True)

def admin_system_settings(db):
   """Admin system settings"""
   st.subheader("⚙️ System Settings & Database Management")
   
   # Database status
   st.subheader("🗄️ Database Status")
   
   col1, col2 = st.columns(2)
   
   with col1:
       if db.client:
           st.success("✅ Qdrant database connection active")
           st.info(f"🌐 **Host:** localhost:6333")
       else:
           st.warning("⚠️ Using fallback in-memory storage")
           st.info("💡 Start Qdrant server to enable persistent storage")
   
   with col2:
       # Database statistics
       try:
           collections = ["users", "restaurants", "delivery_agents", "menu_items", "orders", "reviews", "notifications"]
           
           total_records = 0
           for collection in collections:
               count = len(db.get_data_by_filter(collection, {}))
               total_records += count
               st.write(f"**{collection.replace('_', ' ').title()}:** {count} records")
           
           st.metric("📊 Total Records", total_records)
           
       except Exception as e:
           st.error(f"Error getting database stats: {str(e)}")
   
   st.markdown("---")
   
   # System actions
   st.subheader("🔧 System Management")
   
   col1, col2, col3 = st.columns(3)
   
   with col1:
       st.write("**🔄 Data Management**")

       if st.button("📊 Generate Test Orders", type="secondary", help="Create sample orders for testing"):
           restaurants = db.get_data_by_filter('restaurants', {'status': 'active'})
           users = db.get_data_by_filter('users', {})
           
           if restaurants and users:
               for i in range(5):
                   restaurant = restaurants[i % len(restaurants)]
                   user = users[i % len(users)]
                   menu_items = db.get_data_by_filter('menu_items', {'restaurant_id': restaurant['id']})
                   
                   if menu_items:
                       test_order = {
                           'customer_id': user['id'],
                           'restaurant_id': restaurant['id'],
                           'restaurant_name': restaurant['name'],
                           'items': [{
                               'item_id': menu_items[0]['id'],
                               'name': menu_items[0]['name'],
                               'price': menu_items[0]['price'],
                               'quantity': 1,
                               'total': menu_items[0]['price']
                           }],
                           'restaurant_total': menu_items[0]['price'],
                           'status': 'delivered',
                           'payment_method': 'COD',
                           'created_at': (datetime.now() - timedelta(days=i)).isoformat()
                       }
                       
                       db.insert_data('orders', test_order)
               
               st.success("✅ Test orders generated!")
               time.sleep(1)
               st.rerun()
           else:
               st.error("❌ Need restaurants and users to generate test orders")
   
   with col2:
       st.write("**📈 Analytics**")
       
       if st.button("📊 Export Analytics", type="secondary"):
           st.info("📊 Analytics export feature would be implemented here")
       
       if st.button("📋 Generate Report", type="secondary"):
           st.info("📋 Report generation feature would be implemented here")
   
   with col3:
       st.write("**⚠️ Danger Zone**")
       
       if st.button("⚠️ Clear All Orders", type="secondary"):
           st.error("🔒 This feature is disabled for safety!")
       
       if st.button("⚠️ Reset Database", type="secondary"):
           st.error("🔒 This feature is disabled for safety!")
   
   st.markdown("---")
   
   # System logs (simplified)
   st.subheader("📋 Recent System Activity")
   
   # Get recent orders as system activity
   orders = db.get_data_by_filter('orders', {})
   recent_orders = sorted(orders, key=lambda x: x.get('created_at', ''), reverse=True)[:10]
   
   st.write("**Recent Order Activities:**")
   for order in recent_orders:
       status_emoji = {"placed": "🔵", "confirmed": "🟡", "preparing": "🟠", 
                      "out_for_delivery": "🚚", "delivered": "✅", "cancelled": "❌"}.get(order.get('status'), "⚪")
       
       activity_time = order.get('created_at', '')[:16]
       st.write(f"{status_emoji} {activity_time} - Order #{order['id'][:8]} {order.get('status', 'unknown').replace('_', ' ')} - ₹{order.get('restaurant_total', 0)}")