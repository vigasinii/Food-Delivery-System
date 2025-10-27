import streamlit as st
import hashlib
from datetime import datetime
from qdrant_manager import get_qdrant_manager



def init_session_state():
    """Initialize session state variables"""
    if 'current_user' not in st.session_state:
        st.session_state.current_user = None
    if 'user_type' not in st.session_state:
        st.session_state.user_type = None
    if 'cart' not in st.session_state:
        st.session_state.cart = {}
    
    # Initialize sample data if collections are empty
  
    db = get_qdrant_manager()


def add_to_cart(item: dict, quantity: int, restaurant: dict):
    """Add item to cart"""
    if 'cart' not in st.session_state:
        st.session_state.cart = {}
    
    item_key = f"{item['id']}_{restaurant['id']}"
    
    if item_key in st.session_state.cart:
        st.session_state.cart[item_key]['quantity'] += quantity
    else:
        st.session_state.cart[item_key] = {
            'item': item,
            'restaurant': restaurant,
            'quantity': quantity
        }