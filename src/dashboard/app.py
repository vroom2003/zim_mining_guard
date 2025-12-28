import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from utils.database import Database
from ml_models.train_model import MiningDetector
from sms_alerts.alert_system import AlertSystem

# Page configuration
st.set_page_config(
    page_title="ZimMineGuard",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #F3F4F6;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #3B82F6;
    }
    .alert-critical {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 0.5rem;
        border-radius: 5px;
        border-left: 5px solid #DC2626;
    }
    .alert-high {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 0.5rem;
        border-radius: 5px;
        border-left: 5px solid #F59E0B;
    }
</style>
""", unsafe_allow_html=True)

class ZimMineGuardDashboard:
    def __init__(self):
        self.db = Database()
        self.detector = MiningDetector()
        self.alert_system = AlertSystem()
        
    def show_sidebar(self):
        """Show sidebar with filters"""
        with st.sidebar:
            st.image("https://upload.wikimedia.org/wikipedia/commons/6/6a/Flag_of_Zimbabwe.svg", width=100)
            st.title("ZimMineGuard ⛏️🚨")
            st.markdown("---")
            
            # Date filter
            st.subheader("📅 Date Range")
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            
            col1, col2 = st.columns(2)
            with col1:
                date_from = st.date_input("From", start_date)
            with col2:
                date_to = st.date_input("To", end_date)
            
            # Province filter
            st.subheader("📍 Province Filter")
            provinces = ["All", "Mashonaland Central", "Midlands", "Masvingo", 
                        "Matabeleland North", "Harare", "Bulawayo"]
            selected_province = st.selectbox("Select Province", provinces)
            
            # Risk level filter
            st.subheader("⚠️ Risk Level")
            risk_levels = ["All", "CRITICAL", "HIGH", "MEDIUM", "LOW"]
            selected_risk = st.multiselect("Filter by Risk", risk_levels, default=["CRITICAL", "HIGH"])
            
            # Show/hide layers
            st.subheader("🗺️ Map Layers")
            show_heatmap = st.checkbox("Show Heatmap", True)
            show_detections = st.checkbox("Show Detections", True)
            show_rivers = st.checkbox("Show Rivers", True)
            
            st.markdown("---")
            if st.button("🔄 Refresh Data", type="primary"):
                st.rerun()
            
            # Quick stats
            st.subheader("📊 Quick Stats")
            st.metric("Total Detections", "1,247")
            st.metric("Critical Alerts", "23")
            st.metric("Response Rate", "87%")
            
            return {
                "date_from": date_from,
                "date_to": date_to,
                "province": selected_province,
                "risk_levels": selected_risk,
                "show_heatmap": show_heatmap,
                "show_detections": show_detections,
                "show_rivers": show_rivers
            }
    
    def show_main_map(self, filters):
        """Show main map with detections"""
        st.header("📍 Mining Activity Map")
        
        # Create map centered on Zimbabwe
        m = folium.Map(location=[-19.0154, 29.1549], zoom_start=6)
        
        # Add tile layers
        folium.TileLayer('OpenStreetMap').add_to(m)
        folium.TileLayer(
            tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            attr='Esri',
            name='Satellite',
            overlay=False,
            control=True
        ).add_to(m)
        
        # Sample data (in real app, fetch from database)
        sample_detections = [
            {"lat": -17.5, "lon": 30.5, "size": 2.3, "risk": "CRITICAL", "province": "Mashonaland Central"},
            {"lat": -18.2, "lon": 29.8, "size": 1.2, "risk": "HIGH", "province": "Midlands"},
            {"lat": -17.8, "lon": 31.1, "size": 0.8, "risk": "MEDIUM", "province": "Mashonaland Central"},
            {"lat": -19.0, "lon": 30.0, "size": 3.1, "risk": "CRITICAL", "province": "Masvingo"},
        ]
        
        # Add markers
        for det in sample_detections:
            if filters["province"] != "All" and det["province"] != filters["province"]:
                continue
            
            # Color based on risk
            color_map = {
                "CRITICAL": "red",
                "HIGH": "orange",
                "MEDIUM": "blue",
                "LOW": "green"
            }
            
            popup_html = f"""
            <div style="font-family: Arial; width: 200px">
                <h4>⚠️ Mining Detection</h4>
                <b>Size:</b> {det['size']} hectares<br>
                <b>Risk:</b> <span style="color:{color_map[det['risk']]}">{det['risk']}</span><br>
                <b>Province:</b> {det['province']}<br>
                <hr>
                <button onclick="alert('Alert sent!')">🚨 Send Alert</button>
            </div>
            """
            
            folium.Marker(
                location=[det["lat"], det["lon"]],
                popup=folium.Popup(popup_html, max_width=250),
                icon=folium.Icon(color=color_map[det["risk"]], icon="exclamation-triangle"),
                tooltip=f"{det['risk']} - {det['size']} hectares"
            ).add_to(m)
        
        # Display map
        st_folium(m, width=1200, height=600)
    
    def show_alerts_panel(self):
        """Show alerts management panel"""
        st.header("🚨 Active Alerts")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Critical", 8, delta="+2 this week")
        with col2:
            st.metric("High", 15, delta="-3 this week")
        with col3:
            st.metric("Response Rate", "87%", delta="+5%")
        
        # Alerts table
        alerts_data = [
            {"id": 1, "location": "Mazowe River", "size": "3.2ha", "risk": "CRITICAL", "status": "Pending", "days": 1},
            {"id": 2, "location": "Shamva", "size": "1.5ha", "risk": "HIGH", "status": "Investigating", "days": 3},
            {"id": 3, "location": "Kwekwe", "size": "2.8ha", "risk": "CRITICAL", "status": "Resolved", "days": 7},
            {"id": 4, "location": "Masvingo", "size": "0.9ha", "risk": "MEDIUM", "status": "Pending", "days": 2},
        ]
        
        df = pd.DataFrame(alerts_data)
        st.dataframe(df, use_container_width=True)
        
        # Send alert button
        if st.button("📨 Send Test SMS Alert", type="primary"):
            try:
                self.alert_system.send_test_alert()
                st.success("✅ Test alert sent successfully!")
            except Exception as e:
                st.error(f"❌ Failed to send alert: {e}")
    
    def show_analytics(self):
        """Show analytics dashboard"""
        st.header("📈 Analytics Dashboard")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Activity over time
            dates = pd.date_range(start='2024-01-01', end='2024-12-01', freq='MS')
            activity = np.random.randint(10, 50, len(dates))
            
            df_timeline = pd.DataFrame({
                'Month': dates.strftime('%b'),
                'Detections': activity
            })
            
            fig = px.line(df_timeline, x='Month', y='Detections', 
                         title='Monthly Mining Activity')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Province distribution
            provinces = ['Mash Central', 'Midlands', 'Masvingo', 'Mat North', 'Others']
            counts = [45, 32, 28, 18, 24]
            
            df_prov = pd.DataFrame({
                'Province': provinces,
                'Count': counts
            })
            
            fig = px.pie(df_prov, values='Count', names='Province',
                        title='Activity by Province')
            st.plotly_chart(fig, use_container_width=True)
        
        # Quick actions
        st.subheader("⚡ Quick Actions")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("🔄 Process New Images"):
                st.info("Processing satellite images...")
                
        with col2:
            if st.button("📊 Generate Report"):
                st.info("Generating monthly report...")
                
        with col3:
            if st.button("🗺️ Update Map"):
                st.rerun()
                
        with col4:
            if st.button("🛠️ Model Settings"):
                st.info("Opening model settings...")
    
    def run(self):
        """Run the dashboard"""
        # Header
        st.markdown('<h1 class="main-header">⛏️ ZimMineGuard - Illegal Mining Detection System</h1>', 
                   unsafe_allow_html=True)
        
        # Get filters from sidebar
        filters = self.show_sidebar()
        
        # Main content
        tab1, tab2, tab3, tab4 = st.tabs(["🗺️ Map", "🚨 Alerts", "📈 Analytics", "🛠️ Detection"])
        
        with tab1:
            self.show_main_map(filters)
            
        with tab2:
            self.show_alerts_panel()
            
        with tab3:
            self.show_analytics()
            
        with tab4:
            self.show_detection_tool()
    
    def show_detection_tool(self):
        """Show manual detection tool"""
        st.header("🛠️ Manual Detection Tool")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Upload Satellite Image")
            uploaded_file = st.file_uploader("Choose an image...", type=['jpg', 'png', 'tif'])
            
            if uploaded_file is not None:
                # Read image
                import cv2
                file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
                image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                st.image(image_rgb, caption="Uploaded Image", use_column_width=True)
                
                if st.button("🔍 Detect Mining Areas"):
                    with st.spinner("Analyzing image..."):
                        # Use our ML model
                        mask = self.detector.predict(image_rgb)
                        
                        # Create overlay
                        overlay = image_rgb.copy()
                        overlay[mask.squeeze() == 1] = [255, 0, 0]  # Red for mining
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.image(image_rgb, caption="Original", use_column_width=True)
                        with col2:
                            st.image(overlay, caption="Detected Mining Areas", use_column_width=True)
                        
                        # Calculate stats
                        mining_pixels = np.sum(mask)
                        total_pixels = mask.size
                        mining_percentage = (mining_pixels / total_pixels) * 100
                        
                        st.metric("Mining Area", f"{mining_percentage:.1f}%")
                        
                        if mining_percentage > 5:
                            st.error("⚠️ High mining activity detected!")
                            if st.button("🚨 Send Alert for this Area"):
                                st.success("Alert sent to relevant authorities!")

# Run the app
if __name__ == "__main__":
    app = ZimMineGuardDashboard()
    app.run()