# pip install flask


from flask import Flask, request, render_template_string, flash, redirect, url_for
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
# Secret key is required to use flash messages for success/error alerts
app.secret_key = "super_secret_key_123"

# Create a folder to store the saved text files
SAVE_DIR = "saved_texts"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

# The HTML/CSS for our Web GUI
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Local Text Saver</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f4f7f6;
            color: #333;
            max-width: 650px;
            margin: 50px auto;
            padding: 30px;
            background: white;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        h2 { text-align: center; color: #2c3e50; margin-top: 0; }
        label { display: block; margin-top: 20px; font-weight: 600; color: #555; }
        input[type="text"], textarea {
            width: 100%;
            padding: 12px;
            margin-top: 8px;
            border: 1px solid #ddd;
            border-radius: 6px;
            box-sizing: border-box;
            font-size: 14px;
            transition: border 0.3s;
        }
        input[type="text"]:focus, textarea:focus {
            border-color: #3498db;
            outline: none;
        }
        textarea { height: 250px; resize: vertical; font-family: inherit; }
        button {
            margin-top: 25px;
            width: 100%;
            padding: 14px;
            background-color: #2ecc71;
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
            transition: background 0.3s;
        }
        button:hover { background-color: #27ae60; }

        /* Flash message styling */
        .flash { padding: 12px; margin-bottom: 20px; border-radius: 6px; text-align: center; font-weight: 500; }
        .success { background-color: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .error { background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
    </style>
</head>
<body>
    <h2>📝 Web Text Saver</h2>

    <!-- Display Success/Error Messages -->
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="flash {{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    <!-- The Form -->
    <form method="POST" action="/">
        <label for="filename">Filename:</label>
        <input type="text" id="filename" name="filename" placeholder="my_notes.txt" required>

        <label for="text_content">Enter your text:</label>
        <textarea id="text_content" name="text_content" placeholder="Type or paste your text here..."></textarea>

        <button type="submit">💾 Save to Local File</button>
    </form>
</body>
</html>
"""


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # 1. Get data from the HTML form
        raw_filename = request.form.get('filename', '').strip()
        text_content = request.form.get('text_content', '')

        # 2. Validate and secure the filename
        if not raw_filename:
            flash("Please provide a filename.", "error")
            return redirect(url_for('index'))

        # secure_filename removes dangerous characters (like ../)
        filename = secure_filename(raw_filename)

        if not filename.endswith('.txt'):
            filename += '.txt'

        filepath = os.path.join(SAVE_DIR, filename)

        # 3. Save the file locally
        try:
            with open(filepath, 'w', encoding='utf-8') as file:
                file.write(text_content)
            flash(f"✅ Successfully saved as '{filename}'!", "success")
        except Exception as e:
            flash(f"❌ Error saving file: {e}", "error")

        return redirect(url_for('index'))

    # Render the HTML GUI
    return render_template_string(HTML_TEMPLATE)


if __name__ == '__main__':
    # Run the local web server
    print("Starting server... Open your browser and go to: http://127.0.0.1:5000")
    app.run(debug=True)