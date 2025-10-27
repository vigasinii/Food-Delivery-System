import streamlit as st
import pandas as pd
import plotly.express as px
import time
from datetime import datetime, timedelta
from qdrant_manager import get_qdrant_manager

def delivery_agent_dashboard():
    """Delivery agent dashboard interface"""
    db = get_qdrant_manager()
    agent_data = db.get_data_by_id('delivery_agents', st.session_state.current_user)
    
    if not agent_data:
        st.error("❌ Delivery agent data not found!")
        return
    
    st.title(f"🛵 {agent_data.get('name', 'Agent')} - Delivery Dashboard")
    
    # Quick status indicator
    status = agent_data.get('status', 'offline')
    status_colors = {"available": "🟢", "busy": "🟡", "offline": "🔴"}
    st.write(f"**Status:** {status_colors.get(status, '⚪')} {status.title()}")
    
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox("Go to", [
        "📋 Available Orders",  # NEW: Added available orders section
        "🚚 My Deliveries", 
        "💰 Earnings", 
        "👤 Profile"
    ])
    
    # Status toggle in sidebar
    st.sidebar.markdown("---")
    st.sidebar.subheader("📊 Status Control")
    current_status = agent_data.get('status', 'available')
    new_status = st.sidebar.selectbox("Change Status", 
                                    ["available", "busy", "offline"], 
                                    index=["available", "busy", "offline"].index(current_status))
    
    if new_status != current_status:
        if st.sidebar.button("🔄 Update Status", type="primary"):
            db.update_data('delivery_agents', st.session_state.current_user, {'status': new_status})
            st.success(f"✅ Status updated to {new_status}")
            time.sleep(1)
            st.rerun()
    
    # Quick stats in sidebar
    orders = db.get_data_by_filter('orders', {'delivery_agent_id': agent_data['id']})
    active_deliveries = len([o for o in orders if o.get('status') == 'out_for_delivery'])
    
    # Get available orders count
    available_orders = db.get_data_by_filter('orders', {'status': 'confirmed'})
    available_count = len([o for o in available_orders if not o.get('delivery_agent_id')])
    
    st.sidebar.markdown("---")
    st.sidebar.metric("📋 Available Orders", available_count)
    st.sidebar.metric("🚚 Active Deliveries", active_deliveries)
    st.sidebar.metric("💰 Total Earnings", f"₹{agent_data.get('earnings', 0):,.0f}")
    st.sidebar.metric("📊 Total Deliveries", agent_data.get('total_deliveries', 0))
    
    if st.sidebar.button("🚪 Logout", type="secondary"):
        st.session_state.current_user = None
        st.session_state.user_type = None
        st.rerun()
    
    # Route to appropriate page
    if page == "📋 Available Orders":
        available_orders_page(db, agent_data)
    elif page == "🚚 My Deliveries":
        agent_deliveries(db, agent_data)
    elif page == "💰 Earnings":
        agent_earnings(db, agent_data)
    elif page == "👤 Profile":
        agent_profile(db, agent_data)
def show_order_details(order):
    """Show detailed order information in a beautiful modal-like display"""
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #e8f4f8 0%, #d1ecf1 100%); 
                padding: 2rem; border-radius: 15px; margin: 1rem 0; 
                box-shadow: 0 8px 30px rgba(0,0,0,0.1); border: 1px solid #b3d9e6;">
        <h3 style="color: #2c3e50; text-align: center; margin-bottom: 1.5rem;">
            📋 Order Details - #{order['id'][:8]}
        </h3>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #fff9e6 0%, #fff3cd 100%); 
                    padding: 1.5rem; border-radius: 12px; margin: 1rem 0;
                    border-left: 4px solid #ffc107;">
            <h4 style="color: #856404; margin-top: 0;">📋 Order Information</h4>
        """, unsafe_allow_html=True)
        
        st.write(f"• **Order ID:** `{order['id'][:12]}...`")
        st.write(f"• **Restaurant:** {order.get('restaurant_name', 'N/A')}")
        st.write(f"• **Order Value:** ₹{order.get('restaurant_total', 0):,}")
        st.write(f"• **Order Time:** {order.get('created_at', 'N/A')}")
        st.write(f"• **Customer ID:** `{order.get('customer_id', 'N/A')[:8]}...`")
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("""
        <div style="background: linear-gradient(135deg, #e8f5e8 0%, #c8e6c9 100%); 
                    padding: 1.5rem; border-radius: 12px; margin: 1rem 0;
                    border-left: 4px solid #4caf50;">
            <h4 style="color: #2e7d32; margin-top: 0;">🍽️ Order Items</h4>
        """, unsafe_allow_html=True)
        
        if order.get('items'):
            total_items = 0
            for item in order['items']:
                item_total = item.get('price', 0) * item['quantity']
                total_items += item['quantity']
                st.write(f"• **{item['name']}** × {item['quantity']} = ₹{item_total:,}")
            st.write(f"**Total Items:** {total_items}")
        else:
            st.write("• No items information available")
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #f3e5f5 0%, #e1bee7 100%); 
                    padding: 1.5rem; border-radius: 12px; margin: 1rem 0;
                    border-left: 4px solid #9c27b0;">
            <h4 style="color: #6a1b9a; margin-top: 0;">📍 Pickup & Delivery</h4>
        """, unsafe_allow_html=True)
        
        st.write("**🏪 Pickup Address:**")
        st.write(order.get('restaurant_address', 'Address not provided'))
        
        st.write("**🎯 Delivery Address:**")  
        st.write
def available_orders_page(db, agent_data: dict):
    """Show available orders for delivery agents to accept"""
    st.subheader("📋 Available Orders")
    
    # Check if agent is available
    if agent_data.get('status') != 'available':
        st.warning("⚠️ You need to be 'Available' to see and accept new orders. Please update your status in the sidebar.")
        return
    
    # Get orders that are confirmed but not assigned to any delivery agent
    all_confirmed_orders = db.get_data_by_filter('orders', {'status': 'confirmed'})
    available_orders = [o for o in all_confirmed_orders if not o.get('delivery_agent_id')]
    
    if not available_orders:
        st.info("📋 No orders available for pickup at the moment. Check back soon!")
        return
    
    st.success(f"🎯 {len(available_orders)} orders available for pickup")
    
    # Sort by creation time (newest first)
    available_orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    for order in available_orders:
        with st.container():
            # Calculate estimated earnings and distance (you can enhance this with real distance calculation)
            delivery_fee = 50
            estimated_time = "20-30 mins"  # You can calculate based on distance
            
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**🏪 {order.get('restaurant_name', 'Restaurant')}**")
                st.write(f"**📍 Pickup:** {order.get('restaurant_address', 'Address not provided')}")
                st.write(f"**🎯 Delivery:** {order.get('delivery_address', 'Address not provided')}")
                
                # Show order items
                if order.get('items'):
                    items_text = ", ".join([f"{item['name']} x{item['quantity']}" for item in order['items'][:3]])
                    if len(order['items']) > 3:
                        items_text += f" +{len(order['items']) - 3} more"
                    st.write(f"**🍽️ Items:** {items_text}")
            
            with col2:
                st.write(f"**💰 Order Value:** ₹{order.get('restaurant_total', 0)}")
                st.write(f"**💵 Your Earnings:** ₹{delivery_fee}")
                st.write(f"**⏱️ Est. Time:** {estimated_time}")
                st.write(f"**🕐 Ordered:** {order.get('created_at', '')[:16]}")
            
            with col3:
                st.write(" ")  # Spacing
                if st.button(f"✅ Accept Order", key=f"accept_{order['id']}", 
                           type="primary", use_container_width=True):
                    # Assign order to this delivery agent
                    update_data = {
                        'delivery_agent_id': agent_data['id'],
                        'status': 'out_for_delivery',
                        'pickup_time': datetime.now().isoformat(),
                        'estimated_delivery': (datetime.now() + timedelta(minutes=30)).isoformat()
                    }
                    
                    if db.update_data('orders', order['id'], update_data):
                        # Update agent status to busy
                        db.update_data('delivery_agents', agent_data['id'], {'status': 'busy'})
                        
                        # Add notification to customer
                        customer_notification = {
                            'user_id': order['customer_id'],
                            'message': f"Great news! Your order from {order.get('restaurant_name', 'restaurant')} is out for delivery! 🚚",
                            'type': 'info',
                            'created_at': datetime.now().isoformat(),
                            'read': False
                        }
                        db.insert_data('notifications', customer_notification)
                        
                        # Add notification to restaurant
                        restaurant_notification = {
                            'user_id': order['restaurant_id'],
                            'message': f"Order #{order['id'][:8]} has been picked up by delivery agent {agent_data.get('name', 'Agent')} 🛵",
                            'type': 'info',
                            'created_at': datetime.now().isoformat(),
                            'read': False
                        }
                        db.insert_data('notifications', restaurant_notification)
                        
                        st.success(f"✅ Order accepted! You are now out for delivery.")
                        time.sleep(2)
                        st.rerun()
                    else:
                        st.error("❌ Failed to accept order. Please try again.")
                
                # Show more details button
                if st.button(f"👁️ View Details", key=f"details_{order['id']}", 
                           use_container_width=True):
                    show_order_details(order)
            
            st.markdown("---")

def show_order_details(order):
    """Show detailed order information in a modal-like expander"""
    with st.expander(f"📋 Order Details - #{order['id'][:8]}", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**📋 Order Information**")
            st.write(f"• **Order ID:** {order['id']}")
            st.write(f"• **Restaurant:** {order.get('restaurant_name', 'N/A')}")
            st.write(f"• **Order Value:** ₹{order.get('restaurant_total', 0)}")
            st.write(f"• **Order Time:** {order.get('created_at', '')}")
            st.write(f"• **Customer ID:** {order.get('customer_id', 'N/A')[:8]}")
            
            st.write("**🍽️ Order Items**")
            if order.get('items'):
                for item in order['items']:
                    st.write(f"• {item['name']} x{item['quantity']} - ₹{item.get('price', 0) * item['quantity']}")
            else:
                st.write("• No items listed")
        
        with col2:
            st.write("**📍 Addresses**")
            st.write(f"**🏪 Pickup from:**")
            st.write(order.get('restaurant_address', 'Address not provided'))
            
            st.write(f"**🎯 Deliver to:**")
            st.write(order.get('delivery_address', 'Address not provided'))
            
            st.write("**💰 Earnings Breakdown**")
            st.write(f"• **Delivery Fee:** ₹50")
            st.write(f"• **Distance Bonus:** ₹0")  # You can add distance-based bonus
            st.write(f"• **Total Earnings:** ₹50")
            
            # You can add map integration here
            st.info("🗺️ Map integration can be added here")

def agent_deliveries(db, agent_data: dict):
    """Delivery agent orders management with beautiful styling"""
    st.markdown('<h2 style="color: #333; text-align: center; margin: 2rem 0;">🚚 My Deliveries</h2>', unsafe_allow_html=True)
    
    # Get assigned orders
    orders = db.get_data_by_filter('orders', {'delivery_agent_id': agent_data['id']})
    orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    if not orders:
        st.markdown("""
        <div class="info-box">
            <h4>🚚 No Deliveries Yet</h4>
            <p>No deliveries assigned yet! Go to 'Available Orders' to accept new orders and start earning.</p>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Quick stats with beautiful cards
    active_deliveries = [o for o in orders if o.get('status') == 'out_for_delivery']
    completed_today = [o for o in orders if o.get('status') == 'delivered' and o.get('created_at', '').startswith(datetime.now().date().isoformat())]
    total_completed = [o for o in orders if o.get('status') == 'delivered']
    avg_rating = agent_data.get('rating', 0)
    
    # Stats cards with gradients
    col1, col2, col3, col4 = st.columns(4)
    
    stats = [
        ("🔥", "Active", len(active_deliveries), "#ff6b6b", "#ee5a24"),
        ("📅", "Today", len(completed_today), "#4834d4", "#686de0"), 
        ("✅", "Completed", len(total_completed), "#00d2d3", "#01a3a4"),
        ("⭐", f"{avg_rating:.1f}", "Rating", "#feca57", "#ff9ff3")
    ]
    
    for col, (icon, label, value, color1, color2) in zip([col1, col2, col3, col4], stats):
        with col:
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, {color1} 0%, {color2} 100%); 
                        padding: 1.5rem; border-radius: 12px; text-align: center; color: white;
                        box-shadow: 0 4px 15px rgba(0,0,0,0.1); margin: 0.5rem 0;">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">{icon}</div>
                <div style="font-size: 1.8rem; font-weight: bold; margin-bottom: 0.3rem;">{value}</div>
                <div style="font-size: 0.9rem; opacity: 0.9;">{label}</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Active deliveries section
    if active_deliveries:
        st.markdown('<h3 style="color: #e74c3c;">🔥 Active Deliveries</h3>', unsafe_allow_html=True)
        
        for order in active_deliveries:
            st.markdown(f"""
            <div class="active-order-card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <h4 style="margin: 0; color: #d35400;">🚚 Order #{order['id'][:8]}</h4>
                    <div style="background: #e67e22; color: white; padding: 0.3rem 0.8rem; border-radius: 15px; font-size: 0.9rem; font-weight: bold;">
                        ₹{order.get('restaurant_total', 0)} • {order.get('restaurant_name', 'N/A')}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown(f"""
                **🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}  
                **👤 Customer ID:** `{order.get('customer_id', 'N/A')[:8]}...`  
                **💰 Order Value:** ₹{order.get('restaurant_total', 0):,}  
                **💵 Delivery Fee:** ₹50
                """)
            
            with col2:
                pickup_time = order.get('pickup_time', order.get('created_at', ''))
                est_time = order.get('estimated_delivery', '')
                st.markdown(f"""
                **🕐 Pickup Time:** {pickup_time[:16]}  
                **📍 Delivery Address:** {order.get('delivery_address', 'Address not provided')[:50]}...  
                **⏰ Est. Delivery:** {est_time[:16] if est_time else 'N/A'}
                """)
            
            # Order items summary
            if order.get('items'):
                st.markdown("**🍽️ Items:**")
                items_display = []
                for item in order['items'][:3]:  # Show first 3 items
                    items_display.append(f"• {item['name']} ×{item['quantity']}")
                if len(order['items']) > 3:
                    items_display.append(f"• +{len(order['items']) - 3} more items")
                st.markdown("  \n".join(items_display))
            
            # Delivery action buttons
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Mark as Delivered", key=f"deliver_{order['id']}", 
                           type="primary", use_container_width=True):
                    # Update order status
                    db.update_data('orders', order['id'], {
                        'status': 'delivered',
                        'delivered_at': datetime.now().isoformat()
                    })
                    
                    # Update agent status and earnings
                    delivery_fee = 50
                    current_earnings = agent_data.get('earnings', 0)
                    current_deliveries = agent_data.get('total_deliveries', 0)
                    
                    db.update_data('delivery_agents', agent_data['id'], {
                        'status': 'available',
                        'earnings': current_earnings + delivery_fee,
                        'total_deliveries': current_deliveries + 1
                    })
                    
                    # Add customer notification
                    notification = {
                        'user_id': order['customer_id'],
                        'message': f"Your order has been delivered! Enjoy your meal! 🍽️",
                        'type': 'success',
                        'created_at': datetime.now().isoformat(),
                        'read': False
                    }
                    db.insert_data('notifications', notification)
                    
                    st.markdown("""
                    <div class="success-box">
                        <h4>✅ Order Completed!</h4>
                        <p>+₹50 earned! Status updated to 'Available'</p>
                    </div>
                    """, unsafe_allow_html=True)
                    time.sleep(2)
                    st.rerun()
            
            with col2:
                if st.button("🗺️ Get Directions", key=f"directions_{order['id']}", 
                           use_container_width=True):
                    st.markdown("""
                    <div class="info-box">
                        <h5>🗺️ Navigation Integration</h5>
                        <p>Google Maps/Navigation apps integration would be available here</p>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.markdown("---")
    
    # Delivery history section
    st.markdown('<h3 style="color: #27ae60;">📋 Delivery History</h3>', unsafe_allow_html=True)
    completed_orders = [o for o in orders if o.get('status') == 'delivered']
    
    if not completed_orders:
        st.markdown("""
        <div class="info-box">
            <h4>📋 No Completed Deliveries</h4>
            <p>Your completed deliveries will appear here once you finish your first delivery.</p>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Filter options
    col1, col2 = st.columns(2)
    with col1:
        time_filter = st.selectbox("📅 Time Period", ["All", "Today", "Last 7 days", "Last 30 days"])
    with col2:
        sort_order = st.selectbox("🔄 Sort by", ["Newest First", "Oldest First"])
    
    # Apply filters
    filtered_orders = completed_orders
    
    if time_filter != "All":
        if time_filter == "Today":
            today = datetime.now().date().isoformat()
            filtered_orders = [o for o in filtered_orders if o.get('created_at', '').startswith(today)]
        else:
            days_map = {"Last 7 days": 7, "Last 30 days": 30}
            cutoff_date = datetime.now() - timedelta(days=days_map[time_filter])
            filtered_orders = [o for o in filtered_orders 
                             if datetime.fromisoformat(o.get('created_at', '')) > cutoff_date]
    
    if sort_order == "Oldest First":
        filtered_orders.reverse()
    
    st.markdown(f"""
    <div class="success-box">
        <h4>📊 Showing {len(filtered_orders)} completed deliveries</h4>
    </div>
    """, unsafe_allow_html=True)
    
    # Display completed orders
    for order in filtered_orders[:15]:  # Show latest 15
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #d5f4e6 0%, #80e27e 100%); 
                    padding: 1.2rem; border-radius: 12px; margin: 1rem 0;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.08);">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h5 style="margin: 0; color: #27ae60;">✅ Order #{order['id'][:8]}</h5>
                <div style="background: #27ae60; color: white; padding: 0.3rem 0.8rem; border-radius: 15px; font-size: 0.8rem; font-weight: bold;">
                    +₹50 Earned
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"""
            **🏪 Restaurant:** {order.get('restaurant_name', 'N/A')}  
            **💰 Order Value:** ₹{order.get('restaurant_total', 0):,}  
            **💵 Your Earnings:** ₹50
            """)
        
        with col2:
            pickup_time = order.get('pickup_time', order.get('created_at', ''))
            delivered_at = order.get('delivered_at', order.get('created_at', ''))
            st.markdown(f"""
            **🕐 Picked up:** {pickup_time[:16]}  
            **✅ Delivered:** {delivered_at[:16]}  
            **👤 Customer:** `{order.get('customer_id', 'N/A')[:8]}...`
            """)
        
        st.markdown("<br>", unsafe_allow_html=True)

def agent_earnings(db, agent_data: dict):
    """Delivery agent earnings dashboard"""
    st.subheader("💰 Earnings Dashboard")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_earnings = agent_data.get('earnings', 0)
    total_deliveries = agent_data.get('total_deliveries', 0)
    avg_per_delivery = total_earnings / total_deliveries if total_deliveries > 0 else 0
    rating = agent_data.get('rating', 0)
    
    with col1:
        st.metric("💰 Total Earnings", f"₹{total_earnings:,.0f}")
    with col2:
        st.metric("🚚 Total Deliveries", total_deliveries)
    with col3:
        st.metric("📊 Avg per Delivery", f"₹{avg_per_delivery:.0f}")
    with col4:
        st.metric("⭐ Rating", f"{rating:.1f}")
    
    # Get delivered orders for this agent
    delivered_orders = db.get_data_by_filter('orders', {
        'delivery_agent_id': agent_data['id'],
        'status': 'delivered'
    })
    
    if not delivered_orders:
        st.info("💰 No earnings data available yet. Complete your first delivery to see earnings!")
        return
    
    # Time-based earnings
    st.subheader("📊 Earnings Breakdown")
    
    # Today's earnings
    today = datetime.now().date().isoformat()
    today_deliveries = [o for o in delivered_orders if o.get('created_at', '').startswith(today)]
    today_earnings = len(today_deliveries) * 50  # ₹50 per delivery
    
    # This week's earnings
    week_start = (datetime.now() - timedelta(days=datetime.now().weekday())).date().isoformat()
    week_deliveries = [o for o in delivered_orders if o.get('created_at', '') >= week_start]
    week_earnings = len(week_deliveries) * 50
    
    # This month's earnings
    month_start = datetime.now().replace(day=1).date().isoformat()
    month_deliveries = [o for o in delivered_orders if o.get('created_at', '') >= month_start]
    month_earnings = len(month_deliveries) * 50
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📅 Today", f"₹{today_earnings}", f"{len(today_deliveries)} deliveries")
    with col2:
        st.metric("📅 This Week", f"₹{week_earnings}", f"{len(week_deliveries)} deliveries")
    with col3:
        st.metric("📅 This Month", f"₹{month_earnings}", f"{len(month_deliveries)} deliveries")
    
    # Charts
    if delivered_orders:
        # Daily earnings chart
        daily_earnings = {}
        for order in delivered_orders:
            date = order.get('created_at', '')[:10]
            daily_earnings[date] = daily_earnings.get(date, 0) + 50  # ₹50 per delivery
        
        if daily_earnings:
            dates = list(daily_earnings.keys())
            earnings = list(daily_earnings.values())
            
            # Take last 30 days
            if len(dates) > 30:
                dates = dates[-30:]
                earnings = earnings[-30:]
            
            df_earnings = pd.DataFrame({'Date': dates, 'Earnings': earnings})
            df_earnings = df_earnings.sort_values('Date')
            
            fig_earnings = px.line(df_earnings, x='Date', y='Earnings', 
                                 title="📈 Daily Earnings Trend",
                                 markers=True)
            fig_earnings.update_traces(line_color='#2E8B57', line_width=3)
            st.plotly_chart(fig_earnings, use_container_width=True)

def agent_profile(db, agent_data: dict):
    """Delivery agent profile management"""
    st.subheader("👤 My Profile")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.info(f"**👤 Name:** {agent_data.get('name', '')}")
        st.info(f"**📧 Email:** {agent_data.get('email', '')}")
        st.info(f"**📱 Phone:** {agent_data.get('phone', '')}")
    
    with col2:
        status = agent_data.get('status', '')
        status_emoji = {"available": "🟢", "busy": "🟡", "offline": "🔴"}.get(status, "⚪")
        st.info(f"**📊 Status:** {status_emoji} {status.title()}")
        st.metric("⭐ Rating", f"{agent_data.get('rating', 0):.1f}")
        st.metric("🚚 Total Deliveries", agent_data.get('total_deliveries', 0))
        st.metric("💰 Total Earnings", f"₹{agent_data.get('earnings', 0):,.0f}")
    
    st.markdown("---")
    
    # Edit profile
    st.subheader("✏️ Edit Profile")
    
    with st.form("agent_profile_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            new_name = st.text_input("👤 Name", value=agent_data.get('name', ''))
        with col2:
            new_phone = st.text_input("📱 Phone", value=agent_data.get('phone', ''))
        
        submitted = st.form_submit_button("💾 Update Profile", type="primary", use_container_width=True)
        
        if submitted:
            if new_name and new_phone:
                updates = {
                    'name': new_name,
                    'phone': new_phone,
                    'updated_at': datetime.now().isoformat()
                }
                
                if db.update_data('delivery_agents', st.session_state.current_user, updates):
                    st.success("✅ Profile updated successfully!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Failed to update profile!")
            else:
                st.error("⚠️ Name and phone are required fields!")