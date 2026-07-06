# New Python Backend for AI Integration

## How to Run

1. Install dependencies (if not already installed):
   ```bash
   pip install flask flask-cors
   ```
2. Start the backend:
   ```bash
   python new_backend.py
   ```
   The backend will run on `http://localhost:5000` by default.

## API Endpoint

- **POST** `/ai`
  - Request body (JSON):
    ```json
    { "message": "your message here" }
    ```
  - Response (JSON):
    ```json
    { "response": "AI received: your message here" }
    ```

## CORS
- CORS is enabled, so you can call this API from your frontend (React or other clients running on a different port).

## Example Frontend Call (JavaScript)
```js
fetch('http://localhost:5000/ai', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ message: 'Hello AI!' })
})
  .then(res => res.json())
  .then(data => console.log(data.response));
```