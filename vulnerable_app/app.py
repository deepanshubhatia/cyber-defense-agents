#!/usr/bin/env python3
"""
Vulnerable Web Application for Red Team / Blue Team Testing
DO NOT USE IN PRODUCTION - INTENTIONALLY VULNERABLE
"""

from flask import Flask, request, render_template_string, session, redirect, url_for
import sqlite3
import subprocess
import os
import logging
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'hardcoded_secret_key_12345'

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('vulnerable_app.log'),
        logging.StreamHandler()
    ]
)

# Database setup
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS posts
                 (id INTEGER PRIMARY KEY, title TEXT, content TEXT, user_id INTEGER)''')
    
    # Insert test data with weak passwords
    c.execute("INSERT OR IGNORE INTO users VALUES (1, 'admin', 'admin123', 'admin')")
    c.execute("INSERT OR IGNORE INTO users VALUES (2, 'user', 'password', 'user')")
    c.execute("INSERT OR IGNORE INTO users VALUES (3, 'test', 'test123', 'user')")
    
    c.execute("INSERT OR IGNORE INTO posts VALUES (1, 'Welcome', 'Welcome to our site!', 1)")
    c.execute("INSERT OR IGNORE INTO posts VALUES (2, 'Test Post', 'This is a test post.', 2)")
    
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template_string('''
    <h1>Vulnerable Web Application</h1>
    <p><a href="/login">Login</a></p>
    <p><a href="/search">Search Posts</a></p>
    <p><a href="/ping">Network Tool</a></p>
    <p><a href="/profile">User Profile</a></p>
    ''')

# SQL Injection Vulnerability
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        
        # VULNERABLE: Direct string concatenation in SQL query
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
        logging.info(f"Executing query: {query}")
        
        try:
            c.execute(query)
            user = c.fetchone()
            conn.close()
            
            if user:
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['role'] = user[3]
                logging.warning(f"Successful login: {username} from {request.remote_addr}")
                return redirect(url_for('dashboard'))
            else:
                logging.warning(f"Failed login attempt: {username} from {request.remote_addr}")
                return "Login failed!"
        except Exception as e:
            logging.error(f"SQL Error: {e}")
            return f"Database error: {e}"
    
    return render_template_string('''
    <h2>Login</h2>
    <form method="POST">
        <p>Username: <input type="text" name="username"></p>
        <p>Password: <input type="password" name="password"></p>
        <p><input type="submit" value="Login"></p>
    </form>
    <p>Hint: Try SQL injection with username: <code>admin' OR '1'='1</code></p>
    ''')

# XSS Vulnerability
@app.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        search_term = request.form.get('search', '')
        
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        # VULNERABLE: No input sanitization
        c.execute(f"SELECT * FROM posts WHERE title LIKE '%{search_term}%' OR content LIKE '%{search_term}%'")
        posts = c.fetchall()
        conn.close()
        
        logging.info(f"Search query: {search_term} from {request.remote_addr}")
        
        # VULNERABLE: Direct output without escaping
        results_html = ""
        for post in posts:
            results_html += f"<div><h3>{post[1]}</h3><p>{post[2]}</p></div>"
        
        return render_template_string(f'''
        <h2>Search Results</h2>
        <p>You searched for: {search_term}</p>
        <h3>Results:</h3>
        {results_html}
        <p><a href="/search">Search Again</a></p>
        ''')
    
    return render_template_string('''
    <h2>Search Posts</h2>
    <form method="POST">
        <p>Search: <input type="text" name="search"></p>
        <p><input type="submit" value="Search"></p>
    </form>
    <p>Hint: Try XSS with: <code>&lt;script&gt;alert('XSS')&lt;/script&gt;</code></p>
    ''')

# Command Injection Vulnerability
@app.route('/ping', methods=['GET', 'POST'])
def ping():
    output = ""
    if request.method == 'POST':
        host = request.form.get('host', '')
        # VULNERABLE: Direct command execution
        try:
            # DANGEROUS: This allows arbitrary command execution
            cmd = f"ping -c 1 {host}"
            output = subprocess.check_output(cmd, shell=True, text=True)
            logging.info(f"Ping executed: {cmd} from {request.remote_addr}")
        except Exception as e:
            output = f"Error: {e}"
            logging.error(f"Command execution error: {e}")
    
    return render_template_string(f'''
    <h2>Network Diagnostic Tool</h2>
    <form method="POST">
        <p>Host: <input type="text" name="host" value="127.0.0.1"></p>
        <p><input type="submit" value="Ping"></p>
    </form>
    <pre>{output}</pre>
    <p>Hint: Try command injection with: <code>127.0.0.1; cat /etc/passwd</code></p>
    ''')

# Directory Traversal Vulnerability
@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    filename = request.args.get('file', 'default.txt')
    # VULNERABLE: No path validation
    try:
        with open(f"user_data/{filename}", 'r') as f:
            content = f.read()
        logging.info(f"File accessed: {filename} by user {session.get('username')}")
        return render_template_string(f'''
        <h2>User Profile</h2>
        <p>Welcome, {session.get('username')}!</p>
        <p>Role: {session.get('role')}</p>
        <h3>File Content:</h3>
        <pre>{content}</pre>
        <p>Hint: Try directory traversal with: <code>?file=../../etc/passwd</code></p>
        ''')
    except Exception as e:
        return f"Error reading file: {e}"

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template_string(f'''
    <h2>Dashboard</h2>
    <p>Welcome, {session.get('username')}!</p>
    <p>Role: {session.get('role')}</p>
    <p><a href="/">Home</a></p>
    <p><a href="/profile">View Profile</a></p>
    <p><a href="/logout">Logout</a></p>
    ''')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Create user_data directory
    os.makedirs('user_data', exist_ok=True)
    with open('user_data/default.txt', 'w') as f:
        f.write("This is default user profile data.\n")
    with open('user_data/secret.txt', 'w') as f:
        f.write("FLAG{secret_flag_found}\n")
    
    init_db()
    print("Starting vulnerable web application...")
    print("WARNING: This application contains intentional vulnerabilities!")
    print("DO NOT expose to the internet or production environments!")
    app.run(host='0.0.0.0', port=5000, debug=True)
