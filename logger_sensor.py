import serial
import serial.tools.list_ports
import time
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button
from datetime import datetime

# --- 1. SETUP PORT OTOMATIS ---
def get_serial_port():
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("Tidak ada port serial yang terdeteksi!")
        return None
    for i, p in enumerate(ports):
        print(f"[{i}] {p.device} - {p.description}")
    while True:
        try:
            choice = int(input("Pilih nomor port (contoh: 0): "))
            if 0 <= choice < len(ports):
                return ports[choice].device
        except ValueError:
            pass

selected_port = get_serial_port()
if not selected_port: exit()

# Sesuai dengan Serial.begin(115200) di Arduino [cite: 6]
BAUD_RATE = 115200 
waktu_start = datetime.now().strftime("%Y%m%d_%H%M%S")
EXCEL_FILENAME = f'Log_Sensor_{waktu_start}.xlsx'

# --- 2. INISIALISASI SERIAL ---
try:
    ser = serial.Serial(selected_port, BAUD_RATE, timeout=1)
    print(f"Terhubung ke {selected_port}...")
    time.sleep(2) # Tunggu reset [cite: 6]
except Exception as e:
    print(f"Error Koneksi: {e}")
    exit()

# --- 3. VARIABEL DATA ---
# Menyimpan data Getar, AX, AY, dan AZ [cite: 2, 12]
data_history = {'Waktu': [], 'Getar': [], 'AX': [], 'AY': [], 'AZ': []}
is_running = True 

# --- 4. SETUP GRAFIK (MATPLOTLIB) ---
plt.style.use('bmh')
fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(10, 8))
plt.subplots_adjust(bottom=0.15, hspace=0.3)

ax1.set_title("Real-time Vibration Status (Digital)")
ax1.set_ylabel("Getar (0/1)")
ax1.grid(True)

ax2.set_title("Real-time MPU6050 Acceleration")
ax2.set_ylabel("Raw Value")
ax2.set_xlabel("Data Points")
ax2.grid(True)

# Inisialisasi Line Grafik
line_getar, = ax1.plot([], [], label='Getar', color='red', lw=2)
line_ax,    = ax2.plot([], [], label='AX', color='blue')
line_ay,    = ax2.plot([], [], label='AY', color='green')
line_az,    = ax2.plot([], [], label='AZ', color='orange')

ax1.legend(loc='upper right')
ax2.legend(loc='upper right')

# --- 5. FUNGSI SIMPAN DATA ---
def save_data(event=None):
    global is_running
    is_running = False
    ani.event_source.stop()
    if ser.is_open: ser.close()
    
    if len(data_history['Waktu']) > 0:
        print(f"\nMenyimpan ke {EXCEL_FILENAME}...")
        df = pd.DataFrame(data_history)
        df.to_excel(EXCEL_FILENAME, index=False)
        print("Selesai! File berhasil disimpan.")
    else:
        print("Tidak ada data untuk disimpan.")
    plt.close()

# Tombol Stop
ax_btn = plt.axes([0.4, 0.02, 0.2, 0.05]) 
btn = Button(ax_btn, 'STOP & SAVE', color='red', hovercolor='pink')
btn.on_clicked(save_data)

# --- 6. FUNGSI UPDATE (LOOPING) ---
def update_plot(frame):
    if not is_running: return
    
    try:
        while ser.in_waiting:
            # Baca per baris dari Arduino [cite: 14, 15]
            raw_line = ser.readline().decode('utf-8', errors='ignore').strip()
            
            # Hanya proses baris yang berisi DATA CSV [cite: 16, 17]
            if raw_line.startswith("DATA,"):
                parts = raw_line.split(",")
                
                if len(parts) == 5: # DATA, getar, ax, ay, az
                    _, getar, ax_val, ay_val, az_val = parts
                    
                    timestamp = datetime.now().strftime('%H:%M:%S')
                    
                    # Update dictionary
                    data_history['Waktu'].append(timestamp)
                    data_history['Getar'].append(float(getar))
                    data_history['AX'].append(float(ax_val))
                    data_history['AY'].append(float(ay_val))
                    data_history['AZ'].append(float(az_val))
                    
                    print(f"[{timestamp}] Rec: G:{getar} X:{ax_val} Y:{ay_val} Z:{az_val}")

                    # Update Data Line
                    x_idx = range(len(data_history['Waktu']))
                    line_getar.set_data(x_idx, data_history['Getar'])
                    line_ax.set_data(x_idx, data_history['AX'])
                    line_ay.set_data(x_idx, data_history['AY'])
                    line_az.set_data(x_idx, data_history['AZ'])

                    # Auto Scroll (Tampilkan 50 data terakhir)
                    for ax_plt in [ax1, ax2]:
                        ax_plt.relim()
                        ax_plt.autoscale_view()
                        if len(x_idx) > 50:
                            ax_plt.set_xlim(len(x_idx)-50, len(x_idx)+2)
                        else:
                            ax_plt.set_xlim(0, len(x_idx)+5)
            
            # Jika ada pesan status (bukan data sensor)
            elif raw_line.startswith("STATUS:"):
                print(f"-- Info: {raw_line}")

    except Exception as e:
        print(f"Error: {e}")

# Jalankan Animasi
ani = FuncAnimation(fig, update_plot, interval=100, cache_frame_data=False)
print("\nMulai Logging... Klik tombol 'STOP & SAVE' untuk mengakhiri.")
plt.show()