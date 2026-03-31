import os
import fastf1
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import numpy as np 

if not os.path.exists('cache'):
    os.makedirs('cache')
fastf1.Cache.enable_cache('cache')

app = FastAPI(title="F1 Cockpit Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/telemetry/{year}/{gp}/{session}/{driver}")
def get_advanced_telemetry(year: int, gp: str, session: str, driver: str):
    try:
        session_mapping = {"Practice 1": "FP1", "Practice 2": "FP2", "Practice 3": "FP3", "Sprint Qualifying": "SQ", "Sprint": "S", "Qualifying": "Q", "Race": "R"}
        mapped_session = session_mapping.get(session, session)

        f1_session = fastf1.get_session(year, gp, mapped_session)
        f1_session.load(telemetry=True, weather=False, messages=False)

        driver_laps = f1_session.laps.pick_driver(driver)
        if driver_laps.empty:
            return {"error": f"Aucun tour enregistré pour {driver}"}
            
        lap = driver_laps.pick_fastest()
        if pd.isna(lap['Time']):
            return {"error": f"Aucun chrono valide pour {driver}"}

        tel = lap.get_telemetry()
        df = tel[['Time', 'Speed', 'Throttle', 'Brake', 'nGear', 'RPM']].copy()
        df['Time'] = df['Time'].dt.total_seconds()
        
        # CALCUL DE LA FORCE G LONGITUDINALE
        # 1. Convertir la vitesse de km/h à m/s
        speed_ms = df['Speed'] / 3.6
        # 2. Calculer l'accélération (dv/dt) en m/s² avec np.gradient
        accel_ms2 = np.gradient(speed_ms, df['Time'])
        # 3. Convertir en Force G (1 G = 9.81 m/s²)
        df['G_Long'] = accel_ms2 / 9.81

        df = df.fillna(0)

        return df.to_dict(orient='records')

    except Exception as e:
        return {"error": str(e)}