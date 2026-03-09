"""
API services module for Shelfie app.
Handles all external API calls: Gemini, Vision AI, Translation, TTS, BigQuery.
"""
import os
import io
import tempfile
from datetime import datetime
from PIL import Image
from google.cloud import vision, texttospeech

# Use relative import for config and utils
from .config import (
    model, GOOGLE_CLOUD_ENABLED, vision_client, translate_client,
    tts_client, bq_client, logger, TTS_AVAILABLE
)
from .utils import encode_image


def vision_ai_analysis(image):
    """Enhanced image analysis using Vision AI for object detection"""
    if not GOOGLE_CLOUD_ENABLED:
        return None
    
    try:
        # Convert PIL image to bytes
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='PNG')
        img_byte_arr = img_byte_arr.getvalue()
        
        # Create Vision API image object
        vision_image = vision.Image(content=img_byte_arr)
        
        # Perform object detection
        objects = vision_client.object_localization(image=vision_image).localized_object_annotations
        
        # Perform label detection for food items
        labels = vision_client.label_detection(image=vision_image).label_annotations
        
        food_objects = []
        for obj in objects:
            if any(food_term in obj.name.lower() for food_term in ['food', 'fruit', 'vegetable', 'meat', 'bread', 'drink']):
                food_objects.append({
                    'name': obj.name,
                    'confidence': obj.score,
                    'location': [(vertex.x, vertex.y) for vertex in obj.bounding_poly.normalized_vertices]
                })
        
        food_labels = [label.description for label in labels if label.score > 0.7]
        
        return {'objects': food_objects, 'labels': food_labels}
    except Exception as e:
        logger.error(f"Vision AI analysis failed: {e}")
        return None


def translate_response(text, target_language='es'):
    """Translate nutrition response to different languages"""
    if not GOOGLE_CLOUD_ENABLED:
        return text
    
    try:
        result = translate_client.translate(text, target_language=target_language)
        return result['translatedText']
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        return text


def text_to_speech(text, language_code='en-US'):
    """Convert nutrition analysis to speech"""
    try:
        # If pyttsx3 is available, use it as fallback (but return None as it doesn't provide audio content)
        if not GOOGLE_CLOUD_ENABLED and TTS_AVAILABLE:
            try:
                import pyttsx3
                engine = pyttsx3.init()
                engine.say(text)
                engine.runAndWait()
                return None  # pyttsx3 plays audio directly, doesn't return content
            except Exception as e:
                logger.warning(f"pyttsx3 TTS failed: {e}")
        
        # Use Google Cloud Text-to-Speech if available
        if GOOGLE_CLOUD_ENABLED:
            try:
                synthesis_input = texttospeech.SynthesisInput(text=text)
                
                # Configure the voice settings
                voice = texttospeech.VoiceSelectionParams(
                    language_code=language_code,
                    ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL
                )
                
                # Select the type of audio file you want returned
                audio_config = texttospeech.AudioConfig(
                    audio_encoding=texttospeech.AudioEncoding.MP3
                )
                
                # Perform the text-to-speech request
                response = tts_client.synthesize_speech(
                    input=synthesis_input,
                    voice=voice,
                    audio_config=audio_config
                )
                
                # Return audio content for Streamlit to display
                return response.audio_content
                
            except Exception as e:
                logger.error(f"Google TTS failed: {e}")
        
        # Fallback - return None if TTS fails or is not available
        logger.warning("TTS not available")
        return None
        
    except Exception as e:
        logger.error(f"Error in text-to-speech: {e}")
        return None


def save_to_bigquery(analysis_data):
    """Save nutrition analysis to BigQuery for analytics"""
    if not GOOGLE_CLOUD_ENABLED:
        return False
    
    try:
        dataset_id = "nutrition_analytics"
        table_id = "meal_analyses"
        
        table_ref = bq_client.dataset(dataset_id).table(table_id)
        
        rows_to_insert = [{
            'timestamp': datetime.now().isoformat(),
            'analysis_text': analysis_data['text'],
            'calories': analysis_data.get('calories', 0),
            'protein': analysis_data.get('protein', 0),
            'carbs': analysis_data.get('carbs', 0),
            'fat': analysis_data.get('fat', 0),
            'health_rating': analysis_data.get('health_rating', 'Unknown')
        }]
        
        errors = bq_client.insert_rows_json(table_ref, rows_to_insert)
        if not errors:
            logger.info("Data saved to BigQuery successfully")
            return True
        else:
            logger.error(f"BigQuery insertion errors: {errors}")
            return False
    except Exception as e:
        logger.error(f"BigQuery save failed: {e}")
        return False


def get_nutritional_info(image_path, use_vision_ai=False, target_language='en'):
    """Get nutritional information from meal image using Gemini AI"""
    # Handle both file paths and file-like objects (Streamlit UploadedFile)
    if hasattr(image_path, 'read'):
        # It's a file-like object, reset to beginning
        image_path.seek(0)
    image = Image.open(image_path)
    img_str = encode_image(image)
    
    # Enhanced analysis with Vision AI
    vision_data = None
    if use_vision_ai:
        vision_data = vision_ai_analysis(image)
    
    # Enhanced system prompt
    system_prompt = f"""You are a certified nutritionist and registered dietitian with 15+ years of experience in food analysis and dietary assessment. Your expertise includes macro and micronutrient analysis, portion estimation, and health evaluation.

{f"ADDITIONAL CONTEXT: Vision AI detected these food items: {vision_data['labels'] if vision_data else 'None'}. Use this to enhance your analysis." if vision_data else ""}

INSTRUCTIONS:
1. Analyze the food image with precision and identify all visible food items
2. Estimate portion sizes using standard serving measurements
3. Calculate nutritional values based on recognized food databases (USDA, etc.)
4. Provide specific numerical values, not ranges
5. Give actionable dietary recommendations
6. Be concise but comprehensive

OUTPUT FORMAT:
**FOOD IDENTIFICATION:**
- List each food item with estimated portion size

**NUTRITIONAL BREAKDOWN:**
- Total Calories: [exact number] kcal
- Total Protein: [number] g
- Total Carbohydrates: [number] g
- Total Fat: [number] g
- Total Fiber: [number] g
- Total Sugar: [number] g
- Sodium: [number] mg
- Key Vitamins & Minerals: [list top 3-4]

**HEALTH ASSESSMENT:**
- Overall Health Rating: [Excellent/Good/Fair/Poor]
- Justification: [2-3 specific reasons]

**PROFESSIONAL RECOMMENDATIONS:**
- Immediate suggestions for meal improvement
- Portion adjustments if needed
- Complementary foods to add nutritional balance

EXAMPLES OF GOOD ANALYSIS:
- "Grilled chicken breast (4 oz) with steamed broccoli (1 cup) and brown rice (0.5 cup)"
- "Total Calories: 425 kcal, Protein: 35g, Carbs: 45g, Fat: 8g"
- "Health Rating: Excellent - balanced macros, high protein, fiber-rich vegetables"

Analyze this meal image and provide the complete nutritional assessment following the format above. No disclaimers or liability statements."""

    # Log input token count estimation
    input_text_length = len(system_prompt)
    estimated_input_tokens = input_text_length // 4
    
    logger.info(f"=== API CALL START ===")
    logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Input text length: {input_text_length} characters")
    logger.info(f"Estimated input tokens: {estimated_input_tokens}")
    logger.info(f"Vision AI enabled: {use_vision_ai}")
    logger.info(f"Target language: {target_language}")
    
    try:
        response = model.generate_content(
            contents=[
                {"mime_type": "image/png", "data": img_str},
                {"text": system_prompt}
            ]
        )
        
        # Log token usage information
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            usage = response.usage_metadata
            logger.info(f"ACTUAL TOKEN USAGE:")
            logger.info(f"Input tokens: {getattr(usage, 'prompt_token_count', 'N/A')}")
            logger.info(f"Output tokens: {getattr(usage, 'candidates_token_count', 'N/A')}")
            logger.info(f"Total tokens: {getattr(usage, 'total_token_count', 'N/A')}")
        else:
            output_text = ""
            if hasattr(response, 'candidates') and response.candidates:
                for candidate in response.candidates:
                    for part in candidate.content.parts:
                        output_text += part.text
            
            output_length = len(output_text)
            estimated_output_tokens = output_length // 4
            estimated_total_tokens = estimated_input_tokens + estimated_output_tokens
            
            logger.info(f"ESTIMATED TOKEN USAGE (API metadata not available):")
            logger.info(f"Input tokens: ~{estimated_input_tokens}")
            logger.info(f"Output tokens: ~{estimated_output_tokens}")
            logger.info(f"Total tokens: ~{estimated_total_tokens}")
            logger.info(f"Output text length: {output_length} characters")
        
        logger.info(f"=== API CALL END ===")
        return response, vision_data
        
    except Exception as e:
        logger.error(f"API call failed: {str(e)}")
        logger.info(f"=== API CALL FAILED ===")
        raise e


def get_meal_suggestions_from_image(image_path, target_language='en', meal_type='Any', calories_per_serving=400, num_servings=2,
                                    cuisine_preferences=None, max_cook_time=None, health_goal=None):
    """Generate meal suggestions from ingredient image with dietary preferences"""
    # Handle both file paths and file-like objects (Streamlit UploadedFile)
    if hasattr(image_path, 'read'):
        # It's a file-like object, reset to beginning
        image_path.seek(0)
    image = Image.open(image_path)
    img_str = encode_image(image)
    
    # Build dietary constraints
    dietary_constraints = ""
    if meal_type != 'Any':
        dietary_constraints = f"\nDIETARY REQUIREMENT: {meal_type} - All suggested meals MUST strictly adhere to this dietary preference."
        if meal_type == 'Vegan':
            dietary_constraints += " No animal products including meat, fish, eggs, dairy, or honey."
        elif meal_type == 'Vegetarian':
            dietary_constraints += " No meat or fish, but eggs and dairy are allowed."
        elif meal_type == 'Non-Vegetarian':
            dietary_constraints += " Meat, fish, eggs, and dairy are all allowed."
        elif meal_type == 'Pescatarian':
            dietary_constraints += " Fish and seafood allowed, but no meat. Eggs and dairy are allowed."
        elif meal_type == 'Keto':
            dietary_constraints += " Low-carb, high-fat meals. Avoid grains, sugars, and most fruits."
        elif meal_type == 'Paleo':
            dietary_constraints += " Focus on whole foods, lean meats, fish, fruits, vegetables, nuts, and seeds. No processed foods, grains, or legumes."
        elif meal_type == 'Mediterranean':
            dietary_constraints += " Emphasize fruits, vegetables, whole grains, legumes, nuts, olive oil, and moderate amounts of fish and poultry."

    calories_constraint = f"\nCALORIE TARGET: Each serving should be approximately {calories_per_serving} calories. Total recipe should serve {num_servings} people (total ~{calories_per_serving * num_servings} calories)."

    cuisine_constraint = ""
    if cuisine_preferences:
        if isinstance(cuisine_preferences, (list, tuple, set)):
            cuisines = ", ".join(str(c).strip() for c in cuisine_preferences if str(c).strip())
        else:
            cuisines = str(cuisine_preferences)
        if cuisines:
            cuisine_constraint = f"\nCUISINE PREFERENCES: Focus primarily on these cuisines: {cuisines}."
    
    health_goal_constraint = ""
    if health_goal:
        health_goal_constraint = f"\nHEALTH GOAL: Tailor meals toward this goal: {health_goal}. Adjust macronutrient balance, cooking methods, and ingredient choices accordingly."

    cook_time_constraint = ""
    if max_cook_time is not None:
        cook_time_constraint = f"\nCOOKING TIME: Prefer meals that can be prepared and cooked in {max_cook_time} minutes or less whenever practical."
    
    system_prompt = f"""You are an expert chef and nutritionist with extensive knowledge of global cuisines and recipe creation. Your task is to analyze ingredients and suggest creative, delicious meal options that match specific dietary requirements.

{dietary_constraints}
{calories_constraint}
{cuisine_constraint}
{health_goal_constraint}
{cook_time_constraint}

INSTRUCTIONS:
1. Identify all visible ingredients in the image
2. Suggest 5-7 diverse meal options that can be made with these ingredients
3. Each meal MUST:
   - Strictly follow the dietary requirement specified above
   - Be approximately {calories_per_serving} calories per serving
   - Serve {num_servings} people
   - Use primarily the available ingredients
4. For each meal, provide:
   - Meal name and cuisine type
   - Brief description (1-2 sentences)
   - Estimated prep/cook time
   - Difficulty level (Easy/Medium/Hard)
   - Exact calories per serving (aim for {calories_per_serving} kcal ±50)
   - Number of servings: {num_servings}
   - Complete recipe with step-by-step instructions
   - Key ingredients used from the available ones
   - Nutritional breakdown (protein, carbs, fats)
   - Optional additions if needed
5. Be creative and suggest meals from different cuisines
6. Ensure recipes are practical and achievable with the available ingredients
7. If ingredients need to be adjusted to meet calorie targets, suggest specific quantities

OUTPUT FORMAT:
**AVAILABLE INGREDIENTS DETECTED:**
- List all ingredients identified

**MEAL SUGGESTIONS:**

**1. [Meal Name]**
- Cuisine: [Type]
- Description: [Brief description]
- Prep Time: [X minutes]
- Cook Time: [X minutes]
- Difficulty: [Easy/Medium/Hard]
- Calories: [X] kcal per serving (target: {calories_per_serving} kcal)
- Servings: {num_servings}
- Dietary Type: {meal_type}
- Ingredients Used: [List with quantities]
- Recipe:
  1. [Step 1]
  2. [Step 2]
  [Continue with all steps]
- Nutritional Info per Serving:
  - Protein: [X]g
  - Carbohydrates: [X]g
  - Fats: [X]g
  - Fiber: [X]g
- Optional Additions: [If any]

[Repeat for each meal suggestion]

Analyze the ingredients in this image and provide detailed, personalized meal suggestions with complete recipes following the format above."""

    logger.info(f"=== MEAL SUGGESTION API CALL START ===")
    logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        response = model.generate_content(
            contents=[
                {"mime_type": "image/png", "data": img_str},
                {"text": system_prompt}
            ]
        )
        
        logger.info(f"=== MEAL SUGGESTION API CALL END ===")
        return response
        
    except Exception as e:
        logger.error(f"Meal suggestion API call failed: {str(e)}")
        raise e


def get_meal_suggestions_from_text(ingredients_text, target_language='en', meal_type='Any', calories_per_serving=400, num_servings=2,
                                   cuisine_preferences=None, max_cook_time=None, health_goal=None):
    """Generate meal suggestions from text list of ingredients with dietary preferences"""
    
    # Build dietary constraints
    dietary_constraints = ""
    if meal_type != 'Any':
        dietary_constraints = f"\nDIETARY REQUIREMENT: {meal_type} - All suggested meals MUST strictly adhere to this dietary preference."
        if meal_type == 'Vegan':
            dietary_constraints += " No animal products including meat, fish, eggs, dairy, or honey."
        elif meal_type == 'Vegetarian':
            dietary_constraints += " No meat or fish, but eggs and dairy are allowed."
        elif meal_type == 'Non-Vegetarian':
            dietary_constraints += " Meat, fish, eggs, and dairy are all allowed."
        elif meal_type == 'Pescatarian':
            dietary_constraints += " Fish and seafood allowed, but no meat. Eggs and dairy are allowed."
        elif meal_type == 'Keto':
            dietary_constraints += " Low-carb, high-fat meals. Avoid grains, sugars, and most fruits."
        elif meal_type == 'Paleo':
            dietary_constraints += " Focus on whole foods, lean meats, fish, fruits, vegetables, nuts, and seeds. No processed foods, grains, or legumes."
        elif meal_type == 'Mediterranean':
            dietary_constraints += " Emphasize fruits, vegetables, whole grains, legumes, nuts, olive oil, and moderate amounts of fish and poultry."
    
    calories_constraint = f"\nCALORIE TARGET: Each serving should be approximately {calories_per_serving} calories. Total recipe should serve {num_servings} people (total ~{calories_per_serving * num_servings} calories)."
    
    cuisine_constraint = ""
    if cuisine_preferences:
        if isinstance(cuisine_preferences, (list, tuple, set)):
            cuisines = ", ".join(str(c).strip() for c in cuisine_preferences if str(c).strip())
        else:
            cuisines = str(cuisine_preferences)
        if cuisines:
            cuisine_constraint = f"\nCUISINE PREFERENCES: Focus primarily on these cuisines: {cuisines}."
    
    health_goal_constraint = ""
    if health_goal:
        health_goal_constraint = f"\nHEALTH GOAL: Tailor meals toward this goal: {health_goal}. Adjust macronutrient balance, cooking methods, and ingredient choices accordingly."

    cook_time_constraint = ""
    if max_cook_time is not None:
        cook_time_constraint = f"\nCOOKING TIME: Prefer meals that can be prepared and cooked in {max_cook_time} minutes or less whenever practical."
    
    system_prompt = f"""You are an expert chef and nutritionist with extensive knowledge of global cuisines and recipe creation. Your task is to analyze ingredients and suggest creative, delicious meal options that match specific dietary requirements.

AVAILABLE INGREDIENTS:
{ingredients_text}

{dietary_constraints}
{calories_constraint}
{cuisine_constraint}
{health_goal_constraint}
{cook_time_constraint}

INSTRUCTIONS:
1. Analyze the provided ingredients
2. Suggest 5-7 diverse meal options that can be made with these ingredients
3. Each meal MUST:
   - Strictly follow the dietary requirement specified above
   - Be approximately {calories_per_serving} calories per serving
   - Serve {num_servings} people
   - Use primarily the available ingredients
4. For each meal, provide:
   - Meal name and cuisine type
   - Brief description (1-2 sentences)
   - Estimated prep/cook time
   - Difficulty level (Easy/Medium/Hard)
   - Exact calories per serving (aim for {calories_per_serving} kcal ±50)
   - Number of servings: {num_servings}
   - Complete recipe with step-by-step instructions
   - Key ingredients used from the available ones (with quantities)
   - Nutritional breakdown (protein, carbs, fats)
   - Optional additions if needed
5. Be creative and suggest meals from different cuisines
6. Ensure recipes are practical and achievable with the available ingredients
7. If ingredients need to be adjusted to meet calorie targets, suggest specific quantities

OUTPUT FORMAT:
**MEAL SUGGESTIONS:**

**1. [Meal Name]**
- Cuisine: [Type]
- Description: [Brief description]
- Prep Time: [X minutes]
- Cook Time: [X minutes]
- Difficulty: [Easy/Medium/Hard]
- Calories: [X] kcal per serving (target: {calories_per_serving} kcal)
- Servings: {num_servings}
- Dietary Type: {meal_type}
- Ingredients Used: [List with quantities]
- Recipe:
  1. [Step 1]
  2. [Step 2]
  [Continue with all steps]
- Nutritional Info per Serving:
  - Protein: [X]g
  - Carbohydrates: [X]g
  - Fats: [X]g
  - Fiber: [X]g
- Optional Additions: [If any]

[Repeat for each meal suggestion]

Analyze the provided ingredients and provide detailed, personalized meal suggestions with complete recipes following the format above."""

    logger.info(f"=== MEAL SUGGESTION API CALL START (TEXT) ===")
    logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        response = model.generate_content(system_prompt)
        
        logger.info(f"=== MEAL SUGGESTION API CALL END ===")
        return response
        
    except Exception as e:
        logger.error(f"Meal suggestion API call failed: {str(e)}")
        raise e

