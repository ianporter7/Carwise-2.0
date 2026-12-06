# CarWise 2.0
Custom HTML/CSS/JavaScript frontend and FastAPI backend. Deploy together on Render (no separate frontend hosting required).

1. Create a new GitHub repository named CarWise-2 (private is fine).
2. Unzip this package. Upload the contents of CarWise2, including the static folder, to the root of the new repository. Do not upload the ZIP itself.
3. Sign into https://dashboard.render.com/ using GitHub. Create a Web Service, select the new repository, choose Python, and set build command `pip install -r requirements.txt` and start command `uvicorn main:app --host 0.0.0.0 --port $PORT`. Set environment variable PYTHON_VERSION to 3.11.11. Choose an available instance plan; check pricing before proceeding.
4. Deploy and open the assigned URL. Free instances may sleep or have insufficient memory; check logs if deployment fails.

Local run: python -m pip install -r requirements.txt; python -m uvicorn main:app --reload; open http://127.0.0.1:8000.

Historical listings only. No personal data stored by the application. Name and life stage remain in browser; rankings use budget, driving inputs, body style and priority. Vehicle art is generic. No persistent saved vehicles. Loan calculator is separate from economic cost.
