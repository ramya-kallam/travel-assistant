# Travel Assistant App

An intelligent AI-powered Travel Assistant built with React Native (Expo) and a Python FastAPI backend. The app creates highly optimized travel itineraries using a Genetic Algorithm and offers advanced AI replanning features.

---

## 🛠 Project Architecture

This repository consists of two main parts:
1. **Frontend**: React Native application built with Expo (`/app` directory)
2. **Backend**: Python FastAPI service handling AI and complex routing workflows (`/backend_extra` directory)

---

## 🚀 Getting Started

To run this project locally, you will need to set up both the backend and frontend environments.

### 1. Environment Secrets Setup
Create a `.env` file in **both** the project root and the `backend_extra` folder with the following variables. (Ask the project owner for the valid keys):
```env
# Expo Client
EXPO_PUBLIC_SUPABASE_URL=your_supabase_url
EXPO_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key

# Backend
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key
GOOGLE_API_KEY=your_google_maps_api_key
WEATHER_API_KEY=your_openweather_api_key
MISTRAL_API_KEYS=your_mistral_api_key
```

### 2. Backend Setup (Python FastAPI)
1. Open a terminal and navigate to the backend directory:
   ```bash
   cd backend_extra
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Mac/Linux:
   source venv/bin/activate
   ```
3. Install the required Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the backend server:
   ```bash
   python -m uvicorn backend_app.main:app --reload --host 0.0.0.0 --port 5000
   ```
   *The backend will now be running at `http://localhost:5000`*

### 3. Frontend Setup (React Native Expo)
1. Open a new terminal session at the root of the project.
2. Install the JavaScript dependencies:
   ```bash
   npm install
   ```
3. Check and update the `API_BASE_URL` in `app/config/config.js` if necessary (make sure it points to your locally running backend `http://localhost:5000` or your machine's local IP address).
4. Start the Expo development server:
   ```bash
   npx expo start
   ```
5. Press `a` to open in an Android Emulator, `i` to open in an iOS Simulator, or scan the QR code using the **Expo Go** app on your physical mobile device.

---

## 📝 Technologies Used
- **Frontend**: React Native, Expo
- **Backend**: Python, FastAPI
- **Database & Auth**: Supabase
- **AI & Logic**: LangChain, LangGraph, custom Genetic Algorithm
- **External Services**: Mistral AI, Google Places API, OpenWeather API
