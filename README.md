# SessionGuard AI — Real-Time Concurrent Login & Anomaly Detection

A lightweight, AI-powered web application built for the **Xiaomi Edge NextGen Scholar Program (AI Milestone 7 Capstone)**. It detects unauthorized account sharing, odd-hour logins, and concurrent sessions in real time, allowing admins to revoke suspicious sessions with one click.

## Features
- **Concurrent Session Tracking:** Monitors active devices per user ID using unique session tokens stored in SQLite.
- **AI Risk Scoring:** Uses `IsolationForest` (Scikit-learn) combined with session-limit rules to assign a real-time Risk Score (0–100).
- **Live Admin Dashboard:** Auto-refreshes every 5 seconds with color-coded risk badges (`Safe`, `Suspicious`, `High Risk`).
- **One-Click Force Logout:** Instantly invalidates any suspicious session token.

## Tech Stack
- **Backend & ML:** Python, Flask, Scikit-learn (`IsolationForest`), NumPy
- **Database:** SQLite (`monitor.db`)
- **Frontend:** HTML, CSS

## How to Run Locally
1. Clone the repository:
   ```bash
   git clone [https://github.com/Ayush0773/SessionGuard-AI.git](https://github.com/Ayush0773/SessionGuard-AI.git)
   cd SessionGuard-AI
Run the app:
python app.py

Demo Credentials
Admin: admin@company.com / admin123

Employee: emp101@company.com / emp123 (Max allowed sessions: 1)

Author
Ayush Tiwari — MCA, G.L. Bajaj Institute of Technology & Management
