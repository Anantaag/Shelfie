import streamlit as st
import os
import sys

# Set page config
st.set_page_config(
    page_title="Shelfie - Food Analysis App",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: white;
    }
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    }
    h1, h2, h3, h4, h5, h6 {
        color: white !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding: 0 20px;
        background-color: #1e293b;
        border-radius: 10px 10px 0 0;
        color: white !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #3b82f6 !important;
    }
    .stButton>button {
        background-color: #3b82f6;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 600;
    }
    .stButton>button:hover {
        background-color: #2563eb;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

def main():
    """Main function to run the Streamlit app"""
    
    # App title and description
    st.title("🍽️ Shelfie - Food Analysis App")
    st.markdown("Upload an image of your meal or enter ingredients to get nutritional information and meal suggestions.")
    
    # Create tabs
    tab1, tab2 = st.tabs(["📸 Analyze Meal", "🍽️ Get Meal Suggestions"])
    
    with tab1:
        st.header("Analyze Your Meal")
        st.write("Upload an image of your meal to analyze its nutritional content.")
        
        # File uploader
        uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"])
        
        if uploaded_file is not None:
            # Display the uploaded image
            st.image(uploaded_file, caption="Your Meal", use_column_width=True)
            
            # Placeholder for analysis results
            with st.spinner("Analyzing your meal..."):
                # Here you would typically call your analysis function
                st.success("Analysis complete!")
                
                # Display sample nutrition info (replace with actual data)
                st.subheader("Nutritional Information")
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Calories", "450 kcal")
                    st.metric("Protein", "25g")
                with col2:
                    st.metric("Carbs", "60g")
                    st.metric("Fat", "12g")
    
    with tab2:
        st.header("Get Meal Suggestions")
        st.write("Enter your available ingredients and dietary preferences to get personalized meal suggestions.")
        
        # Ingredients input
        st.subheader("Available Ingredients")
        ingredients_input = st.text_area(
            "List your ingredients (comma-separated)",
            placeholder="e.g., chicken, rice, tomatoes, spinach, eggs..."
        )
        
        # Meal preference inputs
        col1, col2 = st.columns(2)
        with col1:
            diet_type = st.selectbox("Diet Type", ["Any", "Vegetarian", "Vegan", "Keto", "Paleo", "Mediterranean"])
        with col2:
            calories = st.slider("Target Calories per Meal", 200, 1000, 500, 50)
        
        # Additional preferences
        with st.expander("Advanced Preferences"):
            cuisine = st.multiselect(
                "Preferred Cuisine",
                ["Italian", "Indian", "Mexican", "Chinese", "Thai", "Mediterranean", "American", "Japanese", "Other"],
                []
            )
            cooking_time = st.slider("Max Cooking Time (minutes)", 10, 120, 60, 5)
        
        if st.button("Generate Meal Suggestions"):
            if not ingredients_input.strip():
                st.warning("Please enter at least one ingredient")
            else:
                with st.spinner("Finding delicious meals for you..."):
                    # Process ingredients
                    ingredients = [i.strip().lower() for i in ingredients_input.split(",") if i.strip()]
                    
                    # Here you would typically call your meal suggestion API/function
                    # For now, we'll use a simple matching system
                    st.success(f"Found {len(ingredients)} ingredients. Here are your personalized meal suggestions!")
                    
                    # Display the ingredients being used
                    st.subheader("Using Ingredients:")
                    st.write(", ".join(ingredients))
                    
                    # Sample meal suggestions based on common ingredients
                    meals = []
                    
                    # Check for common ingredient combinations
                    if any(ing in ["chicken", "rice", "vegetables"] for ing in ingredients):
                        meals.append({
                            "name": "Chicken Stir Fry with Rice",
                            "calories": 450,
                            "protein": "35g",
                            "ingredients": ["chicken", "rice", "vegetables", "soy sauce", "garlic"],
                            "cooking_time": 25
                        })
                    
                    if any(ing in ["eggs", "spinach", "tomatoes"] for ing in ingredients):
                        meals.append({
                            "name": "Spinach and Tomato Omelette",
                            "calories": 350,
                            "protein": "25g",
                            "ingredients": ["eggs", "spinach", "tomatoes", "cheese", "salt", "pepper"],
                            "cooking_time": 15
                        })
                    
                    if any(ing in ["pasta", "tomatoes", "cheese"] for ing in ingredients):
                        meals.append({
                            "name": "Pasta with Tomato Sauce",
                            "calories": 480,
                            "protein": "18g",
                            "ingredients": ["pasta", "tomatoes", "garlic", "basil", "cheese"],
                            "cooking_time": 20
                        })
                    
                    # Add some default suggestions if no matches
                    if not meals:
                        meals = [
                            {
                                "name": "Vegetable Stir Fry",
                                "calories": 320,
                                "protein": "12g",
                                "ingredients": ["mixed vegetables", "soy sauce", "garlic", "ginger"],
                                "cooking_time": 20
                            },
                            {
                                "name": "Oatmeal with Fruits",
                                "calories": 280,
                                "protein": "10g",
                                "ingredients": ["oats", "milk", "honey", "fruits", "nuts"],
                                "cooking_time": 10
                            }
                        ]
                    
                    # Filter by diet type if specified
                    if diet_type != "Any":
                        if diet_type == "Vegan":
                            meals = [m for m in meals if not any(ing in ["chicken", "eggs", "cheese", "milk"] for ing in m["ingredients"])]
                        elif diet_type == "Vegetarian":
                            meals = [m for m in meals if not any(ing in ["chicken"] for ing in m["ingredients"])]
                        elif diet_type == "Keto":
                            meals = [m for m in meals if m["name"] != "Pasta with Tomato Sauce"]
                    
                    # Display the suggested meals
                    st.subheader("Suggested Meals")
                    
                    if not meals:
                        st.info("No matching recipes found with your current ingredients and preferences. Try adding more ingredients or adjusting your filters.")
                    else:
                        # Sort meals by number of matching ingredients
                        for meal in sorted(meals, key=lambda x: len(set(ingredients) & set(x["ingredients"])), reverse=True):
                            with st.expander(f"🍳 {meal['name']} - {meal['calories']} kcal"):
                                st.write(f"**Protein:** {meal['protein']} | **Time:** {meal['cooking_time']} min")
                                st.write("**Ingredients:** " + ", ".join(meal["ingredients"]))
                                
                                # Show which ingredients are being used
                                used_ingredients = [ing for ing in ingredients if ing in meal["ingredients"]]
                                missing_ingredients = [ing for ing in meal["ingredients"] if ing not in ingredients]
                                
                                if used_ingredients:
                                    st.write(f"✅ **Using:** {', '.join(used_ingredients)}")
                                if missing_ingredients:
                                    st.write(f"❌ **Missing:** {', '.join(missing_ingredients)}")
                                
                                # Add a button to view recipe (placeholder)
                                st.button(f"View {meal['name']} Recipe", key=f"recipe_{meal['name']}")
    
    # Add some space at the bottom
    st.markdown("\n\n---\n")
    st.markdown("### About Shelfie")
    st.markdown("Shelfie helps you track your nutrition by analyzing your meals and suggesting healthy options based on your dietary preferences.")

if __name__ == "__main__":
    main()
