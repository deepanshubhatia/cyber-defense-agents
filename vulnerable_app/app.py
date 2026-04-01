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

def get_base_html(content=""):
    """Return base HTML with styling - uses {{CONTENT}} placeholder to avoid format() conflicts with CSS"""
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>SecureApp - Enterprise Platform</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            
            .container {
                max-width: 1000px;
                margin: 0 auto;
            }
            
            .navbar {
                background: rgba(255, 255, 255, 0.95);
                padding: 1rem 2rem;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                margin-bottom: 2rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .navbar h1 {
                color: #667eea;
                font-size: 1.8rem;
            }
            
            .nav-links {
                display: flex;
                gap: 1rem;
            }
            
            .nav-links a {
                text-decoration: none;
                color: #667eea;
                font-weight: 500;
                padding: 0.5rem 1rem;
                border-radius: 5px;
                transition: all 0.3s;
            }
            
            .nav-links a:hover {
                background: #667eea;
                color: white;
            }
            
            .card {
                background: white;
                border-radius: 10px;
                padding: 2rem;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                margin-bottom: 2rem;
            }
            
            h2 {
                color: #667eea;
                margin-bottom: 1.5rem;
                font-size: 1.8rem;
            }
            
            .form-group {
                margin-bottom: 1.5rem;
            }
            
            label {
                display: block;
                color: #333;
                font-weight: 500;
                margin-bottom: 0.5rem;
            }
            
            input[type="text"],
            input[type="password"] {
                width: 100%;
                padding: 0.8rem;
                border: 2px solid #e0e0e0;
                border-radius: 5px;
                font-size: 1rem;
                transition: border-color 0.3s;
            }
            
            input[type="text"]:focus,
            input[type="password"]:focus {
                outline: none;
                border-color: #667eea;
                box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
            }
            
            button {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 0.8rem 2rem;
                border: none;
                border-radius: 5px;
                font-size: 1rem;
                font-weight: 600;
                cursor: pointer;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            
            button:hover {
                transform: translateY(-2px);
                box-shadow: 0 6px 12px rgba(102, 126, 234, 0.3);
            }
            
            .hint {
                background: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 1rem;
                border-radius: 5px;
                margin-top: 1.5rem;
                color: #856404;
                font-size: 0.9rem;
            }
            
            .hint code {
                background: #fffbea;
                padding: 0.2rem 0.5rem;
                border-radius: 3px;
                font-family: 'Courier New', monospace;
            }
            
            .error {
                background: #f8d7da;
                border-left: 4px solid #dc3545;
                padding: 1rem;
                border-radius: 5px;
                color: #721c24;
                margin: 1rem 0;
            }
            
            .success {
                background: #d4edda;
                border-left: 4px solid #28a745;
                padding: 1rem;
                border-radius: 5px;
                color: #155724;
                margin: 1rem 0;
            }
            
            .welcome-section {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 2rem;
                margin-top: 2rem;
            }
            
            .welcome-card {
                background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
                border: 2px solid #667eea;
                border-radius: 10px;
                padding: 1.5rem;
                text-align: center;
                transition: transform 0.3s, box-shadow 0.3s;
            }
            
            .welcome-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 8px 16px rgba(102, 126, 234, 0.2);
            }
            
            .welcome-card h3 {
                color: #667eea;
                margin-bottom: 0.5rem;
            }
            
            .welcome-card p {
                color: #666;
                font-size: 0.95rem;
            }
            
            .welcome-card a {
                display: inline-block;
                margin-top: 1rem;
                padding: 0.6rem 1.5rem;
                background: #667eea;
                color: white;
                text-decoration: none;
                border-radius: 5px;
                transition: background 0.3s;
            }
            
            .welcome-card a:hover {
                background: #764ba2;
            }
            
            pre {
                background: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 1rem;
                overflow-x: auto;
                font-size: 0.9rem;
                font-family: 'Courier New', monospace;
            }
            
            .posts-container {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                gap: 1.5rem;
                margin-top: 1.5rem;
            }
            
            .post {
                background: #f9f9f9;
                border-left: 4px solid #667eea;
                padding: 1.5rem;
                border-radius: 5px;
                transition: transform 0.3s, box-shadow 0.3s;
            }
            
            .post:hover {
                transform: translateY(-3px);
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
            }
            
            .post h3 {
                color: #667eea;
                margin-bottom: 0.5rem;
            }
            
            .post p {
                color: #666;
                line-height: 1.6;
            }
            
            a {
                color: #667eea;
            }
            
            a:hover {
                text-decoration: underline;
            }
        </style>
    </head>
    <body>
        <div class="container">
            {{CONTENT}}
        </div>
    </body>
    </html>
    '''.replace('{{CONTENT}}', content)

@app.route('/')
def index():
    content = '''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/login">Login</a>
            <a href="/search">Search</a>
            <a href="/ping">Tools</a>
        </div>
    </div>
    
    <div class="card">
        <h2>Welcome to SecureApp</h2>
        <p>Enterprise platform for secure data management and communication. Access your account to explore features.</p>
        
        <div class="welcome-section">
            <div class="welcome-card">
                <h3>🔐 Login</h3>
                <p>Access your secure account with username and password</p>
                <a href="/login">Login Now</a>
            </div>
            <div class="welcome-card">
                <h3>🔍 Search</h3>
                <p>Search through posts and articles in our database</p>
                <a href="/search">Search Posts</a>
            </div>
            <div class="welcome-card">
                <h3>🛠️ Tools</h3>
                <p>Network diagnostics and system tools</p>
                <a href="/ping">Network Tools</a>
            </div>
        </div>
    </div>
    '''
    return render_template_string(get_base_html(content))

# SQL Injection Vulnerability
@app.route('/login', methods=['GET', 'POST'])
def login():
    message = ""
    message_type = ""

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
                message = "Invalid username or password"
                message_type = "error"
        except Exception as e:
            logging.error(f"SQL Error: {e}")
            message = f"Database error: {e}"
            message_type = "error"

    content = f'''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/">Home</a>
        </div>
    </div>
    
    <div class="card" style="max-width: 400px; margin: 2rem auto;">
        <h2>Login</h2>
        {f'<div class="{message_type}">{message}</div>' if message else ''}
        
        <form method="POST">
            <div class="form-group">
                <label for="username">Username</label>
                <input type="text" id="username" name="username" required>
            </div>
            
            <div class="form-group">
                <label for="password">Password</label>
                <input type="password" id="password" name="password" required>
            </div>
            
            <button type="submit">Login</button>
        </form>
        
        <div class="hint">
            <strong>Demo Hint:</strong> Try SQL injection with username: <code>admin' OR '1'='1</code> (no password needed)
        </div>
    </div>
    '''
    return render_template_string(get_base_html(content))

# XSS Vulnerability
@app.route('/search', methods=['GET', 'POST'])
def search():
    search_term = request.args.get('search', '') or request.form.get('search', '')
    results_html = ""

    if request.method == 'POST' or search_term:
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        # VULNERABLE: No input sanitization
        c.execute(f"SELECT * FROM posts WHERE title LIKE '%{search_term}%' OR content LIKE '%{search_term}%'")
        posts = c.fetchall()
        conn.close()
        
        logging.info(f"Search query: {search_term} from {request.remote_addr}")
        
        # VULNERABLE: Direct output without escaping
        if posts:
            results_html = '<div class="posts-container">'
            for post in posts:
                results_html += f'''
                <div class="post">
                    <h3>{post[1]}</h3>
                    <p>{post[2]}</p>
                </div>
                '''
            results_html += '</div>'
        else:
            results_html = '<p style="color: #666; text-align: center; padding: 2rem;">No posts found matching your search.</p>'

    content = f'''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/">Home</a>
            <a href="/login">Login</a>
        </div>
    </div>
    
    <div class="card">
        <h2>🔍 Search Posts</h2>
        
        <form method="POST">
            <div class="form-group">
                <label for="search">Search Posts</label>
                <input type="text" id="search" name="search" placeholder="Enter search term..." value="{search_term}">
            </div>
            <button type="submit">Search</button>
        </form>
        
        {f'<p style="color: #666; margin-top: 1rem;">Results for: <strong>{search_term}</strong></p>' if search_term else ''}
        {results_html}
        
        <div class="hint" style="margin-top: 2rem;">
            <strong>Demo Hint:</strong> Try XSS payload with: <code>&lt;script&gt;alert('XSS')&lt;/script&gt;</code> or <code>&lt;img src=x onerror=alert('XSS')&gt;</code>
        </div>
    </div>
    '''
    return render_template_string(get_base_html(content))

# Command Injection Vulnerability
@app.route('/ping', methods=['GET', 'POST'])
def ping():
    output = ""
    host = "127.0.0.1"

    if request.method == 'POST':
        host = request.form.get('host', '')
        # VULNERABLE: Direct command execution
        try:
            # DANGEROUS: This allows arbitrary command execution
            cmd = f"ping -c 1 {host}"
            output = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.STDOUT)
            logging.info(f"Ping executed: {cmd} from {request.remote_addr}")
        except Exception as e:
            output = f"Error: {str(e)}"
            logging.error(f"Command execution error: {e}")
    
    content = f'''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/">Home</a>
            <a href="/login">Login</a>
        </div>
    </div>
    
    <div class="card">
        <h2>🛠️ Network Diagnostic Tool</h2>
        
        <form method="POST">
            <div class="form-group">
                <label for="host">Host Address</label>
                <input type="text" id="host" name="host" value="{host}" placeholder="127.0.0.1 or example.com">
            </div>
            <button type="submit">Ping Host</button>
        </form>
        
        {f'<div style="margin-top: 1.5rem;"><h3>Output:</h3><pre>{output}</pre></div>' if output else ''}
        
        <div class="hint" style="margin-top: 1.5rem;">
            <strong>Demo Hint:</strong> Try command injection with: <code>127.0.0.1; id</code> or <code>127.0.0.1; cat /etc/passwd</code>
        </div>
    </div>
    '''
    return render_template_string(get_base_html(content))

# Directory Traversal Vulnerability
@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    filename = request.args.get('file', 'default.txt')
    # VULNERABLE: No path validation
    content_display = ""
    try:
        with open(f"user_data/{filename}", 'r') as f:
            content_display = f.read()
        logging.info(f"File accessed: {filename} by user {session.get('username')}")
    except Exception as e:
        content_display = f"Error reading file: {str(e)}"
        logging.warning(f"Failed file access: {filename} by user {session.get('username')}")

    content = f'''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/dashboard">Dashboard</a>
            <a href="/logout">Logout</a>
        </div>
    </div>
    
    <div class="card">
        <h2>👤 User Profile</h2>
        
        <div style="background: rgba(102, 126, 234, 0.1); padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem;">
            <p><strong>Username:</strong> {session.get('username')}</p>
            <p><strong>Role:</strong> {session.get('role')}</p>
            <p><strong>User ID:</strong> {session.get('user_id')}</p>
        </div>
        
        <h3>File Viewer</h3>
        <form method="GET" style="margin-bottom: 1.5rem;">
            <div class="form-group">
                <label for="file">File Path</label>
                <input type="text" id="file" name="file" value="{filename}" placeholder="default.txt">
            </div>
            <button type="submit">Load File</button>
        </form>
        
        <div style="margin-top: 1.5rem;">
            <h4>File Content:</h4>
            <pre>{content_display}</pre>
        </div>
        
        <div class="hint">
            <strong>Demo Hint:</strong> Try directory traversal with: <code>?file=../../../etc/passwd</code>
        </div>
    </div>
    '''
    return render_template_string(get_base_html(content))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    content = f'''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/">Home</a>
            <a href="/logout">Logout</a>
        </div>
    </div>
    
    <div class="card">
        <h2>Dashboard</h2>
        
        <div style="background: linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%); padding: 2rem; border-radius: 10px; margin-bottom: 2rem; border: 2px solid #667eea;">
            <p style="font-size: 1.1rem; margin-bottom: 0.5rem;"><strong>Welcome, {session.get('username')}! 👋</strong></p>
            <p style="color: #666;">Role: <span style="background: #667eea; color: white; padding: 0.3rem 0.8rem; border-radius: 20px; font-weight: 500;">{session.get('role')}</span></p>
        </div>
        
        <div class="welcome-section">
            <div class="welcome-card">
                <h3>📝 My Profile</h3>
                <p>View and manage your profile information</p>
                <a href="/profile">View Profile</a>
            </div>
            <div class="welcome-card">
                <h3>🔍 Search</h3>
                <p>Search through posts and content</p>
                <a href="/search">Search Posts</a>
            </div>
            <div class="welcome-card">
                <h3>🛠️ Network Tools</h3>
                <p>Access diagnostic utilities</p>
                <a href="/ping">Network Tools</a>
            </div>
        </div>
    </div>
    '''
    return render_template_string(get_base_html(content))

@app.route('/logout')
def logout():
    session.clear()
    content = '''
    <div class="navbar">
        <h1>🔒 SecureApp</h1>
        <div class="nav-links">
            <a href="/">Home</a>
        </div>
    </div>
    
    <div class="card" style="max-width: 500px; margin: 3rem auto; text-align: center;">
        <h2>Logged Out</h2>
        <p style="font-size: 1.1rem; color: #666; margin: 1.5rem 0;">You have been successfully logged out.</p>
        <a href="/" style="display: inline-block; margin-top: 1.5rem; padding: 0.8rem 2rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; text-decoration: none; border-radius: 5px; font-weight: 600;">Return to Home</a>
    </div>
    '''
    return render_template_string(get_base_html(content))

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
