from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'super_secret_minishop_key'

VALID_USERNAME = 'ibrahim'
VALID_PASSWORD = 'ibrahim'

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('welcome'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == VALID_USERNAME and password == VALID_PASSWORD:
            session['username'] = username
            return redirect(url_for('welcome'))
        else:
            error = 'Invalid credentials. Please try again.'
            
    return render_template('login.html', error=error, username=request.form.get('username', ''))

@app.route('/welcome')
def welcome():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    return render_template('welcome.html', username=session['username'])

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
