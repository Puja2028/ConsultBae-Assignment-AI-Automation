import streamlit as st
import soundfile as sf
import numpy as np
import sqlite3
import os
from datetime import datetime

# DB Init
conn = sqlite3.connect('consultbae.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS audio_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT,
    phone_number TEXT,
    audio_path TEXT,
    duration_seconds REAL,
    sample_rate_khz REAL,
    bitrate_kbps REAL,
    loudness_db REAL,
    noise_quality_estimate TEXT,
    submitted_at TIMESTAMP
)
''')
conn.commit()

os.makedirs('audio_store', exist_ok=True)

st.set_page_config(page_title="ConsultBae Audio Portal", layout="wide")
st.title("🎙️ ConsultBae Gig Audio Submission Portal")

tab1, tab2 = st.tabs(["Submit Audio", "Submissions Dashboard"])

with tab1:
    st.subheader("Submit Audio Sample")
    with st.form("audio_form", clear_on_submit=True):
        name = st.text_input("Full Name *")
        phone = st.text_input("Phone Number *")
        audio_file = st.file_uploader("Upload Audio (.wav, .mp3, .ogg, .m4a)", type=['wav', 'mp3', 'ogg', 'm4a'])
        recorded_audio = st.audio_input("Or Record Directly in Browser")

        submit = st.form_submit_button("Submit Recording")

        if submit:
            chosen_audio = audio_file or recorded_audio
            if not name or not phone or not chosen_audio:
                st.error("Please provide your name, phone number, and an audio file/recording.")
            else:
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = f"audio_store/{phone}_{timestamp_str}.wav"
                
                with open(file_path, "wb") as f:
                    f.write(chosen_audio.getbuffer())

                # Extract audio properties
                data, samplerate = sf.read(file_path)
                duration = len(data) / float(samplerate)
                sample_rate_khz = samplerate / 1000.0
                
                # Approximate Bitrate
                file_size_bytes = os.path.getsize(file_path)
                bitrate_kbps = (file_size_bytes * 8) / (duration * 1000) if duration > 0 else 0
                
                # RMS Loudness (dBFS)
                rms = np.sqrt(np.mean(data**2))
                loudness_db = 20 * np.log10(rms) if rms > 0 else -100.0

                # Noise Quality Estimate
                noise_est = "Good (Low Noise)" if loudness_db > -35 else "Warning: Low Audio / High Noise"

                # Save to Database
                cursor.execute('''
                    INSERT INTO audio_submissions 
                    (candidate_name, phone_number, audio_path, duration_seconds, sample_rate_khz, bitrate_kbps, loudness_db, noise_quality_estimate, submitted_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (name, phone, file_path, round(duration, 2), round(sample_rate_khz, 2), round(bitrate_kbps, 2), round(loudness_db, 2), noise_est, datetime.now()))
                conn.commit()

                st.success("✅ Submission saved successfully!")
                st.json({
                    "Duration (s)": round(duration, 2),
                    "Sample Rate (kHz)": sample_rate_khz,
                    "Bitrate (kbps)": round(bitrate_kbps, 2),
                    "Loudness (dBFS)": round(loudness_db, 2),
                    "Quality": noise_est
                })

with tab2:
    st.subheader("Submissions Log")
    cursor.execute("SELECT * FROM audio_submissions ORDER BY id DESC")
    rows = cursor.fetchall()
    
    if not rows:
        st.info("No audio submissions yet.")
    else:
        for r in rows:
            col1, col2 = st.columns([2, 3])
            with col1:
                st.write(f"**{r[1]}** ({r[2]})")
                st.caption(f"Submitted: {r[9]}")
                st.write(f"⏱ Duration: `{r[4]}s` | 🎚 Sample Rate: `{r[5]} kHz` | 🔊 Loudness: `{r[7]} dB`")
                st.badge(r[8])
            with col2:
                if os.path.exists(r[3]):
                    st.audio(r[3])
            st.divider()