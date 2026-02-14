from flask import Flask, render_template, request, redirect, url_for, flash
from flask_mysqldb import MySQL
import MySQLdb.cursors

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# MySQL configurations
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'varshu@60070'
app.config['MYSQL_DB'] = 'organ_donor_system'

mysql = MySQL(app)

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        blood_group = request.form['blood_group']
        phone = request.form['phone']
        organ = request.form['organ']
        location = request.form['location']
        city = request.form['city']

        cursor = mysql.connection.cursor()
        cursor.execute('''
            INSERT INTO registration (name, age, blood_group, phone, organ, location, city)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (name, age, blood_group, phone, organ, location, city))
        mysql.connection.commit()
        cursor.close()

        return redirect('/donor-list')
    
    return render_template('register.html')

@app.route('/donor-list')
def donor_list():
    search_term = request.args.get('search', '').lower()

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    if search_term:
        cursor.execute('''
            SELECT * FROM registration
            WHERE LOWER(name) LIKE %s OR LOWER(organ) LIKE %s OR LOWER(blood_group) LIKE %s OR LOWER(city) LIKE %s
        ''', (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%', f'%{search_term}%'))
    else:
        cursor.execute('SELECT * FROM registration')

    donors = cursor.fetchall()
    cursor.close()
    return render_template('donors.html', donors=donors, search_query=search_term)

@app.route('/delete-donor/<int:donor_id>', methods=['POST'])
def delete_donor(donor_id):
    cursor = mysql.connection.cursor()
    cursor.execute('DELETE FROM registration WHERE id = %s', (donor_id,))
    mysql.connection.commit()
    cursor.close()
    flash('Donor deleted successfully.')
    return redirect(url_for('donor_list'))

@app.route('/dashboard')
def dashboard():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT COUNT(*) AS total FROM registration')
    total_donors = cursor.fetchone()['total']

    cursor.execute('SELECT organ, COUNT(*) AS count FROM registration GROUP BY organ')
    organ_data = cursor.fetchall()
    cursor.close()

    organs = [row['organ'] for row in organ_data]
    counts = [row['count'] for row in organ_data]

    return render_template('dashboard.html', total_donors=total_donors, organs=organs, counts=counts)

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        feedback_text = request.form['feedback_text']

        cursor = mysql.connection.cursor()
        cursor.execute('''
            INSERT INTO feedback (name, email, feedback_text)
            VALUES (%s, %s, %s)
        ''', (name, email, feedback_text))
        mysql.connection.commit()
        cursor.close()

        return redirect(url_for('thank_you'))

    return render_template('feedback.html')

@app.route('/thank-you')
def thank_you():
    return render_template('thank_you.html')

@app.route('/view-feedback')
def view_feedback():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT id, name, email, feedback_text FROM feedback ORDER BY id DESC')
    feedback_list = cursor.fetchall()
    cursor.close()
    return render_template('view_feedback.html', feedback_list=feedback_list)

@app.route('/request')
def request_form():
    return render_template('request.html')

@app.route('/submit_request', methods=['POST'])
def submit_request():
    name = request.form['full_name']
    age = request.form['age']
    blood_group = request.form['blood_group']
    organ = request.form['organ_needed']
    hospital = request.form['hospital_area']
    contact_number = request.form['contact_number']
    additional_info = request.form.get('additional_info', '')

    cursor = mysql.connection.cursor()
    cursor.execute('''
        INSERT INTO organ_requests (full_name, age, blood_group, organ_needed, hospital_area, contact_number, additional_info, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ''', (name, age, blood_group, organ, hospital, contact_number, additional_info, 'Pending'))
    mysql.connection.commit()
    cursor.close()

    return redirect(url_for('thank_you'))

@app.route('/view-requests')
def view_requests():
    cursor = mysql.connection.cursor()

    cursor.execute("SELECT id, full_name, age, blood_group, organ_needed, hospital_area, contact_number, status FROM organ_requests")
    requests_data = cursor.fetchall()

    all_requests = []

    for req in requests_data:
        req_id, full_name, age, blood_group, organ_needed, hospital_area, contact_number, status = req

        organ_needed_norm = organ_needed.lower().strip()
        blood_group_norm = blood_group.lower().strip()

        # Get donors matching organ only
        cursor.execute('''
            SELECT id, name, age, blood_group, organ 
            FROM registration 
            WHERE LOWER(TRIM(organ)) = %s
        ''', (organ_needed_norm,))
        matched_donors_raw = cursor.fetchall()

        matched_donors = []
        for d in matched_donors_raw:
            donor_id, donor_name, donor_age, donor_blood, donor_organ = d
            blood_group_matches = (donor_blood.lower().strip() == blood_group_norm)
            matched_donors.append({
                'id': donor_id,
                'name': donor_name,
                'age': donor_age,
                'blood_group': donor_blood,
                'organ': donor_organ,
                'blood_group_match': blood_group_matches
            })

        all_requests.append({
            'request': {
                'id': req_id,
                'full_name': full_name,
                'age': age,
                'blood_group': blood_group,
                'organ_needed': organ_needed,
                'hospital_area': hospital_area,
                'contact_number': contact_number,
                'status': status,
            },
            'matches': matched_donors
        })

    cursor.close()
    return render_template('view_requests.html', all_requests=all_requests)

@app.route('/delete-request/<int:req_id>', methods=['POST'])
def delete_request(req_id):
    cursor = mysql.connection.cursor()

    # Fetch organ and blood_group for matching deletion
    cursor.execute('SELECT organ_needed, blood_group FROM organ_requests WHERE id = %s', (req_id,))
    data = cursor.fetchone()

    if data:
        organ, blood_group = data['organ_needed'], data['blood_group']
        cursor.execute('DELETE FROM registration WHERE organ = %s AND blood_group = %s', (organ, blood_group))

    cursor.execute('DELETE FROM organ_requests WHERE id = %s', (req_id,))
    mysql.connection.commit()
    cursor.close()
    flash('Request and matched donors deleted successfully.')
    return redirect(url_for('view_requests'))

@app.route('/process-request/<int:req_id>', methods=['POST'])
def process_request(req_id):
    cursor = mysql.connection.cursor()
    cursor.execute('UPDATE organ_requests SET status = %s WHERE id = %s', ('Processing', req_id))
    mysql.connection.commit()
    cursor.close()
    flash('Request marked as Processing.')
    return redirect(url_for('view_requests'))

if __name__ == '__main__':
    app.run(debug=True)
