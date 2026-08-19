
# ConsultBae - AI Automation Assignment

## 1. Setup Instructions
Install the required dependencies:
```bash
pip install pandas streamlit soundfile numpy
Run the pipeline and apps:

Task 1 (Data Merge & Ingestion Pipeline):

Bash
python merge_pipeline.py
Task 3 (Mini Audio Collection App):

Bash
streamlit run app.py
2. Data Issues Report (Task 4)
During ingestion and normalization of the 3 source CSVs, the following data quality issues were identified and handled:

#	File Source	Column / Issue	Description & Resolution
1	source2_gig_workers.csv	Empty Row	Row 10 was completely empty (NaN). Dropped automatically using dropna(how='all').
2	source1_naukri_applicants.csv, source3_cbnexus_contacts.csv	Phone Numbers	Inconsistent formatting (+91-900..., 91900..., 900...). Standardized to clean 10-digit phone strings using regex extraction.
3	source1_naukri_applicants.csv	Current CTC	Mixed notation: standard values (e.g. 417964.0) vs LPA notation (e.g. 4.2). Scaled all values < 100 by 100,000 to standardize to annual INR integers.
4	source2_gig_workers.csv	Rate	Mixed payment structures (1415/hr vs 15k/month). Converted monthly rates to approximate hourly rates assuming 160 hours/month.
5	source3_cbnexus_contacts.csv	Verified Flag	Inconsistent boolean strings (Y, yes, No, true). Parsed and standardized to Python/SQLite boolean types.
6	All Sources	Locations / Cities	Inconsistent casing and aliases (GURGAON, Gurgaon, New Delhi, pune). Applied title casing and standardized city mappings.
7	All Sources	Entity Resolution (No common ID)	Resolved candidate identity across databases using hierarchical deduplication matching: Exact Phone Match -> Exact Email Match -> Normalized Name Match.
3. Scaling to 5,000 Workers (Task 5 - Stretch)
What Breaks First?
Local Disk Storage & File I/O: Storing 5,000 concurrent audio uploads directly to the local file system will quickly exhaust server disk space and hit OS file handle limits.

Synchronous Audio Processing: Calculating audio properties (duration, bitrate, loudness via Soundfile/NumPy) synchronously in the request thread will cause request timeouts and lock the application under concurrency.

SQLite Database Locking: SQLite uses file-level locking for writes, which will trigger sqlite3.OperationalError: database is locked errors with 5,000 concurrent submissions.

Pre-Launch Changes:
Object Storage via Pre-signed URLs: Direct browser uploads to cloud object storage (AWS S3 / Cloudflare R2) using pre-signed URLs to offload heavy file transfers from the web server.

Asynchronous Background Processing: Decouple audio analysis using a background task queue (Celery + Redis). The web server records the submission immediately with a 202 Accepted status and processes metrics in the background.

Production Database Migration: Migrate from SQLite to PostgreSQL with connection pooling (PgBouncer) to handle high write concurrency.

Client-Side Validation & Deduplication: Validate audio files and extract initial metadata in the browser before upload, using file waveform hashing to prevent duplicate submissions.

4. Stuck Log
Audio Extraction from Streamlit Browser Uploads:

Problem: When reading browser-recorded audio from st.audio_input directly as bytes into soundfile.read(), it raised unsupported format / incomplete buffer errors.

What I Searched / Asked AI: Looked up handling in-memory audio buffers with soundfile and passing binary streams into io.BytesIO.

Rejected Suggestion: Using pydub and calling ffmpeg in a subprocess on each request, which caused execution delays and external dependency issues.

Resolution: Buffered the incoming stream chunks to a temporary .wav file on disk before reading with soundfile.read(), ensuring valid file headers and accurate duration/loudness extraction.

CTC Unit Normalization Across Candidates:

Problem: source1_naukri_applicants.csv contained mixed CTC data where some rows had absolute annual salary numbers (e.g. 775670.0) while others were recorded in Lakhs Per Annum (e.g. 4.2).

What I Searched / Asked AI: Strategies for automated unit detection in mixed numerical columns.

Rejected Suggestion: Dividing all figures into Lakhs resulted in precision loss for exact salary figures.

Resolution: Implemented a threshold rule: any numeric value below 100 is identified as LPA and multiplied by 100,000 to convert uniformly to integer annual INR.

n8n Webhook Test Timeout Handling:

Problem: Triggering the n8n webhook via CLI returned 404 Not Found when the n8n canvas was not actively listening.

Resolution: Kept the test listener active in n8n UI and automated the test payload delivery via a Python urllib request script.