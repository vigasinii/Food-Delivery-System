import streamlit as st
import hashlib
import uuid
from datetime import datetime
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import PointStruct, Filter, FieldCondition, MatchValue
from typing import Dict, List, Optional, Any
import time

# Qdrant Configuration for local setup
QDRANT_URL = "localhost"
QDRANT_PORT = 6333

class QdrantManager:
    """Manages all Qdrant database operations with fallback support"""
    
    def __init__(self):
        self.client = None
        self.use_fallback = False
        self._connect_to_qdrant()
    
    def _connect_to_qdrant(self):
        """Attempt to connect to Qdrant with retry logic"""
        try:
            # Try to connect to local Qdrant instance
            self.client = QdrantClient(host=QDRANT_URL, port=QDRANT_PORT, timeout=5)
            
            # Test connection by getting collections
            self.client.get_collections()
            
            st.sidebar.success("✅ Connected to Qdrant Database")
            self.use_fallback = False
            self.init_collections()
            
        except Exception as e:
            error_msg = str(e)
            st.sidebar.error("❌ Qdrant Connection Failed")
            st.sidebar.warning(f"⚠️ Error: {error_msg}")
            st.sidebar.info("💡 Using In-Memory Storage (data won't persist)")
            st.sidebar.markdown("---")
            st.sidebar.markdown("**To enable Qdrant:**")
            st.sidebar.code("docker run -p 6333:6333 qdrant/qdrant", language="bash")
            
            self.client = None
            self.use_fallback = True
            self.init_fallback_storage()
    
    def init_collections(self):
        """Initialize all required collections in Qdrant"""
        collections = [
            "users", 
            "restaurants", 
            "delivery_agents", 
            "menu_items", 
            "orders", 
            "reviews", 
            "notifications", 
            "admin_logs",
            "cart"
        ]
        
        try:
            existing_collections = [col.name for col in self.client.get_collections().collections]
            
            for collection_name in collections:
                if collection_name not in existing_collections:
                    try:
                        self.client.create_collection(
                            collection_name=collection_name,
                            vectors_config=models.VectorParams(
                                size=384,
                                distance=models.Distance.COSINE
                            ),
                        )
                        print(f"✅ Created collection: {collection_name}")
                    except Exception as e:
                        print(f"⚠️ Error creating collection {collection_name}: {str(e)}")
        except Exception as e:
            st.error(f"Error initializing collections: {str(e)}")
    
    def init_fallback_storage(self):
        """Initialize fallback in-memory storage if Qdrant is unavailable"""
        if 'fallback_data' not in st.session_state:
            st.session_state.fallback_data = {
                'users': {},
                'restaurants': {},
                'delivery_agents': {},
                'menu_items': {},
                'orders': {},
                'reviews': {},
                'notifications': {},
                'admin_logs': {},
                'cart': {}
            }
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate a simple deterministic embedding for text using hashing"""
        if not text:
            text = "empty"
        
        # Create a more comprehensive hash-based embedding
        hash_obj = hashlib.sha256(text.encode())
        hash_hex = hash_obj.hexdigest()
        
        embedding = []
        
        # Generate 384-dimensional vector from hash
        for i in range(384):
            # Use different parts of the hash for each dimension
            idx = (i * 2) % len(hash_hex)
            chunk = hash_hex[idx:idx+2]
            val = int(chunk, 16) / 255.0  # Normalize to [0, 1]
            embedding.append(val)
        
        return embedding
    
    def insert_data(self, collection_name: str, data: Dict[str, Any], doc_id: str = None) -> str:
        """Insert data into collection (Qdrant or fallback)"""
        # Add timestamp if not present
        if 'created_at' not in data:
            data['created_at'] = datetime.now().isoformat()
        
        # Generate ID if not provided
        doc_id = doc_id or str(uuid.uuid4())
        
        # Use fallback storage if Qdrant is not available
        if self.use_fallback or self.client is None:
            if collection_name not in st.session_state.fallback_data:
                st.session_state.fallback_data[collection_name] = {}
            st.session_state.fallback_data[collection_name][doc_id] = data.copy()
            return doc_id
        
        # Use Qdrant
        try:
            # Create searchable text from relevant fields
            searchable_fields = ['name', 'email', 'description', 'cuisine', 'category', 
                               'address', 'phone', 'status', 'restaurant_name']
            searchable_text = " ".join([
                str(data.get(field, '')) for field in searchable_fields 
                if field in data and data[field]
            ])
            
            # Generate embedding
            vector = self.generate_embedding(searchable_text)
            
            # Create point
            point = PointStruct(
                id=doc_id,
                vector=vector,
                payload=data
            )
            
            # Insert into Qdrant
            self.client.upsert(
                collection_name=collection_name,
                points=[point]
            )
            
            return doc_id
            
        except Exception as e:
            st.error(f"Error inserting data into {collection_name}: {str(e)}")
            return None
    
    def get_data_by_filter(self, collection_name: str, filter_conditions: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get data using filters"""
        # Use fallback storage
        if self.use_fallback or self.client is None:
            results = []
            collection_data = st.session_state.fallback_data.get(collection_name, {})
            
            for doc_id, data in collection_data.items():
                if not filter_conditions:  # No filter, return all
                    results.append({**data, 'id': doc_id})
                else:
                    # Check if all filter conditions match
                    match = True
                    for key, value in filter_conditions.items():
                        if key not in data or data[key] != value:
                            match = False
                            break
                    if match:
                        results.append({**data, 'id': doc_id})
            
            return results
        
        # Use Qdrant
        try:
            # Build filter conditions
            conditions = []
            for key, value in filter_conditions.items():
                conditions.append(
                    FieldCondition(
                        key=key, 
                        match=MatchValue(value=value)
                    )
                )
            
            # Create filter object
            if conditions:
                filter_obj = Filter(must=conditions)
            else:
                filter_obj = None
            
            # Scroll through all matching documents
            search_result = self.client.scroll(
                collection_name=collection_name,
                scroll_filter=filter_obj,
                limit=10000,
                with_payload=True
            )
            
            # Return results with ID
            return [{**point.payload, 'id': point.id} for point in search_result[0]]
            
        except Exception as e:
            st.error(f"Error getting data from {collection_name}: {str(e)}")
            return []
    
    def get_data_by_id(self, collection_name: str, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get single document by ID"""
        # Use fallback storage
        if self.use_fallback or self.client is None:
            data = st.session_state.fallback_data.get(collection_name, {}).get(doc_id)
            return {**data, 'id': doc_id} if data else None
        
        # Use Qdrant
        try:
            result = self.client.retrieve(
                collection_name=collection_name,
                ids=[doc_id],
                with_payload=True
            )
            
            if result and len(result) > 0:
                return {**result[0].payload, 'id': result[0].id}
            return None
            
        except Exception as e:
            st.error(f"Error getting document by ID: {str(e)}")
            return None
    
    def update_data(self, collection_name: str, doc_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing document"""
        # Add updated timestamp
        updates['updated_at'] = datetime.now().isoformat()
        
        # Use fallback storage
        if self.use_fallback or self.client is None:
            if doc_id in st.session_state.fallback_data.get(collection_name, {}):
                st.session_state.fallback_data[collection_name][doc_id].update(updates)
                return True
            return False
        
        # Use Qdrant
        try:
            # Get existing data
            existing = self.get_data_by_id(collection_name, doc_id)
            if not existing:
                return False
            
            # Merge updates
            existing.update(updates)
            existing.pop('id', None)  # Remove ID from payload
            
            # Re-insert with updated data
            self.insert_data(collection_name, existing, doc_id)
            return True
            
        except Exception as e:
            st.error(f"Error updating document: {str(e)}")
            return False
    
    def delete_data(self, collection_name: str, doc_id: str) -> bool:
        """Delete document by ID"""
        # Use fallback storage
        if self.use_fallback or self.client is None:
            if doc_id in st.session_state.fallback_data.get(collection_name, {}):
                del st.session_state.fallback_data[collection_name][doc_id]
                return True
            return False
        
        # Use Qdrant
        try:
            self.client.delete(
                collection_name=collection_name,
                points_selector=models.PointIdsList(points=[doc_id])
            )
            return True
            
        except Exception as e:
            st.error(f"Error deleting document: {str(e)}")
            return False
    
    def search_similar(self, collection_name: str, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search for similar documents using vector similarity"""
        # Fallback: simple text matching
        if self.use_fallback or self.client is None:
            results = []
            query_lower = query_text.lower()
            
            for doc_id, data in st.session_state.fallback_data.get(collection_name, {}).items():
                # Simple text matching in searchable fields
                searchable_text = " ".join([
                    str(v).lower() for k, v in data.items() 
                    if k in ['name', 'email', 'description', 'cuisine', 'category']
                ])
                
                if query_lower in searchable_text:
                    results.append({**data, 'id': doc_id})
            
            return results[:limit]
        
        # Use Qdrant vector search
        try:
            query_vector = self.generate_embedding(query_text)
            
            search_result = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                with_payload=True
            )
            
            return [{**hit.payload, 'id': hit.id, 'score': hit.score} for hit in search_result]
            
        except Exception as e:
            st.error(f"Error searching: {str(e)}")
            return []
    
    def get_collection_size(self, collection_name: str) -> int:
        """Get the number of documents in a collection"""
        if self.use_fallback or self.client is None:
            return len(st.session_state.fallback_data.get(collection_name, {}))
        
        try:
            collection_info = self.client.get_collection(collection_name)
            return collection_info.points_count
        except Exception as e:
            return 0
    
    def clear_collection(self, collection_name: str) -> bool:
        """Clear all documents from a collection (use with caution!)"""
        if self.use_fallback or self.client is None:
            st.session_state.fallback_data[collection_name] = {}
            return True
        
        try:
            # Delete collection and recreate it
            self.client.delete_collection(collection_name)
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=384,
                    distance=models.Distance.COSINE
                ),
            )
            return True
        except Exception as e:
            st.error(f"Error clearing collection: {str(e)}")
            return False


# Singleton pattern for QdrantManager
@st.cache_resource
def get_qdrant_manager():
    """Get a cached instance of QdrantManager (singleton pattern)"""
    return QdrantManager()


# Utility functions for common operations
def hash_password(password: str) -> str:
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    return hash_password(password) == hashed


def create_admin_user(db: QdrantManager):
    """Create default admin user if it doesn't exist"""
    admin_email = "admin@fooddelivery.com"
    existing_admin = db.get_data_by_filter('users', {'email': admin_email})
    
    if not existing_admin:
        admin_data = {
            'email': admin_email,
            'password': hash_password('admin123'),
            'name': 'System Admin',
            'user_type': 'admin',
            'phone': '9876543210',
            'created_at': datetime.now().isoformat()
        }
        db.insert_data('users', admin_data)
        return True
    return False


def seed_sample_data(db: QdrantManager):
    """Seed database with sample data for testing"""
    # Check if data already exists
    existing_restaurants = db.get_data_by_filter('restaurants', {})
    if existing_restaurants:
        return False
    
    # Sample restaurants
    restaurants = [
        {
            'name': 'Pizza Palace',
            'email': 'pizza@fooddelivery.com',
            'password': hash_password('restaurant123'),
            'phone': '9876543211',
            'address': '123 Main Street, City',
            'cuisine': 'Italian',
            'rating': 4.5,
            'status': 'active',
            'user_type': 'restaurant'
        },
        {
            'name': 'Burger Hub',
            'email': 'burger@fooddelivery.com',
            'password': hash_password('restaurant123'),
            'phone': '9876543212',
            'address': '456 Oak Avenue, City',
            'cuisine': 'American',
            'rating': 4.2,
            'status': 'active',
            'user_type': 'restaurant'
        }
    ]
    
    for restaurant in restaurants:
        db.insert_data('restaurants', restaurant)
    
    # Sample delivery agents
    agents = [
        {
            'name': 'John Rider',
            'email': 'john@fooddelivery.com',
            'password': hash_password('agent123'),
            'phone': '9876543213',
            'vehicle_type': 'Bike',
            'status': 'available',
            'rating': 4.7,
            'total_deliveries': 0,
            'earnings': 0,
            'user_type': 'delivery_agent'
        }
    ]
    
    for agent in agents:
        db.insert_data('delivery_agents', agent)
    
    return True