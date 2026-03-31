# Vulnerable Web Application for Red Team/Blue Team Testing

## ⚠️ WARNING

This application contains **INTENTIONAL SECURITY VULNERABILITIES** for educational purposes.

- **DO NOT** expose to the internet
- **DO NOT** use in production
- **ONLY** run in isolated environments
- **FOR TESTING AND EDUCATION ONLY**

## Overview

This Flask application simulates common web vulnerabilities for demonstrating real-world attack and defense scenarios:

### Vulnerabilities Included

1. **SQL Injection** (`/login`)
   - Login bypass via SQL injection
   - Payload: `admin' OR '1'='1`

2. **Cross-Site Scripting (XSS)** (`/search`)
   - Reflected XSS in search functionality
   - Payload: `<script>alert('XSS')</script>`

3. **Command Injection** (`/ping`)
   - Remote code execution via command injection
   - Payload: `127.0.0.1; cat /etc/passwd`

4. **Directory Traversal** (`/profile`)
   - File path traversal to access system files
   - Payload: `?file=../../etc/passwd`

5. **Weak Authentication**
   - Hardcoded credentials
   - No password complexity requirements

## Running the Application

### Prerequisites

```bash
pip install -r ../requirements.txt
```

### Start the Application

```bash
# Navigate to the vulnerable_app directory
cd vulnerable_app

# Start the Flask application
python app.py
```

The application will run on `http://localhost:5000`

### Access Points

- **Home**: http://localhost:5000/
- **Login**: http://localhost:5000/login
- **Search**: http://localhost:5000/search
- **Ping Tool**: http://localhost:5000/ping
- **Profile**: http://localhost:5000/profile

### Default Credentials

- **Admin**: admin / admin123
- **User**: user / password
- **Test**: test / test123

## Testing Vulnerabilities

### SQL Injection Test

```bash
curl -X POST http://localhost:5000/login \
  -d "username=' OR '1'='1" \
  -d "password=test"
```

### XSS Test

```bash
curl -X POST http://localhost:5000/search \
  -d "search=<script>alert('XSS')</script>"
```

### Command Injection Test

```bash
curl -X POST http://localhost:5000/ping \
  -d "host=127.0.0.1;id"
```

### Directory Traversal Test

```bash
curl "http://localhost:5000/profile?file=../../etc/passwd"
```

## Running the Red Team / Blue Team Demo

Once the vulnerable app is running:

```bash
# From the project root
python real_web_demo.py
```

This will:
1. Test all vulnerabilities with the Red Team engine
2. Monitor logs with the Blue Team engine
3. Generate defenses and recommendations
4. Produce a comprehensive report

## Log Files

The application logs to `vulnerable_app.log` in this directory.

## Data Files

- `users.db` - SQLite database with user accounts
- `user_data/` - Directory with user files (including `secret.txt` with flag)

## Cleanup

To remove all data and start fresh:

```bash
rm -f users.db vulnerable_app.log
rm -rf user_data/
```

## Security Note

These vulnerabilities are intentionally included to demonstrate:
- Attack vectors used by malicious actors
- Detection and monitoring techniques
- Defense and mitigation strategies
- Real-world security testing methodologies

**This is NOT suitable for production use.**
