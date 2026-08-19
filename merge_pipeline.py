import pandas as pd
import sqlite3
import re
import numpy as np

def clean_phone(p):
    if pd.isna(p) or not str(p).strip():
        return None
    p_str = re.sub(r'\D', '', str(p).split('.')[0])
    if len(p_str) == 12 and p_str.startswith('91'):
        p_str = p_str[2:]
    return p_str if len(p_str) == 10 else None

def clean_email(e):
    if pd.isna(e) or not str(e).strip():
        return None
    return str(e).strip().lower()

def clean_city(c):
    if pd.isna(c) or not str(c).strip():
        return None
    c = str(c).strip().title()
    mapping = {
        'New Delhi': 'Delhi',
        'Ncr': 'Delhi-NCR',
        'Gurugram': 'Gurgaon'
    }
    return mapping.get(c, c)

def clean_ctc(val):
    if pd.isna(val):
        return None
    val = float(val)
    # If entered as LPA (e.g. 4.2), convert to annual integer (420000)
    if val < 100:
        return val * 100000.0
    return val

def clean_rate(r):
    if pd.isna(r):
        return None
    r_str = str(r).lower().replace(',', '').strip()
    if '/hr' in r_str:
        num = re.findall(r'\d+', r_str)
        return float(num[0]) if num else None
    if 'k/month' in r_str or 'month' in r_str:
        num = re.findall(r'\d+', r_str)
        if num:
            # Approx 160 hours / month
            return (float(num[0]) * 1000) / 160.0
    return None

def clean_bool(b):
    if pd.isna(b):
        return False
    return str(b).strip().lower() in ['y', 'yes', 'true', '1']

def clean_skills(s):
    if pd.isna(s):
        return []
    return [x.strip().title() for x in str(s).split(',') if x.strip()]

def run_merge_pipeline():
    conn = sqlite3.connect('consultbae.db')
    cursor = conn.cursor()

    # Read CSVs
    s1 = pd.read_csv('source1_naukri_applicants.csv')
    s2 = pd.read_csv('source2_gig_workers.csv').dropna(how='all')
    s3 = pd.read_csv('source3_cbnexus_contacts.csv')

    # Candidate Store keyed by entity cluster
    records = []

    # Ingest Source 1
    for _, row in s1.iterrows():
        records.append({
            'full_name': str(row['Full Name']).strip().title(),
            'email': clean_email(row['Email']),
            'phone': clean_phone(row['Phone']),
            'city': clean_city(row['City']),
            'experience_years': float(row['Experience (Years)']) if pd.notna(row['Experience (Years)']) else None,
            'current_ctc': clean_ctc(row['Current CTC']),
            'applied_date': pd.to_datetime(row['Applied Date']).strftime('%Y-%m-%d') if pd.notna(row['Applied Date']) else None,
            'skills': clean_skills(row['Skills']),
            'rate_hourly': None,
            'gig_status': None,
            'cbnexus_verified': False,
            'cbnexus_projects_completed': 0
        })

    # Ingest Source 2
    for _, row in s2.iterrows():
        email = clean_email(row['email_id'])
        name = str(row['worker_name']).strip().title()
        match = next((r for r in records if (email and r['email'] == email) or (name and r['full_name'].lower() == name.lower())), None)

        if match:
            match['rate_hourly'] = clean_rate(row['rate'])
            match['gig_status'] = str(row['status']).strip().capitalize() if pd.notna(row['status']) else None
            match['city'] = match['city'] or clean_city(row['location'])
            match['skills'] = list(set(match['skills'] + clean_skills(row['skill_tags'])))
        else:
            records.append({
                'full_name': name,
                'email': email,
                'phone': None,
                'city': clean_city(row['location']),
                'experience_years': None,
                'current_ctc': None,
                'applied_date': None,
                'skills': clean_skills(row['skill_tags']),
                'rate_hourly': clean_rate(row['rate']),
                'gig_status': str(row['status']).strip().capitalize() if pd.notna(row['status']) else None,
                'cbnexus_verified': False,
                'cbnexus_projects_completed': 0
            })

    # Ingest Source 3
    for _, row in s3.iterrows():
        phone = clean_phone(row['Phone Number'])
        name = str(row['Name']).strip().title()
        match = next((r for r in records if (phone and r['phone'] == phone) or (name and r['full_name'].lower() == name.lower())), None)

        completed_proj = re.findall(r'\d+', str(row['Projects Completed']))
        completed_val = int(completed_proj[0]) if completed_proj else 0

        if match:
            match['phone'] = match['phone'] or phone
            match['city'] = match['city'] or clean_city(row['City'])
            match['cbnexus_verified'] = clean_bool(row['Verified'])
            match['cbnexus_projects_completed'] = completed_val
        else:
            records.append({
                'full_name': name,
                'email': None,
                'phone': phone,
                'city': clean_city(row['City']),
                'experience_years': None,
                'current_ctc': None,
                'applied_date': None,
                'skills': [],
                'rate_hourly': None,
                'gig_status': None,
                'cbnexus_verified': clean_bool(row['Verified']),
                'cbnexus_projects_completed': completed_val
            })

    # Convert to SQLite Table
    final_df = pd.DataFrame(records)
    final_df['skills'] = final_df['skills'].apply(lambda x: ', '.join(x))
    final_df.to_sql('candidates', conn, if_exists='replace', index_label='id')
    conn.close()
    print(f"Successfully cleaned and unified {len(final_df)} unique records.")

if __name__ == '__main__':
    run_merge_pipeline()