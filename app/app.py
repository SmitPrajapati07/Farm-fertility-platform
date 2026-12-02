from flask import Flask, render_template, request, jsonify, session, redirect, g, url_for
import sqlite3
import pandas as pd
import os
from datetime import datetime
import joblib
from joblib import load
from tensorflow.keras.preprocessing import image
import tensorflow as tf
import numpy as np

app = Flask(__name__)

app.secret_key = 'sdfguvh6678u8978'


UPLOAD_FOLDER = 'static/uploaded_images'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

DATABASE = 'soil_fertility.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = get_db()
    if db is not None:
        db.close()

@app.route('/')
@app.route('/landing')
def landing():
    return render_template('landing.html')

@app.route('/farmer_register', methods=['GET', 'POST'])
def farmer_register():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        land_area = request.form['land_area']
        crop_type = request.form['crop_type']
        soil_type = request.form['soil_type']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute("INSERT INTO FarmerUsers (name, phone, email, land_area, crop_type, soil_type, password) VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (name, phone, email, land_area, crop_type, soil_type, password))
            db.commit()
        except sqlite3.IntegrityError:
            message =  'Username already exists'
            return render_template('farmer_login.html', message=message)
        
        message =  'Account created successfully'
        
        return render_template('farmer_login.html', message=message)

    return render_template('farmer_register.html')

@app.route('/university_register', methods=['GET', 'POST'])
def university_register():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        university = request.form['university']
        department = request.form['department']
        expertise = request.form['expertise']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute("INSERT INTO UniversityUsers (name, phone, email, university, department, expertise, password) VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (name, phone, email, university, department, expertise, password))
            db.commit()
        except sqlite3.IntegrityError:
            message =  'Username already exists'
            return render_template('university_login.html', message=message)
        
        message =  'Account created successfully'
        
        return render_template('university_login.html', message=message)

    return render_template('university_register.html')

@app.route('/farmer_login', methods=['GET', 'POST'])
def farmer_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM FarmerUsers WHERE email = ? AND password = ?", (email, password))
        email = cursor.fetchone()

        if email:
            # Set session variables to indicate user is logged in
            session['logged_in'] = True
            session['email'] = email
            return redirect('/farmer_home')
        else:
            message =  'Invalid email or password'
            return render_template('farmer_login.html', message=message)

    return render_template('farmer_login.html')

@app.route('/university_login', methods=['GET', 'POST'])
def university_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM UniversityUsers WHERE email = ? AND password = ?", (email, password))
        email = cursor.fetchone()

        if email:
            # Set session variables to indicate user is logged in
            session['logged_in'] = True
            session['email'] = email
            return redirect('/university_home')
        else:
            message =  'Invalid email or password'
            return render_template('university_login.html', message=message)

    return render_template('university_login.html')

@app.route('/farmer_home')
def farmer_home():
    return render_template('farmer_home.html')

@app.route('/university_home')
def university_home():
    return render_template('university_home.html')


@app.route('/view_request', methods=['GET', 'POST'])
def view_request():
    db = get_db()
    cursor = db.cursor()

    # Fetching all farmer requests from the database
    cursor.execute('SELECT * FROM farmer_requests')
    requests = cursor.fetchall()

    # Handling status update and admin comment assignment (if POST method is used)
    if request.method == 'POST':
        request_id = request.form['request_id']
        new_status = request.form['status']
        university_comment = request.form['university_comment']
        assigned_person = request.form['assigned_person']

        # Printing for debugging
        print(f"Request ID: {request_id}")
        print(f"New Status: {new_status}")
        print(f"University Comment: {university_comment}")
        print(f"Assigned Person: {assigned_person}")

        # Update the request with the new status, comment, and assigned person
        cursor.execute(''' 
            UPDATE farmer_requests 
            SET status = ?, university_comment = ?, assigned_person = ? 
            WHERE id = ?
        ''', (new_status, university_comment, assigned_person, request_id))

        db.commit()

        # Refreshing the page after the status update
        return redirect('/view_request')

    # Rendering the page with the fetched requests
    return render_template('view_request.html', requests=requests)


# Route for handling the form submission
@app.route('/farmer_request', methods=['GET', 'POST'])
def farmer_request():
    if request.method == 'POST':
        # Fetching form data
        name = request.form['name']
        crop = request.form['crop']
        soil_type = request.form['soil']
        email = request.form['email']
        problem = request.form['problem']
        status = "pending"
        farmer_comment = ""
        university_comment = ""
        assigned_person = ""

        # Fetching the uploaded image file
        soil_image = request.files['photo']

        if soil_image:
            safe_email = email.replace('@', '_').replace('.', '_')  # sanitize email to create valid filenames
            image_filename = f"{safe_email}_{soil_image.filename}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)

            soil_image.save(file_path)

        soil_image_data = soil_image.read()  # Read the image as binary data

        db = get_db()
        cursor = db.cursor()

        cursor.execute('''
            INSERT INTO farmer_requests (name, crop, soil_type, email, soil_image, problem, status, university_comment, assigned_person)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, crop, soil_type, email, soil_image_data, problem, status, university_comment, assigned_person))

        db.commit()

        message =  'Request has sent successfully. Our team will contact you shortly.'
        return render_template('farmer_request.html', message=message)

    return render_template('farmer_request.html')

@app.route('/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    return redirect('/')

################################## Models ############################


### Crop Quality

class_labels = ['Healthy Maize', 'Healthy Wheat', 'maize ear rot', 'maize fall armyworm', 'maize stem borer', 'Mosaic sugarcane', 'RedRot sugarcane', 'RedRust sugarcane', 'Sugarcane Healthy', 'Wheat aphid', 'Wheat black rust', 'Wheat Brown leaf Rust', 'Wheat leaf blight', 'Wheat mite', 'Wheat powdery mildew', 'Wheat scab', 'Wheat Stem fly', 'Wheat___Yellow_Rust', 'Yellow Rust Sugarcane']
crop_quality_model = tf.keras.models.load_model("../models/crop_quality.keras")

@app.route('/crop_quality', methods=['GET', 'POST'])
def crop_quality():
    '''
    For rendering results on HTML GUI
    '''
    if request.method == 'POST':
    
        crop_name = request.form['crop']

        file = request.files['image']

        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(file_path)

        img = image.load_img(file_path, target_size=(224, 224))
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0)
        img_array /= 255.0

        predictions = crop_quality_model.predict(img_array)
        predicted_class = class_labels[np.argmax(predictions)]

        return render_template('crop_quality.html', image=file_path, predicted_label=predicted_class, message = "")
    return render_template('crop_quality.html')

### Crop yield

# Load the trained model
model = joblib.load("../models/CropYield_model.pkl")
label_encoders = joblib.load("../models/CropYield_Label_Encoders.pkl") 


# Load the dataset and prepare features
dataset = pd.read_csv('../dataset/crop_production.csv')

# Pre-calculate unique values for dropdowns
states = sorted(dataset['State_Name'].unique())
districts = sorted(dataset['District_Name'].unique())
crop_years = sorted(dataset['Crop_Year'].unique())
seasons = sorted(dataset['Season'].unique())
crops = sorted(dataset['Crop'].unique())

@app.route('/crop_yield')
def crop_yield():
    # Render the main page with initial dropdown options
    return render_template('crop_yield.html', 
                           states=states, 
                           districts=districts, 
                           crop_years=crop_years, 
                           seasons=seasons, 
                           crops=crops)

@app.route('/predict', methods=['POST'])
def predict():
    # Get form data from the HTML page
    state = request.form.get('State_Name')
    district = request.form.get('District_Name')
    season = request.form.get('Season')
    crop = request.form.get('Crop')
    area = float(request.form.get('Area'))

    # Convert categorical inputs
    state_encoded = label_encoders['State_Name'].transform([state])[0]
    district_encoded = label_encoders['District_Name'].transform([district])[0]
    season_encoded = label_encoders['Season'].transform([season])[0]
    crop_encoded = label_encoders['Crop'].transform([crop])[0]

    # Ensure column order matches training data
    input_data = pd.DataFrame([[state_encoded, district_encoded, season_encoded, crop_encoded, area]],
                            columns=['State_Name', 'District_Name', 'Season', 'Crop', 'Area'])

    prediction = model.predict(input_data)[0]
    yield_prediction = prediction/area
    
    result = f'The predicted Yield for the given input is: {yield_prediction:.2f}'
    return render_template('crop_yield.html', 
                           result=result,
                           states=states, 
                           districts=districts, 
                           crop_years=crop_years, 
                           seasons=seasons, 
                           crops=crops)

@app.route('/get_options', methods=['POST'])
def get_options():
    """
    This route updates the dropdown options. It accepts a JSON payload with the current selections,
    filters the dataset accordingly, and returns the available unique values for each field.
    """
    data = request.get_json()
    filtered = dataset.copy()
    if data.get('State_Name'):
        filtered = filtered[filtered['State_Name'] == data['State_Name']]
    if data.get('District_Name'):
        filtered = filtered[filtered['District_Name'] == data['District_Name']]
    if data.get('Crop_Year'):
        try:
            crop_year = int(data['Crop_Year'])
            filtered = filtered[filtered['Crop_Year'] == crop_year]
        except:
            pass
    if data.get('Season'):
        filtered = filtered[filtered['Season'] == data['Season']]
    if data.get('Crop'):
        filtered = filtered[filtered['Crop'] == data['Crop']]
    
    options = {
        'State_Name': sorted(filtered['State_Name'].unique().tolist()),
        'District_Name': sorted(filtered['District_Name'].unique().tolist()),
        'Crop_Year': sorted(filtered['Crop_Year'].unique().tolist()),
        'Season': sorted(filtered['Season'].unique().tolist()),
        'Crop': sorted(filtered['Crop'].unique().tolist())
    }
    return jsonify(options)


### Crop Recommendation

loaded_model = load('../models/CropRecommendation_model.joblib')

label_mapping = {
            0: 'apple', 1: 'banana', 2: 'blackgram', 3: 'chickpea', 4: 'coconut', 5: 'coffee', 
            6: 'cotton', 7: 'grapes', 8: 'jute', 9: 'kidneybeans', 10: 'lentil', 11: 'maize', 
            12: 'mango', 13: 'mothbeans', 14: 'mungbean', 15: 'muskmelon', 16: 'orange', 
            17: 'papaya', 18: 'pigeonpeas', 19: 'pomegranate', 20: 'rice', 21: 'watermelon'
        }


image_urls = {
    'apple': "static/apple.jpg",
    'banana': 'static/banana.jpg',
    'blackgram': 'static/blackgram.webp',
    'chickpea': 'static/chickpea.jpg',
    'coconut': 'static/coconut.jpg',
    'coffee': 'static/coffee.jpg',
    'cotton': 'static/cotton.jpg',
    'grapes': 'static/grapes.jpg',
    'jute': 'static/jute.jpg',
    'kidneybeans': 'static/kidneybeans.jpg',
    'lentil': 'static/lentil.jpg',
    'maize': 'static/maize.jpg',
    'mango': 'static/mango.jpg',
    'mothbeans': 'static/mothbeans.jpg',
    'mungbean': 'static/mungbean.jpg',
    'muskmelon': 'static/muskmelon.jpg',
    'orange': 'static/orange.jpg',
    'papaya': 'static/papaya.jpg',
    'pigeonpeas': 'static/pigeonpeas.jpg',
    'pomegranate': 'static/pomegranate.jpg',
    'rice': 'static/rice.jpg',
    'watermelon': 'static/watermelon.jpg'
}


@app.route('/crop_recommendation', methods=['GET', 'POST'])
def crop_recommendation():
    '''
    For rendering results on HTML GUI
    '''
    if request.method == 'POST':

        nitrogen = request.form['nitrogen']
        phosphorous = request.form['phosphorous']
        potassium = request.form['potassium']
        temperature = request.form['temperature']
        humidity = request.form['humidity']
        ph = request.form['ph']
        rainfall = request.form['rainfall']
        
        recommended_crop = loaded_model.predict([[nitrogen, phosphorous, potassium, temperature, humidity, ph, rainfall]])

        predicted_label = label_mapping[recommended_crop[0]]

         # Get the image URL based on the predicted label
        image_url = image_urls.get(predicted_label)

        return render_template('crop_recommendation.html', predicted_label=predicted_label, img=image_url)

    return render_template('crop_recommendation.html')


crop_labels = {
'Maize' : 0,
'Sugarcane': 1,
'Cotton': 2,
'Tobacco': 3,
'Paddy': 4,
'Barley': 5,
'Wheat': 6,
'Millets': 7,
'Oil seeds': 8,
'Pulses': 9,
'Ground Nuts': 10
}

fertilizers_labels = ['Urea','DAP','14-35-14','28-28','17-17-17', '20-20','10-26-26']


@app.route('/fertilizer', methods=['GET', 'POST'])
def fertilizer():
    '''
    For rendering results on HTML GUI
    '''
    if request.method == 'POST':

        Temperature = request.form['temperature']
        Humidity = request.form['humidity']
        Moisture = request.form['moisture']
        Crop = request.form['crop']
        Nitrogen = request.form['nitrogen']
        Potasium = request.form['potasium']
        Phosphorous = request.form['phosphorous']
        
        loaded_model = load('../models/fertilizer_model.joblib')


        Crop_Type = crop_labels[Crop]

        def recommend_fertilizer(Temperature, Humidity, Moisture, Crop_Type, Nitrogen, Potasium, Phosphorous):
            
            prediction = loaded_model.predict([[Temperature, Humidity, Moisture, Crop_Type, Nitrogen, Potasium, Phosphorous]])
            return prediction[0]

        # Get the recommended crop
        recommended_fertilizer = recommend_fertilizer(Temperature, Humidity, Moisture, Crop_Type, Nitrogen, Potasium, Phosphorous)
        
        return render_template('fertilizer.html', predicted_label=fertilizers_labels[recommended_fertilizer])

    return render_template('fertilizer.html')


if __name__ == '__main__':

    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    app.run(debug=True)
