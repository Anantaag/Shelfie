import streamlit as st
import os
import sys
import re

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import backend modules
from shelfie.backend.config import GOOGLE_CLOUD_ENABLED
from shelfie.backend.services import (
    get_nutritional_info,
    get_meal_suggestions_from_image,
    get_meal_suggestions_from_text,
    text_to_speech,
    translate_response,
    save_to_bigquery
)
from shelfie.backend.utils import extract_nutrition_values

# Set page config
st.set_page_config(
    page_title="Shelfie - Food Analysis App",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_css():
    """Load custom CSS styling for the app"""
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700;800&display=swap');
        
        * {
            font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        
        .main {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #4facfe 75%, #00f2fe 100%);
            background-size: 400% 400%;
            animation: gradientShift 15s ease infinite;
            color: white;
            min-height: 100vh;
        }
        
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        .stApp {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #4facfe 75%, #00f2fe 100%);
            background-size: 400% 400%;
            animation: gradientShift 15s ease infinite;
        }
        
        h1, h2, h3, h4, h5, h6 {
            color: white !important;
            font-weight: 700 !important;
        }
        
        .main-header {
            text-align: center;
            padding: 3rem 0 2rem 0;
            margin-bottom: 2rem;
            position: relative;
        }
        
        .main-header::before {
            content: '';
            position: absolute;
            top: 0;
            left: 50%;
            transform: translateX(-50%);
            width: 200px;
            height: 200px;
            background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
            border-radius: 50%;
            animation: pulse 3s ease-in-out infinite;
        }
        
        @keyframes pulse {
            0%, 100% { transform: translateX(-50%) scale(1); opacity: 0.5; }
            50% { transform: translateX(-50%) scale(1.2); opacity: 0.8; }
        }
        
        .app-title {
            font-size: 4.5rem;
            font-weight: 800;
            background: linear-gradient(135deg, #ff6b6b 0%, #ffd93d 25%, #6bcf7f 50%, #4d96ff 75%, #9b59b6 100%);
            background-size: 300% 300%;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 0.75rem;
            letter-spacing: -2px;
            line-height: 1.1;
            animation: gradientText 5s ease infinite;
            text-shadow: 0 0 30px rgba(255,255,255,0.3);
            position: relative;
            z-index: 1;
        }
        
        @keyframes gradientText {
            0%, 100% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
        }
        
        .app-subtitle {
            color: rgba(255, 255, 255, 0.95);
            font-size: 1.3rem;
            font-weight: 400;
            margin-top: 0.5rem;
            line-height: 1.8;
            max-width: 700px;
            margin-left: auto;
            margin-right: auto;
            text-shadow: 0 2px 10px rgba(0,0,0,0.2);
            position: relative;
            z-index: 1;
        }
        
        /* Premium Card Styling */
        .premium-card {
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border-radius: 24px;
            padding: 2.5rem;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2), 
                        inset 0 1px 0 rgba(255, 255, 255, 0.2);
            border: 1px solid rgba(255, 255, 255, 0.3);
            transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
            margin-bottom: 2rem;
            position: relative;
            overflow: hidden;
        }
        
        .premium-card::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
            opacity: 0;
            transition: opacity 0.5s ease;
        }
        
        .premium-card:hover::before {
            opacity: 1;
        }
        
        .premium-card:hover {
            transform: translateY(-8px) scale(1.02);
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3),
                        inset 0 1px 0 rgba(255, 255, 255, 0.3),
                        0 0 40px rgba(255, 255, 255, 0.1);
            border-color: rgba(255, 255, 255, 0.5);
        }
        
        .card-title {
            font-size: 1.6rem;
            font-weight: 700;
            color: #ffffff;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            letter-spacing: -0.5px;
            text-shadow: 0 2px 10px rgba(0,0,0,0.2);
            position: relative;
            z-index: 1;
        }
        
        /* Button Styling */
        .stButton > button {
            background: linear-gradient(135deg, #ff6b6b 0%, #ffd93d 50%, #6bcf7f 100%);
            background-size: 200% 200%;
            color: white;
            border: none;
            border-radius: 16px;
            padding: 1rem 2.5rem;
            font-weight: 700;
            font-size: 1.1rem;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            box-shadow: 0 8px 30px rgba(255, 107, 107, 0.4),
                        0 0 20px rgba(255, 217, 61, 0.3);
            letter-spacing: 0.5px;
            text-transform: uppercase;
            position: relative;
            overflow: hidden;
            animation: buttonGradient 3s ease infinite;
        }
        
        @keyframes buttonGradient {
            0%, 100% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
        }
        
        .stButton > button::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
            transition: left 0.5s;
        }
        
        .stButton > button:hover::before {
            left: 100%;
        }
        
        .stButton > button:hover {
            transform: translateY(-4px) scale(1.05);
            box-shadow: 0 12px 40px rgba(255, 107, 107, 0.6),
                        0 0 30px rgba(255, 217, 61, 0.5),
                        inset 0 0 20px rgba(255,255,255,0.2);
            background: linear-gradient(135deg, #ff5252 0%, #ffc107 50%, #4caf50 100%);
        }
        
        .stButton > button:active {
            transform: translateY(-2px) scale(1.02);
        }
        
        /* File Uploader Styling */
        .stFileUploader > div {
            border: 3px dashed rgba(255, 255, 255, 0.5);
            border-radius: 20px;
            padding: 3.5rem 2rem;
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        
        .stFileUploader > div::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: conic-gradient(transparent, rgba(255,255,255,0.1), transparent 30%);
            animation: rotate 3s linear infinite;
        }
        
        @keyframes rotate {
            100% { transform: rotate(360deg); }
        }
        
        .stFileUploader > div:hover {
            border-color: rgba(255, 255, 255, 0.8);
            background: rgba(255, 255, 255, 0.15);
            box-shadow: 0 8px 40px rgba(255, 255, 255, 0.2),
                        inset 0 0 30px rgba(255, 255, 255, 0.1);
            transform: scale(1.02);
        }
        
        /* Input Styling */
        .stTextInput > div > div > input {
            border-radius: 16px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            padding: 1rem 1.5rem;
            font-size: 1rem;
            transition: all 0.4s ease;
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(10px);
            color: #ffffff;
            font-weight: 500;
        }
        
        .stTextInput > div > div > input::placeholder {
            color: rgba(255, 255, 255, 0.6);
        }
        
        .stTextInput > div > div > input:focus {
            border-color: rgba(255, 255, 255, 0.8);
            box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.2),
                        0 0 20px rgba(255, 255, 255, 0.3);
            outline: none;
            background: rgba(255, 255, 255, 0.2);
            transform: scale(1.02);
        }
        
        .stTextArea > div > div > textarea {
            border-radius: 16px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            padding: 1rem 1.5rem;
            font-size: 1rem;
            transition: all 0.4s ease;
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(10px);
            color: #ffffff;
            font-weight: 500;
        }
        
        .stTextArea > div > div > textarea::placeholder {
            color: rgba(255, 255, 255, 0.6);
        }
        
        .stTextArea > div > div > textarea:focus {
            border-color: rgba(255, 255, 255, 0.8);
            box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.2),
                        0 0 20px rgba(255, 255, 255, 0.3);
            outline: none;
            background: rgba(255, 255, 255, 0.2);
            transform: scale(1.01);
        }
        
        /* Selectbox Styling */
        .stSelectbox > div > div > select {
            border-radius: 16px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            padding: 1rem 1.5rem;
            font-size: 1rem;
            transition: all 0.4s ease;
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(10px);
            color: #ffffff;
            font-weight: 500;
        }
        
        .stSelectbox > div > div > select:focus {
            border-color: rgba(255, 255, 255, 0.8);
            box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.2),
                        0 0 20px rgba(255, 255, 255, 0.3);
            background: rgba(255, 255, 255, 0.2);
            transform: scale(1.02);
        }
        
        .stSelectbox > div > div > select:hover {
            border-color: rgba(255, 255, 255, 0.6);
            background: rgba(255, 255, 255, 0.18);
        }
        
        /* Checkbox Styling */
        .stCheckbox {
            margin: 1rem 0;
        }
        
        .stCheckbox > label {
            font-size: 1.05rem;
            color: #ffffff;
            font-weight: 600;
            padding-left: 0.5rem;
            text-shadow: 0 1px 5px rgba(0,0,0,0.2);
        }
        
        /* Markdown Headings */
        .stMarkdown h1 {
            color: #ffffff;
            font-weight: 800;
            letter-spacing: -1px;
            line-height: 1.2;
            text-shadow: 0 2px 15px rgba(0,0,0,0.3);
        }
        
        .stMarkdown h2, .stMarkdown h3 {
            color: #ffffff;
            font-weight: 700;
            letter-spacing: -0.5px;
            text-shadow: 0 2px 10px rgba(0,0,0,0.2);
        }
        
        .stMarkdown h3 {
            font-size: 1.35rem;
            margin-top: 1.5rem;
            margin-bottom: 1rem;
        }
        
        .stMarkdown p {
            color: rgba(255, 255, 255, 0.95);
            text-shadow: 0 1px 5px rgba(0,0,0,0.2);
        }
        
        /* Image Styling */
        .stImage > img {
            border-radius: 24px;
            box-shadow: 0 12px 50px rgba(0, 0, 0, 0.4),
                        0 0 30px rgba(255, 255, 255, 0.1);
            border: 3px solid rgba(255, 255, 255, 0.4);
            transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
        }
        
        .stImage > img:hover {
            transform: scale(1.05) rotate(1deg);
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5),
                        0 0 50px rgba(255, 255, 255, 0.3);
            border-color: rgba(255, 255, 255, 0.7);
        }
        
        /* Sidebar Styling */
        .css-1d391kg {
            background: rgba(255, 255, 255, 0.1) !important;
            backdrop-filter: blur(20px) !important;
            border-right: 2px solid rgba(255, 255, 255, 0.2) !important;
        }
        
        .sidebar .sidebar-content {
            background: transparent;
        }
        
        /* Sidebar Cards */
        .sidebar-card {
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(15px);
            border-radius: 20px;
            padding: 2rem;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2),
                        inset 0 1px 0 rgba(255, 255, 255, 0.2);
            border: 1px solid rgba(255, 255, 255, 0.3);
            margin-bottom: 1.5rem;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        .sidebar-card:hover {
            box-shadow: 0 12px 50px rgba(0, 0, 0, 0.3),
                        inset 0 1px 0 rgba(255, 255, 255, 0.3);
            transform: translateY(-4px) scale(1.02);
            border-color: rgba(255, 255, 255, 0.5);
        }
        
        .sidebar-card h2, .sidebar-card h4 {
            color: #ffffff;
            text-shadow: 0 2px 10px rgba(0,0,0,0.2);
        }
        
        /* Info Boxes */
        .info-box {
            background: linear-gradient(135deg, rgba(59, 130, 246, 0.15) 0%, rgba(37, 99, 235, 0.1) 100%);
            border-left: 4px solid #60a5fa;
            border-radius: 12px;
            padding: 1.25rem;
            margin: 1.5rem 0;
            box-shadow: 0 2px 15px rgba(59, 130, 246, 0.2);
        }
        
        .info-box p {
            color: #bfdbfe;
        }
        
        /* Feature List */
        .feature-list {
            list-style: none;
            padding: 0;
            margin: 1rem 0;
        }
        
        .feature-list li {
            padding: 0.6rem 0;
            color: #cbd5e1;
            line-height: 1.7;
            padding-left: 1.5rem;
            position: relative;
        }
        
        .feature-list li:before {
            content: "✓";
            position: absolute;
            left: 0;
            color: #818cf8;
            font-weight: 700;
            font-size: 1.1rem;
        }
        
        /* Status Badges */
        .status-badge {
            display: inline-block;
            padding: 0.4rem 1rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
            margin: 0.25rem 0;
        }
        
        .status-success {
            background: rgba(34, 197, 94, 0.2);
            color: #4ade80;
            border: 1px solid rgba(34, 197, 94, 0.3);
        }
        
        .status-warning {
            background: rgba(251, 191, 36, 0.2);
            color: #fbbf24;
            border: 1px solid rgba(251, 191, 36, 0.3);
        }
        
        /* Divider */
        .divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(148, 163, 184, 0.3), transparent);
            margin: 2.5rem 0;
            border: none;
        }
        
        /* Expander Styling */
        .streamlit-expanderHeader {
            background: #334155;
            border-radius: 10px;
            padding: 1rem;
            font-weight: 600;
            color: #f1f5f9;
            border: 1px solid rgba(102, 126, 234, 0.2);
        }
        
        .streamlit-expanderContent {
            background: #1e293b;
            color: #cbd5e1;
        }
        
        /* Success/Error Messages */
        .stSuccess {
            background: linear-gradient(135deg, rgba(34, 197, 94, 0.2) 0%, rgba(16, 185, 129, 0.15) 100%);
            border-left: 4px solid #4ade80;
            border-radius: 10px;
            padding: 1rem;
            color: #86efac;
        }
        
        .stError {
            background: linear-gradient(135deg, rgba(239, 68, 68, 0.2) 0%, rgba(220, 38, 38, 0.15) 100%);
            border-left: 4px solid #f87171;
            border-radius: 10px;
            padding: 1rem;
            color: #fca5a5;
        }
        
        .stInfo {
            background: linear-gradient(135deg, rgba(59, 130, 246, 0.2) 0%, rgba(37, 99, 235, 0.15) 100%);
            border-left: 4px solid #60a5fa;
            border-radius: 10px;
            padding: 1rem;
            color: #93c5fd;
        }
        
        /* Hide Streamlit default elements */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {visibility: hidden;}
        
        /* Custom scrollbar */
        ::-webkit-scrollbar {
            width: 10px;
        }
        
        ::-webkit-scrollbar-track {
            background: #1e293b;
            border-radius: 5px;
        }
        
        ::-webkit-scrollbar-thumb {
            background: linear-gradient(135deg, #475569 0%, #64748b 100%);
            border-radius: 5px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: linear-gradient(135deg, #64748b 0%, #818cf8 100%);
        }
        
        /* Spinner Styling */
        .stSpinner > div {
            border-top-color: #818cf8;
        }
        
        /* Metric Cards */
        .metric-card {
            background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
            border-radius: 14px;
            padding: 1.5rem;
            text-align: center;
            box-shadow: 0 4px 25px rgba(0, 0, 0, 0.3);
            border: 1px solid rgba(102, 126, 234, 0.2);
            transition: all 0.3s ease;
        }
        
        .metric-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 35px rgba(102, 126, 234, 0.3);
            border-color: rgba(102, 126, 234, 0.4);
        }
        
        /* Caption styling */
        .stImage > div > div > p {
            color: #94a3b8;
        }
        
        /* Selectbox options */
        option {
            background: #334155;
            color: #f1f5f9;
        }
        
        /* Tabs Styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 12px;
            background-color: transparent;
            margin-bottom: 2rem;
        }
        
        .stTabs [data-baseweb="tab"] {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 16px 16px 0 0;
            padding: 1rem 2rem;
            color: rgba(255, 255, 255, 0.7);
            font-weight: 600;
            font-size: 1.1rem;
            border: 2px solid rgba(255, 255, 255, 0.2);
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        
        .stTabs [data-baseweb="tab"]::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
            transition: left 0.5s;
        }
        
        .stTabs [data-baseweb="tab"]:hover::before {
            left: 100%;
        }
        
        .stTabs [data-baseweb="tab"]:hover {
            background: rgba(255, 255, 255, 0.2);
            color: #ffffff;
            border-color: rgba(255, 255, 255, 0.4);
            transform: translateY(-4px);
            box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
        }
        
        .stTabs [aria-selected="true"] {
            background: rgba(255, 255, 255, 0.25);
            backdrop-filter: blur(15px);
            color: #ffffff;
            border-color: rgba(255, 255, 255, 0.5);
            border-bottom-color: transparent;
            font-weight: 700;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3),
                        inset 0 1px 0 rgba(255, 255, 255, 0.3);
            transform: translateY(-2px);
        }
        
        .stTabs [data-baseweb="tab-panel"] {
            padding-top: 1.5rem;
        }
        
        /* Radio button styling */
        .stRadio > div {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 16px;
            padding: 1.5rem;
            border: 2px solid rgba(255, 255, 255, 0.3);
            transition: all 0.4s ease;
        }
        
        .stRadio > div:hover {
            background: rgba(255, 255, 255, 0.15);
            border-color: rgba(255, 255, 255, 0.5);
            transform: scale(1.02);
        }
        
        .stRadio > label {
            color: #ffffff;
            font-weight: 600;
            font-size: 1.05rem;
        }
        
        /* Number input styling */
        .stNumberInput > div > div > input {
            border-radius: 16px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            padding: 1rem 1.5rem;
            font-size: 1rem;
            transition: all 0.4s ease;
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(10px);
            color: #ffffff;
            font-weight: 600;
        }
        
        .stNumberInput > div > div > input:focus {
            border-color: rgba(255, 255, 255, 0.8);
            box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.2),
                        0 0 20px rgba(255, 255, 255, 0.3);
            background: rgba(255, 255, 255, 0.2);
            transform: scale(1.02);
        }
        
        /* Checkbox styling */
        .stCheckbox > label {
            color: #ffffff;
            font-weight: 600;
            font-size: 1.05rem;
        }
        
        /* Spinner enhancement */
        .stSpinner > div {
            border-top-color: #ff6b6b;
            border-right-color: #ffd93d;
            border-bottom-color: #6bcf7f;
            border-left-color: #4d96ff;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        </style>
    """, unsafe_allow_html=True)


def render_header():
    """Render the main app header"""
    st.markdown("""
        <div class="main-header">
            <div class="app-title">📱 Shelfie</div>
            <div class="app-subtitle">
                Advanced AI-powered food analysis. Get instant nutritional insights, calorie tracking, and personalized dietary recommendations from your food photos.
            </div>
        </div>
    """, unsafe_allow_html=True)


def render_footer():
    """Render the app footer"""
    st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
    st.markdown("""
        <div style='text-align: center; padding: 2.5rem 0; color: #64748b; font-size: 0.9rem; line-height: 1.8;'>
            <p style='margin: 0.5rem 0; font-weight: 500; color: #94a3b8;'>Multi-AI Powered Nutrition Analysis</p>
            <p style='margin: 0.5rem 0; color: #64748b;'>Gemini AI • Vision AI • Translation • Text-to-Speech • BigQuery</p>
            <p style='margin: 1rem 0 0 0; font-size: 0.85rem; color: #475569;'>Built with precision for your health journey</p>
        </div>
    """, unsafe_allow_html=True)


def display_response(response, vision_data=None, target_language='en'):
    """Display nutritional analysis response"""
    st.markdown("""
        <div class="premium-card" style="margin-top: 2rem;">
            <div class="card-title">🥗 Professional Nutritional Analysis</div>
    """, unsafe_allow_html=True)
    try:
        response_text = ""
        for candidate in response.candidates:
            for part in candidate.content.parts:
                response_text += part.text
        
        # Translate if needed
        if target_language != 'en':
            response_text = translate_response(response_text, target_language)
        
        # Enhanced display with better formatting
        content = response_text
        if "FOOD IDENTIFICATION:" in content:
            content = content.replace("**FOOD IDENTIFICATION:**", "### 🍽️ Food Identification")
        if "NUTRITIONAL BREAKDOWN:" in content:
            content = content.replace("**NUTRITIONAL BREAKDOWN:**", "### 📊 Nutritional Breakdown")
        if "HEALTH ASSESSMENT:" in content:
            content = content.replace("**HEALTH ASSESSMENT:**", "### 🏥 Health Assessment")
        if "PROFESSIONAL RECOMMENDATIONS:" in content:
            content = content.replace("**PROFESSIONAL RECOMMENDATIONS:**", "### 💡 Professional Recommendations")
        
        st.markdown(content)
        
        # Display Vision AI results if available
        if vision_data and vision_data['objects']:
            with st.expander("🤖 Vision AI Detection Results"):
                st.write("**Detected Food Objects:**")
                for obj in vision_data['objects']:
                    st.write(f"- {obj['name']} (Confidence: {obj['confidence']:.2f})")
        
        # Extract nutritional values for BigQuery
        nutrition_values = extract_nutrition_values(response_text)
        nutrition_values['text'] = response_text
        
        # Save to BigQuery
        if st.session_state.get('save_to_bq', False):
            save_success = save_to_bigquery(nutrition_values)
            if save_success:
                st.markdown("""
                    <div style="background: linear-gradient(135deg, rgba(34, 197, 94, 0.2) 0%, rgba(16, 185, 129, 0.15) 100%); 
                                border-left: 4px solid #4ade80; border-radius: 10px; 
                                padding: 1rem; margin-top: 1rem;">
                        <p style="margin: 0; color: #86efac; font-weight: 600;">✅ Analysis saved to BigQuery for analytics</p>
                    </div>
                """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
        return response_text, nutrition_values
        
    except AttributeError as e:
        st.error(f"Error in accessing the response attributes: {e}")
        st.info("Please try uploading the image again or check your API configuration.")
        st.markdown("</div>", unsafe_allow_html=True)
        return None, None


def display_meal_suggestions(response, target_language='en'):
    """Display meal suggestions in a formatted way"""
    st.markdown("""
        <div class="premium-card" style="margin-top: 2rem;">
            <div class="card-title">🍽️ Meal Suggestions</div>
    """, unsafe_allow_html=True)

    try:
        response_text = ""
        for candidate in response.candidates:
            for part in candidate.content.parts:
                response_text += part.text

        if target_language != 'en':
            response_text = translate_response(response_text, target_language)

        available_section = ""
        meals_section = response_text

        available_marker = "**AVAILABLE INGREDIENTS DETECTED:**"
        meals_marker = "**MEAL SUGGESTIONS:**"

        idx_available = response_text.find(available_marker)
        idx_meals = response_text.find(meals_marker)

        if idx_available != -1 and idx_meals != -1 and idx_meals > idx_available:
            available_section = response_text[idx_available:idx_meals]
            meals_section = response_text[idx_meals:]
        elif idx_meals != -1:
            meals_section = response_text[idx_meals:]

        if available_section:
            available_display = available_section.replace(
                "**AVAILABLE INGREDIENTS DETECTED:**",
                "### 🥬 Available Ingredients Detected"
            )
            st.markdown(available_display)
            st.markdown("<hr class='divider' />", unsafe_allow_html=True)

        meals_text = meals_section
        if meals_marker in meals_text:
            parts = meals_text.split(meals_marker, 1)
            if len(parts) == 2:
                meals_text = parts[1]

        pattern = re.compile(r"\*\*(\d+)\.\s*(.*?)\*\*")
        matches = list(pattern.finditer(meals_text))

        if matches:
            st.markdown("### 🍳 Meal Suggestions")

            for i, match in enumerate(matches):
                start = match.end()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(meals_text)
                meal_title = match.group(2).strip()
                meal_body = meals_text[start:end].strip()

                header_label = f"🍳 {meal_title}"
                with st.expander(header_label):
                    if meal_body:
                        st.markdown(meal_body)
                    else:
                        st.markdown("Details not available for this meal.")
        else:
            content = response_text
            if "AVAILABLE INGREDIENTS" in content:
                content = content.replace("**AVAILABLE INGREDIENTS DETECTED:**", "### 🥬 Available Ingredients Detected")
            if "MEAL SUGGESTIONS:" in content:
                content = content.replace("**MEAL SUGGESTIONS:**", "### 🍳 Meal Suggestions")
            st.markdown(content)

        st.markdown("</div>", unsafe_allow_html=True)

        return response_text

    except AttributeError as e:
        st.error(f"Error in accessing the response attributes: {e}")
        st.info("Please try again or check your API configuration.")
        st.markdown("</div>", unsafe_allow_html=True)
        return None


def render_sidebar():
    # Render the sidebar with features, tips, and history
    with st.sidebar:
        st.title("Shelfie")
        st.markdown("### ℹ️ About")
        st.markdown("Shelfie helps you track your nutrition by analyzing your meals.")
        st.markdown("""
        <div class="sidebar-card">
            <h4 style='color: #f1f5f9; margin-top: 0; font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem;'>✨ Features</h4>
            <ul class="feature-list">
                <li>Multi-language support</li>
                <li>Detailed food recognition</li>
                <li>Health rating & recommendations</li>
            </ul>
        </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("""
        <div class="sidebar-card">
            <h4 style='color: #f1f5f9; margin-top: 0; font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem;'>📸 Best Practices</h4>
            <ul class="feature-list">
                <li>Use natural, even lighting</li>
                <li>Shoot directly from above</li>
                <li>Keep camera steady and focused</li>
                <li>Include reference for scale</li>
                <li>Minimize background clutter</li>
            </ul>
        </div>
    """, unsafe_allow_html=True)
    
    # Info box
    st.sidebar.markdown("""
        <div class="info-box">
            <p style='margin: 0; font-size: 0.9rem; color: #1e40af; line-height: 1.6;'>
                <span style='font-weight: 700; display: block; margin-bottom: 0.5rem; font-size: 1rem;'>💡 Nutritional Insights</span>
                Regular meal tracking can help identify dietary patterns and support healthier eating habits.
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    # AI Services Status
    st.sidebar.markdown("""
        <div class="sidebar-card">
            <h4 style='color: #f1f5f9; margin-top: 0; font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem;'>🔬 AI Services Status</h4>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("""
        <div class="status-badge status-success" style="display: block; width: 100%; text-align: center; margin-bottom: 0.5rem;">
            ✅ Gemini AI (Active)
        </div>
    """, unsafe_allow_html=True)
    
    if GOOGLE_CLOUD_ENABLED:
        st.sidebar.markdown("""
            <div class="status-badge status-success" style="display: block; width: 100%; text-align: center; margin-bottom: 0.5rem;">
                ✅ Vision AI (Available)
            </div>
            <div class="status-badge status-success" style="display: block; width: 100%; text-align: center; margin-bottom: 0.5rem;">
                ✅ Translation (Available)
            </div>
            <div class="status-badge status-success" style="display: block; width: 100%; text-align: center; margin-bottom: 0.5rem;">
                ✅ Text-to-Speech (Available)
            </div>
            <div class="status-badge status-success" style="display: block; width: 100%; text-align: center; margin-bottom: 0.5rem;">
                ✅ BigQuery (Available)
            </div>
        """, unsafe_allow_html=True)
    else:
        st.sidebar.markdown("""
            <div class="status-badge status-warning" style="display: block; width: 100%; text-align: center;">
                ⚠️ Google Cloud Services (Not Configured)
            </div>
        """, unsafe_allow_html=True)
    
    st.sidebar.markdown("</div>", unsafe_allow_html=True)
    
    # Analysis History
    if st.session_state.analysis_history:
        st.sidebar.markdown("""
            <div class="sidebar-card">
                <h4 style='color: #f1f5f9; margin-top: 0; font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem;'>📈 Recent Analyses</h4>
            """, unsafe_allow_html=True)
        
        for i, analysis in enumerate(st.session_state.analysis_history[-3:]):
            with st.sidebar.expander(f"📊 Analysis {len(st.session_state.analysis_history)-i}"):
                st.markdown(f"""
                    <div style="padding: 0.5rem 0;">
                        <p style="margin: 0.25rem 0; color: #cbd5e1;"><strong>Time:</strong> {analysis['timestamp'].strftime('%H:%M')}</p>
                        <p style="margin: 0.25rem 0; color: #cbd5e1;"><strong>Calories:</strong> {analysis['nutrition_values'].get('calories', 'N/A')} kcal</p>
                        <p style="margin: 0.25rem 0; color: #cbd5e1;"><strong>Language:</strong> {analysis['language'].upper()}</p>
                    </div>
                """, unsafe_allow_html=True)
        
        st.sidebar.markdown("</div>", unsafe_allow_html=True)
    
    # Meal Suggestions History
    if st.session_state.meal_suggestions_history:
        st.sidebar.markdown("""
            <div class="sidebar-card">
                <h4 style='color: #f1f5f9; margin-top: 0; font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem;'>🍽️ Recent Meal Suggestions</h4>
            """, unsafe_allow_html=True)
        
        for i, suggestion in enumerate(st.session_state.meal_suggestions_history[-3:]):
            mode_icon = "📷" if suggestion['mode'] == 'image' else "✍️"
            with st.sidebar.expander(f"{mode_icon} Suggestions {len(st.session_state.meal_suggestions_history)-i}"):
                st.markdown(f"""
                    <div style="padding: 0.5rem 0;">
                        <p style="margin: 0.25rem 0; color: #cbd5e1;"><strong>Time:</strong> {suggestion['timestamp'].strftime('%H:%M')}</p>
                        <p style="margin: 0.25rem 0; color: #cbd5e1;"><strong>Mode:</strong> {suggestion['mode'].title()}</p>
                        <p style="margin: 0.25rem 0; color: #cbd5e1;"><strong>Language:</strong> {suggestion['language'].upper()}</p>
                    </div>
                """, unsafe_allow_html=True)
        
        st.sidebar.markdown("</div>", unsafe_allow_html=True)

