import sqlite3
import time
from datetime import datetime

print("======================")
print("--- SKALA COMPUTER ---")
print("======================")

def setup_legacy_db():
    conn = sqlite3.connect('Praktikum_bd.db')
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS RawSensors")
    cursor.execute('''
        CREATE TABLE RawSensors (
            ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Sensor_code TEXT,
            Value1 REAL,
            Status INT,  -- 0: OK, 1: Warning, 2: AZ-5
            Logtime TEXT
        )
    ''')

    sample_data = [
        ('TC_01_45', 285.5, 0, '1986-04-25 23:10:00'),
        ('CPS_ROD_12', 1.2, 0, '1986-04-25 23:15:00'),
        ('MCP_PUMP_A', 7500.0, 0, '1986-04-25 23:20:00'),
        ('TC_08_22', 310.2, 1, '1986-04-26 01:23:40'),
        ('CPS_ALL', 0.0, 2, '1986-04-26 01:23:40')
    ]
    cursor.executemany("INSERT INTO RawSensors (Sensor_code, Value1, Status, Logtime) VALUES (?, ?, ?, ?)",
                       sample_data)
    conn.commit()
    conn.close()

def setup_modern_mcr_db():
    conn = sqlite3.connect('mcr_modern.db')
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS CoreTelemetry")
    cursor.execute('''
        CREATE TABLE CoreTelemetry (
            Record_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Zone_X INTEGER,
            Zone_Y INTEGER,
            Parametertype TEXT,
            Value2 REAL,
            Is_Critical BOOLEAN,
            Timestamp DATETIME
        )
    ''')
    conn.commit()
    conn.close()

def migrate_data():
    print("[MCR] Initializing data transfer from SKALA mainframe . . .")

    conn_old = sqlite3.connect('Praktikum_bd.db')
    cursor_old = conn_old.cursor()

    conn_new = sqlite3.connect('mcr_modern.db')
    cursor_new = conn_new.cursor()

    cursor_old.execute("SELECT Sensor_code, Value1, Status, Logtime FROM RawSensors")
    records = cursor_old.fetchall()

    transformed_data = []

    for row in records:
        Sensor_code, Value1, Status, Logtime = row
        zone_x, zone_y = 0, 0
        param_type = "UNKNOWN"

        if Sensor_code.startswith('TC_'):
            parts = Sensor_code.split('_')
            zone_x, zone_y = int(parts[1]), int(parts[2])
            param_type = "TEMPERATURE"
        elif Sensor_code.startswith('CPS_'):
            param_type = "CONTROL_ROD"
        elif Sensor_code.startswith('MCP_'):
            param_type = "COOLANT_PUMP"

        is_critical = True if Status >= 1 else False
        dt_obj = datetime.strptime(Logtime, "%Y-%m-%d %H:%M:%S")

        transformed_data.append((zone_x, zone_y, param_type, Value1, is_critical, dt_obj))

        time.sleep(0.1)
        status_msg = "NORMAL" if not is_critical else "ALERT!"
        print(f"[SENSOR] {Sensor_code} -> Transformed. Status: {status_msg}")

    print("\n[MCR] Writing to the modern MCR database . . .")
    cursor_new.executemany('''
        INSERT INTO CoreTelemetry (Zone_X, Zone_Y, Parametertype, Value2, Is_Critical, Timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', transformed_data)
    conn_new.commit()

    cursor_new.execute("SELECT COUNT(*) FROM CoreTelemetry")
    total_migrated = cursor_new.fetchone()[0]
    print(f"\n[MCR] Migration completed. Records transferred: {total_migrated} . . .")
    print("----------------------")
    print("======================")
    conn_old.close()
    conn_new.close()

if __name__ == "__main__":
    setup_legacy_db()
    setup_modern_mcr_db()
    migrate_data()