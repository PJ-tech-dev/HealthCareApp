from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/ai', methods=['POST'])
def ai_endpoint():
    data = request.get_json()
    user_message = data.get('message', '')
    # Dummy AI response for now
    ai_response = f"AI received: {user_message}"
    return jsonify({'response': ai_response})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)